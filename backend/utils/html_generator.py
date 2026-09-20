from pathlib import Path
import ast

from jinja2 import Environment, FileSystemLoader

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
    
def generate_html(source_path: str):
    
    source_path = Path(source_path)
    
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
            
    template = env.get_template("doc_template.html")
    
    html = template.render(
        module_name=source_path.stem,
        module_doc=module_doc,
        functions=functions,
        classes=classes
    )
    
    html_path = source_path.with_suffix(".html")
    
    html_path.parent.mkdir(parents=True, exist_ok=True)
    
    html_path.write_text(html, encoding="utf-8")
    
    return str(html_path)