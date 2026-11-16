import os

from config.settings import INDEX_MAX_FILE_BYTES, INDEX_MAX_FILES


IGNORE_FOLDERS = {
    ".git",
    ".hg",
    ".svn",
    ".idea",
    ".vscode",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".cache",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
    "venv",
    ".venv",
    "coverage",
    "htmlcov",
    "target",
    "vendor",
}

IGNORE_FILES = {
    ".DS_Store",
    "Thumbs.db",
}

# Secrets are never useful for semantic code search and should not be copied
# into the vector store / Mongo file cache.
IGNORE_FILE_PREFIXES = (
    ".env",
    "id_rsa",
    "id_ed25519",
)

IGNORE_FILENAMES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "composer.lock",
    "Gemfile.lock",
    "Cargo.lock",
    "go.sum",
}

IGNORE_SUFFIXES = {
    # images
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".bmp",
    ".tiff",
    ".avif",
    # documents / archives
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".tgz",
    ".bz2",
    ".xz",
    ".7z",
    ".rar",
    # binaries / build artifacts
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".a",
    ".o",
    ".obj",
    ".lib",
    ".class",
    ".pyc",
    ".pyo",
    ".wasm",
    # fonts
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".eot",
    # media
    ".mp3",
    ".mp4",
    ".wav",
    ".ogg",
    ".webm",
    ".mov",
    ".avi",
    ".mkv",
    ".flac",
    # design / data
    ".psd",
    ".ai",
    ".sketch",
    ".fig",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".bin",
    ".dat",
    ".pkl",
    ".npy",
    ".npz",
    ".pt",
    ".pth",
    ".onnx",
    ".lock",
}

LANGUAGE_BY_EXTENSION = {
    "py": "python",
    "pyi": "python",
    "ts": "typescript",
    "tsx": "typescript",
    "mts": "typescript",
    "cts": "typescript",
    "js": "javascript",
    "jsx": "javascript",
    "mjs": "javascript",
    "cjs": "javascript",
    "vue": "vue",
    "svelte": "svelte",
    "html": "html",
    "htm": "html",
    "xml": "xml",
    "svg": "xml",
    "css": "css",
    "scss": "scss",
    "less": "less",
    "java": "java",
    "kt": "kotlin",
    "kts": "kotlin",
    "cs": "csharp",
    "c": "c",
    "h": "c",
    "cpp": "cpp",
    "hpp": "cpp",
    "cc": "cpp",
    "cxx": "cpp",
    "go": "go",
    "rs": "rust",
    "rb": "ruby",
    "php": "php",
    "swift": "swift",
    "scala": "scala",
    "sql": "sql",
    "json": "json",
    "jsonc": "json",
    "yml": "yaml",
    "yaml": "yaml",
    "sh": "bash",
    "bash": "bash",
    "zsh": "bash",
    "md": "markdown",
    "markdown": "markdown",
    "pl": "perl",
    "lua": "lua",
    "toml": "toml",
    "ini": "ini",
    "conf": "ini",
    "dockerfile": "dockerfile",
    "makefile": "makefile",
    "gradle": "groovy",
}


def _is_binary(path: str) -> bool:
    try:
        with open(path, "rb") as handle:
            return b"\x00" in handle.read(8192)
    except OSError:
        return True


def _language_for_path(path: str) -> str:
    name = os.path.basename(path).lower()
    suffix = os.path.splitext(name)[1].lstrip(".")

    if name in ("dockerfile", "containerfile"):
        return "dockerfile"

    if name in ("makefile", "gnumakefile"):
        return "makefile"

    return LANGUAGE_BY_EXTENSION.get(suffix, "text")


def scan_repository(root_path: str) -> dict:
    """Collect indexable text files from a cloned repository.

    Returns metadata only; file contents are read by the indexer so the scan
    stays cheap and can be reused for progress totals.
    """
    files = []
    skipped_files = 0
    total_source_bytes = 0
    language_counts: dict[str, int] = {}

    outer_walk = os.walk(root_path)

    for root, dirs, filenames in outer_walk:
        dirs[:] = sorted(
            directory
            for directory in dirs
            if directory not in IGNORE_FOLDERS
        )

        for name in sorted(filenames):
            if name in IGNORE_FILES or name in IGNORE_FILENAMES:
                skipped_files += 1
                continue

            if name.startswith(IGNORE_FILE_PREFIXES):
                skipped_files += 1
                continue

            suffix = os.path.splitext(name)[1].lower()

            if suffix in IGNORE_SUFFIXES:
                skipped_files += 1
                continue

            full_path = os.path.join(root, name)

            try:
                size = os.path.getsize(full_path)
            except OSError:
                skipped_files += 1
                continue

            if size == 0 or size > INDEX_MAX_FILE_BYTES:
                skipped_files += 1
                continue

            if _is_binary(full_path):
                skipped_files += 1
                continue

            if len(files) >= INDEX_MAX_FILES:
                break

            relative_path = os.path.relpath(full_path, root_path).replace(
                os.sep, "/"
            )
            language = _language_for_path(relative_path)

            files.append(
                {
                    "path": relative_path,
                    "size_bytes": size,
                    "language": language,
                }
            )
            total_source_bytes += size
            language_counts[language] = language_counts.get(language, 0) + 1

        if len(files) >= INDEX_MAX_FILES:
            break

    return {
        "files": files,
        "skipped_files": skipped_files,
        "file_count": len(files),
        "total_source_bytes": total_source_bytes,
        "language_counts": language_counts,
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
