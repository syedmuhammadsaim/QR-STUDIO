"""Secure upload handling for QR centre logos."""

from __future__ import annotations

import io
import os
import uuid

from PIL import Image, UnidentifiedImageError

PIL_FORMAT_EXTENSIONS = {
    "PNG": "png",
    "JPEG": "jpg",
    "WEBP": "webp",
    "GIF": "gif",
}


class UploadError(ValueError):
    """Raised when an uploaded logo fails validation."""


def read_and_validate_image(file_storage, max_bytes: int, max_dimension: int = 4000) -> tuple[bytes, str]:
    """Validate an uploaded image and return ``(bytes, extension)``.

    Files are validated by actually decoding them, never by trusting the
    filename or the client-supplied content type.
    """
    if file_storage is None or not getattr(file_storage, "filename", ""):
        raise UploadError("Choose an image file to upload.")

    data = file_storage.read(max_bytes + 1)
    if not data:
        raise UploadError("The uploaded file is empty.")
    if len(data) > max_bytes:
        raise UploadError(f"Logo must be {max_bytes // (1024 * 1024)} MB or smaller.")

    try:
        probe = Image.open(io.BytesIO(data))
        probe.verify()
        image_format = (probe.format or "").upper()
        image = Image.open(io.BytesIO(data))
        width, height = image.size
    except (UnidentifiedImageError, OSError, ValueError):
        raise UploadError("Upload a valid PNG, JPG, WEBP or GIF image.") from None

    extension = PIL_FORMAT_EXTENSIONS.get(image_format)
    if extension is None:
        raise UploadError("Only PNG, JPG, WEBP or GIF images are supported.")
    if width < 16 or height < 16:
        raise UploadError("The logo image is too small. Use an image at least 16×16 pixels.")
    if width > max_dimension or height > max_dimension:
        raise UploadError(f"Logo dimensions must not exceed {max_dimension}×{max_dimension} pixels.")
    return data, extension


def save_logo(data: bytes, extension: str, upload_folder: str) -> str:
    """Persist validated logo bytes under a generated filename and return the relative path."""
    folder = os.path.join(upload_folder, "logos")
    os.makedirs(folder, exist_ok=True)
    name = f"{uuid.uuid4().hex}.{extension}"
    with open(os.path.join(folder, name), "wb") as handle:
        handle.write(data)
    return f"logos/{name}"


def delete_logo(relative_path: str | None, upload_folder: str) -> None:
    """Remove a stored logo, ignoring missing files."""
    if not relative_path:
        return
    target = os.path.realpath(os.path.join(upload_folder, relative_path))
    root = os.path.realpath(upload_folder)
    if not target.startswith(root + os.sep):
        return
    try:
        os.remove(target)
    except OSError:
        pass


def read_logo_bytes(relative_path: str | None, upload_folder: str) -> bytes | None:
    if not relative_path:
        return None
    target = os.path.realpath(os.path.join(upload_folder, relative_path))
    root = os.path.realpath(upload_folder)
    if not target.startswith(root + os.sep) or not os.path.exists(target):
        return None
    try:
        with open(target, "rb") as handle:
            return handle.read()
    except OSError:
        return None
