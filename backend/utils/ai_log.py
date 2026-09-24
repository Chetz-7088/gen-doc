"""Persist a per-report journal of AI calls (prompt, response, token usage).

AI calls run inside worker threads (asyncio.to_thread), so this module uses the
synchronous pymongo client. Each call is recorded as a single array entry that
moves from `started` -> `success` / `error` by its unique `_log_id`.
"""
import uuid
from datetime import datetime

from bson import ObjectId
from database.mongodb import sync_db

AI_LOG_COLLECTION = "reports"


def start_ai_log(report_id, *, phase, detail, model, estimated_tokens, prompt):
    log_id = uuid.uuid4().hex

    entry = {
        "_log_id": log_id,
        "timestamp": datetime.utcnow().isoformat(),
        "phase": phase,
        "detail": detail,
        "model": model,
        "status": "started",
        "estimated_tokens": estimated_tokens,
        "actual_tokens": None,
        "prompt": prompt,
        "response": None,
        "error": None,
    }

    try:
        sync_db[AI_LOG_COLLECTION].update_one(
            {"_id": ObjectId(report_id)},
            {"$push": {"ai_log": entry}},
        )
    except Exception as exc:
        print(f"[ai_log] failed to record start for report {report_id}: {exc}")

    return log_id


def complete_ai_log(report_id, log_id, *, actual_tokens, response):
    try:
        sync_db[AI_LOG_COLLECTION].update_one(
            {"_id": ObjectId(report_id), "ai_log._log_id": log_id},
            {"$set": {
                "ai_log.$.status": "success",
                "ai_log.$.actual_tokens": actual_tokens,
                "ai_log.$.response": response,
            }},
        )
    except Exception as exc:
        print(f"[ai_log] failed to record completion for report {report_id}: {exc}")


def fail_ai_log(report_id, log_id, *, error):
    try:
        sync_db[AI_LOG_COLLECTION].update_one(
            {"_id": ObjectId(report_id), "ai_log._log_id": log_id},
            {"$set": {
                "ai_log.$.status": "error",
                "ai_log.$.response": None,
                "ai_log.$.error": str(error)[-4000:],
            }},
        )
    except Exception as exc:
        print(f"[ai_log] failed to record error for report {report_id}: {exc}")


def reset_ai_log(report_id):
    """Remove previous analysis-phase entries when a new analysis run starts."""
    try:
        sync_db[AI_LOG_COLLECTION].update_one(
            {"_id": ObjectId(report_id)},
            {
                "$pull": {"ai_log": {"phase": {"$regex": "^analysis-"}}},
                "$set": {"analysis_error": None},
            },
        )
    except Exception as exc:
        print(f"[ai_log] failed to reset journal for report {report_id}: {exc}")