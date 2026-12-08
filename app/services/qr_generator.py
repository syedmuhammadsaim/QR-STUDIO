"""QR rendering engine: styled raster and vector output with optional logo."""

from __future__ import annotations

import base64
import io
import math
import re

import qrcode
from PIL import Image, ImageDraw
from qrcode.constants import (
    ERROR_CORRECT_H,
    ERROR_CORRECT_L,
    ERROR_CORRECT_M,
    ERROR_CORRECT_Q,
)
from qrcode.exceptions import DataOverflowError

from .payloads import PayloadError

ECC_LEVELS = {
    "L": ERROR_CORRECT_L,
    "M": ERROR_CORRECT_M,
    "Q": ERROR_CORRECT_Q,
    "H": ERROR_CORRECT_H,
}

HEX_RE = re.compile(r"^#?([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

DEFAULT_STYLE = {
    "foreground_color": "#111827",
    "background_color": "#FFFFFF",
    "size": 640,
    "border": 4,
    "error_correction": "M",
    "module_style": "square",
    "eye_style": "square",
    "eye_color": "#111827",
    "logo_size": 18,
    "logo_background": "#FFFFFF",
}

MODULE_STYLES = {"square", "rounded", "dots"}
EYE_STYLES = {"square", "rounded", "dots"}


def normalize_color(value, fallback: str = "#000000") -> str:
    """Return an upper-case #RRGGBB colour or the fallback."""
    if not isinstance(value, str):
        return fallback
    match = HEX_RE.match(value.strip())
    if not match:
        return fallback
    digits = match.group(1)
    if len(digits) == 3:
        digits = "".join(ch * 2 for ch in digits)
    return "#" + digits.upper()


def _clamp_int(value, minimum: int, maximum: int, fallback: int) -> int:
    try:
        number = int(float(value))
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, number))


def normalize_style(raw: dict | None = None) -> dict:
    """Validate and normalise appearance settings."""
    raw = raw or {}
    style = dict(DEFAULT_STYLE)

    if raw.get("foreground_color"):
        style["foreground_color"] = normalize_color(raw["foreground_color"], DEFAULT_STYLE["foreground_color"])
    if raw.get("background_color"):
        style["background_color"] = normalize_color(raw["background_color"], DEFAULT_STYLE["background_color"])
    if raw.get("eye_color"):
        style["eye_color"] = normalize_color(raw["eye_color"], style["foreground_color"])
    style["size"] = _clamp_int(raw.get("size"), 128, 2000, DEFAULT_STYLE["size"])
    style["border"] = _clamp_int(raw.get("border"), 0, 12, DEFAULT_STYLE["border"])
    style["logo_size"] = _clamp_int(raw.get("logo_size"), 5, 35, DEFAULT_STYLE["logo_size"])

    ecc = str(raw.get("error_correction", "M")).upper()
    style["error_correction"] = ecc if ecc in ECC_LEVELS else "M"

    module_style = str(raw.get("module_style", "square")).lower()
    style["module_style"] = module_style if module_style in MODULE_STYLES else "square"

    eye_style = str(raw.get("eye_style", "square")).lower()
    style["eye_style"] = eye_style if eye_style in EYE_STYLES else "square"

    logo_background = raw.get("logo_background")
    if isinstance(logo_background, str) and logo_background.strip().lower() == "transparent":
        style["logo_background"] = "transparent"
    elif logo_background:
        style["logo_background"] = normalize_color(logo_background, "#FFFFFF")

    return style


def build_matrix(payload: str, error_correction: str = "M") -> list[list[bool]]:
    """Return the raw QR module matrix without the quiet zone."""
    if not payload:
        raise PayloadError("Nothing to encode.")
    try:
        qr = qrcode.QRCode(
            error_correction=ECC_LEVELS.get(str(error_correction).upper(), ERROR_CORRECT_M),
            box_size=1,
            border=0,
        )
        qr.add_data(payload)
        qr.make(fit=True)
    except DataOverflowError:
        raise PayloadError("This content is too long to fit in a QR code. Shorten it and try again.") from None
    return qr.get_matrix()


def _eye_origins(module_count: int) -> list[tuple[int, int]]:
    return [(0, 0), (module_count - 7, 0), (0, module_count - 7)]


def _eye_cells(module_count: int) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    for ox, oy in _eye_origins(module_count):
        for y in range(oy, oy + 7):
            for x in range(ox, ox + 7):
                cells.add((x, y))
    return cells


def _draw_module(draw: ImageDraw.ImageDraw, module_style: str, x: float, y: float,
                 scale: float, color: str) -> None:
    if module_style == "dots":
        inset = scale * 0.06
        draw.ellipse([x + inset, y + inset, x + scale - inset, y + scale - inset], fill=color)
    elif module_style == "rounded":
        inset = scale * 0.04
        draw.rounded_rectangle(
            [x + inset, y + inset, x + scale - inset, y + scale - inset],
            radius=scale * 0.3,
            fill=color,
        )
    else:
        draw.rectangle([x, y, x + scale - 1, y + scale - 1], fill=color)


def _draw_eye(draw: ImageDraw.ImageDraw, x0: float, y0: float, scale: float,
              color: str, eye_style: str) -> None:
    span = 7 * scale
    if eye_style == "dots":
        draw.ellipse([x0, y0, x0 + span - 1, y0 + span - 1], outline=color, width=max(1, int(scale)))
        draw.ellipse(
            [x0 + 2 * scale, y0 + 2 * scale, x0 + 5 * scale - 1, y0 + 5 * scale - 1],
            fill=color,
        )
    elif eye_style == "rounded":
        draw.rounded_rectangle(
            [x0, y0, x0 + span - 1, y0 + span - 1],
            radius=span * 0.3,
            outline=color,
            width=max(1, int(scale)),
        )
        draw.rounded_rectangle(
            [x0 + 2 * scale, y0 + 2 * scale, x0 + 5 * scale - 1, y0 + 5 * scale - 1],
            radius=scale * 1.0,
            fill=color,
        )
    else:
        draw.rectangle([x0, y0, x0 + span - 1, y0 + span - 1], outline=color, width=max(1, int(scale)))
        draw.rectangle(
            [x0 + 2 * scale, y0 + 2 * scale, x0 + 5 * scale - 1, y0 + 5 * scale - 1],
            fill=color,
        )


def _center_square(image: Image.Image) -> Image.Image:
    width, height = image.size
    side = min(width, height)
    left = (width - side) // 2
    top = (height - side) // 2
    return image.crop((left, top, left + side, top + side))


def _logo_tile(logo_bytes: bytes, side: int, background: str) -> Image.Image | None:
    try:
        source = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
    except Exception:  # noqa: BLE001 - invalid logo is ignored rather than breaking downloads
        return None
    source = _center_square(source)
    tile = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)
    if background != "transparent":
        draw.rounded_rectangle([0, 0, side - 1, side - 1], radius=side * 0.16, fill=background)
    pad = max(2, round(side * 0.09))
    inner = max(4, side - 2 * pad)
    logo = source.resize((inner, inner), Image.LANCZOS)
    watermark = Image.new("RGBA", logo.size, (0, 0, 0, 0))
    watermark.alpha_composite(logo)
    tile.alpha_composite(watermark, (pad, pad))
    return tile


def render_png(payload: str, style: dict | None = None, logo_bytes: bytes | None = None) -> Image.Image:
    """Render a QR code to a Pillow image."""
    options = normalize_style(style)
    modules = build_matrix(payload, options["error_correction"])
    module_count = len(modules)
    quiet = options["border"]
    total = module_count + 2 * quiet
    scale = max(6, math.ceil(options["size"] / total))
    pixels = total * scale

    image = Image.new("RGB", (pixels, pixels), options["background_color"])
    draw = ImageDraw.Draw(image)
    eyes = _eye_cells(module_count)
    fg = options["foreground_color"]
    eye_color = options["eye_color"]

    for y, row in enumerate(modules):
        for x, value in enumerate(row):
            if not value or (x, y) in eyes:
                continue
            _draw_module(
                draw,
                options["module_style"],
                (x + quiet) * scale,
                (y + quiet) * scale,
                scale,
                fg,
            )

    for ox, oy in _eye_origins(module_count):
        _draw_eye(
            draw,
            (ox + quiet) * scale,
            (oy + quiet) * scale,
            scale,
            eye_color,
            options["eye_style"],
        )

    if logo_bytes:
        logo_side = max(8, round(pixels * options["logo_size"] / 100))
        tile = _logo_tile(logo_bytes, logo_side, options["logo_background"])
        if tile is not None:
            image.paste(tile, ((pixels - logo_side) // 2, (pixels - logo_side) // 2), tile)

    if pixels != options["size"]:
        image = image.resize((options["size"], options["size"]), Image.LANCZOS)
    return image


def render_png_bytes(payload: str, style: dict | None = None, logo_bytes: bytes | None = None) -> bytes:
    image = render_png(payload, style, logo_bytes)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def render_jpg_bytes(payload: str, style: dict | None = None, logo_bytes: bytes | None = None) -> bytes:
    options = normalize_style(style)
    image = render_png(payload, options, logo_bytes).convert("RGB")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=95, subsampling=0)
    return buffer.getvalue()


def _fmt(value: float) -> str:
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return text or "0"


def render_svg(payload: str, style: dict | None = None, logo_bytes: bytes | None = None) -> str:
    """Render a resolution-independent SVG QR code."""
    options = normalize_style(style)
    modules = build_matrix(payload, options["error_correction"])
    module_count = len(modules)
    quiet = options["border"]
    total = module_count + 2 * quiet
    fg = options["foreground_color"]
    eye_color = options["eye_color"]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{options["size"]}" '
        f'height="{options["size"]}" viewBox="0 0 {total} {total}" '
        'shape-rendering="geometricPrecision" role="img" aria-label="QR code">',
        f'<rect width="{total}" height="{total}" fill="{options["background_color"]}"/>',
    ]

    eyes = _eye_cells(module_count)
    parts.append(f'<g fill="{fg}">')
    if options["module_style"] == "dots":
        for y, row in enumerate(modules):
            for x, value in enumerate(row):
                if value and (x, y) not in eyes:
                    parts.append(
                        f'<circle cx="{_fmt(x + quiet + 0.5)}" cy="{_fmt(y + quiet + 0.5)}" r="0.45"/>'
                    )
    elif options["module_style"] == "rounded":
        for y, row in enumerate(modules):
            for x, value in enumerate(row):
                if value and (x, y) not in eyes:
                    parts.append(
                        f'<rect x="{_fmt(x + quiet + 0.04)}" y="{_fmt(y + quiet + 0.04)}" '
                        f'width="0.92" height="0.92" rx="0.3"/>'
                    )
    else:
        for y, row in enumerate(modules):
            for x, value in enumerate(row):
                if value and (x, y) not in eyes:
                    parts.append(f'<rect x="{x + quiet}" y="{y + quiet}" width="1" height="1"/>')
    parts.append("</g>")

    parts.append(f'<g fill="{eye_color}" stroke="{eye_color}">')
    for ox, oy in _eye_origins(module_count):
        x0 = ox + quiet
        y0 = oy + quiet
        if options["eye_style"] == "dots":
            parts.append(
                f'<circle cx="{_fmt(x0 + 3.5)}" cy="{_fmt(y0 + 3.5)}" r="3" fill="none" stroke-width="1"/>'
            )
            parts.append(f'<circle cx="{_fmt(x0 + 3.5)}" cy="{_fmt(y0 + 3.5)}" r="1.5" stroke="none"/>')
        elif options["eye_style"] == "rounded":
            parts.append(
                f'<rect x="{x0}" y="{y0}" width="7" height="7" rx="1.6" fill="none" stroke-width="1"/>'
            )
            parts.append(f'<rect x="{x0 + 2}" y="{y0 + 2}" width="3" height="3" rx="0.9" stroke="none"/>')
        else:
            parts.append(
                f'<path d="M{x0} {y0}h7v7h-7z M{x0 + 1} {y0 + 1}v5h5v-5z" fill-rule="evenodd" stroke="none"/>'
            )
            parts.append(f'<rect x="{x0 + 2}" y="{y0 + 2}" width="3" height="3" stroke="none"/>')
    parts.append("</g>")

    if logo_bytes:
        logo_side = round(total * options["logo_size"] / 100)
        tile = _logo_tile(logo_bytes, max(8, logo_side * 8), options["logo_background"])
        if tile is not None:
            buffer = io.BytesIO()
            tile.save(buffer, format="PNG")
            encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
            offset = (total - logo_side) / 2
            parts.append(
                f'<image x="{_fmt(offset)}" y="{_fmt(offset)}" width="{logo_side}" '
                f'height="{logo_side}" href="data:image/png;base64,{encoded}" '
                'xmlns:xlink="http://www.w3.org/1999/xlink"/>'
            )

    parts.append("</svg>")
    return "".join(parts)


def render_svg_bytes(payload: str, style: dict | None = None, logo_bytes: bytes | None = None) -> bytes:
    return render_svg(payload, style, logo_bytes).encode("utf-8")


CONTENT_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "svg": "image/svg+xml",
}


def render(payload: str, fmt: str, style: dict | None = None, logo_bytes: bytes | None = None) -> bytes:
    """Render in the requested format. Raises ValueError for unsupported formats."""
    normalized = (fmt or "png").lower()
    if normalized == "png":
        return render_png_bytes(payload, style, logo_bytes)
    if normalized in {"jpg", "jpeg"}:
        return render_jpg_bytes(payload, style, logo_bytes)
    if normalized == "svg":
        return render_svg_bytes(payload, style, logo_bytes)
    raise ValueError("Unsupported format. Choose PNG, SVG or JPG.")
