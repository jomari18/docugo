"use client";

import { useState } from "react";

import type { Answer, Citation } from "@/lib/api";

type Props = { question: string; answer: Answer };

type PageGroup = { key: string; documentName: string; page: number; quotes: string[] };

/** One chip per document page; a page can have several supporting quotes. */
function groupByPage(citations: Citation[]): PageGroup[] {
  const groups = new Map<string, PageGroup>();
  for (const c of citations) {
    const key = `${c.document_id}:${c.page}`;
    const group = groups.get(key) ?? { key, documentName: c.document_name, page: c.page, quotes: [] };
    if (!group.quotes.includes(c.quote)) group.quotes.push(c.quote);
    groups.set(key, group);
  }
  return [...groups.values()];
}

export function AnswerCard({ question, answer }: Props) {
  const [open, setOpen] = useState<string | null>(null);
  const groups = groupByPage(answer.citations);
  const openGroup = groups.find((g) => g.key === open);

  return (
    <article
      data-testid="answer-card"
      data-refused={answer.refused ? "true" : "false"}
      className="space-y-3"
    >
      <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-primary px-4 py-2.5 text-sm text-white">
        {question}
      </p>

      <div
        className={
          answer.refused
            ? "rounded-2xl border border-warn/40 bg-warn/5 p-4"
            : "rounded-2xl border border-line bg-card p-4"
        }
      >
        {answer.refused && (
          <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-warn">
            Not in your documents
          </p>
        )}
        <p className="whitespace-pre-line text-[15px] leading-relaxed text-fg">{answer.answer}</p>

        {groups.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {groups.map((g) => (
              <button
                key={g.key}
                type="button"
                aria-expanded={open === g.key}
                onClick={() => setOpen(open === g.key ? null : g.key)}
                className="rounded-full border border-primary/40 bg-primary/10 px-3 py-1 text-xs font-medium text-primary-soft transition hover:bg-primary/20"
              >
                📄 {g.documentName} · p. {g.page}
              </button>
            ))}
          </div>
        )}

        {openGroup && (
          <div className="mt-3 space-y-2">
            {openGroup.quotes.map((quote) => (
              <blockquote key={quote} className="border-l-2 border-accent pl-3 text-sm italic text-muted">
                “{quote}”
              </blockquote>
            ))}
          </div>
        )}
      </div>
    </article>
  );
}
