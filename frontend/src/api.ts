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

export async function fetchPipelineStatus(): Promise<PipelineStatus> {
  const res = await fetch(`${API_BASE}/pipeline/status`);
  if (!res.ok) {
    throw new Error(`API returned ${res.status}`);
  }
  return res.json();
}