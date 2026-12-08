"""Tests for scan analytics aggregation."""

from __future__ import annotations

from app.services.analytics import dashboard, daily_series


def test_dashboard_empty(client, app):
    with app.app_context():
        data = dashboard(days=7)
    assert data["totals"]["scans"] == 0
    assert len(data["series"]["labels"]) == 7


def test_dashboard_after_scans(client, db_session, app):
    # Create a dynamic code and scan it twice.
    response = client.post(
        "/generator/save",
        data={"qr_type": "url", "url": "https://example.com/x", "is_dynamic": "1", "title": "A"},
    )
    slug = response.get_json()["redirect_url"].rsplit("/", 1)[-1]
    client.get(f"/r/{slug}")
    client.get(f"/r/{slug}")

    with app.app_context():
        data = dashboard(days=30)
    assert data["totals"]["scans"] == 2
    assert data["totals"]["period_scans"] == 2
    assert sum(data["series"]["counts"]) == 2
    assert len(data["recent"]) >= 1


def test_daily_series_fills_zeros(app):
    with app.app_context():
        series = daily_series(days=7)
    assert len(series["labels"]) == 7
    assert len(series["counts"]) == 7
    assert all(count == 0 for count in series["counts"])


def test_analytics_route_renders(client):
    response = client.get("/analytics")
    assert response.status_code == 200
    assert b"Scan analytics" in response.data
