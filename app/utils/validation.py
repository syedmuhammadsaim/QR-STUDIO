"""Small shared validation helpers."""

from __future__ import annotations

import re
import secrets
import string

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
SLUG_ALPHABET = string.ascii_lowercase + string.digits


def is_valid_email(value: str | None) -> bool:
    return bool(value and EMAIL_RE.match(value.strip()))


def generate_slug(length: int = 8) -> str:
    """Short, URL-safe identifier for dynamic QR redirects."""
    return "".join(secrets.choice(SLUG_ALPHABET) for _ in range(length))


def clean_title(value: str | None, fallback: str = "Untitled QR", max_length: int = 120) -> str:
    title = (value or "").strip()
    title = re.sub(r"\s+", " ", title)
    if not title:
        title = fallback
    return title[:max_length]
