"""Came, or did not come.

Until this slice a booked lead that installed and a booked lead that never showed were the same row in
the database, so the shop could not tell a tire-kicker from a customer and the receipt counted bookings
as if they were money. These tests hold the four promises of the recording: it happens once, it only
happens after a booking, "came" creates the install and the referral by the shop's own terms, and a
no-show is counted out loud without inventing anything.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers  # noqa: E402
import receipt  # noqa: E402
import server  # noqa: E402
import visits  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer visit-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "visit-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, set_fee=4500, pair_fee=2250):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com",
                referral_fee_set_cents=set_fee, referral_fee_pair_cents=pair_fee)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True)
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, status="booked", name="Dana", email="dana@example.com",
              phone="+16135550142"):
    lead = Lead(idempotency_key=str(uuid.uuid4()), status=status,
                requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name=name,
                email=email, phone=phone, preferred_contact_method="email", consent_given=True,
                consent_text="ok", consent_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    return lead


def make_quote(session, lead, shop, package_type="set_of_4", tire_count=4, cents=52000,
               status="accepted"):
    now = datetime.now(timezone.utc)
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status=status,
                  package_type=package_type, tire_count=tire_count, brand="Michelin",
                  condition="new", tire_size=SIZE, price_all_in_cents=cents, sent_at=now,
                  expires_at=now + timedelta(hours=72), accepted_at=now,
                  appointment_at=now + timedelta(hours=20))
    session.add(quote)
    session.flush()
    lead.assigned_shop_id = shop.id
    session.flush()
    return quote


def booked(session, slug=None, package_type="set_of_4", tire_count=4, cents=52000, **shop_kw):
    shop = make_shop(session, slug=slug, **shop_kw)
    make_offer(session, shop, cents=cents)
    lead = make_lead(session)
    # The booking is what the visit hangs off, so the event is written the way quotes.book writes it.
    session.add(LeadEvent(lead_id=lead.id, event_type="booking_confirmed", actor="operator",
                          payload={"shop_id": str(shop.id), "shop_name": shop.name}))
    session.flush()
    quote = make_quote(session, lead, shop, package_type=package_type, tire_count=tire_count,
                       cents=cents)
    return shop, lead, quote


def installs(session, lead):
    return session.query(Install).filter_by(lead_id=lead.id).all()


# --------------------------------------------------------------------------- came

def test_came_creates_the_install_the_shop_is_billed_for(client, session):
    shop, lead, quote = booked(session, slug="visit-came")

    body = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN).json()

    rows = installs(session, lead)
    assert len(rows) == 1
    row = rows[0]
    assert row.quote_id == quote.id and row.shop_id == shop.id
    assert row.install_value_cents == 52000  # defaults to what the driver actually paid
    assert row.referral_fee_cents == 4500     # the shop's own term for a set, not a percentage
    assert row.payment_status == "pending"
    assert row.statement_week_start == offers.week_start(datetime.now(timezone.utc))
    assert session.get(Lead, lead.id).status == "completed"

    assert body["can_record"] is False
    assert body["recorded"]["came"] is True
    assert body["recorded"]["label"] == visits.CAME_LABEL
    assert session.query(LeadEvent).filter_by(lead_id=lead.id,
                                             event_type=visits.CAME_EVENT).count() == 1


def test_a_pair_is_billed_at_the_pair_fee(client, session):
    shop, lead, quote = booked(session, slug="visit-pair", package_type="pair", tire_count=2,
                               cents=26000, set_fee=4500, pair_fee=2250)
    client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)
    row = installs(session, lead)[0]
    assert row.referral_fee_cents == 2250


def test_the_operator_can_correct_the_installed_value(client, session):
    shop, lead, quote = booked(session, slug="visit-value")
    client.post(f"/api/admin/leads/{lead.id}/visit",
                json={"came": True, "install_value_cents": 49900,
                      "note": "Shop adjusted the price at the counter"}, headers=ADMIN)
    row = installs(session, lead)[0]
    assert row.install_value_cents == 49900
    assert "adjusted the price" in (row.notes or "")


# --------------------------------------------------------------------------- did not come

def test_did_not_come_closes_the_lead_and_invents_nothing(client, session):
    shop, lead, quote = booked(session, slug="visit-noshow")

    body = client.post(f"/api/admin/leads/{lead.id}/visit",
                       json={"came": False, "note": "Rang, said next week"}, headers=ADMIN).json()

    assert installs(session, lead) == []
    fresh = session.get(Lead, lead.id)
    assert fresh.status == "lost"
    assert fresh.lost_reason == "Rang, said next week"
    assert body["recorded"]["came"] is False
    assert body["recorded"]["label"] == visits.NO_SHOW_LABEL
    event = session.query(LeadEvent).filter_by(lead_id=lead.id,
                                              event_type=visits.NO_SHOW_EVENT).one()
    assert event.payload["shop_id"] == str(shop.id)
    assert event.payload["quote_id"] == str(quote.id)


# --------------------------------------------------------------------------- the gates

def test_a_visit_cannot_be_recorded_before_it_is_booked(client, session):
    shop = make_shop(session, slug="visit-unbooked")
    lead = make_lead(session, status="quoted")
    make_quote(session, lead, shop)

    response = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)

    assert response.status_code == 409
    assert "booked" in response.json()["detail"]
    assert installs(session, lead) == []


def test_a_visit_is_recorded_once(client, session):
    shop, lead, quote = booked(session, slug="visit-once")
    first = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)
    second = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)

    assert first.status_code == 200
    assert second.status_code == 409
    assert "already recorded" in second.json()["detail"]
    assert len(installs(session, lead)) == 1


def test_the_body_must_say_came_or_not(client, session):
    shop, lead, quote = booked(session, slug="visit-body")
    response = client.post(f"/api/admin/leads/{lead.id}/visit", json={}, headers=ADMIN)
    assert response.status_code == 422
    assert "came" in response.json()["detail"]


# --------------------------------------------------------------------------- the receipt

def test_the_receipt_counts_came_and_did_not_come(client, session):
    shop = make_shop(session, slug="visit-receipt", set_fee=4500)
    make_offer(session, shop)

    came_lead = make_lead(session, name="Came")
    make_quote(session, came_lead, shop)
    client.post(f"/api/admin/leads/{came_lead.id}/visit", json={"came": True}, headers=ADMIN)

    gone_lead = make_lead(session, name="Gone", email="gone@example.com", phone="+16135550143")
    make_quote(session, gone_lead, shop)
    client.post(f"/api/admin/leads/{gone_lead.id}/visit", json={"came": False}, headers=ADMIN)

    body = receipt.shop_receipt(session, shop)
    assert body["installs"] == 1
    assert body["visits"] == {"recorded": 2, "came": 1, "did_not_come": 1, "show_rate_pct": 50}
    assert "1 booked driver did not come" in body["summary"]

    message = receipt.receipt_text(session, shop)
    assert "Of 2 booked drivers we checked up on, 1 came and 1 did not (50% came)" in message["text"]


def test_the_show_rate_is_unknown_rather_than_zero(client, session):
    """Nobody has told us yet is not the same sentence as nobody came."""
    shop, lead, quote = booked(session, slug="visit-unknown")
    body = receipt.shop_receipt(session, shop)
    assert body["visits"] == {"recorded": 0, "came": 0, "did_not_come": 0, "show_rate_pct": None}


def test_the_receipt_still_names_no_driver(client, session):
    shop, lead, quote = booked(session, slug="visit-private")
    client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": False}, headers=ADMIN)
    message = receipt.receipt_text(session, shop)
    for private in ("Dana", "dana@example.com", "+1613", "5550142"):
        assert private not in message["text"]
