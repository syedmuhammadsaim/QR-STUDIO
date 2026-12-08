"""Tests for QR rendering, customisation and exports."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app.services.payloads import build_payload
from app.services.qr_generator import render, render_png_bytes, normalize_style, DEFAULT_STYLE


PAYLOADS = {
    "url": {"url": "https://example.com/qr-studio"},
    "text": {"text": "Hello from QR-STUDIO"},
    "wifi": {"ssid": "Cafe", "encryption": "WPA", "password": "secret123"},
    "email": {"to": "hello@example.com", "subject": "Hi", "body": "Body"},
    "phone": {"phone": "+15550102030"},
    "sms": {"phone": "+15550102030", "message": "Hello"},
    "whatsapp": {"phone": "+15550104455", "message": "Hi"},
    "vcard": {"first_name": "Alex", "last_name": "Morgan", "phone": "+15550102030"},
    "location": {"latitude": "48.85837", "longitude": "2.29448"},
}


@pytest.mark.parametrize("qr_type", list(PAYLOADS))
def test_each_type_renders_scannable_png(qr_type, decode_qr):
    payload = build_payload(qr_type, PAYLOADS[qr_type])
    png = render_png_bytes(payload, {"size": 320, "error_correction": "M"})
    assert decode_qr(png) == payload


def test_custom_colours_and_rounded_modules_decode(decode_qr):
    payload = build_payload("url", {"url": "https://example.com/styled"})
    style = {
        "foreground_color": "#111827",
        "background_color": "#FFFFFF",
        "size": 480,
        "border": 5,
        "error_correction": "H",
        "module_style": "rounded",
        "eye_style": "rounded",
        "eye_color": "#047857",
    }
    png = render_png_bytes(payload, style)
    assert decode_qr(png) == payload


def test_dots_decode(decode_qr):
    payload = build_payload("url", {"url": "https://example.com/dots"})
    png = render_png_bytes(payload, {"module_style": "dots", "eye_style": "dots", "size": 400})
    assert decode_qr(png) == payload


def test_logo_decode(decode_qr):
    from tests.conftest import make_png

    payload = build_payload("url", {"url": "https://example.com/logo"})
    logo = make_png(64, 64, "blue")
    png = render_png_bytes(payload, {"size": 512, "error_correction": "H", "logo_size": 20}, logo)
    assert decode_qr(png) == payload


def test_normalize_clamps():
    style = normalize_style({"size": 10, "border": 99, "error_correction": "Z", "module_style": "zigzag"})
    assert style["size"] == 128
    assert style["border"] == 12
    assert style["error_correction"] == "M"
    assert style["module_style"] == "square"


def test_render_formats():
    payload = build_payload("url", {"url": "https://example.com/formats"})
    png = render(payload, "png")
    jpg = render(payload, "jpg")
    svg = render(payload, "svg")
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert jpg[:3] == b"\xff\xd8\xff"
    assert svg.startswith(b"<svg")
    assert b"</svg>" in svg


def test_render_invalid_format():
    with pytest.raises(ValueError):
        render("hello", "tiff")


def test_svg_is_valid_xml():
    import xml.etree.ElementTree as ET

    payload = build_payload("url", {"url": "https://example.com/xml"})
    svg = render(payload, "svg").decode("utf-8")
    root = ET.fromstring(svg)
    assert root.tag.endswith("svg")
