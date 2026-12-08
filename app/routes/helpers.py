"""Shared request helpers for QR routes."""

from __future__ import annotations

from flask import current_app

from ..services.qr_generator import normalize_style
from ..utils.files import read_logo_bytes


def style_from_form(form) -> dict:
    """Read appearance settings out of a form mapping."""
    return normalize_style(
        {
            "foreground_color": form.get("foreground_color"),
            "background_color": form.get("background_color"),
            "size": form.get("size"),
            "border": form.get("border"),
            "error_correction": form.get("error_correction"),
            "module_style": form.get("module_style"),
            "eye_style": form.get("eye_style"),
            "eye_color": form.get("eye_color"),
            "logo_size": form.get("logo_size"),
            "logo_background": form.get("logo_background"),
        }
    )


def logo_bytes_for(qr) -> bytes | None:
    return read_logo_bytes(qr.logo_path, current_app.config["UPLOAD_FOLDER"])


def cookie_truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "on", "yes"}
