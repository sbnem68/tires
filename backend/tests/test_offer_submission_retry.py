"""A saved price and a retried photo must not become two prices or two pictures.

The shop composer saves the price first, then attaches photos one by one. Two failures were possible
and invisible: a save whose response was lost looked unsent, so a retry created a second offer; and a
photo upload whose response was lost looked unattached, so a retry was refused as a duplicate. Both
made the shop's own submission ambiguous at the moment it mattered.

The fix is an idempotency key owned by the composer for one submission, plus a photo attach that
returns the picture already on the offer when the bytes match. These tests use the intake and photo
layers directly, because the contract is server-side; the composer's pending-photo state is covered
in the frontend suite.
"""
import io
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from PIL import Image
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import photos as photo_rules  # noqa: E402
from db import engine  # noqa: E402
from models import City, OfferPhoto, Shop, ShopOffer  # noqa: E402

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


def a_shop(session):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Retry Test {uuid.uuid4().hex[:6]}",
                slug=f"retry-{uuid.uuid4().hex[:8]}", status="active",
                offer_slot_limit=4, sells_used_tires=False, email="retry@example.com")
    session.add(shop)
    session.flush()
    return shop


def price_body(*, size=SIZE, key="sub-1"):
    body = {"package_type": "set_of_4", "tire_size": size, "brand": "Michelin",
            "brand_tier": "well_known", "tire_type": "all_season", "condition": "new",
            "price_all_in": "520.00"}
    if key is not None:
        body["submission_key"] = key
    return body


def photo_bytes(color=(20, 20, 20), size=(400, 300)):
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_the_same_submission_key_returns_the_price_already_saved(session):
    shop = a_shop(session)
    first = intake.add_offer(session, shop, price_body(key="shop-submission-1"))
    second = intake.add_offer(session, shop, price_body(key="shop-submission-1"))

    assert second["offer"]["id"] == first["offer"]["id"]
    assert second["already_saved"] is True
    assert "already saved" in second["message"]
    assert session.query(ShopOffer).filter_by(shop_id=shop.id).count() == 1


def test_a_different_submission_key_still_creates_a_second_price(session):
    shop = a_shop(session)
    first = intake.add_offer(session, shop, price_body(size=SIZE, key="one"))
    second = intake.add_offer(session, shop, price_body(size="215/65R16", key="two"))

    assert second["offer"]["id"] != first["offer"]["id"]
    assert second.get("already_saved") is None
    assert session.query(ShopOffer).filter_by(shop_id=shop.id).count() == 2


def test_a_retried_photo_returns_the_picture_already_attached(session):
    shop = a_shop(session)
    created = intake.add_offer(session, shop, price_body(key="photo-retry"))
    offer = session.get(ShopOffer, uuid.UUID(created["offer"]["id"]))
    raw = photo_bytes()

    first = photo_rules.add(session, offer, raw, "Front", shop_token=shop.intake_token)
    second = photo_rules.add(session, offer, raw, "Front", shop_token=shop.intake_token)

    assert second["photo"]["id"] == first["photo"]["id"]
    assert second["already_attached"] is True
    assert session.query(OfferPhoto).filter_by(offer_id=offer.id).count() == 1
