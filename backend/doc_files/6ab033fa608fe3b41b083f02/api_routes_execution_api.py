"""api.routes.execution_api
~~~~~~~~~~~~~~~~~~~~~~~~~~

FastAPI router handling execution related endpoints.

This module provides endpoints to:
- Run test suites immediately or schedule them for later execution.
- Retrieve all reports.
- Retrieve a single report by its ``run_id``.
- List all available test cases.

All interactions with the database and background task queue are performed
through the imported services and MongoDB collections.
"""

import traceback
import asyncio
import os
import shutil
from datetime import datetime

import pytz
from celery.result import AsyncResult
from celery_app.celery_app import celery_app
from fastapi import APIRouter, HTTPException

from api.schemas.execution_schema import ExecutionRequest
from api.services.runner import generate_run_id
from api.services.tasks import run_report_task
from db.mongo_client import collection, reports, testcases
from db.report_writer import save_report_entry

# Timezone constants
IST = pytz.timezone("Asia/Kolkata")
UTC = pytz.utc


def convert_to_utc(dt_str: str) -> datetime:
    """Convert an ISO‑8601 datetime string (assumed to be in IST) to UTC.

    Args:
        dt_str: ISO‑8601 formatted datetime string (e.g. ``2026-06-24T09:00:00``).

    Returns:
        A timezone‑aware ``datetime`` object converted to UTC.

    Raises:
        ValueError: If ``dt_str`` cannot be parsed.
    """
    # Parse the string into a naive datetime object
    dt = datetime.fromisoformat(dt_str)

    # Assume the input is in local time (IST) and localize it
    ist = pytz.timezone("Asia/Kolkata")
    dt = ist.localize(dt)

    # Convert to UTC
    return dt.astimezone(UTC)


def parse_run_time(run_time_str: str) -> datetime:
    """Parse an ISO‑8601 datetime string into a ``datetime`` object.

    This helper is retained for backward compatibility; it does not apply any
    timezone conversion.

    Args:
        run_time_str: ISO‑8601 formatted datetime string.

    Returns:
        A naive ``datetime`` object representing the supplied string.

    Raises:
        ValueError: If ``run_time_str`` cannot be parsed.
    """
    return datetime.fromisoformat(run_time_str)


router = APIRouter()


@router.post("/run-tests")
async def run_tests(data: ExecutionRequest):
    """Create a new test execution, either immediate or scheduled.

    The endpoint validates the uniqueness of the report name, generates a run
    identifier, schedules the Celery task (if a future ``run_time`` is supplied)
    or executes it immediately, and records the request in the ``reports``
    collection.

    Args:
        data: An ``ExecutionRequest`` instance containing the execution payload.

    Returns:
        A dictionary with the generated ``run_id``, Celery ``task_id``, a status
        message, the original input time (IST), and the scheduled UTC time.

    Raises:
        HTTPException: If the report name already exists or the scheduled time
        is in the past.
    """
    # Check for duplicate report name
    existing = reports.find_one({"report_name": data.report_name})
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Report name '{data.report_name}' already exists"
        )

    # STEP 1: generate run_id
    run_id = generate_run_id()

    scheduled_time = None

    # Convert provided run_time (if any) to UTC for scheduling
    if data.run_time:
        scheduled_time = convert_to_utc(data.run_time)

        now = datetime.now(UTC)

        # Debug logging – can be replaced with proper logger in production
        print("RUN TIME INPUT:", data.run_time)
        print("SCHEDULED UTC:", scheduled_time)
        print("NOW UTC:", now)
        print("SECONDS_DIFF:", (scheduled_time - now).total_seconds())

        if scheduled_time <= now:
            raise HTTPException(
                status_code=400,
                detail="Cannot schedule past time"
            )

    # Schedule the Celery task
    if scheduled_time:
        task = run_report_task.apply_async(
            args=[data.model_dump(), run_id],
            eta=scheduled_time
        )
    else:
        # No run_time provided → execute immediately
        scheduled_time = datetime.now(UTC)
        task = run_report_task.delay(data.model_dump(), run_id)

    # Determine execution metadata
    is_scheduled = data.run_time is not None
    status_message = "Scheduled" if is_scheduled else "Start Executing"
    execution_type = "scheduled" if data.run_time else "immediate"

    now_ist = datetime.now(IST)
    scheduled_time_iso = (
        convert_to_utc(data.run_time).isoformat()
        if data.run_time
        else None
    )

    # Persist report entry in the database
    save_report_entry({
        "run_id": run_id,
        "report_name": data.report_name,
        "execution_type": execution_type,
        "status": "QUEUED",
        "created_at": now_ist.isoformat(),
        "scheduled_time": scheduled_time_iso
    })

    # Return immediate response to the client
    return {
        "run_id": run_id,
        "task_id": task.id,
        "message": status_message,
        "input_time_ist": data.run_time,
        "scheduled_time_utc": scheduled_time.isoformat()
    }


@router.get("/reports/")
def get_reports():
    """Retrieve all reports sorted by creation time (newest first).

    Returns:
        A list of report documents with the MongoDB ``_id`` field omitted.
    """
    return list(
        reports.find({}, {"_id": 0}).sort("created_at", -1)
    )


@router.get("/reports/{run_id}")
def get_reports_filter(run_id: str):
    """Fetch a single report by its ``run_id``.

    Args:
        run_id: The unique identifier of the report to retrieve.

    Returns:
        The report document with ``_id`` renamed to ``id`` and converted to a
        string.

    Raises:
        HTTPException: If no report matches the supplied ``run_id``.
    """
    report = collection.find_one({"run_id": run_id})

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report doesn't exist"
        )

    # Convert MongoDB ObjectId to string for JSON serialization
    report["id"] = str(report["_id"])
    report.pop("_id", None)

    return report


@router.get("/testcases")
def get_all_testcases():
    """Return a list of all test case documents.

    Returns:
        A list containing all documents from the ``testcases`` collection.

    Raises:
        HTTPException: If an unexpected error occurs while querying the DB.
    """
    try:
        docs = list(testcases.find())
        return docs
    except Exception as exc:
        # In production, replace with structured logging
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve testcases: {exc}"
        )