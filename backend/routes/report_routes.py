from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from auth.dependencies import get_current_user
from database.report_collection import report_collection
from models.report_schema import CreateReportRequest
from services.report_service import process_report, run_analysis
from utils.doc_writer import delete_documented_files
from datetime import datetime
from bson import ObjectId

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

@router.post("/create")
async def create_report(
    payload: CreateReportRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user)
):

    report = {
        "user_id": user["id"],

        "repo_url": payload.url,

        "selected_files": payload.paths,

        "status": "queued",

        "file_summaries": [],

        "final_analysis": "",

        "files": [],

        "progress": {
            "total": len(payload.paths),
            "completed": 0,
            "current_file": None
        },

        "analysis_status": "pending",

        "analysis_error": None,

        "ai_log": [],

        "chat_repository_id": None,

        "created_at": datetime.utcnow(),

        "completed_at": None
    }

    result = await report_collection.insert_one(
        report
    )

    report_id = str(
        result.inserted_id
    )

    background_tasks.add_task(
        process_report,
        report_id,
        payload.url,
        payload.paths,
        user["id"],
        payload.index_for_chat,
    )

    return {
        "report_id": report_id
    }


@router.get("")
async def get_reports(
    user=Depends(get_current_user)
):

    reports = []

    cursor = report_collection.find({
        "user_id": user["id"]
    }).sort(
        "created_at",
        -1
    )

    async for report in cursor:

        report["_id"] = str(
            report["_id"]
        )

        reports.append(report)

    return reports


@router.post("/{report_id}/analyze")
async def analyze_report(
    report_id: str,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user)
):

    report = await report_collection.find_one({
        "_id": ObjectId(report_id),
        "user_id": user["id"]
    })

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    if report.get("status") == "analyzing":
        raise HTTPException(
            status_code=409,
            detail="Analysis already in progress"
        )

    if report.get("status") != "completed":
        raise HTTPException(
            status_code=400,
            detail="Report documentation must finish before analysis"
        )

    if report.get("analysis_status") == "completed":
        raise HTTPException(
            status_code=409,
            detail="Analysis already completed"
        )

    background_tasks.add_task(
        run_analysis,
        report_id
    )

    return {
        "message": "Analysis started",
        "report_id": report_id
    }


@router.get("/{report_id}")
async def get_single_report(
    report_id: str,
    user=Depends(get_current_user)
):

    report = await report_collection.find_one({
        "_id": ObjectId(report_id),
        "user_id": user["id"]
    })

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found"
        )

    report["_id"] = str(report["_id"])

    return report


@router.delete("/{report_id}")
async def delete_report(
    report_id: str,
    user=Depends(get_current_user)
):

    await report_collection.delete_one({
        "_id": ObjectId(report_id),
        "user_id": user["id"]
    })

    delete_documented_files(report_id)

    return {
        "message": "Report deleted"
    }