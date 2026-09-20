from fastapi import FastAPI, HTTPException, Depends
from ai.utils.file_filters import should_skip_file
from models.schemas import RepoRequest, FileRequest
from services.repo_service import build_tree_form_fs, read_file
from utils.git_handler import clone_repo, cleanup_repo
from ai.services.ai_service import analyze_repository
from fastapi.middleware.cors import CORSMiddleware
from routes.auth_routes import router as auth_router
from routes.report_routes import router as report_router
from auth.dependencies import get_current_user
import os

app = FastAPI()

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
        
@app.post("/repo/analyze")
async def analyze_repo(payload: FileRequest, user=Depends(get_current_user)):
    
    try:
        repo_path = clone_repo(payload.url)
        
        files_data = []
        
        for path in payload.paths:
            content = read_file(repo_path, path)
            
            files_data = [
                f for f in files_data
                if not should_skip_file(f["path"])
            ]
            
            files_data.append({
                "path": path,
                "content": content
            })
            
        analysis = analyze_repository(files_data)
        
        return analysis
    
    except Exception as e:
        
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
        
    finally:
        if "repo_path" in locals():
            cleanup_repo(repo_path)
            
app.include_router(auth_router)

app.include_router(report_router)