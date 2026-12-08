"""Tests for database models and relationships."""

from __future__ import annotations

from app.models import QRCode, QRTemplate, QRScan
from app.extensions import db


def test_qr_code_roundtrip(db_session):
    qr = QRCode(title="Test", qr_type="url", payload="https://example.com")
    db_session.add(qr)
    db_session.commit()
    assert qr.id is not None
    assert QRCode.query.count() == 1
    fetched = QRCode.query.get(qr.id)
    assert fetched.title == "Test"
    assert fetched.type_label == "URL"


def test_cascade_delete_scans(db_session):
    qr = QRCode(title="Dynamic", qr_type="url", payload="https://example.com", is_dynamic=True, slug="abc12345")
    db_session.add(qr)
    db_session.commit()
    scan = QRScan(qr_code_id=qr.id, device_category="mobile", browser_category="chrome")
    db_session.add(scan)
    db_session.commit()
    assert QRScan.query.count() == 1

    db_session.delete(qr)
    db_session.commit()
    assert QRCode.query.count() == 0
    assert QRScan.query.count() == 0


def test_template_seed(db_session):
    templates = QRTemplate.query.all()
    assert len(templates) == 7
    assert any(t.slug == "wifi-access" for t in templates)


def test_qr_style_property(db_session):
    qr = QRCode(title="Styled", qr_type="text", payload="hi", foreground_color="#FF0000", size=300)
    db_session.add(qr)
    db_session.commit()
    assert qr.style["foreground_color"] == "#FF0000"
    assert qr.style["size"] == 300
