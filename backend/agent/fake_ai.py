"""FAKE_AI mode: stand-ins for the Plan and Develop steps that load fixtures
from fixtures/fake_run/ instead of calling Claude (for free testing)."""

import json
import time
from pathlib import Path

from agent import config, runs_store

FAKE_DELAY_SEC = 2  # imitate the time of a real Claude call


def fake_plan() -> dict:
    """Return the fixture plan after a short pause (no Claude call)."""
    time.sleep(FAKE_DELAY_SEC)
    return json.loads((config.FAKE_RUN_DIR / "plan.json").read_text(encoding="utf-8"))


def fake_script(run_dir: Path) -> Path:
    """Copy the fixture script into the run folder after a short pause."""
    time.sleep(FAKE_DELAY_SEC)
    code = (config.FAKE_RUN_DIR / "test_generated.py").read_text(encoding="utf-8")
    return runs_store.save_file(run_dir, "test_generated.py", code)
