"""
Module for handling execution API routes.

This module provides API endpoints for running tests, retrieving reports, and getting testcases.
It utilizes the FastAPI framework for building the API and interacts with the database using the MongoDB client.
"""

import traceback
import asyncio
from fastapi import APIRouter, HTTPException
from api.services.tasks import run_report_task
from api.schemas.execution_schema import ExecutionRequest
from api.services.runner import generate_run_id
from celery.result import AsyncResult
from celery_app.celery_app import celery_app
from db.mongo_client import reports, collection, testcases
from db.report_writer import save_report_entry
import os, shutil
from datetime import datetime
import pytz

IST = pytz.timezone("Asia/Kolkata")
UTC = pytz.utc

def convert_to_utc(dt_str: str):
    """
    Converts a datetime string from IST to UTC.

    Args:
        dt_str (str): The datetime string in IST.

    Returns:
        datetime: The datetime object in UTC.

    Raises:
        None

    This function exists to handle the conversion of datetime strings from the local time zone (IST) to UTC.
    """
    dt = datetime.fromisoformat(dt_str)

    # assume input is LOCAL TIME (IST)
    ist = pytz.timezone("Asia/Kolkata")
    dt = ist.localize(dt)

    return dt.astimezone(UTC)


def parse_run_time(run_time_str: str):
    """
    Converts an ISO string to a datetime object.

    Args:
        run_time_str (str): The ISO string representing the run time.

    Returns:
        datetime: The datetime object representing the run time.

    Raises:
        None

    This function exists to parse the run time string into a datetime object for further processing.
    """
    return datetime.fromisoformat(run_time_str)


router = APIRouter()

# RUN TESTS
@router.post("/run-tests")
async def run_tests(data: ExecutionRequest):
    """
    Runs tests based on the provided execution request.

    Args:
        data (ExecutionRequest): The execution request containing the report name and run time.

    Returns:
        dict: A dictionary containing the run ID, task ID, status message, input time in IST, and scheduled time in UTC.

    Raises:
        HTTPException: If the report name already exists or if the scheduled time is in the past.

    This function exists to handle the execution of tests based on the provided request.
    It checks for duplicate report names, generates a run ID, schedules the task, and saves the report entry to the database.
    """
    # check duplicate report name
    existing = reports.find_one({
        "report_name": data.report_name
    })

    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Report name '{data.report_name}' already exists"
        )

    # STEP 1: generate run_id
    run_id = generate_run_id()

    scheduled_time = None

    if data.run_time:
        scheduled_time = convert_to_utc(data.run_time)

        now = datetime.now(UTC)
        # for dmy debugging 
        print("RUN TIME INPUT:", data.run_time)
        print("SCHEDULED UTC:", scheduled_time)
        print("NOW UTC:", now)
        print(
            "SECONDS_DIFF:",
            (scheduled_time - now).total_seconds()
        )
    if data.run_time:
        
        if scheduled_time <= now:
            raise HTTPException(
                status_code=400,
                detail="Cannot schedule past time"
            )

    if scheduled_time:
        task = run_report_task.apply_async(
            args=[data.model_dump(), run_id],
            eta=scheduled_time
        )

    else:

        #  no run time provided -> execute immediately
        scheduled_time = datetime.now(UTC)
        task = run_report_task.delay(
            data.model_dump(),
            run_id
        )

    is_scheduled = data.run_time is not None
    status_message = "Scheduled" if is_scheduled else "Start Executing"
    execution_type = "scheduled" if data.run_time else "immediate"
    
    now = datetime.now(IST)
    scheduled_time_iso = None
    if data.run_time:
        scheduled_time_iso = convert_to_utc(data.run_time).isoformat()

    # save report to report collection
    save_report_entry({
        "run_id": run_id,
        "report_name": data.report_name,
        "execution_type": execution_type,
        "status": "QUEUED",
        "created_at": now.isoformat(),
        "scheduled_time": scheduled_time_iso
    })

    # STEP 3: return run_id immediately
    return {
        "run_id": run_id,
        "task_id": task.id,
        "message": status_message,
        "input_time_ist": data.run_time,
        "scheduled_time_utc": scheduled_time.isoformat() 
    }

# GET ALL REPORTS
@router.get("/reports/")
def get_reports():
    """
    Retrieves all reports from the database.

    Args:
        None

    Returns:
        list: A list of reports.

    Raises:
        None

    This function exists to retrieve all reports from the database and return them as a list.
    """
    return list(
        reports.find({}, {"_id": 0}).sort("created_at", -1)
    )

# GET SINGLE REPORT
@router.get("/reports/{run_id}")
def get_reports_filter(run_id):
    """
    Retrieves a single report based on the provided run ID.

    Args:
        run_id (str): The run ID of the report to retrieve.

    Returns:
        dict: The report dictionary.

    Raises:
        HTTPException: If the report does not exist.

    This function exists to retrieve a single report from the database based on the provided run ID.
    """
    report = collection.find_one({"run_id": run_id})

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report doesn't exist"
        )

    report["id"] = str(report["_id"])
    report.pop("_id", None)

    return report

@router.get("/testcases")
def get_all_testcases():
    """
    Retrieves all testcases from the database.

    Args:
        None

    Returns:
        list: A list of testcases.

    Raises:
        None

    This function exists to retrieve all testcases from the database and return them as a list.
    """
    try:
        docs = list(testcases.find())

        # if not testcases:
        #     raise HTTPException(
        #         status_code=404,
        #         detail="No testcases found"
        #     )

        # Convert

        return docs
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve testcases"
        )