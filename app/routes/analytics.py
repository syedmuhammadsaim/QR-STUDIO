"""Scan analytics dashboard."""

from __future__ import annotations

from flask import Blueprint, abort, render_template, request

from ..extensions import db
from ..models import QRCode
from ..services.analytics import ALLOWED_WINDOWS, dashboard

bp = Blueprint("analytics", __name__, url_prefix="/analytics")


@bp.get("")
def index():
    days = request.args.get("days", 30, type=int)
    if days not in ALLOWED_WINDOWS:
        days = 30

    qr_id = request.args.get("qr", type=int)
    selected = None
    if qr_id:
        selected = db.session.get(QRCode, qr_id)
        if selected is None:
            abort(404)

    data = dashboard(days=days, qr_id=qr_id)
    dynamic_codes = (
        QRCode.query.filter(QRCode.is_dynamic.is_(True))
        .order_by(QRCode.created_at.desc())
        .all()
    )
    return render_template(
        "analytics.html",
        data=data,
        dynamic_codes=dynamic_codes,
        selected=selected,
        days=days,
    )
