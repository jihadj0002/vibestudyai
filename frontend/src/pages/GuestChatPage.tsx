import { Bot, LogIn, Send, UserPlus } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";

import { Markdown } from "@/components/chat/Markdown";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useI18n } from "@/i18n";
import { ApiError, sendGuestChat, type ExplanationStyle } from "@/lib/api";
import { EXPLANATION_STYLES } from "@/lib/chat";

interface GuestEntry {
  id: number;
  role: "user" | "assistant";
  content: string;
  meta?: string;
}

export function GuestChatPage() {
  const { t } = useI18n();
  const [style, setStyle] = useState<ExplanationStyle>("");
  const [draft, setDraft] = useState("");
  const [entries, setEntries] = useState<GuestEntry[]>([]);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [allowance, setAllowance] = useState<{ limit: number; remaining: number } | null>(null);
  const nextId = useRef(1);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: "end" });
  }, [entries]);

  const limitReached = allowance !== null && allowance.remaining === 0;

  const submit = async () => {
    const content = draft.trim();
    if (!content || sending || limitReached) return;
    setSending(true);
    setError("");
    const userId = nextId.current++;
    setEntries((prev) => [...prev, { id: userId, role: "user", content }]);
    setDraft("");
    try {
      const response = await sendGuestChat({ content, explanation_style: style });
      setAllowance({ limit: response.limit, remaining: response.remaining });
      setEntries((prev) => [
        ...prev,
        {
          id: nextId.current++,
          role: "assistant",
          content: response.reply,
          meta: `${t.guest.replyBy} · ${response.model || response.provider}`,
        },
      ]);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : t.guest.errorFallback;
      if (err instanceof ApiError && err.status === 429) {
        const limit = Number(err.body?.limit ?? allowance?.limit ?? 0);
        const remaining = Number(err.body?.remaining ?? 0);
        setAllowance({ limit, remaining });
      }
      setError(message);
    } finally {
      setSending(false);
    }
  };

  const remainingText = allowance
    ? t.guest.remaining
        .replace("{remaining}", String(allowance.remaining))
        .replace("{limit}", String(allowance.limit))
    : "";

  return (
    <div className="mx-auto flex min-h-[70dvh] max-w-4xl flex-col gap-4">
      <div className="space-y-1">
        <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight md:text-3xl">
          <Bot className="h-6 w-6 text-primary" />
          {t.guest.title}
        </h1>
        <p className="text-sm text-muted-foreground md:text-base">{t.guest.subtitle}</p>
      </div>

      <Card className="flex min-h-[420px] flex-1 flex-col overflow-hidden">
        <CardHeader className="border-b border-border">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle>{t.guest.title}</CardTitle>
              <CardDescription>{remainingText || t.guest.subtitle}</CardDescription>
            </div>
            <label className="flex items-center gap-2 text-xs text-muted-foreground">
              <span>{t.guest.style}</span>
              <select
                value={style}
                onChange={(event) => setStyle(event.target.value as ExplanationStyle)}
                disabled={sending}
                className="rounded-md border border-input bg-background px-2 py-1 text-xs text-foreground"
              >
                <option value="">{t.chat.explanationStyles.default}</option>
                {EXPLANATION_STYLES.map((option) => (
                  <option key={option} value={option}>
                    {t.chat.explanationStyles[option]}
                  </option>
                ))}
              </select>
            </label>
          </div>
        </CardHeader>
        <CardContent className="flex min-h-0 flex-1 flex-col gap-3 p-4">
          <div className="min-h-[260px] flex-1 space-y-3 overflow-y-auto">
            {entries.length === 0 ? (
              <div className="flex h-full min-h-[240px] flex-col items-center justify-center gap-2 text-center">
                <div className="flex h-11 w-11 items-center justify-center rounded-full bg-primary/10 text-primary">
                  <Bot className="h-5 w-5" />
                </div>
                <p className="font-medium">{t.guest.emptyTitle}</p>
                <p className="max-w-md text-sm text-muted-foreground">{t.guest.emptyHint}</p>
              </div>
            ) : (
              entries.map((entry) => (
                <div
                  key={entry.id}
                  className={entry.role === "user" ? "flex justify-end" : "flex justify-start"}
                >
                  <div
                    className={
                      entry.role === "user"
                        ? "max-w-[90%] rounded-lg bg-primary px-3.5 py-2.5 text-sm text-primary-foreground"
                        : "max-w-[92%] rounded-lg border border-border bg-background px-3.5 py-2.5"
                    }
                  >
                    {entry.meta && (
                      <p className="mb-1 text-[11px] text-muted-foreground">{entry.meta}</p>
                    )}
                    {entry.role === "user" ? (
                      <p className="whitespace-pre-wrap">{entry.content}</p>
                    ) : (
                      <Markdown content={entry.content} />
                    )}
                  </div>
                </div>
              ))
            )}
            {sending && (
              <p className="text-sm text-muted-foreground">{t.guest.sending}</p>
            )}
            <div ref={endRef} />
          </div>

          {error && (
            <div className="space-y-2 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
              <p>{error}</p>
              {limitReached && <p>{t.guest.limitReached}</p>}
            </div>
          )}
          {limitReached && !error && (
            <div className="space-y-3 rounded-md border border-primary/30 bg-primary/5 px-3 py-3 text-sm">
              <p>{t.guest.limitReached}</p>
              <div className="flex flex-wrap gap-2">
                <Link to="/register">
                  <Button size="sm">
                    <UserPlus className="h-3.5 w-3.5" />
                    {t.guest.signUpCta}
                  </Button>
                </Link>
                <Link to="/login">
                  <Button size="sm" variant="outline">
                    <LogIn className="h-3.5 w-3.5" />
                    {t.guest.signInCta}
                  </Button>
                </Link>
              </div>
            </div>
          )}

          <div className="flex items-end gap-2 border-t border-border pt-3">
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  void submit();
                }
              }}
              rows={2}
              disabled={sending || limitReached}
              placeholder={t.guest.placeholder}
              className="min-h-[44px] flex-1 resize-none rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:opacity-50"
            />
            <Button type="submit" onClick={() => void submit()} disabled={!draft.trim() || sending || limitReached}>
              <Send className="h-3.5 w-3.5" />
              {t.guest.send}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
