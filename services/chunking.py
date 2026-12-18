"""Token-based chunking: ~500-token chunks with a 50-token overlap.

A "token" here is a word or a punctuation mark (regex based). That tracks the
BERT word-piece tokens used by BGE closely for normal English prose and needs
no model download. Chunks prefer to end at a sentence boundary so retrieved
passages read naturally, while never exceeding ``chunk_size`` tokens.
"""
import re

_TOKEN_RE = re.compile(r"\w+|[^\w\s]", re.UNICODE)
_SENTENCE_END = {".", "!", "?"}


def count_tokens(text: str) -> int:
    return len(_TOKEN_RE.findall(text))


def _normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _snap_to_boundary(text, spans, start, end, window, min_end):
    """Move ``end`` back to the nearest sentence/paragraph end within ``window`` tokens."""
    lowest = max(end - window, min_end)
    for j in range(end, lowest, -1):
        last_start, last_end = spans[j - 1]
        if text[last_start:last_end] in _SENTENCE_END:
            return j
        if j < len(spans) and "\n\n" in text[last_end:spans[j][0]]:
            return j
    return end


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50, boundary_window: float = 0.2):
    """Split ``text`` into overlapping chunks. Returns a list of strings."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if not 0 <= overlap < chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    text = _normalize(text)
    spans = [m.span() for m in _TOKEN_RE.finditer(text)]
    n = len(spans)
    if n == 0:
        return []
    if n <= chunk_size:
        return [text]

    window = int(chunk_size * boundary_window)
    chunks, start = [], 0
    while start < n:
        end = min(start + chunk_size, n)
        if end < n:
            end = _snap_to_boundary(text, spans, start, end, window, min_end=start + overlap + 1)
        chunk = text[spans[start][0]:spans[end - 1][1]].strip()
        if chunk:
            chunks.append(chunk)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks
