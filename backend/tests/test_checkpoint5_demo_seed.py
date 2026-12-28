"""Checkpoint 5 demo partner: ABC Auto and four clearly flagged offers, staging only, idempotent."""
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import settings  # noqa: E402
from db import engine  # noqa: E402
from models import Shop, ShopOffer  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
import seed  # noqa: E402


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


def test_demo_seed_creates_one_demo_shop_and_four_active_offers(session):
    seed.seed_demo_offers(session)
    shop = session.scalars(select(Shop).where(Shop.slug == "abc-auto")).one()
    assert shop.is_demo is True and shop.status == "active"
    assert shop.install_capacity_per_day == 6 and shop.sells_used_tires is True
    offers = session.scalars(select(ShopOffer).where(ShopOffer.shop_id == shop.id)).all()
    assert len(offers) == 4
    assert all(o.is_demo and o.status == "active" for o in offers)
    assert sorted(o.price_all_in_cents for o in offers) == [26000, 34000, 39000, 57000]
    # Every demo offer is all-in and bounded: no open-ended or partial price is ever shown.
    assert all(o.includes_tires and o.includes_taxes and o.valid_from and o.valid_until for o in offers)


def test_demo_seed_is_idempotent(session):
    seed.seed_demo_offers(session)
    seed.seed_demo_offers(session)
    shop = session.scalars(select(Shop).where(Shop.slug == "abc-auto")).one()
    assert session.scalar(select(func.count()).select_from(Shop).where(Shop.slug == "abc-auto")) == 1
    assert session.scalar(select(func.count()).select_from(ShopOffer).where(ShopOffer.shop_id == shop.id)) == 4


def test_demo_seed_refuses_to_run_in_production(session, monkeypatch):
    monkeypatch.setattr(settings, "is_production", lambda: True)
    with pytest.raises(RuntimeError):
        seed.seed_demo_offers(session)
    with pytest.raises(RuntimeError):
        seed.seed_multi_shop_demo(session)


def test_multi_shop_demo_seed_creates_four_ottawa_partners_with_overlapping_sizes(session):
    seed.seed_demo_offers(session)
    seed.seed_multi_shop_demo(session)
    seed.seed_multi_shop_demo(session)  # idempotent

    expected_slugs = {"abc-auto", "rideau-tire-auto", "kanata-tires-plus", "orleans-bay-tire"}
    shops = session.scalars(select(Shop).where(Shop.slug.in_(expected_slugs))).all()
    assert {s.slug for s in shops} == expected_slugs
    assert all(s.is_demo and s.status == "active" and s.postal_code for s in shops)
    assert all(s.onboarding_step == 5 and s.offer_slot_limit >= 4 and s.offer_slot_limit % 2 == 0 for s in shops)
    # Every partner lives in a distinct FSA so drivers see realistic geographic options across Ottawa.
    assert len({s.postal_code[:3] for s in shops}) == 4

    # All 4 shops have fresh active 205/55R16 sets so multi-shop comparison works out of the box.
    sets_205 = [
        o for o in session.scalars(select(ShopOffer).where(
            ShopOffer.shop_id.in_([s.id for s in shops]),
            ShopOffer.package_type == "set_of_4",
            ShopOffer.status == "active",
        )).all()
        if "205/55R16" in (o.tire_sizes or [])
    ]
    assert len({o.shop_id for o in sets_205}) == 4
    assert all(o.confirmed_at is not None for o in sets_205)


def test_multi_shop_demo_prices_fit_the_slots_they_occupy(session):
    """A seeded shop whose prices overflow its slots tells its own page a lie ("4 of 3 sets")."""
    import intake

    seed.seed_multi_shop_demo(session)
    for slug in ("abc-auto", "rideau-tire-auto", "kanata-tires-plus", "orleans-bay-tire"):
        shop = session.scalars(select(Shop).where(Shop.slug == slug)).one()
        capacity = intake.slot_capacity(session, shop)
        assert capacity["used"] <= capacity["limit"], slug
        assert capacity["left"] >= 0, slug
        for package, row in capacity["packages"].items():
            assert row["used"] <= row["cap"], f"{slug} overflows its {package} slots"

    demo_offers = session.scalars(select(ShopOffer).where(ShopOffer.is_demo.is_(True))).all()
    # `ck_shop_offers_confirmed_via` admits import, intake, admin and migration only.
    assert {o.confirmed_via for o in demo_offers} == {"admin"}
    assert all(o.confirmed_at is not None and o.price_week_start is not None for o in demo_offers)


def test_multi_shop_demo_refuses_to_seed_in_production(session, monkeypatch):
    """The guard has to stand on its own, not only inside `_seed_demo_shop`."""
    monkeypatch.setattr(settings, "APP_ENV", "production")
    with pytest.raises(RuntimeError, match="multi-shop demo"):
        seed.seed_multi_shop_demo(session)
    assert session.scalars(select(Shop).where(Shop.slug == "rideau-tire-auto")).one_or_none() is None
