def build_file_summary_prompt(path, content):

    return f"""
You are a senior software engineer.

Analyze this code file.

FILE PATH:
{path}

CODE:
{content}

Tasks:
1. Explain purpose of this file
2. Explain important functions/classes
3. Mention imports/dependencies
4. Explain what this file exports/provides
5. Mention APIs/database usage if any
6. Mention how this file may connect to other files

Return concise markdown.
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