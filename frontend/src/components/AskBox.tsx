"use client";

import { useState } from "react";

type Props = { onAsk: (question: string) => void; busy: boolean; disabled: boolean };

export const EXAMPLES = [
  "How much death benefit does a Punong Barangay's family get?",
  "Paano mag-apply ng OJT sa DILG?",
  "Where can I send feedback or complaints?",
];

export function AskBox({ onAsk, busy, disabled }: Props) {
  const [text, setText] = useState("");
  const trimmed = text.trim();
  const valid = trimmed.length >= 3 && trimmed.length <= 500;

  function submit(question: string) {
    if (busy || disabled) return;
    onAsk(question);
    setText("");
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {EXAMPLES.map((q) => (
          <button
            key={q}
            type="button"
            disabled={busy || disabled}
            onClick={() => submit(q)}
            className="rounded-full border border-line bg-card px-3 py-1.5 text-xs text-muted transition hover:border-accent hover:text-fg disabled:opacity-50"
          >
            {q}
          </button>
        ))}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (valid) submit(trimmed);
        }}
        className="flex items-end gap-2 rounded-2xl border border-line bg-card p-2 focus-within:border-primary"
      >
        <label htmlFor="question" className="sr-only">
          Ask a question about your documents
        </label>
        <textarea
          id="question"
          rows={1}
          maxLength={500}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              if (valid) submit(trimmed);
            }
          }}
          placeholder="Ask in English or Taglish…"
          className="max-h-40 min-h-10 flex-1 resize-none bg-transparent px-2 py-2 text-[15px] text-fg placeholder:text-muted focus:outline-none"
        />
        <button
          type="submit"
          disabled={!valid || busy || disabled}
          className="rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-40"
        >
          {busy ? "Thinking…" : "Ask"}
        </button>
      </form>
    </div>
  );
}
