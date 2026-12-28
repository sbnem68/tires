"""Checkpoint 8 follow-on: the driver is sent their quote link.

The decision this file protects: the notification carries the quote and nothing more. It goes to the
address the driver already gave at request time - no new contact detail is collected for it - and its
wording never promises a hold, a booking or a payment. The link is a credential, so it is returned to
the operator and never written into the event trail.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import appointments  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "225/45R17"
TOKEN = "admin-test-token"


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
def client(session):
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    """Console transport, and an empty outbox per test so one message cannot hide another."""
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("ADMIN_TOKEN", TOKEN)
    monkeypatch.delenv("SMTP_HOST", raising=False)
    notifications.reset_outbox()
    yield notifications.OUTBOX
    notifications.reset_outbox()


def city(session):
    return session.query(City).filter_by(slug="ottawa").one()


def make_lead_and_quote(session, email="dana@example.com", hours=72, status="sent", phone="+16135550142"):
    c = city(session)
    shop = Shop(city_id=c.id, name="Bytown Commercial Tires", slug=f"s-{uuid.uuid4().hex[:8]}",
                status="onboarding", email="shop@example.com", phone="+16135550100",
                address="3165 Swansea Crescent", postal_code="K1G 3W5")
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Toyo", brand_tier="well_known",
        tire_type="all_season", condition="new", tire_sizes=[SIZE], price_all_in_cents=52000,
        status="active", valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=7)))
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="quoted", requested_city_id=c.id, need_type="buy_4",
        tire_size=SIZE, tire_size_normalized=offer_rules.normalize_size(SIZE), tire_type="all_season",
        first_name="Dana", phone=phone, email=email, preferred_contact_method="text",
        vehicle_year=2018, vehicle_make="Honda", vehicle_model="Civic",
        consent_given=True, consent_text=notifications.CONSENT_TEXT,
        consent_at=now, assigned_shop_id=shop.id, routing_reason="operator_review",
        shop_alert_sent_at=now, shop_confirmed_at=now,
        shop_confirmation={"outcome": "confirmed", "price_all_in_cents": 56500,
                           "appointment_at": appointments.at(hour=14, minute=30).isoformat()})
    session.add(lead)
    session.flush()
    quote = Quote(
        lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex + uuid.uuid4().hex[:8],
        status=status, package_type="set_of_4", tire_count=4, brand="Toyo", condition="new",
        tire_size=SIZE, price_all_in_cents=56500,
        appointment_at=appointments.at(hour=14, minute=30),
        sent_at=now, expires_at=now + timedelta(hours=hours),
        counter_contact_name="Marc")
    session.add(quote)
    session.flush()
    return lead, shop, quote


def send(client, quote):
    return client.post(f"/api/admin/quotes/{quote.id}/send", headers={"Authorization": f"Bearer {TOKEN}"})


def test_the_driver_is_emailed_the_link_and_the_price(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session)
    response = send(client, quote)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["delivery"]["ok"] is True
    assert body["delivery"]["to"] == "dana@example.com"
    assert body["link"].endswith(f"/q/{quote.public_token}")
    assert len(outbox) == 1
    message = outbox[0]
    assert message["to"] == "dana@example.com"
    assert f"/q/{quote.public_token}" in message["body"]
    assert "$565.00" in message["body"]
    # The shop is blind and the street is not given (double-blind relay): the driver picked this
    # offer from a blind card, and what must not reach them before the desk books the visit is the
    # address and the phone.
    assert "Bytown Commercial Tires" not in message["body"]
    assert "Verified Partner" in message["body"]
    assert "3165 Swansea Crescent" not in message["body"]
    assert "we book your visit" in message["body"]
    assert "225/45R17" in message["body"]
    assert "Honda Civic" in message["body"]


def test_the_message_is_shown_in_the_citys_own_time(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session)
    send(client, quote)
    body = outbox[0]["body"]
    # 14:30 UTC in Ottawa in December is 9:30 am EST: a driver must never read a UTC time.
    assert "9:30 am EST" in body
    assert "UTC" not in body


def test_the_message_promises_nothing_the_shop_has_not_confirmed(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session)
    send(client, quote)
    body = outbox[0]["body"].lower()
    for forbidden in ("locked", "reserved", "held for", "set aside", "you're booked", "is booked",
                      "deposit", "pay now", "checkout link"):
        assert forbidden not in body, forbidden
    assert "the price holds until" in body
    assert "isn't a payment" in body
    assert "you pay the shop" in body


def test_sending_is_recorded_without_the_token(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session)
    send(client, quote)
    event = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="quote_sent").one()
    # The acting account's name, recorded rather than guessed: this request came through the bootstrap
    # shared token, which has no person behind it. Same expectation as the referral events in
    # test_checkpoint11_referrals.py.
    assert event.actor == "shared token"
    assert event.payload["channel"] == "email"
    assert event.payload["delivered"] is True
    assert quote.public_token not in str(event.payload)


def test_a_lead_with_no_email_gets_a_clear_refusal_and_the_operator_gets_the_link(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session, email=None)
    response = send(client, quote)
    assert response.status_code == 200
    body = response.json()
    assert body["delivery"]["ok"] is False
    assert "no email" in body["delivery"]["error"]
    assert body["link"].endswith(f"/q/{quote.public_token}")
    assert outbox == []
    event = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="quote_sent").one()
    assert event.payload["delivered"] is False


def test_an_expired_quote_is_not_sent(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session, hours=-1)
    response = send(client, quote)
    assert response.status_code == 409
    assert "expired" in response.json()["detail"]
    assert outbox == []


def test_a_replaced_quote_is_not_sent(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session, status="superseded")
    assert send(client, quote).status_code == 409
    assert outbox == []


def test_an_accepted_quote_is_not_sent_again(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session, status="accepted")
    response = send(client, quote)
    assert response.status_code == 409
    assert "already accepted" in response.json()["detail"]
    assert outbox == []


def test_sending_requires_the_admin_token(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session)
    response = client.post(f"/api/admin/quotes/{quote.id}/send")
    assert response.status_code in (401, 403)
    assert outbox == []


def test_an_unknown_quote_is_a_404(client, outbox):
    response = client.post("/api/admin/quotes/00000000-0000-0000-0000-000000000000/send",
                           headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 404


def test_sending_does_not_accept_book_or_message_the_shop(client, session, outbox):
    lead, shop, quote = make_lead_and_quote(session)
    send(client, quote)
    session.refresh(quote)
    session.refresh(lead)
    assert quote.status == "sent"
    assert quote.accepted_at is None
    assert lead.status == "quoted"
    # One message, addressed to the driver. The shop is not copied and is not told anything.
    assert [m["to"] for m in outbox] == ["dana@example.com"]


def test_quote_text_calls_the_time_the_shops_not_the_drivers(session):
    """The driver never picked an appointment; the shop offered one after we asked. Say so."""
    lead, shop, quote = make_lead_and_quote(session, status="sent", hours=72)
    body = notifications.driver_quote_text(
        lead, quote, "Ottawa", "America/Toronto")
    assert "Time the shop offered:" in body
    assert "asked for" not in body


def test_admin_quote_state_includes_the_live_link_and_records_manual_copy_without_token(client, session):
    lead, shop, quote = make_lead_and_quote(session)
    headers = {"Authorization": f"Bearer {TOKEN}"}

    state = client.get(f"/api/admin/leads/{lead.id}/quote", headers=headers)
    assert state.status_code == 200, state.text
    assert state.json()["link"].endswith(f"/q/{quote.public_token}")

    copied = client.post(
        f"/api/admin/quotes/{quote.id}/copied",
        json={"note": "fallback after mail failure"},
        headers=headers,
    )
    assert copied.status_code == 200, copied.text
    assert copied.json()["recorded"] is True
    assert copied.json()["link"].endswith(f"/q/{quote.public_token}")

    ev = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="quote_link_copied").one()
    assert ev.actor == "shared token"
    assert ev.payload["channel"] == "manual_copy"
    assert quote.public_token not in str(ev.payload)


def test_expired_quote_cannot_be_marked_copied(client, session):
    lead, shop, quote = make_lead_and_quote(session, hours=-1)
    headers = {"Authorization": f"Bearer {TOKEN}"}
    res = client.post(f"/api/admin/quotes/{quote.id}/copied", json={}, headers=headers)
    assert res.status_code == 409
