"""The driver asking, in one tap, for a price we took days ago to be checked again.

A quote holds for 72 hours, but the number behind it was only true on the day the shop said it. The
driver who opens it on day two is the warmest person in the funnel and the least likely to phone: this
route is the one-tap alternative to a call they will not make.

What it may do is deliberately small - stamp the lead and alert the desk. It cannot change a price,
promise stock, book a visit or touch any other lead, and the same driver cannot ring the bell every
hour.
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

import notifications  # noqa: E402
import quotes  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer recheck-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "recheck-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "sam@example.com")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session):
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=48000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Nokian",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=now - timedelta(days=now.weekday()), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="new",
        requested_city_id=city(session).id, need_type="buy_4",
        tire_size=SIZE, tire_size_normalized=SIZE,
        tire_type="all_season", urgency="this_week", budget="400_600",
        email="driver@example.com", first_name="Dana", phone="9055550142",
        preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    return lead


def quoted_lead(session, age_hours=49):
    """A quote the shop confirmed `age_hours` ago, with the clock moved back to match."""
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    routing.assign(session, lead)
    routing.mark_asked(session, lead, "phone")
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 48000})
    quotes.create(session, lead)
    quote = quotes.current_quote(session, lead)
    then = datetime.now(timezone.utc) - timedelta(hours=age_hours)
    lead.shop_confirmed_at = then
    confirmation = dict(lead.shop_confirmation or {})
    confirmation["confirmed_at"] = then.isoformat()
    lead.shop_confirmation = confirmation
    quote.sent_at = then
    quote.expires_at = then + timedelta(hours=quotes.QUOTE_TTL_HOURS)
    session.flush()
    return shop, lead, quote


def view(client, quote):
    return client.get(f"/api/public/quotes/{quote.public_token}")


def ask_again(client, quote):
    return client.post(f"/api/public/quotes/{quote.public_token}/recheck")


# ---------------------------------------------------------------------------- the one tap

def test_a_two_day_old_price_can_be_asked_about_in_one_tap(client, session):
    shop, lead, quote = quoted_lead(session, age_hours=49)
    body = view(client, quote).json()
    assert body["recheck"]["can_request"] is True
    assert body["recheck"]["age_hours"] == 49

    response = ask_again(client, quote)
    assert response.status_code == 200, response.text
    assert response.json()["requested"] is True

    session.refresh(lead)
    assert lead.recheck_requested_at is not None
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    asked = [e for e in events if e.event_type == "recheck_requested"]
    assert len(asked) == 1 and asked[0].actor == "driver"

    # The desk is told, with the shop and the number to call.
    alerts = [m for m in notifications.OUTBOX if m["to"] == "sam@example.com"]
    assert len(alerts) == 1
    assert "Re-check asked" in alerts[0]["subject"]
    assert shop.name in alerts[0]["body"]
    assert "$480.00" in alerts[0]["body"]

    # Nothing about the quote itself moved: it is still the shop's price on its old clock.
    quote_row = session.get(Quote, quote.id)
    assert quote_row.price_all_in_cents == 48000
    assert quote_row.status == "sent"


def test_the_page_then_says_we_are_on_it(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)
    body = view(client, quote).json()
    assert body["recheck"]["can_request"] is False
    assert body["recheck"]["reason_code"] == "just_requested"
    assert body["recheck"]["requested_at"]


def test_a_second_tap_is_not_an_error(client, session):
    shop, lead, quote = quoted_lead(session)
    assert ask_again(client, quote).status_code == 200
    second = ask_again(client, quote)
    assert second.status_code == 200
    assert second.json()["requested"] is False
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    assert len([e for e in events if e.event_type == "recheck_requested"]) == 1


def test_a_fresh_price_has_nothing_to_recheck(client, session):
    shop, lead, quote = quoted_lead(session, age_hours=2)
    before = len(notifications.OUTBOX)
    body = view(client, quote).json()
    assert body["recheck"]["can_request"] is False
    response = ask_again(client, quote)
    assert response.status_code == 409
    assert "less than 24 hours" in response.json()["detail"]
    session.refresh(lead)
    assert lead.recheck_requested_at is None
    assert len(notifications.OUTBOX) == before


def test_an_accepted_quote_cannot_be_rechecked(client, session):
    shop, lead, quote = quoted_lead(session)
    accepted = client.post(f"/api/public/quotes/{quote.public_token}/accept")
    assert accepted.status_code == 200, accepted.text
    body = view(client, quote).json()
    assert body["recheck"]["reason_code"] == "accepted"
    assert ask_again(client, quote).status_code == 409


def test_an_unknown_token_writes_nothing(client, session):
    response = client.post("/api/public/quotes/" + "z" * 40 + "/recheck")
    assert response.status_code == 404


# ------------------------------------------------------------------------------- the desk

def test_the_desk_can_see_who_asked(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)

    desk = client.get(f"/api/admin/leads/{lead.id}/quote", headers=ADMIN).json()
    assert desk["recheck"]["requested_at"]
    assert desk["recheck"]["age_hours"] == 49

    listed = client.get("/api/admin/leads", headers=ADMIN).json()["leads"]
    row = [r for r in listed if r["id"] == str(lead.id)][0]
    assert row["recheck_requested_at"]
