import re


def split_into_chunks(text: str, size: int, overlap: int) -> list[str]:
    """Split extracted text near paragraph or sentence boundaries with overlap."""
    cleaned = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not cleaned:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + size, len(cleaned))
        if end < len(cleaned):
            boundary = max(cleaned.rfind("\n\n", start, end), cleaned.rfind(". ", start, end))
            if boundary > start + size // 2:
                end = boundary + (2 if cleaned[boundary : boundary + 2] == ". " else 0)
        chunk = cleaned[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks
