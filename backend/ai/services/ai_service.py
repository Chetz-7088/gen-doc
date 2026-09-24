import re
import traceback

from groq import Groq
from config.settings import (
    GROQ_API_KEY,
    GROQ_MODEL,
    AI_SUMMARY_MAX_TOKENS,
    AI_ANALYSIS_CHUNK_TOKENS,
)

from ai.prompts.repo_prompts import (
    build_analysis_chunk_system_prompt,
    build_analysis_chunk_user_prompt,
    build_analysis_merge_system_prompt,
    build_analysis_merge_user_prompt,
    build_analysis_system_prompt,
    build_analysis_user_prompt,
    build_documentation_system_prompt,
    build_documentation_user_prompt,
)

from ai.utils.chunking import (
    CHARS_PER_TOKEN,
    chunk_file_content,
    pack_files_for_analysis,
    prune_tree_to_paths,
    render_tree_text,
    tree_from_paths,
)
from ai.utils.language import validate_documented_code
from ai.utils.file_filters import should_skip_file
from ai.utils.rate_limit import estimate_tokens, rate_limiter, retry_with_backoff
from utils.ai_log import complete_ai_log, fail_ai_log, reset_ai_log, start_ai_log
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


def generate_ai_response(system_prompt, user_prompt, *, report_id=None, phase=None, detail=None):
    estimated = estimate_tokens(system_prompt, user_prompt) * 2

    log_id = None

    if report_id:
        log_id = start_ai_log(
            report_id,
            phase=phase or "request",
            detail=detail or "",
            model=GROQ_MODEL,
            estimated_tokens=estimated,
            prompt=f"SYSTEM PROMPT:\n{system_prompt}\n\nUSER PROMPT:\n{user_prompt}",
        )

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

    try:
        response = retry_with_backoff(
            _call,
            retry_after_getter=_retry_after_getter,
        )
    except Exception as e:
        if log_id:
            fail_ai_log(report_id, log_id, error=e)

        raise

    actual_tokens = None

    if getattr(response, "usage", None) is not None:
        total_tokens = getattr(response.usage, "total_tokens", None)

        if total_tokens:
            actual_tokens = total_tokens
            rate_limiter.record(total_tokens)

    text = response.choices[0].message.content or ""

    if log_id:
        complete_ai_log(report_id, log_id, actual_tokens=actual_tokens, response=text)

    return _clean_response(text)


def generate_docstring_file(path, content, *, report_id=None):
    chunked_content = chunk_file_content(content)

    system_prompt = build_documentation_system_prompt(path)
    user_prompt = build_documentation_user_prompt(path, chunked_content)

    return generate_ai_response(
        system_prompt,
        user_prompt,
        report_id=report_id,
        phase="document",
        detail=path,
    )


def document_file(path, content, *, report_id=None):
    """Document a single file. Returns summary dict or raises."""
    if should_skip_file(path):
        return None

    documented_code = generate_docstring_file(path, content, report_id=report_id)

    try:
        validate_documented_code(path, documented_code)
    except (SyntaxError, ValueError) as e:
        raise Exception(f"Invalid documented code: {e}")

    return {
        "content": documented_code,
    }


def generate_architecture_analysis(files_data, tree=None, *, report_id=None):
    """Map-reduce repo-level architecture analysis from the documented files.

    The repository tree anchors every prompt so the model never invents
    structure. Files are packed into budget-sized chunks; each chunk is
    analyzed in its own call (map), then the chunk reports are merged into a
    single final analysis (reduce) so no file is silently dropped.
    """
    if report_id:
        reset_ai_log(report_id)

    analyzed_paths = [f["path"] for f in files_data if f.get("path")]

    if tree is None:
        tree = tree_from_paths(analyzed_paths)
    else:
        # The full repo tree can be enormous; only the analyzed branches matter
        # for grounding and keep every prompt inside the token budget.
        tree = prune_tree_to_paths(tree, analyzed_paths)

    tree_text = render_tree_text(tree)

    chunk_budget = AI_ANALYSIS_CHUNK_TOKENS * CHARS_PER_TOKEN
    chunks = pack_files_for_analysis(files_data, chunk_budget)

    chunk_analysis = []

    for index, chunk in enumerate(chunks):
        chunk_analysis.append(generate_ai_response(
            build_analysis_chunk_system_prompt(tree_text),
            build_analysis_chunk_user_prompt(chunk),
            report_id=report_id,
            phase="analysis-chunk",
            detail=f"chunk {index + 1}/{len(chunks)} ({len(chunk)} files)",
        ))

    budget_chars = AI_SUMMARY_MAX_TOKENS * CHARS_PER_TOKEN
    reduced = _merge_chunk_reports(
        chunk_analysis,
        tree_text,
        budget_chars,
        report_id=report_id,
    )

    user_prompt = build_analysis_user_prompt(reduced)
    system_prompt = build_analysis_system_prompt(tree_text)

    final_analysis = generate_ai_response(
        system_prompt,
        user_prompt,
        report_id=report_id,
        phase="analysis-final",
        detail=f"consolidating {len(chunks)} chunk report(s)",
    )

    return {
        "final_analysis": final_analysis,
        "chunk_analysis": chunk_analysis,
    }


def _merge_chunk_reports(partials, tree_text, budget_chars, *, report_id=None):
    """Collapse chunk reports until the combined size fits the reduce budget.

    Merges adjacent pairs via a dedicated consolidation call; a single report
    that still exceeds budget after all merges is truncated as a last resort.
    """
    current = partials

    while True:
        total_chars = sum(len(report) for report in current)

        if total_chars <= budget_chars:
            return current

        if len(current) == 1:
            return [current[0][:budget_chars]]

        merged = []

        for i in range(0, len(current), 2):
            pair = current[i:i + 2]

            if len(pair) == 2:
                merged.append(generate_ai_response(
                    build_analysis_merge_system_prompt(tree_text),
                    build_analysis_merge_user_prompt(pair),
                    report_id=report_id,
                    phase="analysis-merge",
                    detail=f"merging {len(pair)} partial reports",
                ))
            else:
                merged.append(pair[0])

        if len(merged) == len(current):
            return current

        current = merged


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
            result = document_file(file["path"], file["content"], report_id=report_id)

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

    result = generate_architecture_analysis(
        repo_inputs,
        report_id=report_id,
    ) if repo_inputs else {"final_analysis": ""}

    return {
        "documented_files": documented_files,
        "final_analysis": result["final_analysis"],
    }