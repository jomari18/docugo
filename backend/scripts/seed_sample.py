"""Embed the built-in sample document (is_sample = true). Needs GEMINI_API_KEY and
DATABASE_URL in backend/.env.

Run from backend/:  python scripts/seed_sample.py sample/<file>.pdf [--replace]
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402
from pgvector.psycopg import register_vector  # noqa: E402

from app import db as repo  # noqa: E402
from app.ai import GeminiProvider  # noqa: E402
from app.chunking import chunk_pages  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.pdf import read_pdf  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--name", help="display name (defaults to the file name)")
    parser.add_argument("--replace", action="store_true", help="delete the existing sample first")
    args = parser.parse_args()

    settings = get_settings()
    if not settings.gemini_api_key or not settings.database_url:
        sys.exit("Set GEMINI_API_KEY and DATABASE_URL in backend/.env first.")

    # The sample may be longer than the 50-page upload limit; it is ours, not a visitor's.
    pages = read_pdf(args.pdf.read_bytes(), max_bytes=50_000_000, max_pages=500)
    chunks = chunk_pages(pages)
    provider = GeminiProvider(settings)
    vectors: list[list[float]] = []
    texts = [c.text for c in chunks]
    for i in range(0, len(texts), 90):  # free tier: 100 embeddings per minute
        if i:
            time.sleep(62)
        vectors.extend(provider.embed(texts[i : i + 90], "document"))
        print(f"embedded {len(vectors)}/{len(texts)}", flush=True)

    with psycopg.connect(settings.database_url, autocommit=True, prepare_threshold=None) as conn:
        register_vector(conn)
        existing = conn.execute("select count(*) from documents where is_sample").fetchone()[0]
        if existing and not args.replace:
            sys.exit("A sample already exists. Use --replace to swap it.")
        if existing:
            conn.execute("delete from documents where is_sample")
        name = (args.name or args.pdf.name)[:100]
        repo.create_document(conn, None, name, len(pages), True, chunks, vectors)
    print(f"Seeded sample: {name} ({len(pages)} pages, {len(chunks)} chunks)")


if __name__ == "__main__":
    main()
