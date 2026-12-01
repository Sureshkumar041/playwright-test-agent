"""Step 3: run a pytest-playwright script and collect the results."""

import argparse
import logging
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

from agent import config

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT_SEC = 180


def run_test(
    script_path: str,
    run_dir: str | None = None,
    use_auth: bool = False,
    timeout: int = DEFAULT_TIMEOUT_SEC,
    state_path: Path | None = None,
    username: str | None = None,
    password: str | None = None,
) -> dict:
    """Run one test script with pytest and return a summary of the results.

    state_path (a saved session) takes precedence over use_auth / AUTH_STATE_PATH.
    username/password are passed to pytest only, as APP_USERNAME / APP_PASSWORD.
    """
    script = Path(script_path).resolve()
    out = (
        Path(run_dir)
        if run_dir
        else config.OUTPUT_DIR / "runs" / datetime.now().strftime("%Y%m%d_%H%M%S")
    )
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    xml_path, log_path = out / "results.xml", out / "pytest_output.log"

    env = os.environ.copy()  # the subprocess gets a copy; os.environ is not changed
    if username is not None:
        env["APP_USERNAME"] = username
    if password is not None:
        env["APP_PASSWORD"] = password
    if state_path:
        env["PW_STORAGE_STATE"] = str(Path(state_path).resolve())
    elif use_auth:
        if not config.AUTH_STATE_PATH.exists():
            raise FileNotFoundError(
                f"Auth state file not found: {config.AUTH_STATE_PATH}\n"
                "Create it by logging in manually (run from backend/):\n"
                "  playwright codegen --save-storage=auth.json <url>"
            )
        env["PW_STORAGE_STATE"] = str(
            config.AUTH_STATE_PATH
        )  # read by backend/conftest.py

    cmd = [
        sys.executable,
        "-m",
        "pytest",
        str(script),
        f"--junitxml={xml_path}",
        f"--output={out / 'artifacts'}",
        "--video=on",
        "--screenshot=on",
        "--tracing=retain-on-failure",
    ]
    if not config.HEADLESS:
        cmd.append("--headed")

    logger.info("Running: %s", " ".join(cmd))
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=config.BACKEND_DIR,
            env=env,
            timeout=timeout,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        output, returncode = proc.stdout, proc.returncode
    except subprocess.TimeoutExpired as exc:  # subprocess.run kills the process
        output, returncode = (exc.stdout or b"").decode(errors="replace"), None
    duration = round(time.monotonic() - start, 2)
    log_path.write_text(output, encoding="utf-8")

    result = _parse_junit(xml_path)
    if returncode is None:
        status = "error"
        result["failures"].append(
            {
                "test": script.name,
                "message": f"Timed out after {timeout}s",
                "details": "pytest was killed because it exceeded the timeout.",
            }
        )
    elif returncode == 0:
        status = "passed"
    elif returncode == 1:  # pytest exit code 1 = tests ran, some failed
        status = "failed"
    else:  # 2+ = interrupted / collection error / usage error / no tests
        status = "error"
        if not result["failures"]:
            result["failures"].append(
                {
                    "test": script.name,
                    "message": f"pytest exited with code {returncode}",
                    "details": output[-3000:],
                }
            )

    artifacts = out / "artifacts"
    result.update(
        {
            "status": status,
            "duration_sec": duration,
            "screenshots": sorted(str(p) for p in artifacts.rglob("*.png")),
            "traces": sorted(str(p) for p in artifacts.rglob("trace.zip")),
            "videos": sorted(str(p) for p in artifacts.rglob("*.webm")),
            "run_dir": str(out),
            "log_path": str(log_path),
        }
    )
    logger.info("Run finished: %s in %.2fs", status, duration)
    return result


def _parse_junit(xml_path: Path) -> dict:
    """Read counts and failure details from a JUnit XML file (zeros if missing)."""
    result = {
        "total": 0,
        "passed": 0,
        "failed": 0,
        "errors": 0,
        "skipped": 0,
        "failures": [],
    }
    if not xml_path.exists():
        logger.warning("No results file at %s", xml_path)
        return result

    for case in ET.parse(xml_path).getroot().iter("testcase"):
        result["total"] += 1
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        if problem is not None:
            result["failed" if problem.tag == "failure" else "errors"] += 1
            name = "::".join(filter(None, [case.get("classname"), case.get("name")]))
            message = (problem.get("message") or "").strip().splitlines()
            result["failures"].append(
                {
                    "test": name,
                    "message": message[0] if message else "",
                    "details": problem.text or "",
                }
            )
        elif case.find("skipped") is not None:
            result["skipped"] += 1
        else:
            result["passed"] += 1
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a pytest-playwright script.")
    parser.add_argument("--script", required=True, help="Path to the test script")
    parser.add_argument(
        "--auth", action="store_true", help="Use saved auth state (AUTH_STATE_PATH)"
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    r = run_test(args.script, use_auth=args.auth)

    print(f"Status:   {r['status']}")
    print(
        f"Tests:    {r['total']} total, {r['passed']} passed, {r['failed']} failed, "
        f"{r['errors']} errors, {r['skipped']} skipped"
    )
    print(f"Duration: {r['duration_sec']}s")
    for f in r["failures"]:
        print(f"FAIL {f['test']}: {f['message']}")
    for path in r["screenshots"] + r["traces"]:
        print(f"Artifact: {path}")
    print(f"Run dir:  {r['run_dir']}")
    print(f"Log:      {r['log_path']}")
    sys.exit(0 if r["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
