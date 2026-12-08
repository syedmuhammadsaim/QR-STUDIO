"""Ready-to-use QR templates."""

from __future__ import annotations

from flask import Blueprint, Response, abort, render_template
from sqlalchemy import func

from ..models import QRTemplate
from ..services.payloads import PayloadError, build_payload
from ..services.qr_generator import render_png_bytes

bp = Blueprint("templates", __name__, url_prefix="/templates")


@bp.get("")
def index():
    templates = (
        QRTemplate.query.filter_by(is_active=True)
        .order_by(QRTemplate.sort_order, QRTemplate.name)
        .all()
    )
    categories = (
        QRTemplate.query.filter_by(is_active=True)
        .with_entities(QRTemplate.category, func.count(QRTemplate.id))
        .group_by(QRTemplate.category)
        .all()
    )
    return render_template(
        "templates.html",
        templates=templates,
        categories=[{"name": name, "count": count} for name, count in categories],
    )


@bp.get("/<slug>")
def detail(slug: str):
    template = QRTemplate.query.filter_by(slug=slug, is_active=True).first()
    if template is None:
        abort(404)
    related = (
        QRTemplate.query.filter_by(is_active=True)
        .filter(QRTemplate.slug != slug)
        .order_by(QRTemplate.sort_order)
        .limit(3)
        .all()
    )
    return render_template("template_detail.html", template=template, related=related)


@bp.get("/<slug>/preview")
def preview(slug: str):
    template = QRTemplate.query.filter_by(slug=slug, is_active=True).first()
    if template is None:
        abort(404)
    style = {
        "foreground_color": "#06281F",
        "background_color": "#FFFFFF",
        "size": 480,
        "border": 3,
        "error_correction": "M",
        "module_style": "square",
        "eye_style": "square",
    }
    try:
        payload = build_payload(template.qr_type, template.data)
        image = render_png_bytes(payload, style)
    except PayloadError:
        abort(500, description="This template cannot be rendered.")
    response = Response(image, mimetype="image/png")
    response.headers["Cache-Control"] = "public, max-age=3600"
    return response
