"""The two main jobs: add a PDF (ingest) and answer a question (ask)."""

import psycopg

from app import db as repo
from app.ai import AIProvider
from app.chunking import chunk_pages
from app.citations import verify_citations
from app.config import Settings
from app.language import refusal_message
from app.limits import give_back, take
from app.models import Answer, DocumentInfo
from app.pdf import read_pdf

TOO_MANY_DOCS = "You can keep up to 3 documents. Delete one to upload another."
BAD_QUESTION = "Question must be 3–500 characters."


class InvalidRequest(Exception):
    """The message is safe to show to the user."""


def ingest_pdf(
    conn: psycopg.Connection,
    provider: AIProvider,
    settings: Settings,
    workspace_id: str,
    ip: str,
    filename: str,
    data: bytes,
) -> DocumentInfo:
    # Validate first, so a rejected file never uses the visitor's upload quota.
    if repo.count_documents(conn, workspace_id) >= settings.max_docs:
        raise InvalidRequest(TOO_MANY_DOCS)
    pages = read_pdf(data, settings.max_pdf_bytes, settings.max_pages)
    chunks = chunk_pages(pages)

    taken: list[tuple[str, int]] = []
    try:
        for key, limit, amount in (
            (f"ws:u:{workspace_id}", settings.ws_uploads, 1),
            (f"ip:u:{ip}", settings.ip_uploads, 1),
            ("site:embed", settings.site_embed_calls, len(chunks)),
        ):
            take(conn, key, limit, amount)
            taken.append((key, amount))
        vectors = provider.embed([c.text for c in chunks], "document")
    except Exception:
        for key, amount in taken:
            give_back(conn, key, amount)
        raise

    repo.cleanup_expired(conn)
    return repo.create_document(conn, workspace_id, filename, len(pages), False, chunks, vectors)


def ask_question(
    conn: psycopg.Connection,
    provider: AIProvider,
    settings: Settings,
    workspace_id: str,
    ip: str,
    question: str,
    document_ids: list[str] | None,
) -> Answer:
    question = question.strip()
    if not 3 <= len(question) <= 500:
        raise InvalidRequest(BAD_QUESTION)

    keys = [
        (f"ws:q:{workspace_id}", settings.ws_questions),
        (f"ip:q:{ip}", settings.ip_questions),
        ("site:q", settings.site_questions),
    ]
    taken = []
    try:
        for key, limit in keys:
            take(conn, key, limit)
            taken.append(key)

        vector = provider.embed([question], "query")[0]
        excerpts = repo.search_chunks(conn, workspace_id, vector, document_ids, settings.top_k)
        if not excerpts or excerpts[0].distance > settings.refuse_distance:
            return Answer(refusal_message(question), True, [])
        raw = provider.answer(question, excerpts)
    except Exception:
        # Don't charge the visitor for our failure or for a limit they just hit.
        for key in taken:
            give_back(conn, key)
        raise
    answer = verify_citations(raw, excerpts)
    if answer.refused:
        # Use a fixed message in the question's language (the model sometimes mixes languages).
        return Answer(refusal_message(question), True, [])
    return answer
