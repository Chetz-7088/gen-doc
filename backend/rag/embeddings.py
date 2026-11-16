"""Embeddings via a local Ollama instance."""

import httpx

from config.settings import (
    OLLAMA_BASE_URL,
    OLLAMA_EMBED_MAX_CHARS,
    OLLAMA_EMBED_MODEL,
    OLLAMA_EMBED_TIMEOUT,
)


DOCUMENT_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "

_MIN_TRUNCATE_CHARS = 200


class EmbeddingError(RuntimeError):
    """Raised when the embedding provider cannot produce vectors."""


class OllamaEmbedder:
    """Small wrapper around Ollama's ``/api/embed`` endpoint."""

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_EMBED_MODEL,
        max_chars: int = OLLAMA_EMBED_MAX_CHARS,
        timeout: float = OLLAMA_EMBED_TIMEOUT,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_chars = max_chars
        self._client = httpx.Client(timeout=timeout)

    def close(self):
        self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

    def check_available(self) -> None:
        """Verify Ollama is reachable and the embedding model is installed."""
        try:
            response = self._client.get(f"{self.base_url}/api/tags")
            response.raise_for_status()
        except httpx.RequestError as exc:
            raise EmbeddingError(
                f"Could not reach Ollama at {self.base_url}. "
                "Start Ollama and try again."
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise EmbeddingError(
                f"Ollama returned {exc.response.status_code} when listing models."
            ) from exc

        names = {
            model.get("name", "")
            for model in (response.json().get("models") or [])
            if isinstance(model, dict)
        }

        if not any(
            name == self.model or name.startswith(f"{self.model}:")
            for name in names
        ):
            raise EmbeddingError(
                f"Ollama model '{self.model}' is not installed. "
                f"Run: ollama pull {self.model}"
            )

    def _post(self, texts):
        url = f"{self.base_url}/api/embed"

        try:
            response = self._client.post(
                url,
                json={"model": self.model, "input": texts},
            )
        except httpx.RequestError as exc:
            raise EmbeddingError(
                f"Could not reach Ollama at {self.base_url}: {exc}"
            ) from exc

        if response.status_code in (400, 500) and "context" in response.text.lower():
            # A chunk that is still too long is split/truncated and retried so
            # one noisy file cannot fail the whole repository.
            if len(texts) > 1:
                middle = len(texts) // 2
                return self._post(texts[:middle]) + self._post(texts[middle:])

            text = texts[0]

            if len(text) > _MIN_TRUNCATE_CHARS:
                return self._post([text[: len(text) // 2]])

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = (response.text or "").strip()[:500]
            raise EmbeddingError(
                f"Ollama embedding request failed ({response.status_code})"
                + (f": {detail}" if detail else ".")
            ) from exc

        data = response.json()
        embeddings = data.get("embeddings")

        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise EmbeddingError("Ollama returned an unexpected embedding response.")

        if not embeddings or not embeddings[0]:
            raise EmbeddingError("Ollama returned an empty embedding.")

        dimensions = len(embeddings[0])

        if any(len(vector) != dimensions for vector in embeddings):
            raise EmbeddingError("Ollama returned inconsistent vector dimensions.")

        return embeddings

    def embed_documents(self, texts):
        # Chunking already caps each chunk at ``max_chars``. Keep the prefix
        # intact instead of truncating the tail of the code.
        prepared = [DOCUMENT_PREFIX + text for text in texts]

        return self._post(prepared)

    def embed_query(self, query: str):
        return self._post([QUERY_PREFIX + query.strip()])[0]
