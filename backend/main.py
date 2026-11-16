from fastapi import FastAPI, HTTPException, Depends
from contextlib import asynccontextmanager
from models.schemas import RepoRequest, FileRequest
from services.repo_service import build_tree_form_fs, read_file
from utils.git_handler import clone_repo, cleanup_repo
from fastapi.middleware.cors import CORSMiddleware
from routes.auth_routes import router as auth_router
from routes.report_routes import router as report_router
from routes.chat_routes import router as chat_router
from auth.dependencies import get_current_user
from database.report_collection import report_collection
from database.repository_collection import repository_collection
from database.repo_file_collection import repo_file_collection
from database.chat_collection import chat_collection
from database.chat_message_collection import chat_message_collection
from rag.vector_store import close_client as close_vector_store
import os


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Analysis runs in-process, so a restart abandons any in-flight run while
    # leaving the report stuck in "analyzing". Reset those so they can be re-run.
    try:
        result = await report_collection.update_many(
            {"status": "analyzing"},
            {"$set": {
                "status": "completed",
                "analysis_status": "pending",
                "analysis_error": None,
            }},
        )

        if result.modified_count:
            print(f"[startup] Reset {result.modified_count} report(s) stuck in 'analyzing'.")
    except Exception as e:
        print(f"[startup] Could not reset stuck reports: {e}")

    # Repository indexing also runs in-process. Queued/indexing jobs cannot
    # survive a restart, so surface them as failed and let the user retry.
    try:
        result = await repository_collection.update_many(
            {"status": {"$in": ["queued", "indexing"]}},
            {"$set": {
                "status": "failed",
                "error": "Indexing was interrupted by a server restart. Re-index this repository.",
                "progress.current_file": None,
            }},
        )

        if result.modified_count:
            print(f"[startup] Reset {result.modified_count} interrupted index job(s).")
    except Exception as e:
        print(f"[startup] Could not reset interrupted index jobs: {e}")

    try:
        await repository_collection.create_index([("user_id", 1), ("url", 1)])
        await repo_file_collection.create_index([("repository_id", 1), ("path", 1)])
        await chat_collection.create_index([("user_id", 1), ("repository_id", 1)])
        await chat_collection.create_index([("user_id", 1), ("updated_at", -1)])
        await chat_message_collection.create_index([("chat_id", 1), ("created_at", 1)])
    except Exception as e:
        print(f"[startup] Could not ensure chat indexes: {e}")

    yield

    try:
        close_vector_store()
    except Exception as e:
        print(f"[shutdown] Could not close Qdrant: {e}")


app = FastAPI(lifespan=lifespan)

origins = [
    os.getenv("FRONTEND_URL"),
    os.getenv("DEPLOYED_FRONTEND_URL")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "Backend running 🚀"}

@app.post("/repo/tree")
async def get_repo_tree(payload: RepoRequest, user=Depends(get_current_user)):
    try:
        repo_path = clone_repo(payload.url)

        tree = build_tree_form_fs(repo_path)

        return {"tree": tree}
    
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    finally:
        if 'repo_path' in locals():
            cleanup_repo(repo_path)

@app.post("/repo/files")
async def get_files(payload: FileRequest, user=Depends(get_current_user)):
    repo_path = clone_repo(payload.url)

    try:
        result = {}

        for path in payload.paths:
            result[path] = read_file(repo_path, path)

        return result
    finally:
        cleanup_repo(repo_path)

app.include_router(auth_router)

app.include_router(report_router)

app.include_router(chat_router)