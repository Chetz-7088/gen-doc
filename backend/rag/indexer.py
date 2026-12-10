"""Background repository indexing."""

import asyncio
import logging
from datetime import datetime
from pathlib import Path

from bson import ObjectId

from config.settings import (
    INDEX_CHUNK_LINES,
    INDEX_CHUNK_OVERLAP,
    INDEX_EMBED_BATCH_SIZE,
    INDEX_MAX_CHUNKS,
)
from database.mongodb import sync_db
from database.repo_file_collection import repo_file_collection
from database.repository_collection import repository_collection
from rag.chunking import build_chunks
from rag.embeddings import get_current_embedding_model, get_current_max_chars, get_embedder
from rag.vector_store import delete_repository, upsert_chunks
from services.repo_service import scan_repository
from utils.git_handler import clone_repo, cleanup_repo, get_commit_hash


logger = logging.getLogger(__name__)

_sync_repositories = sync_db["repositories"]

# Embedded Qdrant is single-writer; only one indexing job may run at a time.
_index_lock = asyncio.Semaphore(1)


def _read_files(repo_path: str, files):
    root = Path(repo_path)
    readable = []

    for file in files:
        full_path = root / file["path"]

        try:
            content = full_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            try:
                content = full_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
        except OSError:
            continue

        if not content.strip():
            continue

        readable.append({**file, "content": content})

    return readable


def _embed_and_upsert(repository_id: str, commit_hash: str, chunks):
    embedder = get_embedder()

    try:
        embedder.check_available()

        for offset in range(0, len(chunks), INDEX_EMBED_BATCH_SIZE):
            batch = chunks[offset : offset + INDEX_EMBED_BATCH_SIZE]
            texts = [
                f"File: {chunk['path']}\n{chunk['text']}"
                for chunk in batch
            ]
            vectors = embedder.embed_documents(texts)

            upsert_chunks(repository_id, commit_hash, batch, vectors)

            completed = offset + len(batch)

            _sync_repositories.update_one(
                {"_id": ObjectId(repository_id)},
                {
                    "$set": {
                        "progress.chunks_done": completed,
                        "progress.current_file": batch[-1]["path"],
                    }
                },
            )
    finally:
        embedder.close()


async def _replace_repo_files(repository_id: str, user_id: str, files):
    await repo_file_collection.delete_many({"repository_id": repository_id})

    documents = [
        {
            "repository_id": repository_id,
            "user_id": user_id,
            "path": file["path"],
            "language": file.get("language") or "text",
            "size_bytes": file.get("size_bytes"),
            "content": file["content"],
            "created_at": datetime.utcnow(),
        }
        for file in files
    ]

    for offset in range(0, len(documents), 200):
        batch = documents[offset : offset + 200]

        if batch:
            await repo_file_collection.insert_many(batch)


async def _get_repository(repository_id: str):
    try:
        repository_oid = ObjectId(repository_id)
    except Exception:
        return None

    return await repository_collection.find_one({"_id": repository_oid})


async def index_repository(repository_id: str, url: str, user_id: str):
    """Clone, chunk, embed and persist one repository.

    This coroutine is safe to schedule as a FastAPI background task. Blocking
    work (git, file IO, embedding API calls, Qdrant) runs in worker threads.
    """
    async with _index_lock:
        repository = await _get_repository(repository_id)

        if not repository:
            return

        repo_path = None

        try:
            embedding_model = get_current_embedding_model()

            await repository_collection.update_one(
                {"_id": repository["_id"]},
                {
                    "$set": {
                        "status": "indexing",
                        "error": None,
                        "embedding_model": embedding_model,
                        "progress": {
                            "files_total": 0,
                            "chunks_total": 0,
                            "chunks_done": 0,
                            "current_file": None,
                        },
                    }
                },
            )

            repo_path = await asyncio.to_thread(clone_repo, url)
            commit_hash = await asyncio.to_thread(get_commit_hash, repo_path)
            scan = await asyncio.to_thread(scan_repository, repo_path)
            files = await asyncio.to_thread(
                _read_files, repo_path, scan["files"]
            )

            if not files:
                raise RuntimeError(
                    "No indexable text files were found in this repository."
                )

            await repository_collection.update_one(
                {"_id": repository["_id"]},
                {
                    "$set": {
                        "commit_hash": commit_hash,
                        "file_count": len(files),
                        "progress.files_total": len(files),
                        "progress.current_file": None,
                    }
                },
            )

            chunks = await asyncio.to_thread(
                build_chunks,
                files,
                max_chars=get_current_max_chars(),
                chunk_lines=INDEX_CHUNK_LINES,
                overlap=INDEX_CHUNK_OVERLAP,
                max_chunks=INDEX_MAX_CHUNKS,
            )

            if not chunks:
                raise RuntimeError(
                    "No embeddable code chunks were produced. "
                    "The repository may contain only minified or generated files."
                )

            await repository_collection.update_one(
                {"_id": repository["_id"]},
                {
                    "$set": {
                        "chunk_count": len(chunks),
                        "progress.chunks_total": len(chunks),
                        "progress.chunks_done": 0,
                    }
                },
            )

            await asyncio.to_thread(delete_repository, repository_id)
            await asyncio.to_thread(
                _embed_and_upsert, repository_id, commit_hash, chunks
            )

            if not await _get_repository(repository_id):
                # The user deleted the repository while it was indexing.
                await asyncio.to_thread(delete_repository, repository_id)
                return

            await _replace_repo_files(repository_id, user_id, files)

            await repository_collection.update_one(
                {"_id": repository["_id"]},
                {
                    "$set": {
                        "status": "ready",
                        "error": None,
                        "embedding_model": embedding_model,
                        "file_count": len(files),
                        "chunk_count": len(chunks),
                        "indexed_at": datetime.utcnow(),
                        "progress.current_file": None,
                        "progress.chunks_done": len(chunks),
                    }
                },
            )

        except Exception as exc:
            logger.exception("Repository indexing failed for %s", repository_id)

            try:
                await repository_collection.update_one(
                    {"_id": repository["_id"]},
                    {
                        "$set": {
                            "status": "failed",
                            "error": str(exc)[:2000],
                            "progress.current_file": None,
                        }
                    },
                )
            except Exception:
                logger.exception("Could not mark repository as failed.")

        finally:
            if repo_path:
                await asyncio.to_thread(cleanup_repo, repo_path)
