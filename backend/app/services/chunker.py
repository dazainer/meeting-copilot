import re

from app.config import settings


def chunk_transcript(text: str) -> list[dict]:
    """Split text into overlapping chunks, preferring sentence boundaries."""
    chunk_size = settings.chunk_size
    overlap = settings.chunk_overlap
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        # If not at the end, try to break on a sentence boundary
        if end < len(text):
            # Look for the last sentence-ending punctuation in the chunk
            boundary = _find_sentence_boundary(text, start, end)
            if boundary is not None:
                end = boundary

        content = text[start:end]
        chunks.append({
            "content": content,
            "chunk_index": len(chunks),
            "start_char": start,
            "end_char": end,
        })

        # If we reached the end, we're done
        if end >= len(text):
            break

        # Advance by (chunk length - overlap), but at least 1 char to avoid infinite loops
        step = max(end - start - overlap, 1)
        start += step

    return chunks


def _find_sentence_boundary(text: str, start: int, end: int) -> int | None:
    """Find the last sentence-ending punctuation followed by whitespace in text[start:end].

    Returns the absolute index just after the punctuation+whitespace, or None if
    no suitable boundary exists in the back half of the chunk.
    """
    region = text[start:end]
    # Only search the back half so chunks aren't too small
    search_start = len(region) // 2

    # Match sentence-enders followed by at least one whitespace char
    matches = list(re.finditer(r'[.!?]+\s+', region[search_start:]))
    if not matches:
        return None

    last = matches[-1]
    return start + search_start + last.end()
