"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { listRuns } from "@/lib/api";
import { formatDate, formatDuration, formatTokens, shortUrl } from "@/lib/format";
import type { RunSummary } from "@/lib/types";
import { type Kind, StatusBadge, StatusIcon } from "./StatusIcon";

export default function RunHistory() {
  const router = useRouter();
  const [runs, setRuns] = useState<RunSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // Re-runs each time the page becomes visible again, so the list is always current.
    listRuns()
      .then((list) => {
        setRuns(list);
        setError(null);
      })
      .catch((err: Error) => setError(err.message));
  }, []);

  if (error) return <p role="alert" className="mt-6 text-failed">{error}</p>;
  if (!runs) return <p className="mt-6 text-muted">Loading runs…</p>;
  if (!runs.length) {
    return (
      <div className="mt-10 border-t border-rule pt-10">
        <p className="font-medium">No tests yet</p>
        <p className="mt-1 text-muted">Runs appear here once you start one.</p>
        <Link href="/" className="mt-4 inline-block rounded-md bg-ink px-4 py-2 text-sm font-medium text-paper">
          Start a test
        </Link>
      </div>
    );
  }

  const kind = (r: RunSummary): Kind => r.status ?? "unknown";
  const href = (r: RunSummary) => `/runs/${r.run_id}`;

  return (
    <>
      {/* Mobile: a simple list */}
      <ul className="mt-6 divide-y divide-rule border-y border-rule md:hidden">
        {runs.map((r) => (
          <li key={r.run_id}>
            <Link href={href(r)} className="flex gap-3 py-3">
              <span className="mt-1"><StatusIcon kind={kind(r)} /></span>
              <span className="min-w-0">
                <span className="block font-medium">{r.scenario}{r.fake_ai && <FakeTag />}</span>
                <span className="block truncate font-mono text-[13px] text-muted">{shortUrl(r.url)}</span>
                <span className="block text-sm text-muted">
                  {formatDate(r.started_at)} · {formatDuration(r.duration_sec)}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>

      {/* Desktop: a table; the whole row opens the run, the scenario is the keyboard link */}
      <table className="mt-6 hidden w-full border-collapse text-left text-sm md:table">
        <thead>
          <tr className="border-b border-ink/70 text-muted">
            <th scope="col" className="py-2 pr-4 font-medium">Status</th>
            <th scope="col" className="py-2 pr-4 font-medium">Scenario</th>
            <th scope="col" className="py-2 pr-4 font-medium">App URL</th>
            <th scope="col" className="py-2 pr-4 font-medium">Started</th>
            <th scope="col" className="py-2 pr-4 text-right font-medium">Duration</th>
            <th scope="col" className="py-2 text-right font-medium">Usage</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((r) => (
            <tr
              key={r.run_id}
              onClick={() => router.push(href(r))}
              className="cursor-pointer border-b border-rule align-top hover:bg-surface"
            >
              <td className="whitespace-nowrap py-3 pr-4">
                <StatusBadge kind={kind(r)} />
                {r.fake_ai && <FakeTag />}
              </td>
              <td className="py-3 pr-4">
                <Link href={href(r)} onClick={(e) => e.stopPropagation()} className="line-clamp-2 font-medium hover:underline">
                  {r.scenario}
                </Link>
              </td>
              <td className="max-w-[220px] truncate py-3 pr-4 font-mono text-[13px] text-muted">{shortUrl(r.url)}</td>
              <td className="whitespace-nowrap py-3 pr-4">{formatDate(r.started_at)}</td>
              <td className="whitespace-nowrap py-3 pr-4 text-right font-mono text-[13px]">{formatDuration(r.duration_sec) || "–"}</td>
              <td className="whitespace-nowrap py-3 text-right font-mono text-[13px]">{formatTokens(r.total_tokens, r.fake_ai)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

function FakeTag() {
  return (
    <span title="Plan and script came from fixtures; Claude was not called." className="ml-2 rounded border border-error/40 px-1.5 py-px align-[1px] text-xs font-medium text-error">
      Fake AI
    </span>
  );
}
