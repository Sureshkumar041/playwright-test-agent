"""Run the full agent: READ PAGE -> PLAN -> DEVELOP -> EXECUTE, then write a report."""

import argparse
import json
import logging
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from agent import config, llm
from agent.developer import write_script
from agent.executor import run_test
from agent.page_reader import read_page
from agent.planner import make_plan
from agent.report import write_report

logger = logging.getLogger(__name__)


def run_step(run: dict, number: int, name: str, fn: Callable[[], Any]) -> tuple[bool, Any]:
    """Run one step, time it, record it in `run`, and print one progress line."""
    print(f"[{number}/4] {name:<10}", end=" ", flush=True)
    tokens_before = len(llm.usage_log)
    start = time.monotonic()
    try:
        result, ok = fn(), True
    except Exception as exc:
        logger.debug("Step %s failed", name, exc_info=True)
        run["failed_step"], run["error"] = name, f"{type(exc).__name__}: {exc}"
        result, ok = None, False
    duration = round(time.monotonic() - start, 2)

    run["steps"].append({"name": name, "status": "ok" if ok else "failed", "duration_sec": duration})
    for usage in llm.usage_log[tokens_before:]:
        run["tokens"].append({"step": name, **usage})
    print(f"{'ok' if ok else 'FAILED'} ({duration}s)")
    return ok, result


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def run_pipeline(url: str, scenario: str, use_auth: bool) -> tuple[dict, Path]:
    """Run all four steps in one run folder; stop at the first failing step."""
    started = datetime.now()
    run_dir = config.OUTPUT_DIR / "runs" / started.strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    run: dict = {
        "scenario": scenario, "url": url, "started_at": started.isoformat(timespec="seconds"),
        "status": "error", "failed_step": None, "error": None,
        "steps": [], "tokens": [], "executor": None,
    }

    ok, page = run_step(run, 1, "Read page", lambda: read_page(url, use_auth=use_auth))
    if ok:
        save_json(run_dir / "page.json", page)
        ok, plan = run_step(run, 2, "Plan", lambda: make_plan(scenario, page))
    if ok:
        save_json(run_dir / "plan.json", plan)
        ok, script = run_step(run, 3, "Develop", lambda: write_script(plan, page, run_dir))
    if ok:
        ok, result = run_step(
            run, 4, "Execute", lambda: run_test(str(script), run_dir=str(run_dir), use_auth=use_auth)
        )
    if ok:
        run["executor"], run["status"] = result, result["status"]
        if result["status"] == "error":  # pytest itself could not run the script
            run["failed_step"] = "Execute"
            run["error"] = result["failures"][0]["message"] if result["failures"] else "pytest error"

    run["finished_at"] = datetime.now().isoformat(timespec="seconds")
    run["duration_sec"] = round(sum(s["duration_sec"] for s in run["steps"]), 2)
    save_json(run_dir / "run.json", run)
    return run, write_report(run, run_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan, write and run a UI test with Claude.")
    parser.add_argument("--url", required=True, help="Start page URL")
    parser.add_argument("--scenario", required=True, help="Plain-English test scenario")
    parser.add_argument("--auth", action="store_true", help="Use saved auth state (AUTH_STATE_PATH)")
    args = parser.parse_args()

    # Only warnings and errors from the modules; the progress lines come from print().
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    run, report = run_pipeline(args.url, args.scenario, args.auth)

    tokens = sum(t["input_tokens"] + t["output_tokens"] for t in run["tokens"])
    print(f"\nStatus:  {run['status'].upper()}  ({run['duration_sec']}s, {tokens} tokens)")
    if run["failed_step"]:
        print(f"Failed:  {run['failed_step']}: {run['error']}")
    print(f"Report:  {report}")
    sys.exit(0 if run["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
