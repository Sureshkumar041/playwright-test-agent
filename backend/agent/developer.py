"""Step 2: turn a test plan + page map into a runnable pytest-playwright script."""

import argparse
import ast
import json
import logging
import re
import subprocess
import sys
from pathlib import Path

from agent import config
from agent.llm import ask_claude

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a senior QA automation engineer writing a Playwright test in Python.
You get a test plan (JSON) and a "page map": the accessibility (aria) snapshot of the start page.

Return the script inside ONE ```python ... ``` block, with nothing after it.

Rules for the script:
- Only implement the steps in the plan. Do not add extra clicks or actions.
- pytest-playwright, sync API: `from playwright.sync_api import Page, expect`
- Exactly one test function named test_<test_name from the plan>, taking the `page: Page` fixture.
- Start with page.goto(<start_url from the plan>).
- Locators: prefer get_by_role, get_by_label, get_by_placeholder, get_by_text, get_by_test_id,
  using names from the page map. Use CSS selectors only when nothing else fits. No XPath.
- When you use name= with get_by_role, get_by_label or get_by_text and you use the full
  name from the page map, add exact=True. Every locator must match exactly one element.
- Assertions with expect(...) for each step's "expected" and for "final_expected".
- No time.sleep() and no page.wait_for_timeout(): rely on Playwright's auto-waiting and expect retries.
- Credentials: replace the {APP_USERNAME} / {APP_PASSWORD} placeholders with
  os.environ["APP_USERNAME"] / os.environ["APP_PASSWORD"]. Never hardcode them.
- Never use credential values in assertions or messages (for example, no
  to_have_value(os.environ[...])). Only use them in fill().
- A short comment above each step: "# Step N: <action>".
- A module docstring with the plan's summary."""


def build_user_prompt(plan: dict, page: dict) -> str:
    """Combine the plan and the page_reader result into the user message."""
    note = "\n(Note: the page map was truncated.)" if page["truncated"] else ""
    return (
        f"Test plan:\n{json.dumps(plan, indent=2, ensure_ascii=False)}\n\n"
        f"Start page URL: {page['url']}\n"
        f"Page title: {page['title']}\n\n"
        f"Page map (aria snapshot):\n{page['snapshot']}{note}"
    )


def clean_code(text: str) -> str:
    """Return the first ```python (or ```) block; ignore any text outside it."""
    for pattern in (r"```python[^\n]*\n(.*?)```", r"```[^\n]*\n(.*?)```"):
        match = re.search(pattern, text, re.DOTALL)
        if match:
            return match.group(1).strip() + "\n"
    # No complete fenced block: fall back to the whole text.
    code = text.strip()
    if code.startswith("```"):
        code = code.split("\n", 1)[1] if "\n" in code else ""
        code = code.rsplit("```", 1)[0]
    return code.strip() + "\n"


def check_code(code: str) -> str | None:
    """Return a problem description, or None if the code looks runnable."""
    try:
        ast.parse(code)
    except SyntaxError as exc:
        return f"syntax error on line {exc.lineno}: {exc.msg}"
    if "def test_" not in code:
        return "no 'def test_' function found"
    return None


def check_collect(path: Path) -> str | None:
    """Run `pytest --collect-only` on the script; return the cause if it fails."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", str(path)],
        cwd=config.BACKEND_DIR, capture_output=True, text=True, timeout=60,
    )
    output = proc.stdout + proc.stderr
    match = re.search(r"(\d+) tests? collected", output)
    if proc.returncode == 0 and match and int(match.group(1)) > 0:
        return None
    # pytest marks the real error lines with "E   "; use the last one if present.
    errors = [ln[1:].strip() for ln in output.splitlines() if ln.startswith("E ")]
    lines = errors or [ln for ln in output.splitlines() if ln.strip()] or ["no output"]
    return f"pytest collection failed (exit {proc.returncode}): {lines[-1]}"


def write_script(plan: dict, page: dict, run_dir: Path) -> Path:
    """Ask Claude (one call) for a test script, check it, and save it.

    Returns the path of <run_dir>/test_generated.py. If a check fails, the code
    is saved as <run_dir>/script_invalid.py instead and an error is raised.
    """
    logger.info("Writing script for plan: %s", plan.get("test_name"))
    code = clean_code(
        ask_claude(SYSTEM_PROMPT, build_user_prompt(plan, page), max_tokens=3000)
    )

    run_dir = Path(run_dir)
    path = run_dir / "test_generated.py"
    invalid = run_dir / "script_invalid.py"
    problem = check_code(code)
    if problem:
        invalid.write_text(code, encoding="utf-8")
        raise ValueError(f"Generated script is invalid ({problem}); saved to {invalid}")

    path.write_text(code, encoding="utf-8")
    problem = check_collect(path)
    if problem:
        path.replace(invalid)
        raise ValueError(f"Generated script is invalid ({problem}); saved to {invalid}")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a test script with Claude.")
    parser.add_argument(
        "--run-dir", required=True, help="Run folder with page.json and plan.json"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the prompts and stop (no API call)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    run_dir = Path(args.run_dir)
    page = json.loads((run_dir / "page.json").read_text(encoding="utf-8"))
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))

    if args.dry_run:
        print("=== SYSTEM PROMPT ===")
        print(SYSTEM_PROMPT)
        print("\n=== USER PROMPT ===")
        print(build_user_prompt(plan, page))
        return

    out_path = write_script(plan, page, run_dir=run_dir)
    print(out_path.read_text(encoding="utf-8"))
    print(f"Saved: {out_path}")


if __name__ == "__main__":
    main()
