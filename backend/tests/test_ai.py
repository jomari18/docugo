import pytest

from app.ai import AIError, GeminiProvider
from app.models import RawAnswer, RawCitation
from tests.fakes import FakeProvider


def test_parse_answer_json():
    raw = GeminiProvider._parse(
        '{"answer":"a","refused":false,"citations":[{"excerpt_id":"E1","quote":"q"}]}'
    )
    assert raw == RawAnswer("a", False, [RawCitation("E1", "q")])


def test_parse_malformed_raises():
    with pytest.raises(AIError):
        GeminiProvider._parse("not json")


def test_parse_missing_field_raises():
    with pytest.raises(AIError):
        GeminiProvider._parse('{"answer":"a","citations":[]}')


def test_fake_embed_dim():
    vec = FakeProvider().embed(["a"], "query")[0]
    assert len(vec) == 768
