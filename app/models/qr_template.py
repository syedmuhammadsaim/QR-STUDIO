"""Reusable QR template model."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class QRTemplate(db.Model):
    __tablename__ = "qr_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="Business")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    icon: Mapped[str] = mapped_column(String(40), nullable=False, default="bi-qr-code")
    qr_type: Mapped[str] = mapped_column(String(30), nullable=False, default="url")
    payload_data: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)

    @property
    def data(self) -> dict:
        import json

        try:
            value = json.loads(self.payload_data or "{}")
        except (ValueError, TypeError):
            return {}
        return value if isinstance(value, dict) else {}

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<QRTemplate {self.slug}>"
