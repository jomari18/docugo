"""All settings in one place. Values come from environment variables (or backend/.env)."""

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env", extra="ignore"
    )

    # Secrets: set by Jomari in Render and in backend/.env (never committed)
    gemini_api_key: str = ""
    database_url: str = ""
    # Shared with Netlify (API_SIGNATURE_TOKEN). When set, only signed proxy requests are served.
    proxy_secret: str = ""

    # Models (check the Gemini docs for current free-tier IDs)
    answer_model: str = "gemini-3.5-flash-lite"
    answer_fallback_model: str = "gemini-3.6-flash"  # tried if the first is busy
    embed_model: str = "gemini-embedding-001"
    embed_dim: int = 768

    cookie_secure: bool = True

    # Upload limits
    max_pdf_bytes: int = 5_000_000
    max_pages: int = 50
    max_docs: int = 3

    # Daily limits
    ws_questions: int = 30
    ws_uploads: int = 10
    ip_questions: int = 60
    ip_uploads: int = 20
    site_questions: int = 400
    site_embed_calls: int = 3000

    @field_validator("gemini_api_key", "database_url", "proxy_secret", mode="before")
    @classmethod
    def _trim(cls, value: str) -> str:
        # Pasting into dashboards often adds a space or newline; trim it.
        return value.strip() if isinstance(value, str) else value

    # Retrieval
    top_k: int = 6
    refuse_distance: float = 0.6


@lru_cache
def get_settings() -> Settings:
    return Settings()
