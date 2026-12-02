import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, ask, listDocuments } from "./api";

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("uses the server's detail message on errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(JSON.stringify({ detail: "Daily limit reached. Please try again tomorrow." }), {
          status: 429,
        }),
      ),
    );
    const err = await ask("hello?", null).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(429);
    expect(err.message).toBe("Daily limit reached. Please try again tomorrow.");
  });

  it("gives a friendly message when the server can't be reached", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    const err = await listDocuments().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toBe("Can't reach the server. Please try again.");
  });

  it("sends document_ids and returns the answer", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ answer: "a", refused: false, citations: [] }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    const result = await ask("fee?", ["d1"]);
    expect(result.answer).toBe("a");
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/ask");
    expect(JSON.parse(init.body)).toEqual({ question: "fee?", document_ids: ["d1"] });
    expect(init.credentials).toBe("same-origin");
  });
});

describe("api client timeouts", () => {
  it("shows the AI-busy message when the proxy times out with a non-JSON 504", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("<html>Gateway Timeout</html>", { status: 504 })),
    );
    const err = await ask("slow question?", null).catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toBe("The AI service is busy. Please try again.");
  });
});
