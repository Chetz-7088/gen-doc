from pathlib import Path
import ast
import re

from jinja2 import Environment, FileSystemLoader

from ai.utils.language import is_python_file

env = Environment(loader=FileSystemLoader("utils/templates"))

def extract_function(node):
    return {
        "name": node.name,
        "docstring": ast.get_docstring(node) or "No documentation available.",
        "arguments": [arg.arg for arg in node.args.args],
        "is_async": isinstance(node, ast.AsyncFunctionDef)
    }

def extract_class(node):
    methods = []

    for child in node.body:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            methods.append(extract_function(child))

    return {
        "name": node.name,
        "docstring": ast.get_docstring(node) or "No documentation available.",
        "methods": methods
    }

def extract_top_doc(code: str) -> str:
    jsdoc = re.search(r"/\*\*[\s\S]*?\*/", code)

    if jsdoc:
        prefix = code[: jsdoc.start()].strip()

        if prefix == "" or prefix.startswith("#!"):
            block = re.sub(r"^/\*+", "", jsdoc.group(0))
            block = re.sub(r"\*/$", "", block)

            lines = []

            for raw in block.splitlines():
                piece = raw.strip().lstrip("*").strip()

                if piece:
                    lines.append(piece)

            doc = "\n".join(lines).strip()

            if doc:
                return doc

    collected = []
    started = False

    for raw in code.splitlines():
        line = raw.strip()

        if line.startswith("//"):
            collected.append(line[2:].strip())
            started = True
        elif line.startswith("#") and not line.startswith("#!"):
            collected.append(line[1:].strip())
            started = True
        elif started and not line.startswith(("//", "#", "/*", "*")):
            break
        elif line == "" and started:
            break

    if collected:
        return "\n".join(collected).strip()

    return "No module documentation provided."

def _write_html(source_path: Path, module_doc: str, functions, classes, source_code=None) -> str:
    template = env.get_template("doc_template.html")

    html = template.render(
        module_name=source_path.stem,
        module_doc=module_doc,
        functions=functions,
        classes=classes,
        source_code=source_code
    )

    html_path = source_path.with_suffix(".html")

    html_path.parent.mkdir(parents=True, exist_ok=True)

    html_path.write_text(html, encoding="utf-8")

    return str(html_path)

def generate_html(source_path: str):
    source_path = Path(source_path)

    if is_python_file(source_path.name):
        return _generate_html_python(source_path)

    return _generate_html_generic(source_path)

def _generate_html_python(source_path: Path):
    code = source_path.read_text(encoding="utf-8")

    tree = ast.parse(code)

    module_doc = ast.get_docstring(tree)

    functions = []
    classes = []

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(extract_function(node))
        elif isinstance(node, ast.ClassDef):
            classes.append(extract_class(node))

    return _write_html(
        source_path,
        module_doc,
        functions,
        classes
    )

def _generate_html_generic(source_path: Path):
    code = source_path.read_text(encoding="utf-8")

    return _write_html(
        source_path,
        extract_top_doc(code),
        [],
        [],
        source_code=code
    )