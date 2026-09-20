from ai.utils.language import get_language_info


def build_file_docstring_prompt(path, content):

    lang = get_language_info(path)

    return f"""
You are a Senior {lang['name']} Software Engineer.

Your job is to rewrite this source code into production-quality documented code.

FILE:
{path}

SOURCE CODE:

{content}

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


def build_repo_summary_prompt(file_summaries):

    return f"""
You are a software architect.

Analyze these file summaries and explain the repository architecture.

FILE SUMMARIES:

{file_summaries}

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