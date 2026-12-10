"""AG-0124: the two dead ends the shop page had.

A price waiting for the desk could not be corrected - "Still this price" answers 409 on a draft, and
the page hid "Change price" with it - and a taken-down price had no way back, so a mis-tap on "We
don't have this" was permanent from the shop's side. These are the API contracts behind the two new
controls, plus the sentence that no longer describes a single price as the whole site.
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
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

ADMIN = {"Authorization": "Bearer shop-defects-token"}
NOW = datetime.now(timezone.utc)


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
    monkeypatch.setenv("ADMIN_TOKEN", "shop-defects-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def a_shop(session, confirmed_days_ago=0, status="active"):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name="Barton Auto & Tire", slug=f"defects-{uuid.uuid4().hex[:8]}",
                status=status, install_capacity_per_day=4, address="3165 Swansea Crescent",
                phone="+16135550100", email="counter@bartonauto.test", sells_used_tires=True,
                referral_fee_set_cents=4500, referral_fee_pair_cents=2250)
    session.add(shop)
    session.flush()
    return shop


def an_offer(session, shop, status="draft", confirmed_days_ago=None, price=39000):
    confirmed = NOW - timedelta(days=confirmed_days_ago) if confirmed_days_ago is not None else None
    offer = ShopOffer(
        shop_id=shop.id, package_type="pair", tire_count=2, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=["205/55R16"],
        price_all_in_cents=price, status=status,
        valid_from=NOW - timedelta(days=1), valid_until=NOW + timedelta(days=6),
        confirmed_at=confirmed,
        price_week_start=offer_rules.week_start(confirmed) if confirmed else None,
        confirmed_via="migration" if confirmed else None,
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def test_a_price_waiting_for_the_desk_can_be_corrected(client, session):
    """The typo the shop can still see: correcting it goes back to the desk, never straight out."""
    shop = a_shop(session)
    offer = an_offer(session, shop, status="draft", price=39000)
    token = intake.issue_token(session, shop)

    fixed = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm",
                        json={"price_all_in": "395.00"})
    assert fixed.status_code == 200, fixed.text
    body = fixed.json()
    assert body["offer"]["price_all_in_cents"] == 39500
    # Still a draft: a correction is re-read by a person, it does not publish itself.
    assert body["offer"]["state"] == "draft"
    assert body["went_live"] is False
    assert "Corrected" in body["message"] and "before it shows" in body["message"]


def test_a_draft_still_cannot_be_confirmed_as_is(client, session):
    """The weekly tap is not a way to publish a price the desk has not read."""
    shop = a_shop(session)
    offer = an_offer(session, shop, status="draft", price=39000)
    token = intake.issue_token(session, shop)

    denied = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={})
    assert denied.status_code == 409
    assert "not been published" in denied.text


def test_a_taken_down_price_can_be_put_back_and_shows_again_when_it_is_still_fresh(client, session):
    """The undo for a mis-tap: inside the week the price earned, restoring puts it back on the site."""
    shop = a_shop(session)
    offer = an_offer(session, shop, status="inactive", confirmed_days_ago=1)
    token = intake.issue_token(session, shop)

    back = client.post(f"/api/shop/{token}/offers/{offer.id}/restore")
    assert back.status_code == 200, back.text
    body = back.json()
    assert body["offer"]["state"] in ("live", "expiring")
    assert body["message"].startswith("Back on the site")


def test_a_restored_price_whose_week_lapsed_comes_back_hidden_and_says_so(client, session):
    """Restoring never publishes more than the price already earned."""
    shop = a_shop(session)
    offer = an_offer(session, shop, status="inactive", confirmed_days_ago=9)
    token = intake.issue_token(session, shop)

    back = client.post(f"/api/shop/{token}/offers/{offer.id}/restore")
    assert back.status_code == 200, back.text
    body = back.json()
    assert body["offer"]["state"] == "unconfirmed"
    assert "Confirm it this week" in body["message"]


def test_taking_one_price_down_names_the_price_not_the_listing(client, session):
    """"Taken off the site." read as the whole listing; one price came down."""
    shop = a_shop(session)
    offer = an_offer(session, shop, status="active", confirmed_days_ago=0)
    token = intake.issue_token(session, shop)

    gone = client.post(f"/api/shop/{token}/offers/{offer.id}/pause", json={})
    assert gone.status_code == 200, gone.text
    assert gone.json()["message"] == "That price is off the site."


def test_a_draft_can_be_taken_down_and_putting_it_back_returns_it_to_the_desk(client, session):
    """A shop that does not have the tire should be able to withdraw it - and the undo must not
    publish a price no person has read."""
    shop = a_shop(session)
    offer = an_offer(session, shop, status="draft", price=39000)
    token = intake.issue_token(session, shop)

    gone = client.post(f"/api/shop/{token}/offers/{offer.id}/pause", json={})
    assert gone.status_code == 200, gone.text
    assert gone.json()["message"] == "That price is off the site."

    back = client.post(f"/api/shop/{token}/offers/{offer.id}/restore")
    assert back.status_code == 200, back.text
    body = back.json()
    assert body["offer"]["state"] == "draft"
    assert body["went_live"] is False
    assert "publish it" in body["message"]

    # Still unpublishable by the shop's own tap: the desk gate survived the round trip.
    denied = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={})
    assert denied.status_code == 409
