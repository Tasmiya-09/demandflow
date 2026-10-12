const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:8000";

export interface PipelineStatus {
  dag_id: string;
  state: string | null;
  run_type: string | null;
  start_date: string | null;
  end_date: string | null;
  duration_seconds: number | null;
  hours_since_last_run: number | null;
  is_stale: boolean;
}

export interface RegionTotal {
  region: string;
  total_units: number;
}

export interface Sale {
  id: number;
  sale_date: string;
  region: string;
  product: string;
  units_sold: number;
}

export interface FilterOptions {
  regions: string[];
  products: string[];
}

export interface AskResponse {
  question: string;
  sql: string;
  columns: string[];
  rows: (string | number | null)[][];
  row_count: number;
  elapsed_seconds: number;
}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    throw new Error(`API returned ${res.status}`);
  }
  return res.json() as Promise<T>;
}

async function postJson<T>(path: string, body: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const detail = typeof data?.detail === "string" ? data.detail : `API returned ${res.status}`;
    throw new Error(detail);
  }
  return data as T;
}

export function fetchPipelineStatus() {
  return getJson<PipelineStatus>("/pipeline/status");
}

export function fetchUnitsByRegion(product?: string) {
  const params = new URLSearchParams();
  if (product) params.set("product", product);
  const qs = params.toString();
  return getJson<RegionTotal[]>(`/analytics/units-by-region${qs ? `?${qs}` : ""}`);
}

export function fetchFilterOptions() {
  return getJson<FilterOptions>("/filters");
}

export function fetchSales(filters: { region?: string; product?: string; limit?: number }) {
  const params = new URLSearchParams();
  if (filters.region) params.set("region", filters.region);
  if (filters.product) params.set("product", filters.product);
  params.set("limit", String(filters.limit ?? 20));
  return getJson<Sale[]>(`/sales?${params.toString()}`);
}

export function askQuestion(question: string) {
  return postJson<AskResponse>("/ask", { question });
}