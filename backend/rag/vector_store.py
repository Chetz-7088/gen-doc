"""Embedded Qdrant vector store.

The on-disk Qdrant client is a single-writer store. All access is guarded by
one process-wide lock and the application must run with a single uvicorn
worker while this backend is in use.
"""

import threading
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from qdrant_client import QdrantClient, models

from config.settings import QDRANT_COLLECTION, QDRANT_PATH


_lock = threading.RLock()
_client: QdrantClient | None = None


def _get_client() -> QdrantClient:
    global _client

    with _lock:
        if _client is None:
            path = Path(QDRANT_PATH).expanduser().resolve()
            path.mkdir(parents=True, exist_ok=True)
            _client = QdrantClient(path=str(path))

        return _client


def close_client() -> None:
    global _client

    with _lock:
        if _client is not None:
            try:
                _client.close()
            finally:
                _client = None


def ensure_collection(dimensions: int) -> None:
    with _lock:
        client = _get_client()

        if not client.collection_exists(QDRANT_COLLECTION):
            client.create_collection(
                collection_name=QDRANT_COLLECTION,
                vectors_config=models.VectorParams(
                    size=dimensions,
                    distance=models.Distance.COSINE,
                ),
            )
            return

        info = client.get_collection(QDRANT_COLLECTION)
        vectors = info.config.params.vectors
        existing = getattr(vectors, "size", None)

        if existing and existing != dimensions:
            raise RuntimeError(
                f"Qdrant collection '{QDRANT_COLLECTION}' uses {existing} dimensions "
                f"but the embedding model produced {dimensions}. "
                "Delete backend/data/qdrant or set a new QDRANT_COLLECTION."
            )


def _repository_filter(repository_id: str) -> models.Filter:
    return models.Filter(
        must=[
            models.FieldCondition(
                key="repository_id",
                match=models.MatchValue(value=repository_id),
            )
        ]
    )


def delete_repository(repository_id: str) -> None:
    with _lock:
        client = _get_client()

        if not client.collection_exists(QDRANT_COLLECTION):
            return

        client.delete(
            collection_name=QDRANT_COLLECTION,
            points_selector=models.FilterSelector(
                filter=_repository_filter(repository_id)
            ),
            wait=True,
        )


def upsert_chunks(repository_id, commit_hash, chunks, vectors) -> None:
    if not chunks or not vectors:
        return

    ensure_collection(len(vectors[0]))

    points = []

    for chunk, vector in zip(chunks, vectors):
        identity = (
            f"{repository_id}:{commit_hash}:"
            f"{chunk['path']}:{chunk['start_line']}"
        )

        points.append(
            models.PointStruct(
                id=str(uuid5(NAMESPACE_URL, identity)),
                vector=vector,
                payload={
                    "repository_id": repository_id,
                    "commit_hash": commit_hash,
                    "path": chunk["path"],
                    "language": chunk.get("language") or "text",
                    "start_line": chunk["start_line"],
                    "end_line": chunk["end_line"],
                    "text": chunk["text"],
                },
            )
        )

    with _lock:
        _get_client().upsert(
            collection_name=QDRANT_COLLECTION,
            points=points,
            wait=True,
        )


def search(repository_id, vector, limit):
    with _lock:
        client = _get_client()

        if not client.collection_exists(QDRANT_COLLECTION):
            return []

        response = client.query_points(
            collection_name=QDRANT_COLLECTION,
            query=vector,
            query_filter=_repository_filter(repository_id),
            limit=limit,
            with_payload=True,
        )

    return [
        {"score": point.score, **(point.payload or {})}
        for point in response.points
    ]


def count_points(repository_id: str) -> int:
    with _lock:
        client = _get_client()

        if not client.collection_exists(QDRANT_COLLECTION):
            return 0

        result = client.count(
            collection_name=QDRANT_COLLECTION,
            count_filter=_repository_filter(repository_id),
            exact=True,
        )

    return int(result.count)
