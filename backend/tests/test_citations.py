from app.citations import UNSUPPORTED, verify_citations
from app.models import Answer, Citation, Excerpt, RawAnswer, RawCitation

EXCERPTS = [
    Excerpt(
        "E1", "d1", "Guide.pdf", 4,
        "The processing fee for a barangay clearance is 50 pesos.", 0.1,
    ),
    Excerpt("E2", "d2", "Permit.pdf", 2, "Renewal is done every January.", 0.2),
]


def _raw(
    cits: list[tuple[str, str]], refused: bool = False, answer: str = "Fee is 50."
) -> RawAnswer:
    return RawAnswer(answer, refused, [RawCitation(e, q) for e, q in cits])


def test_keeps_verbatim_quote():
    out = verify_citations(_raw([("E1", "PROCESSING fee  for a barangay")]), EXCERPTS)
    assert out.refused is False
    assert out.citations == [Citation("d1", "Guide.pdf", 4, "PROCESSING fee  for a barangay")]


def test_drops_fabricated_quote():
    out = verify_citations(
        _raw([("E1", "fee is 100 pesos only"), ("E2", "Renewal is done every January")]),
        EXCERPTS,
    )
    assert [c.document_name for c in out.citations] == ["Permit.pdf"]


def test_drops_unknown_excerpt_id():
    out = verify_citations(
        _raw([("E99", "processing fee"), ("E2", "every January")]), EXCERPTS
    )
    assert len(out.citations) == 1


def test_no_verified_citations_becomes_refusal():
    out = verify_citations(_raw([("E1", "totally made up text")]), EXCERPTS)
    assert out == Answer(UNSUPPORTED, True, [])


def test_model_refusal_passes_through():
    out = verify_citations(_raw([], refused=True, answer="Not covered."), EXCERPTS)
    assert out == Answer("Not covered.", True, [])


def test_dedupes_same_quote():
    out = verify_citations(
        _raw([("E2", "every January"), ("E2", "every January")]), EXCERPTS
    )
    assert len(out.citations) == 1


def test_short_quote_rejected():
    out = verify_citations(_raw([("E1", "fee"), ("E2", "every January")]), EXCERPTS)
    assert [c.quote for c in out.citations] == ["every January"]
