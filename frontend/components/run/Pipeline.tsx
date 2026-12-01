import { type Kind, StatusIcon } from "@/components/StatusIcon";
import { formatDuration } from "@/lib/format";
import type { Run } from "@/lib/types";

interface Node {
  name: string;
  kind: Kind;
  note: string;
}

const STEPS = ["Read page", "Plan", "Develop", "Execute"];

export function pipelineNodes(run: Run): Node[] {
  const usesLogin = run.login || run.steps.some((s) => s.name === "Login");
  const names = usesLogin ? ["Login", ...STEPS] : STEPS;
  const finished = run.status !== "running";

  return names.map((name, i) => {
    const done = run.steps.find((s) => s.name === name);
    if (done) {
      const note = formatDuration(done.duration_sec);
      if (done.status === "failed" || run.failed_step === name) return { name, kind: "error", note: `Failed · ${note}` };
      if (name === "Execute" && run.executor?.status === "failed") return { name, kind: "failed", note: `Test failed · ${note}` };
      return { name, kind: "passed", note };
    }
    if (run.current_step === name) return { name, kind: "running", note: "Running…" };
    if (!finished) return { name, kind: "waiting", note: "Waiting" };
    // An error run with no failed step stopped here (e.g. the server restarted).
    if (run.status === "error" && !run.failed_step && i === run.steps.length) {
      return { name, kind: "error", note: "Stopped" };
    }
    return { name, kind: "not_run", note: "Not run" };
  });
}

export default function Pipeline({ run }: { run: Run }) {
  const nodes = pipelineNodes(run);
  const current = nodes.findIndex((n) => n.kind === "running");

  return (
    <section aria-labelledby="pipeline-heading" className="mt-8">
      <h2 id="pipeline-heading" className="sr-only">Pipeline</h2>
      <p aria-live="polite" className="mb-4 text-sm text-muted">
        {current >= 0
          ? <>Step {current + 1} of {nodes.length}: <span className="font-medium text-running">{nodes[current].name}</span></>
          : run.status === "running" ? "Starting…" : null}
      </p>
      <ol className="flex flex-col md:flex-row">
        {nodes.map((node, i) => {
          const last = i === nodes.length - 1;
          const lineDone = node.kind === "passed" || node.kind === "failed";
          return (
            <li key={node.name} className="flex gap-3 md:flex-1 md:flex-col md:gap-2.5">
              <div className="flex flex-col items-center md:flex-row">
                <span className={`flex rounded-full bg-surface ${node.kind === "running" ? "ring-pulse" : ""}`}>
                  <StatusIcon kind={node.kind} size={28} />
                </span>
                {!last && (
                  <span
                    aria-hidden="true"
                    className={`min-h-5 w-0 flex-1 border-l-2 md:mx-2 md:h-0 md:min-h-0 md:w-auto md:border-l-0 md:border-t-2 ${
                      lineDone ? "border-ink/50" : "border-dashed border-rule"
                    }`}
                  />
                )}
              </div>
              <div className={`pb-5 md:pb-0 md:pr-4 ${node.kind === "not_run" || node.kind === "waiting" ? "text-muted" : ""}`}>
                <div className={`font-medium ${node.kind === "running" ? "text-running" : ""}`}>{node.name}</div>
                <div className="font-mono text-[13px] text-muted">{node.note}</div>
              </div>
            </li>
          );
        })}
      </ol>
    </section>
  );
}
