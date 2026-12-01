"""Step 1: turn a plain-English scenario + page map into a structured test plan."""

import argparse
import json
import logging
from datetime import datetime

from agent import config
from agent.llm import ask_claude
from agent.page_reader import read_page

logger = logging.getLogger(__name__)

REQUIRED_KEYS = [
    "test_name",
    "summary",
    "start_url",
    "steps",
    "final_expected",
    "assumptions",
]

SYSTEM_PROMPT = """You are a QA engineer planning an automated UI test (Playwright).
You get a test scenario and a "page map": the accessibility (aria) snapshot of the start page.

Return ONLY a JSON object. No markdown, no code fences, no text before or after it.
Use exactly this shape:
{
  "test_name": "short_snake_case_name",
  "summary": "one sentence describing what the test checks",
  "start_url": "url",
  "steps": [
    {"step": 1, "action": "what to do",
     "target": "element as it appears in the page map, e.g. textbox \\"Username\\"",
     "value": "text to type, or null",
     "expected": "what should be true after this step, or null"}
  ],
  "final_expected": "the main result the test must confirm",
  "assumptions": ["anything you had to guess, e.g. elements not in the page map"]
}

Rules:
- Use element names exactly as they appear in the page map.
- If a step needs an element that is not in the page map (e.g. on a later page),
  still write the step, and add a note about it in "assumptions".
- Keep the plan short: only the steps needed for the scenario.
- For login credentials, never invent values: use the placeholders {APP_USERNAME} and {APP_PASSWORD}.
- Only include actions the scenario asks for. Never click buttons or links that submit, save,
  delete, send, approve, punch in/out or otherwise change data, unless the scenario
  explicitly asks for that action."""


LOGIN_NOTES = {
    "before_test": "The browser is already logged in. Do not include login steps.",
    "in_test": "The test must log in itself. Use the placeholders {APP_USERNAME} and "
    "{APP_PASSWORD} for the credentials.",
}


def build_user_prompt(scenario: str, page: dict, login_mode: str | None = None) -> str:
    """Combine the scenario and the page_reader result into the user message."""
    note = "\n(Note: the page map was truncated.)" if page["truncated"] else ""
    login_note = f"{LOGIN_NOTES[login_mode]}\n\n" if login_mode else ""
    return (
        f"{login_note}Scenario:\n{scenario}\n\n"
        f"Start page URL: {page['url']}\n"
        f"Page title: {page['title']}\n\n"
        f"Page map (aria snapshot):\n{page['snapshot']}{note}"
    )


def parse_plan(text: str) -> dict:
    """Parse Claude's JSON reply (stripping ``` fences) and check the required keys."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else ""
        cleaned = cleaned.rsplit("```", 1)[0].strip()
    # Keep only the JSON object, ignoring stray text before or after it.
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start != -1 and end > start:
        cleaned = cleaned[start : end + 1]
    try:
        plan = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Claude did not return valid JSON ({exc}).\nRaw response:\n{text}"
        ) from exc

    missing = (
        [key for key in REQUIRED_KEYS if key not in plan]
        if isinstance(plan, dict)
        else REQUIRED_KEYS
    )
    if missing:
        raise ValueError(f"Plan is missing keys {missing}.\nRaw response:\n{text}")
    return plan


def make_plan(scenario: str, page: dict, login_mode: str | None = None) -> dict:
    """Ask Claude (one call) for a test plan for `scenario` on the given page."""
    logger.info("Planning scenario: %s", scenario)
    return parse_plan(ask_claude(SYSTEM_PROMPT, build_user_prompt(scenario, page, login_mode)))


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a test plan with Claude.")
    parser.add_argument("--url", required=True, help="Start page URL")
    parser.add_argument("--scenario", required=True, help="Plain-English test scenario")
    parser.add_argument(
        "--auth", action="store_true", help="Use saved auth state (AUTH_STATE_PATH)"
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
    page = read_page(args.url, use_auth=args.auth)

    if args.dry_run:
        print("=== SYSTEM PROMPT ===")
        print(SYSTEM_PROMPT)
        print("\n=== USER PROMPT ===")
        print(build_user_prompt(args.scenario, page))
        return

    plan = make_plan(args.scenario, page)

    print(f"Test:     {plan['test_name']}")
    print(f"Summary:  {plan['summary']}")
    print(f"Start:    {plan['start_url']}")
    print("Steps:")
    for s in plan["steps"]:
        print(
            f"  {s.get('step')}. {s.get('action')} -> {s.get('target')}"
            + (f" | value: {s['value']}" if s.get("value") is not None else "")
        )
        if s.get("expected"):
            print(f"     expect: {s['expected']}")
    print(f"Final:    {plan['final_expected']}")
    print("Assumptions:")
    for a in plan["assumptions"] or ["(none)"]:
        print(f"  - {a}")

    run_dir = config.OUTPUT_DIR / "runs" / datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "page.json").write_text(
        json.dumps(page, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (run_dir / "plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"\nSaved: {run_dir / 'page.json'}")
    print(f"Saved: {run_dir / 'plan.json'}")


if __name__ == "__main__":
    main()
