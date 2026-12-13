"""Checkpoint 12: the Toronto multi-city test.

The checkpoint asks for a second city proven without rebuilding: a hypothetical Toronto shop with four
offers, a Toronto intake link, and evidence that the two cities stay separate. Nothing here launches a
city, publishes a real partner or writes to a hosted database - every row it creates is `is_demo`, and
the seed refuses to run outside staging.
"""
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import routing  # noqa: E402
import seed  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Shop, ShopOffer  # noqa: E402

ADMIN_TOKEN = "checkpoint12-test-token"
AUTH = {"Authorization": f"Bearer {ADMIN_TOKEN}"}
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


@pytest.fixture()
def client(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("ADMIN_TOKEN", ADMIN_TOKEN)
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def shop_by_slug(session, slug):
    return session.scalars(select(Shop).where(Shop.slug == slug)).one()


def make_lead(session, city_slug, need="buy_4", tire_type="all_season"):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="new",
        requested_city_id=session.scalars(select(City).where(City.slug == city_slug)).one().id,
        need_type=need, tire_size=SIZE, tire_size_normalized=offer_rules.normalize_size(SIZE),
        tire_type=tire_type, first_name="Dana", phone="+16135550142", email="dana@example.com",
        preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    return lead


def lead_payload(city_slug):
    return {
        "idempotency_key": str(uuid.uuid4()),
        "city": city_slug,
        "need": "buy_4",
        "contact": {
            "first_name": "Dana", "phone": "(416) 555-0142", "email": "dana@example.com",
            "preferred_contact_method": "text", "consent": True,
            "notes": "Parking garage at work.",
        },
        "vehicle": {"year": "2019", "make": "Toyota", "model": "Corolla", "trim": "LE",
                    "tire_size": SIZE, "tire_type": "All-season", "condition": "Worn"},
        "preferences": {"priority": "lowest_price", "budget": "400_600", "urgency": "this_week"},
        "location": {"postal_code": "M5V 2T6", "radius": "25"},
        "attribution": {"city": city_slug, "source": "google", "campaign": "toronto-test"},
    }


def brands(response):
    assert response.status_code == 200, response.text
    return [o["brand"] for o in response.json()["offers"]]


# ---- the Toronto test data ----

def test_toronto_shop_carries_the_four_roadmap_offers(session):
    seed.seed_demo_offers(session)
    shop = shop_by_slug(session, "toronto-tire-centre")
    assert shop.name == "Toronto Tire Centre"
    assert shop.is_demo is True and shop.status == "active"
    assert shop.city.slug == "toronto"
    assert shop.install_capacity_per_day > 0

    rows = session.scalars(
        select(ShopOffer).where(ShopOffer.shop_id == shop.id).order_by(ShopOffer.price_all_in_cents)
    ).all()
    assert len(rows) == 4
    assert all(o.is_demo and o.status == "active" for o in rows)
    assert all(o.includes_tires and o.includes_mounting and o.includes_balancing
               and o.includes_disposal and o.includes_taxes for o in rows)
    assert [(o.brand, o.package_type, o.price_all_in_cents) for o in rows] == [
        ("Sailun", "pair", 24000),
        ("Michelin", "pair", 36000),
        ("Laufenn", "set_of_4", 42000),
        ("Continental", "set_of_4", 62000),
    ]


def test_toronto_seed_is_idempotent(session):
    seed.seed_demo_offers(session)
    seed.seed_demo_offers(session)
    shop = shop_by_slug(session, "toronto-tire-centre")
    assert session.scalar(
        select(func.count()).select_from(Shop).where(Shop.slug == "toronto-tire-centre")
    ) == 1
    assert session.scalar(
        select(func.count()).select_from(ShopOffer).where(ShopOffer.shop_id == shop.id)
    ) == 4


def test_the_two_demo_shops_hold_separate_intake_links(session):
    seed.seed_demo_offers(session)
    toronto = shop_by_slug(session, "toronto-tire-centre")
    ottawa = shop_by_slug(session, "abc-auto")
    assert toronto.intake_token and ottawa.intake_token
    assert toronto.intake_token != ottawa.intake_token
    # The link is a credential, and it resolves to exactly the Toronto shop.
    assert intake.shop_from_token(session, toronto.intake_token).id == toronto.id


# ---- the two cities stay separate ----

def test_toronto_and_ottawa_offers_never_mix(client, session):
    seed.seed_demo_offers(session)

    toronto_four = brands(client.get(f"/api/public/offers?city=toronto&need=buy_4_tires&size={SIZE}"))
    ottawa_four = brands(client.get(f"/api/public/offers?city=ottawa&need=buy_4_tires&size={SIZE}"))
    toronto_pair = brands(client.get(f"/api/public/offers?city=toronto&need=buy_2_tires&size={SIZE}"))
    ottawa_pair = brands(client.get(f"/api/public/offers?city=ottawa&need=buy_2_tires&size={SIZE}"))

    assert toronto_four == ["Laufenn", "Continental"]
    assert ottawa_four == ["Sumitomo", "Goodyear"]
    assert toronto_pair == ["Sailun", "Michelin"]
    assert ottawa_pair == ["Toyo", "Bridgestone"]


def test_a_lead_cannot_be_routed_to_the_other_citys_shop(session):
    seed.seed_demo_offers(session)
    toronto_shop = shop_by_slug(session, "toronto-tire-centre")
    ottawa_shop = shop_by_slug(session, "abc-auto")

    toronto_lead = make_lead(session, "toronto")
    ottawa_lead = make_lead(session, "ottawa")

    with pytest.raises(routing.RoutingError) as wrong_way:
        routing.assign(session, toronto_lead, str(ottawa_shop.id))
    assert "does not install in Toronto" in str(wrong_way.value)

    with pytest.raises(routing.RoutingError) as other_way:
        routing.assign(session, ottawa_lead, str(toronto_shop.id))
    assert "does not install in Ottawa" in str(other_way.value)


def test_a_toronto_lead_is_attributed_to_toronto_and_filters_that_way(client, session):
    created = client.post("/api/public/leads", json=lead_payload("toronto"))
    assert created.status_code == 201, created.text
    reference = created.json()["lead"]["reference"]

    toronto = client.get("/api/admin/leads", headers=AUTH, params={"city": "toronto"})
    ottawa = client.get("/api/admin/leads", headers=AUTH, params={"city": "ottawa"})
    assert toronto.json()["count"] == 1
    listed = toronto.json()["leads"][0]
    assert str(listed["id"])[:8].upper() == reference
    assert listed["city"] == "Toronto"
    assert listed["city_slug"] == "toronto"
    assert ottawa.json()["count"] == 0
