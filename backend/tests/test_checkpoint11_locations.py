"""The location view: six numbers that must never be confused, and a gate that never opens a city.

The addendum's central rule is that a planning prospect count must never become a public partner count.
These tests hold that apart, hold demo rows out of every business number, and hold the expansion gate
to its measurement: five active partners and ten completed referred installs in the last full week,
displayed and never applied.

The CI seed is the three-city review seed, so the sparse market every test measures is chosen at run
time as a city with no shops rather than by name.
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

import locations  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import (City, ExpansionOverride, Install, Lead, MarketGroup, Prospect, Quote, Shop,
                    ShopOffer)  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer location-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "location-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def sparse_city(session):
    """A city with no shops at all, so every count in it starts from zero."""
    used = set(session.scalars(select(Shop.city_id)).all())
    for candidate in session.scalars(select(City).order_by(City.slug)).all():
        if candidate.id not in used:
            return candidate
    raise AssertionError("expected at least one city without shops in the seed")


def make_shop(session, target=None, is_demo=False, status="active", capacity=4):
    target = target or sparse_city(session)
    shop = Shop(city_id=target.id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status=status, is_demo=is_demo,
                install_capacity_per_day=capacity, sells_used_tires=True,
                email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, is_demo=False):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=52000, status="active", is_demo=is_demo,
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=now, price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True)
    session.add(offer)
    session.flush()
    return offer


def make_install(session, shop, week, is_demo=False):
    now = datetime.now(timezone.utc)
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="completed",
                requested_city_id=shop.city_id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name="Dana",
                email="dana@example.com", preferred_contact_method="email",
                consent_given=True, consent_text="ok", consent_at=now, is_demo=is_demo)
    session.add(lead)
    session.flush()
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status="accepted",
                  package_type="set_of_4", tire_count=4, brand="Michelin", condition="new",
                  tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                  expires_at=now + timedelta(hours=72), accepted_at=now,
                  appointment_at=now + timedelta(hours=20))
    session.add(quote)
    session.flush()
    install = Install(lead_id=lead.id, quote_id=quote.id, shop_id=shop.id,
                      package_type="set_of_4", tire_size=SIZE, install_value_cents=52000,
                      referral_fee_cents=4500, completed_at=now, statement_week_start=week,
                      payment_status="pending", is_demo=is_demo)
    session.add(install)
    session.flush()
    return install


def row_for(body, slug):
    return next(row for row in body["cities"] if row["slug"] == slug)


def group_for(body, city_id):
    return next(group for group in body["groups"]
                if any(row["id"] == city_id for row in group["cities"]))


def baseline(client):
    return client.get("/api/admin/locations", headers=ADMIN).json()


# --------------------------------------------------------------------------- the six numbers
def test_planning_counts_stay_supplied_estimates_not_partner_counts(client, session):
    target = sparse_city(session)
    group = session.get(MarketGroup, target.market_group_id)
    before = baseline(client)
    carried = group_for(before, str(target.id))

    session.add(Prospect(city_id=target.id, business_name="Sparse Tire", contact_status="not_contacted"))
    session.flush()
    after = group_for(baseline(client), str(target.id))

    assert carried["planning_prospect_count"] == group.planning_prospect_count
    # Real rows move the imported count; they never move the supplied estimate.
    assert after["planning_prospect_count"] == carried["planning_prospect_count"]
    assert after["totals"]["imported_prospects"] == carried["totals"]["imported_prospects"] + 1


def test_a_prospect_is_counted_separately_from_a_partner(client, session):
    target = sparse_city(session)
    before = row_for(baseline(client), target.slug)
    session.add(Prospect(city_id=target.id, business_name="Kingston Tire", contact_status="not_contacted"))
    session.add(Prospect(city_id=target.id, business_name="Cataraqui Tire", contact_status="contacted"))
    session.flush()

    after = row_for(baseline(client), target.slug)

    assert after["imported_prospects"] == before["imported_prospects"] + 2
    assert after["contacted_prospects"] == before["contacted_prospects"] + 1
    assert after["active_partners"] == before["active_partners"]


def test_a_publishable_offer_needs_a_real_active_shop(client, session):
    target = sparse_city(session)
    before = row_for(baseline(client), target.slug)
    shop = make_shop(session, target=target)
    make_offer(session, shop)

    after = row_for(baseline(client), target.slug)

    assert after["active_partners"] == before["active_partners"] + 1
    assert after["publishable_offers"] == before["publishable_offers"] + 1


# --------------------------------------------------------------------------- demo never counts
def test_demo_shops_offers_and_installs_are_not_business_results(client, session):
    week = locations.last_full_week()
    target = sparse_city(session)
    before = row_for(baseline(client), target.slug)
    shop = make_shop(session, target=target, is_demo=True)
    make_offer(session, shop, is_demo=True)
    make_install(session, shop, week, is_demo=True)

    after = row_for(baseline(client), target.slug)

    assert after["active_partners"] == before["active_partners"]
    assert after["publishable_offers"] == before["publishable_offers"]
    assert after["installs_last_week"] == before["installs_last_week"]


# --------------------------------------------------------------------------- the gate
def test_the_gate_is_met_at_five_partners_and_ten_installs_and_still_waits(client, session):
    week = locations.last_full_week()
    target = sparse_city(session)
    for _ in range(5):
        shop = make_shop(session, target=target)
        for _ in range(2):
            make_install(session, shop, week)

    row = row_for(baseline(client), target.slug)

    assert row["expansion"]["status"] == "met"
    assert row["expansion"]["sentence"] == "Expansion threshold met — awaiting Sam's approval."
    # Displayed, not applied: the city is still not live.
    assert row["launch_status"] != "live"
    assert session.get(City, target.id).launch_status != "live"


def test_a_shortfall_names_both_numbers_rather_than_a_bare_no(client, session):
    target = sparse_city(session)
    row = row_for(baseline(client), target.slug)

    assert row["expansion"]["status"] == "not_met"
    assert "active partner" in row["expansion"]["sentence"]
    assert "completed install" in row["expansion"]["sentence"]


def test_a_recorded_exception_is_shown_and_never_hidden(client, session):
    target = sparse_city(session)
    session.add(ExpansionOverride(city_id=target.id, override_type="five_shop_exception",
                                  approved_by="Sam", approved_at=datetime.now(timezone.utc),
                                  reason="Sparse market", measurement_scope="This city only"))
    session.flush()

    row = row_for(baseline(client), target.slug)

    assert row["expansion"]["status"] == "override"
    assert "approved by Sam" in row["expansion"]["sentence"]


def test_the_view_is_read_only(client, session):
    target = sparse_city(session)
    before = target.launch_status
    client.get("/api/admin/locations", headers=ADMIN)
    assert session.get(City, target.id).launch_status == before


def test_the_directory_requires_the_admin_token(client):
    assert client.get("/api/admin/locations").status_code == 401
