"""A pretend AI provider for tests: no network, predictable results."""

import hashlib
import math

from app.ai import AIError
from app.models import Excerpt, RawAnswer


def fake_vector(text: str, dim: int = 768) -> list[float]:
    digest = hashlib.sha256(text.encode()).digest()
    values = [digest[i % len(digest)] - 128 + (i % 7) for i in range(dim)]
    length = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / length for v in values]


class FakeProvider:
    def __init__(self, answers: list[RawAnswer] | None = None, fail: bool = False):
        self.answers = list(answers or [])
        self.fail = fail
        self.embed_calls: list[tuple[list[str], str]] = []
        self.answer_calls: list[tuple[str, list[Excerpt]]] = []

    def embed(self, texts: list[str], kind: str) -> list[list[float]]:
        self.embed_calls.append((texts, kind))
        return [fake_vector(t) for t in texts]

    def answer(self, question: str, excerpts: list[Excerpt]) -> RawAnswer:
        self.answer_calls.append((question, excerpts))
        if self.fail:
            raise AIError("fake failure")
        if self.answers:
            return self.answers.pop(0)
        return RawAnswer("No answer configured.", True, [])
