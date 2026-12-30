"""Signing a shop, and the two things that decide whether a driver can ever see it.

The shop's own page was already right; the route to it was not. A shop signed from the call list had no
install capacity, and the public results require `install_capacity_per_day > 0`, so a real shop could be
signed, list four prices, be published, and be invisible to every driver with nothing on any screen
saying why. These tests hold the whole route end to end: convert, link, the shop's own prices, publish,
then the public query the driver actually triggers.
"""
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Prospect, Shop  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer onboarding-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "onboarding-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_prospect(session, name="Real Tire Co"):
    prospect = Prospect(city_id=city(session).id, business_name=name, phone="+19055550123",
                        address="1 Main St", contact_status="interested",
                        notes="sells used tires")
    session.add(prospect)
    session.flush()
    return prospect


def sign(client, prospect, **body):
    return client.post(f"/api/admin/prospects/{prospect.id}/convert", json=body, headers=ADMIN)


def publish_a_price(client, shop_id, admin=ADMIN):
    """The shop's own link, its own price, then the operator's publish gate - in that order."""
    link = client.post(f"/api/admin/shops/{shop_id}/intake-link", headers=ADMIN).json()
    token = link["intake_token"]
    added = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "set_of_4", "tire_size": SIZE, "brand": "Michelin",
        "brand_tier": "well_known", "tire_type": "all_season", "condition": "new",
        "price_all_in": "680.00", "availability_note": "",
    })
    assert added.status_code == 201, added.text
    offer_id = added.json()["offer"]["id"]
    published = client.post(f"/api/admin/offers/{offer_id}/publish", headers=admin)
    assert published.status_code == 200, published.text
    return token, offer_id


def row_for(client, shop_id):
    """The operator's row for this shop, not whichever shop sorts first in the seeded database."""
    rows = client.get("/api/admin/shops", headers=ADMIN).json()["shops"]
    return next(row for row in rows if row["id"] == str(shop_id))


def matches(session):
    q = offers.public_offers_query("hamilton", "buy_4_tires", SIZE)
    return session.scalars(q).all()


# --------------------------------------------------------------------------- signing sets the gate

def test_signing_without_capacity_does_not_invent_install_slots(client, session):
    prospect = make_prospect(session)
    body = sign(client, prospect).json()
    shop = session.get(Shop, uuid.UUID(body["shop"]["id"]))
    assert shop.status == "onboarding"
    assert shop.install_capacity_per_day == 0
    assert body["shop"]["install_capacity_per_day"] == 0


def test_signing_honours_the_capacity_the_operator_typed(client, session):
    prospect = make_prospect(session, name="Big Bay Tire")
    body = sign(client, prospect, installs_per_day=9).json()
    assert body["shop"]["install_capacity_per_day"] == 9
    assert session.get(Shop, uuid.UUID(body["shop"]["id"])).install_capacity_per_day == 9


def test_signing_refuses_a_capacity_that_is_not_a_day_count(client, session):
    prospect = make_prospect(session)
    response = sign(client, prospect, installs_per_day=400)
    assert response.status_code == 422
    assert "between 0 and 50" in response.json()["detail"]


# --------------------------------------------------------------------------- the whole route

def test_a_shop_signed_this_way_can_actually_be_seen_by_a_driver(client, session):
    """The test that would have caught the silence: sign, link, price, publish, match.

    This used to assert the shop was still `onboarding` after its first price, waiting for an operator
    to flip the switch. `offers.maybe_activate` (AG-0047) replaced that with the promise the shop is
    actually given: a fresh price, an address and an install capacity are everything we ask for, so
    the first price is what turns the shop on. That assertion kept passing only because
    `has_live_price` read a stale relationship and answered "no live price" to the very request that
    had just created one (AG-0092), so it was holding the bug rather than the design. The end state is
    what this test is for - and the operator's switch still takes the shop back down.
    """
    prospect = make_prospect(session)
    shop_id = sign(client, prospect, installs_per_day=4).json()["shop"]["id"]
    token, offer_id = publish_a_price(client, shop_id)

    assert [str(o.id) for o in matches(session)] == [offer_id]
    row = row_for(client, shop_id)
    assert row["showing"] == 1 and row["not_showing_reason"] is None
    assert session.get(Shop, uuid.UUID(shop_id)).status == "active"

    paused = client.patch(f"/api/admin/shops/{shop_id}", json={"status": "paused"}, headers=ADMIN)
    assert paused.status_code == 200, paused.text
    assert matches(session) == []
    assert "paused" in row_for(client, shop_id)["not_showing_reason"]


def test_taking_the_capacity_away_says_so_instead_of_failing_silently(client, session):
    prospect = make_prospect(session)
    shop_id = sign(client, prospect, installs_per_day=4).json()["shop"]["id"]
    publish_a_price(client, shop_id)
    client.patch(f"/api/admin/shops/{shop_id}", json={"status": "active"}, headers=ADMIN)
    assert len(matches(session)) == 1

    off = client.patch(f"/api/admin/shops/{shop_id}", json={"install_capacity_per_day": 0},
                       headers=ADMIN).json()
    assert off["shop"]["install_capacity_per_day"] == 0
    assert "No installs per day" in off["shop"]["not_showing_reason"]
    assert matches(session) == []


# --------------------------------------------------------------------------- the link itself

def test_the_operator_can_read_a_signed_shops_link_without_rotating_it(client, session):
    """Signing mints the link, so reading it again must hand back the same one, never a replacement."""
    prospect = make_prospect(session)
    signed = sign(client, prospect).json()["shop"]
    shop_id = signed["id"]
    minted = signed["intake_url"].rsplit("/", 1)[-1]
    before = row_for(client, shop_id)
    assert before["has_intake_link"] is True and before["intake_url"].endswith(minted)

    # Reading the row again is how the desk looks at a link it already sent; looking must not rotate it.
    again = row_for(client, shop_id)
    assert again["intake_url"].endswith(minted)

    issued = client.post(f"/api/admin/shops/{shop_id}/intake-link", headers=ADMIN).json()
    assert issued["intake_token"] != minted  # an explicit re-issue is the only thing that rotates
    after = row_for(client, shop_id)
    assert after["intake_url"].endswith(issued["intake_token"])  # the same link, not a new one
    assert client.get(f"/api/shop/{issued['intake_token']}").status_code == 200


def test_a_shop_update_refuses_what_it_cannot_store(client, session):
    prospect = make_prospect(session)
    shop_id = sign(client, prospect).json()["shop"]["id"]
    assert client.patch(f"/api/admin/shops/{shop_id}", json={"status": "live"},
                        headers=ADMIN).status_code == 422
    assert client.patch(f"/api/admin/shops/{shop_id}", json={"email": "not-an-email"},
                        headers=ADMIN).status_code == 422
    assert client.patch(f"/api/admin/shops/{shop_id}", json={},
                        headers=ADMIN).status_code == 422


def test_the_operator_can_fix_an_address_a_shop_needs_for_its_receipt(client, session):
    prospect = make_prospect(session)
    shop_id = sign(client, prospect).json()["shop"]["id"]
    fixed = client.patch(f"/api/admin/shops/{shop_id}", json={"email": "owner@realtire.example"},
                         headers=ADMIN).json()
    assert fixed["shop"]["email"] == "owner@realtire.example"
    assert session.get(Shop, uuid.UUID(shop_id)).email == "owner@realtire.example"


# --------------------------------------------------------------------------- links for the whole list

def _signed_shop(client, session, name):
    return sign(client, make_prospect(session, name=name)).json()["shop"]["id"]


def _shop_signed_before_links(client, session, name):
    """A shop signed before AG-0269, when conversion minted no link: the desk still has to issue one."""
    shop_id = _signed_shop(client, session, name)
    shop = session.get(Shop, uuid.UUID(shop_id))
    shop.intake_token = None
    shop.intake_issued_at = None
    session.flush()
    return shop_id


def test_the_operator_can_see_who_has_no_link_without_writing_anything(client, session):
    """342 shops need a link; before issuing any, the desk must be able to read the list and count."""
    bare = _shop_signed_before_links(client, session, "Alpha Tire")
    linked = _signed_shop(client, session, "Beta Tire")
    existing = client.post(f"/api/admin/shops/{linked}/intake-link", headers=ADMIN).json()["intake_token"]

    preview = client.post("/api/admin/shops/intake-links", headers=ADMIN).json()

    assert preview["confirmed"] is False and preview["issued"] == 0
    ids = [row["shop_id"] for row in preview["shops"]]
    assert bare in ids
    assert linked not in ids  # a shop that already has a page is never selected
    assert preview["eligible"] >= 1
    assert session.get(Shop, uuid.UUID(bare)).intake_token is None  # nothing was written
    assert session.get(Shop, uuid.UUID(linked)).intake_token == existing


def test_issuing_links_gives_each_bare_shop_a_page_and_never_rotates_an_existing_one(client, session):
    bare = _shop_signed_before_links(client, session, "Gamma Tire")
    linked = _signed_shop(client, session, "Delta Tire")
    kept = client.post(f"/api/admin/shops/{linked}/intake-link", headers=ADMIN).json()["intake_token"]

    result = client.post("/api/admin/shops/intake-links", params={"confirm": "true"}, headers=ADMIN).json()

    assert result["confirmed"] is True and result["issued"] >= 1
    row = next(row for row in result["shops"] if row["shop_id"] == bare)
    assert row["intake_url"].endswith(session.get(Shop, uuid.UUID(bare)).intake_token)
    assert client.get(f"/api/shop/{row['intake_url'].rsplit('/', 1)[1]}").status_code == 200
    # The shop that already had a page keeps the page it has open.
    assert session.get(Shop, uuid.UUID(linked)).intake_token == kept


def test_the_bulk_link_route_refuses_a_status_it_cannot_filter_on(client):
    refused = client.post("/api/admin/shops/intake-links", params={"status": "live"}, headers=ADMIN)
    assert refused.status_code == 422
