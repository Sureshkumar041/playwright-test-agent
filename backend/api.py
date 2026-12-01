"""HTTP API for the frontend. Run from backend/:  python api.py  (settings in .env)

Credentials in POST /api/runs are passed straight to run_pipeline: never stored,
logged or returned.
"""

import json
import logging
import threading
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, SecretStr
import uvicorn

from agent import config, runs_store
from agent.steps import step_statuses
from main import run_pipeline

logger = logging.getLogger(__name__)

_run_lock = threading.Lock()  # only one run at a time
_current_run_id: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    runs_store.mark_interrupted()
    yield


app = FastAPI(title="Playwright test agent", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=[config.FRONTEND_ORIGIN], allow_methods=["*"], allow_headers=["*"]
)


class RunRequest(BaseModel):
    url: str
    scenario: str
    username: str | None = None
    password: SecretStr | None = None  # SecretStr: never shown in repr or logs
    target_url: str | None = None
    # before_test: log in first, then test the pages after login. in_test: test the login itself.
    login_mode: Literal["before_test", "in_test"] = "before_test"


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default 422 echoes the request body (which may hold the password).
    errors = [{"loc": e["loc"], "msg": e["msg"]} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


def _background_run(req: RunRequest, run_id: str, run_dir) -> None:
    """Run the pipeline in a thread and release the lock when it ends."""
    global _current_run_id
    try:
        run_pipeline(
            req.url, req.scenario,
            username=req.username,
            password=req.password.get_secret_value() if req.password else None,
            target_url=req.target_url, login_mode=req.login_mode, run_id=run_id, run_dir=run_dir,
        )
    except Exception:
        logger.exception("Run %s failed", run_id)
    finally:
        _current_run_id = None
        _run_lock.release()


@app.post("/api/runs", status_code=202)
def start_run(req: RunRequest) -> dict:
    """Start a run in the background and return its id immediately."""
    global _current_run_id
    if not _run_lock.acquire(blocking=False):
        raise HTTPException(409, f"A run is already in progress ({_current_run_id}). Try again when it finishes.")
    try:
        run_id, run_dir = runs_store.create_run()
        # Placeholder so GET /api/runs/{id} works before the thread saves the full record.
        runs_store.save_run(run_dir, {
            "run_id": run_id, "scenario": req.scenario, "url": req.url, "status": "running",
            "current_step": None, "started_at": datetime.now().isoformat(timespec="seconds"),
            "steps": [], "tokens": [],
        })
        _current_run_id = run_id
        threading.Thread(target=_background_run, args=(req, run_id, run_dir), daemon=True).start()
    except Exception:
        _current_run_id = None
        _run_lock.release()
        raise
    return {"run_id": run_id}


@app.get("/api/runs")
def list_runs() -> list[dict]:
    """Run summaries for the history page, newest first."""
    return runs_store.list_runs()


@app.get("/api/runs/{run_id}")
def get_run(run_id: str) -> dict:
    """Everything the results page needs: run.json + the plan + the script text."""
    run = runs_store.get_run(run_id)
    if run is None:
        raise HTTPException(404, "Run not found")
    plan_path = runs_store.get_file_path(run_id, "plan.json")
    script_path = runs_store.get_file_path(run_id, "test_generated.py")
    plan = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path else None
    script = script_path.read_text(encoding="utf-8") if script_path else None
    if "step_statuses" not in run and run.get("executor") and plan and script:
        # Older run.json without per-step results: compute them for the response only.
        computed = step_statuses(script, plan.get("steps", []), run["executor"])
        run["step_statuses"] = computed["steps"]
        run["final_check_failed"] = computed["final_check_failed"]
    return {**run, "plan": plan, "script": script}


@app.get("/api/runs/{run_id}/files/{path:path}")
def get_file(run_id: str, path: str) -> FileResponse:
    """Serve a file (video, screenshot, trace, report) from inside the run folder."""
    file_path = runs_store.get_file_path(run_id, path)
    if file_path is None:
        raise HTTPException(404, "File not found")
    return FileResponse(file_path)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "fake_ai": config.FAKE_AI}


if __name__ == "__main__":
    # With reload on, watch the app code only: runs write .py files under output/,
    # which must not restart the server mid-run (excludes need watchfiles).
    reload_options = {
        "reload_dirs": [str(config.BACKEND_DIR)],
        "reload_excludes": [str(config.OUTPUT_DIR), str(config.FAKE_RUN_DIR.parent),
                            str(config.BACKEND_DIR / "samples")],
    } if config.API_RELOAD else {}
    uvicorn.run("api:app", host=config.API_HOST, port=config.API_PORT,
                reload=config.API_RELOAD, **reload_options)
