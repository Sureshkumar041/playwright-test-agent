"use client";

import { Highlight, themes } from "prism-react-renderer";
import { useState } from "react";

/** Line range (1-based, inclusive) of a step, matching backend/agent/steps.py: from its
 * "# Step N:" comment to the next step comment; the last step stops at a non-step
 * comment with the same indent (e.g. "# Final expected") or at the end. */
export function stepLines(code: string, step: number): [number, number] | null {
  const lines = code.split("\n");
  const start = lines.findIndex((l) => new RegExp(`^\\s*# Step ${step}:`).test(l));
  if (start < 0) return null;
  const indent = lines[start].match(/^\s*/)![0];
  let end = lines.findIndex((l, i) => i > start && /^\s*# Step \d+:/.test(l));
  if (end < 0) end = lines.findIndex((l, i) => i > start && l.startsWith(`${indent}#`));
  if (end < 0) end = lines.length;
  while (end > start + 1 && !lines[end - 1].trim()) end--; // drop trailing blank lines
  return [start + 1, end];
}

export default function ScriptViewer({ code, failedStep }: { code: string; failedStep?: number }) {
  const [copied, setCopied] = useState(false);
  const range = failedStep ? stepLines(code, failedStep) : null;

  async function copy() {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  function download() {
    const href = URL.createObjectURL(new Blob([code], { type: "text/x-python" }));
    const a = Object.assign(document.createElement("a"), { href, download: "test_generated.py" });
    a.click();
    URL.revokeObjectURL(href);
  }

  return (
    <section aria-labelledby="script-heading">
      <div className="flex flex-wrap items-center gap-3">
        <h2 id="script-heading" className="text-base font-semibold">Generated script</h2>
        {range && <span className="text-sm text-failed">Lines {range[0]}–{range[1]}: failed step {failedStep}</span>}
        <div className="ml-auto flex gap-2">
          <button type="button" onClick={copy} className="rounded-md border border-rule bg-surface px-3 py-1 text-sm hover:border-ink/40">
            {copied ? "Copied" : "Copy"}
          </button>
          <button type="button" onClick={download} className="rounded-md border border-rule bg-surface px-3 py-1 text-sm hover:border-ink/40">
            Download
          </button>
        </div>
      </div>
      <Highlight theme={themes.github} code={code.trimEnd()} language="python">
        {({ tokens, getLineProps, getTokenProps }) => (
          <pre className="mt-3 overflow-x-auto rounded border border-rule bg-surface py-3 font-mono text-[13px] leading-6">
            {tokens.map((line, i) => {
              const n = i + 1;
              const hit = range && n >= range[0] && n <= range[1];
              const { className, ...lineProps } = getLineProps({ line });
              return (
                <div key={i} {...lineProps} className={`${className} flex pr-4 ${hit ? "bg-failed/10 shadow-[inset_3px_0_0_var(--color-failed)]" : ""}`}>
                  <span aria-hidden="true" className="w-10 shrink-0 select-none pr-3 text-right text-muted/70">{n}</span>
                  <span>
                    {line.map((token, k) => <span key={k} {...getTokenProps({ token })} />)}
                  </span>
                </div>
              );
            })}
          </pre>
        )}
      </Highlight>
    </section>
  );
}
