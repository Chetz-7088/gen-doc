import requests
import re

from ai.prompts.repo_prompts import (
    build_file_summary_prompt,
    build_repo_summary_prompt
)

from ai.utils.chunking import chunk_file_content

OLLAMA_URL = "http://10.254.53.46:11434/api/generate"

MODEL = "llama3.2:latest"


def generate_ai_response(prompt):

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,
            "num_predict": 500
        }
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=120
    )

    data = response.json()

    cleaned_response = re.sub(
        r"<think>.*?</think>",
        "",
        data.get("response", ""),
        flags=re.DOTALL
    ).strip()

    return cleaned_response


def analyze_single_file(path, content):

    chunked_content = chunk_file_content(content)

    prompt = build_file_summary_prompt(
        path,
        chunked_content
    )

    return generate_ai_response(prompt)


def analyze_repository(files):

    file_summaries = []

    for file in files:

        try:

            summary = analyze_single_file(
                file["path"],
                file["content"]
            )

            file_summaries.append(
                f"""
FILE: {file['path']}

SUMMARY:
{summary}

========================
"""
            )

        except Exception as e:

            file_summaries.append(
                f"""
FILE: {file['path']}

SUMMARY:
Error analyzing file: {str(e)}

========================
"""
            )

    combined_summaries = "\n".join(file_summaries)

    final_prompt = build_repo_summary_prompt(
        combined_summaries
    )

    final_analysis = generate_ai_response(
        final_prompt
    )

    return {
        "file_summaries": file_summaries,
        "final_analysis": final_analysis
    }