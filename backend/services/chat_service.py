"""Repository chat persistence, retrieval and streaming orchestration."""

import asyncio
import json
import logging
import threading
from datetime import datetime
from urllib.parse import urlparse

from bson import ObjectId
from bson.errors import InvalidId

from ai.services.chat_completion import (
    ChatCompletionError,
    generate_chat_completion,
    stream_chat_completion,
)
from config.settings import CHAT_HISTORY_MESSAGES, OLLAMA_EMBED_MODEL
from database.chat_collection import chat_collection
from database.chat_message_collection import chat_message_collection
from database.repo_file_collection import repo_file_collection
from database.repository_collection import repository_collection
from rag.prompts import build_system_prompt
from rag.retrieval import retrieve
from rag.vector_store import delete_repository as delete_repository_vectors
from utils.git_handler import validate_repository_url


logger = logging.getLogger(__name__)


class NotFoundError(Exception):
    pass


class ConflictError(Exception):
    pass


def _iso(value):
    if isinstance(value, datetime):
        return value.isoformat()

    return value


def repository_name(url: str) -> str:
    parsed = urlparse(url)
    parts = [part for part in parsed.path.strip("/").split("/") if part]

    if len(parts) >= 2:
        return "/".join(parts[-2:])

    if parts:
        return parts[-1]

    return parsed.netloc or url


def _progress_defaults():
    return {
        "files_total": 0,
        "chunks_total": 0,
        "chunks_done": 0,
        "current_file": None,
    }


def serialize_repository(document) -> dict:
    return {
        "_id": str(document["_id"]),
        "user_id": document.get("user_id"),
        "url": document.get("url"),
        "name": document.get("name") or repository_name(document.get("url", "")),
        "status": document.get("status", "queued"),
        "commit_hash": document.get("commit_hash"),
        "file_count": document.get("file_count") or 0,
        "chunk_count": document.get("chunk_count") or 0,
        "progress": document.get("progress") or _progress_defaults(),
        "embedding_model": document.get("embedding_model") or OLLAMA_EMBED_MODEL,
        "error": document.get("error"),
        "created_at": _iso(document.get("created_at")),
        "indexed_at": _iso(document.get("indexed_at")),
    }


def serialize_chat(document) -> dict:
    return {
        "_id": str(document["_id"]),
        "user_id": document.get("user_id"),
        "repository_id": document.get("repository_id"),
        "title": document.get("title") or "New chat",
        "message_count": document.get("message_count") or 0,
        "created_at": _iso(document.get("created_at")),
        "updated_at": _iso(document.get("updated_at")),
    }


def serialize_message(document) -> dict:
    return {
        "_id": str(document["_id"]),
        "chat_id": document.get("chat_id"),
        "role": document.get("role"),
        "content": document.get("content") or "",
        "citations": document.get("citations") or [],
        "created_at": _iso(document.get("created_at")),
        "error": document.get("error"),
    }


def _object_id(value: str) -> ObjectId:
    try:
        return ObjectId(value)
    except (InvalidId, TypeError) as exc:
        raise NotFoundError("Invalid id.") from exc


async def _get_repository(repository_id: str, user_id: str):
    repo = await repository_collection.find_one(
        {"_id": _object_id(repository_id), "user_id": user_id}
    )

    if not repo:
        raise NotFoundError("Repository not found.")

    return repo


async def _get_ready_repository(repository_id: str, user_id: str):
    repo = await _get_repository(repository_id, user_id)

    if repo.get("status") != "ready":
        raise ConflictError(
            "Repository is not indexed yet. Wait for indexing to finish "
            "or start it from the Code Chat page."
        )

    return repo


async def ensure_repository(user_id: str, url: str):
    """Return (repository, should_start_indexing) for a user + URL pair."""
    normalised = validate_repository_url(url)
    existing = await repository_collection.find_one(
        {"user_id": user_id, "url": normalised}
    )

    if existing:
        status = existing.get("status")

        if status in ("ready", "queued", "indexing"):
            return existing, False

        now = datetime.utcnow()

        await repository_collection.update_one(
            {"_id": existing["_id"]},
            {
                "$set": {
                    "status": "queued",
                    "error": None,
                    "commit_hash": None,
                    "file_count": 0,
                    "chunk_count": 0,
                    "indexed_at": None,
                    "embedding_model": OLLAMA_EMBED_MODEL,
                    "progress": _progress_defaults(),
                    "updated_at": now,
                }
            },
        )

        existing = await repository_collection.find_one({"_id": existing["_id"]})
        return existing, True

    now = datetime.utcnow()
    document = {
        "user_id": user_id,
        "url": normalised,
        "name": repository_name(normalised),
        "status": "queued",
        "commit_hash": None,
        "file_count": 0,
        "chunk_count": 0,
        "progress": _progress_defaults(),
        "embedding_model": OLLAMA_EMBED_MODEL,
        "error": None,
        "created_at": now,
        "updated_at": now,
        "indexed_at": None,
    }

    result = await repository_collection.insert_one(document)
    document["_id"] = result.inserted_id

    return document, True


async def prepare_reindex(repository_id: str, user_id: str):
    """Reset a repository for re-indexing. Returns (doc, should_start)."""
    repo = await _get_repository(repository_id, user_id)

    if repo.get("status") in ("queued", "indexing"):
        return repo, False

    now = datetime.utcnow()

    await repository_collection.update_one(
        {"_id": repo["_id"]},
        {
            "$set": {
                "status": "queued",
                "error": None,
                "commit_hash": None,
                "file_count": 0,
                "chunk_count": 0,
                "indexed_at": None,
                "embedding_model": OLLAMA_EMBED_MODEL,
                "progress": _progress_defaults(),
                "updated_at": now,
            }
        },
    )

    updated = await repository_collection.find_one({"_id": repo["_id"]})

    return updated, True


async def delete_repository_data(repository_id: str, user_id: str):
    repo = await _get_repository(repository_id, user_id)

    try:
        await asyncio.to_thread(delete_repository_vectors, repository_id)
    except Exception:
        logger.exception(
            "Could not delete Qdrant vectors for repository %s", repository_id
        )

    chat_ids = [
        str(chat["_id"])
        async for chat in chat_collection.find(
            {"repository_id": repository_id, "user_id": user_id},
            {"_id": 1},
        )
    ]

    if chat_ids:
        await chat_message_collection.delete_many({"chat_id": {"$in": chat_ids}})

    await chat_collection.delete_many(
        {"repository_id": repository_id, "user_id": user_id}
    )
    await repo_file_collection.delete_many({"repository_id": repository_id})
    await repository_collection.delete_one({"_id": repo["_id"]})

    return repo


async def create_chat_session(user_id: str, repository_id: str, title=None):
    repo = await _get_ready_repository(repository_id, user_id)
    now = datetime.utcnow()

    document = {
        "user_id": user_id,
        "repository_id": str(repo["_id"]),
        "title": (title or "").strip() or "New chat",
        "message_count": 0,
        "created_at": now,
        "updated_at": now,
    }

    result = await chat_collection.insert_one(document)
    document["_id"] = result.inserted_id

    return document


async def get_chat(chat_id: str, user_id: str):
    chat = await chat_collection.find_one(
        {"_id": _object_id(chat_id), "user_id": user_id}
    )

    if not chat:
        raise NotFoundError("Chat not found.")

    return chat


async def delete_chat(chat_id: str, user_id: str):
    chat = await get_chat(chat_id, user_id)

    await chat_message_collection.delete_many({"chat_id": str(chat["_id"])})
    await chat_collection.delete_one({"_id": chat["_id"]})

    return chat


async def require_chat_context(chat_id: str, user_id: str):
    chat = await get_chat(chat_id, user_id)
    repo = await _get_ready_repository(chat.get("repository_id"), user_id)

    return chat, repo


async def list_messages(chat_id: str):
    cursor = chat_message_collection.find({"chat_id": chat_id}).sort(
        [("created_at", 1), ("_id", 1)]
    )

    return [serialize_message(message) async for message in cursor]


async def save_message(
    chat,
    user_id: str,
    role: str,
    content: str,
    *,
    citations=None,
    error=None,
):
    now = datetime.utcnow()
    chat_id = str(chat["_id"])

    document = {
        "chat_id": chat_id,
        "user_id": user_id,
        "role": role,
        "content": content or "",
        "citations": citations or [],
        "created_at": now,
        "error": error,
    }

    result = await chat_message_collection.insert_one(document)
    document["_id"] = result.inserted_id

    await chat_collection.update_one(
        {"_id": chat["_id"]},
        {"$inc": {"message_count": 1}, "$set": {"updated_at": now}},
    )

    if role == "user":
        await chat_collection.update_one(
            {"_id": chat["_id"], "title": "New chat"},
            {"$set": {"title": content.strip()[:80] or "New chat"}},
        )

    return document


async def _recent_messages(chat, limit: int = CHAT_HISTORY_MESSAGES):
    cursor = (
        chat_message_collection.find(
            {
                "chat_id": str(chat["_id"]),
                "role": {"$in": ["user", "assistant"]},
                "content": {"$ne": ""},
            }
        )
        .sort([("created_at", -1), ("_id", -1)])
        .limit(limit)
    )

    messages = [message async for message in cursor]
    messages.reverse()

    return messages


def _history_messages(history):
    return [
        {"role": message["role"], "content": message["content"]}
        for message in history
        if message.get("role") in ("user", "assistant") and message.get("content")
    ]


async def _prepare_prompt(chat, repo, content, history, *, include_current):
    context, citations = await asyncio.to_thread(
        retrieve, str(repo["_id"]), content
    )

    system_prompt = build_system_prompt(
        repo.get("url", ""),
        repo.get("commit_hash") or "unknown",
        context,
    )

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(_history_messages(history))

    if include_current:
        messages.append({"role": "user", "content": content})

    return messages, citations


def _sse(event: str, payload: dict) -> str:
    return (
        f"event: {event}\n"
        f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
    )


async def _token_stream(messages):
    """Bridge the blocking Groq/Ollama stream into an async iterator."""
    loop = asyncio.get_running_loop()
    queue: asyncio.Queue = asyncio.Queue()
    stop = threading.Event()

    def worker():
        try:
            for token in stream_chat_completion(messages):
                if stop.is_set():
                    break

                loop.call_soon_threadsafe(queue.put_nowait, ("token", token))

            loop.call_soon_threadsafe(queue.put_nowait, ("done", None))
        except Exception as exc:
            loop.call_soon_threadsafe(queue.put_nowait, ("error", exc))

    thread = threading.Thread(target=worker, daemon=True)
    thread.start()

    try:
        while True:
            kind, value = await queue.get()

            if kind == "token":
                yield value
            elif kind == "error":
                raise value
            else:
                break
    finally:
        stop.set()


async def _persist_assistant(chat, user_id, content, citations, error=None):
    try:
        return await save_message(
            chat,
            user_id,
            "assistant",
            content,
            citations=citations,
            error=error,
        )
    except Exception:
        logger.exception("Could not persist assistant message.")


async def stream_answer(chat, repo, content: str):
    """Async generator yielding Server-Sent Events for one answer."""
    user_id = chat.get("user_id")

    try:
        await save_message(chat, user_id, "user", content)
        history = await _recent_messages(chat)
        messages, citations = await _prepare_prompt(
            chat, repo, content, history, include_current=False
        )
    except Exception as exc:
        yield _sse("error", {"detail": str(exc)})
        return

    yield _sse("citations", {"citations": citations})

    chunks = []
    error_message = None

    try:
        async for token in _token_stream(messages):
            chunks.append(token)
            yield _sse("token", {"text": token})
    except asyncio.CancelledError:
        if chunks:
            try:
                asyncio.create_task(
                    _persist_assistant(
                        chat, user_id, "".join(chunks), citations
                    )
                )
            except RuntimeError:
                pass

        raise
    except Exception as exc:
        error_message = str(exc)
        yield _sse("error", {"detail": error_message})

    answer = "".join(chunks).strip()

    if not answer and not error_message:
        error_message = "The model returned an empty answer."
        yield _sse("error", {"detail": error_message})

    message = await _persist_assistant(
        chat, user_id, answer, citations, error_message
    )

    updated_chat = await chat_collection.find_one({"_id": chat["_id"]})

    yield _sse(
        "done",
        {
            "message": serialize_message(message),
            "chat_id": str(chat["_id"]),
            "chat": serialize_chat(updated_chat),
        },
    )


async def answer_question(chat, repo, content: str):
    """Non-streaming answer used by the JSON endpoint and tests."""
    user_id = chat.get("user_id")
    history = await _recent_messages(chat)

    messages, citations = await _prepare_prompt(
        chat, repo, content, history, include_current=True
    )

    answer = await asyncio.to_thread(generate_chat_completion, messages)

    user_message = await save_message(chat, user_id, "user", content)
    assistant_message = await save_message(
        chat,
        user_id,
        "assistant",
        answer,
        citations=citations,
    )

    updated_chat = await chat_collection.find_one({"_id": chat["_id"]})

    return {
        "user_message": serialize_message(user_message),
        "message": serialize_message(assistant_message),
        "citations": citations,
        "chat": serialize_chat(updated_chat),
    }
