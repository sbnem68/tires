"""The loop that closes without a person: first price in, live, one tap a week, switch off if wanted.

Before AG-0073 a signed shop could hold four perfect prices and still be invisible, because nothing
flipped it from `onboarding` to `active` and any change went back to a draft an operator had to publish.
These tests pin the three things that make the loop real - activation on the first honest price, the
self-publish band, and the one-tap weekly confirm - plus the switch and the link the plans assume.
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
import notifications  # noqa: E402
import offers  # noqa: E402
import receipt  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer loop-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "loop-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def make_shop(session, slug=None, status="onboarding", capacity=4, address="12 Main St",
              is_demo=False):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status=status,
                install_capacity_per_day=capacity, sells_used_tires=True,
                address=address, is_demo=is_demo, email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, status="active", confirmed_at=None, brand="Michelin",
               size=SIZE):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand=brand,
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[size],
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


def public_ids(client):
    response = client.get("/api/public/offers",
                          params={"city": "hamilton", "need": "buy_4_tires", "size": SIZE})
    assert response.status_code == 200, response.text
    return [o["id"] for o in response.json()["offers"]]


# --------------------------------------------------------------------------- the band

def test_a_change_inside_the_band_publishes_at_once(client, session):
    shop = make_shop(session, status="active")
    offer = make_offer(session, shop)
    token = intake.issue_token(session, shop)
    session.flush()
    assert str(offer.id) in public_ids(client)

    response = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm",
                           json={"price_all_in": "480"})
    assert response.status_code == 200, response.text
    assert "showing to drivers" in response.json()["message"].lower()
    session.refresh(offer)
    assert offer.status == "active"
    assert offer.price_all_in_cents == 48000
    assert offer.confirmed_via == "intake"
    # The new number is the one a driver is shown, immediately.
    assert str(offer.id) in public_ids(client)


def test_a_change_on_a_paused_offer_never_republishes_it(client, session):
    shop = make_shop(session, status="active")
    offer = make_offer(session, shop, status="inactive")
    token = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm",
                           json={"price_all_in": "510"})
    assert response.status_code == 200, response.text
    session.refresh(offer)
    assert offer.status != "active"


# --------------------------------------------------------------------------- activation

def test_one_honest_price_makes_the_shop_live(client, session):
    shop = make_shop(session)  # onboarding, capacity 4, an address
    offer = make_offer(session, shop)
    token = intake.issue_token(session, shop)
    session.flush()
    assert shop.status == "onboarding"
    assert str(offer.id) not in public_ids(client)

    response = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={})
    assert response.status_code == 200, response.text
    assert response.json()["went_live"] is True
    session.refresh(shop)
    assert shop.status == "active"
    assert shop.went_live_at is not None
    assert str(offer.id) in public_ids(client)


@pytest.mark.parametrize("capacity,address", [(0, "12 Main St"), (4, None), (4, "   ")])
def test_activation_waits_for_all_three_facts(session, capacity, address):
    shop = make_shop(session, capacity=capacity, address=address)
    offer = make_offer(session, shop)
    assert offers.maybe_activate(session, shop) is False
    session.refresh(shop)
    assert shop.status == "onboarding"
    assert shop.went_live_at is None
    assert offer.status == "active"  # the price is fine; the shop is not yet a listing


def test_a_shop_with_no_fresh_price_is_not_activated(session):
    shop = make_shop(session)
    # A draft is not a live price and an 8-day-old confirmation is not fresh.
    make_offer(session, shop, status="draft")
    make_offer(session, shop, confirmed_at=datetime.now(timezone.utc) - timedelta(days=8))
    assert offers.maybe_activate(session, shop) is False
    session.refresh(shop)
    assert shop.status == "onboarding"


def test_a_demo_shop_is_never_activated(session):
    shop = make_shop(session, is_demo=True)
    make_offer(session, shop)
    assert offers.maybe_activate(session, shop) is False
    session.refresh(shop)
    assert shop.status == "onboarding"


def test_a_paused_shop_is_left_to_the_operator(session):
    shop = make_shop(session, status="paused")
    make_offer(session, shop)
    assert offers.maybe_activate(session, shop) is False
    session.refresh(shop)
    assert shop.status == "paused"


# --------------------------------------------------------------------------- one tap

def test_confirm_all_confirms_only_the_prices_that_need_a_tap(client, session):
    shop = make_shop(session, status="active")
    stale_a = make_offer(session, shop, confirmed_at=datetime.now(timezone.utc) - timedelta(days=8))
    stale_b = make_offer(session, shop, cents=61000, brand="Pirelli", size="215/60R16",
                         confirmed_at=datetime.now(timezone.utc) - timedelta(days=9))
    fresh = make_offer(session, shop, cents=58000, brand="Goodyear", size="225/65R17")
    draft = make_offer(session, shop, cents=64000, brand="Continental", size="235/55R18",
                       status="draft")
    fresh_before = fresh.confirmed_at
    token = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/shop/{token}/offers/confirm-all")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["confirmed"] == 2
    assert body["skipped"] == 2
    assert "2 prices confirmed" in body["message"]

    for offer in (stale_a, stale_b):
        session.refresh(offer)
        assert offer.status == "active"
        assert offers.is_fresh(offer)
    session.refresh(draft)
    assert draft.status == "draft"
    session.refresh(fresh)
    assert fresh.confirmed_at == fresh_before  # already inside the week: not re-stamped


def test_one_tap_can_go_live_on_its_own(client, session):
    shop = make_shop(session)  # onboarding
    offer = make_offer(session, shop, confirmed_at=datetime.now(timezone.utc) - timedelta(days=8))
    token = intake.issue_token(session, shop)
    session.flush()

    body = client.post(f"/api/shop/{token}/offers/confirm-all").json()
    assert body["confirmed"] == 1
    assert body["went_live"] is True
    assert "eligible prices can now show to drivers" in body["message"]
    session.refresh(shop)
    assert shop.status == "active"


# --------------------------------------------------------------------------- the switch

def test_the_reminder_switch_turns_off_and_back_on(client, session):
    shop = make_shop(session, status="active")
    token = intake.issue_token(session, shop)
    session.flush()
    assert shop.nudge_opt_in is True

    off = client.post(f"/api/shop/{token}/quiet", json={"opt_in": False})
    assert off.status_code == 200, off.text
    assert off.json()["nudge_opt_in"] is False
    assert "weekly numbers still arrive" in off.json()["message"]

    on = client.post(f"/api/shop/{token}/quiet", json={"opt_in": True})
    assert on.json()["nudge_opt_in"] is True
    session.refresh(shop)
    assert shop.nudge_opt_in is True


def test_the_switch_with_no_body_flips_once(client, session):
    shop = make_shop(session, status="active")
    token = intake.issue_token(session, shop)
    session.flush()
    assert client.post(f"/api/shop/{token}/quiet").json()["nudge_opt_in"] is False
    assert client.post(f"/api/shop/{token}/quiet").json()["nudge_opt_in"] is True


# --------------------------------------------------------------------------- the truth on the page

def test_the_shop_page_says_whether_drivers_can_see_it(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    token = intake.issue_token(session, shop)
    session.flush()

    view = client.get(f"/api/shop/{token}").json()
    assert view["visibility"]["showing"] is False
    assert "onboarding" in view["visibility"]["reason"]
    assert view["visibility"]["went_live_at"] is None
    assert view["shop"]["nudge_opt_in"] is True

    intake.confirm_all(session, shop)
    session.commit()
    view = client.get(f"/api/shop/{token}").json()
    assert view["visibility"]["showing"] is True
    assert view["visibility"]["reason"] is None
    assert view["visibility"]["went_live_at"] is not None


# --------------------------------------------------------------------------- the link and the reply

def test_the_receipt_carries_the_link_after_a_rotation(client, session):
    shop = make_shop(session, status="active")
    old = intake.issue_token(session, shop)
    text = receipt.receipt_text(session, shop)["text"]
    assert old in text

    new = intake.issue_token(session, shop)  # rotating kills the old link
    session.flush()
    text = receipt.receipt_text(session, shop)["text"]
    assert new in text
    assert old not in text


def test_every_message_can_carry_a_reply_to(monkeypatch):
    monkeypatch.setenv("EMAIL_REPLY_TO", "sam@tires4today.ca")
    assert notifications.email_reply_to() == "sam@tires4today.ca"
    monkeypatch.delenv("EMAIL_REPLY_TO")
    assert notifications.email_reply_to() == ""
