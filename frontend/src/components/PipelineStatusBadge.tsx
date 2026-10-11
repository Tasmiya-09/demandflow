import { useEffect, useState, type CSSProperties } from "react";
import { fetchPipelineStatus, type PipelineStatus } from "../api";

type Level = "healthy" | "stale" | "failed" | "unknown";

const COLORS: Record<Level, string> = {
  healthy: "#16a34a",
  stale: "#d97706",
  failed: "#dc2626",
  unknown: "#6b7280",
};

const LABELS: Record<Level, string> = {
  healthy: "Pipeline healthy",
  stale: "Data is stale",
  failed: "Pipeline failed",
  unknown: "Status unknown",
};

function getLevel(s: PipelineStatus): Level {
  if (s.state === "success") return s.is_stale ? "stale" : "healthy";
  if (s.state === "failed") return "failed";
  return "unknown";
}

function badgeStyle(color: string): CSSProperties {
  return {
    display: "inline-block",
    padding: "8px 14px",
    borderRadius: 999,
    color: "white",
    backgroundColor: color,
    fontSize: 14,
  };
}

export default function PipelineStatusBadge() {
  const [status, setStatus] = useState<PipelineStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchPipelineStatus()
      .then(setStatus)
      .catch((err: Error) => setError(err.message));
  }, []);

  if (error) {
    return <div style={badgeStyle(COLORS.failed)}>Pipeline status unavailable ({error})</div>;
  }

  if (!status) {
    return <div style={badgeStyle(COLORS.unknown)}>Checking pipeline…</div>;
  }

  const level = getLevel(status);

  return (
    <div style={badgeStyle(COLORS[level])}>
      <strong>{LABELS[level]}</strong>
      {status.hours_since_last_run !== null && (
        <span> · last run {status.hours_since_last_run}h ago</span>
      )}
    </div>
  );
}