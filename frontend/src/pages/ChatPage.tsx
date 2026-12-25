import {
  Bot,
  Check,
  ChevronLeft,
  ChevronRight,
  MessageSquarePlus,
  Pencil,
  RefreshCw,
  Send,
  Square,
  Trash2,
  X,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Navigate, useNavigate, useParams } from "react-router-dom";

import { Markdown } from "@/components/chat/Markdown";
import { Button } from "@/components/ui/button";
import { useI18n } from "@/i18n";
import {
  deleteConversation,
  fetchConversation,
  fetchConversations,
  fetchCourse,
  fetchCourses,
  sendChat,
  stopMessage,
  streamUrlFor,
  type ChatPower,
  type ChatRequest,
  type ChatResponse,
  type ConversationData,
  type ConversationDetailData,
  type CourseData,
  type MessageData,
  type TopicData,
} from "@/lib/api";
import { useAuth } from "@/lib/auth";
import {
  appendMessageDelta,
  isActiveStatus,
  siblingTarget,
  streamAssistantEvents,
  updateMessage,
} from "@/lib/chat";
import { cn } from "@/lib/utils";

const POWERS: ChatPower[] = ["auto", "low", "medium", "high"];

function errorText(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback;
}

export function ChatPage() {
  const { t } = useI18n();
  const { user, loading: authLoading } = useAuth();
  const navigate = useNavigate();
  const params = useParams();
  const parsedRouteId = params.id ? Number(params.id) : null;
  const validRouteId =
    parsedRouteId !== null && Number.isInteger(parsedRouteId) && parsedRouteId > 0
      ? parsedRouteId
      : null;
  const invalidRoute = params.id !== undefined && validRouteId === null;

  const [conversations, setConversations] = useState<ConversationData[]>([]);
  const [listLoaded, setListLoaded] = useState(false);
  const [conversation, setConversation] = useState<ConversationDetailData | null>(null);
  const [messages, setMessages] = useState<MessageData[]>([]);
  const [loadingConversation, setLoadingConversation] = useState(false);
  const [notFound, setNotFound] = useState(false);
  const [courses, setCourses] = useState<CourseData[]>([]);
  const [courseId, setCourseId] = useState<number | null>(null);
  const [topics, setTopics] = useState<TopicData[]>([]);
  const [topicId, setTopicId] = useState<number | null>(null);
  const [power, setPower] = useState<ChatPower>("auto");
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [streamingId, setStreamingId] = useState<number | null>(null);
  const [stopping, setStopping] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState("");
  const [error, setError] = useState("");

  const streamAbortRef = useRef<AbortController | null>(null);
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const skipLoadRef = useRef<number | null>(null);

  const busy = sending || streamingId !== null;

  const loadConversations = async () => {
    try {
      setConversations(await fetchConversations());
    } catch (err: unknown) {
      setError(errorText(err, t.chat.errorFallback));
    } finally {
      setListLoaded(true);
    }
  };

  const tailAssistant = async (convId: number, assistant: MessageData, streamUrl?: string) => {
    streamAbortRef.current?.abort();
    const controller = new AbortController();
    streamAbortRef.current = controller;
    setStreamingId(assistant.id);
    try {
      await streamAssistantEvents(
        streamUrl ?? streamUrlFor(assistant.id),
        {
          onSnapshot: (message) => setMessages((prev) => updateMessage(prev, message)),
          onDelta: (text) => setMessages((prev) => appendMessageDelta(prev, assistant.id, text)),
          onDone: (message) => {
            if (message) setMessages((prev) => updateMessage(prev, message));
          },
          onError: (detail, message) => {
            if (message) setMessages((prev) => updateMessage(prev, message));
            setError(detail);
          },
        },
        controller.signal,
      );
      if (!controller.signal.aborted) {
        try {
          const data = await fetchConversation(convId, assistant.id);
          setConversation(data);
          setMessages(data.messages);
        } catch {
          // Keep the locally streamed messages if the final refresh fails.
        }
      }
    } catch (err: unknown) {
      if (!controller.signal.aborted) {
        setError(errorText(err, t.chat.errorFallback));
      }
    } finally {
      if (streamAbortRef.current === controller) {
        streamAbortRef.current = null;
        setStreamingId(null);
      }
      if (!controller.signal.aborted) void loadConversations();
    }
  };

  const loadConversation = async (convId: number, leaf?: number | null, silent = false) => {
    streamAbortRef.current?.abort();
    streamAbortRef.current = null;
    setStreamingId(null);
    if (!silent) {
      setLoadingConversation(true);
      setNotFound(false);
    }
    setError("");
    try {
      const data = await fetchConversation(convId, leaf);
      setConversation(data);
      setMessages(data.messages);
      setPower(data.power);
      setCourseId(data.course);
      setTopicId(data.topic);
      setEditingId(null);
      setEditDraft("");
      setNotFound(false);
      const last = data.messages[data.messages.length - 1];
      if (last && last.role === "assistant" && isActiveStatus(last.status)) {
        void tailAssistant(data.id, last);
      }
    } catch (err: unknown) {
      if (!silent) {
        setConversation(null);
        setMessages([]);
        setNotFound(true);
      }
      setError(errorText(err, t.chat.errorFallback));
    } finally {
      if (!silent) setLoadingConversation(false);
    }
  };

  const adoptResponse = async (response: ChatResponse) => {
    const convId = response.conversation.id;
    const data = await fetchConversation(convId, response.assistant_message.id);
    setConversation(data);
    setMessages(data.messages);
    setPower(data.power);
    setCourseId(data.course);
    setTopicId(data.topic);
    setEditingId(null);
    setEditDraft("");
    setNotFound(false);
    if (validRouteId !== convId) {
      skipLoadRef.current = convId;
      navigate(`/chat/${convId}`, { replace: true });
    }
    void loadConversations();
    const fresh =
      data.messages.find((message) => message.id === response.assistant_message.id) ??
      response.assistant_message;
    if (isActiveStatus(fresh.status)) {
      void tailAssistant(convId, fresh, response.stream_url);
    }
  };

  useEffect(() => {
    if (!user) return;
    void loadConversations();
    fetchCourses()
      .then(setCourses)
      .catch(() => setCourses([]));
  }, [user]);

  useEffect(() => {
    if (!user || courseId === null) {
      setTopics([]);
      return;
    }
    let active = true;
    fetchCourse(courseId)
      .then((detail) => {
        if (active) setTopics(detail.topics);
      })
      .catch(() => {
        if (active) setTopics([]);
      });
    return () => {
      active = false;
    };
  }, [user, courseId]);

  useEffect(() => {
    if (!user) return;
    if (validRouteId === null) {
      streamAbortRef.current?.abort();
      streamAbortRef.current = null;
      skipLoadRef.current = null;
      setStreamingId(null);
      setConversation(null);
      setMessages([]);
      setLoadingConversation(false);
      setNotFound(invalidRoute);
      setError("");
      return;
    }
    if (skipLoadRef.current === validRouteId) {
      skipLoadRef.current = null;
      return;
    }
    skipLoadRef.current = null;
    void loadConversation(validRouteId);
  }, [user, validRouteId, invalidRoute]);

  useEffect(() => {
    return () => {
      streamAbortRef.current?.abort();
    };
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView?.({ block: "end" });
  }, [messages]);

  if (authLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <p className="text-muted-foreground">{t.chat.loading}</p>
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  const handleNewChat = () => {
    streamAbortRef.current?.abort();
    streamAbortRef.current = null;
    setStreamingId(null);
    setConversation(null);
    setMessages([]);
    setDraft("");
    setEditingId(null);
    setEditDraft("");
    setError("");
    setNotFound(false);
    setPower("auto");
    setCourseId(null);
    setTopicId(null);
    setTopics([]);
    if (validRouteId !== null) navigate("/chat");
  };

  const submitMessage = async () => {
    const content = draft.trim();
    if (!content || busy) return;
    setSending(true);
    setError("");
    try {
      const payload: ChatRequest = { content, power, course: courseId, topic: topicId };
      if (conversation) {
        payload.conversation = conversation.id;
      }
      const response = await sendChat(payload);
      setDraft("");
      setEditingId(null);
      setEditDraft("");
      await adoptResponse(response);
    } catch (err: unknown) {
      setError(errorText(err, t.chat.errorFallback));
    } finally {
      setSending(false);
    }
  };

  const submitEdit = async () => {
    const content = editDraft.trim();
    if (!content || !conversation || editingId === null || busy) return;
    setSending(true);
    setError("");
    try {
      const response = await sendChat({
        conversation: conversation.id,
        edit_of: editingId,
        content,
        power,
      });
      await adoptResponse(response);
    } catch (err: unknown) {
      setError(errorText(err, t.chat.errorFallback));
    } finally {
      setSending(false);
    }
  };

  const handleRegenerate = async (assistantId: number) => {
    if (!conversation || busy) return;
    setSending(true);
    setError("");
    try {
      const response = await sendChat({
        conversation: conversation.id,
        regenerate: assistantId,
        power,
      });
      await adoptResponse(response);
    } catch (err: unknown) {
      setError(errorText(err, t.chat.errorFallback));
    } finally {
      setSending(false);
    }
  };

  const handleStop = async (assistantId: number) => {
    if (stopping) return;
    setStopping(true);
    try {
      const result = await stopMessage(assistantId);
      setMessages((prev) => updateMessage(prev, result.message));
    } catch (err: unknown) {
      setError(errorText(err, t.chat.errorFallback));
    } finally {
      setStopping(false);
    }
  };

  const handleSibling = (message: MessageData, direction: -1 | 1) => {
    const target = siblingTarget(message, direction);
    if (!target || !conversation || busy) return;
    void loadConversation(conversation.id, target.id, true);
  };

  const handleDelete = async (target: ConversationData) => {
    if (!window.confirm(t.chat.confirmDelete)) return;
    try {
      await deleteConversation(target.id);
      setConversations((prev) => prev.filter((item) => item.id !== target.id));
      if (conversation?.id === target.id || validRouteId === target.id) {
        handleNewChat();
      }
    } catch (err: unknown) {
      setError(errorText(err, t.chat.errorFallback));
    }
  };

  const beginEdit = (message: MessageData) => {
    setEditingId(message.id);
    setEditDraft(message.content);
    setError("");
  };

  const activeConversationId = conversation?.id ?? validRouteId;

  return (
    <div className="mx-auto flex h-[calc(100dvh-11.5rem)] min-h-[28rem] max-w-6xl flex-col gap-4 md:h-[calc(100dvh-7.5rem)] md:flex-row">
      <aside className="flex w-full shrink-0 flex-col gap-2 md:w-64">
        <div className="flex items-center justify-between gap-2">
          <h1 className="text-lg font-semibold">{t.chat.title}</h1>
          <Button size="sm" onClick={handleNewChat}>
            <MessageSquarePlus className="mr-1.5 h-3.5 w-3.5" />
            {t.chat.newChat}
          </Button>
        </div>
        <div className="flex gap-2 overflow-x-auto pb-1 md:min-h-0 md:flex-1 md:flex-col md:overflow-y-auto md:overflow-x-hidden md:pb-0">
          {!listLoaded ? (
            <p className="px-2 py-3 text-xs text-muted-foreground">{t.chat.loading}</p>
          ) : conversations.length === 0 ? (
            <div className="rounded-md border border-dashed border-border px-3 py-4 text-center md:w-full">
              <p className="text-sm font-medium">{t.chat.noConversations}</p>
              <p className="mt-1 text-xs text-muted-foreground">{t.chat.noConversationsHint}</p>
            </div>
          ) : (
            conversations.map((item) => (
              <div
                key={item.id}
                className={cn(
                  "group flex w-56 shrink-0 items-start gap-1 rounded-md border border-transparent px-2 py-2 transition-colors md:w-full",
                  item.id === activeConversationId
                    ? "border-primary/20 bg-primary/10 text-primary"
                    : "hover:bg-muted",
                )}
              >
                <button
                  type="button"
                  disabled={sending}
                  onClick={() => navigate(`/chat/${item.id}`)}
                  className="min-w-0 flex-1 text-left disabled:opacity-60"
                >
                  <p className="truncate text-sm font-medium">{item.title || t.chat.newChat}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {item.preview || item.course_name || "—"}
                  </p>
                </button>
                <button
                  type="button"
                  aria-label={t.chat.delete}
                  title={t.chat.delete}
                  onClick={() => void handleDelete(item)}
                  className="rounded p-1 text-muted-foreground opacity-70 hover:bg-destructive/10 hover:text-destructive md:opacity-0 md:group-hover:opacity-100"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      <section className="flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden rounded-lg border border-border bg-card">
        <div className="flex items-center justify-between gap-2 border-b border-border px-4 py-3">
          <div className="min-w-0">
            <h2 className="truncate text-base font-semibold">
              {conversation?.title || (validRouteId ? t.chat.loading : t.chat.emptyTitle)}
            </h2>
            <div className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
              {conversation?.course_name && (
                <span className="rounded-full bg-muted px-2 py-0.5">{conversation.course_name}</span>
              )}
              {conversation?.topic_name && (
                <span className="rounded-full bg-muted px-2 py-0.5">{conversation.topic_name}</span>
              )}
              {!conversation && !validRouteId && <span>{t.chat.subtitle}</span>}
              {streamingId !== null && <span>{t.chat.statuses.streaming}…</span>}
            </div>
          </div>
        </div>

        {error && (
          <p className="mx-4 mt-3 rounded-md border border-destructive/30 bg-destructive/10 px-3 py-2 text-sm text-destructive">
            {error}
          </p>
        )}

        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4">
          {loadingConversation ? (
            <div className="flex h-full items-center justify-center">
              <p className="text-sm text-muted-foreground">{t.chat.loading}</p>
            </div>
          ) : notFound ? (
            <div className="flex h-full flex-col items-center justify-center gap-2 text-center">
              <p className="text-base font-medium">{t.chat.notFound}</p>
              <p className="max-w-sm text-sm text-muted-foreground">{t.chat.notFoundHint}</p>
              <Button size="sm" variant="outline" onClick={handleNewChat}>
                {t.chat.newChat}
              </Button>
            </div>
          ) : messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center gap-2 px-4 text-center">
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-primary/10 text-primary">
                <Bot className="h-5 w-5" />
              </div>
              <p className="text-base font-medium">{t.chat.emptyTitle}</p>
              <p className="max-w-md text-sm text-muted-foreground">{t.chat.emptyHint}</p>
            </div>
          ) : (
            messages.map((message) => {
              const isUser = message.role === "user";
              const active = isActiveStatus(message.status);
              const mutedClass = isUser ? "text-primary-foreground/75" : "text-muted-foreground";
              const previousSibling = siblingTarget(message, -1);
              const nextSibling = siblingTarget(message, 1);

              if (editingId === message.id) {
                return (
                  <div key={message.id} className="flex justify-end">
                    <div className="w-full max-w-[92%] space-y-2 rounded-lg border border-primary/40 bg-background p-3 text-foreground sm:max-w-[85%]">
                      <p className="text-xs font-medium text-muted-foreground">
                        {t.chat.editingMessage}
                      </p>
                      <textarea
                        value={editDraft}
                        onChange={(event) => setEditDraft(event.target.value)}
                        rows={4}
                        className="w-full resize-y rounded-md border border-input bg-background px-2.5 py-2 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                      />
                      <div className="flex justify-end gap-2">
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => {
                            setEditingId(null);
                            setEditDraft("");
                          }}
                          disabled={sending}
                        >
                          <X className="mr-1 h-3.5 w-3.5" />
                          {t.chat.cancelEdit}
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          onClick={() => void submitEdit()}
                          disabled={!editDraft.trim() || busy}
                        >
                          <Check className="mr-1 h-3.5 w-3.5" />
                          {t.chat.saveEdit}
                        </Button>
                      </div>
                    </div>
                  </div>
                );
              }

              return (
                <div key={message.id} className={cn(isUser && "flex justify-end")}>
                  <div
                    className={cn(
                      "max-w-[92%] rounded-lg px-3.5 py-2.5 sm:max-w-[85%]",
                      isUser
                        ? "bg-primary text-primary-foreground"
                        : "border border-border bg-background",
                    )}
                  >
                    <div
                      className={cn(
                        "mb-1.5 flex flex-wrap items-center gap-2 text-[11px]",
                        mutedClass,
                      )}
                    >
                      {!isUser && <span className="font-medium">{message.model_id || "AI"}</span>}
                      {!isUser && message.status !== "complete" && (
                        <span>{t.chat.statuses[message.status]}</span>
                      )}
                      {message.siblings.length > 1 && (
                        <span className="inline-flex items-center gap-1">
                          <button
                            type="button"
                            aria-label={t.chat.previousBranch}
                            title={previousSibling?.preview || t.chat.previousBranch}
                            disabled={!previousSibling || busy}
                            onClick={() => handleSibling(message, -1)}
                            className="rounded p-0.5 hover:bg-foreground/10 disabled:opacity-40"
                          >
                            <ChevronLeft className="h-3.5 w-3.5" />
                          </button>
                          <span>
                            {message.sibling_index + 1} / {message.siblings.length}
                          </span>
                          <button
                            type="button"
                            aria-label={t.chat.nextBranch}
                            title={nextSibling?.preview || t.chat.nextBranch}
                            disabled={!nextSibling || busy}
                            onClick={() => handleSibling(message, 1)}
                            className="rounded p-0.5 hover:bg-foreground/10 disabled:opacity-40"
                          >
                            <ChevronRight className="h-3.5 w-3.5" />
                          </button>
                        </span>
                      )}
                      {isUser && (
                        <button
                          type="button"
                          onClick={() => beginEdit(message)}
                          disabled={busy}
                          className="inline-flex items-center gap-1 rounded px-1 py-0.5 hover:bg-foreground/10 disabled:opacity-40"
                        >
                          <Pencil className="h-3 w-3" />
                          {t.chat.edit}
                        </button>
                      )}
                      {!isUser && (
                        <button
                          type="button"
                          onClick={() => void handleRegenerate(message.id)}
                          disabled={busy}
                          className="inline-flex items-center gap-1 rounded px-1 py-0.5 hover:bg-foreground/10 disabled:opacity-40"
                        >
                          <RefreshCw className="h-3 w-3" />
                          {t.chat.regenerate}
                        </button>
                      )}
                    </div>

                    {isUser ? (
                      <p className="whitespace-pre-wrap text-sm">{message.content}</p>
                    ) : message.content ? (
                      <Markdown content={message.content} />
                    ) : active ? (
                      <p className="text-sm text-muted-foreground">{t.chat.thinking}</p>
                    ) : null}

                    {!isUser && active && message.content && (
                      <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-primary align-middle" />
                    )}

                    {!isUser && message.error && (
                      <p className="mt-2 rounded bg-destructive/10 px-2 py-1 text-xs text-destructive">
                        {message.error}
                      </p>
                    )}
                  </div>
                </div>
              );
            })
          )}
          <div ref={messagesEndRef} />
        </div>

        <form
          className="space-y-2 border-t border-border p-3"
          onSubmit={(event) => {
            event.preventDefault();
            void submitMessage();
          }}
        >
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-muted-foreground">
            <label className="inline-flex items-center gap-1.5">
              <span>{t.chat.power}</span>
              <select
                value={power}
                onChange={(event) => setPower(event.target.value as ChatPower)}
                className="rounded-md border border-input bg-background px-2 py-1 text-xs text-foreground"
              >
                {POWERS.map((option) => (
                  <option key={option} value={option}>
                    {t.chat.powers[option]}
                  </option>
                ))}
              </select>
            </label>
            <label className="inline-flex items-center gap-1.5">
              <span>{t.chat.course}</span>
              <select
                value={courseId ?? ""}
                onChange={(event) => {
                  const value = event.target.value;
                  setCourseId(value ? Number(value) : null);
                  setTopicId(null);
                }}
                className="max-w-[10rem] rounded-md border border-input bg-background px-2 py-1 text-xs text-foreground"
              >
                <option value="">{t.chat.noCourse}</option>
                {courses.map((course) => (
                  <option key={course.id} value={course.id}>
                    {course.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="inline-flex items-center gap-1.5">
              <span>{t.chat.topic}</span>
              <select
                value={topicId ?? ""}
                disabled={courseId === null}
                onChange={(event) => {
                  const value = event.target.value;
                  setTopicId(value ? Number(value) : null);
                }}
                className="max-w-[10rem] rounded-md border border-input bg-background px-2 py-1 text-xs text-foreground disabled:opacity-50"
              >
                <option value="">{t.chat.noTopic}</option>
                {topics.map((topic) => (
                  <option key={topic.id} value={topic.id}>
                    {topic.title}
                  </option>
                ))}
              </select>
            </label>
          </div>
          <div className="flex items-end gap-2">
            <textarea
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
                  event.preventDefault();
                  void submitMessage();
                }
              }}
              rows={2}
              placeholder={t.chat.inputPlaceholder}
              className="min-h-[44px] flex-1 resize-none rounded-md border border-input bg-background px-3 py-2 text-sm placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
            />
            {streamingId !== null ? (
              <Button
                type="button"
                variant="destructive"
                onClick={() => void handleStop(streamingId)}
                disabled={stopping}
              >
                <Square className="mr-1.5 h-3.5 w-3.5" />
                {stopping ? t.chat.stopping : t.chat.stop}
              </Button>
            ) : (
              <Button type="submit" disabled={!draft.trim() || busy}>
                <Send className="mr-1.5 h-3.5 w-3.5" />
                {t.chat.send}
              </Button>
            )}
          </div>
        </form>
      </section>
    </div>
  );
}
