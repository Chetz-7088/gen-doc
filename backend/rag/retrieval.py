"""Semantic retrieval over the embedded Qdrant collection."""

from config.settings import (
    CHAT_MAX_CHUNKS_PER_FILE,
    CHAT_MAX_CONTEXT_CHARS,
    CHAT_TOP_K,
)
from rag.embeddings import OllamaEmbedder
from rag.vector_store import search


SNIPPET_CHARS = 600


def _group_hits(hits, max_per_file):
    grouped = {}

    for hit in hits:
        path = hit.get("path")

        if not path:
            continue

        bucket = grouped.setdefault(path, [])

        if len(bucket) < max_per_file:
            bucket.append(hit)

    return sorted(
        grouped.values(),
        key=lambda group: max(hit["score"] for hit in group),
        reverse=True,
    )


def build_context(hits, max_chars: int = CHAT_MAX_CONTEXT_CHARS):
    """Turn ranked hits into a prompt context block and citation list."""
    blocks = []
    citations = []
    used = 0

    for hit in hits:
        text = hit.get("text") or ""

        if not text:
            continue

        path = hit.get("path") or "unknown"
        start = hit.get("start_line") or 1
        end = hit.get("end_line") or start
        language = hit.get("language") or "text"

        block = (
            f'<chunk path="{path}" lines="{start}-{end}" language="{language}">\n'
            f"{text}\n"
            f"</chunk>"
        )

        if used + len(block) > max_chars:
            if blocks:
                break

            # Always keep at least one chunk so the model has some grounding.
            block = block[:max_chars]

        blocks.append(block)
        used += len(block)
        citations.append(
            {
                "path": path,
                "language": language,
                "start_line": start,
                "end_line": end,
                "score": round(float(hit.get("score") or 0), 4),
                "snippet": text[:SNIPPET_CHARS],
            }
        )

    return "\n\n".join(blocks), citations


def retrieve(repository_id: str, query: str):
    """Embed a question and return (context, citations)."""
    embedder = OllamaEmbedder()

    try:
        vector = embedder.embed_query(query)
    finally:
        embedder.close()

    hits = search(repository_id, vector, CHAT_TOP_K)
    groups = _group_hits(hits, CHAT_MAX_CHUNKS_PER_FILE)
    flat_hits = [hit for group in groups for hit in group]

    return build_context(flat_hits)


def search_files(repository_id: str, query: str, limit: int = 8):
    """Return file-level search results for the manual search endpoint."""
    embedder = OllamaEmbedder()

    try:
        vector = embedder.embed_query(query)
    finally:
        embedder.close()

    hits = search(repository_id, vector, max(limit * 4, limit))
    groups = _group_hits(hits, CHAT_MAX_CHUNKS_PER_FILE)

    results = []

    for group in groups[:limit]:
        best = group[0]

        results.append(
            {
                "path": best.get("path"),
                "language": best.get("language") or "text",
                "score": round(float(best.get("score") or 0), 4),
                "matches": [
                    {
                        "start_line": hit.get("start_line"),
                        "end_line": hit.get("end_line"),
                        "score": round(float(hit.get("score") or 0), 4),
                        "snippet": (hit.get("text") or "")[:SNIPPET_CHARS],
                    }
                    for hit in group
                ],
            }
        )

    return results
