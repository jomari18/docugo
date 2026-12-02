"""All database reads and writes. Every query that touches user documents is
scoped to the visitor's workspace (plus the shared sample), so one visitor can
never see another visitor's files."""

import uuid
from datetime import timedelta
from typing import Literal

import psycopg
from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from app.config import get_settings
from app.models import Chunk, DocumentInfo, Excerpt

TTL = timedelta(hours=24)
# Rows a visitor may see: the shared sample, or their own documents from the last 24 h.
VISIBLE = (
    "(d.is_sample or (d.workspace_id = %(ws)s and d.created_at > now() - interval '24 hours'))"
)


def _valid_uuids(values: list[str]) -> list[str]:
    valid = []
    for value in values:
        try:
            valid.append(str(uuid.UUID(value)))
        except (ValueError, TypeError, AttributeError):
            continue
    return valid


def _info(row) -> DocumentInfo:
    doc_id, name, pages, is_sample, created_at = row
    return DocumentInfo(
        id=str(doc_id),
        name=name,
        pages=pages,
        is_sample=is_sample,
        expires_at=None if is_sample else created_at + TTL,
    )


def create_document(
    conn: psycopg.Connection,
    workspace_id: str | None,
    name: str,
    pages: int,
    is_sample: bool,
    chunks: list[Chunk],
    embeddings: list[list[float]],
) -> DocumentInfo:
    with conn.transaction():
        row = conn.execute(
            "insert into documents (workspace_id, name, pages, is_sample) values (%s, %s, %s, %s)"
            " returning id, name, pages, is_sample, created_at",
            (workspace_id, name, pages, is_sample),
        ).fetchone()
        with conn.cursor() as cur:
            cur.executemany(
                "insert into chunks (document_id, page, chunk_index, content, embedding)"
                " values (%s, %s, %s, %s, %s::vector)",
                [
                    (row[0], c.page, c.index, c.text, str(vec))
                    for c, vec in zip(chunks, embeddings, strict=True)
                ],
            )
    return _info(row)


def list_documents(conn: psycopg.Connection, workspace_id: str) -> list[DocumentInfo]:
    rows = conn.execute(
        f"select d.id, d.name, d.pages, d.is_sample, d.created_at from documents d"
        f" where {VISIBLE} order by d.is_sample desc, d.created_at",
        {"ws": workspace_id},
    ).fetchall()
    return [_info(r) for r in rows]


def count_documents(conn: psycopg.Connection, workspace_id: str) -> int:
    return conn.execute(
        "select count(*) from documents where workspace_id = %s"
        " and created_at > now() - interval '24 hours'",
        (workspace_id,),
    ).fetchone()[0]


def delete_document(
    conn: psycopg.Connection, workspace_id: str, document_id: str
) -> Literal["deleted", "not_found", "sample"]:
    ids = _valid_uuids([document_id])
    if not ids:
        return "not_found"
    row = conn.execute(
        "select is_sample, workspace_id from documents where id = %s", (ids[0],)
    ).fetchone()
    if row is None:
        return "not_found"
    if row[0]:
        return "sample"
    if str(row[1]) != workspace_id:
        return "not_found"
    conn.execute("delete from documents where id = %s", (ids[0],))
    return "deleted"


def search_chunks(
    conn: psycopg.Connection,
    workspace_id: str,
    embedding: list[float],
    document_ids: list[str] | None,
    k: int,
) -> list[Excerpt]:
    params: dict = {"ws": workspace_id, "vec": str(embedding), "k": k}
    doc_filter = ""
    if document_ids is not None:
        params["ids"] = _valid_uuids(document_ids)
        if not params["ids"]:
            return []
        doc_filter = " and d.id = any(%(ids)s::uuid[])"
    # Keep scanning the vector index until enough rows pass the workspace filter
    # (pgvector >= 0.8). Without this, other visitors' chunks can crowd ours out.
    try:
        conn.execute("set hnsw.iterative_scan = strict_order")
    except psycopg.Error:
        pass
    rows = conn.execute(
        f"select d.id, d.name, c.page, c.content, c.embedding <=> %(vec)s::vector as distance"
        f" from chunks c join documents d on d.id = c.document_id"
        f" where {VISIBLE}{doc_filter} order by distance limit %(k)s",
        params,
    ).fetchall()
    return [
        Excerpt(f"E{i}", str(doc_id), name, page, content, float(distance))
        for i, (doc_id, name, page, content, distance) in enumerate(rows, start=1)
    ]


def cleanup_expired(conn: psycopg.Connection) -> int:
    cur = conn.execute(
        "delete from documents where not is_sample and created_at < now() - interval '24 hours'"
    )
    return cur.rowcount


_pool: ConnectionPool | None = None


def get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            get_settings().database_url,
            min_size=1,
            max_size=10,
            # prepare_threshold=None: Supabase's pooler does not support prepared statements
            kwargs={"autocommit": True, "prepare_threshold": None},
            configure=register_vector,
            open=True,
        )
    return _pool
