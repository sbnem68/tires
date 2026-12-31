"""Attribution activity is not a cohort, a visitor count or proof of causation."""
from datetime import datetime, timedelta, timezone
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import adminauth
import channels
import server
from db import engine, get_session
from models import City, Install, Lead, Quote, Shop

NOW = datetime(2026, 12, 30, 12, tzinfo=timezone.utc)


@pytest.fixture
def session():
    conn = engine.connect()
    tx = conn.begin()
    s = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield s
    finally:
        s.close()
        tx.rollback()
        conn.close()


def lead(session, **values):
    city = session.query(City).filter_by(slug="hamilton").one()
    fields = dict(idempotency_key=str(uuid.uuid4()), requested_city_id=city.id,
                  need_type="buy_4", email="private@example.com", consent_given=True,
                  consent_text="ok", consent_at=NOW, created_at=NOW - timedelta(days=1))
    fields.update(values)
    item = Lead(**fields)
    session.add(item)
    session.flush()
    return item


def install(session, item, when, is_demo=False):
    shop = Shop(city_id=item.requested_city_id, name="Test", slug=uuid.uuid4().hex,
                status="active", install_capacity_per_day=1)
    session.add(shop)
    session.flush()
    quote = Quote(lead_id=item.id, shop_id=shop.id, public_token=uuid.uuid4().hex,
                  package_type="set_of_4", tire_count=4, brand="Test", condition="new",
                  tire_size="205/55R16", price_all_in_cents=50000)
    session.add(quote)
    session.flush()
    session.add(Install(lead_id=item.id, quote_id=quote.id, shop_id=shop.id,
                        package_type="set_of_4", tire_size="205/55R16",
                        install_value_cents=50000, referral_fee_cents=4500,
                        completed_at=when, statement_week_start=when.date(), is_demo=is_demo))
    session.flush()


def test_activity_window_distinguishes_install_date_from_request_cohort(session):
    old = lead(session, created_at=NOW - timedelta(days=60), attr_source="Kijiji", attr_campaign="winter")
    install(session, old, NOW - timedelta(days=1))
    lead(session, attr_source="kijiji", attr_campaign="WINTER")
    lead(session, is_demo=True, attr_source="kijiji", attr_campaign="winter")
    future = lead(session, created_at=NOW + timedelta(seconds=1), attr_source="kijiji", attr_campaign="winter")
    install(session, future, NOW + timedelta(seconds=1))
    result = channels.report(session, days=30, now=NOW)
    assert result["rows"] == [{"source": "kijiji", "campaign": "winter", "origin": "tires4today", "requests": 1, "installs": 1}]
    assert "private@example.com" not in str(result)


def test_utm_precedence_missing_attribution_and_shop_origin_remain_separate(session):
    lead(session, attr_source="facebook", attr_campaign="attr", utm_source="Kijiji", utm_campaign="Winter")
    lead(session, attr_source="facebook", attr_campaign="attr", utm_source="Kijiji")
    lead(session)
    lead(session, attr_source="kijiji", attr_campaign="winter", lead_origin="shop_organic")
    rows = channels.report(session, now=NOW)["rows"]
    keys = {(r["source"], r["campaign"], r["origin"]) for r in rows}
    assert keys == {("kijiji", "winter", "tires4today"), ("kijiji", None, "tires4today"),
                    (None, None, "tires4today"), ("kijiji", "winter", "shop_organic")}


def test_demo_install_and_period_end_are_excluded(session):
    demo_install = lead(session, attr_source="web")
    install(session, demo_install, NOW - timedelta(hours=1), is_demo=True)
    boundary = lead(session, attr_source="web")
    install(session, boundary, NOW)
    row = channels.report(session, now=NOW)["rows"][0]
    assert row["requests"] == 2 and row["installs"] == 0


def test_admin_route_requires_auth_and_rejects_bad_filters(session):
    _, token = adminauth.create(session, "Report owner", "owner", email="report-owner@example.com", created_by="test")
    session.flush()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        client = TestClient(server.app)
        headers = {"Authorization": f"Bearer {token}"}
        assert client.get("/api/admin/channels").status_code == 401
        assert client.get("/api/admin/channels?days=0", headers=headers).status_code == 422
        assert client.get("/api/admin/channels?city=unknown", headers=headers).status_code == 404
        assert client.get("/api/admin/channels", headers=headers).status_code == 200
    finally:
        server.app.dependency_overrides.clear()


def test_requested_city_filter_is_applied_to_both_activity_counts(session):
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    toronto = session.query(City).filter_by(slug="toronto").one()
    h = lead(session, attr_source="web")
    t = lead(session, requested_city_id=toronto.id, attr_source="web")
    install(session, h, NOW - timedelta(hours=2))
    install(session, t, NOW - timedelta(hours=1))
    rows = channels.report(session, city_id=hamilton.id, now=NOW)["rows"]
    assert len(rows) == 1 and rows[0]["requests"] == 1 and rows[0]["installs"] == 1


def test_demo_flagged_requests_are_counted_as_left_out(session):
    before = channels.report(session, days=30, now=NOW)["demo_requests_excluded"]
    lead(session, is_demo=True, attr_source="kijiji")
    lead(session, attr_source="kijiji")
    assert channels.report(session, days=30, now=NOW)["demo_requests_excluded"] == before + 1
