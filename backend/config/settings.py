import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

AI_CHUNK_MAX_TOKENS = int(os.getenv("AI_CHUNK_MAX_TOKENS", "800"))
AI_SUMMARY_MAX_TOKENS = int(os.getenv("AI_SUMMARY_MAX_TOKENS", "2500"))
# Kept small on purpose: code tokenizes far denser than the naive 4 chars/token
# estimate, and Groq's default on_demand tier only allows ~8000 TPM — a single
# oversized analysis chunk would otherwise be rejected before it can run.
AI_ANALYSIS_CHUNK_TOKENS = int(os.getenv("AI_ANALYSIS_CHUNK_TOKENS", "2500"))
AI_TPM_LIMIT = int(os.getenv("AI_TPM_LIMIT", "8000"))
AI_RETRY_ATTEMPTS = int(os.getenv("AI_RETRY_ATTEMPTS", "5"))
AI_RETRY_BASE_DELAY = float(os.getenv("AI_RETRY_BASE_DELAY", "1.0"))
AI_THROTTLE_DELAY = float(os.getenv("AI_THROTTLE_DELAY", "0.4"))

# ---------------------------------------------------------------------------
# Code chat / RAG (all local: Ollama embeddings + embedded Qdrant)
# ---------------------------------------------------------------------------

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://10.254.53.46:11434")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
# nomic-embed-text has a 2048-token window; ~2000 chars stays safely below it.
OLLAMA_EMBED_MAX_CHARS = int(os.getenv("OLLAMA_EMBED_MAX_CHARS", "2000"))
OLLAMA_EMBED_TIMEOUT = float(os.getenv("OLLAMA_EMBED_TIMEOUT", "180"))

# Embedded Qdrant lives on disk. Only one backend process may use it at a time.
QDRANT_PATH = os.getenv("QDRANT_PATH", "./data/qdrant")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "code_chunks_nomic_768_v1")

INDEX_CHUNK_LINES = int(os.getenv("INDEX_CHUNK_LINES", "50"))
INDEX_CHUNK_OVERLAP = int(os.getenv("INDEX_CHUNK_OVERLAP", "10"))
INDEX_EMBED_BATCH_SIZE = int(os.getenv("INDEX_EMBED_BATCH_SIZE", "16"))
INDEX_MAX_FILES = int(os.getenv("INDEX_MAX_FILES", "3000"))
INDEX_MAX_CHUNKS = int(os.getenv("INDEX_MAX_CHUNKS", "15000"))
INDEX_MAX_FILE_BYTES = int(os.getenv("INDEX_MAX_FILE_BYTES", "1000000"))

CHAT_PROVIDER = os.getenv("CHAT_PROVIDER", "groq").strip().lower()
CHAT_MODEL = os.getenv("CHAT_MODEL", GROQ_MODEL)
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5-coder:7b")
CHAT_TOP_K = int(os.getenv("CHAT_TOP_K", "10"))
CHAT_MAX_CHUNKS_PER_FILE = int(os.getenv("CHAT_MAX_CHUNKS_PER_FILE", "2"))
CHAT_MAX_CONTEXT_CHARS = int(os.getenv("CHAT_MAX_CONTEXT_CHARS", "10000"))
CHAT_HISTORY_MESSAGES = int(os.getenv("CHAT_HISTORY_MESSAGES", "6"))
CHAT_MAX_TOKENS = int(os.getenv("CHAT_MAX_TOKENS", "1200"))