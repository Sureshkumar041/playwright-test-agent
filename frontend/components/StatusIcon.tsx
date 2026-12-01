// One icon + label per status, so status never relies on colour alone.

import type { ReactNode } from "react";

export type Kind = "passed" | "failed" | "error" | "running" | "not_run" | "unknown" | "waiting";

export const KIND: Record<Kind, { label: string; color: string }> = {
  passed: { label: "Passed", color: "text-passed" },
  failed: { label: "Failed", color: "text-failed" },
  error: { label: "Error", color: "text-error" },
  running: { label: "Running", color: "text-running" },
  not_run: { label: "Not run", color: "text-muted" },
  unknown: { label: "Unknown", color: "text-muted" },
  waiting: { label: "Waiting", color: "text-muted" },
};

const PATHS: Record<Kind, ReactNode> = {
  passed: <path d="M4.5 8.5l2.2 2.2 4.8-5" />,
  failed: <path d="M5.2 5.2l5.6 5.6M10.8 5.2l-5.6 5.6" />,
  error: <path d="M8 4.5v4.2M8 11.2v.3" />,
  running: <circle cx="8" cy="8" r="2.2" fill="currentColor" stroke="none" />,
  not_run: <path d="M5 8h6" />,
  unknown: <path d="M6.3 6.2a1.8 1.8 0 1 1 2.4 1.7c-.5.2-.7.6-.7 1.1v.3M8 11.3v.2" />,
  waiting: null,
};

export function StatusIcon({ kind, size = 16 }: { kind: Kind; size?: number }) {
  return (
    <svg
      width={size} height={size} viewBox="0 0 16 16" aria-hidden="true"
      fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"
      className={KIND[kind].color}
    >
      <circle cx="8" cy="8" r="7" strokeWidth="1.3" strokeDasharray={kind === "waiting" ? "2 2" : undefined} />
      {PATHS[kind]}
    </svg>
  );
}

export function StatusBadge({ kind, large = false }: { kind: Kind; large?: boolean }) {
  const size = large ? "rounded-md border border-current px-3 py-1.5 text-base" : "text-sm";
  return (
    <span className={`inline-flex items-center gap-1.5 font-medium ${size} ${KIND[kind].color}`}>
      <StatusIcon kind={kind} size={large ? 20 : 16} />
      {KIND[kind].label}
    </span>
  );
}
