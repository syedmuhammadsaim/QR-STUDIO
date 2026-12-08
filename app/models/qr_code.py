"""QR code persistence model."""

from __future__ import annotations

import os
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db


def utcnow() -> datetime:
    """Naive UTC timestamp, which SQLite stores consistently for grouping."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class QRCode(db.Model):
    __tablename__ = "qr_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="Untitled QR")
    qr_type: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    payload_data: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Appearance
    foreground_color: Mapped[str] = mapped_column(String(9), default="#111827")
    background_color: Mapped[str] = mapped_column(String(9), default="#FFFFFF")
    size: Mapped[int] = mapped_column(Integer, default=640)
    border: Mapped[int] = mapped_column(Integer, default=4)
    error_correction: Mapped[str] = mapped_column(String(1), default="M")
    module_style: Mapped[str] = mapped_column(String(12), default="square")
    eye_style: Mapped[str] = mapped_column(String(12), default="square")
    eye_color: Mapped[str] = mapped_column(String(9), default="#111827")

    logo_path: Mapped[str | None] = mapped_column(String(255), nullable=True)
    logo_size: Mapped[int] = mapped_column(Integer, default=18)
    logo_background: Mapped[str] = mapped_column(String(16), default="#FFFFFF")

    # Dynamic behaviour
    is_dynamic: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    slug: Mapped[str | None] = mapped_column(String(32), unique=True, nullable=True, index=True)
    destination_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utcnow, onupdate=utcnow, nullable=False
    )

    scans: Mapped[list["QRScan"]] = relationship(  # noqa: F821
        back_populates="qr_code",
        cascade="all, delete-orphan",
        order_by="QRScan.scanned_at.desc()",
    )

    @property
    def style(self) -> dict:
        return {
            "foreground_color": self.foreground_color,
            "background_color": self.background_color,
            "size": self.size,
            "border": self.border,
            "error_correction": self.error_correction,
            "module_style": self.module_style,
            "eye_style": self.eye_style,
            "eye_color": self.eye_color,
            "logo_size": self.logo_size,
            "logo_background": self.logo_background,
        }

    @property
    def logo_absolute_path(self) -> str | None:
        if not self.logo_path:
            return None
        from flask import current_app

        return os.path.join(current_app.config["UPLOAD_FOLDER"], self.logo_path)

    @property
    def scan_count(self) -> int:
        return len(self.scans)

    @property
    def redirect_path(self) -> str | None:
        return f"/r/{self.slug}" if self.is_dynamic and self.slug else None

    @property
    def type_label(self) -> str:
        from ..services.payloads import type_label

        return type_label(self.qr_type)

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<QRCode {self.id} {self.qr_type} {self.title!r}>"
