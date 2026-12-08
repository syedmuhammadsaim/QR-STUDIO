"""Shared pytest fixtures for QR-STUDIO."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app import create_app
from app.extensions import db
from app.models import QRCode, QRTemplate
from app.services.templates_seed import seed_templates


@pytest.fixture(scope="session")
def app():
    application = create_app("testing")
    with application.app_context():
        db.create_all()
        seed_templates()
    yield application
    with application.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def db_session(app):
    with app.app_context():
        seed_templates()
        yield db.session
        db.session.rollback()
        for table in reversed(db.metadata.sorted_tables):
            db.session.execute(table.delete())
        db.session.commit()


def make_png(width: int = 24, height: int = 24, color: str = "red") -> bytes:
    image = Image.new("RGB", (width, height), color)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _decode_qr(data: bytes) -> str | None:
    import zxingcpp

    image = Image.open(io.BytesIO(data))
    results = zxingcpp.read_barcodes(image)
    if not results:
        return None
    return results[0].text


@pytest.fixture()
def decode_qr():
    return _decode_qr
