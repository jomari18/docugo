"""Check the model's citations in code. The model can make up quotes, so we only
keep a citation if its quote really appears in the excerpt it points to."""

import re

from app.models import Answer, Citation, Excerpt, RawAnswer

UNSUPPORTED = "I couldn't find support for this in your documents."
MIN_QUOTE_CHARS = 8  # shorter quotes ("fee") are too weak to count as evidence


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def verify_citations(raw: RawAnswer, excerpts: list[Excerpt]) -> Answer:
    if raw.refused:
        return Answer(raw.answer, True, [])

    by_id = {ex.excerpt_id: ex for ex in excerpts}
    kept: list[Citation] = []
    seen: set[tuple[str, str]] = set()
    for cit in raw.citations:
        ex = by_id.get(cit.excerpt_id)
        quote = _norm(cit.quote)
        if ex is None or len(quote) < MIN_QUOTE_CHARS or quote not in _norm(ex.text):
            continue
        key = (ex.excerpt_id, quote)
        if key in seen:
            continue
        seen.add(key)
        kept.append(Citation(ex.document_id, ex.document_name, ex.page, cit.quote))

    if not kept:
        return Answer(UNSUPPORTED, True, [])
    return Answer(raw.answer, False, kept)
