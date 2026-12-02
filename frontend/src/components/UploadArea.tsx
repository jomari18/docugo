"use client";

import { useRef, useState } from "react";

type Props = { onUpload: (file: File) => Promise<void>; uploading: boolean; disabled: boolean };

export const UPLOAD_WARNING =
  "Don't upload sensitive documents. Text is processed by Google Gemini (free tier).";

export function UploadArea({ onUpload, uploading, disabled }: Props) {
  const input = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  async function handle(files: FileList | null) {
    const file = files?.[0];
    if (file) await onUpload(file);
    if (input.current) input.current.value = "";
  }

  return (
    <section className="space-y-2">
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          if (!disabled && !uploading) void handle(e.dataTransfer.files);
        }}
        className={`rounded-2xl border border-dashed p-5 text-center transition ${
          dragging ? "border-primary bg-primary/10" : "border-line bg-panel"
        }`}
      >
        <p className="text-sm text-fg">Drop a PDF here, or</p>
        <button
          type="button"
          disabled={disabled || uploading}
          onClick={() => input.current?.click()}
          className="mt-2 rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white transition hover:brightness-110 disabled:opacity-50"
        >
          {uploading ? "Reading your PDF…" : "Choose a PDF"}
        </button>
        <input
          ref={input}
          type="file"
          accept="application/pdf,.pdf"
          className="hidden"
          onChange={(e) => void handle(e.target.files)}
        />
        <p className="mt-2 text-xs text-muted">Text-based PDF · up to 5 MB · 50 pages · 3 files</p>
      </div>
      <p className="text-xs leading-relaxed text-warn">⚠ {UPLOAD_WARNING}</p>
      <p className="text-xs text-muted">Your files are private to this browser and deleted after 24 hours.</p>
    </section>
  );
}
