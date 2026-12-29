"""AG-0271 regression tests: shop photo angle captions persist and surface cleanly to shops and to drivers on a blind relay."""
import io
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
import throttle  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

SIZE = "215/55R17"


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
    monkeypatch.setenv("APP_ENV", "staging")
    throttle.shop_writes.reset()
    throttle.shop_uploads.reset()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        throttle.shop_writes.reset()
        throttle.shop_uploads.reset()


def _jpeg_bytes(color):
    img = Image.new("RGB", (64, 64), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_shop_angle_captions_persist_and_surface_on_blind_public_offers(client, session):
    city = session.query(City).filter_by(slug="ottawa").one()
    now = datetime.now(timezone.utc)
    city.public_listing_enabled = True
    city.launch_status = "live"
    city.launch_approved_by = "operator"
    city.launch_approved_at = now
    city.launched_at = now

    shop = Shop(
        city_id=city.id,
        name=f"Angle Habit Tire {uuid.uuid4().hex[:6]}",
        slug=f"angle-{uuid.uuid4().hex[:8]}",
        status="active",
        email="bay@angle-habit.test",
        phone="+16135550188",
        address="42 Bay Rd",
        postal_code="K1G 1A1",
        install_capacity_per_day=4,
        sells_used_tires=True,
        is_demo=False,
    )
    session.add(shop)
    session.flush()
    token = intake.issue_token(session, shop)

    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Bridgestone",
        brand_tier="well_known",
        tire_type="winter",
        condition="used",
        tire_sizes=[SIZE],
        price_all_in_cents=46000,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now,
        price_week_start=offer_rules.week_start(now),
        confirmed_via="admin",
        is_demo=False,
    )
    session.add(offer)
    session.flush()

    angles = [
        ("Full set", (20, 40, 80)),
        ("Tread depth", (80, 40, 20)),
        ("Sidewall size", (30, 90, 40)),
    ]
    for label, rgb in angles:
        res = client.post(
            f"/api/shop/{token}/offers/{offer.id}/photos",
            files={"file": (f"{label.lower().replace(' ', '_')}.jpg", _jpeg_bytes(rgb), "image/jpeg")},
            data={"caption": label},
        )
        assert res.status_code == 201, res.text
        assert res.json()["photo"]["caption"] == label

    # Shop portal shows all 3 labeled angles cleanly.
    shop_view = client.get(f"/api/shop/{token}").json()
    offer_row = next(o for o in shop_view["offers"] if o["id"] == str(offer.id))
    assert [p["caption"] for p in offer_row["photos"]] == ["Full set", "Tread depth", "Sidewall size"]

    # Public blind results expose the angle captions to drivers without exposing the shop name.
    pub = client.get(f"/api/public/offers?city=ottawa&need=buy_4_tires&size={SIZE}").json()
    match = next(o for o in pub["offers"] if o["id"] == str(offer.id))
    assert [p["caption"] for p in match["photos"]] == ["Full set", "Tread depth", "Sidewall size"]
    assert match["shop_identity_hidden"] is True
    assert shop.name not in match["shop_name"]
