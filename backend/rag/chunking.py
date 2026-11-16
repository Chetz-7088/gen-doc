"""Split source files into overlapping, embeddable chunks."""


def build_chunks(
    files,
    *,
    max_chars: int,
    chunk_lines: int,
    overlap: int,
    max_chunks: int,
):
    """Return a list of chunk dictionaries for the given files.

    Each input file must contain ``path``, ``language`` and ``content``.
    Chunks carry 1-based line ranges so the UI can deep-link into a file.
    """
    chunks = []

    for file in files:
        content = file.get("content") or ""
        lines = content.splitlines()

        if not lines:
            continue

        # A single extremely long line is usually minified code or generated
        # data. It adds noise and does not fit the embedding window.
        if max(len(line) for line in lines) > max_chars:
            continue

        start = 0

        while start < len(lines):
            end = start
            size = 0

            while end < len(lines) and (end - start) < chunk_lines:
                line_size = len(lines[end]) + 1

                if end > start and size + line_size > max_chars:
                    break

                size += line_size
                end += 1

            text = "\n".join(lines[start:end]).strip()

            if text:
                chunks.append(
                    {
                        "path": file["path"],
                        "language": file.get("language") or "text",
                        "start_line": start + 1,
                        "end_line": end,
                        "text": text,
                    }
                )

                if len(chunks) >= max_chunks:
                    return chunks

            if end >= len(lines):
                break

            start = max(end - overlap, start + 1)

    return chunks
