"""Checkpoint 8, fourth slice: the quote (72 hours) and the booking behind an accepted quote.

The rules under test come from the product model in `ROADMAP.md` section 1a. A driver is never
promised stock at display; the shop is asked after the request; and the only path to a booking runs
through a recorded confirmation, a quote with its expiry, and the driver accepting that quote.

The point of these tests is the refusals: a quote without a confirmation, a booking without an
accepted quote, an expired quote that can no longer be booked, and a closed lead that cannot be
quietly reopened by clicking book.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import appointments  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import quotes as quote_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

APPOINTMENT = appointments.iso()

TOKEN = "quote-test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
SIZE = "225/45R17"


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


def city(session, slug="ottawa"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, name="Signed Shop", status="onboarding", email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=name, slug=f"s-{uuid.uuid4().hex[:8]}",
                status=status, email=email, sells_used_tires=True, install_capacity_per_day=4)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, package="set_of_4", price=52000, status="active"):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type=package, tire_count=2 if package == "pair" else 4,
        brand="Toyo", brand_tier="well_known", tire_type="all_season", condition="new",
        tire_sizes=[SIZE], price_all_in_cents=price, status=status,
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=7),
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, need="buy_4", size=SIZE, **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.get("status", "new"),
        requested_city_id=city(session).id, need_type=need, tire_size=size,
        tire_size_normalized=offer_rules.normalize_size(size) if size else None,
        tire_type="all_season", first_name="Dana", phone="+16135550142", email="dana@example.com",
        preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    return lead


def ask_and_confirm(client, lead, price=56000, appointment=APPOINTMENT):
    assert client.post(f"/api/admin/leads/{lead.id}/assign", headers=AUTH, json={}).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", headers=AUTH, json={}).status_code == 200
    response = client.post(f"/api/admin/leads/{lead.id}/availability", headers=AUTH,
                           json={"outcome": "confirmed", "price_all_in_cents": price,
                                 "appointment_at": appointment})
    assert response.status_code == 200, response.text
    return response


def confirmed_lead(client, session, price=56000):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    ask_and_confirm(client, lead, price=price)
    return lead


def quote_state(client, lead):
    response = client.get(f"/api/admin/leads/{lead.id}/quote", headers=AUTH)
    assert response.status_code == 200, response.text
    return response.json()


def make_quote(client, lead, **body):
    return client.post(f"/api/admin/leads/{lead.id}/quote", headers=AUTH, json=body or None)


def accept(client, quote_id, **body):
    return client.post(f"/api/admin/quotes/{quote_id}/accept", headers=AUTH, json=body or None)


def book(client, lead, **body):
    return client.post(f"/api/admin/leads/{lead.id}/booking", headers=AUTH, json=body or None)


# ------------------------------------------------------------------ the quote needs a confirmation

def test_a_quote_is_impossible_before_a_shop_confirms(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assert client.post(f"/api/admin/leads/{lead.id}/assign", headers=AUTH,
                       json={}).status_code == 200
    response = make_quote(client, lead)
    assert response.status_code == 409
    assert "confirmed this set is still available" in response.json()["detail"]


def test_the_quote_screen_says_what_is_missing(client, session):
    lead = make_lead(session)
    body = quote_state(client, lead)
    assert body["can_quote"] is False
    assert body["quote_blocked"] == "No shop has been asked yet."
    assert body["current_quote"] is None
    assert body["can_book"] is False
    assert body["booking_blocked"] == "No shop has been asked yet."


def test_a_lead_without_a_tire_size_cannot_be_quoted(client, session):
    lead = confirmed_lead(client, session)
    lead.tire_size = None
    session.flush()
    response = make_quote(client, lead)
    assert response.status_code == 422
    assert "tire size" in response.json()["detail"]


def test_a_changeover_is_not_quoted_as_a_set(client, session):
    """A changeover or a repair has no package, so there is no set to put a four-tire price against."""
    shop = make_shop(session)
    lead = make_lead(session, need="changeover")
    lead.assigned_shop_id = shop.id
    lead.shop_confirmed_at = datetime.now(timezone.utc)
    lead.shop_confirmation = {"price_all_in_cents": 12000, "outcome": "confirmed"}
    session.flush()
    assert quote_rules.quote_blocked_reason(lead) == (
        "A quote is for a pair or a set of four; this request is not.")
    response = make_quote(client, lead)
    assert response.status_code == 409


# ------------------------------------------------------------------------- the quote that is drawn

def test_the_quote_is_priced_from_the_confirmation_and_expires_in_72_hours(client, session):
    lead = confirmed_lead(client, session, price=56500)
    response = make_quote(client, lead)
    assert response.status_code == 200, response.text
    body = response.json()
    current = body["current_quote"]
    assert current["price_all_in_cents"] == 56500
    assert current["status"] == "sent"
    assert current["package_type"] == "set_of_4"
    assert current["tire_count"] == 4
    assert current["tire_size"] == SIZE
    assert current["brand"] == "Toyo"
    assert current["expired"] is False
    # 72 hours, give or take the round trip.
    assert 71 * 3600 < current["expires_in_seconds"] <= 72 * 3600
    sent = datetime.fromisoformat(current["sent_at"])
    expires = datetime.fromisoformat(current["expires_at"])
    assert expires - sent == timedelta(hours=72)


def test_the_quote_moves_the_lead_to_quoted_and_appears_in_the_inbox(client, session):
    lead = confirmed_lead(client, session)
    make_quote(client, lead)
    session.refresh(lead)
    assert lead.status == "quoted"
    inbox = client.get("/api/admin/leads?status=quoted", headers=AUTH).json()
    assert str(lead.id) in [row["id"] for row in inbox["leads"]]


def test_an_operator_can_override_the_price_and_it_is_recorded(client, session):
    lead = confirmed_lead(client, session, price=56500)
    response = make_quote(client, lead, price_all_in_cents=55000, brand="Michelin")
    assert response.status_code == 200, response.text
    current = response.json()["current_quote"]
    assert current["price_all_in_cents"] == 55000
    assert current["brand"] == "Michelin"
    events = client.get(f"/api/admin/leads/{lead.id}/availability", headers=AUTH).json()["events"]
    # The confirmation draws its own quote first (AG-0038), so the operator's override is not the
    # only quote_sent event; both prices are in the trail and the override is one of them.
    prices = [e["payload"].get("price_all_in_cents") for e in events if e["type"] == "quote_sent"]
    assert 55000 in prices


def test_a_second_quote_supersedes_the_first(client, session):
    lead = confirmed_lead(client, session)
    first = make_quote(client, lead).json()["current_quote"]
    second = make_quote(client, lead, price_all_in_cents=53000).json()
    assert second["current_quote"]["id"] != first["id"]
    rows = {q["id"]: q for q in second["quotes"]}
    assert rows[first["id"]]["status"] == "superseded"
    assert second["current_quote"]["status"] == "sent"


def test_an_impossible_price_is_refused(client, session):
    lead = confirmed_lead(client, session)
    assert make_quote(client, lead, price_all_in_cents=0).status_code == 422
    assert make_quote(client, lead, price_all_in_cents=2_000_000).status_code == 422
    assert make_quote(client, lead, price_all_in_cents="free").status_code == 422


# --------------------------------------------------------------------------------- the booking gate

def test_a_booking_is_refused_without_an_accepted_quote(client, session):
    lead = confirmed_lead(client, session)
    make_quote(client, lead)
    body = quote_state(client, lead)
    assert body["can_book"] is False
    assert body["booking_blocked"] == "The driver has not accepted the quote yet."
    response = book(client, lead)
    assert response.status_code == 409
    session.refresh(lead)
    assert lead.status == "quoted"


def test_a_booking_is_refused_before_any_quote_exists(client, session):
    # A confirmation recorded outside the desk does not draw a quote by itself, and the gate still
    # holds: the guard is on the state, not on the route that usually creates it.
    import routing

    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    routing.assign(session, lead, shop.id)
    routing.mark_asked(session, lead, "phone")
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 56000})
    session.commit()
    response = book(client, lead)
    assert response.status_code == 409
    assert response.json()["detail"] == "No quote has been sent yet."


def test_an_accepted_quote_unlocks_the_booking(client, session):
    lead = confirmed_lead(client, session, price=56500)
    quote = make_quote(client, lead).json()["current_quote"]
    accepted = accept(client, quote["id"])
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["current_quote"]["status"] == "accepted"
    assert accepted.json()["can_book"] is True

    response = book(client, lead)
    assert response.status_code == 200, response.text
    session.refresh(lead)
    assert lead.status == "booked"
    assert response.json()["can_book"] is False
    assert response.json()["booking_blocked"] == "This lead is booked."


def test_the_booking_carries_the_appointment_and_the_price(client, session):
    lead = confirmed_lead(client, session, price=56500)
    quote = make_quote(client, lead).json()["current_quote"]
    accept(client, quote["id"])
    body = book(client, lead).json()
    events = client.get(f"/api/admin/leads/{lead.id}/availability", headers=AUTH).json()["events"]
    booking = [e for e in events if e["type"] == "booking_confirmed"]
    assert booking, [e["type"] for e in events]
    assert booking[0]["payload"]["price_all_in_cents"] == 56500
    booked_at = datetime.fromisoformat(booking[0]["payload"]["appointment_at"])
    assert booked_at.astimezone(ZoneInfo("America/Toronto")).strftime("%Y-%m-%dT%H:%M") == APPOINTMENT[:16]
    assert body["lead_status"] == "booked"


def test_a_booking_without_an_appointment_is_refused(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    ask_and_confirm(client, lead, appointment=None)
    quote = make_quote(client, lead).json()["current_quote"]
    accept(client, quote["id"])
    response = book(client, lead)
    assert response.status_code == 409
    assert "appointment time" in response.json()["detail"]


def test_a_past_appointment_is_refused(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    # The past appointment is the point of this test, so the value cannot be computed from the clock.
    ask_and_confirm(client, lead, appointment="2020-01-01T09:00:00")  # fixed date: a past time must be refused
    quote = make_quote(client, lead).json()["current_quote"]
    accept(client, quote["id"])
    response = book(client, lead)
    assert response.status_code == 409
    assert "in the past" in response.json()["detail"]


def test_a_quote_cannot_be_accepted_twice(client, session):
    lead = confirmed_lead(client, session)
    quote = make_quote(client, lead).json()["current_quote"]
    assert accept(client, quote["id"]).status_code == 200
    response = accept(client, quote["id"])
    assert response.status_code == 409
    assert "already accepted" in response.json()["detail"]


def test_an_expired_quote_cannot_be_accepted_or_booked(client, session):
    lead = confirmed_lead(client, session)
    quote_id = make_quote(client, lead).json()["current_quote"]["id"]
    row = session.get(Quote, uuid.UUID(quote_id))
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    session.flush()

    expired = accept(client, quote_id)
    assert expired.status_code == 409
    assert "expired" in expired.json()["detail"]
    assert book(client, lead).status_code == 409
    session.refresh(lead)
    assert lead.status == "quoted"


def test_the_expiry_is_written_down_once(client, session):
    lead = confirmed_lead(client, session)
    quote_id = make_quote(client, lead).json()["current_quote"]["id"]
    row = session.get(Quote, uuid.UUID(quote_id))
    row.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    session.flush()
    quote_state(client, lead)
    session.refresh(row)
    assert row.status == "expired"
    events = client.get(f"/api/admin/leads/{lead.id}/availability", headers=AUTH).json()["events"]
    assert [e["type"] for e in events].count("quote_expired") == 1


def test_a_closed_lead_cannot_be_booked(client, session):
    lead = confirmed_lead(client, session)
    quote = make_quote(client, lead).json()["current_quote"]
    accept(client, quote["id"])
    lead.status = "lost"
    lead.lost_reason = "driver bought elsewhere"
    session.flush()
    response = book(client, lead)
    assert response.status_code == 409
    assert response.json()["detail"] == "This lead is closed."


# --------------------------------------------------------------------------------------- boundaries

def test_the_quote_routes_need_the_admin_token(client, session):
    lead = confirmed_lead(client, session)
    quote = make_quote(client, lead).json()["current_quote"]
    assert client.post(f"/api/admin/leads/{lead.id}/quote", json={}).status_code == 401
    assert client.post(f"/api/admin/quotes/{quote['id']}/accept", json={}).status_code == 401
    assert client.post(f"/api/admin/leads/{lead.id}/booking", json={}).status_code == 401
    assert client.get(f"/api/admin/leads/{lead.id}/quote").status_code == 401


def test_an_unknown_lead_or_quote_is_a_clean_404(client):
    ghost = "00000000-0000-0000-0000-000000000000"
    assert client.get(f"/api/admin/leads/{ghost}/quote", headers=AUTH).status_code == 404
    assert client.post(f"/api/admin/leads/{ghost}/quote", headers=AUTH, json={}).status_code == 404
    assert client.post(f"/api/admin/quotes/{ghost}/accept", headers=AUTH, json={}).status_code == 404


def test_a_quote_belonging_to_another_lead_is_not_reachable(client, session):
    mine = confirmed_lead(client, session)
    quote_id = make_quote(client, mine).json()["current_quote"]["id"]
    other = make_lead(session)
    assert quote_state(client, other)["current_quote"] is None
    try:
        quote_rules._quote_or_404(session, other, quote_id)
    except quote_rules.QuoteError as exc:
        assert exc.status_code == 404
    else:  # pragma: no cover - defensive
        raise AssertionError("a quote from another lead must not be reachable")
