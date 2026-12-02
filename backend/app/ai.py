"""Talking to Gemini. Everything AI-related goes through the AIProvider interface,
so tests can use a fake provider and never call the real API."""

import json
import math
import re
import time
from typing import Literal, Protocol

from google import genai
from google.genai import types

from app.config import Settings, get_settings
from app.models import Excerpt, RawAnswer, RawCitation
from app.prompt import ANSWER_SCHEMA, SYSTEM_PROMPT, build_user_prompt

EmbedKind = Literal["document", "query"]
EMBED_BATCH = 90  # free tier: 100 embedding requests per minute
EMBED_ATTEMPTS = 3
TIMEOUT_MS = 30_000  # scripts (seeding, eval)
LIVE_TIMEOUT_MS = 9_000  # live requests must finish before Netlify's ~26 s proxy limit
# Models that accept the fastest "minimal" thinking level; others get "low".
MINIMAL_THINKING_MODELS = {"gemini-3.5-flash-lite", "gemini-3.6-flash"}


class AIError(Exception):
    """Gemini failed, timed out, or returned something we can't use."""


class AIProvider(Protocol):
    def embed(self, texts: list[str], kind: EmbedKind) -> list[list[float]]: ...

    def answer(self, question: str, excerpts: list[Excerpt]) -> RawAnswer: ...


def _unit(vector: list[float]) -> list[float]:
    """Scale a vector to length 1 so cosine distance compares directions only."""
    length = math.sqrt(sum(x * x for x in vector)) or 1.0
    return [x / length for x in vector]


class GeminiProvider:
    def __init__(self, settings: Settings, patient: bool = True):
        """patient=True (scripts): long timeouts and wait-and-retry on 429.
        patient=False (live API): short timeouts and fail fast, so a request never hangs."""
        self.settings = settings
        self.patient = patient
        self.client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=TIMEOUT_MS if patient else LIVE_TIMEOUT_MS),
        )

    def embed(self, texts: list[str], kind: EmbedKind) -> list[list[float]]:
        task = "RETRIEVAL_DOCUMENT" if kind == "document" else "RETRIEVAL_QUERY"
        vectors: list[list[float]] = []
        for i in range(0, len(texts), EMBED_BATCH):
            vectors.extend(self._embed_batch(texts[i : i + EMBED_BATCH], task))
        return vectors

    def _embed_batch(self, batch: list[str], task: str) -> list[list[float]]:
        """Embed one batch. If Gemini says "too many requests" (429), wait and retry."""
        attempts = EMBED_ATTEMPTS if self.patient else 1
        for attempt in range(1, attempts + 1):
            try:
                result = self.client.models.embed_content(
                    model=self.settings.embed_model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type=task, output_dimensionality=self.settings.embed_dim
                    ),
                )
                return [_unit(list(e.values)) for e in result.embeddings]
            except Exception as exc:
                message = str(exc)
                if "429" not in message or attempt == attempts:
                    raise AIError(message) from exc
                wait = re.search(r"retry in ([\d.]+)s", message)
                time.sleep(float(wait.group(1)) + 1 if wait else 15)
        raise AIError("embedding failed")  # unreachable

    def answer(self, question: str, excerpts: list[Excerpt]) -> RawAnswer:
        """Try the main model; if Gemini is busy or fails, try the fallback model once."""
        models = [self.settings.answer_model]
        if self.settings.answer_fallback_model not in models:
            models.append(self.settings.answer_fallback_model)
        last_error: Exception | None = None
        for model in models:
            try:
                return self._answer_with(model, question, excerpts)
            except AIError as exc:
                last_error = exc
        raise AIError(str(last_error))

    def _answer_with(self, model: str, question: str, excerpts: list[Excerpt]) -> RawAnswer:
        level = (
            types.ThinkingLevel.MINIMAL
            if model in MINIMAL_THINKING_MODELS
            else types.ThinkingLevel.LOW
        )
        try:
            response = self.client.models.generate_content(
                model=model,
                contents=build_user_prompt(question, excerpts),
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_json_schema=ANSWER_SCHEMA,
                    temperature=0.1,
                    thinking_config=types.ThinkingConfig(thinking_level=level),
                ),
            )
            text = response.text or ""
        except Exception as exc:
            raise AIError(str(exc)) from exc
        return self._parse(text)

    @staticmethod
    def _parse(text: str) -> RawAnswer:
        try:
            data = json.loads(text)
            citations = [
                RawCitation(str(c["excerpt_id"]), str(c["quote"])) for c in data["citations"]
            ]
            refused = data["refused"]
            if not isinstance(refused, bool):
                raise TypeError("refused must be a boolean")
            return RawAnswer(str(data["answer"]), refused, citations)
        except (ValueError, KeyError, TypeError) as exc:
            raise AIError(f"Bad model output: {exc}") from exc


_provider: GeminiProvider | None = None


def get_provider() -> AIProvider:
    """FastAPI dependency. Tests replace it with a FakeProvider."""
    global _provider
    if _provider is None:
        _provider = GeminiProvider(get_settings(), patient=False)
    return _provider
