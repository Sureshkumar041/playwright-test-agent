"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";

const NAV = [
  { href: "/", label: "New test" },
  { href: "/runs", label: "History" },
];

/** Main navigation; `active` marks the current page (unknown while prerendering). */
export function NavLinks({ active }: { active?: string | null }) {
  return (
    <nav aria-label="Main" className="flex gap-4 text-sm">
      {NAV.map((item) => {
        const current = active != null && (item.href === "/" ? active === "/" : active.startsWith(item.href));
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={current ? "page" : undefined}
            className={current ? "font-medium text-ink" : "text-muted hover:text-ink"}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

export function ActiveNavLinks() {
  return <NavLinks active={usePathname()} />;
}

/** Small backend status: "Fake AI" when the backend runs without Claude, or unreachable. */
export function HealthChip() {
  const [health, setHealth] = useState<"ok" | "fake" | "down" | null>(null);

  useEffect(() => {
    getHealth()
      .then((h) => setHealth(h.fake_ai ? "fake" : "ok"))
      .catch(() => setHealth("down"));
  }, []);

  if (health === "fake") {
    return (
      <span
        title="Plan and script come from fixtures; Claude is not called."
        className="rounded border border-error/40 px-2 py-0.5 text-xs font-medium text-error"
      >
        Fake AI
      </span>
    );
  }
  if (health === "down") return <span className="text-xs text-failed">Backend not reachable</span>;
  return null;
}
