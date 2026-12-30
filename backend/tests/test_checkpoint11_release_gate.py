"""Checkpoint 11, first slice of the Admin Desk Relay Patch: the release gate.

The product model in `ROADMAP.md` section 1a is that a driver is told where to go only when the visit
is real. Before this slice the driver's quote page carried the shop's name, street and phone from the
moment the quote was sent - before the driver accepted and before anything was booked - so a driver
could walk in unannounced and the visit could not be tied to the referral.

These tests pin the four things that make the gate real:

1. The quote page and the quote email do not name the shop before the desk books the visit.
2. Booking is the release: one action sets `released_at` and mints an arrival reference.
3. The release message carries the shop, the street, the phone, the time and the reference.
4. The shop's booking notice carries the reference and the set, and never a driver contact detail.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

TOKEN = "release-gate-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
SIZE = "225/45R17"
ARRIVAL_ALPHABET = set("ACDEFGHJKLMNPQRSTUVWXYZ23456789")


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
def outbox():
    return notifications.OUTBOX


def city(session, slug="ottawa"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, name="Release Test Tires", email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=name, slug=f"s-{uuid.uuid4().hex[:8]}",
                status="onboarding", email=email, sells_used_tires=True, install_capacity_per_day=4,
                address="3165 Swansea Crescent", phone="+16135550100",
                postal_code="K1V 9S1", counter_contact_name="Moe")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, price=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Toyo",
        brand_tier="well_known", tire_type="all_season", condition="new",
        tire_sizes=[SIZE], price_all_in_cents=price, status="active",
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=7),
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="new",
        requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
        tire_size_normalized=offer_rules.normalize_size(SIZE),
        tire_type="all_season", first_name="Dana", phone="+16135550142",
        email="dana@example.com", preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    return lead


def appointment_at():
    return (datetime.now(timezone.utc) + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S")


def booked_lead(client, session, accept=True):
    """A lead all the way to a quote, waiting for the desk. Accepted by default, because booking
    needs that; `accept=False` gives the quote whose email is under test."""
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    assert client.post(f"/api/admin/leads/{lead.id}/assign", headers=AUTH, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", headers=AUTH, json={}).status_code == 200
    response = client.post(f"/api/admin/leads/{lead.id}/availability", headers=AUTH,
                           json={"outcome": "confirmed", "price_all_in_cents": 56000,
                                 "appointment_at": appointment_at()})
    assert response.status_code == 200, response.text
    quote = client.post(f"/api/admin/leads/{lead.id}/quote", headers=AUTH, json=None)
    assert quote.status_code == 200, quote.text
    quote_id = quote.json()["current_quote"]["id"]
    if accept:
        assert client.post(f"/api/admin/quotes/{quote_id}/accept", headers=AUTH,
                           json=None).status_code == 200
    return lead, shop, quote_id


def book(client, lead, when=None):
    return client.post(f"/api/admin/leads/{lead.id}/booking", headers=AUTH,
                       json={"appointment_at": when or appointment_at()})


# ------------------------------------------------------------------- before the release: no shop

def test_the_quote_page_hides_the_shop_until_the_booking_while_showing_the_area(client, session):
    """Double-blind before the booking. The driver picked this offer from a blind card, so the page
    keeps the partner anonymous — the area label is all it gets. The name, street, postal code,
    phone, counter person and arrival reference all wait for the desk's release."""
    lead, shop, _ = booked_lead(client, session)
    token = client.get(f"/api/admin/leads/{lead.id}/quote", headers=AUTH).json()
    public_token = token["current_quote"]["public_token"]
    body = client.get(f"/api/public/quotes/{public_token}").json()
    assert body["released"] is False
    assert body["shop"]["identity_hidden"] is True
    assert body["shop"]["name"].startswith("Verified Partner")
    assert shop.name not in str(body)
    assert body["arrival_reference"] is None
    for withheld in (shop.address, shop.phone, shop.postal_code if hasattr(shop, "postal_code") else "Moe"):
        assert withheld not in str(body), withheld
    # The driver still learns the city and the general area, which is what makes the quote usable.
    assert body["city"] == "Ottawa"
    assert body["area"] == "K1V"


def test_the_quote_email_keeps_the_shop_blind_and_withholds_the_street(client, session, outbox):
    lead, shop, quote_id = booked_lead(client, session, accept=False)
    response = client.post(f"/api/admin/quotes/{quote_id}/send", headers=AUTH)
    assert response.status_code == 200, response.text
    message = outbox[-1]
    assert message["to"] == "dana@example.com"
    assert "Verified Partner" in message["body"]
    assert shop.name not in message["body"]
    assert shop.address not in message["body"]
    assert "we book your visit" in message["body"]


# ------------------------------------------------------------------- the booking is the release

def test_booking_releases_the_driver_with_a_reference(client, session):
    lead, shop, _ = booked_lead(client, session)
    response = book(client, lead)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["lead_status"] == "booked"
    assert body["released_at"]
    reference = body["arrival_reference"]
    assert reference.startswith("T4T-")
    assert len(reference) == 10
    assert set(reference[4:]) <= ARRIVAL_ALPHABET
    # The row, not just the response, carries it: the release is a recorded fact.
    session.refresh(lead)
    assert lead.released_at is not None
    assert lead.arrival_reference == reference
    events = session.query(LeadEvent).filter_by(lead_id=lead.id).all()
    released = [e for e in events if e.event_type == "driver_released"]
    assert len(released) == 1
    assert released[0].payload["arrival_reference"] == reference


def test_the_page_names_the_shop_once_the_booking_exists(client, session):
    lead, shop, _ = booked_lead(client, session)
    assert book(client, lead).status_code == 200
    public_token = client.get(f"/api/admin/leads/{lead.id}/quote", headers=AUTH).json()[
        "current_quote"]["public_token"]
    body = client.get(f"/api/public/quotes/{public_token}").json()
    assert body["released"] is True
    assert body["shop"]["name"] == shop.name
    assert body["shop"]["address"] == shop.address
    assert body["shop"]["phone"] == shop.phone
    assert body["arrival_reference"]


def test_the_driver_gets_one_message_with_the_shop_the_street_and_the_reference(client, session,
                                                                                outbox):
    lead, shop, _ = booked_lead(client, session)
    outbox.clear()
    body = book(client, lead).json()
    reference = body["arrival_reference"]
    to_driver = [m for m in outbox if m["to"] == "dana@example.com"]
    assert len(to_driver) == 1
    message = to_driver[0]["body"]
    for expected in (shop.name, shop.address, shop.phone, reference, "Moe", "maps.google.com"):
        assert expected in message, expected
    assert "nothing has been charged" in message


def test_the_shop_is_told_a_driver_is_coming_without_any_driver_detail(client, session, outbox):
    lead, shop, _ = booked_lead(client, session)
    outbox.clear()
    reference = book(client, lead).json()["arrival_reference"]
    to_shop = [m for m in outbox if m["to"] == shop.email]
    assert len(to_shop) == 1
    message = to_shop[0]["body"]
    assert reference in message
    assert "4 tires" in message
    for withheld in ("Dana", "+16135550142", "dana@example.com"):
        assert withheld not in message, withheld


def test_a_refused_booking_releases_nothing_and_emails_nobody(client, session, outbox):
    """The gate is the backend's, not the button's: an unaccepted quote cannot release a driver."""
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    assert client.post(f"/api/admin/leads/{lead.id}/assign", headers=AUTH, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", headers=AUTH, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/availability", headers=AUTH,
                       json={"outcome": "confirmed", "price_all_in_cents": 56000,
                             "appointment_at": appointment_at()}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/quote", headers=AUTH, json=None).status_code == 200
    outbox.clear()
    response = book(client, lead)
    assert response.status_code == 409
    assert "not accepted" in response.json()["detail"]
    session.refresh(lead)
    assert lead.released_at is None
    assert lead.arrival_reference is None
    assert outbox == []


def test_a_second_booking_cannot_change_the_reference(client, session):
    lead, shop, _ = booked_lead(client, session)
    first = book(client, lead).json()["arrival_reference"]
    response = book(client, lead)
    assert response.status_code == 409
    session.refresh(lead)
    assert lead.arrival_reference == first


def test_booking_records_both_release_emails_in_email_messages_and_surfaces_failure(client, session, monkeypatch):
    """Booking never pretends a release email was sent, and both sides land in email_messages.

    Since the transactional outbox (AG-0319) the release queues both messages inside the booking's own
    transaction, so the response reports `queued` rather than a delivery result: claiming "sent" before
    a provider has been called is exactly the pretence this test exists to prevent. The failure still
    surfaces where it matters - the message rows carry it, and the queue keeps retrying.
    """
    from models import EmailMessage

    lead, shop, _ = booked_lead(client, session)
    monkeypatch.setattr(
        notifications, "_send",
        lambda to, subject, body, headers=None: {
            "to": to, "subject": subject, "transport": "smtp", "ok": False, "error": "OSError"
        },
    )
    res = book(client, lead)
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["lead_status"] == "booked"
    assert body["arrival_reference"].startswith("T4T-")
    assert body["release_delivery"]["driver"]["status"] == "queued"
    assert body["release_delivery"]["shop"]["status"] == "queued"

    rows = session.query(EmailMessage).filter_by(lead_id=lead.id).all()
    kinds = {r.kind: r for r in rows}
    assert "driver_release" in kinds and kinds["driver_release"].audience == "driver"
    assert "shop_booking" in kinds and kinds["shop_booking"].audience == "shop"
    # The post-commit dispatch tried once inside the request; the provider refused, and the row says so
    # rather than the queue pretending the message left.
    assert kinds["driver_release"].status == "failed"
    assert kinds["shop_booking"].status == "failed"
    assert kinds["driver_release"].error == "OSError"
