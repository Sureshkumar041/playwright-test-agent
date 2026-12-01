import Link from "next/link";
import type { ReactNode } from "react";
import { StatusBadge } from "@/components/StatusIcon";
import { formatDate, formatDuration, formatTokens } from "@/lib/format";
import type { Run } from "@/lib/types";

export default function RunHeader({ run }: { run: Run }) {
  const tokens = run.tokens.reduce((sum, t) => sum + t.input_tokens + t.output_tokens, 0);
  // Older runs have no login_mode; a Login step then means "before_test".
  const mode = run.login_mode ?? (run.login ? "before_test" : null);
  const loginLabel = mode === "in_test" ? "Login tested in the script" : mode ? "Logged in before the test" : null;
  return (
    <header>
      <Link href="/runs" className="text-sm text-muted hover:text-ink">All runs</Link>
      <div className="mt-2 flex flex-col gap-3 md:flex-row md:items-start md:justify-between">
        <h1 className="max-w-3xl text-[20px] font-semibold leading-snug tracking-tight md:text-[28px] md:leading-tight">
          {run.scenario}
        </h1>
        <div className="shrink-0 md:pt-1.5"><StatusBadge kind={run.status} large /></div>
      </div>
      <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-sm">
        <Meta label="App">
          <a href={run.url} target="_blank" rel="noreferrer" className="break-all font-mono text-[13px] hover:underline">{run.url}</a>
        </Meta>
        {run.target_url && <Meta label="Target"><span className="break-all font-mono text-[13px]">{run.target_url}</span></Meta>}
        <Meta label="Started">{formatDate(run.started_at)}</Meta>
        {run.duration_sec != null && <Meta label="Duration">{formatDuration(run.duration_sec)}</Meta>}
        <Meta label="Usage">{formatTokens(tokens, run.fake_ai)}</Meta>
        {loginLabel && <Meta label="Login">{loginLabel}</Meta>}
        {run.fake_ai && <Meta label="Mode"><span className="text-error">Fake AI</span></Meta>}
      </dl>
    </header>
  );
}

function Meta({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="flex items-baseline gap-1.5">
      <dt className="text-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
