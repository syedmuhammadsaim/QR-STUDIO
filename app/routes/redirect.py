"""Dynamic QR redirects with privacy-friendly scan recording."""

from __future__ import annotations

from urllib.parse import urlparse

from flask import Blueprint, Response, abort, redirect, render_template, request

from ..extensions import db
from ..models import QRCode, QRScan
from ..utils.useragent import categorize

bp = Blueprint("redirect", __name__)


@bp.get("/r/<slug>")
def follow(slug: str):
    qr = QRCode.query.filter_by(slug=slug, is_dynamic=True).first()
    if qr is None or not qr.destination_url:
        abort(404)

    if not qr.is_active:
        response = Response(
            render_template(
                "errors/error.html",
                code=410,
                title="This QR code is paused",
                message="The owner has temporarily disabled this dynamic QR code.",
            ),
            status=410,
            mimetype="text/html",
        )
        response.headers["Cache-Control"] = "no-store"
        return response

    device, browser = categorize(request.user_agent.string)
    referrer = request.referrer
    referrer_host = None
    if referrer:
        referrer_host = (urlparse(referrer).netloc or "")[:120] or None

    db.session.add(
        QRScan(
            qr_code_id=qr.id,
            device_category=device,
            browser_category=browser,
            referrer_host=referrer_host,
        )
    )
    db.session.commit()

    response = redirect(qr.destination_url, code=302)
    response.headers["Cache-Control"] = "no-store, max-age=0"
    return response
