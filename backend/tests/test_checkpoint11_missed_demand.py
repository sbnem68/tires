"""Missed demand: where drivers asked for a size and no live price answers.

The risk this screen carries is the one every count carries, doubled: a number that mixes two
different things reads as one fact. So these tests pin the two figures apart - a size nobody prices
today, and a request that ended without an install - and pin the supply side to what a driver could
actually be shown: an active, confirmed, non-demo price behind a shop that passes its visibility gate.
A price that fails any of those is not a price a driver can accept, so it cannot close a gap.

They also pin the two refusals: no token, no signal, and an unknown city is a 404 rather than an empty
screen that looks like a market with nothing missing.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import missed_demand  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Shop, ShopOffer  # noqa: E402

# A size the seed's demo offers do not carry (they price 205/55R16 only), so a gap here is this test's
# own row and not a coincidence of the fixture data.
SIZE = "225/65R17"
OTHER = "215/60R16"
ADMIN = {"Authorization": "Bearer missed-demand-token"}


@pytest.fixture()
def session():
    conn = engine.connect()
    trans = conn.begin()
    s = Session(bind=conn, join_transaction_mode="create_savepoint")
    # These tests exercise an open market unless a test explicitly closes it.
    hamilton = s.query(City).filter_by(slug="hamilton").one()
    hamilton.launch_status = "live"
    hamilton.public_listing_enabled = True
    hamilton.launch_approved_by = "test"
    hamilton.launch_approved_at = datetime.now(timezone.utc)
    hamilton.launched_at = datetime.now(timezone.utc)
    s.flush()
    try:
        yield s
    finally:
        s.close()
        trans.rollback()
        conn.close()


@pytest.fixture()
def client(session, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "missed-demand-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, status="active", capacity=4, is_demo=False):
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"m-{uuid.uuid4().hex[:8]}", status=status,
                install_capacity_per_day=capacity, is_demo=is_demo,
                sells_used_tires=True, email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, size=SIZE, fresh=True, status="active", package="set_of_4"):
    now = datetime.now(timezone.utc)
    confirmed = now - timedelta(minutes=5) if fresh else now - timedelta(days=30)
    offer = ShopOffer(
        shop_id=shop.id, package_type=package, tire_count=2 if package == "pair" else 4, brand="Nokian",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[size],
        price_all_in_cents=62000, status=status, valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=confirmed,
        price_week_start=confirmed.date(), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, status="new", size=SIZE, days_old=1, need="buy_4", **kw):
    created = datetime.now(timezone.utc) - timedelta(days=days_old)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=status,
        requested_city_id=city(session).id,
        need_type=need, tire_size=size, tire_size_normalized=size, tire_type="all_season",
        budget="600_800", urgency="this_week",
        email="driver@example.com", preferred_contact_method="email", consent_given=True,
        consent_text="ok", consent_at=created, created_at=created, **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def row_for(body, slug="hamilton"):
    return next(c for c in body["cities"] if c["city_slug"] == slug)


def gap_for(body, size=SIZE, slug="hamilton"):
    return next(g for g in row_for(body, slug)["gaps"] if g["tire_size"] == size)


def gap_sizes(body, slug="hamilton"):
    """Every unpriced size in a city, or an empty list when the city has no gap at all.

    A city with nothing unpriced is left out of the payload rather than returned with an empty table, so
    a test that asserts a size is *covered* must not assume the city row exists.
    """
    return [gap["tire_size"] for row in body["cities"] if row["city_slug"] == slug
            for gap in row["gaps"]]


def test_a_size_nobody_prices_is_reported_with_its_own_counts(client, session):
    make_lead(session, "new", size=SIZE)
    make_lead(session, "lost", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    gap = gap_for(body)

    assert gap["asked"] == 2
    assert gap["lost"] == 1
    assert gap["open"] == 1
    assert gap["installs"] == 0


def test_a_live_confirmed_price_from_a_visible_shop_closes_the_gap(client, session):
    shop = make_shop(session)
    make_offer(session, shop, size=SIZE)
    make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert SIZE not in gap_sizes(body)


def test_a_price_behind_a_closed_gate_does_not_close_the_gap(client, session):
    # Onboarding, so the public query would hide every price this shop has: the size is unsold to a
    # driver even though the operator's records hold a price for it.
    shop = make_shop(session, status="onboarding")
    make_offer(session, shop, size=SIZE)
    make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert gap_for(body)["asked"] == 1


def test_a_shop_with_no_capacity_set_does_not_close_the_gap(client, session):
    shop = make_shop(session, capacity=None)
    make_offer(session, shop, size=SIZE)
    make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert gap_for(body)["asked"] == 1


def test_a_demo_shop_price_does_not_close_a_real_gap(client, session):
    shop = make_shop(session, is_demo=True)
    make_offer(session, shop, size=SIZE)
    make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert gap_for(body)["asked"] == 1


def test_a_price_older_than_the_week_does_not_close_the_gap(client, session):
    shop = make_shop(session)
    make_offer(session, shop, size=SIZE, fresh=False)
    make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert gap_for(body)["asked"] == 1


def test_the_gap_and_the_install_are_two_figures_and_never_merged(client, session):
    # Two drivers wanted a size nobody sells; one of them came in anyway (a size was found elsewhere).
    # The install does not reduce the gap, because the gap is about supply today, not about blame.
    make_lead(session, "new", size=SIZE)
    make_lead(session, "completed", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    gap = gap_for(body)

    assert gap["asked"] == 2
    assert gap["installs"] == 1
    assert gap["open"] == 1


def test_requests_outside_the_window_are_not_counted(client, session):
    make_lead(session, "new", size=SIZE, days_old=40)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert SIZE not in gap_sizes(body)


def test_only_the_marketplace_s_own_non_demo_demand_counts(client, session):
    make_lead(session, "new", size=SIZE, lead_origin="shop_organic")
    make_lead(session, "new", size=SIZE, is_demo=True)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert SIZE not in gap_sizes(body)


def test_the_city_filter_narrows_the_signal_and_an_unknown_city_is_a_404(client, session):
    make_lead(session, "new", size=SIZE)
    toronto = city(session, "toronto")
    session.add(Lead(
        idempotency_key=str(uuid.uuid4()), status="new", requested_city_id=toronto.id,
        need_type="buy_4", tire_size=OTHER, tire_size_normalized=OTHER,
        email="driver@example.com", preferred_contact_method="email", consent_given=True,
        consent_text="ok", consent_at=datetime.now(timezone.utc),
    ))
    session.flush()

    narrowed = client.get("/api/admin/missed-demand?city=toronto", headers=ADMIN).json()
    assert [c["city_slug"] for c in narrowed["cities"]] == ["toronto"]

    missing = client.get("/api/admin/missed-demand?city=atlantis", headers=ADMIN)
    assert missing.status_code == 404


def test_the_days_window_is_stated_and_bounded(client, session):
    assert client.get("/api/admin/missed-demand", headers=ADMIN).json()["days"] == 30

    too_short = client.get("/api/admin/missed-demand?days=0", headers=ADMIN)
    too_long = client.get("/api/admin/missed-demand?days=400", headers=ADMIN)
    assert too_short.status_code == 422
    assert too_long.status_code == 422


def test_the_signal_carries_no_contact_detail(client, session):
    make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()

    assert "driver@example.com" not in str(body)
    assert "phone" not in str(body)
    for gap in row_for(body)["gaps"]:
        for forbidden in ("email", "phone", "first_name", "contact"):
            assert forbidden not in gap


def test_the_signal_needs_a_token(client, session):
    make_lead(session, "new", size=SIZE)
    assert client.get("/api/admin/missed-demand").status_code == 401


def test_the_report_is_ordered_by_the_size_most_drivers_want(client, session):
    for _ in range(3):
        make_lead(session, "new", size=SIZE)
    make_lead(session, "new", size=OTHER)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    gaps = row_for(body)["gaps"]

    assert gaps[0]["tire_size"] == SIZE
    assert gaps[0]["asked"] == 3
    assert body["top"]["tire_size"] == SIZE
    assert body["top"]["drivers"] == 3


def test_the_sentence_says_the_numbers_it_counts(client, session):
    for _ in range(2):
        make_lead(session, "new", size=SIZE)

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()

    assert "2 requests in Hamilton" in body["sentence"]
    assert SIZE in body["sentence"]
    assert "last 30 days" in body["sentence"]


def test_an_empty_market_returns_no_sentence_rather_than_a_zero(session):
    # No leads in the window is a quiet month, not a claim that nothing is missing.
    report = missed_demand.report(session, days=30, city=city(session))
    assert report["sentence"] is None
    assert report["totals"]["unpriced_sizes"] == 0


def test_closed_market_does_not_treat_saved_price_as_public(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    make_lead(session)
    city(session).public_listing_enabled = False
    session.flush()
    assert gap_for(client.get("/api/admin/missed-demand", headers=ADMIN).json())["asked"] == 1


@pytest.mark.parametrize("reason", ["expired", "not_started", "demo_offer"])
def test_nonpublic_offer_does_not_hide_size_gap(client, session, reason):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    make_lead(session)
    now = datetime.now(timezone.utc)
    if reason == "expired":
        offer.valid_until = now - timedelta(seconds=1)
    elif reason == "not_started":
        offer.valid_from = now + timedelta(days=1)
    else:
        offer.is_demo = True
    session.flush()
    assert gap_for(client.get("/api/admin/missed-demand", headers=ADMIN).json())["asked"] == 1


def test_future_requests_are_not_reported(session):
    lead = make_lead(session)
    lead.created_at = datetime.now(timezone.utc) + timedelta(days=1)
    session.flush()
    assert missed_demand.report(session, city=city(session))["totals"]["asked"] == 0


def test_public_size_search_and_city_wall_have_different_launch_gates(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    make_lead(session)
    # public_offers_query can serve this size when listing is enabled even while
    # the city wall, which requires a live launch status, cannot serve it.
    city(session).launch_status = "paused"
    session.flush()
    assert SIZE not in gap_sizes(client.get("/api/admin/missed-demand", headers=ADMIN).json())


def test_a_pair_price_does_not_cover_a_request_for_four(client, session):
    # The failure: one pair price hid every set-of-4 driver for the size, so nobody was recruited.
    make_offer(session, make_shop(session), size=SIZE, package="pair")
    make_lead(session, need="buy_4")
    make_lead(session, need="buy_2")

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    gap = gap_for(body)
    assert gap["asked"] == 1
    assert gap["missing_packages"] == ["set_of_4"]
    assert "live set-of-4 price" in body["sentence"]


def test_a_request_that_names_no_package_is_covered_by_either(client, session):
    make_offer(session, make_shop(session), size=SIZE, package="pair")
    make_lead(session, need="not_sure")

    body = client.get("/api/admin/missed-demand", headers=ADMIN).json()
    assert SIZE not in gap_sizes(body)


def test_a_size_with_no_price_names_no_single_missing_package(client, session):
    make_lead(session, need="buy_4")

    assert gap_for(client.get("/api/admin/missed-demand", headers=ADMIN).json())["missing_packages"] == []
