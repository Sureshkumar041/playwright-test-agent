"""Run storage: one folder per run under output/runs/, with run.json as the record.

This is the only module that knows how runs are stored, so a database can
replace it later without touching main.py or api.py.
"""

import json
import logging
import os
import re
from datetime import datetime
from pathlib import Path

from agent import config

logger = logging.getLogger(__name__)

RUNS_DIR = config.OUTPUT_DIR / "runs"
RUN_ID_RE = re.compile(r"[\w-]+")  # folder names only: no slashes, no dots


def _run_dir(run_id: str) -> Path | None:
    """Return the folder for run_id, or None if the id is invalid or unknown."""
    if not RUN_ID_RE.fullmatch(run_id):
        return None
    path = RUNS_DIR / run_id
    return path if path.is_dir() else None


def create_run() -> tuple[str, Path]:
    """Create a new, empty run folder named after the current time."""
    base = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_id, n = base, 1
    while (RUNS_DIR / run_id).exists():  # two runs in the same second
        n += 1
        run_id = f"{base}_{n}"
    path = RUNS_DIR / run_id
    path.mkdir(parents=True)
    return run_id, path


def save_file(run_dir: Path, name: str, content: str | dict) -> Path:
    """Write a text or JSON file into a run folder."""
    if isinstance(content, dict):
        content = json.dumps(content, indent=2, ensure_ascii=False)
    path = Path(run_dir) / name
    path.write_text(content, encoding="utf-8")
    return path


def save_run(run_dir: Path, run: dict) -> None:
    """Write run.json atomically (temp file + rename), so readers never see half a file."""
    tmp = save_file(run_dir, "run.json.tmp", run)
    os.replace(tmp, Path(run_dir) / "run.json")


def get_run(run_id: str) -> dict | None:
    """Return the run.json content of a run, or None."""
    path = get_file_path(run_id, "run.json")
    return json.loads(path.read_text(encoding="utf-8")) if path else None


def list_runs(limit: int = 50) -> list[dict]:
    """Return short summaries of the newest runs first."""
    summaries = []
    for path in RUNS_DIR.glob("*/run.json"):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        summaries.append({
            "run_id": path.parent.name,
            "scenario": run.get("scenario"),
            "url": run.get("url"),
            "status": run.get("status"),
            "fake_ai": run.get("fake_ai", False),
            "started_at": run.get("started_at"),
            "duration_sec": run.get("duration_sec"),
            "total_tokens": sum(t["input_tokens"] + t["output_tokens"] for t in run.get("tokens", [])),
        })
    summaries.sort(key=lambda s: (s["started_at"] or "", s["run_id"]), reverse=True)
    return summaries[:limit]


def get_file_path(run_id: str, rel_path: str) -> Path | None:
    """Return an existing file inside the run folder, or None (never outside it)."""
    run_dir = _run_dir(run_id)
    if not run_dir or not rel_path or Path(rel_path).is_absolute() or ".." in Path(rel_path).parts:
        return None
    path = (run_dir / rel_path).resolve()
    if not path.is_relative_to(run_dir.resolve()) or not path.is_file():
        return None
    return path


def mark_interrupted() -> None:
    """Mark runs left "running" (e.g. by a server restart) as errors."""
    for path in RUNS_DIR.glob("*/run.json"):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if run.get("status") == "running":
            run.update(status="error", current_step=None, error="Interrupted (server restarted)")
            save_run(path.parent, run)
            logger.warning("Marked run %s as interrupted", path.parent.name)
