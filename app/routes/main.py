"""Home, static information pages and contact form."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..extensions import db
from ..models import ContactMessage, QRTemplate
from ..utils.validation import is_valid_email

bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    templates = (
        QRTemplate.query.filter_by(is_active=True)
        .order_by(QRTemplate.sort_order)
        .limit(4)
        .all()
    )
    return render_template("index.html", templates=templates)


@bp.get("/about")
def about():
    return render_template("about.html")


@bp.route("/contact", methods=["GET", "POST"])
def contact():
    form = {"name": "", "email": "", "subject": "", "message": ""}
    if request.method == "POST":
        form = {
            "name": (request.form.get("name") or "").strip(),
            "email": (request.form.get("email") or "").strip(),
            "subject": (request.form.get("subject") or "").strip(),
            "message": (request.form.get("message") or "").strip(),
        }
        errors = {}
        if len(form["name"]) < 2:
            errors["name"] = "Please tell us your name."
        if not is_valid_email(form["email"]):
            errors["email"] = "Enter a valid email address."
        if len(form["message"]) < 10:
            errors["message"] = "Please include at least 10 characters."
        if len(form["message"]) > 4000:
            errors["message"] = "Messages are limited to 4000 characters."
        if errors:
            for message in errors.values():
                flash(message, "danger")
            return render_template("contact.html", form=form, errors=errors), 400

        db.session.add(
            ContactMessage(
                name=form["name"][:120],
                email=form["email"][:190],
                subject=(form["subject"] or "General enquiry")[:160],
                message=form["message"],
            )
        )
        db.session.commit()
        flash("Thanks — your message has been received. We reply within two business days.", "success")
        return redirect(url_for("main.contact"))

    return render_template("contact.html", form=form, errors={})


@bp.get("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.get("/terms")
def terms():
    return render_template("terms.html")
