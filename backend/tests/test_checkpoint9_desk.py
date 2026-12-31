"""The operator's day, in one read.

The desk is composition, so the tests are about the two things composition can quietly get wrong: the
counts must describe the same lists on the screen, and the headline must always name the thing that
expires first - not the thing that is easiest to count.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shop_clock  # noqa: E402
import desk  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer desk-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "desk-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email=email)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, tier="well_known"):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin", brand_tier=tier,
        tire_type="all_season", condition="new", tire_sizes=[SIZE], price_all_in_cents=cents,
        status="active", valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=now, price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.pop("status", "new"),
        requested_city_id=city(session, kw.pop("city_slug", "hamilton")).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE, tire_type="all_season",
        budget=kw.pop("budget", "600_800"), urgency=kw.pop("urgency", "this_week"),
        email="driver@example.com", preferred_contact_method="email", consent_given=True,
        consent_text="ok", consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def asked(session, lead, shop, minutes_ago=30):
    """Both halves of "asked": the timestamp the queue reads, and the event the audit trail keeps."""
    lead.shop_alert_sent_at = shop_clock.shift_back(datetime.now(timezone.utc), minutes_ago)
    session.add(LeadEvent(lead_id=lead.id, event_type="shop_alert_sent", actor="operator",
                          payload={"shop_id": str(shop.id), "shop_name": shop.name},
                          created_at=lead.shop_alert_sent_at))
    session.flush()


def test_an_empty_desk_says_so_instead_of_showing_empty_tables(client, session):
    body = client.get("/api/admin/desk", headers=ADMIN).json()
    assert body["counts"]["waiting"] == 0
    assert body["counts"]["chase"] == 0
    assert body["chase"] == [] and body["waiting"] == []
    assert "Nothing waiting" in body["headline"] or "receipt" in body["headline"]


def test_the_desk_carries_the_request_with_the_shops_that_can_answer_it(client, session):
    shop = make_shop(session, slug="desk-shop")
    make_offer(session, shop, cents=52000)
    lead = make_lead(session)
    body = client.get("/api/admin/desk", headers=ADMIN).json()

    assert body["counts"]["waiting"] >= 1
    mine = next(item for item in body["waiting"] if item["lead_id"] == str(lead.id))
    # A waiting request is an appointment to be won: size, budget, timing and the shop's price.
    assert mine["tire_size"] == SIZE
    assert mine["budget_label"]
    assert mine["recommended"]["shop_name"] == shop.name          # the appointment, with its price
    assert mine["recommended"]["price_all_in_cents"] == 52000
    assert mine["budget_label"] and mine["urgency_label"]


def test_a_chase_is_the_headline_because_it_is_the_only_thing_that_expires(client, session):
    shop = make_shop(session, slug="desk-chase")
    make_offer(session, shop)
    lead = make_lead(session, status="matched", assigned_shop_id=shop.id)
    asked(session, lead, shop, minutes_ago=180)
    body = client.get("/api/admin/desk", headers=ADMIN).json()

    assert body["counts"]["chase"] == 1
    assert body["calls_now"] == 1
    assert body["chase"][0]["shop_name"] == shop.name
    assert "Call" in body["headline"]
    # The chase appears once, not in the email list as well.
    assert all(item["lead_id"] != str(lead.id) for item in body["awaiting_shop"])


def test_the_desk_carries_the_receipts_that_are_owed(client, session):
    shop = make_shop(session, slug="desk-receipt")
    make_offer(session, shop)
    body = client.get("/api/admin/desk", headers=ADMIN).json()

    assert body["counts"]["receipts_due"] >= 1
    due = {item["shop_id"]: item for item in body["receipts"]["due"]}
    assert str(shop.id) in due
    assert due[str(shop.id)]["shop_email"] == "shop@example.com"


def test_the_desk_is_one_read_and_writes_nothing(client, session):
    shop = make_shop(session, slug="desk-readonly")
    make_offer(session, shop)
    make_lead(session)
    before = (len(session.query(LeadEvent).all()), len(session.query(Lead).all()))
    client.get("/api/admin/desk", headers=ADMIN)
    session.expire_all()
    assert (len(session.query(LeadEvent).all()), len(session.query(Lead).all())) == before


def test_the_desk_needs_the_admin_token_and_an_unknown_city_is_a_404(client, session):
    assert client.get("/api/admin/desk").status_code == 401
    response = client.get("/api/admin/desk?city=atlantis", headers=ADMIN)
    assert response.status_code == 404
    assert "not in the directory" in response.json()["detail"]


def test_the_desk_and_the_queue_cannot_disagree(client, session):
    """One set of rules: whatever the queue says is waiting, the desk shows as waiting."""
    shop = make_shop(session, slug="desk-agree")
    make_offer(session, shop)
    lead = make_lead(session, status="matched", assigned_shop_id=shop.id)
    asked(session, lead, shop, minutes_ago=150)

    body = client.get("/api/admin/desk", headers=ADMIN).json()
    queue = client.get("/api/admin/relay/queue", headers=ADMIN).json()
    assert body["counts"]["waiting"] == queue["counts"]["waiting"]
    assert body["counts"]["chase"] == len([i for i in queue["awaiting_shop"] if i["chase"]])
    assert body["calls_now"] + body["one_email"] == queue["counts"]["awaiting_shop"]


def test_desk_and_leads_include_demo_is_environment_aware_and_overridable(client, session, monkeypatch):
    import settings as app_settings

    shop = make_shop(session, slug="desk-demo-toggle")
    make_offer(session, shop)
    demo_lead = make_lead(session, is_demo=True)
    real_lead = make_lead(session, is_demo=False)

    # Staging default: include_demo=True so staging desk is never emptied.
    monkeypatch.setattr(app_settings, "APP_ENV", "staging")
    staging_desk = client.get("/api/admin/desk", headers=ADMIN).json()
    assert staging_desk["include_demo"] is True
    staging_ids = {item["lead_id"] for item in staging_desk["waiting"]}
    assert str(demo_lead.id) in staging_ids and str(real_lead.id) in staging_ids

    # Production default: include_demo=False so demo leads stay off the live desk.
    monkeypatch.setattr(app_settings, "APP_ENV", "production")
    prod_desk = client.get("/api/admin/desk", headers=ADMIN).json()
    assert prod_desk["include_demo"] is False
    prod_ids = {item["lead_id"] for item in prod_desk["waiting"]}
    assert str(demo_lead.id) not in prod_ids and str(real_lead.id) in prod_ids

    # Explicit override works either way.
    override = client.get("/api/admin/desk?include_demo=true", headers=ADMIN).json()
    assert override["include_demo"] is True
    assert str(demo_lead.id) in {item["lead_id"] for item in override["waiting"]}


def test_operator_can_close_a_stale_or_mismatched_lead_and_completed_leads_are_protected(client, session):
    stale = make_lead(session, status="new")
    res = client.post(
        f"/api/admin/leads/{stale.id}/close",
        headers=ADMIN,
        json={"reason": "17-day-old demo lead with mismatched size"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["lead"]["status"] == "lost"
    session.refresh(stale)
    assert stale.status == "lost"
    assert stale.lost_reason == "17-day-old demo lead with mismatched size"

    done = make_lead(session, status="completed")
    refused = client.post(f"/api/admin/leads/{done.id}/close", headers=ADMIN, json={"reason": "nope"})
    assert refused.status_code == 409


def test_canonical_host_redirect_preserves_path_and_query_string_and_skips_api(client, monkeypatch):
    monkeypatch.setenv("CANONICAL_PUBLIC_APP_URL", "https://tires4today.ca")
    resp = client.get(
        "/access?token=live-token-123&mode=shop",
        headers={"host": "tires4today.com"},
        follow_redirects=False,
    )
    assert resp.status_code == 301
    assert resp.headers["location"] == "https://tires4today.ca/access?token=live-token-123&mode=shop"

    quote_resp = client.get(
        "/q/abc-quote-token",
        headers={"host": "tires4today.com"},
        follow_redirects=False,
    )
    assert quote_resp.status_code == 301
    assert quote_resp.headers["location"] == "https://tires4today.ca/q/abc-quote-token"

    # API & health routes are never redirected.
    api_resp = client.get("/api/health", headers={"host": "tires4today.com"}, follow_redirects=False)
    assert api_resp.status_code == 200

