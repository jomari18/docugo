"""Split page text into overlapping chunks. A chunk never crosses a page,
so every chunk has exactly one page number (that's what makes citations work)."""

import re

from app.models import Chunk


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def chunk_pages(pages: list[str], size: int = 1000, overlap: int = 150) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page_number, raw in enumerate(pages, start=1):
        text = _normalise(raw)
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):
                # Prefer to cut at a space near the end of the window.
                space = text.rfind(" ", start, end)
                if space > start + int(size * 0.8):
                    end = space
            piece = text[start:end].strip()
            if piece:
                chunks.append(Chunk(page=page_number, index=len(chunks), text=piece))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return chunks
