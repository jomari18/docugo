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


class _RateLimitedEmbed:
    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0

    def embed_content(self, model, contents, config):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("429 RESOURCE_EXHAUSTED. Please retry in 1.5s.")

        class E:
            def __init__(self):
                self.values = [3.0, 4.0]

        class R:
            embeddings = [E() for _ in contents]

        return R()


def _embed_provider(fail_times, monkeypatch):
    from app import ai
    from app.config import Settings

    slept = []
    monkeypatch.setattr(ai.time, "sleep", lambda s: slept.append(s))
    p = GeminiProvider(Settings(gemini_api_key="x"))
    fake = _RateLimitedEmbed(fail_times)
    p.client = type("C", (), {"models": fake})()
    return p, fake, slept


def test_embed_retries_after_rate_limit(monkeypatch):
    p, fake, slept = _embed_provider(1, monkeypatch)
    assert p.embed(["a"], "query") == [[0.6, 0.8]]
    assert fake.calls == 2
    assert slept and slept[0] >= 1.5


def test_embed_gives_up_after_three_rate_limits(monkeypatch):
    p, fake, _ = _embed_provider(10, monkeypatch)
    with pytest.raises(AIError):
        p.embed(["a"], "query")
    assert fake.calls == 3


def test_impatient_embed_fails_fast_without_sleeping(monkeypatch):
    from app import ai
    from app.config import Settings

    slept = []
    monkeypatch.setattr(ai.time, "sleep", lambda s: slept.append(s))
    p = GeminiProvider(Settings(gemini_api_key="x"), patient=False)
    fake = _RateLimitedEmbed(10)
    p.client = type("C", (), {"models": fake})()
    with pytest.raises(AIError):
        p.embed(["a"], "query")
    assert fake.calls == 1 and slept == []


def test_live_timeout_meets_gemini_minimum():
    # Gemini rejects deadlines under 10 s with 400 INVALID_ARGUMENT.
    from app.ai import LIVE_TIMEOUT_MS

    assert LIVE_TIMEOUT_MS >= 10_000
