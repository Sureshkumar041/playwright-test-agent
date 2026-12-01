import { fileUrl, runRelative } from "@/lib/api";
import type { Run } from "@/lib/types";

export default function Downloads({ run, runId }: { run: Run; runId: string }) {
  const trace = run.executor?.traces[0];
  const link = "font-medium text-running underline underline-offset-2";
  return (
    <section aria-labelledby="downloads-heading">
      <h2 id="downloads-heading" className="text-base font-semibold">Files</h2>
      <ul className="mt-3 space-y-3 text-sm">
        {run.finished_at && <li>
          <a href={fileUrl(runId, "report.html")} target="_blank" rel="noreferrer" className={link}>Report</a>
          <span className="text-muted"> · a single HTML file with everything on this page</span>
        </li>}
        {run.script && (
          <li>
            <a href={fileUrl(runId, "test_generated.py")} download className={link}>Script</a>
            <span className="text-muted"> · test_generated.py, runs with pytest-playwright</span>
          </li>
        )}
        {trace && (
          <li>
            <a href={fileUrl(runId, runRelative(trace, runId))} download className={link}>Trace</a>
            <span className="text-muted"> · step-by-step replay of the failed test. Open it with:</span>
            <code className="mt-1 block w-fit rounded border border-rule bg-surface px-2 py-1 font-mono text-[13px]">
              playwright show-trace trace.zip
            </code>
          </li>
        )}
      </ul>
    </section>
  );
}
