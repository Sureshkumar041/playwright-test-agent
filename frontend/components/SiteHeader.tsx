import Link from "next/link";
import { Suspense } from "react";
import { ActiveNavLinks, HealthChip, NavLinks } from "./HeaderParts";

export default function SiteHeader() {
  return (
    <header className="border-b border-rule bg-surface">
      <div className="mx-auto flex h-14 max-w-[1120px] items-center gap-6 px-4 md:px-8">
        <Link href="/" className="font-semibold tracking-tight" style={{color:"#0094ed"}}>
          Test agent
        </Link>
        <Suspense fallback={<NavLinks />}>
          <ActiveNavLinks />
        </Suspense>
        <div className="ml-auto">
          <HealthChip />
        </div>
      </div>
    </header>
  );
}
