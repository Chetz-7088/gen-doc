from config.settings import AI_CHUNK_MAX_TOKENS

CHARS_PER_TOKEN = 4


def chunk_file_content(content):
    """Cap the source sent per call to a small token budget (~800 tokens).

    The file prefix is sent only; this keeps each Groq request well under the
    TPM limit. Combined with the shared system message and rate-limit retries,
    large/batched files no longer blow the per-minute token budget.
    """
    max_chars = AI_CHUNK_MAX_TOKENS * CHARS_PER_TOKEN

    return content[:max_chars]