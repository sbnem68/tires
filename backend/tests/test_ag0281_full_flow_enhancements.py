"""AG-0281 tests: Desk blind-spot closure, multi-timezone accuracy, open-bay priority, referral statements & convert details."""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import agent_ops  # noqa: E402
import desk  # noqa: E402
import intake  # noqa: E402
import offers  # noqa: E402
import quotes  # noqa: E402
import referrals  # noqa: E402
import server  # noqa: E402
import shop_reply  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, Install, Lead, LeadEvent, Prospect, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "225/65R17"
ADMIN = {"Authorization": "Bearer ag0281-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "ag0281-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("ADMIN_EMAIL", "desk@tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def _city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def _make_shop(session, city_obj=None, slug=None, capacity=4, status="active",
               email="counter@shop.test", payment_email=None):
    c = city_obj or _city(session)
    shop = Shop(
        city_id=c.id,
        name=f"AG0281 Shop {slug or uuid.uuid4().hex[:6]}",
        slug=slug or f"ag0281-{uuid.uuid4().hex[:8]}",
        status=status,
        is_demo=False,
        address="100 Main St",
        postal_code="L8P 1A1",
        phone="9055550101",
        email=email,
        payment_email=payment_email,
        install_capacity_per_day=capacity,
        sells_used_tires=True,
    )
    session.add(shop)
    session.flush()
    return shop


def _make_offer(session, shop, cents=54000, status="active", size=SIZE):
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
        status=status,
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now if status == "active" else None,
        price_week_start=offers.week_start(now) if status == "active" else None,
        confirmed_via="admin" if status == "active" else None,
        includes_tires=True,
        includes_mounting=True,
        includes_balancing=True,
        includes_disposal=True,
        includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def _make_lead(session, city_obj=None, **kw):
    c = city_obj or _city(session)
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        status=kw.pop("status", "quoted"),
        requested_city_id=c.id,
        need_type=kw.pop("need_type", "buy_4"),
        tire_size=kw.pop("tire_size", SIZE),
        tire_size_normalized=kw.pop("tire_size_normalized", SIZE),
        tire_type="all_season",
        budget="600_800",
        urgency="this_week",
        email=kw.pop("email", "driver@example.com"),
        phone=kw.pop("phone", None),
        preferred_contact_method=kw.pop("preferred_contact_method", "email"),
        consent_given=True,
        consent_text="Yes",
        consent_at=now,
        is_demo=kw.pop("is_demo", False),
        **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def _make_quote(session, lead, shop, offer=None, status="sent", cents=54000, appointment_at=None):
    now = datetime.now(timezone.utc)
    q = Quote(
        lead_id=lead.id,
        shop_id=shop.id,
        offer_id=offer.id if offer else None,
        public_token=f"qtok_{uuid.uuid4().hex}",
        status=status,
        package_type="set_of_4",
        tire_count=4,
        brand=offer.brand if offer else "Michelin",
        condition="new",
        tire_size=lead.tire_size or SIZE,
        price_all_in_cents=cents,
        appointment_at=appointment_at,
        sent_at=now if status in ("sent", "accepted") else None,
        accepted_at=now if status == "accepted" else None,
        expires_at=now + timedelta(hours=72),
        is_demo=False,
    )
    session.add(q)
    session.flush()
    return q


def test_accept_from_link_alerts_desk_records_timing_and_surfaces_in_accepted_to_book(client, session):
    shop = _make_shop(session)
    offer = _make_offer(session, shop)
    lead = _make_lead(session, assigned_shop_id=shop.id)
    q = _make_quote(session, lead, shop, offer=offer, status="sent")

    res = client.post(f"/api/public/quotes/{q.public_token}/accept", json={"timing_note": "Tomorrow morning"})
    assert res.status_code == 200, res.text
    assert res.json()["quote"]["accepted"] is True

    alert = session.scalar(
        select(EmailMessage).where(EmailMessage.kind == "admin_quote_accepted", EmailMessage.lead_id == lead.id)
    )
    assert alert is not None
    assert "Tomorrow morning" in alert.body

    day = client.get("/api/admin/desk", headers=ADMIN).json()
    assert day["counts"]["accepted_to_book"] >= 1
    row = next(i for i in day["accepted_to_book"] if i["lead_id"] == str(lead.id))
    assert row["timing_note"] == "Tomorrow morning"
    assert "Book & release" in day["headline"]


def test_phone_only_draft_quote_surfaces_in_desk_phone_quotes(client, session):
    shop = _make_shop(session)
    offer = _make_offer(session, shop)
    now = datetime.now(timezone.utc)
    lead = _make_lead(
        session,
        status="matched",
        assigned_shop_id=shop.id,
        email=None,
        phone="9055550199",
        preferred_contact_method="text",
        shop_confirmed_at=now - timedelta(minutes=20),
        shop_confirmation={"outcome": "confirmed", "price_all_in_cents": 54000},
    )
    _make_quote(session, lead, shop, offer=offer, status="draft")

    day = client.get("/api/admin/desk", headers=ADMIN).json()
    assert day["counts"]["phone_quotes"] >= 1
    row = next(i for i in day["phone_quotes"] if i["lead_id"] == str(lead.id))
    assert row["contact_method"] == "text"


def test_past_due_booked_visit_and_checkin_discrepancy_surface_in_visits_to_reconcile(client, session):
    shop = _make_shop(session)
    offer = _make_offer(session, shop)
    now = datetime.now(timezone.utc)

    past_lead = _make_lead(
        session,
        status="booked",
        assigned_shop_id=shop.id,
        released_at=now - timedelta(hours=36),
        arrival_reference="T4T-8801",
    )
    _make_quote(session, past_lead, shop, offer=offer, status="accepted", appointment_at=now - timedelta(hours=18))

    flag_lead = _make_lead(
        session,
        status="completed",
        assigned_shop_id=shop.id,
        released_at=now - timedelta(hours=30),
        arrival_reference="T4T-8802",
        checkin_response="price_changed",
        checkin_note="Counter added $40 for stems.",
    )
    _make_quote(session, flag_lead, shop, offer=offer, status="accepted", appointment_at=now - timedelta(hours=24))

    day = client.get("/api/admin/desk", headers=ADMIN).json()
    ids = [item["lead_id"] for item in day["visits_to_reconcile"]]
    assert str(past_lead.id) in ids
    assert str(flag_lead.id) in ids
    # Discrepancies must sort ahead of routine overdue visits.
    assert ids.index(str(flag_lead.id)) < ids.index(str(past_lead.id))


def test_multi_timezone_shop_reply_and_upcoming_visits_is_today(session):
    # At 16:30 UTC: 11:30 America/Toronto (today_morning cutoff 11 already passed),
    # but 09:30 America/Edmonton (today_morning cutoff 11 is still open!).
    moment = datetime(2026, 12, 29, 16, 30, tzinfo=timezone.utc)
    toronto_keys = [w["key"] for w in shop_reply.offered_windows(now=moment, tz_name="America/Toronto")]
    edmonton_keys = [w["key"] for w in shop_reply.offered_windows(now=moment, tz_name="America/Edmonton")]
    assert "today_morning" not in toronto_keys
    assert "today_morning" in edmonton_keys

    # At 01:00 UTC Dec 30 (= 8:00 PM EST Dec 29 in Hamilton / America/Toronto),
    # an appointment at 22:00 UTC Dec 29 (= 5:00 PM EST Dec 29) is STILL today locally.
    shop = _make_shop(session)
    offer = _make_offer(session, shop)
    evening_utc = datetime(2026, 12, 30, 1, 0, tzinfo=timezone.utc)
    appt_utc = datetime(2026, 12, 29, 22, 0, tzinfo=timezone.utc)
    lead = _make_lead(
        session,
        status="booked",
        assigned_shop_id=shop.id,
        released_at=datetime(2026, 12, 29, 15, 0, tzinfo=timezone.utc),
        arrival_reference="T4T-7711",
    )
    _make_quote(session, lead, shop, offer=offer, status="accepted", appointment_at=appt_utc)
    visits = intake.upcoming_visits_for_shop(session, shop, now=evening_utc)
    mine = next(v for v in visits if v["lead_id"] == str(lead.id))
    assert mine["is_today"] is True


def test_public_offers_includes_has_open_bay_today_without_leaking_identity(client, session):
    shop_open = _make_shop(session, slug="ag0281-open", capacity=3)
    shop_full = _make_shop(session, slug="ag0281-full", capacity=1)
    o_open = _make_offer(session, shop_open, cents=56000)
    o_full = _make_offer(session, shop_full, cents=52000)

    now = datetime.now(timezone.utc)
    booked_lead = _make_lead(session, status="booked", assigned_shop_id=shop_full.id, released_at=now)
    _make_quote(session, booked_lead, shop_full, offer=o_full, status="accepted", appointment_at=now)

    res = client.get(f"/api/public/offers?city=hamilton&need=buy_4_tires&size={SIZE}")
    assert res.status_code == 200, res.text
    by_id = {item["id"]: item for item in res.json()["offers"]}
    assert by_id[str(o_open.id)]["has_open_bay_today"] is True
    assert by_id[str(o_full.id)]["has_open_bay_today"] is False
    assert by_id[str(o_open.id)]["shop_identity_hidden"] is True
    assert by_id[str(o_open.id)]["shop_slug"] is None


def test_referral_statement_send_and_bulk_week_paid(client, session, monkeypatch):
    monkeypatch.setenv("REFERRAL_PAYMENT_INSTRUCTIONS", "Interac e-Transfer to billing@tires4today.ca")
    shop = _make_shop(session, payment_email="ap@shop.test")
    offer = _make_offer(session, shop)
    lead = _make_lead(session, status="completed", assigned_shop_id=shop.id)
    q = _make_quote(session, lead, shop, offer=offer, status="accepted")
    week_monday = datetime(2026, 12, 21, tzinfo=timezone.utc).date()
    install = Install(
        lead_id=lead.id,
        quote_id=q.id,
        shop_id=shop.id,
        package_type="set_of_4",
        tire_size=SIZE,
        install_value_cents=54000,
        referral_fee_cents=3500,
        completed_at=datetime(2026, 12, 22, 14, 0, tzinfo=timezone.utc),
        statement_week_start=week_monday,
        payment_status="pending",
        is_demo=False,
    )
    session.add(install)
    session.flush()

    send_res = client.post(
        "/api/admin/referrals/statement/send",
        headers=ADMIN,
        json={"shop_id": str(shop.id), "week": week_monday.isoformat()},
    )
    assert send_res.status_code == 200, send_res.text
    assert send_res.json()["sent_to"] == "ap@shop.test"
    msg = session.scalar(
        select(EmailMessage).where(EmailMessage.kind == "shop_statement", EmailMessage.shop_id == shop.id)
    )
    assert msg is not None

    paid_res = client.post(
        "/api/admin/referrals/statement/paid",
        headers=ADMIN,
        json={"shop_id": str(shop.id), "week": week_monday.isoformat()},
    )
    assert paid_res.status_code == 200, paid_res.text
    assert paid_res.json()["updated"] == 1
    session.refresh(install)
    assert install.payment_status == "paid"


def test_prospect_convert_persists_counter_contact_name(client, session):
    c = _city(session)
    prospect = Prospect(
        city_id=c.id,
        business_name="Call Details Tire Co",
        phone="9055550177",
        address="55 King St",
        contact_status="interested",
    )
    session.add(prospect)
    session.flush()

    res = client.post(
        f"/api/admin/prospects/{prospect.id}/convert",
        headers=ADMIN,
        json={"counter_contact_name": "Maya Patel", "email": "maya@calldetails.test", "installs_per_day": 6},
    )
    assert res.status_code == 200, res.text
    shop_payload = res.json()["shop"]
    assert shop_payload["counter_contact_name"] == "Maya Patel"
    assert shop_payload["install_capacity_per_day"] == 6


def test_agent_briefing_surfaces_pending_draft_offers(client, session):
    shop = _make_shop(session)
    _make_offer(session, shop, status="draft")
    res = client.get("/api/admin/agent/briefing", headers=ADMIN)
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["counts"]["pending_draft_offers"] >= 1
    assert any(item["shop_id"] == str(shop.id) for item in data["pending_draft_offers"])
