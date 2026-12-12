export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  // Rewrite /api/... to same-origin Next.js server proxy /api/bff/... so backend origin & secrets stay hidden
  const proxiedPath = path.startsWith("/api/") ? path.replace(/^\/api\//, "/api/bff/") : `/api/bff${path}`;
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const res = await fetch(proxiedPath, { ...init, headers });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `HTTP ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export function getExportDownloadUrl(exportId: string): string {
  return `/api/bff/exports/${exportId}/download`;
}

export interface ProjectSummary {
  id: string;
  name: string;
  description: string;
  instructions: string;
  aspect_ratio: string;
  resolution: string;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface JobStatusResponse {
  id: string;
  project_id: string;
  status: string;
  progress_percent: number;
  current_stage_message: string;
  error_message?: string | null;
  render_logs: string;
}

export interface AIProviderItem {
  id: string;
  name: string;
  display_name: string;
  base_url?: string | null;
  has_api_key: boolean;
  masked_api_key: string;
  default_model: string;
  is_default: boolean;
  is_fallback: boolean;
  is_enabled: boolean;
  last_test_status: string;
}
