"""The four-slot shop page (AG-0115): photos the shop takes itself, and a demand line that never lies.

What these pin:
- `demand` on the shop view is a count of real leads only: demo leads, other cities, old leads, sizes the
  shop already prices and non-buying needs are never counted, and nothing at all is returned for zero.
- A shop can attach, list and delete pictures on its own slot-holding offers through its own token, and
  cannot touch another shop's offer or a paused one.
- A slot saved without a brand tier gets the tier its brand implies, the same one the preview showed.
"""
import io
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
from models import City, Lead, Shop, ShopOffer  # noqa: E402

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


@pytest.fixture(autouse=True)
def _only_this_tests_leads(session):
    # Demand counts every real lead in the city. A walkthrough or a browser run can leave real-looking
    # leads in the local database, so inside this rolled-back transaction every lead that existed
    # before the test is treated as demo. Nothing outside the transaction changes.
    session.query(Lead).update({Lead.is_demo: True}, synchronize_session=False)
    session.flush()


@pytest.fixture()
def client(session, monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, status="active"):
    shop = Shop(city_id=city(session).id, name=f"Slot shop {uuid.uuid4().hex[:6]}",
                slug=f"slot-{uuid.uuid4().hex[:8]}", status=status, address="1 Main St",
                install_capacity_per_day=4, sells_used_tires=True, email="slots@example.com")
    session.add(shop)
    session.flush()
    intake.issue_token(session, shop)
    return shop


def make_offer(session, shop, size=SIZE, package="set_of_4", status="active"):
    week_end = offers.week_end()
    offer = ShopOffer(
        shop_id=shop.id, package_type=package, tire_count=offers.PACKAGE_TIRE_COUNT[package],
        brand="Michelin", brand_tier="well_known", tire_type="winter", condition="new",
        tire_sizes=[size], price_all_in_cents=90000, status=status,
        valid_from=offers.start_of_day(offers.week_start()), valid_until=week_end,
        confirmed_at=datetime.now(timezone.utc), confirmed_via="intake",
        **{f: True for f in offers.INCLUDE_FIELDS},
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, size=SIZE, need="buy_4", city_slug="hamilton", is_demo=False, age_days=0):
    lead = Lead(
        idempotency_key=uuid.uuid4().hex, requested_city_id=city(session, city_slug).id,
        need_type=need, tire_size=size, tire_size_normalized=size, is_demo=is_demo,
        email="driver@example.com", consent_given=True, consent_text="ok",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    if age_days:
        lead.created_at = datetime.now(timezone.utc) - timedelta(days=age_days)
        session.flush()
    return lead


def png_bytes(color=(10, 20, 30)):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), color).save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------- demand

def test_demand_counts_only_real_recent_buying_requests_in_the_shops_city(client, session):
    shop = make_shop(session)
    make_lead(session)                                   # counts
    make_lead(session, need="buy_2")                     # counts (same size)
    make_lead(session, is_demo=True)                     # demo never counts
    make_lead(session, city_slug="toronto")              # another city
    make_lead(session, age_days=10)                      # outside the week
    make_lead(session, need="repair")                    # not a request for a price
    data = client.get(f"/api/shop/{shop.intake_token}").json()
    assert len(data["demand"]) == 1
    line = data["demand"][0]
    assert line["tire_size"] == SIZE and line["count"] == 2
    assert line["line"].startswith("2 Hamilton drivers asked for 205/55R16")
    assert "you had no price" in line["line"]


def test_demand_is_empty_when_there_is_nothing_true_to_say(client, session):
    shop = make_shop(session)
    data = client.get(f"/api/shop/{shop.intake_token}").json()
    assert data["demand"] == []


def test_a_size_the_shop_already_prices_is_not_a_gap(client, session):
    shop = make_shop(session)
    make_offer(session, shop, size=SIZE)
    make_lead(session, size=SIZE)
    make_lead(session, size="225/65R17")
    sizes = [d["tire_size"] for d in client.get(f"/api/shop/{shop.intake_token}").json()["demand"]]
    assert sizes == ["225/65R17"]


def test_demand_suggests_the_package_most_drivers_wanted(client, session):
    shop = make_shop(session)
    for _ in range(2):
        make_lead(session, need="buy_2")
    make_lead(session, need="buy_4")
    line = client.get(f"/api/shop/{shop.intake_token}").json()["demand"][0]
    assert line["package_type"] == "pair" and line["count"] == 3


# ---------------------------------------------------------------- photos

def test_a_shop_adds_lists_and_deletes_its_own_photos(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    base = f"/api/shop/{shop.intake_token}/offers/{offer.id}/photos"
    for i in range(3):
        r = client.post(base, files={"file": (f"p{i}.png", png_bytes((i * 40, 10, 10)), "image/png")})
        assert r.status_code == 201, r.text
    listed = client.get(base).json()
    assert listed["coverage"]["count"] == 3 and listed["coverage"]["needs_more"] is False
    view = client.get(f"/api/shop/{shop.intake_token}").json()
    assert len(view["photos"][str(offer.id)]) == 3
    assert view["photo_rules"] == {"minimum": 3, "maximum": 11}
    first = listed["photos"][0]["id"]
    assert client.delete(f"{base}/{first}").json()["coverage"]["count"] == 2


def test_the_same_picture_twice_and_a_non_picture_are_refused(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    base = f"/api/shop/{shop.intake_token}/offers/{offer.id}/photos"
    raw = png_bytes()
    assert client.post(base, files={"file": ("a.png", raw, "image/png")}).status_code == 201
    assert client.post(base, files={"file": ("a.png", raw, "image/png")}).status_code == 409
    bad = client.post(base, files={"file": ("x.png", b"not an image", "image/png")})
    assert bad.status_code == 400


def test_a_shop_cannot_add_photos_to_another_shops_offer_or_a_paused_one(client, session):
    mine, theirs = make_shop(session), make_shop(session)
    their_offer = make_offer(session, theirs)
    r = client.post(f"/api/shop/{mine.intake_token}/offers/{their_offer.id}/photos",
                    files={"file": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 404
    paused = make_offer(session, mine, size="225/65R17", status="inactive")
    r = client.post(f"/api/shop/{mine.intake_token}/offers/{paused.id}/photos",
                    files={"file": ("a.png", png_bytes(), "image/png")})
    assert r.status_code == 409


# ---------------------------------------------------------------- the four-field slot

def test_a_slot_saved_without_a_tier_takes_the_tier_its_brand_implies(client, session):
    shop = make_shop(session)
    body = {"package_type": "pair", "tire_size": SIZE, "brand": "Nokian Hakkapeliitta",
            "condition": "new", "tire_type": "winter", "price_all_in": "420"}
    r = client.post(f"/api/shop/{shop.intake_token}/offers", json=body)
    assert r.status_code == 201, r.text
    assert r.json()["offer"]["brand_tier"] == "well_known"
    r = client.post(f"/api/shop/{shop.intake_token}/offers",
                    json={**body, "brand": "Roadstar", "tire_size": "225/65R17"})
    assert r.status_code == 201, r.text
    assert r.json()["offer"]["brand_tier"] == "semi_known"


def test_the_shop_view_says_which_brands_preselect_well_known(client, session):
    shop = make_shop(session)
    brands = client.get(f"/api/shop/{shop.intake_token}").json()["well_known_brands"]
    assert "Michelin" in brands and "Nokian" in brands


def test_the_shop_sees_its_own_pictures_even_while_the_price_is_not_public(client, session):
    # Found by the AG-0115 browser pass: the public photo route 404s for a draft, so the shop's own
    # page showed broken images of a set it had just photographed.
    shop = make_shop(session)
    draft = make_offer(session, shop, status="draft")
    base = f"/api/shop/{shop.intake_token}/offers/{draft.id}/photos"
    photo_id = client.post(base, files={"file": ("a.png", png_bytes(), "image/png")}).json()["photo"]["id"]
    assert client.get(f"/api/public/offers/{draft.id}/photos/{photo_id}").status_code == 404
    url = client.get(f"/api/shop/{shop.intake_token}").json()["photos"][str(draft.id)][0]["url"]
    assert url == f"{base}/{photo_id}/raw"
    raw = client.get(url)
    assert raw.status_code == 200 and raw.headers["content-type"] == "image/jpeg"
    assert raw.headers["cache-control"].startswith("private")


def test_another_shops_link_cannot_read_a_picture(client, session):
    mine, theirs = make_shop(session), make_shop(session)
    offer = make_offer(session, theirs)
    pid = client.post(f"/api/shop/{theirs.intake_token}/offers/{offer.id}/photos",
                      files={"file": ("a.png", png_bytes(), "image/png")}).json()["photo"]["id"]
    assert client.get(f"/api/shop/{mine.intake_token}/offers/{offer.id}/photos/{pid}/raw").status_code == 404
