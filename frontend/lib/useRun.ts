"use client";

import { useEffect, useState } from "react";
import { ApiError, getRun } from "./api";
import type { Run } from "./types";

const POLL_MS = 2000;

/** Load a run and poll it every 2 s while it is running. */
export function useRun(id: string) {
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    let stopped = false;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function load() {
      try {
        const next = await getRun(id);
        if (stopped) return;
        setRun(next);
        setError(null);
        if (next.status === "running") timer = setTimeout(load, POLL_MS);
      } catch (err) {
        if (stopped) return;
        const apiErr = err instanceof ApiError ? err : new ApiError(0, String(err));
        setError(apiErr);
        if (apiErr.status !== 404) timer = setTimeout(load, POLL_MS); // backend hiccup: keep trying
      }
    }

    load();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [id]);

  return { run, error };
}
