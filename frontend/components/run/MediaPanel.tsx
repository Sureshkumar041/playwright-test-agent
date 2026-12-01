import { fileUrl, runRelative } from "@/lib/api";
import type { Run } from "@/lib/types";

/** Video of the test and the final screenshot (older runs may have neither). */
export default function MediaPanel({ run, runId }: { run: Run; runId: string }) {
  const videos = run.videos ?? (run.executor?.videos ?? []).map((v) => runRelative(v, runId));
  const shots = run.executor?.screenshots ?? [];
  const screenshot = run.final_screenshot ?? (shots.length ? runRelative(shots[shots.length - 1], runId) : null);

  if (!videos.length && !screenshot) {
    return <p className="text-sm text-muted">No video or screenshot for this run.</p>;
  }
  return (
    <div className="space-y-6">
      {videos[0] && (
        <figure>
          <video
            controls preload="metadata" src={fileUrl(runId, videos[0])}
            poster={screenshot ? fileUrl(runId, screenshot) : undefined}
            className="w-full rounded border border-rule bg-surface"
          />
          <figcaption className="mt-1.5 text-sm text-muted">Recording of the test run</figcaption>
        </figure>
      )}
      {screenshot && (
        <figure>
          <a href={fileUrl(runId, screenshot)} target="_blank" rel="noreferrer">
            {/* eslint-disable-next-line @next/next/no-img-element -- served by the backend, not optimisable */}
            <img src={fileUrl(runId, screenshot)} alt="The page at the end of the test" className="max-h-[560px] w-full rounded border border-rule bg-surface object-contain object-top" />
          </a>
          <figcaption className="mt-1.5 text-sm text-muted">Final screenshot · click to open full size</figcaption>
        </figure>
      )}
    </div>
  );
}
