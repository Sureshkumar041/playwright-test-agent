"""Step 0: open a page and capture its accessibility "map" (aria snapshot)."""

import argparse
import json
import logging
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from agent import config

logger = logging.getLogger(__name__)

NETWORKIDLE_TIMEOUT_MS = 5000


def read_page(url: str, use_auth: bool = False, state_path: Path | None = None) -> dict:
    """Load `url` in Chromium and return its title, final URL and aria snapshot.

    state_path (a saved session) takes precedence over use_auth / AUTH_STATE_PATH.
    """
    storage_state = None
    if state_path:
        storage_state = str(state_path)
    elif use_auth:
        if not config.AUTH_STATE_PATH.exists():
            raise FileNotFoundError(
                f"Auth state file not found: {config.AUTH_STATE_PATH}\n"
                "Create it by logging in manually (run from backend/):\n"
                f"  playwright codegen --save-storage=auth.json {url}"
            )
        storage_state = str(config.AUTH_STATE_PATH)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config.HEADLESS)
        try:
            context = browser.new_context(storage_state=storage_state)
            page = context.new_page()

            logger.info("Opening %s (auth=%s)", url, bool(storage_state))
            page.goto(url, wait_until="domcontentloaded")
            try:
                page.wait_for_load_state("networkidle", timeout=NETWORKIDLE_TIMEOUT_MS)
            except PlaywrightTimeoutError:
                logger.warning(
                    "networkidle not reached within %d ms; continuing",
                    NETWORKIDLE_TIMEOUT_MS,
                )

            snapshot = page.locator("body").aria_snapshot()
            truncated = len(snapshot) > config.SNAPSHOT_MAX_CHARS
            if truncated:
                logger.warning(
                    "Snapshot is %d chars; truncating to %d",
                    len(snapshot),
                    config.SNAPSHOT_MAX_CHARS,
                )
                snapshot = snapshot[: config.SNAPSHOT_MAX_CHARS]

            return {
                "url": page.url,
                "title": page.title(),
                "snapshot": snapshot,
                "truncated": truncated,
                "chars": len(snapshot),
            }
        finally:
            browser.close()


def save_result(result: dict) -> Path:
    """Write a result to output/snapshots/<timestamp>_<host>.json and return the path."""
    host = urlparse(result["url"]).hostname or "unknown"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = config.OUTPUT_DIR / "snapshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{timestamp}_{host}.json"
    path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture a page's aria snapshot.")
    parser.add_argument("--url", required=True, help="Page URL to read")
    parser.add_argument(
        "--auth", action="store_true", help="Use saved auth state (AUTH_STATE_PATH)"
    )
    parser.add_argument(
        "--save", action="store_true", help="Save result JSON to output/snapshots/"
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )

    result = read_page(args.url, use_auth=args.auth)
    print(f"Title:     {result['title']}")
    print(f"Final URL: {result['url']}")
    print(f"Chars:     {result['chars']}")
    print(f"Truncated: {result['truncated']}")
    print("-" * 60)
    print(result["snapshot"])

    if args.save:
        print("-" * 60)
        print(f"Saved: {save_result(result)}")


if __name__ == "__main__":
    main()
