def build_file_docstring_prompt(path, content):

    return f"""
You are a Senior Python Software Engineer.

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
- Preserve formatting whenever possible.
- Never remove logic.
- Never rename variables.
- Never change behavior.

Documentation requirements:

1. Add a module docstring.
2. Every class MUST have a Google-style docstring.
3. Every function MUST have a Google-style docstring.
4. Every async function MUST have a Google-style docstring.
5. Every public method MUST have a docstring.
6. Add Args, Returns and Raises sections whenever applicable.
7. Explain WHY the function exists, not only WHAT it does.
8. Keep existing comments.
9. Improve poor comments when appropriate.

Output requirements:

Return ONLY valid Python source code.

Do not wrap in markdown.

Do not explain anything outside the code.

The returned file must compile successfully.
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