"""AG-0264 regression tests: supply reassignment integrity, desk/digest/nudge/metric/history parity,
demo isolation, Rack Drop safety, SEO size filtering, and post-visit check-in discrepancy tracking.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import appointments  # noqa: E402
import audience  # noqa: E402
import checkin  # noqa: E402
import desk  # noqa: E402
import emails  # noqa: E402
import intake  # noqa: E402
import metrics  # noqa: E402
import notifications  # noqa: E402
import nudges  # noqa: E402
import offers as offer_rules  # noqa: E402
import relay  # noqa: E402
import routing  # noqa: E402
import seo  # noqa: E402
import server  # noqa: E402
import settings as app_settings  # noqa: E402
import shop_history  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "225/65R17"
ADMIN = {"Authorization": "Bearer ag0264-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "ag0264-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("ADMIN_EMAIL", "desk@tires4today.test")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def _city(session, slug="ottawa"):
    return session.query(City).filter_by(slug=slug).one()


def _make_shop(session, city_slug="ottawa", name=None, is_demo=False, capacity=4, email=None):
    c = _city(session, city_slug)
    shop = Shop(
        city_id=c.id,
        name=name or f"Shop {uuid.uuid4().hex[:6]}",
        slug=f"s-{uuid.uuid4().hex[:8]}",
        status="active",
        email=email if email is not None else "shop@example.com",
        phone="+16135550100",
        address="100 Bank St",
        postal_code="K1P 1J1",
        install_capacity_per_day=capacity,
        sells_used_tires=True,
        is_demo=is_demo,
    )
    session.add(shop)
    session.flush()
    return shop


def _make_offer(session, shop, size=SIZE, cents=54000, valid_days=6, is_demo=False):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=[size],
        price_all_in_cents=cents,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=valid_days),
        confirmed_at=now,
        price_week_start=offer_rules.week_start(now),
        confirmed_via="admin",
        is_demo=is_demo,
    )
    session.add(offer)
    session.flush()
    return offer


def _make_lead(session, city_slug="ottawa", size=SIZE, is_demo=False, status="new"):
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        status=status,
        requested_city_id=_city(session, city_slug).id,
        need_type="buy_4",
        tire_size=size,
        tire_size_normalized=offer_rules.normalize_size(size),
        tire_type="all_season",
        first_name="Dana",
        phone="+16135550142",
        email="dana@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=now,
        is_demo=is_demo,
    )
    session.add(lead)
    session.flush()
    return lead


def test_reassigning_after_gone_resets_token_and_lets_second_shop_reply_and_see_portal(client, session):
    shop_a = _make_shop(session, name="Gone First Shop")
    shop_b = _make_shop(session, name="Rescue Second Shop")
    offer_a = _make_offer(session, shop_a, cents=50000)
    offer_b = _make_offer(session, shop_b, cents=54000)
    token_b = intake.issue_token(session, shop_b)
    lead = _make_lead(session)

    assert client.post(
        f"/api/admin/leads/{lead.id}/assign",
        json={"shop_id": str(shop_a.id), "offer_id": str(offer_a.id)},
        headers=ADMIN,
    ).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", json={}, headers=ADMIN).status_code == 200
    session.refresh(lead)
    old_token = lead.ask_reply_token
    assert old_token

    assert client.post(
        f"/api/public/shop-reply/{old_token}/answer",
        json={"outcome": "unavailable", "note": "Sold out."},
    ).status_code == 200

    # Reassign to Shop B: Shop A's token and gone state must be cleared cleanly.
    reassigned = client.post(
        f"/api/admin/leads/{lead.id}/assign",
        json={"shop_id": str(shop_b.id), "offer_id": str(offer_b.id)},
        headers=ADMIN,
    )
    assert reassigned.status_code == 200, reassigned.text
    session.refresh(lead)
    assert lead.assigned_shop_id == shop_b.id
    assert lead.shop_confirmation is None
    assert lead.shop_alert_sent_at is None
    assert lead.ask_reply_token is None
    assert client.get(f"/api/public/shop-reply/{old_token}").status_code == 404

    # Asking Shop B issues a new token, surfaces on Shop B's /shop/{token}, and accepts Yes cleanly.
    assert client.post(f"/api/admin/leads/{lead.id}/ask", json={}, headers=ADMIN).status_code == 200
    session.refresh(lead)
    new_token = lead.ask_reply_token
    assert new_token and new_token != old_token

    # The cleared answer must be SQL NULL, not JSON null, or the counter page's `IS NULL` filter
    # reads a reset lead as already answered and never shows it.
    portal_b = client.get(f"/api/shop/{token_b}").json()
    assert len(portal_b["pending_requests"]) == 1
    assert portal_b["pending_requests"][0]["id"] == str(lead.id)

    reply_state = client.get(f"/api/public/shop-reply/{new_token}").json()
    assert reply_state["state"] == "open" and reply_state["can_answer"] is True

    confirm_res = client.post(
        f"/api/public/shop-reply/{new_token}/answer",
        json={"outcome": "confirmed"},
    )
    assert confirm_res.status_code == 200, confirm_res.text
    assert confirm_res.json()["answer"]["counts_as_confirmation"] is True


def test_phone_ask_records_shop_id_and_counts_in_receipt_and_terms_expose_founding_flag(client, session):
    shop = _make_shop(session, email="")
    offer = _make_offer(session, shop)
    token = intake.issue_token(session, shop)
    lead = _make_lead(session)

    assert client.post(
        f"/api/admin/leads/{lead.id}/assign",
        json={"shop_id": str(shop.id), "offer_id": str(offer.id)},
        headers=ADMIN,
    ).status_code == 200
    assert client.post(
        f"/api/admin/leads/{lead.id}/ask",
        json={"how": "phone"},
        headers=ADMIN,
    ).status_code == 200

    ev = session.scalar(
        select(LeadEvent).where(LeadEvent.lead_id == lead.id, LeadEvent.event_type == "shop_asked_by_operator")
    )
    assert ev is not None
    assert ev.payload.get("shop_id") == str(shop.id)
    assert ev.payload.get("shop_name") == shop.name

    shop_view = client.get(f"/api/shop/{token}").json()
    assert shop_view["week"]["asked"] == 1
    assert shop_view["terms"]["founding_partner"] is False


def test_alternative_answer_surfaces_in_desk_and_excludes_chase_digest_and_nudge_and_counts_in_metrics(session):
    now = datetime.now(timezone.utc)
    shop = _make_shop(session)
    _make_offer(session, shop, cents=50000)
    lead = _make_lead(session)
    routing.assign(session, lead, str(shop.id))
    routing.mark_asked(session, lead, "phone")
    lead.shop_alert_sent_at = now - timedelta(hours=30)
    routing.record_answer(session, lead, {"outcome": "alternative", "note": "Have Bridgestone for $560 all-in"})
    session.flush()

    day = desk.today(session)
    assert day["counts"]["chase"] == 0
    assert all(item["lead_id"] != str(lead.id) for item in day["awaiting_shop"])
    assert day["counts"]["alternatives"] == 1
    assert day["alternatives"][0]["lead_id"] == str(lead.id)

    assert all(item.id != lead.id for item in emails._waiting(session, now))
    assert all(item.id != lead.id for item in nudges._waiting_leads(session, shop, now))

    f = metrics.funnel(session, days=7)
    stages = {s["key"]: s["count"] for s in f["stages"]}
    assert stages["asked"] == 1 and stages["responded"] == 1 and stages["confirmed"] == 0


def test_all_cities_desk_view_enforces_turn_rotation(session):
    busy = _make_shop(session, name="Busy Same Price")
    quiet = _make_shop(session, name="Quiet Same Price")
    _make_offer(session, busy, cents=51000)
    _make_offer(session, quiet, cents=51000)
    for _ in range(3):
        _make_lead(session, status="matched").assigned_shop_id = busy.id
    fresh = _make_lead(session)
    session.flush()

    q = relay.queue(session, city_slug=None)
    row = next(w for w in q["waiting"] if w["lead_id"] == str(fresh.id))
    assert row["recommended"]["shop_id"] == str(quiet.id)


def test_shop_history_surfaces_driver_no_show_and_alternative_offered(session):
    shop = _make_shop(session)
    lead = _make_lead(session, status="lost")
    lead.assigned_shop_id = shop.id
    session.add(LeadEvent(lead_id=lead.id, event_type="shop_alternative_offered", actor="shop", payload={}))
    session.add(LeadEvent(lead_id=lead.id, event_type="driver_no_show", actor="operator", payload={}))
    session.flush()

    h = shop_history.history(session, shop)
    types = [e["type"] for e in h["activity"]]
    assert "shop_alternative_offered" in types
    assert "driver_no_show" in types


def test_demo_shop_propagates_is_demo_through_leads_quotes_and_visits(client, session):
    demo_shop = _make_shop(session, name="Demo Propagation Tire", is_demo=True)
    _make_offer(session, demo_shop, is_demo=True)
    lead_res = client.post(
        "/api/public/leads",
        json={
            "idempotency_key": str(uuid.uuid4()),
            "city": "ottawa",
            "need": "buy_4",
            "vehicle": {"tire_size": SIZE},
            "contact": {
                "first_name": "Sam",
                "email": "demo-prop@example.com",
                "preferred_contact_method": "email",
                "consent": True,
            },
            "attribution": {"source": "shop_link", "shop": demo_shop.slug},
        },
    )
    assert lead_res.status_code == 201, lead_res.text
    lead = session.scalars(select(Lead).where(Lead.email == "demo-prop@example.com")).one()
    assert lead.is_demo is True

    # Even if a non-demo lead is assigned to a demo shop, quotes and installs stay flagged is_demo=True.
    plain_lead = _make_lead(session, is_demo=False)
    routing.assign(session, plain_lead, str(demo_shop.id))
    routing.mark_asked(session, plain_lead, "phone")
    routing.record_answer(
        session,
        plain_lead,
        {"outcome": "confirmed", "price_all_in_cents": 54000, "appointment_at": appointments.iso()},
    )
    q_res = client.post(f"/api/admin/leads/{plain_lead.id}/quote", headers=ADMIN, json={})
    assert q_res.status_code == 200
    quote_id = uuid.UUID(q_res.json()["current_quote"]["id"])
    assert session.get(Quote, quote_id).is_demo is True

    assert client.post(f"/api/admin/quotes/{quote_id}/accept", headers=ADMIN, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{plain_lead.id}/booking", headers=ADMIN, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{plain_lead.id}/visit", headers=ADMIN, json={"came": True, "early_override": True, "note": "Test: driver arrived early"}).status_code == 200
    install = session.scalar(select(Install).where(Install.lead_id == plain_lead.id))
    assert install is not None and install.is_demo is True


def test_rack_drop_excludes_expired_zero_capacity_and_production_demo_offers(session, monkeypatch):
    zero_cap = _make_shop(session, capacity=0)
    _make_offer(session, zero_cap)
    assert audience._active_shop_offers(session, zero_cap) == []

    normal = _make_shop(session, capacity=3)
    _make_offer(session, normal, valid_days=-1)
    assert audience._active_shop_offers(session, normal) == []

    demo_shop = _make_shop(session, capacity=3, is_demo=True)
    _make_offer(session, demo_shop, is_demo=True)
    monkeypatch.setattr(app_settings, "APP_ENV", "production")
    assert audience._active_shop_offers(session, demo_shop) == []


def test_seo_size_page_filters_at_db_level_past_40_city_offers(session):
    ottawa = _city(session, "ottawa")
    ottawa.public_listing_enabled = True
    now = datetime.now(timezone.utc)
    ottawa.launch_status = "live"
    ottawa.launch_approved_by = "operator"
    ottawa.launch_approved_at = now
    ottawa.launched_at = now
    ottawa.seo_indexable = True

    shop = _make_shop(session, city_slug="ottawa")
    # Seed 45 cheaper offers of other sizes so an unfiltered 40-row city cap would drop 255/55R20.
    for idx in range(45):
        _make_offer(session, shop, size=f"2{10 + idx}/55R16", cents=20000 + idx)
    _make_offer(session, shop, size="255/55R20", cents=99000)
    session.flush()

    meta = seo.metadata_for_path(session, "/ottawa/tires/255-55r20")
    assert meta["json_ld"]["mainEntity"]["numberOfItems"] == 1


def test_checkin_price_changed_on_completed_lead_flags_discrepancy_and_scheduler_can_run_checkins(client, session):
    shop = _make_shop(session)
    lead = _make_lead(session, status="completed")
    lead.assigned_shop_id = shop.id
    lead.released_at = datetime.now(timezone.utc) - timedelta(hours=30)
    lead.arrival_reference = "T4T-CHK01"
    lead.checkin_token = "checkin-token-ag0264"
    session.flush()

    res = client.post(
        "/api/public/checkin/checkin-token-ag0264",
        json={"response": "price_changed", "note": "Added $40 shop fee"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["discrepancy_flagged"] is True
    events = {
        e.event_type
        for e in session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    }
    assert "driver_reported_price_discrepancy" in events

    _user, sched_tok = adminauth.create(session, "Checkin Runner", "scheduler", created_by="test")
    session.flush()
    sched_res = client.post(
        "/api/admin/checkins/run?confirm=false",
        headers={"Authorization": f"Bearer {sched_tok}"},
    )
    assert sched_res.status_code == 200, sched_res.text
