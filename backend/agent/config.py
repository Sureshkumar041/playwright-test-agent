"""Settings loaded from backend/.env (works regardless of the current directory)."""

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BACKEND_DIR / "output"

load_dotenv(BACKEND_DIR / ".env")


def _bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _path(name: str, default: str) -> Path:
    path = Path(os.getenv(name) or default)
    return path if path.is_absolute() else BACKEND_DIR / path


ANTHROPIC_API_KEY: str | None = os.getenv("ANTHROPIC_API_KEY") or None
ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL") or "claude-opus-4-8"

APP_URL: str | None = os.getenv("APP_URL") or None
APP_USERNAME: str | None = os.getenv("APP_USERNAME") or None
APP_PASSWORD: str | None = os.getenv("APP_PASSWORD") or None

AUTH_STATE_PATH: Path = _path("AUTH_STATE_PATH", "auth.json")
HEADLESS: bool = _bool("HEADLESS", True)
SNAPSHOT_MAX_CHARS: int = int(os.getenv("SNAPSHOT_MAX_CHARS") or 15000)

# Fake AI mode: Plan and Develop load fixtures/fake_run/ instead of calling Claude.
FAKE_AI: bool = _bool("FAKE_AI", False)
FAKE_RUN_DIR = BACKEND_DIR / "fixtures" / "fake_run"

# API server (python api.py) and the frontend allowed by CORS.
API_HOST: str = os.getenv("API_HOST") or "127.0.0.1"
API_PORT: int = int(os.getenv("API_PORT") or 8100)
API_RELOAD: bool = _bool("API_RELOAD", False)
FRONTEND_ORIGIN: str = os.getenv("FRONTEND_ORIGIN") or "http://localhost:3000"
