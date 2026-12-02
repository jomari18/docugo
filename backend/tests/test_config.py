import logging

from app.config import Settings


def test_secrets_are_trimmed():
    s = Settings(gemini_api_key="  abc123\n", database_url="\tpostgresql://x \r\n")
    assert s.gemini_api_key == "abc123"
    assert s.database_url == "postgresql://x"


def test_ai_errors_are_logged(caplog):
    from fastapi.testclient import TestClient

    from app.ai import AIError
    from app.main import app

    @app.get("/api/_boom")
    def boom():
        raise AIError("503 UNAVAILABLE model busy")

    from app.config import get_settings

    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        with caplog.at_level(logging.WARNING, logger="docugo"):
            res = TestClient(app).get("/api/_boom")
    finally:
        app.dependency_overrides.clear()
    assert res.status_code == 502
    assert "503 UNAVAILABLE model busy" in caplog.text
