"""Checkpoint 8 follow-on (AG-0116): the quote page says what happened to the email, and can resend.

The slice exists because of one mundane failure: a driver's message is delayed, filtered, or filed
somewhere they do not look, and the only copy of their price is a link they cannot find. Two rules
shape the answer:

1. Say only what actually happened. A quote emailed through the console transport has not reached
   anyone, so the page must not claim it did. `emailed` is true only for a message that left by a
   real transport - SMTP, Resend or Postmark - and never for a console log line.
2. The resend is the same message to the same address, about the same quote. It collects nothing,
   promises nothing new, and is rate limited per quote so a forwarded link cannot hammer an inbox.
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
import public_api  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "225/45R17"


@pytest.fixture(autouse=True)
def _fresh_resend_counter():
    # The resend ceiling is process memory, so a suite that deliberately trips it must not leave the
    # next test waiting an hour. Nothing outside this file posts to that route.
    public_api.quote_resends.reset()
    yield
    public_api.quote_resends.reset()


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


def city(session):
    return session.query(City).filter_by(slug="ottawa").one()


def make_shop(session, name="Bytown Commercial Tires"):
    shop = Shop(city_id=city(session).id, name=name, slug=f"s-{uuid.uuid4().hex[:8]}",
                status="onboarding", email="shop@example.com", phone="+16135550100",
                address="3165 Swansea Crescent", postal_code="K1G 3W5", sells_used_tires=True)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, price=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Toyo",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=price, status="active",
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=7),
    )
    session.add(offer)
    session.flush()
    return offer


def make_confirmed_lead(session, price=56500, email="dana@example.com"):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="matched", requested_city_id=city(session).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=offer_rules.normalize_size(SIZE),
        tire_type="all_season", first_name="Dana", phone="+16135550142", email=email,
        preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), assigned_shop_id=shop.id,
        routing_reason="operator_review", shop_alert_sent_at=datetime.now(timezone.utc),
        shop_confirmed_at=datetime.now(timezone.utc),
        shop_confirmation={"outcome": "confirmed", "price_all_in_cents": price,
                           "appointment_at": appointments.iso()},
    )
    session.add(lead)
    session.flush()
    return lead, shop


def make_quote(session, lead, shop, price=56500, status="sent", hours=72, token=None):
    now = datetime.now(timezone.utc)
    quote = Quote(
        lead_id=lead.id, shop_id=shop.id, public_token=token or uuid.uuid4().hex + uuid.uuid4().hex[:8],
        status=status, package_type="set_of_4", tire_count=4, brand="Toyo", condition="new",
        tire_size=SIZE, price_all_in_cents=price,
        appointment_at=now + timedelta(days=3),
        sent_at=now, expires_at=now + timedelta(hours=hours),
        accepted_at=now if status == "accepted" else None,
    )
    session.add(quote)
    session.flush()
    return quote


def view(client, quote):
    return client.get(f"/api/public/quotes/{quote.public_token}")


def resend(client, quote):
    return client.post(f"/api/public/quotes/{quote.public_token}/resend")


def smtp_delivery(**overrides):
    """A delivery result shaped like a real SMTP send, so the state can be tested without a mailbox."""
    result = {"to": "dana@example.com", "subject": "Your quote", "transport": "smtp",
              "ok": True, "error": None}
    result.update(overrides)
    return result


# --------------------------------------------------------------- what the page is told about the email

def test_the_page_knows_there_is_an_address_and_offers_a_resend(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    body = view(client, quote).json()
    assert body["email"]["on_file"] is True
    assert body["email"]["masked_to"] == "d•••@example.com"
    assert body["email"]["can_resend"] is True


def test_the_page_never_carries_the_full_address(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    flat = str(view(client, quote).json())
    assert "dana@example.com" not in flat
    assert "d•••@example.com" in flat


def test_a_console_send_is_not_described_as_an_email(client, session):
    """The console transport writes to a log. Saying "we emailed you" would be false on staging."""
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    session.add(LeadEvent(lead_id=lead.id, event_type="quote_sent", actor="operator",
                          payload={"quote_id": str(quote.id), "channel": "email",
                                   "transport": "console", "delivered": True}))
    session.flush()
    email = view(client, quote).json()["email"]
    assert email["emailed"] is False
    assert email["sent_at"] is not None


def test_a_real_send_is_described_as_an_email(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    session.add(LeadEvent(lead_id=lead.id, event_type="quote_sent", actor="operator",
                          payload={"quote_id": str(quote.id), "channel": "email",
                                   "transport": "smtp", "delivered": True}))
    session.flush()
    email = view(client, quote).json()["email"]
    assert email["emailed"] is True


def test_an_earlier_quotes_send_is_not_reported_as_this_one(client, session):
    """A lead can carry several quotes. A successful send of a superseded one must not make this
    quote's page claim an email that was never about it."""
    lead, shop = make_confirmed_lead(session)
    older = make_quote(session, lead, shop, status="superseded")
    session.add(LeadEvent(lead_id=lead.id, event_type="quote_sent", actor="operator",
                          payload={"quote_id": str(older.id), "channel": "email",
                                   "transport": "smtp", "delivered": True}))
    session.flush()
    current = make_quote(session, lead, shop)
    email = view(client, current).json()["email"]
    assert email["emailed"] is False


def test_a_lead_with_no_email_says_so_and_cannot_resend(client, session):
    lead, shop = make_confirmed_lead(session, email=None)
    quote = make_quote(session, lead, shop)
    email = view(client, quote).json()["email"]
    assert email == {"on_file": False, "masked_to": "", "emailed": False, "ever_provider_accepted": False, "delivery_status": "unknown",
                     "sent_at": email["sent_at"], "can_resend": False}
    response = resend(client, quote)
    assert response.status_code == 409
    assert "nowhere to send" in response.json()["detail"]


# ------------------------------------------------------------------------------ asking for it again

def test_a_resend_sends_the_same_message_and_records_the_driver(client, session, monkeypatch):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    sent = []

    # The transport is the seam now that the message is composed inside _deliver_link and recorded
    # by emails.send: this asserts what actually left, not which helper was called.
    def fake_send(to_address, subject, body, **_kwargs):
        sent.append((to_address, body))
        return smtp_delivery(to=to_address, subject=subject)

    monkeypatch.setattr(notifications, "_send", fake_send)
    response = resend(client, quote)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["delivery"]["ok"] is True
    assert body["email"]["emailed"] is True
    assert body["email"]["masked_to"] == "d•••@example.com"
    # The same message, to the address already on the lead, about this quote.
    assert len(sent) == 1
    address, text = sent[0]
    assert address == "dana@example.com"
    assert notifications.quote_link(quote) in text

    event = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="quote_resent").one()
    assert event.actor == "driver"
    assert event.payload["transport"] == "smtp"
    assert event.payload["delivered"] is True


def test_a_resend_delivered_over_https_counts_as_emailed(client, session, monkeypatch):
    """Resend and Postmark hand the message to a provider just as SMTP does.

    The page says "we emailed you" only for a real send, so an HTTPS transport has to satisfy that
    test. A hardcoded check for SMTP would have told every driver on Resend we never wrote to them.
    """
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    monkeypatch.setattr(notifications, "_send", lambda *_a, **_k: smtp_delivery(transport="resend"))

    body = resend(client, quote).json()
    assert body["delivery"]["ok"] is True
    assert body["email"]["emailed"] is True


def test_a_failed_resend_is_reported_not_hidden(client, session, monkeypatch):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    monkeypatch.setattr(notifications, "_send", lambda *_a, **_k: {
        "to": "dana@example.com", "subject": "Your quote", "transport": "smtp",
        "ok": False, "error": "SMTPAuthenticationError"})
    body = resend(client, quote).json()
    assert body["delivery"]["ok"] is False
    assert body["email"]["emailed"] is False
    # The page still stands: the quote is unchanged and readable.
    assert view(client, quote).status_code == 200


def test_an_expired_quote_cannot_be_resent(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop, hours=-1)
    response = resend(client, quote)
    assert response.status_code == 409
    assert "expired" in response.json()["detail"]


def test_an_accepted_quote_has_nothing_to_resend(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop, status="accepted")
    response = resend(client, quote)
    assert response.status_code == 409
    assert "already accepted" in response.json()["detail"]


def test_a_superseded_quote_cannot_be_resent(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop, status="superseded")
    response = resend(client, quote)
    assert response.status_code == 409
    assert "no longer the one on offer" in response.json()["detail"]


def test_an_unknown_token_is_a_clean_404(client):
    assert client.post("/api/public/quotes/not-a-real-token/resend").status_code == 404


def test_a_forwarded_link_cannot_hammer_an_inbox(client, session, monkeypatch):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    monkeypatch.setattr(notifications, "_send",
                        lambda *_a, **_k: smtp_delivery())
    for _ in range(3):
        assert resend(client, quote).status_code == 200
    blocked = resend(client, quote)
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0
    assert "few times" in blocked.json()["detail"]


def test_creation_event_cannot_hide_successful_delivery_at_same_timestamp(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    at = datetime(2026, 12, 1, tzinfo=timezone.utc)
    # UUID order deliberately puts the non-delivery creation event first.
    session.add_all([
        LeadEvent(id=uuid.UUID(int=1), lead_id=lead.id, event_type="quote_sent", created_at=at,
                  payload={"quote_id": str(quote.id), "delivered": True, "transport": "smtp"}),
        LeadEvent(id=uuid.UUID(int=2), lead_id=lead.id, event_type="quote_sent", created_at=at,
                  payload={"quote_id": str(quote.id), "channel": "created"}),
    ])
    session.flush()
    email = view(client, quote).json()["email"]
    assert email["emailed"] is True
    assert email["delivery_status"] == "provider_accepted"


def test_missing_delivery_evidence_is_unknown_not_failed(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    email = view(client, quote).json()["email"]
    assert email["emailed"] is False
    assert email["delivery_status"] == "unknown"
