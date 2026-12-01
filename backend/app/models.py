"""Small data shapes shared by the pipeline."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Chunk:
    page: int
    index: int
    text: str


@dataclass(frozen=True)
class Excerpt:
    excerpt_id: str
    document_id: str
    document_name: str
    page: int
    text: str
    distance: float


@dataclass(frozen=True)
class RawCitation:
    excerpt_id: str
    quote: str


@dataclass(frozen=True)
class RawAnswer:
    answer: str
    refused: bool
    citations: list[RawCitation]


@dataclass(frozen=True)
class Citation:
    document_id: str
    document_name: str
    page: int
    quote: str


@dataclass(frozen=True)
class Answer:
    answer: str
    refused: bool
    citations: list[Citation]


@dataclass(frozen=True)
class DocumentInfo:
    id: str
    name: str
    pages: int
    is_sample: bool
    expires_at: datetime | None
