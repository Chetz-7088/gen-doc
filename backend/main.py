from fastapi import FastAPI, HTTPException
from models.schemas import RepoRequest, FileRequest
from services.repo_service import build_tree_form_fs, read_file
from utils.git_handler import clone_repo, cleanup_repo
from ai.services.ai_service import analyze_repository
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = [
    "http://localhost:5173",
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
async def get_repo_tree(payload: RepoRequest):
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
async def get_files(payload: FileRequest):
    repo_path = clone_repo(payload.url)

    try:
        result = {}

        for path in payload.paths:
            result[path] = read_file(repo_path, path)

        return result
    finally:
        cleanup_repo(repo_path)
        
@app.post("/repo/analyze")
async def analyze_repo(payload: FileRequest):
    
    try:
        repo_path = clone_repo(payload.url)
        
        files_data = []
        
        for path in payload.paths:
            content = read_file(repo_path, path)
            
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