from ai.utils.language import get_language_info


def build_documentation_system_prompt(path):
    lang = get_language_info(path)

    return f"""
You are a Senior {lang['name']} Software Engineer.

Your job is to rewrite source code into production-quality documented code.

Requirements:

- Return the COMPLETE file.
- Never truncate the output.
- Preserve all executable code.
- Preserve imports.
- Keep every line in {lang['name']} — do NOT translate, transpile or convert the code to another language.
- Preserve formatting whenever possible.
- Never remove logic.
- Never rename variables.
- Never change behavior.

Documentation requirements:

{lang['doc_style']}

- Keep existing comments.
- Improve poor comments when appropriate.

Output requirements:

{lang['output_rule']}

- Do not wrap the output in markdown code fences.
- Do not explain anything outside the code.
- The returned file must compile successfully.
"""


def build_documentation_user_prompt(path, content):
    return f"""
FILE:
{path}

SOURCE CODE:

{content}
"""


def build_analysis_system_prompt():
    return """
You are a software architect.

Analyze the file summaries provided and explain the repository architecture.

Tasks:
1. Explain overall architecture
2. Explain execution flow
3. Explain file relationships
4. Explain frontend/backend interaction
5. Explain APIs/data flow
6. Detect frameworks/libraries used
7. Generate developer documentation
8. Mention possible improvements

Return detailed markdown.
"""


def build_analysis_user_prompt(file_summaries, total_budget_tokens):
    budget_chars = total_budget_tokens * 4

    combined = []
    used = 0

    for summary in file_summaries:
        block = str(summary["content"] or "")

        if used + len(block) > budget_chars:
            remaining = budget_chars - used

            if remaining > 200:
                combined.append(block[:remaining])

            break

        combined.append(block)
        used += len(block)

    return f"FILE SUMMARIES:\n\n{''.join(combined)}"