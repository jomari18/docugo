from pathlib import Path

import pytest

from app.pdf import PdfError, read_pdf

FIX = Path(__file__).parent / "fixtures"
MAX_BYTES = 5_000_000
MAX_PAGES = 50


def _read(data: bytes) -> list[str]:
    return read_pdf(data, MAX_BYTES, MAX_PAGES)


def test_rejects_non_pdf():
    with pytest.raises(PdfError, match="^Please upload a PDF file.$"):
        _read(b"hello")


def test_rejects_oversize():
    with pytest.raises(PdfError, match="^PDF must be 5 MB or smaller.$"):
        _read(b"%PDF-" + b"0" * (MAX_BYTES - 4))


def test_rejects_too_many_pages():
    with pytest.raises(PdfError, match="^PDF must have 50 pages or fewer.$"):
        _read((FIX / "many_pages.pdf").read_bytes())


def test_rejects_scanned():
    with pytest.raises(PdfError) as err:
        _read((FIX / "scanned.pdf").read_bytes())
    assert str(err.value) == (
        "This PDF looks scanned (image-only). Please upload a text-based PDF."
    )


def test_accepts_mixed():
    pages = _read((FIX / "mixed.pdf").read_bytes())
    assert len(pages) == 3
    assert "cedula" in pages[0]
    assert pages[1].strip() == ""
    assert "office hours" in pages[2]


def test_accepts_text():
    pages = _read((FIX / "text.pdf").read_bytes())
    assert len(pages) == 2
    assert "50 pesos" in pages[0]


def test_corrupt_pdf_is_clean_error():
    with pytest.raises(PdfError, match="^Please upload a PDF file.$"):
        _read(b"%PDF-1.7 garbage")
