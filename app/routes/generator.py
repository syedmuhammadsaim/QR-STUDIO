"""QR generator: live preview and save endpoints."""

from __future__ import annotations

import json

from flask import Blueprint, Response, current_app, jsonify, render_template, request, url_for

from ..extensions import db
from ..models import QRCode, QRTemplate
from ..services.payloads import (
    QR_TYPE_SLUGS,
    PayloadError,
    build_payload,
    payload_data_from_form,
)
from ..services.qr_generator import DEFAULT_STYLE, normalize_style, render_png_bytes
from ..utils.files import UploadError, read_and_validate_image, save_logo
from ..utils.validation import clean_title, generate_slug
from .helpers import style_from_form

bp = Blueprint("generator", __name__)

TRUTHY = {"1", "true", "on", "yes"}


def _resolve_payload(form):
    qr_type = (form.get("qr_type") or "url").strip().lower()
    if qr_type not in QR_TYPE_SLUGS:
        raise PayloadError("Choose a supported QR type.", {"qr_type": "Unsupported QR type."})
    data = payload_data_from_form(qr_type, form)
    payload = build_payload(qr_type, data)
    return qr_type, data, payload


def _validate_logo(upload):
    if upload is None or not upload.filename:
        return None
    return read_and_validate_image(
        upload,
        current_app.config["MAX_LOGO_BYTES"],
        current_app.config["MAX_LOGO_DIMENSION"],
    )


def _unique_slug() -> str:
    for _ in range(20):
        slug = generate_slug(8)
        if QRCode.query.filter_by(slug=slug).first() is None:
            return slug
    raise RuntimeError("Unable to allocate a unique QR identifier.")


def _base_url() -> str:
    configured = (current_app.config.get("BASE_URL") or "").strip()
    return configured or request.url_root.rstrip("/")


@bp.get("/generator")
def index():
    qr_type = (request.args.get("type") or "url").strip().lower()
    if qr_type not in QR_TYPE_SLUGS:
        qr_type = "url"

    prefill: dict = {}
    template = None
    template_slug = (request.args.get("template") or "").strip()
    if template_slug:
        template = QRTemplate.query.filter_by(slug=template_slug, is_active=True).first()
        if template is not None:
            prefill = template.data
            qr_type = template.qr_type

    return render_template(
        "generator.html",
        active_type=qr_type,
        prefill=prefill,
        template=template,
        initial_style=DEFAULT_STYLE,
    )


@bp.post("/generator/preview")
def preview():
    try:
        style = normalize_style(style_from_form(request.form))
        _qr_type, _data, payload = _resolve_payload(request.form)
        logo_upload = _validate_logo(request.files.get("logo"))
        logo_bytes = logo_upload[0] if logo_upload else None
        image_bytes = render_png_bytes(payload, style, logo_bytes)
    except (PayloadError, UploadError) as exc:
        return jsonify(ok=False, error=str(exc)), 400

    response = Response(image_bytes, mimetype="image/png")
    response.headers["Cache-Control"] = "no-store, max-age=0"
    return response


@bp.post("/generator/save")
def save():
    form = request.form
    try:
        qr_type, data, payload = _resolve_payload(form)
        style = normalize_style(style_from_form(form))

        is_dynamic = form.get("is_dynamic", "").lower() in TRUTHY and qr_type == "url"
        logo_upload = _validate_logo(request.files.get("logo"))

        slug = None
        destination_url = None
        if is_dynamic:
            from ..services.payloads import normalize_url

            destination_url = normalize_url(
                data.get("url", ""), label="Destination URL", field="url"
            )
            slug = _unique_slug()
            payload = f"{_base_url()}/r/{slug}"

        qr = QRCode(
            title=clean_title(form.get("title")),
            qr_type=qr_type,
            payload=payload,
            payload_data=json.dumps(data),
            is_dynamic=is_dynamic,
            slug=slug,
            destination_url=destination_url,
            is_active=True,
            **style,
        )

        if logo_upload is not None:
            data_bytes, extension = logo_upload
            qr.logo_path = save_logo(data_bytes, extension, current_app.config["UPLOAD_FOLDER"])

        db.session.add(qr)
        db.session.commit()
    except (PayloadError, UploadError, ValueError) as exc:
        db.session.rollback()
        errors = getattr(exc, "errors", {})
        return jsonify(ok=False, error=str(exc), errors=errors), 400

    return jsonify(
        ok=True,
        id=qr.id,
        title=qr.title,
        payload=qr.payload,
        is_dynamic=qr.is_dynamic,
        redirect_url=f"{_base_url()}/r/{qr.slug}" if qr.slug else None,
        view_url=url_for("my_qr.detail", qr_id=qr.id),
        edit_url=url_for("my_qr.edit", qr_id=qr.id),
        downloads={
            fmt: url_for("my_qr.download", qr_id=qr.id, format=fmt)
            for fmt in ("png", "svg", "jpg")
        },
    )
