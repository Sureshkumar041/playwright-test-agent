import { type Kind, KIND, StatusIcon } from "@/components/StatusIcon";
import type { Run } from "@/lib/types";

/** The plan's steps as a ledger, each with its result from the test run. */
export default function StepResults({ run }: { run: Run }) {
  const plan = run.plan!;
  const statuses = new Map((run.step_statuses ?? []).map((s) => [s.step, s]));
  const failure = run.executor?.failures[0];
  const ran = Boolean(run.executor);
  const fallback: Kind = ran ? "unknown" : "not_run"; // no executor: the test never ran
  const finalKind: Kind = run.final_check_failed
    ? "failed"
    : run.status === "passed" ? "passed" : statuses.size || !ran ? "not_run" : "unknown";

  return (
    <section aria-labelledby="steps-heading">
      <h2 id="steps-heading" className="text-base font-semibold">{ran ? "Test steps" : "Planned steps"}</h2>
      <p className="mt-1 text-sm text-muted">
        {plan.summary}
        {!ran && " The test didn't run, so these steps have no result."}
      </p>

      {!run.step_statuses && failure && (
        <p className="mt-3 text-sm text-muted">
          This run is older than per-step results, so each step shows as unknown. The failure was:{" "}
          <span className="font-mono text-failed">{failure.message}</span>
        </p>
      )}

      <ol className="mt-4">
        {plan.steps.map((step) => {
          const result = statuses.get(step.step);
          const kind: Kind = result?.status ?? fallback;
          const failed = kind === "failed";
          return (
            <li key={step.step} className="relative flex gap-3 pb-5 last:pb-0">
              <Rail />
              <span className="relative mt-0.5 flex h-fit rounded-full bg-paper" title={KIND[kind].label}>
                <StatusIcon kind={kind} size={20} />
              </span>
              <div className={`min-w-0 flex-1 ${kind === "not_run" ? "opacity-60" : ""}`}>
                <div className="flex flex-wrap items-baseline gap-x-2">
                  <span className="font-mono text-[13px] text-muted">Step {step.step}</span>
                  <span className="font-medium">{step.action}</span>
                  <StatusLabel kind={kind} />
                </div>
                <div className="mt-0.5 break-words font-mono text-[13px] text-muted">
                  {step.target}
                  {step.value != null && <> · value “{step.value}”</>}
                </div>
                {step.expected && <p className="mt-1 text-sm">Expect: {step.expected}</p>}
                {failed && result?.message && (
                  <pre className="mt-2 whitespace-pre-wrap break-words border-l-2 border-failed bg-failed/5 px-3 py-2 font-mono text-[13px] text-failed">
                    {result.message}
                  </pre>
                )}
              </div>
            </li>
          );
        })}
        <li className="relative flex gap-3 border-t border-rule pt-4 mt-1">
          <span className="relative mt-0.5 flex h-fit" title={KIND[finalKind].label}>
            <StatusIcon kind={finalKind} size={20} />
          </span>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-baseline gap-x-2">
              <span className="font-medium">Final check</span>
              <StatusLabel kind={finalKind} />
            </div>
            <p className="mt-0.5 text-sm">{plan.final_expected}</p>
            {run.final_check_failed && failure && (
              <pre className="mt-2 whitespace-pre-wrap break-words border-l-2 border-failed bg-failed/5 px-3 py-2 font-mono text-[13px] text-failed">
                All steps passed, but the final check failed: {failure.message}
              </pre>
            )}
          </div>
        </li>
      </ol>

      {failure?.details && (
        <details className="mt-6 border-t border-rule pt-4">
          <summary className="cursor-pointer text-sm font-medium">Full error output</summary>
          <pre className="mt-2 max-h-96 overflow-auto rounded border border-rule bg-surface p-3 font-mono text-[12px] leading-5">
            {failure.details}
          </pre>
        </details>
      )}
    </section>
  );
}

/** Result text next to a step; "Passed" stays quiet (icon only) so problems stand out. */
function StatusLabel({ kind }: { kind: Kind }) {
  if (kind === "passed") return <span className="sr-only">Passed</span>;
  return <span className={`text-sm ${KIND[kind].color}`}>{KIND[kind].label}</span>;
}

/** The vertical line that links step icons. */
function Rail() {
  return <span aria-hidden="true" className="absolute bottom-0 left-[9px] top-6 w-0.5 bg-rule" />;
}
