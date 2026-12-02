"use client";

import type { DocumentInfo } from "@/lib/api";

type Props = {
  documents: DocumentInfo[];
  selected: Set<string>;
  onToggle: (id: string) => void;
  onDelete: (id: string) => void;
  deleting: string | null;
};

function hoursLeft(expiresAt: string): string {
  const hours = Math.max(0, Math.round((new Date(expiresAt).getTime() - Date.now()) / 3_600_000));
  return hours <= 1 ? "deletes within the hour" : `deletes in ${hours} h`;
}

export function DocumentsPanel({ documents, selected, onToggle, onDelete, deleting }: Props) {
  return (
    <section aria-labelledby="docs-title" className="space-y-3">
      <h2 id="docs-title" className="text-xs font-semibold uppercase tracking-wider text-muted">
        Your documents
      </h2>
      <ul className="space-y-2">
        {documents.map((doc) => (
          <li
            key={doc.id}
            className="flex items-center gap-3 rounded-xl border border-line bg-card px-3 py-2.5"
          >
            <input
              type="checkbox"
              aria-label={`Ask ${doc.name}`}
              checked={selected.has(doc.id)}
              onChange={() => onToggle(doc.id)}
              className="size-4 accent-[var(--primary)]"
            />
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium text-fg" title={doc.name}>
                {doc.name}
              </p>
              <p className="text-xs text-muted">
                {doc.pages} pages ·{" "}
                {doc.is_sample ? (
                  <span className="text-accent">Sample</span>
                ) : (
                  hoursLeft(doc.expires_at ?? new Date().toISOString())
                )}
              </p>
            </div>
            {!doc.is_sample && (
              <button
                type="button"
                onClick={() => onDelete(doc.id)}
                disabled={deleting === doc.id}
                aria-label={`Delete ${doc.name}`}
                className="rounded-lg px-2 py-1 text-xs text-muted hover:bg-line hover:text-fg disabled:opacity-50"
              >
                {deleting === doc.id ? "…" : "Delete"}
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
