import asyncio
from database.report_collection import report_collection
from ai.services.ai_service import analyze_repository
from services.repo_service import read_file
from utils.git_handler import clone_repo, cleanup_repo
from bson import ObjectId
from datetime import datetime

async def process_report(report_id: str, repo_url: str, paths: list):
    repo_path = None

    try:
        await report_collection.update_one(
            {
                "_id": ObjectId(report_id)
            },
            {
                "$set": {
                    "status": "processing"
                }
            }
        )

        repo_path = await asyncio.to_thread(
            clone_repo,
            repo_url
        )

        files_data = []

        for path in paths:
            content = await asyncio.to_thread(
                read_file,
                repo_path,
                path
            )

            files_data.append({
                "path": path,
                "content": content
            })

        analysis = await asyncio.to_thread(
            analyze_repository,
            report_id,
            files_data
        )

        await report_collection.update_one(
            {
                "_id": ObjectId(report_id)
            },
            {
                "$set": {
                    "status": "completed",
                    "file_summaries": analysis[
                        "documented_files"
                    ],
                    "final_analysis": analysis[
                        "final_analysis"
                    ],
                    "files": files_data,
                    "completed_at": datetime.utcnow()
                }
            }
        )

    except Exception as e:

        await report_collection.update_one(
            {
                "_id": ObjectId(report_id)
            },
            {
                "$set": {
                    "status": "failed",
                    "error": str(e)
                }
            }
        )

    finally:

        if repo_path:
            await asyncio.to_thread(
                cleanup_repo,
                repo_path
            )