"""Embedding providers for repository indexing and retrieval."""

from __future__ import annotations

import time
from typing import Sequence

import httpx

from config.settings import (
    EMBED_DIMENSIONS,
    EMBED_MAX_CHARS,
    EMBED_MODEL,
    EMBED_PROVIDER,
    GEMINI_API_KEY,
    GEMINI_EMBED_BATCH_SIZE,
    GEMINI_EMBED_DIMENSIONS,
    GEMINI_EMBED_MAX_CHARS,
    GEMINI_EMBED_MODEL,
    GEMINI_EMBED_TIMEOUT,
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


class BaseEmbedder:
    provider: str = ""
    model: str = ""
    dimensions: int | None = None
    max_chars: int = EMBED_MAX_CHARS

    def close(self):
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()

    def check_available(self) -> None:
        raise NotImplementedError

    def embed_documents(self, texts: Sequence[str]):
        raise NotImplementedError

    def embed_query(self, text: str):
        raise NotImplementedError


class OllamaEmbedder(BaseEmbedder):
    """Embeddings via a local/remote Ollama instance."""

    provider = "ollama"

    def __init__(
        self,
        base_url: str = OLLAMA_BASE_URL,
        model: str = OLLAMA_EMBED_MODEL,
        max_chars: int = OLLAMA_EMBED_MAX_CHARS,
        timeout: float = OLLAMA_EMBED_TIMEOUT,
        dimensions: int | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.max_chars = max_chars
        self.dimensions = dimensions
        self._client = httpx.Client(timeout=timeout)

    def close(self):
        self._client.close()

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
            item.get("name", "")
            for item in (response.json().get("models") or [])
            if isinstance(item, dict)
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
        self.dimensions = dimensions

        for index, vector in enumerate(embeddings):
            if not isinstance(vector, list) or len(vector) != dimensions:
                raise EmbeddingError(
                    f"Ollama returned an invalid embedding at index {index}."
                )

        return embeddings

    def embed_documents(self, texts):
        if not texts:
            return []

        prepared = [f"{DOCUMENT_PREFIX}{text}" for text in texts]
        return self._post(prepared)

    def embed_query(self, text: str):
        prepared = f"{QUERY_PREFIX}{text}"
        vectors = self._post([prepared])

        if not vectors:
            raise EmbeddingError("Ollama returned no embedding for the query.")

        return vectors[0]


class GeminiEmbedder(BaseEmbedder):
    """Embeddings via the Google Gemini embeddings API."""

    provider = "gemini"

    def __init__(
        self,
        api_key: str | None = GEMINI_API_KEY,
        model: str = GEMINI_EMBED_MODEL,
        max_chars: int = GEMINI_EMBED_MAX_CHARS,
        timeout: float = GEMINI_EMBED_TIMEOUT,
        dimensions: int = GEMINI_EMBED_DIMENSIONS,
        batch_size: int = GEMINI_EMBED_BATCH_SIZE,
    ):
        self.api_key = api_key
        self.model = model
        self.max_chars = max_chars
        self.timeout = timeout
        self.dimensions = dimensions
        self.batch_size = max(1, batch_size)
        self._client = None

    def _get_client(self):
        if self._client is not None:
            return self._client

        if not self.api_key:
            raise EmbeddingError(
                "GEMINI_API_KEY is not configured. Add it to backend/.env or set EMBED_PROVIDER=ollama."
            )

        try:
            from google import genai  # type: ignore
        except Exception as exc:
            raise EmbeddingError(
                "Gemini embeddings require the google-genai package. Install backend dependencies."
            ) from exc

        try:
            self._client = genai.Client(api_key=self.api_key)
        except Exception as exc:
            raise EmbeddingError(f"Could not initialize Gemini client: {exc}") from exc

        return self._client

    def close(self):
        client = self._client
        self._client = None
        if client is not None:
            try:
                close = getattr(client, "close", None)
                if callable(close):
                    close()
            except Exception:
                pass

    def check_available(self) -> None:
        # Perform a tiny embedding request to validate key/model access.
        self.embed_query("ping")

    def _embed_batch(self, texts, task_type: str):
        client = self._get_client()
        model_name = self.model if self.model.startswith("models/") else f"models/{self.model}"

        # Try google-genai SDK first.
        last_exc = None
        try:
            from google.genai import types  # type: ignore

            config = types.EmbedContentConfig(
                task_type=task_type,
                output_dimensionality=self.dimensions,
            )
            try:
                result = client.models.embed_content(
                    model=model_name,
                    contents=list(texts),
                    config=config,
                )
            except TypeError:
                # Older/newer SDK signature fallback.
                result = client.models.embed_content(
                    model=model_name,
                    contents=list(texts),
                )

            embeddings = getattr(result, "embeddings", None) or []
            vectors = [list(getattr(e, "values", None) or []) for e in embeddings]
            if vectors and all(vectors):
                return vectors
        except Exception as exc:
            # Fall through to HTTP API; keep original error if HTTP also fails.
            last_exc = exc

        # HTTP fallback (Generative Language API) for compatibility.
        url = f"https://generativelanguage.googleapis.com/v1beta/{model_name}:batchEmbedContents"
        payload = {
            "requests": [
                {
                    "model": model_name,
                    "content": {"parts": [{"text": text}]},
                    "taskType": task_type,
                    "outputDimensionality": self.dimensions,
                }
                for text in texts
            ]
        }

        try:
            with httpx.Client(timeout=self.timeout) as http:
                response = http.post(url, params={"key": self.api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
            embeddings = data.get("embeddings") or []
            vectors = [item.get("values") or [] for item in embeddings]
            if vectors and all(vectors):
                return vectors
            raise EmbeddingError("Gemini returned an unexpected embedding response.")
        except httpx.HTTPStatusError as exc:
            detail = (exc.response.text or "").strip()[:500]
            raise EmbeddingError(
                f"Gemini embedding request failed ({exc.response.status_code})"
                + (f": {detail}" if detail else ".")
            ) from exc
        except httpx.RequestError as exc:
            raise EmbeddingError(f"Could not reach Gemini embeddings API: {exc}") from exc
        except EmbeddingError:
            raise
        except Exception as exc:
            if last_exc is not None:
                raise EmbeddingError(f"Gemini embedding request failed: {last_exc}") from last_exc
            raise EmbeddingError(f"Gemini embedding request failed: {exc}") from exc

    def _embed(self, texts, task_type: str):
        if not texts:
            return []

        vectors = []
        for offset in range(0, len(texts), self.batch_size):
            batch = list(texts[offset : offset + self.batch_size])
            attempt = 0
            while True:
                try:
                    batch_vectors = self._embed_batch(batch, task_type)
                    break
                except EmbeddingError as exc:
                    message = str(exc).lower()
                    # Retry transient/rate-limit issues.
                    if attempt < 3 and any(
                        token in message
                        for token in ["429", "rate", "quota", "timeout", "unavailable", "503", "resource_exhausted"]
                    ):
                        attempt += 1
                        time.sleep(min(2 ** attempt, 8))
                        continue
                    # If a single oversized input fails, truncate and retry.
                    if len(batch) == 1 and len(batch[0]) > _MIN_TRUNCATE_CHARS and "dimension" not in message:
                        batch = [batch[0][: len(batch[0]) // 2]]
                        continue
                    if len(batch) > 1 and ("too" in message or "limit" in message or "size" in message):
                        middle = len(batch) // 2
                        batch_vectors = self._embed(batch[:middle], task_type) + self._embed(batch[middle:], task_type)
                        vectors.extend(batch_vectors)
                        batch_vectors = None
                        break
                    raise

            if batch_vectors is None:
                continue

            if len(batch_vectors) != len(batch):
                raise EmbeddingError("Gemini returned an unexpected number of embeddings.")

            for vector in batch_vectors:
                if not isinstance(vector, list) or not vector:
                    raise EmbeddingError("Gemini returned an invalid embedding vector.")

            vectors.extend(batch_vectors)

        dim = len(vectors[0])
        self.dimensions = dim
        for index, vector in enumerate(vectors):
            if len(vector) != dim:
                raise EmbeddingError(f"Gemini returned an inconsistent embedding at index {index}.")

        return vectors

    def embed_documents(self, texts):
        prepared = [text for text in texts]
        return self._embed(prepared, task_type="RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str):
        vectors = self._embed([text], task_type="RETRIEVAL_QUERY")
        if not vectors:
            raise EmbeddingError("Gemini returned no embedding for the query.")
        return vectors[0]


def get_embedder() -> BaseEmbedder:
    provider = (EMBED_PROVIDER or "gemini").strip().lower()

    if provider == "ollama":
        return OllamaEmbedder(
            base_url=OLLAMA_BASE_URL,
            model=OLLAMA_EMBED_MODEL,
            max_chars=OLLAMA_EMBED_MAX_CHARS,
            timeout=OLLAMA_EMBED_TIMEOUT,
        )

    return GeminiEmbedder(
        api_key=GEMINI_API_KEY,
        model=GEMINI_EMBED_MODEL,
        max_chars=GEMINI_EMBED_MAX_CHARS,
        timeout=GEMINI_EMBED_TIMEOUT,
        dimensions=GEMINI_EMBED_DIMENSIONS,
        batch_size=GEMINI_EMBED_BATCH_SIZE,
    )


def get_current_embedding_model() -> str:
    return EMBED_MODEL


def get_current_max_chars() -> int:
    return EMBED_MAX_CHARS


def get_current_dimensions() -> int:
    return EMBED_DIMENSIONS
