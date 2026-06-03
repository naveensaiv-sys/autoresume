#!/usr/bin/env python
"""One-time login to save LinkedIn/Indeed browser sessions for auto-apply."""

from __future__ import annotations

import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SESSIONS_DIR = PROJECT_ROOT / "browser_sessions"


def save_session(platform: str, login_url: str) -> None:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    output = SESSIONS_DIR / f"{platform}.json"

    print(f"\nOpening {platform} login in a visible browser...")
    print("Log in manually, then press Enter in this terminal to save the session.\n")

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1440, "height": 900})
        page = context.new_page()
        page.goto(login_url, wait_until="domcontentloaded")
        input("Press Enter after you are fully logged in...")
        context.storage_state(path=str(output))
        browser.close()

    print(f"Session saved to {output}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Save job board login sessions")
    parser.add_argument("--linkedin", action="store_true", help="Save LinkedIn session")
    parser.add_argument("--indeed", action="store_true", help="Save Indeed session")
    parser.add_argument("--all", action="store_true", help="Save both sessions")
    args = parser.parse_args()

    if args.all or args.linkedin:
        save_session("linkedin", "https://www.linkedin.com/login")
    if args.all or args.indeed:
        save_session("indeed", "https://secure.indeed.com/account/login")


if __name__ == "__main__":
    main()
