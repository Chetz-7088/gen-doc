import os

IGNORE_FOLDERS = {
    ".git",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "venv"
}

IGNORE_FILES = {
    ".DS_Store"
}

def build_tree_form_fs(root_path):
    
    tree = {}

    for root, dirs, files in os.walk(root_path):
        
        dirs[:] = [
            d for d in dirs
            if d not in IGNORE_FOLDERS
        ]
        
        files = [
            f for f in files
            if f not in IGNORE_FILES
        ]
        
        rel_path = os.path.relpath(root, root_path)
        
        current = tree

        if rel_path != ".":
            
            parts = rel_path.split(os.sep)
            
            for part in parts:
                current = current[part]["children"]

        for d in dirs:
            
            current[d] = {
                "_type": "folder",
                "children": {}
            }

        for f in files:
            current[f] = {
                "_type": "file",
                "children": {}
            }

    return tree

def read_file(root_path, file_path):
    
    full_path = os.path.join(root_path, file_path)

    if not os.path.exists(full_path):
        return "File not found"
    
    try:
        with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"