"""Tests for QR payload builders."""

from __future__ import annotations

import pytest

from app.services.payloads import PayloadError, build_payload, sanitize_payload_data


SAMPLES = {
    "url": {"url": "https://example.com/hello"},
    "text": {"text": "Hello QR-STUDIO"},
    "wifi": {"ssid": "Cafe", "encryption": "WPA", "password": "secret123"},
    "email": {"to": "hello@example.com", "subject": "Hi", "body": "Body text"},
    "phone": {"phone": "+1 555 010 2030"},
    "sms": {"phone": "+1 555 010 2030", "message": "Hello"},
    "whatsapp": {"phone": "+1 555 010 4455", "message": "Hi there"},
    "vcard": {"first_name": "Alex", "last_name": "Morgan", "email": "alex@example.com"},
    "location": {"latitude": "48.85837", "longitude": "2.29448", "label": "Eiffel Tower"},
}


def test_all_payloads_build():
    for qr_type, data in SAMPLES.items():
        payload = build_payload(qr_type, data)
        assert isinstance(payload, str) and payload


def test_url_adds_scheme():
    assert build_payload("url", {"url": "example.com"}) == "https://example.com"


def test_wifi_payload_format():
    payload = build_payload("wifi", {"ssid": "Cafe", "encryption": "WPA", "password": "secret123"})
    assert payload.startswith("WIFI:T:WPA;S:Cafe;P:secret123;")
    assert payload.endswith(";;")


def test_vcard_contains_name():
    payload = build_payload("vcard", {"first_name": "Alex", "last_name": "Morgan"})
    assert "BEGIN:VCARD" in payload
    assert "FN:Alex Morgan" in payload
    assert "END:VCARD" in payload


def test_location_payload():
    payload = build_payload("location", {"latitude": "10.5", "longitude": "-20.25", "label": "HQ"})
    assert payload.startswith("geo:10.5,-20.25")


def test_missing_required_raises():
    with pytest.raises(PayloadError):
        build_payload("url", {"url": ""})
    with pytest.raises(PayloadError):
        build_payload("wifi", {"ssid": "Cafe", "encryption": "WPA", "password": ""})
    with pytest.raises(PayloadError):
        build_payload("vcard", {"first_name": "", "last_name": ""})


def test_invalid_type_raises():
    with pytest.raises(PayloadError):
        build_payload("unknown", {})


def test_sanitize_keeps_fields():
    cleaned = sanitize_payload_data("url", {"url": "https://example.com", "junk": "x"})
    assert cleaned == {"url": "https://example.com"}


def test_phone_normalisation():
    payload = build_payload("phone", {"phone": "+1 (555) 010-2030"})
    assert payload == "tel:+1 (555) 010-2030"


def test_email_payload():
    payload = build_payload("email", {"to": "hello@example.com", "subject": "Hi", "body": "Body"})
    assert payload.startswith("mailto:hello@example.com?")
    assert "subject=Hi" in payload
    assert "body=Body" in payload
