"""The staging scenario that opens a city with two chooseable shops.

The point of these tests is the guard rails, not the convenience: a scenario that could run in
production, or that could quietly turn into a seed, would break the rule that demo partner data stays
behind `is_demo` and out of production. So they check that it refuses production, writes nothing but
shops and offers, leaves indexing alone, stays idempotent, and actually produces two shops the public
query returns.
"""
import io
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image  # noqa: E402

import offers  # noqa: E402
import photos as photo_rules  # noqa: E402
import scenario_open_city as scenario  # noqa: E402
import settings  # noqa: E402
from db import engine  # noqa: E402
from models import City, Lead, OfferPhoto, Prospect, Quote, Shop, ShopOffer  # noqa: E402

SIZE = scenario.DEFAULT_SIZE

MASTER_LIST = """Business Name,City,Address,Phone,Sells used tires?,Sequence stage
Bayfront Tire and Auto,Hamilton,10 Bay St N,+19055550111,no,not called
Mountain Tire Centre,Hamilton,900 Upper James,+19055550112,yes,not called
Ancaster Wheel Works,Hamilton,2 Wilson St,+19055550113,no,not called
Toronto Tire Depot,Toronto,1 King St,+14165550114,no,not called
"""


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
def hamilton_is_planned(session):
    """The city starts where the reviewed seed leaves it, whatever earlier tests did."""
    city = session.scalars(select(City).where(City.slug == "hamilton")).one()
    city.launch_status = "planned"
    city.public_listing_enabled = True
    city.seo_indexable = False
    session.flush()
    return city


def public_shop_names(session):
    query = offers.public_offers_query("hamilton", "buy_4_tires", SIZE)
    rows = session.scalars(query).unique().all()
    return sorted({row.shop.name for row in rows})


def test_it_refuses_to_run_outside_staging(session, monkeypatch):
    # `settings.APP_ENV` is read once at import, so the environment variable alone would not move it.
    monkeypatch.setattr(settings, "APP_ENV", "production")
    with pytest.raises(scenario.ScenarioError) as caught:
        scenario.run(session, "hamilton", 2, None)
    assert "Refusing" in str(caught.value)
    city = session.scalars(select(City).where(City.slug == "hamilton")).one()
    assert city.launch_status != "live"


def test_the_command_line_refuses_production_too(tmp_path):
    """The real guard: a shell with APP_ENV=production gets a refusal, not a live city."""
    import os
    import subprocess

    env = {**os.environ, "APP_ENV": "production"}
    completed = subprocess.run(
        [sys.executable, "scenario_open_city.py", "--city", "hamilton", "--demo"],
        cwd=Path(__file__).resolve().parents[1], env=env, capture_output=True, text=True, timeout=60,
    )
    assert completed.returncode == 1
    assert "Refusing" in completed.stderr


def test_it_opens_the_city_but_leaves_indexing_off(session, hamilton_is_planned):
    result = scenario.run(session, "hamilton", 2, None)
    assert result["launch_status"] == "live"
    assert result["indexable"] is False
    city = session.scalars(select(City).where(City.slug == "hamilton")).one()
    assert city.launch_status == "live"
    assert city.public_listing_enabled is True
    assert city.seo_indexable is False
    # The database refuses a live city with no approval, so the scenario records its own honest label.
    assert city.launch_approved_by == scenario.APPROVAL_LABEL
    assert city.launch_approved_at is not None
    assert city.launched_at is not None


def test_two_shops_are_actually_chooseable_in_the_public_query(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    names = public_shop_names(session)
    assert len(names) == 2, names
    # New tires only: the south shop also lists a used set (added in AG-0026 to exercise the used
    # label), and this test is about the two new-tire choices, not about counting every row.
    rows = session.scalars(
        offers.public_offers_query("hamilton", "buy_4_tires", SIZE, condition="new")
    ).unique().all()
    # Two shops with three new brands between them, all at the size the driver asked about: a real choice, not one card.
    assert len(rows) == 3
    assert len({row.price_all_in_cents for row in rows}) == 3
    assert all(row.is_demo for row in rows)
    assert all(row.shop.is_demo for row in rows)


def test_the_same_size_is_offered_by_both_shops_and_a_second_size_exists(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    for size in (scenario.DEFAULT_SIZE, scenario.SECOND_SIZE):
        rows = session.scalars(offers.public_offers_query("hamilton", "buy_4_tires", size)).unique().all()
        assert len({row.shop_id for row in rows}) == 2, size


def test_running_it_twice_changes_nothing(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    shops_first = session.scalar(select(func.count()).select_from(Shop).where(Shop.is_demo.is_(True)))
    offers_first = session.scalar(select(func.count()).select_from(ShopOffer).where(ShopOffer.is_demo.is_(True)))
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    assert session.scalar(select(func.count()).select_from(Shop).where(Shop.is_demo.is_(True))) == shops_first
    assert session.scalar(select(func.count()).select_from(ShopOffer).where(ShopOffer.is_demo.is_(True))) == offers_first


def test_shops_come_from_the_master_list_rows_for_that_city_only(session, hamilton_is_planned):
    result = scenario.run(session, "hamilton", 2, MASTER_LIST)
    names = [shop["name"] for shop in result["shops"]]
    assert names == ["Bayfront Tire and Auto", "Mountain Tire Centre"]
    assert all("Toronto" not in name for name in names)
    assert public_shop_names(session) == ["Bayfront Tire and Auto", "Mountain Tire Centre"]
    bayfront = session.scalars(select(Shop).where(Shop.name == "Bayfront Tire and Auto")).one()
    assert bayfront.address == "10 Bay St N"
    assert bayfront.phone == "+19055550111"
    assert bayfront.status == "active"
    assert bayfront.is_demo is True
    mountain = session.scalars(select(Shop).where(Shop.name == "Mountain Tire Centre")).one()
    assert mountain.sells_used_tires is True


def test_the_count_limits_how_many_shops_are_made_chooseable(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 1, MASTER_LIST)
    assert public_shop_names(session) == ["Bayfront Tire and Auto"]


def test_a_list_with_no_rows_for_the_city_refuses(session, hamilton_is_planned):
    toronto_only = "Business Name,City,Address,Phone\nToronto Tire Depot,Toronto,1 King St,+14165550114\n"
    with pytest.raises(scenario.ScenarioError) as caught:
        scenario.run(session, "hamilton", 2, toronto_only)
    assert "No rows for Hamilton" in str(caught.value)


def test_an_unknown_city_is_refused(session):
    with pytest.raises(scenario.ScenarioError):
        scenario.run(session, "atlantis", 2, None)


def test_it_writes_nothing_but_shops_offers_and_their_pictures(session, hamilton_is_planned):
    def counts():
        return tuple(session.scalar(select(func.count()).select_from(model))
                     for model in (Prospect, Lead, Quote))

    before = counts()
    scenario.run(session, "hamilton", 2, MASTER_LIST)
    session.flush()
    assert counts() == before
    # Pictures belong to an offer, so every row written has to hang off a demo offer - never off a
    # real shop's, and never on its own.
    orphans = session.scalar(
        select(func.count()).select_from(OfferPhoto)
        .join(ShopOffer, ShopOffer.id == OfferPhoto.offer_id)
        .where(ShopOffer.is_demo.is_(False))
    )
    assert orphans == 0


def test_other_cities_are_left_alone(session, hamilton_is_planned):
    ottawa = session.scalars(select(City).where(City.slug == "ottawa")).one()
    before = (ottawa.launch_status, ottawa.public_listing_enabled, ottawa.seo_indexable)
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    assert (ottawa.launch_status, ottawa.public_listing_enabled, ottawa.seo_indexable) == before


def test_every_demo_offer_carries_the_pictures_a_driver_decides_on(session, hamilton_is_planned):
    """Three is the floor an offer needs to look credible, and a strip of one is not a strip."""
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    rows = session.scalars(
        offers.public_offers_query("hamilton", "buy_4_tires", SIZE, condition="new")
    ).unique().all()
    assert len(rows) == 3, "three new brands across the two shops at this size"
    for offer in rows:
        pictures = photo_rules.photos_of(session, offer.id)
        assert len(pictures) == scenario.DEMO_PHOTOS, offer.brand
        assert [p.position for p in pictures] == list(range(1, scenario.DEMO_PHOTOS + 1))
        # Three different pictures, not the same file three times: the strip has to show a set.
        assert len({p.sha256 for p in pictures}) == len(pictures)
        assert all(p.content_type == "image/jpeg" and p.byte_size > 0 for p in pictures)


def test_the_pictures_are_real_jpegs_the_public_route_can_serve(session, hamilton_is_planned):
    """They go through the same decode-and-re-encode as a shop's upload, so the bytes are checked."""
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    offer = session.scalars(offers.public_offers_query("hamilton", "buy_4_tires", SIZE)).unique().first()
    picture = photo_rules.photos_of(session, offer.id)[0]
    with Image.open(io.BytesIO(picture.data)) as img:
        assert img.format == "JPEG"
        assert img.size == (picture.width, picture.height)
    payload = photo_rules.serialize(picture)
    assert payload["url"] == f"/api/public/offers/{offer.id}/photos/{picture.id}"
    assert payload["width"] > 0 and payload["height"] > 0


def test_rerunning_never_piles_up_duplicate_pictures(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    before = session.scalar(select(func.count()).select_from(OfferPhoto))
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    assert session.scalar(select(func.count()).select_from(OfferPhoto)) == before


def goodyear_offers(session):
    return session.scalars(
        select(ShopOffer).join(Shop).where(
            Shop.slug == "demo-hamilton-tire-south", ShopOffer.brand == "Goodyear")
    ).all()


def test_the_photographed_set_carries_its_real_pictures(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    rows = [o for o in goodyear_offers(session) if o.status == "active"]
    assert len(rows) == 2  # a pair and a set of four
    files = sorted((scenario.PHOTO_ROOT / "goodyear-efficientgrip-performance-225-55r17").glob("*.jpg"))
    assert len(files) == 5
    for offer in rows:
        assert (offer.tire_sizes, offer.condition, offer.tire_type) == (["225/55R17"], "used", "summer")
        assert len(photo_rules.photos_of(session, offer.id)) == 5
    for path in files:  # phone photos carry GPS; none of it may be committed
        with Image.open(path) as img:
            assert not img.getexif()


def test_a_rerun_retires_the_demo_offer_the_real_set_replaced(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    shop = session.scalars(select(Shop).where(Shop.slug == "demo-hamilton-tire-south")).one()
    old = ShopOffer(**scenario._offer_values(shop.id, "Goodyear", "well_known", 39600, SIZE))
    session.add(old)
    session.flush()
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    assert old.status == "inactive"
    assert sum(o.status == "active" for o in goodyear_offers(session)) == 2


def test_run_all_cities_refuses_production_and_seeds_demo_shops_with_links_in_staging(session, monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    with pytest.raises(scenario.ScenarioError):
        scenario.run_all_cities(session, count=1)

    monkeypatch.setattr(settings, "APP_ENV", "staging")
    summary = scenario.run_all_cities(session, count=1, listed_only=True)
    assert summary["cities_opened"] >= 1
    assert summary["shops_total"] == summary["cities_opened"]
    for item in summary["results"]:
        shop_info = item["shops"][0]
        assert shop_info["is_demo"] is True
        assert "/shop/" in shop_info["intake_url"]
        assert "source=shop_link" in shop_info["driver_url"]


def test_demo_shops_have_completed_setup_matching_slot_limit_and_fresh_confirmations(session, hamilton_is_planned):
    scenario.run(session, "hamilton", 2, None)
    session.flush()
    for slug in ("demo-hamilton-tire-north", "demo-hamilton-tire-south"):
        shop = session.scalars(select(Shop).where(Shop.slug == slug)).one()
        active_offers = [o for o in shop.offers if o.status == "active"]
        assert shop.onboarding_step == 5
        assert shop.went_live_at is not None
        assert shop.offer_slot_limit >= len(active_offers)
        assert shop.offer_slot_limit % 2 == 0
        assert all(o.confirmed_at is not None for o in active_offers)
        assert all(offers.is_fresh(o) for o in active_offers)


def test_ensure_test_shop_refuses_production_and_creates_non_demo_shop_in_staging(session, hamilton_is_planned, monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    with pytest.raises(scenario.ScenarioError):
        scenario.ensure_test_shop(session, "hamilton", "inbox@example.test")

    monkeypatch.setattr(settings, "APP_ENV", "staging")
    shop = scenario.ensure_test_shop(session, "hamilton", "Inbox@Example.Test")
    assert shop.is_demo is False
    assert shop.status == "active"
    assert shop.onboarding_step == 5
    assert shop.email == "inbox@example.test"
    assert shop.intake_token

