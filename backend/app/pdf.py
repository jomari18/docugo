"""Read a PDF from memory and return its text, one string per page.

The raw file is never saved anywhere: we only keep the extracted text.
"""

import io

from pypdf import PdfReader

NOT_PDF = "Please upload a PDF file."
TOO_BIG = "PDF must be 5 MB or smaller."
TOO_MANY_PAGES = "PDF must have 50 pages or fewer."
SCANNED = "This PDF looks scanned (image-only). Please upload a text-based PDF."

MIN_TOTAL_TEXT = 50  # fewer characters than this in the whole file = probably scanned


class PdfError(Exception):
    """The message is safe to show to the user as-is."""


def read_pdf(data: bytes, max_bytes: int, max_pages: int) -> list[str]:
    if len(data) > max_bytes:
        raise PdfError(TOO_BIG)
    if not data.startswith(b"%PDF-"):
        raise PdfError(NOT_PDF)

    try:
        reader = PdfReader(io.BytesIO(data))
        page_count = len(reader.pages)
    except Exception as exc:  # broken or hostile files must never crash the server
        raise PdfError(NOT_PDF) from exc

    if page_count > max_pages:
        raise PdfError(TOO_MANY_PAGES)

    try:
        pages = [page.extract_text() or "" for page in reader.pages]
    except Exception as exc:
        raise PdfError(NOT_PDF) from exc

    if sum(len(p.strip()) for p in pages) < MIN_TOTAL_TEXT:
        raise PdfError(SCANNED)
    return pages
