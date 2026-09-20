import re
import ast
import traceback

from google import genai
from config.settings import GEMINI_API_KEY

from groq import Groq
from config.settings import GROQ_API_KEY

from ai.prompts.repo_prompts import (
    build_file_docstring_prompt,
    build_repo_summary_prompt
)

from ai.utils.chunking import chunk_file_content
from ai.utils.file_filters import should_skip_file
from utils.doc_writer import save_documented_file
from utils.html_generator import generate_html

client = genai.Client(api_key=GEMINI_API_KEY)
groq_client = Groq(api_key=GROQ_API_KEY)

MODEL = "gemini-2.5-flash"

def generate_ai_response(prompt):
    
    # response = client.models.generate_content(
    #     model=MODEL,
    #     contents=prompt,
    #     config={
    #         "temperature": 0.2,
    #         "max_output_tokens": 8192
    #     }
    # )
    
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role":"user",
                "content":prompt
            }
        ],
        temperature=0.2,
        # max_output_tokens=8192
        
        # recommeded models:
        # llama-3.3-70b-v~ersatile
        # llama-3.1-8b-instant
        # deepseek-r1-distill-llama-70b
        # qwen/qwen3-32b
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
                ast.parse(documented_code)
            except SyntaxError as e:
                raise Exception(f"Syntax error in documented code: {e}")
            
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