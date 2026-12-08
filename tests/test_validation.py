"""Tests for validation and upload handling."""

from __future__ import annotations

import io

import pytest
from PIL import Image

from app.utils.files import UploadError, read_and_validate_image
from app.utils.validation import is_valid_email, generate_slug, clean_title
from app.services.payloads import PayloadError, build_payload, normalize_url


def test_email_validation():
    assert is_valid_email("hello@example.com")
    assert not is_valid_email("not-an-email")
    assert not is_valid_email("")


def test_slug_generation():
    slug = generate_slug(8)
    assert len(slug) == 8
    assert slug.isalnum() and slug.islower()


def test_clean_title():
    assert clean_title("   Multiple   spaces   ") == "Multiple spaces"
    assert clean_title("") == "Untitled QR"
    assert len(clean_title("x" * 200)) == 120


def test_url_normalisation():
    assert normalize_url("example.com") == "https://example.com"
    with pytest.raises(PayloadError):
        normalize_url("javascript:alert(1)")
    with pytest.raises(PayloadError):
        normalize_url("")


def test_upload_rejects_oversize():
    data = b"x" * (1024 * 1024 + 10)
    file = io.BytesIO(data)
    # Make it look like a PNG header to get past format detection? Size check happens first.
    class Fake:
        def __init__(self, payload):
            self.filename = "big.png"
            self._payload = payload
            self._pos = 0

        def read(self, size=-1):
            if size == -1:
                chunk = self._payload[self._pos:]
                self._pos = len(self._payload)
                return chunk
            chunk = self._payload[self._pos:self._pos + size]
            self._pos += len(chunk)
            return chunk

    fake = Fake(data)
    with pytest.raises(UploadError):
        read_and_validate_image(fake, 1024 * 1024, 4000)


def test_upload_rejects_bad_extension():
    # A text file masquerading as PNG.
    buffer = io.BytesIO(b"hello world")
    class Fake:
        filename = "fake.png"
        def read(self, size=-1):
            return buffer.read(size) if size != -1 else buffer.read()
    fake = Fake()
    # read() without size returns all; our validator calls read(max+1)
    fake.read = lambda size=-1: buffer.getvalue()[:size] if size != -1 else buffer.getvalue()
    with pytest.raises(UploadError):
        read_and_validate_image(fake, 1024 * 1024, 4000)


def test_upload_accepts_valid_png():
    image = Image.new("RGB", (32, 32), "blue")
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    payload = buf.getvalue()

    class Fake:
        filename = "logo.png"
        def __init__(self, data):
            self._data = data
            self._pos = 0
        def read(self, size=-1):
            if size == -1:
                chunk = self._data[self._pos:]
                self._pos = len(self._data)
                return chunk
            chunk = self._data[self._pos:self._pos + size]
            self._pos += len(chunk)
            return chunk

    fake = Fake(payload)
    data, ext = read_and_validate_image(fake, 1024 * 1024, 4000)
    assert ext == "png"
    assert data == payload
