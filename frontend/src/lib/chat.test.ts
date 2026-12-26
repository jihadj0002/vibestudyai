import { afterEach, describe, expect, it, vi } from "vitest";

import type { MessageData } from "@/lib/api";
import {
  EXPLANATION_STYLES,
  SseParser,
  appendMessageDelta,
  isActiveStatus,
  siblingTarget,
  streamAssistantEvents,
  updateMessage,
} from "@/lib/chat";

function message(id: number, overrides: Partial<MessageData> = {}): MessageData {
  return {
    id,
    conversation: 1,
    parent: null,
    role: "assistant",
    content: "Hello",
    status: "complete",
    model_id: "mock/low",
    provider: "mock",
    prompt_tokens: 1,
    completion_tokens: 1,
    cost_usd: "0.000000",
    credits: "0.000000",
    error: "",
    siblings: [],
    sibling_index: 0,
    bookmarked: false,
    rating: "",
    reported: false,
    created_at: "2026-12-25T00:00:00Z",
    updated_at: "2026-12-25T00:00:00Z",
    ...overrides,
  };
}

function chunkedResponse(chunks: string[]) {
  const encoder = new TextEncoder();
  let index = 0;
  const reader = {
    read: async () => {
      if (index >= chunks.length) return { done: true, value: undefined };
      const value = encoder.encode(chunks[index]);
      index += 1;
      return { done: false, value };
    },
    releaseLock: () => undefined,
  };
  return {
    ok: true,
    status: 200,
    body: { getReader: () => reader },
    json: async () => ({}),
  };
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("SseParser", () => {
  it("parses events split across chunks, ignores comments and handles CRLF", () => {
    const parser = new SseParser();
    expect(parser.push('event: delta\ndata: {"te')).toEqual([]);
    const events = parser.push('xt":"Hi"}\n\n: ping\n\nevent: done\r\ndata: {"ok":true}\r\n\r\n');
    expect(events).toEqual([
      { event: "delta", data: { text: "Hi" } },
      { event: "done", data: { ok: true } },
    ]);
  });

  it("joins multi-line data and flushes the final event without a blank line", () => {
    const parser = new SseParser();
    expect(parser.push('event: note\ndata: line one\ndata: line two\n\nevent: error\ndata: {"detail":"x"}')).toEqual([
      { event: "note", data: "line one\nline two" },
    ]);
    expect(parser.flush()).toEqual([{ event: "error", data: { detail: "x" } }]);
  });
});

describe("streamAssistantEvents", () => {
  it("dispatches snapshot, delta and done events", async () => {
    const snapshot = message(5, { content: "", status: "streaming" });
    const done = message(5, { content: "Hello world", status: "complete" });
    const fetchMock = vi.fn().mockResolvedValue(
      chunkedResponse([
        `event: snapshot\ndata: ${JSON.stringify({ message: snapshot })}\n\n`,
        'event: delta\ndata: {"text":"Hello "}\n\nevent: de',
        'lta\ndata: {"text":"world"}\n\nevent: done\ndata: ',
        `${JSON.stringify({ message: done })}\n\n`,
      ]),
    );
    vi.stubGlobal("fetch", fetchMock);

    const seen: string[] = [];
    let streamed = "";
    await streamAssistantEvents("/api/v1/ai/stream/5/", {
      onSnapshot: (item) => seen.push(`snapshot:${item.status}`),
      onDelta: (text) => {
        streamed += text;
        seen.push(`delta:${text}`);
      },
      onDone: (item) => seen.push(`done:${item?.status}`),
      onError: (detail) => seen.push(`error:${detail}`),
    });

    expect(seen).toEqual(["snapshot:streaming", "delta:Hello ", "delta:world", "done:complete"]);
    expect(streamed).toBe("Hello world");
  });

  it("dispatches error events with message details", async () => {
    const failed = message(7, { content: "", status: "error", error: "All providers failed" });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        chunkedResponse([`event: error\ndata: ${JSON.stringify({ message: failed })}\n\n`]),
      ),
    );

    let detail = "";
    let status = "";
    await streamAssistantEvents("/api/v1/ai/stream/7/", {
      onError: (value, item) => {
        detail = value;
        status = item?.status ?? "";
      },
    });

    expect(detail).toBe("All providers failed");
    expect(status).toBe("error");
  });

  it("throws the API detail when the stream request fails", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 404,
        body: null,
        json: async () => ({ detail: "Not found." }),
      }),
    );
    await expect(streamAssistantEvents("/api/v1/ai/stream/9/", {})).rejects.toThrow("Not found.");
  });
});

describe("chat helpers", () => {
  it("exposes all prompt-level explanation styles", () => {
    expect(EXPLANATION_STYLES).toContain("faculty");
    expect(EXPLANATION_STYLES).toContain("revision_notes");
    expect(EXPLANATION_STYLES).toHaveLength(7);
  });
  it("updates and appends deltas only to the target message", () => {
    const first = message(1, { content: "a" });
    const second = message(2, { content: "b" });
    const updated = updateMessage([first, second], message(1, { content: "A" }));
    expect(updated.map((item) => item.content)).toEqual(["A", "b"]);
    expect(appendMessageDelta([first, second], 2, "!").map((item) => item.content)).toEqual([
      "a",
      "b!",
    ]);
    expect(updateMessage([first], message(3, { content: "c" }))).toHaveLength(2);
  });

  it("navigates sibling branches and detects active statuses", () => {
    const withSiblings = message(10, {
      sibling_index: 1,
      siblings: [
        { id: 8, role: "assistant", preview: "first", created_at: "2026-12-25T00:00:00Z" },
        { id: 10, role: "assistant", preview: "second", created_at: "2026-12-25T00:01:00Z" },
        { id: 12, role: "assistant", preview: "third", created_at: "2026-12-25T00:02:00Z" },
      ],
    });
    expect(siblingTarget(withSiblings, -1)?.id).toBe(8);
    expect(siblingTarget(withSiblings, 1)?.id).toBe(12);
    expect(siblingTarget(message(20), 1)).toBeNull();
    expect(isActiveStatus("pending")).toBe(true);
    expect(isActiveStatus("streaming")).toBe(true);
    expect(isActiveStatus("complete")).toBe(false);
    expect(isActiveStatus("stopped")).toBe(false);
    expect(isActiveStatus("error")).toBe(false);
  });
});
