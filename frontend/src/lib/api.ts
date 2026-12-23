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