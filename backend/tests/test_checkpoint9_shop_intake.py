"""The shop's own side: one link, weekly confirmation, and the freshness gate that follows from it.

These tests answer the only question that matters at 300 shops without an operator in the middle:
can a shop keep a price true on its own, and does the site stop showing it the moment nobody has?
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
ADMIN = {"Authorization": "Bearer intake-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "intake-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def make_shop(session, slug=None, status="active", capacity=4):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status=status,
                install_capacity_per_day=capacity, sells_used_tires=True,
                email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, status="active", confirmed_at=None, size=SIZE):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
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
    response = client.get("/api/public/offers", params={"city": "hamilton", "need": "buy_4_tires", "size": SIZE})
    assert response.status_code == 200, response.text
    return [o["id"] for o in response.json()["offers"]]


# --------------------------------------------------------------------------- the link

def test_the_operator_issues_a_link_and_rotating_it_kills_the_old_one(client, session):
    shop = make_shop(session, slug="intake-rotate")
    first = client.post(f"/api/admin/shops/{shop.id}/intake-link", headers=ADMIN).json()
    assert first["intake_url"].startswith("https://tires4today.test/shop/")
    assert client.get(f"/api/shop/{first['intake_token']}").status_code == 200

    second = client.post(f"/api/admin/shops/{shop.id}/intake-link", headers=ADMIN).json()
    assert second["intake_token"] != first["intake_token"]
    assert client.get(f"/api/shop/{first['intake_token']}").status_code == 404
    assert client.get(f"/api/shop/{second['intake_token']}").status_code == 200


def test_an_unknown_or_short_token_is_a_404_and_says_nothing(client):
    assert client.get("/api/shop/not-a-real-token-0000000000").status_code == 404
    assert client.get("/api/shop/short").status_code == 404


# --------------------------------------------------------------------------- confirming the week

def test_confirming_extends_the_week_and_marks_the_offer_live(client, session):
    shop = make_shop(session, slug="intake-confirm")
    offer = make_offer(session, shop, confirmed_at=None)
    offer.confirmed_at = None
    session.flush()
    token = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={})
    assert response.status_code == 200, response.text
    body = response.json()["offer"]
    assert body["state"] == "live"
    assert body["confirmed_at"] is not None

    session.refresh(offer)
    assert offer.confirmed_via == "intake"
    assert offer.price_week_start == offers.week_start()
    assert offer.valid_until >= offers.week_end() - timedelta(seconds=1)
    assert str(offer.id) in public_ids(client)


def test_a_stale_price_leaves_the_site_and_comes_back_when_confirmed(client, session):
    """The whole point of the weekly window, end to end."""
    shop = make_shop(session, slug="intake-stale")
    offer = make_offer(session, shop, confirmed_at=datetime.now(timezone.utc) - timedelta(days=21))
    session.flush()
    assert str(offer.id) not in public_ids(client)
    assert any("confirm" in r for r in offers.why_not_public(session, offer))

    token = intake.issue_token(session, shop)
    session.flush()
    view = client.get(f"/api/shop/{token}").json()
    listed = next(o for o in view["offers"] if o["id"] == str(offer.id))
    assert listed["state"] == "unconfirmed" and listed["needs_confirmation"] is True
    assert view["summary"]["needs_confirmation"] >= 1

    client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={})
    assert str(offer.id) in public_ids(client)


def test_a_price_change_outside_the_band_holds_for_publishing(client, session):
    # Since AG-0073 a change inside the self-publish band publishes immediately (the band is the reason
    # the reminder email's link is worth tapping). The band is a percentage with a floor and a ceiling
    # since AG-0096 (20%, at least $25, at most $300). A change outside it still waits for a person -
    # that is what this test pins: $520 to $300 is a 42% cut, the shape of a decimal point in the wrong
    # place.
    shop = make_shop(session, slug="intake-reprice")
    offer = make_offer(session, shop)
    session.flush()
    token = intake.issue_token(session, shop)
    session.flush()
    assert str(offer.id) in public_ids(client)

    response = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={"price_all_in": "300"})
    assert response.status_code == 200, response.text
    assert "check it" in response.json()["message"].lower()
    session.refresh(offer)
    assert offer.status == "draft"
    assert offer.price_all_in_cents == 30000
    # The old price is off the site immediately rather than showing a number the shop has replaced.
    assert str(offer.id) not in public_ids(client)


def test_a_shop_cannot_touch_another_shops_offer(client, session):
    mine = make_shop(session, slug="intake-mine")
    theirs = make_shop(session, slug="intake-theirs")
    their_offer = make_offer(session, theirs)
    token = intake.issue_token(session, mine)
    session.flush()
    for path in (f"/api/shop/{token}/offers/{their_offer.id}/confirm",
                 f"/api/shop/{token}/offers/{their_offer.id}/pause"):
        assert client.post(path, json={}).status_code == 404
    session.refresh(their_offer)
    assert their_offer.status == "active"


def test_marking_a_set_gone_takes_it_off_the_site_at_once(client, session):
    shop = make_shop(session, slug="intake-gone")
    offer = make_offer(session, shop)
    session.flush()
    token = intake.issue_token(session, shop)
    session.flush()
    assert str(offer.id) in public_ids(client)
    response = client.post(f"/api/shop/{token}/offers/{offer.id}/pause", json={"reason": "sold out"})
    assert response.status_code == 200
    assert response.json()["offer"]["state"] == "paused"
    assert str(offer.id) not in public_ids(client)


# --------------------------------------------------------------------------- adding

def test_the_first_price_publishes_and_every_later_one_lands_as_a_draft(client, session):
    """A shop opening its listing is standing behind its first number, so it goes live at once.

    The reason is the phone call this product actually runs on: a shop reading its first price out to
    us and then hearing "we'll check it" cannot tell the difference between being live and being
    ignored. A second price is an addition to a listing that already exists, where a person catching a
    misplaced decimal costs the shop nothing - so that one still waits.
    """
    shop = make_shop(session, slug="intake-add")
    token = intake.issue_token(session, shop)
    session.flush()

    first = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "pair", "tire_size": "225/45R17", "brand": "Toyo",
        "brand_tier": "semi_known", "condition": "new", "price_all_in": "260",
    })
    assert first.status_code == 201, first.text
    assert first.json()["offer"]["state"] == "live"

    second = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "set_of_4", "tire_size": "225/45R17", "brand": "Toyo",
        "brand_tier": "semi_known", "condition": "new", "price_all_in": "520",
    })
    assert second.status_code == 201, second.text
    assert second.json()["offer"]["state"] == "draft"
    assert str(second.json()["offer"]["id"]) not in public_ids(client)
    assert shop.onboarding_step == 3


def test_an_added_offer_still_has_to_be_all_in_and_priced(client, session):
    shop = make_shop(session, slug="intake-bad")
    token = intake.issue_token(session, shop)
    session.flush()
    assert client.post(f"/api/shop/{token}/offers", json={
        "package_type": "pair", "tire_size": SIZE, "brand": "Toyo", "brand_tier": "semi_known",
    }).status_code == 422
    assert client.post(f"/api/shop/{token}/offers", json={
        "package_type": "pair", "tire_size": "wide", "brand": "Toyo", "brand_tier": "semi_known",
        "price_all_in": "260",
    }).status_code == 422


# --------------------------------------------------------------------------- the operator dial

def test_the_freshness_report_names_the_shops_that_need_a_nudge(client, session):
    stale_shop = make_shop(session, slug="intake-report-stale")
    make_offer(session, stale_shop, confirmed_at=datetime.now(timezone.utc) - timedelta(days=30))
    fresh_shop = make_shop(session, slug="intake-report-fresh")
    make_offer(session, fresh_shop, cents=61000)
    session.flush()

    report = client.get("/api/admin/offers/freshness", headers=ADMIN, params={"city": "hamilton"}).json()
    assert report["window_days"] == offers.FRESHNESS_WINDOW_DAYS
    hamilton = next(c for c in report["cities"] if c["city"] == "Hamilton")
    assert hamilton["stale"] >= 1 and hamilton["active"] >= hamilton["fresh"]
    nudged = {s["shop_name"] for s in report["shops_to_nudge"]}
    assert stale_shop.name in nudged and fresh_shop.name not in nudged


def test_the_shop_list_shows_how_much_of_each_catalogue_is_current(client, session):
    shop = make_shop(session, slug="intake-list")
    make_offer(session, shop)
    make_offer(session, shop, cents=63000, size="225/45R17",
               confirmed_at=datetime.now(timezone.utc) - timedelta(days=30))
    session.flush()
    rows = client.get("/api/admin/shops", headers=ADMIN, params={"city": "hamilton"}).json()["shops"]
    row = next(r for r in rows if r["name"] == shop.name)
    assert row["active_offers"] == 2
    assert row["confirmed_this_week"] == 1
    assert row["stale_offers"] == 1
    assert row["has_intake_link"] is False


def test_adding_a_used_offer_on_the_shop_link_enables_used_tires_automatically(client, session):
    """A shop marking an offer Used on its own link should not be bounced for a hidden flag."""
    shop = make_shop(session, slug="intake-used-auto")
    shop.sells_used_tires = False
    token = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "set_of_4", "tire_size": "205/55R16", "brand": "Bridgestone",
        "brand_tier": "well_known", "tire_type": "all_season", "condition": "used",
        "price_all_in": "240",
    })
    assert response.status_code == 201, response.text
    assert response.json()["offer"]["condition"] == "used"
    session.refresh(shop)
    assert shop.sells_used_tires is True
