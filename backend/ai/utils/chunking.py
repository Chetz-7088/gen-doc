from config.settings import AI_CHUNK_MAX_TOKENS

CHARS_PER_TOKEN = 4


def chunk_file_content(content):
    """Cap the source sent per call to a small token budget (~800 tokens).

    The file prefix is sent only; this keeps each Groq request well under the
    TPM limit. Combined with the shared system message and rate-limit retries,
    large/batched files no longer blow the per-minute token budget.
    """
    max_chars = AI_CHUNK_MAX_TOKENS * CHARS_PER_TOKEN

    return content[:max_chars]


def render_tree_text(tree):
    """Render a nested repo tree into a compact, deterministic text listing.

    The tree is expected in the `{name: {"_type": ..., "children": {...}}}`
    shape produced by services.repo_service.build_tree_form_fs. Folders sort
    before files, names alphabetical — stable across runs so the AI sees a
    consistent ground-truth structure.
    """
    lines = ["./"]

    def walk(node, name, prefix, is_last):
        marker = "└─" if is_last else "├─"

        if node.get("_type") == "folder":
            lines.append(f"{prefix}{marker} {name}/")
            children = node.get("children", {}) or {}
            sorted_children = sorted(
                children.items(),
                key=lambda kv: (kv[1].get("_type") != "folder", kv[0].lower()),
            )
            child_prefix = prefix + ("   " if is_last else "│  ")

            for i, (child_name, child) in enumerate(sorted_children):
                walk(
                    child,
                    child_name,
                    child_prefix,
                    i == len(sorted_children) - 1,
                )
        else:
            lines.append(f"{prefix}{marker} {name}")

    root_items = sorted(
        tree.items(),
        key=lambda kv: (kv[1].get("_type") != "folder", kv[0].lower()),
    )

    for i, (name, node) in enumerate(root_items):
        walk(node, name, "", i == len(root_items) - 1)

    return "\n".join(lines)


def tree_from_paths(paths):
    """Build a `{_type, children}` tree from a flat list of file paths.

    Used as a fallback when no repo tree is available (e.g. legacy callers).
    """
    tree = {}

    for path in paths:
        parts = path.strip("/").split("/")
        current = tree

        for i, part in enumerate(parts):
            is_file = i == len(parts) - 1

            if part not in current:
                current[part] = {
                    "_type": "file" if is_file else "folder",
                    "children": {},
                }

            current = current[part]["children"]

    return tree


def prune_tree_to_paths(tree, paths):
    """Keep only the branches of a full repo tree that lead to a given path.

    Embedding the entire repository tree in an analysis prompt can dwarf every
    other budget (a large repo renders to tens of thousands of tokens) and blow
    the per-minute token limit on a single request. The analyzed paths alone are
    enough ground truth for the model.
    """
    pruned = {}

    for path in paths:
        parts = path.strip("/").split("/")
        current_src = tree
        current_dst = pruned

        for i, part in enumerate(parts):
            node = current_src.get(part)

            if node is None:
                break

            is_file = i == len(parts) - 1

            if part not in current_dst:
                current_dst[part] = {
                    "_type": "file" if is_file else node.get("_type", "folder"),
                    "children": {},
                }

            current_dst = current_dst[part]["children"]
            current_src = node

    if not pruned:
        return tree_from_paths(paths)

    return pruned


def pack_files_for_analysis(files, max_chars):
    """Group file summaries into analysis chunks, each within max_chars.

    Greedy first-fit packing over a path-sorted order keeps the grouping
    deterministic. A single file larger than max_chars becomes its own chunk,
    truncated head+tail so the analyzer still sees prologue and epilogue.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be positive")

    ordered = sorted(files, key=lambda f: (f.get("path") or "").lower())

    chunks = []
    current = []
    used = 0

    for file in ordered:
        content = file.get("content") or ""
        block_len = len(content)

        if block_len > max_chars:
            if current:
                chunks.append(current)
                current = []
                used = 0

            half = max_chars // 2
            truncated = (
                content[:half] + "\n...[TRUNCATED]...\n" + content[-half:]
            )

            chunks.append([{**file, "content": truncated}])
            continue

        if current and used + block_len > max_chars:
            chunks.append(current)
            current = []
            used = 0

        current.append(file)
        used += block_len

    if current:
        chunks.append(current)

    return chunks