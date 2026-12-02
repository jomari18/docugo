"use client";

import { useState } from "react";

import type { Answer } from "@/lib/api";

type Props = { question: string; answer: Answer };

export function AnswerCard({ question, answer }: Props) {
  const [open, setOpen] = useState<number | null>(null);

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

        {answer.citations.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {answer.citations.map((c, i) => (
              <button
                key={`${c.document_id}-${c.page}-${i}`}
                type="button"
                aria-expanded={open === i}
                onClick={() => setOpen(open === i ? null : i)}
                className="rounded-full border border-primary/40 bg-primary/10 px-3 py-1 text-xs font-medium text-primary-soft transition hover:bg-primary/20"
              >
                📄 {c.document_name} · p. {c.page}
              </button>
            ))}
          </div>
        )}

        {open !== null && answer.citations[open] && (
          <blockquote className="mt-3 border-l-2 border-accent pl-3 text-sm italic text-muted">
            “{answer.citations[open].quote}”
          </blockquote>
        )}
      </div>
    </article>
  );
}
