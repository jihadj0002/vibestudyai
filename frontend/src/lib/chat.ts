import {
  API_BASE,
  type ExplanationStyle,
  type MessageData,
  type MessageSiblingData,
} from "@/lib/api";

export const EXPLANATION_STYLES: Exclude<ExplanationStyle, "">[] = [
  "simple",
  "detailed",
  "faculty",
  "derivation",
  "exam",
  "revision_notes",
  "analogies",
];

export interface SseEvent {
  event: string;
  data: unknown;
}

export interface ChatStreamHandlers {
  onSnapshot?: (message: MessageData) => void;
  onDelta?: (text: string) => void;
  onDone?: (message: MessageData | null) => void;
  onError?: (detail: string, message?: MessageData | null) => void;
  onEvent?: (event: SseEvent) => void;
}

export class SseParser {
  private buffer = "";
  private eventName = "";
  private dataLines: string[] = [];

  push(chunk: string): SseEvent[] {
    this.buffer += chunk;
    const events: SseEvent[] = [];
    let newline = this.buffer.indexOf("\n");
    while (newline !== -1) {
      let line = this.buffer.slice(0, newline);
      this.buffer = this.buffer.slice(newline + 1);
      if (line.endsWith("\r")) line = line.slice(0, -1);
      this.processLine(line, events);
      newline = this.buffer.indexOf("\n");
    }
    return events;
  }

  flush(): SseEvent[] {
    const events: SseEvent[] = [];
    if (this.buffer.length > 0) {
      const line = this.buffer.endsWith("\r") ? this.buffer.slice(0, -1) : this.buffer;
      this.buffer = "";
      this.processLine(line, events);
    }
    this.dispatch(events);
    return events;
  }

  private processLine(line: string, events: SseEvent[]) {
    if (line === "") {
      this.dispatch(events);
      return;
    }
    if (line.startsWith(":")) return;
    const separator = line.indexOf(":");
    const field = separator === -1 ? line : line.slice(0, separator);
    let value = separator === -1 ? "" : line.slice(separator + 1);
    if (value.startsWith(" ")) value = value.slice(1);
    if (field === "event") {
      this.eventName = value;
    } else if (field === "data") {
      this.dataLines.push(value);
    }
  }

  private dispatch(events: SseEvent[]) {
    if (this.dataLines.length === 0) {
      this.eventName = "";
      return;
    }
    const raw = this.dataLines.join("\n");
    let data: unknown = raw;
    try {
      data = JSON.parse(raw) as unknown;
    } catch {
      data = raw;
    }
    events.push({ event: this.eventName || "message", data });
    this.eventName = "";
    this.dataLines = [];
  }
}

function dispatchStreamEvent(event: SseEvent, handlers: ChatStreamHandlers) {
  const data = (event.data ?? {}) as { message?: MessageData; text?: string; detail?: string };
  if (event.event === "snapshot" && data.message) {
    handlers.onSnapshot?.(data.message);
  } else if (event.event === "delta" && typeof data.text === "string" && data.text) {
    handlers.onDelta?.(data.text);
  } else if (event.event === "done") {
    handlers.onDone?.(data.message ?? null);
  } else if (event.event === "error") {
    handlers.onError?.(data.detail ?? data.message?.error ?? "Stream error", data.message ?? null);
  }
  handlers.onEvent?.(event);
}

async function streamErrorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: string };
    if (body.detail) return body.detail;
  } catch {
    // fall through to the status message
  }
  return `Stream failed with status ${response.status}`;
}

export async function streamAssistantEvents(
  streamUrl: string,
  handlers: ChatStreamHandlers,
  signal?: AbortSignal,
): Promise<void> {
  const response = await fetch(`${API_BASE}${streamUrl}`, {
    credentials: "include",
    headers: { Accept: "text/event-stream" },
    signal,
  });
  if (!response.ok) {
    throw new Error(await streamErrorDetail(response));
  }
  if (!response.body) {
    throw new Error("Streaming is not supported in this browser.");
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  const parser = new SseParser();
  const handle = (events: SseEvent[]) => {
    for (const event of events) dispatchStreamEvent(event, handlers);
  };
  try {
    for (;;) {
      if (signal?.aborted) break;
      const { done, value } = await reader.read();
      if (done) break;
      if (value) handle(parser.push(decoder.decode(value, { stream: true })));
    }
    if (!signal?.aborted) {
      handle(parser.push(decoder.decode()));
      handle(parser.flush());
    }
  } finally {
    reader.releaseLock();
  }
}

export function updateMessage(messages: MessageData[], updated: MessageData): MessageData[] {
  const index = messages.findIndex((message) => message.id === updated.id);
  if (index === -1) return [...messages, updated];
  const next = [...messages];
  next[index] = updated;
  return next;
}

export function appendMessageDelta(messages: MessageData[], messageId: number, text: string): MessageData[] {
  return messages.map((message) =>
    message.id === messageId ? { ...message, content: message.content + text } : message,
  );
}

export function siblingTarget(message: MessageData, direction: -1 | 1): MessageSiblingData | null {
  const index = message.sibling_index + direction;
  if (index < 0 || index >= message.siblings.length) return null;
  return message.siblings[index];
}

export function isActiveStatus(status: MessageData["status"]): boolean {
  return status === "pending" || status === "streaming";
}
