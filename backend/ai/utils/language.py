from pathlib import Path


def _python():
    return {
        "name": "Python",
        "doc_style": (
            "- Add a module-level docstring (\"\"\" ... \"\"\") at the top of the file.\n"
            "- Every class MUST have a docstring directly below its declaration.\n"
            "- Every function / method MUST have a Google-style docstring.\n"
            "- Include Args, Returns and Raises sections wherever applicable.\n"
            "- Keep short inline notes as # comments."
        ),
        "output_rule": "Return ONLY valid Python source code.",
        "is_python": True,
    }


def _jsdoc(name):
    return {
        "name": name,
        "doc_style": (
            "- Add a file-level JSDoc block comment (/** ... */) at the top describing the module/file purpose.\n"
            "- Every class MUST have a JSDoc block comment (/** ... */) directly above it.\n"
            "- Every function / method MUST have a JSDoc block comment (/** ... */) directly above it.\n"
            "- Use @param, @returns, @throws (or @exception) and @example tags wherever applicable.\n"
            "- Keep short inline notes as // comments."
        ),
        "output_rule": f"Return ONLY valid {name} source code.",
        "is_python": False,
    }


def _line_comments(name, symbol):
    return {
        "name": name,
        "doc_style": (
            f"- Add a file-level comment block at the top using {symbol} comments describing the file purpose.\n"
            f"- Every class / struct / type MUST have a documentation comment ({symbol} ...) directly above it.\n"
            f"- Every function / method MUST have a documentation comment ({symbol} ...) directly above it.\n"
            f"- Describe parameters, return values and any errors wherever applicable.\n"
            f"- Keep short inline notes as {symbol} comments."
        ),
        "output_rule": f"Return ONLY valid {name} source code.",
        "is_python": False,
    }


EXTENSION_CONFIG = {
    ".py": _python(),
    ".ts": _jsdoc("TypeScript"),
    ".tsx": _jsdoc("TypeScript (TSX/React)"),
    ".mts": _jsdoc("TypeScript"),
    ".cts": _jsdoc("TypeScript"),
    ".js": _jsdoc("JavaScript"),
    ".jsx": _jsdoc("JavaScript (JSX/React)"),
    ".mjs": _jsdoc("JavaScript"),
    ".cjs": _jsdoc("JavaScript"),
    ".java": _jsdoc("Java"),
    ".kt": _jsdoc("Kotlin"),
    ".kts": _jsdoc("Kotlin"),
    ".cs": _jsdoc("C#"),
    ".php": _jsdoc("PHP"),
    ".scala": _jsdoc("Scala"),
    ".swift": _jsdoc("Swift"),
    ".c": _jsdoc("C"),
    ".h": _jsdoc("C"),
    ".cpp": _jsdoc("C++"),
    ".hpp": _jsdoc("C++"),
    ".cc": _jsdoc("C++"),
    ".cxx": _jsdoc("C++"),
    ".go": _line_comments("Go", "//"),
    ".rs": _line_comments("Rust", "///"),
    ".rb": _line_comments("Ruby", "#"),
    ".sh": _line_comments("Shell", "#"),
    ".bash": _line_comments("Shell", "#"),
    ".zsh": _line_comments("Shell", "#"),
    ".css": _jsdoc("CSS"),
    ".scss": _line_comments("SCSS", "//"),
    ".less": _line_comments("Less", "//"),
    ".yml": _line_comments("YAML", "#"),
    ".yaml": _line_comments("YAML", "#"),
    ".toml": _line_comments("TOML", "#"),
    ".sql": _line_comments("SQL", "--"),
    ".pl": _line_comments("Perl", "#"),
    ".lua": _line_comments("Lua", "--"),
    ".vue": _jsdoc("Vue (TypeScript template)"),
    ".svelte": _jsdoc("Svelte"),
}


DEFAULT_LANGUAGE = {
    "name": "the file's language",
    "doc_style": (
        "- Identify the programming language from the source code and keep it EXACTLY as-is.\n"
        "- Add documentation using that language's idiomatic comment / doc-comment syntax.\n"
        "- Every class and function / method MUST have a documentation comment above it.\n"
        "- Describe parameters, return values and raised/handled errors wherever applicable.\n"
        "- Keep existing comments and improve poor ones when appropriate."
    ),
    "output_rule": "Return ONLY valid source code in the same language as the input file.",
    "is_python": False,
}


def get_language_info(path):
    ext = Path(str(path).lower()).suffix
    return EXTENSION_CONFIG.get(ext) or DEFAULT_LANGUAGE


def is_python_file(path):
    return get_language_info(path)["is_python"] is True


def validate_documented_code(path, code):
    import ast

    if is_python_file(path):
        ast.parse(code)
    elif not code.strip():
        raise ValueError("Documented output is empty.")