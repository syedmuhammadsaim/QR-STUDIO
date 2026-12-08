"""Saved QR codes: list, detail, edit, delete, downloads."""

from __future__ import annotations

import io
import json

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from sqlalchemy import or_
from werkzeug.utils import secure_filename

from ..extensions import db
from ..models import QRCode
from ..services.payloads import (
    QR_TYPE_SLUGS,
    PayloadError,
    build_payload,
    normalize_url,
    payload_data_from_form,
)
from ..services.qr_generator import CONTENT_TYPES, normalize_style, render, render_png_bytes
from ..utils.files import UploadError, delete_logo, read_and_validate_image, save_logo
from ..utils.validation import clean_title
from .helpers import cookie_truthy, logo_bytes_for, style_from_form

bp = Blueprint("my_qr", __name__, url_prefix="/qr-codes")

DOWNLOAD_FORMATS = {"png", "svg", "jpg", "jpeg"}


@bp.get("")
def index():
    search = (request.args.get("q") or "").strip()
    type_filter = (request.args.get("type") or "").strip().lower()
    sort = (request.args.get("sort") or "newest").strip().lower()
    page = max(1, request.args.get("page", 1, type=int))

    query = QRCode.query
    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(QRCode.title.ilike(like), QRCode.payload.ilike(like), QRCode.slug.ilike(like))
        )
    if type_filter in QR_TYPE_SLUGS:
        query = query.filter(QRCode.qr_type == type_filter)

    if sort == "oldest":
        query = query.order_by(QRCode.created_at.asc())
    elif sort == "scans":
        query = query.order_by(QRCode.created_at.desc())
    else:
        query = query.order_by(QRCode.created_at.desc())

    pagination = query.paginate(
        page=page, per_page=current_app.config["PAGE_SIZE"], error_out=False
    )
    return render_template(
        "my_qr_codes.html",
        pagination=pagination,
        codes=pagination.items,
        search=search,
        type_filter=type_filter,
        sort=sort,
    )


@bp.get("/<int:qr_id>")
def detail(qr_id: int):
    qr = db.session.get(QRCode, qr_id)
    if qr is None:
        abort(404)
    scans = sorted(qr.scans, key=lambda scan: scan.scanned_at, reverse=True)[:10]
    return render_template("qr_detail.html", qr=qr, scans=scans)


@bp.get("/<int:qr_id>/image")
def image(qr_id: int):
    qr = db.session.get(QRCode, qr_id)
    if qr is None:
        abort(404)
    payload = render_png_bytes(qr.payload, qr.style, logo_bytes_for(qr))
    response = Response(payload, mimetype="image/png")
    response.headers["Cache-Control"] = "no-store, max-age=0"
    return response


@bp.get("/<int:qr_id>/download")
def download(qr_id: int):
    qr = db.session.get(QRCode, qr_id)
    if qr is None:
        abort(404)

    fmt = (request.args.get("format") or "png").lower()
    if fmt not in DOWNLOAD_FORMATS:
        abort(400, description="Unsupported download format.")

    try:
        payload = render(qr.payload, fmt, qr.style, logo_bytes_for(qr))
    except (PayloadError, ValueError):
        abort(500, description="Unable to render this QR code.")

    extension = "jpg" if fmt in {"jpg", "jpeg"} else fmt
    base = secure_filename(qr.title) or "qr-code"
    download_name = f"{base}-{qr.id}.{extension}"
    return send_file(
        io.BytesIO(payload),
        mimetype=CONTENT_TYPES[extension],
        as_attachment=True,
        download_name=download_name,
        max_age=0,
    )


@bp.route("/<int:qr_id>/edit", methods=["GET", "POST"])
def edit(qr_id: int):
    qr = db.session.get(QRCode, qr_id)
    if qr is None:
        abort(404)

    style_values = dict(qr.style)
    values = json.loads(qr.payload_data or "{}")
    title_value = qr.title
    destination_value = qr.destination_url or ""
    active_value = qr.is_active

    if request.method == "POST":
        form = request.form
        title_value = form.get("title", "")
        destination_value = form.get("destination_url", destination_value)
        active_value = cookie_truthy(form.get("is_active"))
        style_values = style_from_form(form)
        values = payload_data_from_form(qr.qr_type, form) if not qr.is_dynamic else values

        try:
            if qr.is_dynamic:
                new_payload = qr.payload
                new_destination = normalize_url(
                    destination_value, label="Destination URL", field="destination_url"
                )
            else:
                new_payload = build_payload(qr.qr_type, values)
                new_destination = None

            new_logo_path = qr.logo_path
            logo_upload = request.files.get("logo")
            if logo_upload is not None and logo_upload.filename:
                data, extension = read_and_validate_image(
                    logo_upload,
                    current_app.config["MAX_LOGO_BYTES"],
                    current_app.config["MAX_LOGO_DIMENSION"],
                )
                new_logo_path = save_logo(data, extension, current_app.config["UPLOAD_FOLDER"])
            elif cookie_truthy(form.get("remove_logo")):
                new_logo_path = None

            old_logo = qr.logo_path
            qr.title = clean_title(title_value, fallback=qr.title)
            qr.payload = new_payload
            qr.payload_data = json.dumps(values)
            qr.destination_url = new_destination
            qr.is_active = active_value
            qr.logo_path = new_logo_path
            for key, value in style_values.items():
                setattr(qr, key, value)

            db.session.commit()
            if old_logo and old_logo != new_logo_path:
                delete_logo(old_logo, current_app.config["UPLOAD_FOLDER"])
            flash("QR code updated.", "success")
            return redirect(url_for("my_qr.detail", qr_id=qr.id))
        except (PayloadError, UploadError, ValueError) as exc:
            db.session.rollback()
            flash(str(exc), "danger")

    return render_template(
        "qr_edit.html",
        qr=qr,
        values=values,
        style=normalize_style(style_values),
        title_value=title_value,
        destination_value=destination_value,
        active_value=active_value,
    )


@bp.post("/<int:qr_id>/delete")
def delete(qr_id: int):
    qr = db.session.get(QRCode, qr_id)
    if qr is None:
        abort(404)
    logo = qr.logo_path
    db.session.delete(qr)
    db.session.commit()
    delete_logo(logo, current_app.config["UPLOAD_FOLDER"])
    flash("QR code deleted.", "success")
    return redirect(url_for("my_qr.index"))


@bp.post("/<int:qr_id>/toggle-active")
def toggle_active(qr_id: int):
    qr = db.session.get(QRCode, qr_id)
    if qr is None or not qr.is_dynamic:
        abort(404)
    qr.is_active = not qr.is_active
    db.session.commit()
    flash(
        f"Dynamic QR {'activated' if qr.is_active else 'paused'}.",
        "success",
    )
    return redirect(url_for("my_qr.detail", qr_id=qr.id))
