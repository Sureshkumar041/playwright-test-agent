import { Suspense } from "react";
import RunView from "@/components/run/RunView";

export default function RunPage({ params }: PageProps<"/runs/[id]">) {
  return (
    <Suspense fallback={<p className="text-muted">Loading run…</p>}>
      <RunView params={params} />
    </Suspense>
  );
}
