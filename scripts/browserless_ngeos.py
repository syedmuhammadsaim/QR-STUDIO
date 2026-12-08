"""Use Browserless managed Chromium to open the official NGEOS site, screenshot and report title."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

TOKEN = os.environ.get("BROWSERLESS_TOKEN", "").strip()
ENDPOINT = os.environ.get(
    "BROWSERLESS_ENDPOINT", "wss://production-sfo.browserless.io/chromium/playwright"
).strip()

if not TOKEN:
    print("BROWSERLESS_TOKEN not provided", file=sys.stderr, flush=True)
    sys.exit(2)


def browserless_url() -> str:
    sep = "&" if "?" in ENDPOINT else "?"
    return f"{ENDPOINT}{sep}{urlencode({'token': TOKEN})}"


def main() -> int:
    out_dir = Path("screenshots")
    out_dir.mkdir(exist_ok=True)
    shot_path = out_dir / "ngeos_official.png"

    official = "https://ngeos.runasp.net/"

    with sync_playwright() as pw:
        browser = pw.chromium.connect(browserless_url(), timeout=30000)
        try:
            context = browser.new_context(
                viewport={"width": 1366, "height": 900},
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0.0.0 Safari/537.36"
                ),
            )
            page = context.new_page()
            page.set_default_timeout(30000)

            # Step 1: Open Google and attempt to search NGEOS (Google often blocks datacenter IPs)
            try:
                page.goto("https://www.google.com/", wait_until="domcontentloaded", timeout=20000)
                for sel in ["button:has-text('Accept all')", "button:has-text('I agree')", "#L2AGLb"]:
                    try:
                        page.locator(sel).first.click(timeout=1500)
                    except Exception:
                        pass
                q = page.locator("textarea[name='q'], input[name='q']")
                if q.count() > 0:
                    q.first.fill("NGEOS")
                    page.keyboard.press("Enter")
                    page.wait_for_load_state("domcontentloaded", timeout=20000)
                    page.wait_for_timeout(1500)
                print(f"Google search URL: {page.url}", flush=True)
                print(f"Google search title: {page.title()!r}", flush=True)
                blocked = "sorry" in page.url or "unusual traffic" in page.content().lower()
                print(f"Google blocked by CAPTCHA: {blocked}", flush=True)
                page.screenshot(path=str(out_dir / "google_search.png"))
            except Exception as e:
                print(f"Google search attempt error: {e}", flush=True)

            # Step 2: Open official NGEOS website
            page.goto(official, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(4000)
            title = page.title()
            print(f"OFFICIAL SITE URL: {page.url}", flush=True)
            print(f"OFFICIAL SITE TITLE: {title!r}", flush=True)

            # Step 3: Screenshot
            page.screenshot(path=str(shot_path), full_page=False)
            print(f"Screenshot saved: {shot_path}", flush=True)
        finally:
            browser.close()

    return 0


if __name__ == "__main__":
    main()
