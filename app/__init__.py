"""QR-STUDIO application factory."""

from __future__ import annotations

import os

from flask import Flask, jsonify, render_template, request
from flask_wtf.csrf import CSRFError

from config import get_config

from .extensions import csrf, db, migrate


def create_app(config_name: str | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(get_config(config_name))

    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from .cli import register_cli
    from .routes import register_blueprints
    from .services.templates_seed import seed_templates

    register_blueprints(app)
    register_cli(app)
    _register_template_helpers(app)
    _register_error_handlers(app)

    with app.app_context():
        if app.config.get("AUTO_CREATE_DB", True):
            db.create_all()
        try:
            seed_templates()
        except Exception as exc:  # pragma: no cover - only on fresh/empty DBs
            app.logger.debug("Template seeding skipped: %s", exc)

    return app


def _register_template_helpers(app: Flask) -> None:
    from .services.qr_generator import DEFAULT_STYLE
    from .services.payloads import QR_TYPES

    @app.template_filter("datefmt")
    def datefmt(value, fmt: str = "%b %d, %Y"):
        return value.strftime(fmt) if value else "—"

    @app.template_filter("datetimefmt")
    def datetimefmt(value, fmt: str = "%b %d, %Y · %H:%M"):
        return value.strftime(fmt) if value else "—"

    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config["APP_NAME"],
            "tagline": app.config["TAGLINE"],
            "current_year": __import__("datetime").date.today().year,
            "qr_types": QR_TYPES,
            "default_style": DEFAULT_STYLE,
            "current_endpoint": request.endpoint or "",
        }


def _register_error_handlers(app: Flask) -> None:
    def wants_json() -> bool:
        return request.path.startswith("/api") or request.accept_mimetypes.best == "application/json"

    @app.errorhandler(404)
    def not_found(error):
        if wants_json():
            return jsonify(error="Not found"), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(400)
    def bad_request(error):
        if wants_json():
            return jsonify(error="Bad request"), 400
        return render_template("errors/error.html", code=400, title="Bad request",
                               message="The request could not be understood."), 400

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        if wants_json():
            return jsonify(error="Session expired. Please refresh the page and try again."), 400
        return render_template(
            "errors/error.html",
            code=400,
            title="Session expired",
            message="Your form session expired. Please refresh the page and try again.",
        ), 400

    @app.errorhandler(413)
    def too_large(error):
        if wants_json():
            return jsonify(error="File too large. Maximum logo size is 1 MB."), 413
        return render_template(
            "errors/error.html",
            code=413,
            title="File too large",
            message="The uploaded file exceeds the allowed size limit.",
        ), 413

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        if wants_json():
            return jsonify(error="Something went wrong on our side."), 500
        return render_template(
            "errors/error.html",
            code=500,
            title="Something went wrong",
            message="An unexpected error occurred. Please try again.",
        ), 500
