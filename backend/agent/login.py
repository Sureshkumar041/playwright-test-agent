"""Log in automatically with a username + password and save the session state.

Never log, print or return the username or password.
"""

import argparse
import logging
import re
import time
from pathlib import Path

from playwright.sync_api import Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from agent import config

logger = logging.getLogger(__name__)

USER_RE = re.compile(r"e-?mail|user ?name|user ?id|login", re.I)
PASSWORD_RE = re.compile(r"password", re.I)
BUTTON_RE = re.compile(r"log ?in|sign ?in|submit", re.I)
LOGIN_TIMEOUT_SEC = 15
FAILED_MSG = "Auto-login failed: still on the login page (wrong credentials, OTP or captcha?)"


def _first_visible(candidates: list[Locator]) -> Locator | None:
    """Return the first candidate that matches a visible element."""
    for loc in candidates:
        if loc.count() and loc.first.is_visible():
            return loc.first
    return None


def _logged_in(page: Page, start_url: str) -> bool:
    """Wait until the URL changes or the password field stays hidden (~1s)."""
    hidden_checks = 0
    deadline = time.monotonic() + LOGIN_TIMEOUT_SEC
    while time.monotonic() < deadline:
        if page.url != start_url:
            return True
        # Require two hidden checks in a row so a page reload is not taken as success.
        hidden = page.locator("input[type=password]:visible").count() == 0
        hidden_checks = hidden_checks + 1 if hidden else 0
        if hidden_checks >= 2:
            return True
        page.wait_for_timeout(500)
    return False


def auto_login(login_url: str, username: str, password: str, state_path: Path) -> dict:
    """Fill the login form at `login_url`, submit it and save the session to state_path."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config.HEADLESS)
        try:
            page = browser.new_context().new_page()
            logger.info("Opening login page %s", login_url)
            page.goto(login_url, wait_until="domcontentloaded")
            try:  # single-page apps may render the form after the first load
                page.locator("input[type=password]").first.wait_for(state="visible", timeout=15000)
            except PlaywrightTimeoutError:
                pass

            user_field = _first_visible([
                page.get_by_label(USER_RE).and_(page.locator("input:not([type=password])")),
                page.get_by_placeholder(USER_RE),
                page.locator("input[type=email]"),
                page.locator("input[type=text]:visible"),
            ])
            pass_field = _first_visible([
                page.get_by_label(PASSWORD_RE).and_(page.locator("input")),
                page.locator("input[type=password]"),
            ])
            if not user_field or not pass_field:
                msg = "Auto-login failed: username or password field not found"
                return {"success": False, "landed_url": page.url, "message": msg}

            user_field.fill(username)
            pass_field.fill(password)
            start_url = page.url
            button = _first_visible([page.get_by_role("button", name=BUTTON_RE)])
            if button:
                button.click()
            else:
                pass_field.press("Enter")

            if not _logged_in(page, start_url):
                return {"success": False, "landed_url": page.url, "message": FAILED_MSG}
            try:
                page.wait_for_load_state("networkidle", timeout=5000)
            except PlaywrightTimeoutError:
                pass

            state_path.parent.mkdir(parents=True, exist_ok=True)
            page.context.storage_state(path=state_path)
            logger.info("Logged in, landed on %s", page.url)
            return {"success": True, "landed_url": page.url, "message": "Logged in"}
        finally:
            browser.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Test auto-login (uses APP_USERNAME / APP_PASSWORD).")
    parser.add_argument("--url", required=True, help="Login page URL")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    if not config.APP_USERNAME or not config.APP_PASSWORD:
        raise SystemExit("Set APP_USERNAME and APP_PASSWORD (environment or backend/.env).")

    state_path = config.OUTPUT_DIR / "login_test_state.json"
    r = auto_login(args.url, config.APP_USERNAME, config.APP_PASSWORD, state_path)
    print(f"Success:    {r['success']}")
    print(f"Landed URL: {r['landed_url']}")
    print(f"Message:    {r['message']}")
    state_path.unlink(missing_ok=True)  # contains session cookies; only a test


if __name__ == "__main__":
    main()
