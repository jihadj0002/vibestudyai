export const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

async function apiFetch<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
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
    throw new Error(detail ?? nfe?.[0] ?? JSON.stringify(body));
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

export interface ConversationData {
  id: number;
  title: string;
  course: number | null;
  course_name: string;
  topic: number | null;
  topic_name: string;
  power: ChatPower;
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
  title?: string;
}

export function fetchConversations(): Promise<ConversationData[]> {
  return apiFetch<ConversationData[]>("/api/v1/conversations/");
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
  data: Partial<Pick<ConversationData, "title" | "course" | "topic" | "power">>,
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