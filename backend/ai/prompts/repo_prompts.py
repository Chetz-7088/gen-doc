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


def build_analysis_system_prompt(tree_text):
    return f"""
You are a software architect.

Analyze the chunk analysis reports provided and produce the final consolidated
repository architecture documentation.

REPOSITORY FILE TREE (ground truth — every path below exists):
{tree_text}

The chunk analysis reports are the ONLY evidence available. Base every claim on
them and on the file tree. Never invent files, paths, directories, modules or
endpoints that are not present in the tree.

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


def build_analysis_user_prompt(analysis_reports):
    return (
        "CHUNK ANALYSIS REPORTS:\n\n"
        + "\n\n---\n\n".join(str(report) for report in analysis_reports)
    )


def build_analysis_chunk_system_prompt(tree_text):
    return f"""
You are a software architect analyzing a subset of a repository.

The full repository file tree is provided below as ground truth. It lists every
file in the repository. Analyze ONLY the files given in the user message, which
are a subset of this tree. Never invent files, paths, directories, modules or
endpoints that are not present in the tree.

REPOSITORY FILE TREE (ground truth):
{tree_text}

For each file provided, report in markdown:

- **FILE**: `path`
  - **Purpose**: 1-2 sentences
  - **Key symbols**: classes/functions/variables that matter
  - **Dependencies**: files/imports it relies on (only those visible in the tree)
  - **APIs/endpoints**: HTTP routes, CLI commands, exports (if any)
  - **Data**: models/schemas/state touched

Then add a short **Relationships** section describing how the files in this
chunk connect to each other, and which other files (by path, from the tree) they
likely depend on.

Be precise and concise. Base every claim on the provided file contents or the
tree. Never guess about code you have not seen.
"""


def build_analysis_chunk_user_prompt(files):
    blocks = [
        f"FILE: {file.get('path', 'unknown')}\n\n{file.get('content', '')}"
        for file in files
    ]

    return "FILE SUMMARIES (subset of the repository):\n\n" + "\n\n---\n\n".join(blocks)


def build_analysis_merge_system_prompt(tree_text):
    return f"""
You are a software architect consolidating overlapping chunk analysis reports
for one repository.

REPOSITORY FILE TREE (ground truth):
{tree_text}

Merge the two reports below into one cohesive markdown report. Keep every
per-file entry, deduplicate relationships and preserve all facts. Do not invent
details about files that are not described in the reports.
"""


def build_analysis_merge_user_prompt(reports):
    return (
        "CHUNK ANALYSIS REPORTS TO MERGE:\n\n"
        + "\n\n---\n\n".join(str(report) for report in reports)
    )