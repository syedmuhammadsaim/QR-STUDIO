"""User-agent categorisation used for privacy-friendly scan analytics.

Only coarse buckets are derived and stored; raw user-agent strings and IP
addresses are never persisted.
"""

from __future__ import annotations

import re

BOT_RE = re.compile(r"(bot|crawler|spider|preview|headless|monitor)", re.IGNORECASE)


def device_category(user_agent: str | None) -> str:
    ua = (user_agent or "").lower()
    if not ua:
        return "unknown"
    if BOT_RE.search(ua):
        return "bot"
    if "ipad" in ua or "tablet" in ua or ("android" in ua and "mobile" not in ua):
        return "tablet"
    if "iphone" in ua or "ipod" in ua or "windows phone" in ua or "mobile" in ua:
        return "mobile"
    if "windows" in ua or "macintosh" in ua or "linux" in ua or "x11" in ua or "cros" in ua:
        return "desktop"
    return "unknown"


def browser_category(user_agent: str | None) -> str:
    ua = (user_agent or "").lower()
    if not ua:
        return "unknown"
    if "edg/" in ua or "edge/" in ua:
        return "edge"
    if "opr/" in ua or "opera" in ua:
        return "opera"
    if "samsungbrowser" in ua:
        return "samsung"
    if "firefox/" in ua or "fxios" in ua:
        return "firefox"
    if "chrome/" in ua or "crios" in ua:
        return "chrome"
    if "safari/" in ua:
        return "safari"
    if "curl" in ua or "wget" in ua:
        return "other"
    return "other"


def categorize(user_agent: str | None) -> tuple[str, str]:
    return device_category(user_agent), browser_category(user_agent)
