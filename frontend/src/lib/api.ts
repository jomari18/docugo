// Typed client for the DocuGo API. All calls go to /api on the same site
// (Netlify forwards them to the Python server), so the workspace cookie works.

export type DocumentInfo = {
  id: string;
  name: string;
  pages: number;
  is_sample: boolean;
  expires_at: string | null;
};

export type Citation = { document_id: string; document_name: string; page: number; quote: string };
export type Answer = { answer: string; refused: boolean; citations: Citation[] };

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const NETWORK_ERROR = "Can't reach the server. Please try again.";
const AI_BUSY = "The AI service is busy. Please try again.";

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, { credentials: "same-origin", ...init });
  } catch {
    throw new ApiError(0, NETWORK_ERROR);
  }
  if (!res.ok) {
    let message = "Something went wrong. Please try again.";
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") message = body.detail;
    } catch {
      // Not JSON: the proxy gave up waiting (502/504) or the server is waking up.
      if (res.status === 502 || res.status === 504) message = AI_BUSY;
    }
    throw new ApiError(res.status, message);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export async function health(): Promise<boolean> {
  try {
    const body = await request<{ ok: boolean }>("/api/health");
    return body.ok === true;
  } catch {
    return false;
  }
}

export async function listDocuments(): Promise<DocumentInfo[]> {
  return (await request<{ documents: DocumentInfo[] }>("/api/documents")).documents;
}

export function uploadDocument(file: File): Promise<DocumentInfo> {
  const form = new FormData();
  form.append("file", file);
  return request<DocumentInfo>("/api/documents", { method: "POST", body: form });
}

export function deleteDocument(id: string): Promise<void> {
  return request<void>(`/api/documents/${encodeURIComponent(id)}`, { method: "DELETE" });
}

export function ask(question: string, documentIds: string[] | null): Promise<Answer> {
  return request<Answer>("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, document_ids: documentIds }),
  });
}
