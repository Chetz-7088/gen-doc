import re
import traceback

from groq import Groq
from config.settings import GROQ_API_KEY, GROQ_MODEL

from ai.prompts.repo_prompts import (
    build_file_docstring_prompt,
    build_repo_summary_prompt
)

from ai.utils.chunking import chunk_file_content
from ai.utils.language import validate_documented_code
from ai.utils.file_filters import should_skip_file
from utils.doc_writer import save_documented_file
from utils.html_generator import generate_html

groq_client = Groq(api_key=GROQ_API_KEY)

def generate_ai_response(prompt):
    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )
    
    text = response.choices[0].message.content or ""
    
    cleaned_response = re.sub(
        r"```[a-zA-Z]*",
        "",
        text
    )
    
    cleaned_response = cleaned_response.replace("```", "").strip()

    return cleaned_response


def generate_docstring_file(path, content):

    chunked_content = chunk_file_content(content)

    prompt = build_file_docstring_prompt(
        path,
        chunked_content
    )

    return generate_ai_response(prompt)


def analyze_repository(report_id, files):

    documented_files = []
    
    repo_inputs = []

    for file in files:

        try:

            if should_skip_file(file["path"]):
                continue

            documented_code = generate_docstring_file(
                file["path"],
                file["content"]
            )
            
            try:
                validate_documented_code(
                    file["path"],
                    documented_code
                )
            except (SyntaxError, ValueError) as e:
                raise Exception(f"Invalid documented code: {e}")
            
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
            
            repo_inputs.append(
                f"""
FILE: {file['path']}

DOCUMENTED SOURCE:
{documented_code}

========================
"""
            )

        except Exception as e:
            print(traceback.format_exc())

            documented_files.append({
                "path": file["path"],
                "status": "failed",
                "error": str(e)
            })

    combined_files = "\n".join(repo_inputs)

    final_prompt = build_repo_summary_prompt(
        combined_files
    )

    final_analysis = generate_ai_response(
        final_prompt
    )

    return {
        "documented_files": documented_files,
        "final_analysis": final_analysis
    }