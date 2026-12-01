import os
from pathlib import Path

import psycopg
import pytest
from pgvector.psycopg import register_vector

from app import db as repo
from app.models import Chunk
from tests.fakes import fake_vector

SCHEMA = (Path(__file__).resolve().parents[1] / "db" / "schema.sql").read_text()
TEST_SCHEMA = SCHEMA.split("-- SUPABASE ONLY BELOW")[0]


@pytest.fixture(scope="session")
def database_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL not set (start a pgvector container)")
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("drop table if exists chunks, documents, usage_counters cascade")
        conn.execute(TEST_SCHEMA)
    return url


@pytest.fixture
def db(database_url):
    with psycopg.connect(database_url, autocommit=True) as conn:
        register_vector(conn)
        conn.execute("truncate chunks, documents, usage_counters restart identity cascade")
        yield conn


def add_doc(conn, workspace_id, name="Guide.pdf", texts=("hello world text",), is_sample=False):
    chunks = [Chunk(page=i + 1, index=i, text=t) for i, t in enumerate(texts)]
    return repo.create_document(
        conn, workspace_id, name, len(texts), is_sample, chunks, [fake_vector(t) for t in texts]
    )


@pytest.fixture
def sample_doc(db):
    return add_doc(db, None, name="Sample Charter.pdf", texts=("sample office hours",),
                   is_sample=True)
