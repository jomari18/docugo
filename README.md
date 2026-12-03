# DocuGo

**Ask your PDFs in English or Taglish. Every answer cites the page it came from, and DocuGo says so when the answer isn't in your documents.**

**Live demo:** https://docugo.netlify.app

![DocuGo answering a question with a page citation](docs/screenshot.jpg)

DocuGo is a retrieval-augmented generation (RAG) app with a hand-built pipeline in Python. No LangChain or LlamaIndex: every step is small, readable code. It comes with a built-in sample, the DILG Region V Citizen's Charter 2024 (264 pages), so you can try it without uploading anything.

## How the RAG pipeline works

1. **Read.** `pypdf` extracts text page by page, in memory. The PDF file itself is never saved.
2. **Chunk.** Each page is split into overlapping ~1,000-character chunks. A chunk never crosses a page, so every chunk has exactly one page number.
3. **Embed.** Gemini (`gemini-embedding-001`, 768 dimensions) turns each chunk into a vector, which is stored in Supabase Postgres with **pgvector**.
4. **Retrieve.** The question is embedded too, and the 6 closest chunks are found by cosine distance. The search only covers the sample and the visitor's own documents. If nothing is close enough, DocuGo refuses without calling the model.
5. **Answer.** Gemini answers **only** from those excerpts and returns JSON (validated against a schema) with a quote for each claim. Excerpts are wrapped in tags and escaped, so a PDF that says "ignore your instructions" is treated as data.
6. **Verify.** The code checks that every quote really appears in the excerpt it cites. Made-up quotes are dropped, and an answer left with no verified quote becomes a refusal.

```
Browser ──► Netlify (Next.js static site)
              │  /api/* proxied (same origin, so the workspace cookie works)
              ▼
           Render (FastAPI, Python 3.12)
              │  google-genai ──► Gemini (embeddings + answers)
              ▼
           Supabase Postgres + pgvector (chunks, daily limits)
```

## Evaluation

There are 34 questions against the sample document: 22 in English, 6 in Taglish, 5 that cannot be answered from the document, and 1 prompt-injection attempt. Run it with `python eval/run_eval.py`. The full report is in [`backend/eval/REPORT.md`](backend/eval/REPORT.md).

| Metric | Result |
|---|---|
| Retrieval hit rate (expected page retrieved) | 96% |
| Answer accuracy (key facts present) | 96% |
| Citation correctness (cited pages are the expected pages) | 93% |
| Refusal accuracy (unanswerable + prompt injection) | 100% |
| Taglish questions answered in Filipino/Taglish | 100% |

## Privacy and limits

- **No login.** Each browser gets a random workspace ID in an httpOnly cookie. Visitors never see each other's documents: every query is scoped by workspace in SQL.
- **Uploads are deleted after 24 hours.** A `pg_cron` job runs hourly, and only chunk text and embeddings are stored, never the PDF.
- **Honest note:** document text is sent to the **Google Gemini API (free tier)** to make embeddings and answers. Google may use free-tier content to improve its products, so the app warns visitors not to upload sensitive documents. The 24-hour deletion covers DocuGo's own storage only.
- **Upload limits:** text-based PDFs only (scanned PDFs get a clear error), up to 5 MB, 50 pages and 3 documents per visitor.
- **Daily limits** per workspace, per IP and site-wide are enforced atomically in Postgres, so the free Gemini quota can't be drained.
- **Database access:** the browser never talks to Supabase. Row-level security is on with no public policies.

## Tech stack

- **Backend:** Python 3.12, FastAPI, Pydantic, pypdf, google-genai, psycopg 3, pgvector
- **Database:** Supabase Postgres (vector, pg_cron)
- **Frontend:** Next.js (static export), TypeScript, Tailwind CSS
- **Quality:** pytest (71 tests, including a real pgvector database in CI), Vitest (7 tests), ruff, ESLint, GitHub Actions
- **Hosting:** Render (API), Netlify (frontend)

## Run it locally

```bash
# database for tests
docker run -d -p 5433:5432 -e POSTGRES_PASSWORD=pg pgvector/pgvector:pg17

# backend
cd backend
python -m venv .venv && .venv/Scripts/activate   # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env          # add GEMINI_API_KEY and DATABASE_URL
TEST_DATABASE_URL=postgresql://postgres:pg@localhost:5433/postgres pytest
uvicorn app.main:app --port 8000

# frontend (proxies /api to localhost:8000 in dev)
cd ../frontend
npm install && npm run dev
```

Apply `backend/db/schema.sql` to your database, then seed the sample with `python scripts/seed_sample.py <file.pdf>`.

## Project layout

```
backend/app/      pdf.py · chunking.py · prompt.py · citations.py · ai.py · db.py · limits.py · services.py · main.py
backend/eval/     questions + runner + report
frontend/src/     page.tsx + components (DocumentsPanel, UploadArea, AskBox, AnswerCard, WakeBanner)
```

Built by **Jomari Candido**: [portfolio](https://jomaricandido.netlify.app) · [GitHub](https://github.com/jomari18)
