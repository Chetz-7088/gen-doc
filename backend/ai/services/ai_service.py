import re
import traceback

from groq import Groq
from config.settings import GROQ_API_KEY, GROQ_MODEL, AI_SUMMARY_MAX_TOKENS

from ai.prompts.repo_prompts import (
    build_analysis_system_prompt,
    build_analysis_user_prompt,
    build_documentation_system_prompt,
    build_documentation_user_prompt,
)

from ai.utils.chunking import chunk_file_content
from ai.utils.language import validate_documented_code
from ai.utils.file_filters import should_skip_file
from ai.utils.rate_limit import estimate_tokens, rate_limiter, retry_with_backoff
from utils.doc_writer import save_documented_file
from utils.html_generator import generate_html

groq_client = Groq(api_key=GROQ_API_KEY)


def _clean_response(text: str) -> str:
    cleaned_response = re.sub(r"```[a-zA-Z]*", "", text)
    cleaned_response = cleaned_response.replace("```", "").strip()

    return cleaned_response


def _retry_after_getter(error):
    headers = getattr(error, "headers", None) or {}

    raw = headers.get("retry-after")

    if raw:
        try:
            return float(raw)
        except (TypeError, ValueError):
            return None

    return None


def generate_ai_response(system_prompt, user_prompt):
    estimated = estimate_tokens(system_prompt, user_prompt) * 2

    def _call():
        return groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

    rate_limiter.wait_for(estimated)

    response = retry_with_backoff(
        _call,
        retry_after_getter=_retry_after_getter,
    )

    if getattr(response, "usage", None) is not None:
        total_tokens = getattr(response.usage, "total_tokens", None)

        if total_tokens:
            rate_limiter.record(total_tokens)

    text = response.choices[0].message.content or ""

    return _clean_response(text)


def generate_docstring_file(path, content):
    chunked_content = chunk_file_content(content)

    system_prompt = build_documentation_system_prompt(path)
    user_prompt = build_documentation_user_prompt(path, chunked_content)

    return generate_ai_response(system_prompt, user_prompt)


def document_file(path, content):
    """Document a single file. Returns summary dict or raises."""
    if should_skip_file(path):
        return None

    documented_code = generate_docstring_file(path, content)

    try:
        validate_documented_code(path, documented_code)
    except (SyntaxError, ValueError) as e:
        raise Exception(f"Invalid documented code: {e}")

    return {
        "content": documented_code,
    }


def generate_architecture_analysis(files_data):
    """One-off repo-level architecture analysis from the documented files."""
    system_prompt = build_analysis_system_prompt()
    user_prompt = build_analysis_user_prompt(files_data, AI_SUMMARY_MAX_TOKENS)

    return generate_ai_response(system_prompt, user_prompt)


def analyze_repository(report_id, files):
    """Legacy entrypoint kept for compatibility; per-file + single summary.

    Modern flow lives in services.report_service, which calls document_file
    per file and updates the DB incrementally, then runs the summary analysis
    on demand via generate_architecture_analysis.
    """
    documented_files = []
    repo_inputs = []

    for file in files:
        try:
            result = document_file(file["path"], file["content"])

            if result is None:
                continue

            documented_code = result["content"]

            saved_path = save_documented_file(
                report_id,
                file["path"],
                documented_code
            )

            html_path = generate_html(saved_path)

            documented_files.append({
                "path": file["path"],
                "status": "completed",
                "source_path": saved_path,
                "html_path": html_path,
                "content": documented_code
            })

            repo_inputs.append({
                "path": file["path"],
                "content": documented_code,
            })

        except Exception as e:
            print(traceback.format_exc())

            documented_files.append({
                "path": file["path"],
                "status": "failed",
                "error": str(e)
            })

    final_analysis = generate_architecture_analysis(repo_inputs) if repo_inputs else ""

    return {
        "documented_files": documented_files,
        "final_analysis": final_analysis
    }