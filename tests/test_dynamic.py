"""Tests for dynamic QR codes."""

from __future__ import annotations

import json

import pytest

from app.models import QRCode, QRScan


def _save_dynamic(client, url="https://example.com/destination"):
    response = client.post(
        "/generator/save",
        data={
            "qr_type": "url",
            "url": url,
            "is_dynamic": "1",
            "title": "Dynamic test",
        },
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["ok"] is True
    assert body["is_dynamic"] is True
    return body


def test_dynamic_redirect_and_scan(client, db_session):
    saved = _save_dynamic(client)
    redirect_url = saved["redirect_url"]
    assert redirect_url.endswith("/r/" + redirect_url.rsplit("/", 1)[-1])

    response = client.get(redirect_url, follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/destination"

    qr = QRCode.query.filter_by(slug=redirect_url.rsplit("/", 1)[-1]).first()
    assert qr is not None
    assert QRScan.query.filter_by(qr_code_id=qr.id).count() == 1


def test_destination_update_changes_redirect(client, db_session):
    saved = _save_dynamic(client)
    qr_id = saved["id"]
    response = client.post(
        f"/qr-codes/{qr_id}/edit",
        data={
            "title": "Dynamic test",
            "destination_url": "https://example.com/updated",
            "is_active": "1",
            "foreground_color": "#111827",
            "background_color": "#FFFFFF",
            "size": "640",
            "border": "4",
            "error_correction": "M",
            "module_style": "square",
            "eye_style": "square",
            "eye_color": "#111827",
            "logo_size": "18",
            "logo_background": "#FFFFFF",
        },
    )
    assert response.status_code == 302

    qr = QRCode.query.get(qr_id)
    assert qr.destination_url == "https://example.com/updated"
    response = client.get(f"/r/{qr.slug}", follow_redirects=False)
    assert response.status_code == 302
    assert response.headers["Location"] == "https://example.com/updated"


def test_inactive_returns_410(client, db_session):
    saved = _save_dynamic(client)
    qr_id = saved["id"]
    qr = QRCode.query.get(qr_id)
    qr.is_active = False
    db_session.commit()

    response = client.get(f"/r/{qr.slug}", follow_redirects=False)
    assert response.status_code == 410


def test_unknown_slug_404(client):
    response = client.get("/r/doesnotexist", follow_redirects=False)
    assert response.status_code == 404


def test_invalid_destination_rejected(client, db_session):
    saved = _save_dynamic(client)
    qr_id = saved["id"]
    response = client.post(
        f"/qr-codes/{qr_id}/edit",
        data={
            "title": "Dynamic test",
            "destination_url": "javascript:alert(1)",
            "is_active": "1",
            "foreground_color": "#111827",
            "background_color": "#FFFFFF",
            "size": "640",
            "border": "4",
            "error_correction": "M",
            "module_style": "square",
            "eye_style": "square",
            "eye_color": "#111827",
            "logo_size": "18",
            "logo_background": "#FFFFFF",
        },
    )
    assert response.status_code in {200, 400}
    qr = QRCode.query.get(qr_id)
    assert qr.destination_url == "https://example.com/destination"
