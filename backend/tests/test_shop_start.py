"""The first ten minutes: a shop's own two numbers, its first price, the week, and what arrives.

The onboarding plan's argument is that a shop decides in the first ten minutes whether signing was
worth it, and that the four things it needs to see in that time are already in the product - they were
just spread across four screens a shop never opened. These tests pin what the one screen must never do:
invent a number the shop did not give us, show a desk card the driver would not see, or lose the
shop's place when the link is reopened on a different phone.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"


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
    monkeypatch.setenv("ADMIN_TOKEN", "start-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def make_shop(session, slug=None, status="onboarding", capacity=4, address=None, **kw):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status=status,
                address=address, install_capacity_per_day=capacity, sells_used_tires=True,
                email="shop@example.com", **kw)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, status="active", confirmed_at=None):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status=status,
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=confirmed_at if confirmed_at is not None else now,
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


# --------------------------------------------------------------------------- beat 1: their numbers

def test_the_shop_can_enter_its_own_two_numbers_and_get_them_back(client, session):
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/shop/{token}/numbers",
                           json={"avg_set": "640", "wanted_sets_week": 12})
    assert response.status_code == 200, response.text
    assert response.json()["avg_set_cents"] == 64000
    assert response.json()["wanted_sets_week"] == 12

    view = client.get(f"/api/shop/{token}/start").json()
    assert view["numbers"] == {"avg_set_cents": 64000, "wanted_sets_week": 12}
    assert view["onboarding_step"] >= 2


def test_skipping_the_numbers_is_allowed_and_stores_nothing(client, session):
    """Both questions are optional. A shop that declines must not be handed a made-up figure later."""
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    session.flush()
    assert client.post(f"/api/shop/{token}/numbers", json={}).status_code == 200
    view = client.get(f"/api/shop/{token}/start").json()
    assert view["numbers"] == {"avg_set_cents": None, "wanted_sets_week": None}
    assert view["arithmetic"] is None


def test_a_number_that_is_not_a_number_is_refused_rather_than_guessed(client, session):
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    session.flush()
    assert client.post(f"/api/shop/{token}/numbers",
                       json={"avg_set": "about six hundred"}).status_code == 422
    assert client.post(f"/api/shop/{token}/numbers",
                       json={"wanted_sets_week": -3}).status_code == 422
    assert client.post(f"/api/shop/{token}/numbers",
                       json={"wanted_sets_week": "lots"}).status_code == 422
    session.refresh(shop)
    assert shop.avg_set_cents is None and shop.wanted_sets_week is None


# --------------------------------------------------------------------------- beat 4: the arithmetic

def test_the_arithmetic_uses_only_the_shops_numbers_and_says_when_the_fee_applies(client, session):
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    client.post(f"/api/shop/{token}/numbers", json={"avg_set": "640", "wanted_sets_week": 10})

    arithmetic = client.get(f"/api/shop/{token}/start").json()["arithmetic"]
    assert arithmetic["sets_per_month"] == 40
    assert arithmetic["monthly_work_cents"] == 64000 * 40
    assert arithmetic["fee_per_set_cents"] == shop.referral_fee_set_cents
    assert arithmetic["fee_if_all_came_cents"] == shop.referral_fee_set_cents * 40
    assert "turns up" in arithmetic["note"]


def test_the_arithmetic_never_claims_a_shop_will_get_work(client, session):
    """No projection, no "shops like you", no range. It multiplies what the shop typed and stops."""
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    client.post(f"/api/shop/{token}/numbers", json={"avg_set": "500", "wanted_sets_week": 0})
    arithmetic = client.get(f"/api/shop/{token}/start").json()["arithmetic"]
    assert arithmetic["monthly_work_cents"] == 0
    assert arithmetic["fee_if_all_came_cents"] == 0
    assert set(arithmetic) == {
        "avg_set_cents", "sets_per_week", "sets_per_month", "monthly_work_cents",
        "fee_per_set_cents", "fee_if_all_came_cents", "note",
    }


# --------------------------------------------------------------------------- beat 2: the desk card

def test_the_preview_is_the_same_card_a_driver_would_see(client, session):
    shop = make_shop(session, status="active")
    offer = make_offer(session, shop, cents=52000)
    token = intake.issue_token(session, shop)
    view = client.get(f"/api/shop/{token}/start").json()

    expected = offers.serialize_public_offer(offer, offer.tire_sizes[0])
    assert view["preview"] is not None
    assert view["preview"]["is_preview"] is True
    assert {k: v for k, v in view["preview"].items() if k != "is_preview"} == expected


def test_a_shop_with_no_price_gets_no_preview_rather_than_a_placeholder(client, session):
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    assert client.get(f"/api/shop/{token}/start").json()["preview"] is None


# --------------------------------------------------------------------------- beat 3: where they stopped

def test_the_step_only_moves_forward_so_a_reopened_link_never_goes_back(client, session):
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    session.flush()

    assert client.post(f"/api/shop/{token}/step", json={"step": 4}).json()["onboarding_step"] == 4
    assert client.post(f"/api/shop/{token}/step", json={"step": 2}).json()["onboarding_step"] == 4
    assert client.post(f"/api/shop/{token}/step", json={"step": 9}).status_code == 422
    assert client.post(f"/api/shop/{token}/step", json={"step": "later"}).status_code == 422


def test_the_start_view_carries_visibility_so_the_screen_can_say_why_nothing_shows(client, session):
    hidden = make_shop(session, status="onboarding", capacity=0)
    token = intake.issue_token(session, hidden)
    view = client.get(f"/api/shop/{token}/start").json()
    assert view["visibility"]["showing"] is False
    assert "installs per day" in view["visibility"]["reason"]
    assert view["shop"]["name"] == hidden.name


def test_an_unknown_token_reveals_nothing(client):
    assert client.get("/api/shop/unknown-token-000000000000/start").status_code == 404
    assert client.post("/api/shop/unknown-token-000000000000/numbers",
                       json={"avg_set": "500"}).status_code == 404
