"""Is the appointment still ahead, and does the desk know it.

The gap audit of 2026-12-29 observed the same thing twice on two future bookings: an appointment set
for 31 December could be recorded as "came" on 29 December, one click, no confirmation. The install
was stamped with today's date and the shop was billed for a visit that had not happened.

The answer chosen here is a fact plus a confirmation, not a hard time gate. A driver can genuinely
turn up before their slot, and a gate that refused every early record would refuse a real install -
the one thing this product is paid for. So `visits.appointment_schedule` reports whether the
appointment is still ahead and the desk asks the operator to say yes twice. These tests hold the
report, the wire that carries it, and the deliberate fact that recording early is still possible.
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
import server  # noqa: E402
import visits  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer visit-schedule-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "visit-schedule-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def booked(session, appointment_at):
    """A booked lead with an accepted quote, hung off a real active shop and offer."""
    now = datetime.now(timezone.utc)
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active", install_capacity_per_day=4,
                sells_used_tires=True, email="shop@example.com",
                referral_fee_set_cents=4500, referral_fee_pair_cents=2250)
    session.add(shop)
    session.flush()
    session.add(ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=52000, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True))
    session.flush()

    lead = Lead(idempotency_key=str(uuid.uuid4()), status="booked",
                requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name="Dana",
                email="dana@example.com", phone="+16135550142", preferred_contact_method="email",
                consent_given=True, consent_text="ok", consent_at=now, assigned_shop_id=shop.id)
    session.add(lead)
    session.flush()
    session.add(LeadEvent(lead_id=lead.id, event_type="booking_confirmed", actor="operator",
                          payload={"shop_id": str(shop.id), "shop_name": shop.name}))
    session.add(Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex,
                      status="accepted", package_type="set_of_4", tire_count=4, brand="Michelin",
                      condition="new", tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                      expires_at=now + timedelta(hours=72), accepted_at=now,
                      appointment_at=appointment_at))
    session.flush()
    return shop, lead


def test_an_appointment_still_ahead_is_reported_as_ahead(session):
    _, lead = booked(session, datetime.now(timezone.utc) + timedelta(days=2))

    schedule = visits.appointment_schedule(session, lead)

    assert schedule["appointment_in_future"] is True
    assert schedule["appointment_at"] is not None


def test_an_appointment_that_has_passed_is_not_reported_as_ahead(session):
    _, lead = booked(session, datetime.now(timezone.utc) - timedelta(hours=3))

    schedule = visits.appointment_schedule(session, lead)

    assert schedule["appointment_in_future"] is False


def test_the_desk_is_told_the_schedule_over_the_wire(client, session):
    # The API is where the screen gets this, so the fact has to survive serialisation.
    _, lead = booked(session, datetime.now(timezone.utc) + timedelta(days=2))

    body = client.get(f"/api/admin/leads/{lead.id}/visit", headers=ADMIN).json()

    assert body["appointment_in_future"] is True
    assert body["can_record"] is True


def test_a_past_appointment_is_still_recordable_without_asking(client, session):
    # The confirmation is the desk's, not the database's: an install recorded after the visit must
    # never need an override.
    _, lead = booked(session, datetime.now(timezone.utc) - timedelta(hours=3))

    body = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)

    assert body.status_code == 200
    assert len(session.query(Install).filter_by(lead_id=lead.id).all()) == 1


def test_recording_early_is_still_possible_so_a_real_early_arrival_is_never_refused(client, session):
    # Deliberate: the guard is a second confirmation in the desk, not a time gate in the API. A driver
    # who arrives early and is fitted is a real install, and refusing it would lose the shop's money
    # and the driver's trust to satisfy a rule about a clock.
    _, lead = booked(session, datetime.now(timezone.utc) + timedelta(days=2))

    refused = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)
    assert refused.status_code == 409
    body = client.post(f"/api/admin/leads/{lead.id}/visit",
                       json={"came": True, "early_override": True,
                             "note": "Driver arrived two days early, fitted on the spot"}, headers=ADMIN)

    assert body.status_code == 200
    assert body.json()["recorded"]["came"] is True
    install = session.query(Install).filter_by(lead_id=lead.id).one()
    assert "arrived two days early" in (install.notes or "")
