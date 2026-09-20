SKIP_PATTERNS = [
    ".lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    ".min.js",
    "dist/",
    "build/",
    "coverage/",
    "__pycache__/",
    ".next/",
    "node_modules/",
    ".git/",
    "vendor/",
    ".cache/",
]


def should_skip_file(path: str) -> bool:
    path = path.lower()

    for pattern in SKIP_PATTERNS:
        if pattern.lower() in path:
            return True

    return False