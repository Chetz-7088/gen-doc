import asyncio
import traceback

from database.report_collection import report_collection
from ai.services.ai_service import document_file, generate_architecture_analysis
from services.repo_service import build_tree_form_fs, read_file
from utils.git_handler import clone_repo, cleanup_repo
from utils.doc_writer import save_documented_file
from utils.html_generator import generate_html
from bson import ObjectId
from datetime import datetime


# Keep strong references to fire-and-forget index jobs so asyncio does not
# garbage-collect them while they run.
_index_tasks = set()


async def _start_chat_indexing(report_id: str, repo_url: str, user_id: str):
    """Best-effort code-chat indexing after documentation completes.

    A failure here must never turn a successful report into a failed one, so
    every error is logged and swallowed.
    """
    try:
        from services.chat_service import ensure_repository
        from rag.indexer import index_repository

        repo, should_index = await ensure_repository(user_id, repo_url)

        await report_collection.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {"chat_repository_id": str(repo["_id"])}},
        )

        if should_index:
            task = asyncio.create_task(
                index_repository(str(repo["_id"]), repo["url"], user_id)
            )
            _index_tasks.add(task)
            task.add_done_callback(_index_tasks.discard)
    except Exception:
        traceback.print_exc()


async def process_report(
    report_id: str,
    repo_url: str,
    paths: list,
    user_id: str,
    index_for_chat: bool = False,
):
    repo_path = None

    try:
        await report_collection.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {"status": "processing"}},
        )

        repo_path = await asyncio.to_thread(clone_repo, repo_url)

        repo_tree = await asyncio.to_thread(build_tree_form_fs, repo_path)

        files_data = []

        for path in paths:
            content = await asyncio.to_thread(read_file, repo_path, path)
            files_data.append({"path": path, "content": content})

        total = len(files_data)
        completed = 0

        for index, file in enumerate(files_data):
            await report_collection.update_one(
                {"_id": ObjectId(report_id)},
                {"$set": {
                    "progress": {
                        "total": total,
                        "completed": completed,
                        "current_file": file["path"],
                    }
                }},
            )

            entry = await asyncio.to_thread(
                _document_and_attach,
                report_id,
                file["path"],
                file["content"],
            )

            if entry is None:
                continue

            await report_collection.update_one(
                {"_id": ObjectId(report_id)},
                {"$push": {"file_summaries": entry}},
            )

            completed += 1

        await report_collection.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {
                "status": "completed",
                "repo_tree": repo_tree,
                "files": files_data,
                "progress": {
                    "total": total,
                    "completed": completed,
                    "current_file": None,
                },
                "completed_at": datetime.utcnow(),
            }},
        )

        if index_for_chat:
            await _start_chat_indexing(report_id, repo_url, user_id)

    except Exception:
        traceback.print_exc()

        try:
            await report_collection.update_one(
                {"_id": ObjectId(report_id)},
                {"$set": {"status": "failed"}},
            )
        except Exception:
            pass

    finally:
        if repo_path:
            await asyncio.to_thread(cleanup_repo, repo_path)


def _document_and_attach(report_id: str, path: str, content: str):
    """Document one file and persist the artifacts. Runs in a worker thread.

    Returns the file_summaries entry (or None when skipped).
    """
    try:
        result = document_file(path, content, report_id=report_id)

        if result is None:
            return None

        documented_code = result["content"]

        saved_path = save_documented_file(report_id, path, documented_code)

        html_path = generate_html(saved_path)

        return {
            "path": path,
            "status": "completed",
            "source_path": saved_path,
            "html_path": html_path,
            "content": documented_code,
        }

    except Exception as e:
        traceback.print_exc()

        return {
            "path": path,
            "status": "failed",
            "error": str(e),
        }


async def run_analysis(report_id: str):
    """On-demand architecture analysis over the already-documented files."""
    try:
        await report_collection.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {
                "status": "analyzing",
                "analysis_status": "running",
            }},
        )

        report = await report_collection.find_one({"_id": ObjectId(report_id)})

        if not report:
            return

        files_data = [
            {
                "path": f["path"],
                "content": f.get("content", ""),
            }
            for f in (report.get("file_summaries") or [])
            if f.get("status") == "completed"
        ]

        if not files_data:
            raise Exception("No documented files to analyze.")

        repo_tree = report.get("repo_tree")

        result = await asyncio.to_thread(
            generate_architecture_analysis,
            files_data,
            repo_tree,
            report_id=report_id,
        )

        await report_collection.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {
                "status": "completed",
                "analysis_status": "completed",
                "final_analysis": result["final_analysis"],
                "chunk_analysis": result.get("chunk_analysis", []),
                "analysis_completed_at": datetime.utcnow(),
                "completed_at": datetime.utcnow(),
            }},
        )

    except Exception as e:
        traceback.print_exc()

        await report_collection.update_one(
            {"_id": ObjectId(report_id)},
            {"$set": {
                "status": "completed",
                "analysis_status": "failed",
                "analysis_error": str(e),
            }},
        )