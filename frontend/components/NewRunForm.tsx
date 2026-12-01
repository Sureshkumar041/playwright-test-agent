"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useLayoutEffect, useState } from "react";
import { ApiError, startRun } from "@/lib/api";
import { Field, inputClass } from "./Field";

export default function NewRunForm() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [scenario, setScenario] = useState("");
  const [targetUrl, setTargetUrl] = useState("");
  const [needsLogin, setNeedsLogin] = useState(false);
  // Credentials live only in this component's state and are cleared on submit.
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; runId?: string } | null>(null);

  // Next.js keeps visited pages alive but hidden (cacheComponents / React Activity), and
  // browsers may restore whole pages from their back/forward cache. The form must start empty
  // on every visit and credentials must not survive leaving the page, so it resets itself.
  function reset() {
    setUrl("");
    setScenario("");
    setTargetUrl("");
    setNeedsLogin(false);
    setUsername("");
    setPassword("");
    setBusy(false);
    setError(null);
  }

  // Runs when the page is hidden by a client-side navigation (link, back/forward) or unmounted.
  // useLayoutEffect so the reset happens before the page is hidden, with no stale flash.
  useLayoutEffect(() => () => reset(), []);

  useEffect(() => {
    const onPageShow = (e: PageTransitionEvent) => {
      if (e.persisted) reset(); // restored from the back/forward cache
    };
    window.addEventListener("pageshow", onPageShow);
    return () => window.removeEventListener("pageshow", onPageShow);
  }, []);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    const body = {
      url: url.trim(),
      scenario: scenario.trim(),
      target_url: targetUrl.trim() || undefined,
      ...(needsLogin ? { username, password } : {}),
    };
    setUsername("");
    setPassword("");
    try {
      const { run_id } = await startRun(body);
      reset();
      router.push(`/runs/${run_id}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Something went wrong.";
      const runId = err instanceof ApiError && err.status === 409 ? message.match(/\(([\w-]+)\)/)?.[1] : undefined;
      setError({ message, runId });
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="mt-8 space-y-6">
      <Field
        id="url" label="App URL" type="url" required value={url} onChange={(e) => setUrl(e.target.value)}
        hint={needsLogin ? "The login page of the app." : undefined}
        placeholder="https://app.example.com/" autoComplete="url"
      />
      <div>
        <label htmlFor="scenario" className="text-sm font-medium">Scenario</label>
        <p className="text-sm text-muted">What should the test do and check? Plain English is fine.</p>
        <textarea
          id="scenario" required rows={4} value={scenario} onChange={(e) => setScenario(e.target.value)}
          className={`${inputClass} resize-y`}
          placeholder="Add three todos, mark one as completed, then show only active todos and check that two remain."
        />
      </div>
      <Field
        id="target" label="Target page URL (optional)" type="url" value={targetUrl}
        onChange={(e) => setTargetUrl(e.target.value)}
        hint="Test this page instead of the one the app opens on."
      />

      <div className="border-t border-rule pt-6">
        <label className="flex cursor-pointer items-center gap-3 text-sm font-medium">
          <input
            type="checkbox" checked={needsLogin} onChange={(e) => setNeedsLogin(e.target.checked)}
            className="h-4 w-4 accent-ink"
          />
          This app needs login
        </label>
        {needsLogin && (
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <Field
              id="username" label="Username" required value={username}
              onChange={(e) => setUsername(e.target.value)} autoComplete="off"
            />
            <Field
              id="password" label="Password" type="password" required value={password}
              onChange={(e) => setPassword(e.target.value)} autoComplete="new-password"
            />
            <p className="text-sm text-muted sm:col-span-2">
              Used for this run only. Not saved, logged or sent to Claude.
            </p>
          </div>
        )}
      </div>

      {error && (
        <div role="alert" className="border-l-2 border-failed pl-3 text-sm">
          <p>{error.message}</p>
          {error.runId && (
            <Link href={`/runs/${error.runId}`} className="font-medium text-running underline underline-offset-2">
              Open the run in progress
            </Link>
          )}
        </div>
      )}

      <button
        type="submit" disabled={busy}
        className="rounded-md bg-ink px-5 py-2.5 text-sm font-medium text-paper hover:bg-ink/85 disabled:opacity-60"
      >
        {busy ? "Starting…" : "Start test"}
      </button>
    </form>
  );
}
