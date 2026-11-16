import asyncio

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from ai.services.chat_completion import ChatCompletionError
from auth.dependencies import get_current_user
from database.chat_collection import chat_collection
from database.repo_file_collection import repo_file_collection
from database.repository_collection import repository_collection
from models.chat_schema import (
    CreateChatRequest,
    IndexRepositoryRequest,
    SearchRequest,
    SendMessageRequest,
)
from rag.embeddings import EmbeddingError
from rag.indexer import index_repository
from rag.retrieval import search_files
from services.chat_service import (
    ConflictError,
    NotFoundError,
    answer_question,
    create_chat_session,
    delete_chat,
    delete_repository_data,
    ensure_repository,
    get_chat,
    list_messages,
    prepare_reindex,
    require_chat_context,
    serialize_chat,
    serialize_repository,
    stream_answer,
)


router = APIRouter(prefix="/chat", tags=["Code Chat"])


def _to_http_error(exc: Exception):
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=404, detail=str(exc))

    if isinstance(exc, ConflictError):
        return HTTPException(status_code=409, detail=str(exc))

    if isinstance(exc, EmbeddingError):
        return HTTPException(status_code=503, detail=str(exc))

    if isinstance(exc, ChatCompletionError):
        return HTTPException(status_code=502, detail=str(exc))

    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail=str(exc))

    return None


def _raise_http(exc: Exception):
    http_error = _to_http_error(exc)

    if http_error is not None:
        raise http_error from exc

    raise exc


@router.post("/repositories", status_code=202)
async def index_repository_endpoint(
    payload: IndexRepositoryRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    try:
        repo, should_index = await ensure_repository(user["id"], payload.url)
    except Exception as exc:
        _raise_http(exc)

    if should_index:
        background_tasks.add_task(
            index_repository,
            str(repo["_id"]),
            repo["url"],
            user["id"],
        )

    return {
        "repository": serialize_repository(repo),
        "started": should_index,
    }


@router.get("/repositories")
async def list_repositories(
    limit: int = Query(50, ge=1, le=200),
    user=Depends(get_current_user),
):
    cursor = (
        repository_collection.find({"user_id": user["id"]})
        .sort("created_at", -1)
        .limit(limit)
    )

    return [serialize_repository(repo) async for repo in cursor]


@router.get("/repositories/{repository_id}")
async def get_repository(repository_id: str, user=Depends(get_current_user)):
    repo = await repository_collection.find_one(
        {"_id": _object_id(repository_id), "user_id": user["id"]}
    )

    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    return serialize_repository(repo)


def _object_id(value: str):
    from bson import ObjectId
    from bson.errors import InvalidId

    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise HTTPException(status_code=400, detail="Invalid id.") from exc


@router.post("/repositories/{repository_id}/reindex", status_code=202)
async def reindex_repository(
    repository_id: str,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    try:
        repo, should_index = await prepare_reindex(repository_id, user["id"])
    except Exception as exc:
        _raise_http(exc)

    if should_index:
        background_tasks.add_task(
            index_repository,
            str(repo["_id"]),
            repo["url"],
            user["id"],
        )

    return {
        "repository": serialize_repository(repo),
        "started": should_index,
    }


@router.delete("/repositories/{repository_id}")
async def remove_repository(repository_id: str, user=Depends(get_current_user)):
    try:
        await delete_repository_data(repository_id, user["id"])
    except Exception as exc:
        _raise_http(exc)

    return {"message": "Repository index deleted."}


@router.get("/repositories/{repository_id}/files")
async def get_repository_file(
    repository_id: str,
    path: str = Query(..., min_length=1, max_length=2048),
    user=Depends(get_current_user),
):
    repo = await repository_collection.find_one(
        {"_id": _object_id(repository_id), "user_id": user["id"]}
    )

    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    file = await repo_file_collection.find_one(
        {"repository_id": repository_id, "path": path},
        {"_id": 0, "path": 1, "language": 1, "size_bytes": 1, "content": 1},
    )

    if not file:
        raise HTTPException(status_code=404, detail="File not found in this index.")

    return file


@router.post("/repositories/{repository_id}/search")
async def search_repository(
    repository_id: str,
    payload: SearchRequest,
    user=Depends(get_current_user),
):
    repo = await repository_collection.find_one(
        {"_id": _object_id(repository_id), "user_id": user["id"]}
    )

    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    if repo.get("status") != "ready":
        raise HTTPException(
            status_code=409,
            detail="Repository is not ready for search yet.",
        )

    try:
        results = await asyncio.to_thread(
            search_files, repository_id, payload.query, payload.limit
        )
    except Exception as exc:
        _raise_http(exc)

    if payload.include_content and results:
        paths = [result["path"] for result in results]
        cursor = repo_file_collection.find(
            {"repository_id": repository_id, "path": {"$in": paths}},
            {"_id": 0, "path": 1, "content": 1},
        )
        contents = {file["path"]: file["content"] async for file in cursor}

        for result in results:
            result["content"] = contents.get(result["path"])

    return {"query": payload.query, "results": results}


@router.post("/sessions", status_code=201)
async def create_session(
    payload: CreateChatRequest,
    user=Depends(get_current_user),
):
    try:
        chat = await create_chat_session(
            user["id"], payload.repository_id, payload.title
        )
    except Exception as exc:
        _raise_http(exc)

    return serialize_chat(chat)


@router.get("/sessions")
async def list_sessions(
    repository_id: str | None = Query(None, max_length=64),
    limit: int = Query(100, ge=1, le=300),
    user=Depends(get_current_user),
):
    query = {"user_id": user["id"]}

    if repository_id:
        query["repository_id"] = repository_id

    cursor = (
        chat_collection.find(query)
        .sort("updated_at", -1)
        .limit(limit)
    )

    return [serialize_chat(chat) async for chat in cursor]


@router.get("/sessions/{chat_id}")
async def get_session(chat_id: str, user=Depends(get_current_user)):
    try:
        chat = await get_chat(chat_id, user["id"])
    except Exception as exc:
        _raise_http(exc)

    messages = await list_messages(str(chat["_id"]))

    return {"chat": serialize_chat(chat), "messages": messages}


@router.delete("/sessions/{chat_id}")
async def remove_session(chat_id: str, user=Depends(get_current_user)):
    try:
        await delete_chat(chat_id, user["id"])
    except Exception as exc:
        _raise_http(exc)

    return {"message": "Chat deleted."}


@router.post("/sessions/{chat_id}/messages")
async def send_message(
    chat_id: str,
    payload: SendMessageRequest,
    user=Depends(get_current_user),
):
    try:
        chat, repo = await require_chat_context(chat_id, user["id"])
        result = await answer_question(chat, repo, payload.content)
    except Exception as exc:
        _raise_http(exc)

    return result


@router.post("/sessions/{chat_id}/messages/stream")
async def stream_message(
    chat_id: str,
    payload: SendMessageRequest,
    user=Depends(get_current_user),
):
    try:
        chat, repo = await require_chat_context(chat_id, user["id"])
    except Exception as exc:
        _raise_http(exc)

    return StreamingResponse(
        stream_answer(chat, repo, payload.content),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
