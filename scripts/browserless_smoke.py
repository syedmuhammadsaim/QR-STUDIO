"""Run a QR-STUDIO page in a Browserless managed browser.

Minimal Playwright workflow: connect to Browserless with the Playwright
protocol endpoint and the token from ``BROWSERLESS_TOKEN``, load a page and
report its title. Defaults to a public page so the example runs without the
local server; pass the URL of the running app (for example
``http://127.0.0.1:5000/generator``) to smoke-test QR-STUDIO itself in the
hosted browser.

Usage:
    python scripts/browserless_smoke.py
    python scripts/browserless_smoke.py http://127.0.0.1:5000/generator
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from playwright.sync_api import sync_playwright  # noqa: E402

from config import Config  # noqa: E402

DEFAULT_TARGET = "https://www.example.com/"


def browserless_url(token: str, endpoint: str) -> str:
    """Return the Browserless Playwright websocket URL with the token attached."""
    separator = "&" if "?" in endpoint else "?"
    return f"{endpoint}{separator}{urlencode({'token': token})}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load a page in Browserless.")
    parser.add_argument(
        "url",
        nargs="?",
        default=DEFAULT_TARGET,
        help=f"page to load (default: {DEFAULT_TARGET})",
    )
    args = parser.parse_args(argv)

    token = Config.BROWSERLESS_TOKEN
    if not token:
        print(
            "BROWSERLESS_TOKEN is not set. Add it to .env (see .env.example).",
            file=sys.stderr,
        )
        return 2

    with sync_playwright() as playwright:
        browser = playwright.chromium.connect(
            browserless_url(token, Config.BROWSERLESS_ENDPOINT)
        )
        try:
            # The Playwright protocol endpoint has no default context.
            context = browser.new_context()
            page = context.new_page()
            response = page.goto(args.url, wait_until="domcontentloaded", timeout=60_000)
            status = response.status if response is not None else "no response"
            print(f"Browserless loaded {args.url} -> {status} ({page.title()!r})")
        finally:
            browser.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())