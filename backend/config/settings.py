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