import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DocumentsPanel } from "@/components/documents/DocumentsPanel";
import { I18nProvider } from "@/i18n";
import {
  confirmDocumentVision,
  createUrlDocument,
  fetchDocumentPages,
  fetchDocuments,
  uploadDocument,
  type DocumentData,
  type ExtractedPageData,
  type IngestionStepData,
} from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return {
    ...actual,
    fetchDocuments: vi.fn(),
    uploadDocument: vi.fn(),
    createUrlDocument: vi.fn(),
    deleteDocument: vi.fn(),
    retryDocument: vi.fn(),
    refetchDocument: vi.fn(),
    fetchDocumentPages: vi.fn(),
    confirmDocumentVision: vi.fn(),
  };
});

const STEP_DEFS: Array<[IngestionStepData["key"], string]> = [
  ["validate", "Validate file"],
  ["store", "Store securely"],
  ["fetch", "Fetch URL"],
  ["clean", "Clean content"],
  ["snapshot", "Save snapshot"],
  ["extract", "Extract content"],
  ["ocr", "OCR pages"],
  ["vision", "Vision review"],
  ["finalize", "Finalize"],
];

function steps(status: IngestionStepData["status"] = "completed"): IngestionStepData[] {
  return STEP_DEFS.map(([key, label]) => ({
    key,
    label,
    status,
    detail: "",
    started_at: null,
    finished_at: null,
  }));
}

function baseDocument(overrides: Partial<DocumentData> = {}): DocumentData {
  return {
    id: 11,
    uuid: "11111111-1111-1111-1111-111111111111",
    owner: 1,
    title: "Calculus Notes",
    course: 7,
    conversation: null,
    source_type: "upload",
    source_url: "",
    visibility: "course",
    scope: "course",
    status: "ready",
    current_version: {
      id: 3,
      version: 1,
      source_type: "upload",
      original_filename: "calculus.pdf",
      content_type: "application/pdf",
      kind: "pdf",
      size_bytes: 2048,
      page_count: 1,
      source_url: "",
      final_url: "",
      sha256: "abc",
      etag: "",
      last_modified: "",
      is_current: true,
      fetched_at: null,
      created_at: "2026-12-27T00:00:00Z",
      file_url: "/api/v1/documents/11/file/",
    },
    latest_job: {
      id: 4,
      version: 3,
      source_type: "upload",
      status: "completed",
      progress: 100,
      steps: steps(),
      attempt: 1,
      max_attempts: 3,
      error: "",
      started_at: null,
      finished_at: null,
      created_at: "2026-12-27T00:00:00Z",
      updated_at: "2026-12-27T00:00:00Z",
    },
    latest_extraction: {
      id: 5,
      version: 3,
      status: "completed",
      processing_version: "v1",
      page_count: 1,
      average_confidence: 0.55,
      low_confidence_pages: 1,
      vision_candidates: [],
      vision_estimate: {},
      vision_status: "none",
      vision_attempt: 0,
      error: "",
      started_at: null,
      finished_at: null,
      created_at: "2026-12-27T00:00:00Z",
      updated_at: "2026-12-27T00:00:00Z",
    },
    page_count: 1,
    low_confidence_pages: 1,
    can_confirm_vision: false,
    created_at: "2026-12-27T00:00:00Z",
    updated_at: "2026-12-27T00:00:00Z",
    ...overrides,
  };
}

function page(overrides: Partial<ExtractedPageData> = {}): ExtractedPageData {
  return {
    id: 9,
    page_number: 1,
    text: "Newton-Raphson scanned text",
    layout: [],
    tables: [],
    method: "ocr",
    confidence: 0.55,
    low_confidence: true,
    vision_recommended: true,
    vision_reason: "low_confidence",
    language: "eng",
    processing_version: "v1",
    metadata: {},
    image_url: "/api/v1/documents/11/pages/1/image/",
    created_at: "2026-12-27T00:00:00Z",
    updated_at: "2026-12-27T00:00:00Z",
    ...overrides,
  };
}

function renderPanel(props: Partial<React.ComponentProps<typeof DocumentsPanel>> = {}) {
  return render(
    <I18nProvider>
      <DocumentsPanel courseId={7} ownerId={1} {...props} />
    </I18nProvider>,
  );
}

describe("DocumentsPanel", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
  });

  it("lists documents with step progress and shows low-confidence page previews", async () => {
    vi.mocked(fetchDocuments).mockResolvedValue([baseDocument()]);
    vi.mocked(fetchDocumentPages).mockResolvedValue([page()]);

    renderPanel();

    expect(await screen.findByText("Calculus Notes")).toBeInTheDocument();
    expect(fetchDocuments).toHaveBeenCalledWith({ course: 7 });
    expect(screen.getByText("Ready")).toBeInTheDocument();
    expect(screen.getByText("Progress: 100%")).toBeInTheDocument();
    expect(screen.getByText("Extract content")).toBeInTheDocument();
    expect(screen.getByText("1 low-confidence page(s)")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "View extracted text" }));

    expect(await screen.findByText("Newton-Raphson scanned text")).toBeInTheDocument();
    expect(fetchDocumentPages).toHaveBeenCalledWith(11);
    expect(screen.getByText("Low confidence")).toBeInTheDocument();
    expect(screen.getByText("Page 1")).toBeInTheDocument();
  });

  it("uploads a file as form data and displays the returned processing job", async () => {
    const processing = baseDocument({
      status: "processing",
      latest_job: {
        ...baseDocument().latest_job!,
        status: "running",
        progress: 40,
        steps: steps().map((step) =>
          step.key === "extract"
            ? { ...step, status: "running" as const, detail: "Reading pages" }
            : step.key === "validate" || step.key === "store"
              ? step
              : { ...step, status: "pending" as const },
        ),
      },
      latest_extraction: null,
      low_confidence_pages: 0,
    });
    vi.mocked(fetchDocuments).mockResolvedValueOnce([]).mockResolvedValue([processing]);
    vi.mocked(uploadDocument).mockResolvedValue(processing);

    const { container } = renderPanel();
    await waitFor(() => expect(fetchDocuments).toHaveBeenCalledTimes(1));

    const file = new File(["%PDF-1.4"], "notes.pdf", { type: "application/pdf" });
    const fileInput = container.querySelector('input[type="file"]');
    expect(fileInput).not.toBeNull();
    fireEvent.change(fileInput as HTMLInputElement, { target: { files: [file] } });
    fireEvent.change(screen.getByPlaceholderText("Title (optional)"), {
      target: { value: "Calculus" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Upload" }));

    await waitFor(() => expect(uploadDocument).toHaveBeenCalledTimes(1));
    const input = vi.mocked(uploadDocument).mock.calls[0][0];
    expect(input.file).toBe(file);
    expect(input.title).toBe("Calculus");
    expect(input.scope).toBe("course");
    expect(input.course).toBe(7);
    expect(input.visibility).toBe("course");
    expect(input.content_hint).toBe("auto");

    expect((await screen.findAllByText("Processing")).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("Progress: 40%")).toBeInTheDocument();
    expect(screen.getByText(/Reading pages/)).toBeInTheDocument();
  });

  it("adds a URL source from the URL tab", async () => {
    vi.mocked(fetchDocuments).mockResolvedValue([]);
    const urlDoc = baseDocument({
      id: 12,
      title: "Limits chapter",
      source_type: "url",
      source_url: "https://example.com/limits",
      current_version: null,
      latest_job: null,
      latest_extraction: null,
      page_count: 0,
      low_confidence_pages: 0,
    });
    vi.mocked(createUrlDocument).mockResolvedValue(urlDoc);

    renderPanel();
    await screen.findByText(/No materials yet/);
    fireEvent.click(screen.getByRole("button", { name: "From URL" }));
    fireEvent.change(screen.getByPlaceholderText("https://example.com/lecture-notes"), {
      target: { value: " https://example.com/limits " },
    });
    const addButtons = screen.getAllByRole("button", { name: "Add URL" });
    fireEvent.click(addButtons[addButtons.length - 1]);

    await waitFor(() => expect(createUrlDocument).toHaveBeenCalledTimes(1));
    expect(vi.mocked(createUrlDocument).mock.calls[0][0]).toMatchObject({
      url: "https://example.com/limits",
      scope: "course",
      course: 7,
      visibility: "course",
    });
  });

  it("shows the vision estimate and confirms escalation", async () => {
    const pending = baseDocument({
      status: "needs_confirmation",
      can_confirm_vision: true,
      latest_job: {
        ...baseDocument().latest_job!,
        status: "awaiting_confirmation",
        progress: 90,
      },
      latest_extraction: {
        ...baseDocument().latest_extraction!,
        status: "awaiting_confirmation",
        vision_status: "pending",
        vision_candidates: [
          { page_number: 1, reasons: ["low_confidence", "handwriting"], confidence: 0.55, text_preview: "x" },
        ],
        vision_estimate: {
          available: true,
          pages: 1,
          provider: "openrouter",
          model: "test/vision",
          estimated_credits: "12.50",
          estimated_cost_usd: "0.01",
          estimated_cost_bdt: "1.20",
        },
      },
    });
    const ready = baseDocument();
    vi.mocked(fetchDocuments).mockResolvedValueOnce([pending]).mockResolvedValue([ready]);
    vi.mocked(confirmDocumentVision).mockResolvedValue({
      document_id: 11,
      document_status: "processing",
      job: pending.latest_job,
      extraction: pending.latest_extraction,
      can_confirm_vision: false,
    });

    renderPanel();

    expect(await screen.findByText("Vision review needed")).toBeInTheDocument();
    expect(screen.getByText(/test\/vision/)).toBeInTheDocument();
    expect(screen.getByText(/12.50 credits/)).toBeInTheDocument();
    expect(screen.getByText(/Page 1 · confidence 55% · low_confidence, handwriting/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Approve vision review" }));

    await waitFor(() =>
      expect(confirmDocumentVision).toHaveBeenCalledWith(11, 5, true),
    );
    expect(await screen.findByText("Ready")).toBeInTheDocument();
  });
});
