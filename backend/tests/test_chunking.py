from app.chunking import chunk_pages
from app.models import Chunk


def test_short_page_one_chunk():
    assert chunk_pages(["abc"]) == [Chunk(page=1, index=0, text="abc")]


def test_long_page_overlaps():
    words = " ".join(f"word{i:04d}" for i in range(300))  # ~2700 chars
    chunks = chunk_pages([words])
    assert len(chunks) >= 3
    assert all(len(c.text) <= 1000 for c in chunks)
    for a, b in zip(chunks, chunks[1:], strict=False):
        # consecutive chunks share text (the overlap)
        tail = a.text[-100:]
        assert tail.split(" ", 1)[-1][:40] in b.text


def test_never_crosses_pages():
    chunks = chunk_pages(["a" * 900, "b" * 900])
    assert [c.page for c in chunks] == [1, 2]
    assert set(chunks[0].text) == {"a"}
    assert set(chunks[1].text) == {"b"}


def test_skips_empty_pages():
    chunks = chunk_pages(["x", "  ", "y"])
    assert [c.page for c in chunks] == [1, 3]
    assert [c.index for c in chunks] == [0, 1]


def test_whitespace_normalised():
    assert chunk_pages(["a\n\n  b"])[0].text == "a b"
