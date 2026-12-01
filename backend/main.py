"""Run the full agent: [LOGIN ->] READ PAGE -> PLAN -> DEVELOP -> EXECUTE, then write a report."""

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from agent import config, llm, runs_store
from agent.developer import write_script
from agent.executor import run_test
from agent.fake_ai import fake_plan, fake_script
from agent.login import auto_login
from agent.page_reader import read_page
from agent.planner import make_plan
from agent.report import write_report
from agent.steps import step_statuses

logger = logging.getLogger(__name__)


def run_step(run: dict, run_dir: Path, total: int, name: str, fn: Callable[[], Any]) -> tuple[bool, Any]:
    """Run one step, time it, record it in `run` (saved before and after), and print progress."""
    print(f"[{len(run['steps']) + 1}/{total}] {name:<10}", end=" ", flush=True)
    run["current_step"] = name
    runs_store.save_run(run_dir, run)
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
    runs_store.save_run(run_dir, run)
    print(f"{'ok' if ok else 'FAILED'} ({duration}s)")
    return ok, result


def hide_credentials(text: str, username: str, password: str) -> str:
    """Replace the username and password with their placeholders (a page may show them)."""
    return text.replace(password, "{APP_PASSWORD}").replace(username, "{APP_USERNAME}")


def login_step(login_url: str, username: str, password: str, state_path: Path) -> str:
    """Run auto_login; return the landed URL or raise with its (credential-free) message."""
    result = auto_login(login_url, username, password, state_path)
    if not result["success"]:
        raise RuntimeError(result["message"])
    return result["landed_url"]


def run_pipeline(
    url: str,
    scenario: str,
    use_auth: bool = False,
    username: str | None = None,
    password: str | None = None,
    target_url: str | None = None,
    login_mode: str = "before_test",
    run_id: str | None = None,
    run_dir: Path | None = None,
) -> tuple[dict, Path]:
    """Run all steps in one run folder; stop at the first failing step.

    If username and password are given, `url` is the login page. login_mode "before_test":
    log in first and use that session (deleted at the end) for reading the page and executing.
    "in_test": no Login step; the generated test logs in itself with APP_USERNAME / APP_PASSWORD.
    run_id/run_dir let the API create the run first; otherwise a new one is created.
    run.json is saved at the start ("running") and after every step.
    """
    if not run_dir:
        run_id, run_dir = runs_store.create_run()
    if login_mode not in ("before_test", "in_test"):
        raise ValueError(f"Unknown login_mode: {login_mode!r}")
    credentials = bool(username and password)
    login = credentials and login_mode == "before_test"  # run the Login step first
    state_path = run_dir / "auth_state.json" if login else None
    total = 5 if login else 4
    run: dict = {
        "run_id": run_id, "scenario": scenario, "url": url, "target_url": target_url,
        "login": login, "login_mode": login_mode if credentials else None, "fake_ai": config.FAKE_AI,
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "status": "running", "current_step": None, "failed_step": None, "error": None,
        "steps": [], "tokens": [], "executor": None,
    }
    runs_store.save_run(run_dir, run)

    try:
        ok, page_url = True, url
        if login:
            ok, landed = run_step(
                run, run_dir, total, "Login", lambda: login_step(url, username, password, state_path)
            )
            page_url = target_url or landed
        if ok:
            ok, page = run_step(
                run, run_dir, total, "Read page",
                lambda: read_page(page_url, use_auth=use_auth, state_path=state_path),
            )
        if ok:
            if credentials:  # keep credentials out of page.json and away from Claude
                page["snapshot"] = hide_credentials(page["snapshot"], username, password)
            runs_store.save_file(run_dir, "page.json", page)
            plan_fn = fake_plan if config.FAKE_AI else lambda: make_plan(scenario, page, login_mode=run["login_mode"])
            ok, plan = run_step(run, run_dir, total, "Plan", plan_fn)
        if ok:
            runs_store.save_file(run_dir, "plan.json", plan)
            dev_fn = (lambda: fake_script(run_dir)) if config.FAKE_AI else lambda: write_script(plan, page, run_dir)
            ok, script = run_step(run, run_dir, total, "Develop", dev_fn)
        if ok:
            ok, result = run_step(
                run, run_dir, total, "Execute",
                lambda: run_test(
                    str(script), run_dir=str(run_dir), use_auth=use_auth,
                    state_path=state_path, username=username, password=password,
                ),
            )
        if ok:
            run["executor"], run["status"] = result, result["status"]
            if result["status"] == "error":  # pytest itself could not run the script
                run["failed_step"] = "Execute"
                run["error"] = result["failures"][0]["message"] if result["failures"] else "pytest error"
            statuses = step_statuses(script.read_text(encoding="utf-8"), plan["steps"], result)
            run["step_statuses"] = statuses["steps"]
            run["final_check_failed"] = statuses["final_check_failed"]
            run["videos"] = [os.path.relpath(v, run_dir) for v in result["videos"]]
            shots = result["screenshots"]
            run["final_screenshot"] = os.path.relpath(shots[-1], run_dir) if shots else None
    except Exception as exc:  # unexpected bug: never leave the run "running"
        logger.exception("Run crashed")
        run["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if state_path:  # contains session cookies
            state_path.unlink(missing_ok=True)
        if run["status"] == "running":  # a step failed before Execute finished
            run["status"] = "error"
        run["current_step"] = None
        run["finished_at"] = datetime.now().isoformat(timespec="seconds")
        run["duration_sec"] = round(sum(s["duration_sec"] for s in run["steps"]), 2)
        runs_store.save_run(run_dir, run)

    report = write_report(run, run_dir)
    if password:  # safety check: the password must never end up in the outputs
        for path in (run_dir / "run.json", run_dir / "page.json", report):
            if path.exists() and password in path.read_text(encoding="utf-8"):
                logger.error("SECURITY: the password appears in %s", path)
    return run, report


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan, write and run a UI test with Claude.")
    parser.add_argument("--url", required=True, help="Start page URL")
    parser.add_argument("--scenario", required=True, help="Plain-English test scenario")
    parser.add_argument("--auth", action="store_true", help="Use saved auth state (AUTH_STATE_PATH)")
    parser.add_argument(
        "--login", action="store_true",
        help="--url is a login page; log in with APP_USERNAME / APP_PASSWORD first",
    )
    parser.add_argument("--target-url", help="Page to test after login (default: landing page)")
    args = parser.parse_args()

    # Only warnings and errors from the modules; the progress lines come from print().
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    username = password = None
    if args.login:
        # config loads .env without override, so values set in the shell win.
        username, password = config.APP_USERNAME, config.APP_PASSWORD
        if not username or not password:
            raise SystemExit("--login needs APP_USERNAME and APP_PASSWORD (environment or backend/.env).")
    run, report = run_pipeline(
        args.url, args.scenario, args.auth, username, password, args.target_url
    )

    tokens = sum(t["input_tokens"] + t["output_tokens"] for t in run["tokens"])
    print(f"\nStatus:  {run['status'].upper()}  ({run['duration_sec']}s, {tokens} tokens)")
    if run["failed_step"]:
        print(f"Failed:  {run['failed_step']}: {run['error']}")
    print(f"Report:  {report}")
    sys.exit(0 if run["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
