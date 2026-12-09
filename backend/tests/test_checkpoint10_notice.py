"""How much notice a shop needs, said out loud and enforced nowhere.

A tire is not on the rack because a website says so. The shop has to have the rubber before it can fit
it, and nothing in this build has ever asked how long that takes - so a driver could ask for a time two
hours out and a shop could say yes to something it cannot do.

The fix Sam approved is honesty, not a gate (PROPOSAL_SHOP_RELAY.md, item D): one default notice,
printed on the driver's confirmation and on the quote, and no rule anywhere. These tests hold both
halves of that - the sentence a driver reads, and the fact that a shop may still name any time it
likes, including one inside the notice.

Per ROADMAP section 1a none of this promises a slot: it says when it could usually happen.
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
import quotes  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Shop, ShopOffer  # noqa: E402

SIZE = "225/45R17"
ADMIN = {"Authorization": "Bearer notice-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "notice-token")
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


def make_shop(session):
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com")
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
        price_week_start=now - timedelta(days=now.weekday()), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="new",
        requested_city_id=city(session).id, need_type="buy_4",
        tire_size=SIZE, tire_size_normalized=SIZE,
        tire_type="all_season", urgency="this_week", budget="400_600",
        email="driver@example.com", first_name="Dana", phone="9055550142",
        preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def asked_lead(session, **kw):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session, **kw)
    routing.assign(session, lead)
    routing.send_alert(session, lead)
    session.flush()
    return shop, lead


# --------------------------------------------------------------------------- the arithmetic

def test_notice_is_a_day_out_and_lands_on_a_weekday_morning():
    # Wednesday 10am in Hamilton: a day later, same time, and nothing moves.
    wednesday = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    assert routing.earliest_realistic(wednesday) == datetime(2026, 12, 10, 10, 0,
                                                            tzinfo=timezone.utc)
    # Friday 3pm: a day later is Saturday, so it waits for Monday at 9 local, not Saturday night.
    friday = datetime(2026, 12, 11, 20, 0, tzinfo=timezone.utc)  # 3pm in Toronto
    at = routing.earliest_realistic(friday)
    local = at.astimezone(routing.DRIVER_TZ)
    assert local.weekday() == 0  # Monday
    assert (local.hour, local.minute) == (9, 0)


def test_the_sentence_names_a_date_and_says_notice_rather_than_a_slot():
    wednesday = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    line = routing.notice_line(wednesday)
    assert "a day's notice" in line
    assert "Thursday, December 10" in line
    # The product model's forbidden words: this is a usually, not a hold, a lock or a booking.
    assert not any(word in line.lower() for word in ("locked", "booked", "reserved", "confirm"))


# --------------------------------------------------------------------------- the two driver screens

def test_the_driver_confirmation_carries_the_same_sentence(client, session):
    lead = make_lead(session)
    message = notifications.driver_confirmation_text(lead, "Hamilton")
    assert routing.notice_line() in message
    # Said once, after the promise to come back with options, not instead of it.
    assert message.index("We'll email you") < message.index("a day's notice")


def test_the_confirmation_states_how_many_tires_were_asked_for(client, session):
    """The driver's copy of the request names the count in the same words the shop is given."""
    four = notifications.driver_confirmation_text(make_lead(session), "Hamilton")
    assert "a set of four (4 tires)" in four
    two = make_lead(session)
    two.need_type = "buy_2"
    assert "a pair (2 tires)" in notifications.driver_confirmation_text(two, "Hamilton")
    # A need the count does not apply to invents no number.
    repair = make_lead(session)
    repair.need_type = "repair"
    assert "tires)" not in notifications.driver_confirmation_text(repair, "Hamilton")


def test_the_quote_prints_it_when_the_shop_named_no_time(client, session):
    shop, lead = asked_lead(session)
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 52000})
    quotes.auto_quote_after_answer(session, lead, actor="shop")
    quote = quotes.current_quote(session, lead)
    state = quotes.public_state(session, quote)

    assert state["appointment_at"] is None
    assert state["earliest_notice"]["hours"] == routing.MIN_NOTICE_HOURS
    assert state["earliest_notice"]["line"] == routing.notice_line()
    assert state["earliest_notice"]["label"] == routing.earliest_label(routing.earliest_realistic())


def test_the_quote_keeps_the_shop_s_own_time_and_still_publishes_the_default(client, session):
    shop, lead = asked_lead(session)
    two_hours = datetime.now(timezone.utc) + timedelta(hours=2)
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 52000,
                                          "appointment_at": two_hours.isoformat()})
    quotes.auto_quote_after_answer(session, lead, actor="shop")
    state = quotes.public_state(session, quotes.current_quote(session, lead))

    # Display only: a shop naming a time inside the notice is honoured, never refused.
    assert state["appointment_at"] is not None
    assert state["earliest_notice"]["line"] == routing.notice_line()


def test_the_shop_page_and_the_ask_are_untouched_by_the_notice(client, session):
    """No new field for the shop to maintain, and no new window taken away from it."""
    shop, lead = asked_lead(session)
    state = client.get(f"/api/public/shop-reply/{lead.ask_reply_token}").json()
    assert "notice" not in str(state).lower()
    # Nothing on the shop's page changed: the same windows, and the notice never hides one.
    import shop_reply

    known = {key for key, _label, _days, _hour, _cutoff in shop_reply.WINDOWS}
    assert {w["key"] for w in state["windows"]} <= known
    assert state["windows"]


# --------------------------------------------------------------------------- who answers

def test_the_confirmation_names_a_person_and_how_fast(client, session, monkeypatch):
    monkeypatch.setenv("OPERATOR_NAME", "Sam")
    lead = make_lead(session)
    message = notifications.driver_confirmation_text(lead, "Hamilton")
    assert "Sam answers these personally, usually within the hour, 9am-6pm." in message
    # Said after the promise to come back with options, and never about the shop's stock.
    assert message.index("We'll email you") < message.index("answers these personally")
    assert "in stock" not in message.lower()


def test_the_promise_follows_the_configured_operator(session, monkeypatch):
    import settings

    monkeypatch.setenv("OPERATOR_NAME", "Dana")
    assert settings.reply_promise().startswith("Dana answers these personally")
    monkeypatch.delenv("OPERATOR_NAME", raising=False)
    assert settings.reply_promise().startswith("Sam answers these personally")
