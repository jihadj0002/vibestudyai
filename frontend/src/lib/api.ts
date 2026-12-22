export const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? "";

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

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(`${API_BASE}/api/v1/health/`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok && response.status !== 503) {
    throw new Error(`Health request failed with status ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}
