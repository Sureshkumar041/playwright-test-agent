// Run `next dev` or `next start` with the host and port from .env.local
// (FRONTEND_HOST / FRONTEND_PORT). Next.js itself reads .env files only after
// the server has started, too late for -H / -p, so we load them first.
// Usage (via package.json): node scripts/next.mjs dev|start [extra next args]

import { spawn } from "node:child_process";
import { createRequire } from "node:module";
import nextEnv from "@next/env";

const [command, ...extraArgs] = process.argv.slice(2);
nextEnv.loadEnvConfig(process.cwd(), command === "dev");

const host = process.env.FRONTEND_HOST || "127.0.0.1";
const port = process.env.FRONTEND_PORT || "3000";
const nextBin = createRequire(import.meta.url).resolve("next/dist/bin/next");

const child = spawn(process.execPath, [nextBin, command, "-H", host, "-p", port, ...extraArgs], {
  stdio: "inherit",
});
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => child.kill(signal));
}
child.on("exit", (code) => process.exit(code ?? 0));
