"""Aggregation helpers for the scan analytics dashboard."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from ..extensions import db
from ..models import QRCode, QRScan

DEVICE_LABELS = {
    "mobile": "Mobile",
    "desktop": "Desktop",
    "tablet": "Tablet",
    "bot": "Automated",
    "unknown": "Unknown",
}

BROWSER_LABELS = {
    "chrome": "Chrome",
    "safari": "Safari",
    "firefox": "Firefox",
    "edge": "Edge",
    "opera": "Opera",
    "samsung": "Samsung Internet",
    "other": "Other",
    "unknown": "Unknown",
}

ALLOWED_WINDOWS = (7, 30, 90)


def utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _scan_query(qr_id: int | None = None):
    query = db.session.query(QRScan)
    if qr_id is not None:
        query = query.filter(QRScan.qr_code_id == qr_id)
    return query


def daily_series(days: int = 30, qr_id: int | None = None) -> dict:
    days = days if days in ALLOWED_WINDOWS else 30
    end = utcnow_naive().replace(hour=0, minute=0, second=0, microsecond=0)
    start = end - timedelta(days=days - 1)

    rows = (
        _scan_query(qr_id)
        .with_entities(func.date(QRScan.scanned_at), func.count(QRScan.id))
        .filter(QRScan.scanned_at >= start)
        .group_by(func.date(QRScan.scanned_at))
        .all()
    )
    counts = {str(day): int(count) for day, count in rows}

    labels: list[str] = []
    values: list[int] = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        key = day.strftime("%Y-%m-%d")
        labels.append(day.strftime("%b %d"))
        values.append(counts.get(key, 0))

    return {"labels": labels, "counts": values, "days": days}


def _breakdown(column, labels: dict, qr_id: int | None = None) -> dict:
    rows = (
        _scan_query(qr_id)
        .with_entities(column, func.count(QRScan.id))
        .group_by(column)
        .order_by(func.count(QRScan.id).desc())
        .all()
    )
    return {
        "labels": [labels.get(value or "unknown", str(value)) for value, _ in rows],
        "counts": [int(count) for _, count in rows],
    }


def top_codes(limit: int = 8) -> list[dict]:
    rows = (
        db.session.query(
            QRCode.id,
            QRCode.title,
            QRCode.qr_type,
            QRCode.is_dynamic,
            QRCode.is_active,
            func.count(QRScan.id).label("scans"),
        )
        .outerjoin(QRScan, QRScan.qr_code_id == QRCode.id)
        .filter(QRCode.is_dynamic.is_(True))
        .group_by(QRCode.id)
        .order_by(func.count(QRScan.id).desc(), QRCode.created_at.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": row.id,
            "title": row.title,
            "qr_type": row.qr_type,
            "is_active": row.is_active,
            "scans": int(row.scans),
        }
        for row in rows
    ]


def recent_scans(limit: int = 12, qr_id: int | None = None) -> list[dict]:
    query = (
        db.session.query(
            QRScan.scanned_at,
            QRScan.device_category,
            QRScan.browser_category,
            QRCode.title,
            QRCode.id,
        )
        .join(QRCode, QRCode.id == QRScan.qr_code_id)
    )
    if qr_id is not None:
        query = query.filter(QRScan.qr_code_id == qr_id)
    rows = query.order_by(QRScan.scanned_at.desc()).limit(limit).all()
    return [
        {
            "scanned_at": row.scanned_at,
            "device": DEVICE_LABELS.get(row.device_category, row.device_category.title()),
            "browser": BROWSER_LABELS.get(row.browser_category, row.browser_category.title()),
            "title": row.title,
            "qr_id": row.id,
        }
        for row in rows
    ]


def dashboard(days: int = 30, qr_id: int | None = None) -> dict:
    days = days if days in ALLOWED_WINDOWS else 30
    now = utcnow_naive()
    total_scans = _scan_query(qr_id).count()
    last_seven = (
        _scan_query(qr_id).filter(QRScan.scanned_at >= now - timedelta(days=7)).count()
    )
    series = daily_series(days, qr_id)

    return {
        "totals": {
            "qr_codes": QRCode.query.count(),
            "dynamic": QRCode.query.filter(QRCode.is_dynamic.is_(True)).count(),
            "active_dynamic": QRCode.query.filter(
                QRCode.is_dynamic.is_(True), QRCode.is_active.is_(True)
            ).count(),
            "scans": total_scans,
            "scans_7d": last_seven,
            "period_scans": sum(series["counts"]),
        },
        "series": series,
        "devices": _breakdown(QRScan.device_category, DEVICE_LABELS, qr_id),
        "browsers": _breakdown(QRScan.browser_category, BROWSER_LABELS, qr_id),
        "top_codes": top_codes(),
        "recent": recent_scans(qr_id=qr_id),
        "days": days,
        "qr_id": qr_id,
    }
