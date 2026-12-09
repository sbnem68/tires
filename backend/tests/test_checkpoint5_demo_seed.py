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
