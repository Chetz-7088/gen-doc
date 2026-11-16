"""Chat generation against Groq (default) or a local Ollama model."""

import json
from typing import Iterator

import httpx
from groq import Groq

from ai.utils.rate_limit import estimate_tokens, rate_limiter, retry_with_backoff
from config.settings import (
    CHAT_MAX_TOKENS,
    CHAT_MODEL,
    CHAT_PROVIDER,
    GROQ_API_KEY,
    GROQ_MODEL,
    OLLAMA_BASE_URL,
    OLLAMA_CHAT_MODEL,
)


groq_client = Groq(api_key=GROQ_API_KEY)

_OLLAMA_TIMEOUT = httpx.Timeout(connect=10.0, read=300.0, write=30.0, pool=10.0)


class ChatCompletionError(RuntimeError):
    pass


def _estimate_request(messages) -> int:
    return estimate_tokens(*(message.get("content", "") for message in messages)) + CHAT_MAX_TOKENS


def _groq_model() -> str:
    return CHAT_MODEL or GROQ_MODEL


def _check_provider() -> None:
    if CHAT_PROVIDER not in ("groq", "ollama"):
        raise ChatCompletionError(
            f"Unsupported CHAT_PROVIDER '{CHAT_PROVIDER}'. Use 'groq' or 'ollama'."
        )

    if CHAT_PROVIDER == "groq" and not GROQ_API_KEY:
        raise ChatCompletionError(
            "GROQ_API_KEY is not configured. Add it to backend/.env or set CHAT_PROVIDER=ollama."
        )


def _groq_stream(messages) -> Iterator[str]:
    stream = groq_client.chat.completions.create(
        model=_groq_model(),
        messages=messages,
        temperature=0.2,
        max_tokens=CHAT_MAX_TOKENS,
        stream=True,
    )

    for chunk in stream:
        choices = getattr(chunk, "choices", None)

        if not choices:
            continue

        delta = getattr(choices[0], "delta", None)
        content = getattr(delta, "content", None) if delta else None

        if content:
            yield content


def _ollama_stream(messages) -> Iterator[str]:
    url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"
    payload = {
        "model": OLLAMA_CHAT_MODEL,
        "messages": messages,
        "stream": True,
        "options": {
            "temperature": 0.2,
            "num_predict": CHAT_MAX_TOKENS,
        },
    }

    try:
        with httpx.Client(timeout=_OLLAMA_TIMEOUT) as client:
            with client.stream("POST", url, json=payload) as response:
                response.raise_for_status()

                for line in response.iter_lines():
                    if not line:
                        continue

                    data = json.loads(line)
                    message = data.get("message") or {}
                    content = message.get("content")

                    if content:
                        yield content

                    if data.get("done"):
                        break
    except httpx.RequestError as exc:
        raise ChatCompletionError(
            f"Could not reach Ollama at {OLLAMA_BASE_URL}: {exc}"
        ) from exc
    except httpx.HTTPStatusError as exc:
        detail = (exc.response.text or "").strip()[:400]
        raise ChatCompletionError(
            f"Ollama chat request failed ({exc.response.status_code})"
            + (f": {detail}" if detail else ".")
        ) from exc


def stream_chat_completion(messages) -> Iterator[str]:
    """Yield answer tokens. Blocking; call from a worker thread."""
    _check_provider()

    estimated = _estimate_request(messages)
    rate_limiter.wait_for(estimated)

    try:
        if CHAT_PROVIDER == "ollama":
            yield from _ollama_stream(messages)
        else:
            yield from _groq_stream(messages)
    finally:
        rate_limiter.record(estimated)


def generate_chat_completion(messages) -> str:
    """Non-streaming completion. Blocking; call from a worker thread."""
    _check_provider()

    estimated = _estimate_request(messages)
    rate_limiter.wait_for(estimated)

    def _call():
        if CHAT_PROVIDER == "ollama":
            url = f"{OLLAMA_BASE_URL.rstrip('/')}/api/chat"
            payload = {
                "model": OLLAMA_CHAT_MODEL,
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": 0.2,
                    "num_predict": CHAT_MAX_TOKENS,
                },
            }

            with httpx.Client(timeout=_OLLAMA_TIMEOUT) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()

            return ((data.get("message") or {}).get("content") or "").strip()

        response = groq_client.chat.completions.create(
            model=_groq_model(),
            messages=messages,
            temperature=0.2,
            max_tokens=CHAT_MAX_TOKENS,
        )

        return (response.choices[0].message.content or "").strip()

    try:
        result = retry_with_backoff(_call)
    except httpx.HTTPStatusError as exc:
        detail = (exc.response.text or "").strip()[:400]
        raise ChatCompletionError(
            f"Chat request failed ({exc.response.status_code})"
            + (f": {detail}" if detail else ".")
        ) from exc
    except httpx.RequestError as exc:
        raise ChatCompletionError(f"Chat request failed: {exc}") from exc
    finally:
        rate_limiter.record(estimated)

    if not result:
        raise ChatCompletionError("The model returned an empty answer.")

    return result
