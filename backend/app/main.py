"""HTTP routes. Each route is thin: it collects inputs and calls a service."""

import logging
from collections.abc import Iterator

import psycopg
from fastapi import Depends, FastAPI, Request, Response, UploadFile
from fastapi.responses import JSONResponse
from psycopg_pool import PoolTimeout
from pydantic import BaseModel

from app import db as repo
from app.ai import AIError, AIProvider, get_provider
from app.config import Settings, get_settings
from app.limits import LIMIT_REACHED, LimitExceeded
from app.models import Answer, DocumentInfo
from app.pdf import PdfError
from app.services import InvalidRequest, ask_question, ingest_pdf
from app.workspace import client_ip, require_proxy, safe_name, workspace_id

AI_BUSY = "The AI service is busy. Please try again."
SERVER_BUSY = "DocuGo is busy right now. Please try again in a moment."
log = logging.getLogger("docugo")

app = FastAPI(title="DocuGo API", dependencies=[Depends(require_proxy)])


def get_conn() -> Iterator[psycopg.Connection]:
    with repo.get_pool().connection() as conn:
        yield conn


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"detail": message})


@app.exception_handler(PdfError)
@app.exception_handler(InvalidRequest)
def _bad_request(_: Request, exc: Exception) -> JSONResponse:
    return _error(400, str(exc))


@app.exception_handler(LimitExceeded)
def _limited(_: Request, __: Exception) -> JSONResponse:
    return _error(429, LIMIT_REACHED)


@app.exception_handler(AIError)
def _ai_failed(_: Request, exc: Exception) -> JSONResponse:
    log.warning("AI error: %s", str(exc)[:300])  # Gemini's message never contains our key
    return _error(502, AI_BUSY)


@app.exception_handler(PoolTimeout)
def _db_busy(_: Request, __: Exception) -> JSONResponse:
    log.warning("database pool timeout")
    return _error(503, SERVER_BUSY)


class AskBody(BaseModel):
    question: str
    document_ids: list[str] | None = None


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/documents")
def documents(
    ws: str = Depends(workspace_id), conn: psycopg.Connection = Depends(get_conn)
) -> dict:
    return {"documents": repo.list_documents(conn, ws)}


@app.post("/api/documents", status_code=201)
def upload(
    file: UploadFile,
    request: Request,
    ws: str = Depends(workspace_id),
    conn: psycopg.Connection = Depends(get_conn),
    provider: AIProvider = Depends(get_provider),
    settings: Settings = Depends(get_settings),
) -> DocumentInfo:
    # A plain (sync) route runs in a worker thread, so parsing and Gemini calls
    # never block other requests.
    data = file.file.read(settings.max_pdf_bytes + 1)
    return ingest_pdf(
        conn, provider, settings, ws, client_ip(request), safe_name(file.filename), data
    )


@app.delete("/api/documents/{document_id}", status_code=204)
def delete(
    document_id: str,
    ws: str = Depends(workspace_id),
    conn: psycopg.Connection = Depends(get_conn),
) -> Response:
    result = repo.delete_document(conn, ws, document_id)
    if result == "sample":
        return _error(403, "The sample document can't be deleted.")
    if result == "not_found":
        return _error(404, "Document not found.")
    return Response(status_code=204)


@app.post("/api/ask")
def ask(
    body: AskBody,
    request: Request,
    ws: str = Depends(workspace_id),
    conn: psycopg.Connection = Depends(get_conn),
    provider: AIProvider = Depends(get_provider),
    settings: Settings = Depends(get_settings),
) -> Answer:
    return ask_question(
        conn, provider, settings, ws, client_ip(request), body.question, body.document_ids
    )
