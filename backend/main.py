from fastapi import FastAPI, HTTPException, Depends
from contextlib import asynccontextmanager
from models.schemas import RepoRequest, FileRequest
from services.repo_service import build_tree_form_fs, read_file
from utils.git_handler import clone_repo, cleanup_repo
from fastapi.middleware.cors import CORSMiddleware
from routes.auth_routes import router as auth_router
from routes.report_routes import router as report_router
from auth.dependencies import get_current_user
from database.report_collection import report_collection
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

    yield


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