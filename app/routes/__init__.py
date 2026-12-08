"""Route registration."""

from __future__ import annotations

from flask import Flask


def register_blueprints(app: Flask) -> None:
    from .analytics import bp as analytics_bp
    from .generator import bp as generator_bp
    from .main import bp as main_bp
    from .my_qr import bp as my_qr_bp
    from .redirect import bp as redirect_bp
    from .templates import bp as templates_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(generator_bp)
    app.register_blueprint(templates_bp)
    app.register_blueprint(my_qr_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(redirect_bp)
