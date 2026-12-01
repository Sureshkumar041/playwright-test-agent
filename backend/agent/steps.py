"""Work out pass / fail / not_run per plan step from the script and the test result."""

import argparse
import ast
import json
import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)

STEP_RE = re.compile(r"^(\s*)# Step (\d+):")


def _step_ranges(script_text: str) -> dict[int, tuple[int, int]]:
    """Map step number -> (first line, last line) using the "# Step N:" comments."""
    lines = script_text.splitlines()
    try:  # the end of the test function closes the last step
        tree = ast.parse(script_text)
        func_end = max(n.end_lineno for n in tree.body if isinstance(n, ast.FunctionDef))
    except (SyntaxError, ValueError):
        func_end = len(lines)

    starts = [(i, int(m.group(2)), m.group(1)) for i, line in enumerate(lines, 1)
              if (m := STEP_RE.match(line))]
    ranges = {}
    for k, (start, number, indent) in enumerate(starts):
        if k + 1 < len(starts):
            end = starts[k + 1][0] - 1
        else:
            # The last step also stops at a non-step comment at the same indent,
            # e.g. "# Final expected: ...", so the lines after it count as a final check.
            end = func_end
            for i in range(start + 1, func_end + 1):
                if lines[i - 1].startswith(indent + "#") and not STEP_RE.match(lines[i - 1]):
                    end = i - 1
                    break
        ranges[number] = (start, end)
    return ranges


def step_statuses(
    script_text: str, plan_steps: list[dict], result: dict, script_name: str = "test_generated.py"
) -> dict:
    """Return {"steps": [{step, action, status, message}], "final_check_failed": bool}.

    status is passed / failed / not_run / unknown. Never raises.
    """
    def build(status_of: dict[int, str], failed_msg: str = "", final: bool = False) -> dict:
        steps = []
        for s in plan_steps:
            status = status_of.get(s.get("step"), "unknown")
            steps.append({"step": s.get("step"), "action": s.get("action"), "status": status,
                          "message": failed_msg if status == "failed" else ""})
        return {"steps": steps, "final_check_failed": final}

    numbers = [s.get("step") for s in plan_steps]
    try:
        status = result.get("status")
        if status == "passed":
            return build({n: "passed" for n in numbers})
        ranges = _step_ranges(script_text)
        failures = result.get("failures") or []
        if status != "failed" or not ranges or not failures:
            return build({})

        # The last "<script>:<line>:" in the traceback is the failing line in the script.
        hits = re.findall(rf"{re.escape(script_name)}:(\d+):", failures[0].get("details", ""))
        if not hits:
            return build({})
        line, message = int(hits[-1]), failures[0].get("message", "")

        ordered = sorted(ranges.items(), key=lambda item: item[1][0])
        if line < ordered[0][1][0]:  # before step 1, e.g. page.goto
            return build({n: "not_run" for n in numbers})
        if line > ordered[-1][1][1]:  # after the last step: a final check failed
            return build({n: "passed" for n in numbers}, final=True)
        failed = next(n for n, (start, end) in ordered if start <= line <= end)
        status_of = {n: "passed" if n < failed else "failed" if n == failed else "not_run"
                     for n in numbers}
        return build(status_of, message)
    except Exception:  # never crash the run because of this extra information
        logger.warning("Could not work out step statuses", exc_info=True)
        return build({})


def main() -> None:
    parser = argparse.ArgumentParser(description="Print per-step status for a run folder.")
    parser.add_argument("--run-dir", required=True, help="Run folder with plan.json and test_generated.py")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    run_dir = Path(args.run_dir)
    plan = json.loads((run_dir / "plan.json").read_text(encoding="utf-8"))
    script = (run_dir / "test_generated.py").read_text(encoding="utf-8")
    if (run_dir / "run.json").exists():
        result = json.loads((run_dir / "run.json").read_text(encoding="utf-8")).get("executor") or {}
    else:  # no run.json: rebuild the result from results.xml
        from agent.executor import _parse_junit

        result = _parse_junit(run_dir / "results.xml")
        result["status"] = "failed" if result["failed"] else "error" if result["errors"] else "passed"

    out = step_statuses(script, plan["steps"], result)
    for s in out["steps"]:
        print(f"Step {s['step']}: {s['status']:<8} {s['action']}"
              + (f"  ->  {s['message']}" if s["message"] else ""))
    print(f"Final check failed: {out['final_check_failed']}")


if __name__ == "__main__":
    main()
