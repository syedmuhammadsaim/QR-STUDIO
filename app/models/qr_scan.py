"""Scan event model for dynamic QR codes."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class QRScan(db.Model):
    __tablename__ = "qr_scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    qr_code_id: Mapped[int] = mapped_column(
        ForeignKey("qr_codes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scanned_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True, nullable=False)
    device_category: Mapped[str] = mapped_column(String(20), default="unknown", nullable=False)
    browser_category: Mapped[str] = mapped_column(String(20), default="unknown", nullable=False)
    referrer_host: Mapped[str | None] = mapped_column(String(120), nullable=True)

    qr_code: Mapped["QRCode"] = relationship(back_populates="scans")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<QRScan {self.id} qr={self.qr_code_id}>"
