export const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

export class ApiError extends Error {
  status: number;
  code?: string;
  body?: Record<string, unknown>;

  constructor(message: string, status: number, body?: Record<string, unknown>) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
    this.code = typeof body?.code === "string" ? body.code : undefined;
  }
}

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const isFormData = typeof FormData !== "undefined" && options?.body instanceof FormData;
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      Accept: "application/json",
      ...(options?.headers as Record<string, string> | undefined),
    },
    ...options,
  });
  if (res.status === 204) return undefined as T;
  const body = (await res.json()) as Record<string, unknown>;
  if (!res.ok) {
    const detail = body.detail as string | undefined;
    const nfe = body.non_field_errors as string[] | undefined;
    const firstFieldError = Object.values(body).find(
      (value) => Array.isArray(value) || typeof value === "string",
    );
    const fieldMessage = Array.isArray(firstFieldError)
      ? String(firstFieldError[0] ?? "")
      : typeof firstFieldError === "string"
        ? firstFieldError
        : "";
    throw new ApiError(
      detail ?? nfe?.[0] ?? (fieldMessage || JSON.stringify(body)),
      res.status,
      body,
    );
  }
  return body as T;
}

// --- Types ---

export interface UserData {
  id: number;
  email: string;
  username: string;
  role: string;
  date_joined: string;
  is_active: boolean;
  profile?: ProfileData;
}

export interface ProfileData {
  completeness: { total: number; filled: number; missing: string[]; percent: number };
  bio: string;
  country: string;
  university: string;
  department: string;
  academic_program: string;
  semester: string;
  academic_year: string;
  preferred_language: string;
  preferred_explanation_style: string;
  learning_objectives: string;
}

export interface TokenResponse {
  access: string;
  refresh: string;
  user: UserData;
}

export interface HealthCheck {
  status: "ok" | "error" | "skipped";
  detail: string;
  latency_ms: number;
}

export interface HealthResponse {
  status: "ok" | "error";
  env: string;
  version: string;
  time: string;
  checks: Record<string, HealthCheck>;
}

// --- Auth ---

export function loginRequest(email: string, password: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/login/", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function registerRequest(
  email: string,
  username: string,
  password: string,
  passwordConfirm: string,
): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/register/", {
    method: "POST",
    body: JSON.stringify({ email, username, password, password_confirm: passwordConfirm }),
  });
}

export function refreshRequest(): Promise<{ access: string }> {
  return apiFetch<{ access: string }>("/api/v1/auth/refresh/", { method: "POST" });
}

export function logoutRequest(): Promise<void> {
  return apiFetch<void>("/api/v1/auth/logout/", { method: "POST" });
}

export function fetchMe(): Promise<UserData> {
  return apiFetch<UserData>("/api/v1/auth/me/");
}

export function googleLoginRequest(idToken: string): Promise<TokenResponse> {
  return apiFetch<TokenResponse>("/api/v1/auth/google/", {
    method: "POST",
    body: JSON.stringify({ id_token: idToken }),
  });
}

// --- Profile ---

export function fetchProfile(): Promise<ProfileData> {
  return apiFetch<ProfileData>("/api/v1/auth/profile/");
}

export function updateProfile(data: Partial<ProfileData>): Promise<ProfileData> {
  return apiFetch<ProfileData>("/api/v1/auth/profile/", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

// --- Health ---

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/v1/health/`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok && response.status !== 503) {
    throw new Error(`Health request failed with status ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}

// --- Academic ---

export type TopicStatusKey =
  | "not_started"
  | "learning"
  | "practicing"
  | "needs_revision"
  | "understood"
  | "completed";

export interface CourseProgress {
  total: number;
  studied: number;
  completed: number;
  counts: Record<TopicStatusKey, number>;
  percent: number;
}

export interface CourseData {
  id: number;
  owner: number | null;
  is_catalogue: boolean;
  is_selected: boolean;
  offering: number | null;
  name: string;
  code: string;
  description: string;
  credit_hours: string | null;
  objectives: string;
  outline: string;
  university: number | null;
  department: number | null;
  academic_program: number | null;
  semester: number | null;
  faculty: number | null;
  topic_count: number;
  progress: CourseProgress;
  created_at: string;
  updated_at: string;
}

export interface TopicData {
  id: number;
  parent: number | null;
  title: string;
  description: string;
  position: number;
  status: TopicStatusKey;
  confidence: number;
  updated_by: string;
  prerequisites: number[];
}

export interface CourseDetailData extends CourseData {
  topics: TopicData[];
}

export interface TopicProgressEventData {
  id: number;
  from_status: string;
  to_status: TopicStatusKey;
  actor: string;
  note: string;
  created_at: string;
}

export interface TopicProgressData {
  topic: number;
  status: TopicStatusKey;
  confidence: number;
  updated_by: string;
  updated_at: string | null;
  history: TopicProgressEventData[];
}

export function fetchCourses(): Promise<CourseData[]> {
  return apiFetch<CourseData[]>("/api/v1/academic/courses/");
}

export function createCourse(data: {
  name: string;
  code?: string;
  description?: string;
  offering?: number | null;
}): Promise<CourseData> {
  return apiFetch<CourseData>("/api/v1/academic/courses/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function fetchCourse(id: number): Promise<CourseDetailData> {
  return apiFetch<CourseDetailData>(`/api/v1/academic/courses/${id}/`);
}

export function updateCourse(
  id: number,
  data: Partial<Pick<CourseData, "name" | "code" | "description" | "objectives" | "outline">>,
): Promise<CourseData> {
  return apiFetch<CourseData>(`/api/v1/academic/courses/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteCourse(id: number): Promise<void> {
  return apiFetch<void>(`/api/v1/academic/courses/${id}/`, { method: "DELETE" });
}

export function duplicateCourse(id: number, name?: string): Promise<CourseData> {
  return apiFetch<CourseData>(`/api/v1/academic/courses/${id}/duplicate/`, {
    method: "POST",
    body: JSON.stringify(name ? { name } : {}),
  });
}

export function fetchCatalogue(query?: string): Promise<CourseData[]> {
  const suffix = query ? `?q=${encodeURIComponent(query)}` : "";
  return apiFetch<CourseData[]>(`/api/v1/academic/catalogue/${suffix}`);
}

export function selectCatalogueCourse(id: number): Promise<{ course: number; is_selected: boolean }> {
  return apiFetch<{ course: number; is_selected: boolean }>(
    `/api/v1/academic/catalogue/${id}/select/`,
    { method: "POST" },
  );
}

export function unselectCatalogueCourse(
  id: number,
): Promise<{ course: number; is_selected: boolean }> {
  return apiFetch<{ course: number; is_selected: boolean }>(
    `/api/v1/academic/catalogue/${id}/select/`,
    { method: "DELETE" },
  );
}

export function fetchCourseTopics(courseId: number): Promise<TopicData[]> {
  return apiFetch<TopicData[]>(`/api/v1/academic/courses/${courseId}/topics/`);
}

export function createTopic(
  courseId: number,
  data: { title: string; parent?: number | null; description?: string; position?: number },
): Promise<TopicData> {
  return apiFetch<TopicData>(`/api/v1/academic/courses/${courseId}/topics/`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateTopic(
  topicId: number,
  data: Partial<Pick<TopicData, "title" | "description" | "parent" | "position">>,
): Promise<TopicData> {
  return apiFetch<TopicData>(`/api/v1/academic/topics/${topicId}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteTopic(topicId: number): Promise<void> {
  return apiFetch<void>(`/api/v1/academic/topics/${topicId}/`, { method: "DELETE" });
}

export function setTopicProgress(
  topicId: number,
  data: { status: TopicStatusKey; confidence?: number | null; note?: string },
): Promise<TopicProgressData> {
  return apiFetch<TopicProgressData>(`/api/v1/academic/topics/${topicId}/progress/`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function undoLastTopicProgress(topicId: number): Promise<TopicProgressData> {
  return apiFetch<TopicProgressData>(`/api/v1/academic/topics/${topicId}/progress/undo/`, {
    method: "POST",
  });
}

// --- Chat ---

export type ChatPower = "auto" | "low" | "medium" | "high";
export type MessageRole = "system" | "user" | "assistant";
export type MessageStatus = "pending" | "streaming" | "complete" | "stopped" | "error";

export type ExplanationStyle =
  | ""
  | "simple"
  | "detailed"
  | "faculty"
  | "derivation"
  | "exam"
  | "revision_notes"
  | "analogies";

export interface ConversationFolderData {
  id: number;
  name: string;
  color: string;
  position: number;
  conversation_count: number;
  created_at: string;
  updated_at: string;
}

export interface ConversationData {
  id: number;
  title: string;
  course: number | null;
  course_name: string;
  topic: number | null;
  topic_name: string;
  folder: number | null;
  folder_name: string;
  power: ChatPower;
  explanation_style: ExplanationStyle;
  current_leaf: number | null;
  last_message_at: string | null;
  preview: string;
  message_count: number;
  created_at: string;
  updated_at: string;
}

export interface MessageSiblingData {
  id: number;
  role: MessageRole;
  preview: string;
  created_at: string;
}

export interface MessageData {
  id: number;
  conversation: number;
  parent: number | null;
  role: MessageRole;
  content: string;
  status: MessageStatus;
  model_id: string;
  provider: string;
  prompt_tokens: number;
  completion_tokens: number;
  cost_usd: string;
  credits: string | null;
  error: string;
  siblings: MessageSiblingData[];
  sibling_index: number;
  bookmarked: boolean;
  rating: "" | "up" | "down";
  reported: boolean;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetailData extends ConversationData {
  messages: MessageData[];
  leaf: number | null;
}

export interface ChatResponse {
  conversation: ConversationData;
  user_message: MessageData | null;
  assistant_message: MessageData;
  stream_url: string;
}

export interface ChatRequest {
  conversation?: number;
  content?: string;
  parent?: number | null;
  edit_of?: number;
  regenerate?: number;
  power?: ChatPower;
  course?: number | null;
  topic?: number | null;
  folder?: number | null;
  explanation_style?: ExplanationStyle;
  title?: string;
}

export interface ConversationFilters {
  q?: string;
  folder?: number | "unfiled" | null;
  course?: number | null;
  topic?: number | null;
}

export function conversationQueryString(filters: ConversationFilters): string {
  const params = new URLSearchParams();
  const q = filters.q?.trim();
  if (q) params.set("q", q);
  if (filters.folder === "unfiled") params.set("folder", "unfiled");
  else if (typeof filters.folder === "number") params.set("folder", String(filters.folder));
  if (typeof filters.course === "number") params.set("course", String(filters.course));
  if (typeof filters.topic === "number") params.set("topic", String(filters.topic));
  const query = params.toString();
  return query ? `?${query}` : "";
}

export function fetchConversations(filters: ConversationFilters = {}): Promise<ConversationData[]> {
  return apiFetch<ConversationData[]>(`/api/v1/conversations/${conversationQueryString(filters)}`);
}

export function createConversation(data: {
  title?: string;
  course?: number | null;
  topic?: number | null;
  power?: ChatPower;
}): Promise<ConversationData> {
  return apiFetch<ConversationData>("/api/v1/conversations/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function fetchConversation(id: number, leaf?: number | null): Promise<ConversationDetailData> {
  const suffix = leaf !== undefined && leaf !== null ? `?leaf=${leaf}` : "";
  return apiFetch<ConversationDetailData>(`/api/v1/conversations/${id}/${suffix}`);
}

export function updateConversation(
  id: number,
  data: Partial<
    Pick<ConversationData, "title" | "course" | "topic" | "power" | "folder" | "explanation_style">
  >,
): Promise<ConversationData> {
  return apiFetch<ConversationData>(`/api/v1/conversations/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteConversation(id: number): Promise<void> {
  return apiFetch<void>(`/api/v1/conversations/${id}/`, { method: "DELETE" });
}

export function sendChat(data: ChatRequest): Promise<ChatResponse> {
  return apiFetch<ChatResponse>("/api/v1/ai/chat/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function stopMessage(id: number): Promise<{ message: MessageData }> {
  return apiFetch<{ message: MessageData }>(`/api/v1/ai/messages/${id}/stop/`, {
    method: "POST",
  });
}

export function streamUrlFor(messageId: number): string {
  return `/api/v1/ai/stream/${messageId}/`;
}

// --- Folders, collections, notes and message actions ---

export function fetchFolders(): Promise<ConversationFolderData[]> {
  return apiFetch<ConversationFolderData[]>("/api/v1/conversations/folders/");
}

export function createFolder(data: {
  name: string;
  color?: string;
  position?: number;
}): Promise<ConversationFolderData> {
  return apiFetch<ConversationFolderData>("/api/v1/conversations/folders/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateFolder(
  id: number,
  data: Partial<Pick<ConversationFolderData, "name" | "color" | "position">>,
): Promise<ConversationFolderData> {
  return apiFetch<ConversationFolderData>(`/api/v1/conversations/folders/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteFolder(id: number): Promise<void> {
  return apiFetch<void>(`/api/v1/conversations/folders/${id}/`, { method: "DELETE" });
}

export interface CollectionData {
  id: number;
  name: string;
  description: string;
  item_count: number;
  created_at: string;
  updated_at: string;
}

export interface CollectionItemData {
  id: number;
  message: number;
  message_preview: string;
  message_role: MessageRole;
  conversation: number;
  created_at: string;
}

export interface CollectionDetailData extends CollectionData {
  items: CollectionItemData[];
}

export interface NoteData {
  id: number;
  message: number | null;
  message_preview: string;
  collection: number | null;
  title: string;
  content: string;
  created_at: string;
  updated_at: string;
}

export function fetchCollections(): Promise<CollectionData[]> {
  return apiFetch<CollectionData[]>("/api/v1/conversations/collections/");
}

export function fetchCollection(id: number): Promise<CollectionDetailData> {
  return apiFetch<CollectionDetailData>(`/api/v1/conversations/collections/${id}/`);
}

export function createCollection(data: {
  name: string;
  description?: string;
}): Promise<CollectionData> {
  return apiFetch<CollectionData>("/api/v1/conversations/collections/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateCollection(
  id: number,
  data: Partial<Pick<CollectionData, "name" | "description">>,
): Promise<CollectionDetailData> {
  return apiFetch<CollectionDetailData>(`/api/v1/conversations/collections/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteCollection(id: number): Promise<void> {
  return apiFetch<void>(`/api/v1/conversations/collections/${id}/`, { method: "DELETE" });
}

export function fetchNotes(): Promise<NoteData[]> {
  return apiFetch<NoteData[]>("/api/v1/conversations/notes/");
}

export function updateNote(
  id: number,
  data: Partial<Pick<NoteData, "title" | "content" | "collection">>,
): Promise<NoteData> {
  return apiFetch<NoteData>(`/api/v1/conversations/notes/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteNote(id: number): Promise<void> {
  return apiFetch<void>(`/api/v1/conversations/notes/${id}/`, { method: "DELETE" });
}

export function bookmarkMessage(
  id: number,
  bookmarked: boolean,
): Promise<{ bookmarked: boolean; message: number }> {
  return apiFetch<{ bookmarked: boolean; message: number }>(
    `/api/v1/conversations/messages/${id}/bookmark/`,
    { method: "POST", body: JSON.stringify({ bookmarked }) },
  );
}

export function rateMessage(
  id: number,
  rating: "" | "up" | "down",
): Promise<{ rating: "" | "up" | "down"; message: number }> {
  return apiFetch<{ rating: "" | "up" | "down"; message: number }>(
    `/api/v1/conversations/messages/${id}/rate/`,
    { method: "POST", body: JSON.stringify({ rating }) },
  );
}

export interface ReportResponse {
  reported: boolean;
  message: number;
  reason: string;
  reported_at: string;
}

export function reportMessage(id: number, reason: string): Promise<ReportResponse> {
  return apiFetch<ReportResponse>(`/api/v1/conversations/messages/${id}/report/`, {
    method: "POST",
    body: JSON.stringify({ reason }),
  });
}

export function saveMessageNote(
  id: number,
  data: { title?: string; content?: string; collection?: number | null },
): Promise<NoteData> {
  return apiFetch<NoteData>(`/api/v1/conversations/messages/${id}/notes/`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export interface CollectMessageResponse {
  created: boolean;
  item: CollectionItemData;
  collection: CollectionData;
}

export function collectMessage(
  id: number,
  data: { collection?: number | null; name?: string },
): Promise<CollectMessageResponse> {
  return apiFetch<CollectMessageResponse>(`/api/v1/conversations/messages/${id}/collect/`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// --- Guest chat ---

export interface GuestChatResponse {
  reply: string;
  provider: string;
  model: string;
  power: string;
  credits: string;
  limit: number;
  remaining: number;
}

export function sendGuestChat(data: {
  content: string;
  explanation_style?: ExplanationStyle;
}): Promise<GuestChatResponse> {
  return apiFetch<GuestChatResponse>("/api/v1/ai/guest/chat/", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

// --- Billing ---

export interface PlanData {
  id: number;
  code: string;
  name: string;
  monthly_credits: string;
  price_bdt: string;
  max_power: ChatPower;
  features: string[];
  is_default: boolean;
  is_active: boolean;
  sort_order: number;
}

export interface SubscriptionData {
  id: number;
  plan: PlanData;
  status: string;
  current_period_start: string;
  current_period_end: string;
  cancel_at_period_end: boolean;
  created_at: string;
  updated_at: string;
}

export interface WalletPricing {
  usd_to_bdt_rate: string;
  service_fee_percent: string;
  embedding_model: string;
}

export interface WalletData {
  id: number;
  free_credits: string;
  paid_credits: string;
  reserved_free: string;
  reserved_paid: string;
  available_free: string;
  available_paid: string;
  total_available: string;
  subscription: SubscriptionData;
  pricing: WalletPricing;
  updated_at: string;
}

export type UsageStatus = "reserved" | "completed" | "released" | "failed";

export interface UsageRecordData {
  id: number;
  reference: string;
  ai_request: number | null;
  conversation: number | null;
  message: number | null;
  task: string;
  provider: string;
  model_id: string;
  prompt_tokens: number;
  completion_tokens: number;
  cached_tokens: number;
  embedding_tokens: number;
  image_count: number;
  tool_units: number;
  cost_usd: string;
  credits: string;
  status: UsageStatus;
  created_at: string;
}

export type CreditPool = "free" | "paid";

export interface CreditTransactionData {
  id: number;
  kind: string;
  pool: CreditPool;
  amount: string;
  balance_free_after: string;
  balance_paid_after: string;
  reference: string;
  description: string;
  created_at: string;
}

export function fetchWallet(): Promise<WalletData> {
  return apiFetch<WalletData>("/api/v1/billing/wallet/");
}

export function fetchUsageRecords(): Promise<UsageRecordData[]> {
  return apiFetch<UsageRecordData[]>("/api/v1/billing/usage/");
}

export function fetchCreditTransactions(): Promise<CreditTransactionData[]> {
  return apiFetch<CreditTransactionData[]>("/api/v1/billing/transactions/");
}

export function fetchPlans(): Promise<PlanData[]> {
  return apiFetch<PlanData[]>("/api/v1/billing/plans/");
}

export function fetchSubscription(): Promise<SubscriptionData> {
  return apiFetch<SubscriptionData>("/api/v1/billing/subscription/");
}

export function switchPlan(plan: string): Promise<WalletData> {
  return apiFetch<WalletData>("/api/v1/billing/subscription/", {
    method: "POST",
    body: JSON.stringify({ plan }),
  });
}

// --- Documents, ingestion and extraction ---

export type DocumentSourceType = "upload" | "url";
export type DocumentScope = "personal" | "course" | "conversation";
export type DocumentVisibility = "private" | "course" | "public";
export type DocumentStatus =
  | "pending"
  | "processing"
  | "needs_confirmation"
  | "ready"
  | "failed";
export type IngestionJobStatus =
  | "pending"
  | "running"
  | "awaiting_confirmation"
  | "completed"
  | "failed";
export type IngestionStepKey =
  | "validate"
  | "store"
  | "fetch"
  | "clean"
  | "snapshot"
  | "extract"
  | "ocr"
  | "vision"
  | "finalize";
export type IngestionStepStatus =
  | "pending"
  | "running"
  | "waiting"
  | "completed"
  | "skipped"
  | "failed";
export type ExtractionStatus =
  | "pending"
  | "running"
  | "awaiting_confirmation"
  | "completed"
  | "failed";
export type VisionStatus =
  | "none"
  | "pending"
  | "approved"
  | "declined"
  | "completed"
  | "failed";
export type ContentHint = "auto" | "handwriting" | "equation";

export interface IngestionStepData {
  key: IngestionStepKey;
  label: string;
  status: IngestionStepStatus;
  detail: string;
  started_at: string | null;
  finished_at: string | null;
}

export interface IngestionJobData {
  id: number;
  version: number | null;
  source_type: DocumentSourceType;
  status: IngestionJobStatus;
  progress: number;
  steps: IngestionStepData[];
  attempt: number;
  max_attempts: number;
  error: string;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface VisionCandidateData {
  page_number: number;
  reasons: string[];
  confidence: number;
  text_preview: string;
}

export interface VisionEstimateData {
  available?: boolean;
  error?: string;
  pages?: number;
  page_numbers?: number[];
  provider?: string;
  model?: string;
  prompt_tokens?: number;
  completion_tokens?: number;
  estimated_cost_usd?: string;
  estimated_cost_bdt?: string;
  estimated_credits?: string;
  usd_to_bdt_rate?: string;
  service_fee_percent?: string;
  actual_cost_usd?: string;
  actual_credits?: string;
}

export interface ExtractionRunData {
  id: number;
  version: number;
  status: ExtractionStatus;
  processing_version: string;
  page_count: number;
  average_confidence: number | null;
  low_confidence_pages: number;
  vision_candidates: VisionCandidateData[];
  vision_estimate: VisionEstimateData;
  vision_status: VisionStatus;
  vision_attempt: number;
  error: string;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DocumentVersionData {
  id: number;
  version: number;
  source_type: DocumentSourceType;
  original_filename: string;
  content_type: string;
  kind: string;
  size_bytes: number;
  page_count: number | null;
  source_url: string;
  final_url: string;
  sha256: string;
  etag: string;
  last_modified: string;
  is_current: boolean;
  fetched_at: string | null;
  created_at: string;
  file_url: string;
}

export interface DocumentData {
  id: number;
  uuid: string;
  owner: number;
  title: string;
  course: number | null;
  conversation: number | null;
  source_type: DocumentSourceType;
  source_url: string;
  visibility: DocumentVisibility;
  scope: DocumentScope;
  status: DocumentStatus;
  current_version: DocumentVersionData | null;
  latest_job: IngestionJobData | null;
  latest_extraction: ExtractionRunData | null;
  page_count: number;
  low_confidence_pages: number;
  can_confirm_vision: boolean;
  created_at: string;
  updated_at: string;
}

export interface DocumentDetailData extends DocumentData {
  versions: DocumentVersionData[];
}

export interface ExtractedPageData {
  id: number;
  page_number: number;
  text: string;
  layout: unknown[];
  tables: unknown[];
  method: string;
  confidence: number;
  low_confidence: boolean;
  vision_recommended: boolean;
  vision_reason: string;
  language: string;
  processing_version: string;
  metadata: Record<string, unknown>;
  image_url: string;
  created_at: string;
  updated_at: string;
}

export interface IngestionProgressData {
  document_id: number;
  document_status: DocumentStatus;
  job: IngestionJobData | null;
  extraction: ExtractionRunData | null;
  can_confirm_vision: boolean;
}

export interface DocumentFilters {
  course?: number;
  conversation?: number;
  scope?: DocumentScope;
  status?: DocumentStatus;
  source_type?: DocumentSourceType;
  visibility?: DocumentVisibility;
  q?: string;
}

export interface UploadDocumentInput {
  file: File;
  title?: string;
  course?: number | null;
  conversation?: number | null;
  visibility?: DocumentVisibility;
  scope?: DocumentScope;
  content_hint?: ContentHint;
}

export interface UrlDocumentInput {
  url: string;
  title?: string;
  course?: number | null;
  conversation?: number | null;
  visibility?: DocumentVisibility;
  scope?: DocumentScope;
  content_hint?: ContentHint;
}

export function fetchDocuments(filters: DocumentFilters = {}): Promise<DocumentData[]> {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null && value !== "") {
      params.set(key, String(value));
    }
  }
  const query = params.toString();
  return apiFetch<DocumentData[]>(`/api/v1/documents/${query ? `?${query}` : ""}`);
}

export function uploadDocument(input: UploadDocumentInput): Promise<DocumentData> {
  const form = new FormData();
  form.append("file", input.file);
  if (input.title?.trim()) form.append("title", input.title.trim());
  if (input.course !== undefined && input.course !== null) {
    form.append("course", String(input.course));
  }
  if (input.conversation !== undefined && input.conversation !== null) {
    form.append("conversation", String(input.conversation));
  }
  if (input.visibility) form.append("visibility", input.visibility);
  if (input.scope) form.append("scope", input.scope);
  if (input.content_hint) form.append("content_hint", input.content_hint);
  return apiFetch<DocumentData>("/api/v1/documents/", {
    method: "POST",
    body: form,
  });
}

export function createUrlDocument(input: UrlDocumentInput): Promise<DocumentData> {
  const payload: Record<string, unknown> = { url: input.url.trim() };
  if (input.title?.trim()) payload.title = input.title.trim();
  if (input.course !== undefined && input.course !== null) payload.course = input.course;
  if (input.conversation !== undefined && input.conversation !== null) {
    payload.conversation = input.conversation;
  }
  if (input.visibility) payload.visibility = input.visibility;
  if (input.scope) payload.scope = input.scope;
  if (input.content_hint) payload.content_hint = input.content_hint;
  return apiFetch<DocumentData>("/api/v1/documents/url/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchDocument(id: number): Promise<DocumentDetailData> {
  return apiFetch<DocumentDetailData>(`/api/v1/documents/${id}/`);
}

export function updateDocument(
  id: number,
  data: Partial<{
    title: string;
    course: number | null;
    conversation: number | null;
    visibility: DocumentVisibility;
    scope: DocumentScope;
  }>,
): Promise<DocumentDetailData> {
  return apiFetch<DocumentDetailData>(`/api/v1/documents/${id}/`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteDocument(id: number): Promise<void> {
  return apiFetch<void>(`/api/v1/documents/${id}/`, { method: "DELETE" });
}

export function fetchDocumentProgress(id: number): Promise<IngestionProgressData> {
  return apiFetch<IngestionProgressData>(`/api/v1/documents/${id}/progress/`);
}

export function retryDocument(id: number): Promise<IngestionProgressData> {
  return apiFetch<IngestionProgressData>(`/api/v1/documents/${id}/retry/`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function refetchDocument(id: number): Promise<IngestionProgressData> {
  return apiFetch<IngestionProgressData>(`/api/v1/documents/${id}/refetch/`, {
    method: "POST",
    body: JSON.stringify({}),
  });
}

export function fetchDocumentPages(id: number, runId?: number): Promise<ExtractedPageData[]> {
  const query = runId !== undefined ? `?run=${runId}` : "";
  return apiFetch<ExtractedPageData[]>(`/api/v1/documents/${id}/pages/${query}`);
}

export function confirmDocumentVision(
  documentId: number,
  runId: number,
  approved: boolean,
): Promise<IngestionProgressData> {
  return apiFetch<IngestionProgressData>(
    `/api/v1/documents/${documentId}/extractions/${runId}/vision/`,
    {
      method: "POST",
      body: JSON.stringify({ approved }),
    },
  );
}
