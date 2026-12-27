import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Download,
  FileText,
  Link2,
  Loader2,
  RefreshCw,
  Trash2,
  Upload,
} from "lucide-react";
import { useCallback, useEffect, useId, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useI18n } from "@/i18n";
import {
  API_BASE,
  confirmDocumentVision,
  createUrlDocument,
  deleteDocument,
  fetchDocumentPages,
  fetchDocuments,
  refetchDocument,
  retryDocument,
  uploadDocument,
  type ContentHint,
  type DocumentData,
  type DocumentStatus,
  type ExtractedPageData,
  type IngestionStepStatus,
} from "@/lib/api";
import { cn } from "@/lib/utils";

interface DocumentsPanelProps {
  courseId?: number | null;
  conversationId?: number | null;
  ownerId?: number | null;
  canUpload?: boolean;
  compact?: boolean;
}

const DOC_STATUS_STYLE: Record<DocumentStatus, string> = {
  pending: "bg-muted text-muted-foreground",
  processing: "bg-blue-500/10 text-blue-700 dark:text-blue-300",
  needs_confirmation: "bg-amber-500/10 text-amber-700 dark:text-amber-300",
  ready: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  failed: "bg-destructive/10 text-destructive",
};

const STEP_STATUS_STYLE: Record<IngestionStepStatus, string> = {
  pending: "bg-muted text-muted-foreground",
  running: "bg-blue-500/10 text-blue-700 dark:text-blue-300",
  waiting: "bg-amber-500/10 text-amber-700 dark:text-amber-300",
  completed: "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300",
  skipped: "bg-muted text-muted-foreground",
  failed: "bg-destructive/10 text-destructive",
};

const ACTIVE_JOB_STATUSES = new Set(["pending", "running"]);

function errorText(err: unknown, fallback: string): string {
  return err instanceof Error ? err.message : fallback;
}

function formatBytes(size: number): string {
  if (!Number.isFinite(size) || size <= 0) return "";
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / (1024 * 1024)).toFixed(1)} MB`;
}

function isDocumentPolling(doc: DocumentData): boolean {
  if (doc.status === "pending" || doc.status === "processing") return true;
  return Boolean(doc.latest_job && ACTIVE_JOB_STATUSES.has(doc.latest_job.status));
}

export function DocumentsPanel({
  courseId = null,
  conversationId = null,
  ownerId = null,
  canUpload = true,
  compact = false,
}: DocumentsPanelProps) {
  const { t } = useI18n();
  const fileInputId = useId();
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [open, setOpen] = useState(!compact);
  const [documents, setDocuments] = useState<DocumentData[]>([]);
  const [loaded, setLoaded] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [mode, setMode] = useState<"file" | "url">("file");
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [contentHint, setContentHint] = useState<ContentHint>("auto");
  const [url, setUrl] = useState("");
  const [pendingAction, setPendingAction] = useState("");
  const [visionAction, setVisionAction] = useState("");
  const [expandedIds, setExpandedIds] = useState<Set<number>>(new Set());
  const [pagesById, setPagesById] = useState<Record<number, ExtractedPageData[]>>({});
  const [pagesLoadingId, setPagesLoadingId] = useState<number | null>(null);

  const load = useCallback(
    async (silent = false) => {
      if (!silent) {
        setLoading(true);
        setError("");
      }
      try {
        let data: DocumentData[];
        if (courseId !== null) {
          data = await fetchDocuments({ course: courseId });
        } else if (conversationId !== null) {
          data = await fetchDocuments({ conversation: conversationId });
        } else {
          data = await fetchDocuments({ scope: "personal" });
        }
        setDocuments(data);
      } catch (err: unknown) {
        if (!silent) setError(errorText(err, t.documents.errorFallback));
      } finally {
        if (!silent) {
          setLoaded(true);
          setLoading(false);
        }
      }
    },
    [courseId, conversationId, t.documents.errorFallback],
  );

  useEffect(() => {
    setLoaded(false);
    setExpandedIds(new Set());
    setPagesById({});
    void load();
  }, [load]);

  const anyPolling = documents.some(isDocumentPolling);
  useEffect(() => {
    if (!anyPolling) return;
    const timer = window.setInterval(() => {
      void load(true);
    }, 1500);
    return () => window.clearInterval(timer);
  }, [anyPolling, load]);

  const uploadScope = (): {
    course?: number | null;
    conversation?: number | null;
    scope: "personal" | "course" | "conversation";
    visibility?: "private" | "course";
  } => {
    if (courseId !== null) {
      return { course: courseId, scope: "course", visibility: "course" };
    }
    if (conversationId !== null) {
      return { conversation: conversationId, scope: "conversation", visibility: "private" };
    }
    return { scope: "personal" };
  };

  const submitFile = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file || pendingAction) return;
    setPendingAction("upload");
    setError("");
    try {
      const doc = await uploadDocument({
        file,
        title,
        content_hint: contentHint,
        ...uploadScope(),
      });
      setDocuments((prev) => [doc, ...prev.filter((item) => item.id !== doc.id)]);
      setFile(null);
      setTitle("");
      if (fileInputRef.current) fileInputRef.current.value = "";
      await load(true);
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setPendingAction("");
    }
  };

  const submitUrl = async (event: React.FormEvent) => {
    event.preventDefault();
    const trimmed = url.trim();
    if (!trimmed || pendingAction) return;
    setPendingAction("url");
    setError("");
    try {
      const doc = await createUrlDocument({
        url: trimmed,
        title,
        content_hint: contentHint,
        ...uploadScope(),
      });
      setDocuments((prev) => [doc, ...prev.filter((item) => item.id !== doc.id)]);
      setUrl("");
      setTitle("");
      await load(true);
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setPendingAction("");
    }
  };

  const removeDocument = async (doc: DocumentData) => {
    if (!window.confirm(t.documents.confirmDelete)) return;
    setPendingAction(`delete:${doc.id}`);
    setError("");
    try {
      await deleteDocument(doc.id);
      setDocuments((prev) => prev.filter((item) => item.id !== doc.id));
      setExpandedIds((prev) => {
        const next = new Set(prev);
        next.delete(doc.id);
        return next;
      });
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setPendingAction("");
    }
  };

  const retry = async (doc: DocumentData) => {
    setPendingAction(`retry:${doc.id}`);
    setError("");
    try {
      await retryDocument(doc.id);
      await load(true);
      setPagesById((prev) => {
        const next = { ...prev };
        delete next[doc.id];
        return next;
      });
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setPendingAction("");
    }
  };

  const refetch = async (doc: DocumentData) => {
    setPendingAction(`refetch:${doc.id}`);
    setError("");
    try {
      await refetchDocument(doc.id);
      await load(true);
      setPagesById((prev) => {
        const next = { ...prev };
        delete next[doc.id];
        return next;
      });
      if (expandedIds.has(doc.id)) {
        const pages = await fetchDocumentPages(doc.id);
        setPagesById((prev) => ({ ...prev, [doc.id]: pages }));
      }
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setPendingAction("");
    }
  };

  const reviewVision = async (doc: DocumentData, approved: boolean) => {
    const run = doc.latest_extraction;
    if (!run) return;
    setVisionAction(`${doc.id}:${approved ? "approve" : "decline"}`);
    setError("");
    try {
      await confirmDocumentVision(doc.id, run.id, approved);
      await load(true);
      if (expandedIds.has(doc.id)) {
        const pages = await fetchDocumentPages(doc.id);
        setPagesById((prev) => ({ ...prev, [doc.id]: pages }));
      }
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setVisionAction("");
    }
  };

  const togglePages = async (doc: DocumentData) => {
    const isOpen = expandedIds.has(doc.id);
    if (isOpen) {
      setExpandedIds((prev) => {
        const next = new Set(prev);
        next.delete(doc.id);
        return next;
      });
      return;
    }
    setExpandedIds((prev) => new Set(prev).add(doc.id));
    setPagesLoadingId(doc.id);
    try {
      const pages = await fetchDocumentPages(doc.id);
      setPagesById((prev) => ({ ...prev, [doc.id]: pages }));
    } catch (err: unknown) {
      setError(errorText(err, t.documents.errorFallback));
    } finally {
      setPagesLoadingId(null);
    }
  };

  if (compact && !open) {
    return (
      <div className="rounded-md border border-border bg-card p-2">
        <Button
          size="sm"
          variant="outline"
          className="w-full justify-between"
          onClick={() => setOpen(true)}
        >
          <span className="inline-flex items-center gap-1.5">
            <FileText className="h-3.5 w-3.5" />
            {t.documents.title} ({documents.length})
          </span>
          <ChevronDown className="h-3.5 w-3.5" />
        </Button>
      </div>
    );
  }

  const uploadControls = canUpload && (
    <div className="space-y-3">
      <div className="flex gap-1.5">
        <Button
          size="sm"
          variant={mode === "file" ? "default" : "outline"}
          onClick={() => setMode("file")}
        >
          <Upload className="h-3.5 w-3.5" />
          {t.documents.fileTab}
        </Button>
        <Button
          size="sm"
          variant={mode === "url" ? "default" : "outline"}
          onClick={() => setMode("url")}
        >
          <Link2 className="h-3.5 w-3.5" />
          {t.documents.urlTab}
        </Button>
      </div>

      {mode === "file" ? (
        <form className="space-y-2" onSubmit={submitFile}>
          <div className="space-y-1">
            <Label htmlFor={fileInputId} className="text-xs">
              {t.documents.chooseFile}
            </Label>
            <input
              ref={fileInputRef}
              id={fileInputId}
              type="file"
              accept=".pdf,.docx,.pptx,.xlsx,.txt,.md,.rst,.csv,.tsv,.json,.xml,.yaml,.yml,.py,.js,.jsx,.ts,.tsx,.java,.c,.h,.cpp,.hpp,.cs,.go,.rs,.rb,.php,.html,.htm,.css,.sql,.sh,.png,.jpg,.jpeg,.webp,.bmp,.tif,.tiff"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              className="block w-full cursor-pointer rounded-md border border-input bg-background text-xs file:mr-3 file:cursor-pointer file:border-0 file:bg-muted file:px-2 file:py-1.5 file:text-xs file:font-medium"
            />
            <p className="truncate text-[11px] text-muted-foreground">
              {file ? `${file.name} · ${formatBytes(file.size)}` : t.documents.noFile}
            </p>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            <Input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder={t.documents.titlePlaceholder}
              className="h-8 text-xs"
            />
            <select
              aria-label={t.documents.contentHint}
              value={contentHint}
              onChange={(event) => setContentHint(event.target.value as ContentHint)}
              className="h-8 rounded-md border border-input bg-background px-2 text-xs"
            >
              <option value="auto">{t.documents.contentHints.auto}</option>
              <option value="handwriting">{t.documents.contentHints.handwriting}</option>
              <option value="equation">{t.documents.contentHints.equation}</option>
            </select>
          </div>
          <Button type="submit" size="sm" disabled={!file || Boolean(pendingAction)}>
            {pendingAction === "upload" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Upload className="h-3.5 w-3.5" />
            )}
            {pendingAction === "upload" ? t.documents.uploading : t.documents.upload}
          </Button>
        </form>
      ) : (
        <form className="space-y-2" onSubmit={submitUrl}>
          <div className="space-y-1">
            <Label htmlFor="document-url" className="text-xs">
              {t.documents.urlTab}
            </Label>
            <Input
              id="document-url"
              type="url"
              value={url}
              onChange={(event) => setUrl(event.target.value)}
              placeholder={t.documents.urlPlaceholder}
              className="h-8 text-xs"
              required
            />
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            <Input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder={t.documents.titlePlaceholder}
              className="h-8 text-xs"
            />
            <select
              aria-label={t.documents.contentHint}
              value={contentHint}
              onChange={(event) => setContentHint(event.target.value as ContentHint)}
              className="h-8 rounded-md border border-input bg-background px-2 text-xs"
            >
              <option value="auto">{t.documents.contentHints.auto}</option>
              <option value="handwriting">{t.documents.contentHints.handwriting}</option>
              <option value="equation">{t.documents.contentHints.equation}</option>
            </select>
          </div>
          <Button type="submit" size="sm" disabled={!url.trim() || Boolean(pendingAction)}>
            {pendingAction === "url" ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <Link2 className="h-3.5 w-3.5" />
            )}
            {pendingAction === "url" ? t.documents.addingUrl : t.documents.addUrl}
          </Button>
        </form>
      )}
    </div>
  );

  const content = (
    <div className="space-y-3">
      {compact && (
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold">{t.documents.title}</span>
          <Button size="sm" variant="ghost" onClick={() => setOpen(false)}>
            <ChevronUp className="h-3.5 w-3.5" />
            {t.documents.hide}
          </Button>
        </div>
      )}

      {uploadControls}

      {error && (
        <p className="rounded-md border border-destructive/30 bg-destructive/10 px-2 py-1.5 text-xs text-destructive">
          {error}
        </p>
      )}

      {loading && !loaded ? (
        <p className="text-xs text-muted-foreground">{t.documents.loading}</p>
      ) : documents.length === 0 ? (
        <p className="rounded-md border border-dashed border-border px-3 py-4 text-center text-xs text-muted-foreground">
          {t.documents.noDocuments}
        </p>
      ) : (
        <div className="space-y-2">
          {documents.map((doc) => {
            const job = doc.latest_job;
            const run = doc.latest_extraction;
            const isOwner = ownerId !== null && doc.owner === ownerId;
            const pagesOpen = expandedIds.has(doc.id);
            const pages = pagesById[doc.id];
            const retrying = pendingAction === `retry:${doc.id}`;
            const refetching = pendingAction === `refetch:${doc.id}`;
            const approveBusy = visionAction === `${doc.id}:approve`;
            const declineBusy = visionAction === `${doc.id}:decline`;
            const version = doc.current_version;
            const estimate = run?.vision_estimate;

            return (
              <div key={doc.id} className="rounded-md border border-border bg-background p-2.5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <FileText className="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
                      <p className="truncate text-sm font-medium">{doc.title}</p>
                      <span
                        className={cn(
                          "rounded-full px-2 py-0.5 text-[10px] font-medium",
                          DOC_STATUS_STYLE[doc.status],
                        )}
                      >
                        {t.documents.statuses[doc.status]}
                      </span>
                    </div>
                    <div className="flex flex-wrap items-center gap-1.5 text-[11px] text-muted-foreground">
                      <span className="rounded bg-muted px-1.5 py-0.5">
                        {doc.source_type === "url"
                          ? t.documents.sourceUrl
                          : t.documents.sourceUpload}
                      </span>
                      <span className="rounded bg-muted px-1.5 py-0.5">
                        {t.documents.scopes[doc.scope]}
                      </span>
                      <span className="rounded bg-muted px-1.5 py-0.5">
                        {t.documents.visibilities[doc.visibility]}
                      </span>
                      {doc.page_count > 0 && (
                        <span>
                          {t.documents.pagesTitle}: {doc.page_count}
                        </span>
                      )}
                      {version?.size_bytes ? <span>{formatBytes(version.size_bytes)}</span> : null}
                    </div>
                    {doc.source_type === "url" && doc.source_url && (
                      <p className="truncate text-[11px] text-muted-foreground">{doc.source_url}</p>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-1">
                    {version && (
                      <a
                        href={`${API_BASE}${version.file_url}?download=1`}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex h-7 items-center gap-1 rounded-md border border-input bg-background px-2 text-[11px] font-medium hover:bg-muted"
                      >
                        <Download className="h-3 w-3" />
                        {t.documents.download}
                      </a>
                    )}
                    {isOwner && doc.source_type === "url" && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-7 px-2 text-[11px]"
                        disabled={Boolean(pendingAction)}
                        onClick={() => void refetch(doc)}
                      >
                        <RefreshCw
                          className={cn("h-3 w-3", refetching && "animate-spin")}
                        />
                        {t.documents.refetch}
                      </Button>
                    )}
                    {isOwner && doc.status === "failed" && job && (
                      <Button
                        size="sm"
                        variant="outline"
                        className="h-7 px-2 text-[11px]"
                        disabled={Boolean(pendingAction)}
                        onClick={() => void retry(doc)}
                      >
                        <RefreshCw className={cn("h-3 w-3", retrying && "animate-spin")} />
                        {t.documents.retry}
                      </Button>
                    )}
                    {isOwner && (
                      <Button
                        size="sm"
                        variant="ghost"
                        className="h-7 px-2 text-[11px] text-destructive"
                        disabled={Boolean(pendingAction)}
                        onClick={() => void removeDocument(doc)}
                      >
                        <Trash2 className="h-3 w-3" />
                        {t.documents.delete}
                      </Button>
                    )}
                  </div>
                </div>

                {job && (
                  <div className="mt-2.5 space-y-1.5">
                    <div className="flex items-center justify-between text-[11px] text-muted-foreground">
                      <span>
                        {t.documents.jobStatuses[job.status]}
                        {job.attempt > 1 ? ` · ${job.attempt}/${job.max_attempts}` : ""}
                      </span>
                      <span>
                        {t.documents.progress}: {job.progress}%
                      </span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-full bg-muted">
                      <div
                        className={cn(
                          "h-full rounded-full transition-all",
                          job.status === "failed" ? "bg-destructive" : "bg-primary",
                        )}
                        style={{ width: `${job.progress}%` }}
                      />
                    </div>
                    <ol className="space-y-1">
                      {job.steps.map((step) => (
                        <li
                          key={step.key}
                          className="flex flex-wrap items-center gap-1.5 text-[11px]"
                        >
                          <span
                            className={cn(
                              "inline-flex min-w-20 items-center justify-center rounded px-1.5 py-0.5 text-[10px] font-medium",
                              STEP_STATUS_STYLE[step.status],
                            )}
                          >
                            {t.documents.stepStatuses[step.status]}
                          </span>
                          <span className="font-medium">
                            {t.documents.steps[step.key] ?? step.label}
                          </span>
                          {step.detail && (
                            <span className="text-muted-foreground">— {step.detail}</span>
                          )}
                        </li>
                      ))}
                    </ol>
                    {job.error && doc.status === "failed" && (
                      <p className="rounded bg-destructive/10 px-2 py-1 text-[11px] text-destructive">
                        {job.error}
                      </p>
                    )}
                  </div>
                )}

                {doc.low_confidence_pages > 0 && (
                  <p className="mt-2 inline-flex items-center gap-1 rounded bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-700 dark:text-amber-300">
                    <AlertTriangle className="h-3 w-3" />
                    {t.documents.lowConfidenceCount.replace(
                      "{count}",
                      String(doc.low_confidence_pages),
                    )}
                  </p>
                )}

                {run && run.vision_status === "completed" && (
                  <p className="mt-2 inline-flex items-center gap-1 text-[11px] text-emerald-700 dark:text-emerald-300">
                    <CheckCircle2 className="h-3 w-3" />
                    {t.documents.visionCompleted}
                  </p>
                )}
                {run && run.vision_status === "declined" && (
                  <p className="mt-2 text-[11px] text-muted-foreground">
                    {t.documents.visionDeclined}
                  </p>
                )}

                {doc.can_confirm_vision && run && (
                  <div className="mt-2.5 space-y-2 rounded-md border border-amber-500/30 bg-amber-500/5 p-2">
                    <div className="flex items-center gap-1.5 text-xs font-medium text-amber-800 dark:text-amber-300">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      {t.documents.visionReviewTitle}
                    </div>
                    <p className="text-[11px] text-muted-foreground">
                      {t.documents.visionReviewHint}
                    </p>
                    {run.vision_candidates.length > 0 && (
                      <ul className="space-y-1 text-[11px]">
                        {run.vision_candidates.map((candidate) => (
                          <li key={candidate.page_number} className="text-muted-foreground">
                            {t.documents.visionCandidate
                              .replace("{page}", String(candidate.page_number))
                              .replace("{confidence}", String(Math.round(candidate.confidence * 100)))
                              .replace("{reasons}", candidate.reasons.join(", "))}
                          </li>
                        ))}
                      </ul>
                    )}
                    {estimate && estimate.available ? (
                      <p className="text-[11px] font-medium">
                        {t.documents.visionEstimate
                          .replace("{credits}", estimate.estimated_credits ?? "0")
                          .replace("{usd}", estimate.estimated_cost_usd ?? "0")
                          .replace("{bdt}", estimate.estimated_cost_bdt ?? "0")
                          .replace("{pages}", String(estimate.pages ?? 0))
                          .replace("{model}", estimate.model ?? estimate.provider ?? "—")}
                      </p>
                    ) : (
                      <p className="text-[11px] text-muted-foreground">
                        {estimate?.error ?? t.documents.visionPending}
                      </p>
                    )}
                    {isOwner ? (
                      <div className="flex flex-wrap gap-1.5">
                        <Button
                          size="sm"
                          disabled={Boolean(visionAction) || !estimate?.available}
                          onClick={() => void reviewVision(doc, true)}
                        >
                          {approveBusy && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                          {approveBusy
                            ? t.documents.visionApproving
                            : t.documents.visionApprove}
                        </Button>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={Boolean(visionAction)}
                          onClick={() => void reviewVision(doc, false)}
                        >
                          {declineBusy && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                          {declineBusy ? t.documents.visionDeclining : t.documents.visionDecline}
                        </Button>
                      </div>
                    ) : (
                      <p className="text-[11px] text-muted-foreground">
                        {t.documents.visionPending}
                      </p>
                    )}
                  </div>
                )}

                {doc.status === "ready" && (
                  <div className="mt-2">
                    <Button
                      size="sm"
                      variant="ghost"
                      className="h-7 px-2 text-[11px]"
                      onClick={() => void togglePages(doc)}
                      disabled={pagesLoadingId === doc.id}
                    >
                      {pagesOpen ? (
                        <ChevronUp className="h-3 w-3" />
                      ) : (
                        <ChevronDown className="h-3 w-3" />
                      )}
                      {pagesLoadingId === doc.id
                        ? t.documents.loading
                        : pagesOpen
                          ? t.documents.hidePages
                          : t.documents.viewPages}
                    </Button>
                    {pagesOpen && pages && (
                      <div className="mt-1.5 max-h-72 space-y-2 overflow-y-auto rounded-md border border-border bg-muted/20 p-2">
                        {pages.map((page) => (
                          <div key={page.id} className="space-y-1 rounded bg-background p-2">
                            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                              <span className="font-medium">
                                {t.documents.pageLabel.replace(
                                  "{page}",
                                  String(page.page_number),
                                )}
                              </span>
                              <span className="text-muted-foreground">
                                {t.documents.method}: {page.method}
                              </span>
                              <span className="text-muted-foreground">
                                {t.documents.confidence}:{" "}
                                {Math.round(page.confidence * 100)}%
                              </span>
                              {page.low_confidence && (
                                <span className="rounded bg-amber-500/10 px-1.5 py-0.5 text-[10px] font-medium text-amber-700 dark:text-amber-300">
                                  {t.documents.lowConfidence}
                                </span>
                              )}
                            </div>
                            {page.image_url && (
                              <img
                                src={`${API_BASE}${page.image_url}`}
                                alt={t.documents.pageLabel.replace(
                                  "{page}",
                                  String(page.page_number),
                                )}
                                className="max-h-48 rounded border border-border object-contain"
                                loading="lazy"
                              />
                            )}
                            <p className="whitespace-pre-wrap text-xs">
                              {page.text || t.documents.noText}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );

  if (compact) {
    return (
      <div className="max-h-[32rem] overflow-y-auto rounded-md border border-border bg-card p-2">
        {content}
      </div>
    );
  }

  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-base">{t.documents.title}</CardTitle>
        <CardDescription>{t.documents.subtitle}</CardDescription>
      </CardHeader>
      <CardContent>{content}</CardContent>
    </Card>
  );
}
