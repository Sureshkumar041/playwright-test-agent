import type { LoginMode, Run, RunSummary } from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8100").replace(/\/$/, "");

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { cache: "no-store", ...init });
  } catch (err) {
    if (err instanceof DOMException && err.name === "TimeoutError") {
      throw new ApiError(0, `The backend at ${API_URL} didn't answer in time. Check that it is running, then try again.`);
    }
    throw new ApiError(0, `Can't reach the backend at ${API_URL}. Check that it is running.`);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${res.status}).`;
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export interface NewRun {
  url: string;
  scenario: string;
  target_url?: string;
  username?: string;
  password?: string;
  login_mode?: LoginMode;
}

export const getHealth = () => request<{ status: string; fake_ai: boolean }>("/api/health");
export const listRuns = () => request<RunSummary[]>("/api/runs");
export const getRun = (id: string) => request<Run>(`/api/runs/${encodeURIComponent(id)}`);
const START_TIMEOUT_MS = 15_000;

export const startRun = (body: NewRun) =>
  request<{ run_id: string }>("/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(START_TIMEOUT_MS), // stop waiting; the form re-enables
  });

/** URL of a file inside a run folder, served by the backend. */
export function fileUrl(runId: string, relPath: string): string {
  const path = relPath.split("/").map(encodeURIComponent).join("/");
  return `${API_URL}/api/runs/${encodeURIComponent(runId)}/files/${path}`;
}

/** Older runs store absolute artifact paths; turn them into paths inside the run folder. */
export function runRelative(path: string, runId: string): string {
  const marker = `/runs/${runId}/`;
  const i = path.indexOf(marker);
  return i >= 0 ? path.slice(i + marker.length) : path;
}
