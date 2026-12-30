"""Regression tests for the shop-journey conversion fixes.

Each test pins one gap from the audit that had a code fix, so a later change cannot quietly reopen it:

- S1  a declined application now hears why, instead of permanent silence
- S2  the daily digest raises its hand for pending applications and names the oldest with its age
- S3  a second location of the same business is no longer swallowed as a duplicate
- S4  a shop that posted a price but never activated is told its price is not showing
- S5  one shared freshness sentence, so the two welcome-to-the-funnel emails cannot disagree
- S6  publishing a price emails the shop, and the digest names the oldest draft
- S10 the weekly receipt asks for a missing photo, and never claims "ranking"
- S12 the application count is the real queue, and the list can page oldest-first
- zero capacity blocks a booking; unset capacity does not; an override is honoured
- a DST day counts bookings on the correct local day
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import appointments  # noqa: E402
import emails  # noqa: E402
import intake  # noqa: E402
import nudges  # noqa: E402
import offers as offer_rules  # noqa: E402
import quotes as quote_rules  # noqa: E402
import receipt  # noqa: E402
import server  # noqa: E402
import shop_apply  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import (City, EmailMessage, Lead, Quote, Shop, ShopApplication,  # noqa: E402
                    ShopOffer)

TOKEN = "conversion-gap-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
SIZE = "225/45R17"
TORONTO = ZoneInfo("America/Toronto")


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
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, status="onboarding", capacity=4, email="shop@example.com",
              address="12 Main St W", name=None, nudge_opt_in=True, slug="hamilton"):
    shop = Shop(city_id=city(session, slug).id, name=name or f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status=status, email=email, address=address,
                install_capacity_per_day=capacity, sells_used_tires=True,
                nudge_opt_in=nudge_opt_in)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, status="active", confirmed_days_ago=0, created_days_ago=0,
               cents=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status=status,
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=now - timedelta(days=confirmed_days_ago),
        price_week_start=offer_rules.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    if created_days_ago:
        offer.created_at = now - timedelta(days=created_days_ago)
        session.flush()
    return offer


def make_application(session, business="Steel City Racks", email="samira@example.com",
                     address="220 Barton St E", status="pending", age_days=0, notes=None):
    app = ShopApplication(business_name=business, contact_name="Samira", email=email,
                          address=address, city_name="Hamilton", region="ON", status=status,
                          notes=notes)
    session.add(app)
    session.flush()
    if age_days:
        app.created_at = datetime.now(timezone.utc) - timedelta(days=age_days)
        session.flush()
    return app


def email_rows(session, kind):
    return session.scalars(select(EmailMessage).where(EmailMessage.kind == kind)).all()


# --------------------------------------------------------------------------------- S1 decline
def test_a_declined_application_is_told_why(client, session):
    app = make_application(session)
    response = client.post(f"/api/admin/shop-applications/{app.id}/decline",
                           json={"notes": "We could not confirm a tire installer at that address."},
                           headers=AUTH)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["application"]["status"] == "declined"
    assert body["declined_email"] is not None

    sent = email_rows(session, "shop_application_declined")
    assert len(sent) == 1
    assert sent[0].to_address == "samira@example.com"
    # The operator's reason is the one detail that could turn a decline into a later yes. It must travel.
    assert "could not confirm a tire installer" in sent[0].body
    # And it must leave the door open rather than read as a permanent no.
    assert "not a permanent no" in sent[0].body.lower()


# --------------------------------------------------------------------------------- S2 digest
def test_the_digest_raises_its_hand_for_pending_applications(client, session):
    make_application(session, business="Oldest Applicant", age_days=5)
    make_application(session, business="Newer Applicant", email="new@example.com", age_days=1)

    digest = emails.digest_text(session)
    assert digest["pending_applications"] == 2
    assert "2 shop applications waiting for review" in digest["text"]
    # Named, with its age, so the line is a task and not an anonymous count.
    assert "Oldest Applicant" in digest["text"]
    assert "5 days old" in digest["text"]
    assert "/admin/prospects" in digest["text"]


# --------------------------------------------------------------------------------- S3 dedup
def test_a_second_location_of_the_same_business_is_not_swallowed(client, session):
    first = {"business_name": "Twin Racks", "email": "owner@twinracks.example",
             "city_name": "Hamilton", "region": "ON", "address": "1 First St"}
    second = dict(first, address="900 Second St")

    a = client.post("/api/public/shop-apply", json=first)
    b = client.post("/api/public/shop-apply", json=second)
    assert a.status_code == 201, a.text
    assert b.status_code == 201, b.text
    # Different address means a different location, so it is a new application, not a duplicate.
    assert a.json()["application"]["id"] != b.json()["application"]["id"]
    assert shop_apply.count_applications(session, status="pending") == 2


def test_the_same_location_is_still_deduplicated(client, session):
    payload = {"business_name": "One Rack", "email": "owner@onerack.example",
               "city_name": "Hamilton", "region": "ON", "address": "5 Same St"}
    a = client.post("/api/public/shop-apply", json=payload)
    b = client.post("/api/public/shop-apply", json=payload)
    # The repeat is acknowledged (200) rather than newly created (201); the identity is the same row.
    assert a.status_code == 201 and b.status_code == 200, (a.text, b.text)
    assert a.json()["application"]["id"] == b.json()["application"]["id"]
    assert shop_apply.count_applications(session, status="pending") == 1


# --------------------------------------------------------------------------- S4 price not showing
def test_a_shop_that_posted_a_price_but_never_activated_is_told(session):
    # Onboarding, a price exists, but it is not fresh, so nothing of theirs is visible.
    shop = make_shop(session, status="onboarding", capacity=4)
    make_offer(session, shop, status="active", confirmed_days_ago=10, created_days_ago=3)

    plan = nudges.nudges_due(session)
    entry = next((d for d in plan["due"] if d["shop_id"] == str(shop.id)), None)
    assert entry is not None, plan["skipped"]
    assert entry["kind"] == "price_not_showing"
    assert entry["payload"]["reason"]


def test_an_active_shop_whose_price_lapsed_is_not_nagged_as_never_activated(session):
    # An active shop is the dormant/request_waiting triggers' job. This nudge is only for onboarding.
    shop = make_shop(session, status="active", capacity=4)
    make_offer(session, shop, status="active", confirmed_days_ago=20, created_days_ago=20)

    plan = nudges.nudges_due(session)
    entry = next((d for d in plan["due"] if d["shop_id"] == str(shop.id)), None)
    assert entry is None or entry["kind"] != "price_not_showing"


# --------------------------------------------------------------------------------- S5 freshness
def test_both_funnel_emails_share_one_freshness_sentence(session):
    shop = make_shop(session)
    intake.issue_token(session, shop)
    app = make_application(session)

    welcome = emails.shop_welcome(session, shop)
    received = emails.shop_application_received(session, app)
    assert welcome and received

    welcome_body = session.get(EmailMessage, uuid.UUID(welcome["id"])).body
    received_body = session.get(EmailMessage, uuid.UUID(received["id"])).body
    assert emails.FRESHNESS_WEEKLY_SENTENCE in welcome_body
    assert emails.FRESHNESS_WEEKLY_SENTENCE in received_body


# --------------------------------------------------------------------------------- S6 publish
def test_publishing_a_price_tells_the_shop_it_is_showing(client, session):
    shop = make_shop(session, status="active", capacity=5)
    offer = make_offer(session, shop, status="draft")

    response = client.post(f"/api/admin/offers/{offer.id}/publish", headers=AUTH)
    assert response.status_code == 200, response.text
    sent = email_rows(session, "shop_offer_published")
    assert len(sent) == 1
    assert "now showing" in sent[0].body.lower()


def test_the_digest_names_the_oldest_draft(client, session):
    shop = make_shop(session, status="active", name="Draft Holder")
    offer = make_offer(session, shop, status="draft")
    offer.created_at = datetime.now(timezone.utc) - timedelta(days=4)
    session.flush()

    digest = emails.digest_text(session)
    assert digest["drafts"] == 1
    assert "Draft Holder" in digest["text"]
    assert "4 days old" in digest["text"]


# --------------------------------------------------------------------------------- S10 receipt
def test_the_receipt_asks_for_a_missing_photo(session):
    shop = make_shop(session, status="active", capacity=4)
    make_offer(session, shop, status="active", confirmed_days_ago=0)
    text = receipt.receipt_text(session, shop)["text"]
    assert "no photo" in text.lower()


def test_the_receipt_never_promises_a_ranking_boost(session):
    shop = make_shop(session, status="active", capacity=4)
    body = {
        "still_open": 0, "answer_rate_pct": 40,
        "listed": {"prices": 1, "needs_confirmation": 0},
    }
    line = receipt.ask_line(body, shop)
    assert "ranking" not in line.lower()
    assert "drivers sooner" in line.lower()


# --------------------------------------------------------------------------------- S12 counts
def test_the_application_count_is_the_real_queue_not_one_page(session):
    for i in range(3):
        make_application(session, business=f"Shop {i}", email=f"shop{i}@example.com",
                         address=f"{i} Main St")
    page = shop_apply.list_applications(session, status="pending", limit=2)
    assert len(page) == 2
    # The count must be the table, not the returned slice.
    assert shop_apply.count_applications(session, status="pending") == 3


def test_the_application_list_can_page_oldest_first(session):
    old = make_application(session, business="Older", age_days=10)
    make_application(session, business="Newer", email="newer@example.com", age_days=1)
    rows = shop_apply.list_applications(session, status="pending", order="oldest")
    assert rows[0]["business_name"] == "Older"
    assert rows[0]["id"] == str(old.id)


# ------------------------------------------------------------------------------------- booking
def _ask_and_confirm(client, session, lead, price=56000):
    assert client.post(f"/api/admin/leads/{lead.id}/assign", headers=AUTH, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", headers=AUTH, json={}).status_code == 200
    appt = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=2)
    appt = appt.astimezone(TORONTO).replace(hour=10, minute=0).astimezone(timezone.utc)
    response = client.post(f"/api/admin/leads/{lead.id}/availability", headers=AUTH,
                           json={"outcome": "confirmed", "price_all_in_cents": price,
                                 "appointment_at": appt.isoformat()})
    assert response.status_code == 200, response.text


def _ready_to_book(client, session, capacity):
    shop = make_shop(session, status="active", capacity=capacity)
    make_offer(session, shop)
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="new",
                requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=offer_rules.normalize_size(SIZE), tire_type="all_season",
                first_name="Dana", phone="+16135550142", email="dana@example.com",
                preferred_contact_method="text", consent_given=True,
                consent_text="I agree.", consent_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    _ask_and_confirm(client, session, lead)
    quote = client.post(f"/api/admin/leads/{lead.id}/quote", headers=AUTH).json()["current_quote"]
    assert client.post(f"/api/admin/quotes/{quote['id']}/accept", headers=AUTH).status_code == 200
    return shop, lead


def test_unset_capacity_requires_a_recorded_shop_confirmation(client, session):
    # Unknown is not permission: the desk can still book, but only as an attested, noted override.
    _, lead = _ready_to_book(client, session, capacity=None)
    blocked = client.post(f"/api/admin/leads/{lead.id}/booking", headers=AUTH)
    assert blocked.status_code == 409, blocked.text
    assert "zero or unknown recorded capacity" in blocked.json()["detail"]

    booked = client.post(f"/api/admin/leads/{lead.id}/booking", headers=AUTH, json={
        "override_capacity": True, "shop_confirmed_capacity": True,
        "note": "Counter confirmed this specific visit.",
    })
    assert booked.status_code == 200, booked.text


def test_explicit_zero_capacity_requires_the_same_confirmation(client, session):
    _, lead = _ready_to_book(client, session, capacity=0)
    blocked = client.post(f"/api/admin/leads/{lead.id}/booking", headers=AUTH)
    assert blocked.status_code == 409, blocked.text
    assert "zero or unknown recorded capacity" in blocked.json()["detail"]


def test_an_incomplete_override_is_refused(client, session):
    _, lead = _ready_to_book(client, session, capacity=0)
    # A bare flag is not a shop confirmation; the note and attestation are what make it auditable.
    response = client.post(f"/api/admin/leads/{lead.id}/booking", headers=AUTH,
                           json={"override_capacity": True})
    assert response.status_code == 409, response.text


# ------------------------------------------------------------------------------------------ DST
def _booked_quote(session, shop, lead, local_appointment):
    session.add(Quote(
        lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex,
        status="accepted", package_type="set_of_4", tire_count=4, brand="Michelin",
        condition="new", tire_size=SIZE, price_all_in_cents=50000,
        appointment_at=local_appointment.astimezone(timezone.utc),
    ))
    lead.status = "booked"
    lead.assigned_shop_id = shop.id
    session.flush()


def test_a_booking_on_the_next_local_day_is_not_counted_on_a_dst_day(session):
    """Spring forward (2026-03-08 in Toronto) is a 23-hour day; adding 24 hours overran into the 9th."""
    shop = make_shop(session, status="active", capacity=4)
    lead_a = Lead(idempotency_key=str(uuid.uuid4()), status="new", requested_city_id=city(session).id,
                  need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE,
                  tire_type="all_season", first_name="A", email="a@example.com",
                  consent_given=True, consent_text="ok", consent_at=datetime.now(timezone.utc))
    lead_b = Lead(idempotency_key=str(uuid.uuid4()), status="new", requested_city_id=city(session).id,
                  need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE,
                  tire_type="all_season", first_name="B", email="b@example.com",
                  consent_given=True, consent_text="ok", consent_at=datetime.now(timezone.utc))
    session.add_all([lead_a, lead_b])
    session.flush()

    # Noon on the DST Sunday, and half past midnight at the start of the next local day.
    _booked_quote(session, shop, lead_a, datetime(2026, 3, 8, 12, 0, tzinfo=TORONTO))
    _booked_quote(session, shop, lead_b, datetime(2026, 3, 9, 0, 30, tzinfo=TORONTO))

    counted = quote_rules.booked_count_for_day(
        session, shop.id, datetime(2026, 3, 8, 12, 0, tzinfo=TORONTO))
    assert counted == 1  # the 9th's 00:30 must not be pulled back onto the 8th


# --------------------------------------------------------------------------- "you are live" copy
def test_a_shop_activated_in_an_open_city_is_told_it_is_showing(session):
    shop = make_shop(session, status="active", capacity=4)
    make_offer(session, shop, status="active")
    emails.shop_went_live(session, shop)
    message = session.scalars(
        select(EmailMessage).where(EmailMessage.kind == "shop_went_live")
    ).one()
    assert "showing on Tires4Today" in message.subject
    assert "can now see" in message.body
