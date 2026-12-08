"""Custom Flask CLI commands."""

from __future__ import annotations

import click
from flask import Flask
from flask.cli import with_appcontext

from .extensions import db
from .services.templates_seed import seed_templates


def register_cli(app: Flask) -> None:
    @app.cli.command("init-db")
    @with_appcontext
    def init_db():
        """Create all database tables."""
        db.create_all()
        click.echo("Database tables created.")

    @app.cli.command("seed-templates")
    @with_appcontext
    def seed():
        """Insert or refresh the built-in QR templates."""
        created = seed_templates()
        click.echo(f"Templates ready ({created} created).")
