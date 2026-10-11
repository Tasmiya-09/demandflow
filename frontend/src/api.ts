const API_BASE = "http://127.0.0.1:8000";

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

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) {
    throw new Error(`API returned ${res.status}`);
  }
  return res.json() as Promise<T>;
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