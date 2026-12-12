"""Checkpoint 12: the funnel, and the arithmetic that has to hold before anyone quotes it.

A percentage on a screen is a claim. These tests are the check on the claim: the same cohort counted
per lead, the rates against the stage immediately before, `null` where a denominator is empty, demo
rows out by default, and the window applied to the request date rather than to the event date.

The last test walks the real pipeline through the API and then reads the funnel back, so a renamed
event breaks a test instead of silently zeroing a stage.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import appointments  # noqa: E402
import metrics  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

TOKEN = "metrics-test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
SIZE = "205/55R16"


@pytest.fixture()
def session():
    conn = engine.connect()
    trans = conn.begin()
    s = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield s
    finally:
        s.close()
        trans.rollback()
        conn.close()


@pytest.fixture()
def client(session, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", TOKEN)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


@pytest.fixture()
def auth(session):
    """A real account, the way the desk signs in.

    The shared bootstrap token is deliberately closed once an owner exists (checkpoint 12), so a test
    that leaned on it would pass or fail according to what else was in the database.
    """
    _user, token = adminauth.create(session, "Metrics Owner", "owner",
                                    email="metrics-owner@example.com", created_by="test")
    session.flush()
    return {"Authorization": f"Bearer {token}"}


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_lead(session, created_at=None, is_demo=False, origin="tires4today", **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.get("status", "new"),
        requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
        tire_size_normalized=offer_rules.normalize_size(SIZE),
        tire_type="all_season", first_name="Dana", phone="+16135550142",
        email="dana@example.com", preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), is_demo=is_demo, lead_origin=origin,
    )
    if created_at is not None:
        lead.created_at = created_at
    session.add(lead)
    session.flush()
    return lead


def event(session, lead, event_type, at=None):
    row = LeadEvent(lead_id=lead.id, event_type=event_type, actor="operator", payload={})
    if at is not None:
        row.created_at = at
    session.add(row)
    session.flush()
    return row


def counts(result):
    return {stage["key"]: stage["count"] for stage in result["stages"]}


def test_an_empty_week_is_zero_and_not_a_percentage(session):
    """Nothing requested must read as zero requests and no rates, never as 0% conversion."""
    result = metrics.funnel(session, days=30)
    assert counts(result) == {"requests": 0, "asked": 0, "responded": 0, "confirmed": 0,
                              "quoted": 0, "accepted": 0, "booked": 0, "came": 0}
    assert all(rate is None for rate in result["rates"].values())
    assert result["median_hours_to_first_answer"] is None
    assert result["quality"]["leads_without_events"] == 0


def test_each_rate_is_against_the_stage_before_it(session):
    """A four-lead cohort where each lead stops at a different stage, counted exactly once."""
    stops = ["shop_alert_sent"]
    stops += ["shop_availability_confirmed"]
    stops += ["quote_sent"]
    stops += ["quote_accepted", "booking_confirmed", "install_recorded"]

    leads = []
    for index in range(4):
        lead = make_lead(session, status="completed" if index == 3 else "new")
        leads.append(lead)
        event(session, lead, "shop_alert_sent", at=datetime.now(timezone.utc) - timedelta(days=2))

    event(session, leads[1], "shop_availability_confirmed")
    event(session, leads[2], "shop_availability_confirmed")
    event(session, leads[2], "quote_sent")
    event(session, leads[3], "shop_availability_confirmed")
    event(session, leads[3], "quote_sent")
    event(session, leads[3], "quote_accepted")
    event(session, leads[3], "booking_confirmed")
    event(session, leads[3], "install_recorded")
    session.flush()

    result = metrics.funnel(session, days=30)
    # The first lead was asked and never answered: 4 asked, 3 responded, 3 confirmed.
    assert counts(result) == {"requests": 4, "asked": 4, "responded": 3, "confirmed": 3,
                              "quoted": 2, "accepted": 1, "booked": 1, "came": 1}
    assert result["rates"] == {
        "asked_per_requests": 100.0,
        "responded_per_asked": 75.0,
        "confirmed_per_responded": 100.0,
        "quoted_per_confirmed": 66.67,
        "accepted_per_quoted": 50.0,
        "booked_per_accepted": 100.0,
        "came_per_booked": 100.0,
    }
    # The first stage has nothing before it, so it carries no rate at all.
    assert result["stages"][0]["rate_from_previous"] is None


def test_a_lead_is_counted_once_however_many_events_it_has(session):
    """Four quote attempts on one lead is one quoted lead, not a 400% quote rate."""
    lead = make_lead(session)
    event(session, lead, "shop_alert_sent")
    event(session, lead, "shop_availability_confirmed")
    for _ in range(4):
        event(session, lead, "quote_sent")

    result = metrics.funnel(session, days=30)
    assert counts(result)["requests"] == 1
    assert counts(result)["quoted"] == 1
    assert result["rates"]["quoted_per_confirmed"] == 100.0


def test_demo_rows_are_excluded_by_default_and_counted_when_asked_for(session):
    """Seeded demo partners are not demand; leaving them in inflates every rate."""
    real = make_lead(session)
    event(session, real, "shop_alert_sent")
    demo = make_lead(session, is_demo=True)
    event(session, demo, "shop_alert_sent")

    without = metrics.funnel(session, days=30)
    assert counts(without)["requests"] == 1
    assert without["quality"]["demo_leads_excluded"] == 1

    with_demo = metrics.funnel(session, days=30, include_demo=True)
    assert counts(with_demo)["requests"] == 2
    assert with_demo["quality"]["demo_leads_excluded"] == 0


def test_the_window_is_the_request_date_not_the_event_date(session):
    """A lead requested outside the window stays outside it, even if its events are recent."""
    old = make_lead(session, created_at=datetime.now(timezone.utc) - timedelta(days=45))
    event(session, old, "shop_availability_confirmed")  # created now, inside the 30-day window

    assert counts(metrics.funnel(session, days=30))["requests"] == 0
    assert counts(metrics.funnel(session, days=60))["requests"] == 1


def test_rows_that_break_the_pipeline_order_are_reported_not_smoothed(session):
    """Impossible combinations are counted in `quality` so a bad import cannot hide in a percentage."""
    lead = make_lead(session)
    event(session, lead, "shop_alert_sent")
    event(session, lead, "quote_sent")      # quoted with no confirmation
    event(session, lead, "quote_accepted")  # accepted without the quote being sent first
    event(session, lead, "booking_confirmed")
    event(session, lead, "install_recorded")  # came with no booking trail of its own

    result = metrics.funnel(session, days=30)
    quality = result["quality"]
    assert quality["quoted_without_confirmation"] == 1
    assert quality["accepted_without_quote"] == 0  # quote_sent did happen
    assert quality["booked_without_accepted_quote"] == 0
    assert quality["came_without_booking"] == 0


def test_silent_leads_and_shop_organic_requests_are_separated(session):
    """A request nobody touched and a request that came from a shop page are different facts."""
    silent = make_lead(session)
    shop_page = make_lead(session, origin="shop_organic")
    event(session, shop_page, "shop_alert_sent")

    result = metrics.funnel(session, days=30)
    assert result["quality"]["leads_without_events"] == 1
    assert result["quality"]["shop_organic_requests"] == 1
    assert silent.id != shop_page.id


def test_median_hours_to_the_first_answer(session):
    """The one lever the desk controls outright: how fast a shop was asked and answered."""
    base = datetime.now(timezone.utc) - timedelta(days=3)
    quick = make_lead(session, created_at=base)
    event(session, quick, "shop_alert_sent", at=base + timedelta(minutes=5))
    event(session, quick, "shop_availability_confirmed", at=base + timedelta(hours=2))
    slow = make_lead(session, created_at=base + timedelta(hours=1))
    event(session, slow, "shop_availability_gone", at=base + timedelta(hours=7))

    result = metrics.funnel(session, days=30)
    # 2 hours for the quick lead, 6 for the slow one: the midpoint is 4.
    assert result["median_hours_to_first_answer"] == 4.0


def test_the_endpoint_is_closed_without_a_token_and_shaped_for_a_screen(client, auth):
    assert client.get("/api/admin/metrics").status_code == 401

    response = client.get("/api/admin/metrics?days=7", headers=auth)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["window"]["days"] == 7
    assert [stage["key"] for stage in body["stages"]] == [
        "requests", "asked", "responded", "confirmed", "quoted", "accepted", "booked", "came"]
    assert client.get("/api/admin/metrics?days=7&city=nowhere", headers=auth).status_code == 404


def test_the_funnel_reads_the_events_the_pipeline_actually_writes(client, session, auth):
    """Ask and confirm through the real routes, then check the stages moved.

    This is the test that would fail if an event were renamed: the stage would read zero while the
    lead visibly moved on the desk.
    """
    shop = Shop(city_id=city(session).id, name="Metric Shop", slug=f"s-{uuid.uuid4().hex[:8]}",
                status="active", email="shop@example.com", sells_used_tires=True)
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(ShopOffer(shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Toyo",
                          brand_tier="well_known", tire_type="all_season", condition="new",
                          tire_sizes=[SIZE], price_all_in_cents=52000, status="active",
                          valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=7)))
    session.flush()

    lead = make_lead(session)
    assert client.post(f"/api/admin/leads/{lead.id}/assign", headers=auth, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", headers=auth, json={}).status_code == 200

    asked = metrics.funnel(session, days=30)
    assert counts(asked)["asked"] == 1
    assert counts(asked)["responded"] == 0

    response = client.post(f"/api/admin/leads/{lead.id}/availability", headers=auth,
                           json={"outcome": "confirmed", "price_all_in_cents": 56000,
                                 "appointment_at": appointments.iso()})
    assert response.status_code == 200, response.text

    confirmed = metrics.funnel(session, days=30)
    assert counts(confirmed)["responded"] == 1
    assert counts(confirmed)["confirmed"] == 1
    assert confirmed["rates"]["confirmed_per_responded"] == 100.0
