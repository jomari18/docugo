"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { AnswerCard } from "@/components/AnswerCard";
import { AskBox } from "@/components/AskBox";
import { DocumentsPanel } from "@/components/DocumentsPanel";
import { UploadArea } from "@/components/UploadArea";
import { WakeBanner } from "@/components/WakeBanner";
import {
  type Answer,
  ApiError,
  ask,
  deleteDocument,
  type DocumentInfo,
  health,
  listDocuments,
  uploadDocument,
} from "@/lib/api";

type Turn = { id: number; question: string; answer?: Answer; error?: string };
type ServerState = "waking" | "ready" | "failed";

export default function Home() {
  const [server, setServer] = useState<ServerState>("waking");
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [turns, setTurns] = useState<Turn[]>([]);
  const [busy, setBusy] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const nextId = useRef(1);
  const endRef = useRef<HTMLDivElement>(null);

  const refresh = useCallback(async () => {
    const docs = await listDocuments();
    setDocuments(docs);
    setSelected((prev) => {
      const ids = docs.map((d) => d.id);
      const kept = ids.filter((id) => prev.has(id));
      // New documents start selected.
      return new Set(prev.size === 0 ? ids : [...kept, ...ids.filter((id) => !prev.has(id))]);
    });
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const started = Date.now();
      while (!cancelled && Date.now() - started < 75_000) {
        if (await health()) {
          if (cancelled) return;
          setServer("ready");
          try {
            await refresh();
          } catch (e) {
            setNotice(e instanceof ApiError ? e.message : "Couldn't load documents.");
          }
          return;
        }
        await new Promise((r) => setTimeout(r, 3_000));
      }
      if (!cancelled) setServer("failed");
    })();
    return () => {
      cancelled = true;
    };
  }, [refresh]);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("docugo-theme");
      if (saved === "light" || saved === "dark") setTheme(saved);
    } catch {
      // storage unavailable: keep dark
    }
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("docugo-theme", theme);
    } catch {
      // ignore
    }
  }, [theme]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [turns]);

  async function handleUpload(file: File) {
    setUploading(true);
    setNotice(null);
    try {
      const doc = await uploadDocument(file);
      setNotice(`Added ${doc.name} (${doc.pages} pages).`);
      await refresh();
    } catch (e) {
      setNotice(e instanceof ApiError ? e.message : "Upload failed. Please try again.");
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(id: string) {
    setDeleting(id);
    try {
      await deleteDocument(id);
      await refresh();
    } catch (e) {
      setNotice(e instanceof ApiError ? e.message : "Delete failed.");
    } finally {
      setDeleting(null);
    }
  }

  function toggle(id: string) {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function handleAsk(question: string) {
    const id = nextId.current++;
    setTurns((t) => [...t, { id, question }]);
    setBusy(true);
    const ids = documents.map((d) => d.id);
    const allSelected = ids.every((d) => selected.has(d));
    try {
      const answer = await ask(question, allSelected ? null : ids.filter((d) => selected.has(d)));
      setTurns((t) => t.map((x) => (x.id === id ? { ...x, answer } : x)));
    } catch (e) {
      const error = e instanceof ApiError ? e.message : "Something went wrong.";
      setTurns((t) => t.map((x) => (x.id === id ? { ...x, error } : x)));
    } finally {
      setBusy(false);
    }
  }

  const ready = server === "ready";
  const userDocs = documents.filter((d) => !d.is_sample).length;
  const nothingSelected = documents.length > 0 && selected.size === 0;

  return (
    <div className="mx-auto flex min-h-dvh max-w-6xl flex-col px-4 pb-6 sm:px-6">
      <header className="flex items-center justify-between py-5">
        <div className="flex items-center gap-2.5">
          <span
            aria-hidden="true"
            className="grid size-9 place-items-center rounded-xl bg-gradient-to-br from-accent to-primary text-lg font-bold text-white"
          >
            D
          </span>
          <div>
            <h1 className="text-lg font-bold leading-tight">DocuGo</h1>
            <p className="text-xs text-muted">Ask your PDFs. Every answer cites its page.</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
          className="rounded-xl border border-line px-3 py-1.5 text-xs text-muted hover:text-fg"
          aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
        >
          {theme === "dark" ? "☀ Light" : "☾ Dark"}
        </button>
      </header>

      {server !== "ready" && (
        <div className="mb-4">
          <WakeBanner failed={server === "failed"} />
        </div>
      )}

      <div className="grid flex-1 gap-6 lg:grid-cols-[320px_1fr]">
        <aside className="space-y-5 rounded-3xl border border-line bg-panel p-4 lg:sticky lg:top-4 lg:self-start">
          <DocumentsPanel
            documents={documents}
            selected={selected}
            onToggle={toggle}
            onDelete={handleDelete}
            deleting={deleting}
          />
          <UploadArea
            onUpload={handleUpload}
            uploading={uploading}
            disabled={!ready || userDocs >= 3}
          />
          {notice && (
            <p role="status" className="rounded-xl bg-card px-3 py-2 text-xs text-fg">
              {notice}
            </p>
          )}
        </aside>

        <main className="flex min-h-[60vh] flex-col rounded-3xl border border-line bg-panel p-4 sm:p-6">
          <div className="flex-1 space-y-6" aria-live="polite">
            {turns.length === 0 ? (
              <div className="mx-auto max-w-md py-10 text-center">
                <p className="text-2xl font-bold">What do you want to know?</p>
                <p className="mt-2 text-sm text-muted">
                  Ask about the sample DILG Citizen&apos;s Charter, or upload your own PDF. DocuGo
                  only answers from your documents, and says so when the answer isn&apos;t there.
                </p>
              </div>
            ) : (
              turns.map((t) =>
                t.answer ? (
                  <AnswerCard key={t.id} question={t.question} answer={t.answer} />
                ) : (
                  <div key={t.id} className="space-y-3">
                    <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-primary px-4 py-2.5 text-sm text-white">
                      {t.question}
                    </p>
                    <p
                      className={`rounded-2xl border border-line bg-card p-4 text-sm ${
                        t.error ? "text-red-400" : "animate-pulse text-muted"
                      }`}
                    >
                      {t.error ?? "Searching your documents…"}
                    </p>
                  </div>
                ),
              )
            )}
            <div ref={endRef} />
          </div>
          <div className="mt-6">
            {nothingSelected && (
              <p className="mb-2 text-xs text-warn">Select at least one document to ask.</p>
            )}
            <AskBox onAsk={handleAsk} busy={busy} disabled={!ready || nothingSelected} />
          </div>
        </main>
      </div>

      <footer className="pt-6 text-center text-xs text-muted">
        Built by Jomari Candido · FastAPI · Gemini · pgvector ·{" "}
        <a className="underline hover:text-fg" href="https://github.com/jomari18/docugo">
          Source
        </a>
      </footer>
    </div>
  );
}
