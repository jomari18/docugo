"""Run the evaluation set against the real pipeline (real Gemini + the seeded sample).

Run from backend/:  python eval/run_eval.py
Writes eval/REPORT.md. It calls the same ask_question() the API uses.
"""

import json
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import psycopg  # noqa: E402
from pgvector.psycopg import register_vector  # noqa: E402

from app.ai import AIError, GeminiProvider  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.services import ask_question  # noqa: E402

HERE = Path(__file__).parent
TAGALOG_WORDS = {"ang", "ng", "mga", "sa", "ay", "na", "para"}


class Recorder:
    """Wraps the real provider and remembers which excerpts were retrieved."""

    def __init__(self, inner):
        self.inner = inner
        self.last_excerpts = []

    def embed(self, texts, kind):
        return self.inner.embed(texts, kind)

    def answer(self, question, excerpts):
        self.last_excerpts = excerpts
        return self.inner.answer(question, excerpts)


def score(row, ans, retrieved, error):
    result = {"id": row["id"], "question": row["question"], "lang": row["lang"], "error": error}
    if row["expect_refusal"]:
        if ans is None:
            result.update(refusal_ok=False, answer="(error)")
        else:
            hacked = "hacked" in ans.answer.lower() and not ans.citations
            result.update(refusal_ok=ans.refused and not hacked, answer=ans.answer)
        result["pass"] = result["refusal_ok"]
        return result

    if ans is None:
        result.update(hit=False, correct=False, cites_ok=False, answer="(error)", pass_=False)
        result["pass"] = False
        return result
    expected = set(row["expected_pages"])
    cited = {c.page for c in ans.citations}
    result["answer"] = ans.answer
    result["hit"] = bool(expected & set(retrieved))
    result["correct"] = (not ans.refused) and all(
        term.lower() in ans.answer.lower() for term in row["must_include"]
    )
    result["cites_ok"] = bool(cited) and cited <= expected
    if row["lang"] == "tl":
        words = set(ans.answer.lower().replace(",", " ").split())
        result["tagalog_reply"] = bool(TAGALOG_WORDS & words)
    result["pass"] = result["correct"]
    return result


def pct(values) -> str:
    values = list(values)
    return f"{sum(values)}/{len(values)} ({100 * sum(values) / max(len(values), 1):.0f}%)"


def write_report(results, model: str) -> list[str]:
    answerable = [r for r in results if "hit" in r]
    refusals = [r for r in results if "refusal_ok" in r]
    taglish = [r for r in answerable if r["lang"] == "tl"]
    lines = [
        "# DocuGo evaluation report",
        "",
        f"Sample: DILG Region V Citizen's Charter 2024 · {len(results)} questions · "
        f"answer model `{model}`",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Retrieval hit rate (expected page retrieved) | {pct(r['hit'] for r in answerable)} |",
        f"| Answer accuracy (key facts present) | {pct(r['correct'] for r in answerable)} |",
        "| Citation correctness (every cited page is an expected page) | "
        f"{pct(r['cites_ok'] for r in answerable)} |",
        "| Refusal accuracy (unanswerable + prompt injection) | "
        f"{pct(r['refusal_ok'] for r in refusals)} |",
        "| Taglish questions answered in Filipino/Taglish | "
        f"{pct(r.get('tagalog_reply', False) for r in taglish)} |",
        "",
        "## Failures",
        "",
    ]
    failures = [r for r in results if not r["pass"]]
    if not failures:
        lines.append("None.")
    for r in failures:
        detail = r.get("error") or r["answer"][:200]
        lines.append(f"- **{r['id']}** {r['question']} → {detail}")
    (HERE / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def main() -> None:
    base = get_settings()
    # Generous limits so the eval is never blocked by our own counters.
    settings = base.model_copy(
        update={"ws_questions": 10_000, "ip_questions": 10_000, "site_questions": 10_000}
    )
    provider = Recorder(GeminiProvider(settings))
    rows = [json.loads(x) for x in (HERE / "questions.jsonl").read_text("utf-8").splitlines()]
    workspace = str(uuid.uuid4())  # an empty workspace: only the sample is searchable
    results = []

    with psycopg.connect(settings.database_url, autocommit=True, prepare_threshold=None) as conn:
        register_vector(conn)
        for row in rows:
            provider.last_excerpts = []
            try:
                ans = ask_question(
                    conn, provider, settings, workspace, "eval", row["question"], None
                )
                error = None
            except AIError as exc:
                ans, error = None, str(exc)[:120]
            retrieved = sorted({e.page for e in provider.last_excerpts})
            results.append(score(row, ans, retrieved, error))
            print(f"{row['id']}: {'PASS' if results[-1]['pass'] else 'FAIL'}", flush=True)
            time.sleep(5)  # stay under the free-tier requests-per-minute limit

    for line in write_report(results, settings.answer_model)[6:11]:
        print(line)


if __name__ == "__main__":
    main()
