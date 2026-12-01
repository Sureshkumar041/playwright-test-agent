import Link from "next/link";
import { fileUrl } from "@/lib/api";
import type { Run } from "@/lib/types";

const NEXT_STEPS: Record<string, string> = {
  Login: "Check that the App URL is the login page and the username and password are right. Logins with a one-time code or captcha aren't supported.",
  "Read page": "Check that the URL opens from this machine, then start the test again.",
  Plan: "Claude's plan couldn't be used. Start the test again; if it keeps failing, make the scenario more specific.",
  Develop: "The generated script wasn't valid, so it wasn't run. Start the test again; the invalid script is linked below.",
  Execute: "pytest couldn't run the generated script. Check the report for the log, then start the test again.",
};

/** Shown for runs that stopped with an error before the test could give a result. */
export default function ErrorPanel({ run, runId, stoppedAt }: { run: Run; runId: string; stoppedAt?: string }) {
  const interrupted = run.error?.startsWith("Interrupted");
  const step = run.failed_step ?? stoppedAt;
  const advice = interrupted
    ? "The backend restarted while this run was in progress. Start the test again."
    : (step && NEXT_STEPS[step]) || "Start the test again. If it keeps failing, check the backend log.";

  return (
    <section role="alert" className="mt-8 border-l-2 border-error pl-4">
      <h2 className="font-semibold text-error">
        {interrupted ? `Interrupted${step ? ` during ${step}` : ""}` : `${step ?? "The run"} failed`}
      </h2>
      {run.error && !interrupted && (
        <pre className="mt-2 whitespace-pre-wrap break-words font-mono text-[13px]">{run.error}</pre>
      )}
      <p className="mt-2 max-w-2xl">{advice}</p>
      <div className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-sm">
        <Link href="/" className="font-medium text-running underline underline-offset-2">Start a new test</Link>
        {run.failed_step === "Develop" && run.error?.includes("script_invalid.py") && (
          <a href={fileUrl(runId, "script_invalid.py")} className="text-running underline underline-offset-2">Download the invalid script</a>
        )}
      </div>
    </section>
  );
}
