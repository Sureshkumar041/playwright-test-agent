"""Write a self-contained HTML report (report.html) for one run folder."""

import argparse
import json
import logging
import os
from html import escape
from pathlib import Path

logger = logging.getLogger(__name__)

COLORS = {"passed": "#1a7f37", "failed": "#cf222e", "error": "#d4760a"}

CSS = """
body { font-family: system-ui, sans-serif; margin: 0 auto; max-width: 960px; padding: 24px 16px;
       color: #1f2328; background: #fff; line-height: 1.5; }
h1 { font-size: 22px; margin: 0 0 4px; } h2 { font-size: 17px; margin: 28px 0 8px;
     border-bottom: 1px solid #d0d7de; padding-bottom: 4px; }
.badge { display: inline-block; color: #fff; font-weight: 700; font-size: 18px;
         padding: 6px 16px; border-radius: 6px; text-transform: uppercase; }
.muted { color: #59636e; } .alert { background: #ffebe9; border: 1px solid #cf222e;
         padding: 10px 14px; border-radius: 6px; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { border: 1px solid #d0d7de; padding: 6px 8px; text-align: left; vertical-align: top; }
th { background: #f6f8fa; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; padding: 12px; overflow-x: auto;
      font-size: 13px; white-space: pre-wrap; word-break: break-word; }
img { max-width: 100%; border: 1px solid #d0d7de; }
.ok { color: #1a7f37; font-weight: 600; } .failed { color: #cf222e; font-weight: 600; }
"""


def _rows(rows: list[list]) -> str:
    """Render table body rows, escaping every cell."""
    return "".join(
        "<tr>" + "".join(f"<td>{escape('' if c is None else str(c))}</td>" for c in r) + "</tr>"
        for r in rows
    )


def _plan_section(plan: dict) -> str:
    steps = [[s.get("step"), s.get("action"), s.get("target"), s.get("value"), s.get("expected")]
             for s in plan.get("steps", [])]
    assumptions = "".join(f"<li>{escape(str(a))}</li>" for a in plan.get("assumptions", []))
    return (
        f"<h2>Test plan</h2><p>{escape(plan.get('summary', ''))}</p>"
        "<table><tr><th>#</th><th>Action</th><th>Target</th><th>Value</th><th>Expected</th></tr>"
        f"{_rows(steps)}</table>"
        f"<p><b>Final expected:</b> {escape(plan.get('final_expected', ''))}</p>"
        f"<p><b>Assumptions:</b></p><ul>{assumptions or '<li>(none)</li>'}</ul>"
    )


def _result_section(result: dict, run_dir: Path) -> str:
    html = (
        "<h2>Result</h2><table><tr><th>Total</th><th>Passed</th><th>Failed</th>"
        "<th>Errors</th><th>Skipped</th><th>Duration</th></tr>"
        + _rows([[result["total"], result["passed"], result["failed"], result["errors"],
                  result["skipped"], f"{result['duration_sec']}s"]]) + "</table>"
    )
    for f in result["failures"]:
        html += (f"<h3>{escape(f['test'])}</h3><p class='failed'>{escape(f['message'])}</p>"
                 f"<pre>{escape(f['details'])}</pre>")
    for shot in result["screenshots"]:
        rel = os.path.relpath(shot, run_dir)
        html += f"<h2>Screenshot</h2><p class='muted'>{escape(rel)}</p><img src='{escape(rel)}' alt='screenshot'>"
    for trace in result["traces"]:
        html += (f"<h2>Trace</h2><p class='muted'>{escape(os.path.relpath(trace, run_dir))}</p>"
                 f"<pre>playwright show-trace {escape(trace)}</pre>")
    return html


def write_report(run: dict, run_dir: Path) -> Path:
    """Build report.html from the run dict plus the files saved in run_dir."""
    run_dir = Path(run_dir)
    status = run.get("status", "error")
    tokens = sum(t["input_tokens"] + t["output_tokens"] for t in run.get("tokens", []))

    body = (
        f"<h1>{escape(run.get('scenario', ''))}</h1>"
        f"<p class='muted'>{escape(run.get('url', ''))}<br>{escape(run.get('started_at', ''))}</p>"
        f"<p><span class='badge' style='background:{COLORS.get(status, COLORS['error'])}'>"
        f"{escape(status)}</span> &nbsp; {run.get('duration_sec', 0)}s total &middot; {tokens} tokens</p>"
    )
    if run.get("failed_step"):
        body += (f"<p class='alert'><b>Failed at step: {escape(run['failed_step'])}</b><br>"
                 f"{escape(run.get('error') or '')}</p>")

    steps = "".join(
        f"<tr><td>{i}. {escape(s['name'])}</td><td class='{escape(s['status'])}'>{escape(s['status'])}</td>"
        f"<td>{s['duration_sec']}s</td></tr>"
        for i, s in enumerate(run.get("steps", []), 1)
    )
    body += f"<h2>Steps</h2><table><tr><th>Step</th><th>Status</th><th>Duration</th></tr>{steps}</table>"

    # Later sections only appear if their files/results exist.
    if (run_dir / "plan.json").exists():
        body += _plan_section(json.loads((run_dir / "plan.json").read_text(encoding="utf-8")))
    if (run_dir / "test_generated.py").exists():
        code = (run_dir / "test_generated.py").read_text(encoding="utf-8")
        body += f"<h2>Generated script</h2><pre>{escape(code)}</pre>"
    if run.get("executor"):
        body += _result_section(run["executor"], run_dir)

    path = run_dir / "report.html"
    path.write_text(
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        f"<title>Test report: {escape(status)}</title><style>{CSS}</style></head>"
        f"<body>{body}</body></html>",
        encoding="utf-8",
    )
    logger.info("Report written: %s", path)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Write report.html from a run folder's run.json.")
    parser.add_argument("--run-dir", required=True, help="Run folder with run.json")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    run_dir = Path(args.run_dir)
    run = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    print(write_report(run, run_dir))


if __name__ == "__main__":
    main()
