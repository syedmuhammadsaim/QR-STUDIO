"""Smoke-test a page through Browserless managed Chromium.

Usage:
    python scripts/browserless_smoke.py
    python scripts/browserless_smoke.py http://127.0.0.1:5000/generator

The token is read from the BROWSERLESS_TOKEN environment variable (see .env).
Optionally set BROWSERLESS_ENDPOINT to use another region; keep the
/chromium/playwright path.
"""

from __future__ import annotations

import os
import sys

DEFAULT_TARGET = "https://example.com"
DEFAULT_ENDPOINT = "wss://production-sfo.browserless.io/chromium/playwright"


def _endpoint() -> str:
    base = os.environ.get("BROWSERLESS_ENDPOINT", DEFAULT_ENDPOINT).strip()
    if not base:
        base = DEFAULT_ENDPOINT
    base = base.rstrip("/")
    if "playwright" not in base:
        base = base + "/chromium/playwright"
    token = os.environ.get("BROWSERLESS_TOKEN", "").strip()
    if token:
        separator = "&" if "?" in base else "?"
        base = f"{base}{separator}token={token}"
    return base


def main() -> int:
    target = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_TARGET

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "playwright is not installed. Run: pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 2

    endpoint = _endpoint()
    if "token=" not in endpoint:
        print(
            "BROWSERLESS_TOKEN is not set. Add it to .env (see .env.example).",
            file=sys.stderr,
        )
        return 2

    print(f"Connecting to Browserless: {endpoint.split('token=')[0]}token=***")
    print(f"Loading: {target}")

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.connect(endpoint)
            try:
                page = browser.new_page()
                response = page.goto(target, wait_until="domcontentloaded", timeout=30000)
                status = response.status if response is not None else "n/a"
                print(f"HTTP status: {status}")
                print(f"Page title: {page.title()!r}")
                print("Smoke test: OK")
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001 - report any connection/page failure
        print(f"Smoke test failed: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
