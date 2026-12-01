"use client";

import Link from "next/link";
import { use } from "react";
import { useRun } from "@/lib/useRun";
import Downloads from "./Downloads";
import ErrorPanel from "./ErrorPanel";
import MediaPanel from "./MediaPanel";
import Pipeline, { pipelineNodes } from "./Pipeline";
import RunHeader from "./RunHeader";
import ScriptViewer from "./ScriptViewer";
import StepResults from "./StepResults";

export default function RunView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { run, error } = useRun(id);

  if (!run) {
    if (error?.status === 404) {
      return (
        <div>
          <h1 className="text-[20px] font-semibold">Run not found</h1>
          <p className="mt-2 text-muted">There is no run with the id <code className="font-mono">{id}</code>.</p>
          <Link href="/runs" className="mt-4 inline-block font-medium text-running underline underline-offset-2">See all runs</Link>
        </div>
      );
    }
    return <p className="text-muted">{error ? error.message : "Loading run…"}</p>;
  }

  const finished = run.status !== "running";
  const stoppedAt = pipelineNodes(run).find((n) => n.kind === "error")?.name;
  const failedStep = run.step_statuses?.find((s) => s.status === "failed")?.step;

  return (
    <div>
      <RunHeader run={run} />
      {error && <p className="mt-4 text-sm text-failed">{error.message} Retrying…</p>}
      <Pipeline run={run} />
      {run.status === "error" && <ErrorPanel run={run} runId={id} stoppedAt={stoppedAt} />}
      {!finished && <p className="mt-10 text-sm text-muted">Results appear here when the run finishes.</p>}

      {finished && (
        <div className="mt-10 space-y-12">
          {(run.plan || run.executor) && (
            <div className="grid gap-10 lg:grid-cols-[minmax(0,1fr)_480px]">
              {run.plan ? <StepResults run={run} /> : <div />}
              {run.executor && (
                <div>
                  <h2 className="mb-3 text-base font-semibold">What the browser saw</h2>
                  <MediaPanel run={run} runId={id} />
                </div>
              )}
            </div>
          )}
          {run.script && <ScriptViewer code={run.script} failedStep={failedStep} />}
          {run.plan && run.plan.assumptions.length > 0 && (
            <section aria-labelledby="assumptions-heading">
              <h2 id="assumptions-heading" className="text-base font-semibold">Assumptions in the plan</h2>
              <p className="mt-1 text-sm text-muted">Things Claude had to guess, usually elements not on the first page.</p>
              <ul className="mt-3 list-disc space-y-1 pl-5">
                {run.plan.assumptions.map((a, i) => <li key={i}>{a}</li>)}
              </ul>
            </section>
          )}
          {(run.finished_at || run.executor) && <Downloads run={run} runId={id} />}
        </div>
      )}
    </div>
  );
}
