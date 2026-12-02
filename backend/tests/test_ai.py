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


class _FakeModels:
    def __init__(self, fail_models):
        self.fail_models = fail_models
        self.called = []

    def generate_content(self, model, contents, config):
        self.called.append(model)
        if model in self.fail_models:
            raise RuntimeError("503 UNAVAILABLE")

        class R:
            text = '{"answer":"ok","refused":false,"citations":[]}'

        return R()


def _provider_with(fail_models, models=("primary", "backup")):
    from app.config import Settings

    p = GeminiProvider(Settings(gemini_api_key="x", answer_model=models[0],
                                answer_fallback_model=models[1]))
    fake = _FakeModels(fail_models)
    p.client = type("C", (), {"models": fake})()
    return p, fake


def test_answer_falls_back_when_primary_busy():
    p, fake = _provider_with({"primary"})
    assert p.answer("q", []).answer == "ok"
    assert fake.called == ["primary", "backup"]


def test_answer_raises_when_all_models_fail():
    p, fake = _provider_with({"primary", "backup"})
    with pytest.raises(AIError):
        p.answer("q", [])
