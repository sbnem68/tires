"""The recheck row: a driver asked us to make a price true again, and it has to land somewhere.

`quotes.request_recheck` stamps the lead, writes the event and alerts the desk. Until this slice the
stamp was read only by the quote page and the lead panel, so the warmest signal in the funnel - someone
who has a price in hand and came back to say it still matters - appeared on no list an operator works
from. These tests pin the row to the desk, pin it above everything else, and pin the two ways it should
leave: answered, or closed.

The alternative failure is worse than a missing row: a recheck that stays on the desk after a fresh
quote went out teaches the operator to ignore the section, which is how a list stops being read.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shop_clock  # noqa: E402
import desk  # noqa: E402
import quotes  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer recheck-desk-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "recheck-desk-token")
    monkeypatch.setenv("APP_ENV", "staging")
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
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com",
                phone="9055550100")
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


def ask_again(client, quote):
    return client.post(f"/api/public/quotes/{quote.public_token}/recheck")


# ---------------------------------------------------------------------------- the row exists
def test_a_recheck_request_arrives_on_the_desk_with_the_shop_and_the_price(client, session):
    shop, lead, quote = quoted_lead(session)
    assert ask_again(client, quote).status_code == 200

    day = desk.today(session)
    assert day["counts"]["recheck"] == 1
    row = day["recheck"][0]
    assert row["lead_id"] == str(lead.id)
    assert row["shop_name"] == shop.name
    assert row["price_all_in_cents"] == 48000
    assert row["tire_size"] == SIZE
    # The row says how long the driver has been waiting on us, which is the number that decides whether
    # the second chance is still worth taking.
    assert row["waiting_minutes"] is not None and row["waiting_minutes"] >= 0


def test_the_route_serves_the_same_row(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)

    body = client.get("/api/admin/desk", headers=ADMIN).json()
    assert body["counts"]["recheck"] == 1
    assert body["recheck"][0]["lead_id"] == str(lead.id)


def test_a_recheck_sorts_above_the_call_list_and_the_headline_says_so(client, session):
    # A lead that would otherwise own the headline: asked three hours ago, past the chase threshold.
    stale_shop = make_shop(session)
    make_offer(session, stale_shop, cents=52000)
    stale = make_lead(session)
    routing.assign(session, stale)
    routing.mark_asked(session, stale, "phone")
    stale.shop_alert_sent_at = shop_clock.shift_back(datetime.now(timezone.utc), 180)
    session.flush()

    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)

    day = desk.today(session)
    assert day["counts"]["chase"] >= 1  # the chase list is real and populated
    assert day["headline"].startswith("Re-check")

    queue = desk.relay.queue(session)
    assert queue["next_action"].startswith("Re-check")
    assert lead.id != stale.id


def test_a_recheck_on_another_city_is_not_on_this_citys_desk(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)
    # Toronto has no leads of its own in this test; asking for it must not borrow Hamilton's row.
    toronto = session.query(City).filter_by(slug="toronto").one()
    other_city_day = desk.today(session, toronto.slug)
    assert other_city_day["counts"]["recheck"] == 0
    assert other_city_day["recheck"] == []


# ---------------------------------------------------------------------------- the row leaves
def test_a_fresh_quote_answers_the_request_and_the_row_goes(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)
    assert desk.today(session)["counts"]["recheck"] == 1

    # The operator re-sent the price. A quote that went out after the request is the answer: the row is
    # work, and the work is done.
    quote.sent_at = datetime.now(timezone.utc) + timedelta(minutes=1)
    session.flush()
    assert desk.today(session)["counts"]["recheck"] == 0


def test_a_second_confirmation_answers_the_request(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)
    lead.shop_confirmed_at = datetime.now(timezone.utc) + timedelta(minutes=1)
    session.flush()
    assert desk.today(session)["counts"]["recheck"] == 0


def test_a_booked_lead_is_not_a_recheck(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)
    lead.status = "booked"
    session.flush()
    assert desk.today(session)["counts"]["recheck"] == 0


def test_the_count_and_the_list_describe_the_same_thing(client, session):
    shop, lead, quote = quoted_lead(session)
    ask_again(client, quote)
    # A second lead with a quote but no request: it must not be counted, and it must not be listed.
    other = make_lead(session)
    other.recheck_requested_at = None
    session.flush()

    day = desk.today(session)
    assert day["counts"]["recheck"] == len(day["recheck"]) == 1
