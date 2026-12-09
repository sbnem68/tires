"""What happens when a shop says the set has gone.

Two promises used to be made and neither was kept. The shop was told "we stop asking, and the driver
gets the closest alternatives" while the driver's confirmation email said "we'll send the closest
alternatives" - and no code produced any: the answer was recorded, the lead kept its assignment, and
the chase list went on ringing a shop that had already said no.

This slice keeps the promise the cheap way: `routing.candidates` already ranks every agreed offer in
the city, so a "gone" answer now hands those alternatives to the operator, takes the lead off the chase
list, and the two sentences were rewritten to describe exactly that.

The tests are about the two halves agreeing - a row with real shops on it, and no shop asked twice.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import desk  # noqa: E402
import relay  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
import shop_reply  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer gone-desk-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "gone-desk-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, name=None):
    shop = Shop(city_id=city(session).id, name=name or f"Shop {uuid.uuid4().hex[:6]}",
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


def gone_lead(session, asked_minutes_ago=120):
    """Two shops with a price; the first one is asked and answers "gone"."""
    asked = make_shop(session, name="Asked Shop")
    make_offer(session, asked, cents=44000)  # cheapest, so it wins the assignment
    spare = make_shop(session, name="Spare Shop")
    make_offer(session, spare, cents=49000)
    lead = make_lead(session)
    routing.assign(session, lead)
    routing.mark_asked(session, lead, "phone")
    lead.shop_alert_sent_at = datetime.now(timezone.utc) - timedelta(minutes=asked_minutes_ago)
    routing.record_answer(session, lead, {"outcome": "unavailable", "note": "Sold the last set this morning."})
    session.flush()
    assert lead.assigned_shop_id == asked.id
    return asked, spare, lead


# ---------------------------------------------------------------------------- the alternatives
def test_a_gone_answer_puts_the_other_shops_on_the_desk(client, session):
    asked, spare, lead = gone_lead(session)

    day = desk.today(session)
    assert day["counts"]["gone"] == 1
    row = day["gone"][0]
    assert row["lead_id"] == str(lead.id)
    assert row["gone_shop_name"] == asked.name
    assert "Sold the last set" in (row["answer_note"] or "")
    names = [item["shop_name"] for item in row["alternatives"]]
    assert spare.name in names
    assert asked.name not in names  # the shop that said no is not an alternative
    assert row["exact"] is True


def test_the_route_serves_the_same_row(client, session):
    asked, spare, lead = gone_lead(session)
    body = client.get("/api/admin/desk", headers=ADMIN).json()
    assert body["counts"]["gone"] == 1
    assert body["gone"][0]["alternatives"][0]["shop_name"] == spare.name


def test_a_gone_lead_is_no_longer_chased(client, session):
    # 120 minutes of silence would have made this the loudest item on the desk before the answer came in.
    asked, spare, lead = gone_lead(session, asked_minutes_ago=120)

    day = desk.today(session)
    assert day["counts"]["chase"] == 0
    assert day["chase"] == []
    assert all(item["lead_id"] != str(lead.id) for item in day["awaiting_shop"])


def test_a_gone_lead_is_not_offered_as_waiting_work_either(client, session):
    asked, spare, lead = gone_lead(session)
    day = desk.today(session)
    # The request has an answer, so it is not "to send"; it is not "with a shop" either. It lives in
    # exactly one place: the gone row, with what to offer next.
    assert day["counts"]["waiting"] == 0
    assert all(item["lead_id"] != str(lead.id) for item in day["waiting"])
    assert all(item["lead_id"] != str(lead.id) for item in day["no_offer"])


def test_the_headline_names_the_shop_that_said_no_and_the_one_to_try(client, session):
    asked, spare, lead = gone_lead(session)
    day = desk.today(session)
    queue = desk.relay.queue(session)
    assert asked.name in queue["next_action"]
    assert spare.name in queue["next_action"]
    assert day["headline"] == queue["next_action"]


def test_when_nothing_else_is_priced_the_row_says_it_is_a_shop_call(client, session):
    asked = make_shop(session, name="Only Shop")
    make_offer(session, asked, cents=44000)
    lead = make_lead(session)
    routing.assign(session, lead)
    routing.mark_asked(session, lead, "phone")
    routing.record_answer(session, lead, {"outcome": "unavailable", "note": "Gone."})
    session.flush()

    row = desk.today(session)["gone"][0]
    assert row["alternatives"] == []
    assert row["exact"] is False
    assert "shop call" in row["why_now"]
    assert "call a shop" in desk.relay.queue(session)["next_action"]


def test_a_confirmed_lead_is_not_a_gone_row(client, session):
    asked = make_shop(session)
    make_offer(session, asked, cents=44000)
    lead = make_lead(session)
    routing.assign(session, lead)
    routing.mark_asked(session, lead, "phone")
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 44000})
    session.flush()
    assert desk.today(session)["counts"]["gone"] == 0


# ---------------------------------------------------------------------------- the words
def test_the_shop_is_not_told_the_driver_gets_something_automatically():
    hint = shop_reply.CHOICE_HINTS["unavailable"]
    assert "stop asking" in hint
    assert "alternatives" not in hint  # the shop is not promised a machine that does not exist


def test_the_driver_is_promised_only_what_one_operator_can_keep(client, session):
    # The confirmation a driver receives is built from the same notice; the sentence must describe a
    # step the desk can actually take, so "we can confirm" is in it and "automatically" is not.
    import notifications

    lead = make_lead(session)
    text = notifications.driver_confirmation_text(lead, "Hamilton")
    assert "closest alternatives" in text
    assert "can confirm" in text
    assert "automatic" not in text.lower()
