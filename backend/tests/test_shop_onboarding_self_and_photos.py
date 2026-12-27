"""Self-driven shop onboarding (any geography), direct shop offer photo upload, and local demand feelers.

These tests verify the three wired pillars of the shop onboarding patch:
1. Any tire shop in any city/province/state can submit a self-onboarding request via
   POST /api/public/shop-apply (listed city auto-links; unlisted geography is accepted cleanly,
   deduplicated idempotently, and never invents fake demand counts).
2. Admin can review, approve (creating a Shop, minting its private intake_token, and emailing the
   welcome link), or decline inbound shop applications behind the admin token.
3. Shops can upload and remove photos directly on their own offers through their private token
   (re-encoded and EXIF-stripped via photos.py, with strict cross-shop 404 isolation), and see real
   local driver feelers (`local_demand` / `matching_drivers`) drawn straight from open leads.
"""
import io
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, InterestRegistration, Lead, OfferPhoto, Shop, ShopApplication, ShopOffer  # noqa: E402

ADMIN = {"Authorization": "Bearer onboard-test-token"}
SIZE = "225/65R17"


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
    monkeypatch.setenv("ADMIN_TOKEN", "onboard-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def photo_bytes(color=(30, 80, 120), size=(640, 480), exif=None):
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    kwargs = {"exif": exif} if exif else {}
    img.save(buf, format="JPEG", **kwargs)
    return buf.getvalue()


def make_shop(session, city_slug="ottawa", name=None):
    city = session.query(City).filter_by(slug=city_slug).one()
    shop = Shop(
        city_id=city.id,
        name=name or f"Rack Shop {uuid.uuid4().hex[:6]}",
        slug=f"s-{uuid.uuid4().hex[:8]}",
        status="active",
        email="owner@example.com",
        phone="+16135550199",
        address="100 Main St",
        install_capacity_per_day=4,
        sells_used_tires=True,
    )
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, size=SIZE):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=[size],
        price_all_in_cents=58000,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now,
        price_week_start=offers.week_start(now),
        confirmed_via="migration",
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, city, size=SIZE, first_name="Alex", phone="6135550111"):
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=city.id,
        first_name=first_name,
        phone=phone,
        preferred_contact_method="email",
        email="driver@example.com",
        consent_given=True,
        consent_text="Yes, contact me about my tire request.",
        consent_at=now,
        need_type="buy_4",
        tire_size=size,
        tire_size_normalized=size,
        status="new",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    return lead


# ---- self-driven shop onboarding (any geography) ----------------------------

def test_shop_apply_accepts_any_unlisted_city_and_deduplicates_idempotently(client, session):
    payload = {
        "business_name": "Chinook Tire & Wheel",
        "contact_name": "Jordan Lee",
        "email": "jordan@chinooktire.example",
        "phone": "403-555-0188",
        "city_name": "Calgary",
        "region": "AB",
        "address": "410 16 Ave NE",
        "install_capacity_per_day": 6,
        "sells_used_tires": True,
        "sample_inventory": "225/65R17 set of 4 Michelin $620 installed, 205/55R16 pair used $180",
    }
    first = client.post("/api/public/shop-apply", json=payload)
    assert first.status_code == 201, first.text
    body = first.json()
    assert body["application"]["business_name"] == "Chinook Tire & Wheel"
    assert body["application"]["city_name"] == "Calgary"
    assert body["application"]["region"] == "AB"
    assert body["application"]["city_matched"] is False
    assert body["application"]["status"] == "pending"
    # No listed city means no fabricated demand numbers.
    assert body["local_demand"]["sizes"] == []
    assert body["local_demand"]["waitlist_drivers"] == 0

    # Confirmation email recorded for the shop.
    sent = session.scalars(
        select(EmailMessage).where(EmailMessage.kind == "shop_application_received")
    ).all()
    assert any(m.to_address == "jordan@chinooktire.example" for m in sent)

    # Re-submitting the same business + email returns 200 without duplicating rows.
    second = client.post("/api/public/shop-apply", json=payload)
    assert second.status_code == 200, second.text
    assert second.json()["application"]["id"] == body["application"]["id"]
    count = session.query(ShopApplication).filter_by(email="jordan@chinooktire.example").count()
    assert count == 1


def test_shop_apply_matches_known_city_and_returns_real_local_demand(client, session):
    ottawa = session.query(City).filter_by(slug="ottawa").one()
    make_lead(session, ottawa, size=SIZE, first_name="Alex", phone="6135550111")
    session.add(
        InterestRegistration(
            city_id=ottawa.id,
            first_name="Wait",
            email="wait@example.com",
            consent_given=True,
            consent_text="Notify me",
        )
    )
    session.flush()

    res = client.post(
        "/api/public/shop-apply",
        json={
            "business_name": "Rideau Rack Tires",
            "contact_name": "Patel",
            "email": "patel@rideaurack.example",
            "city_name": "Ottawa",
            "region": "ON",
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["application"]["city_matched"] is True
    sizes = {item["tire_size"]: item["asked"] for item in body["local_demand"]["sizes"]}
    assert sizes.get(SIZE, 0) >= 1
    assert body["local_demand"]["waitlist_drivers"] >= 1


def test_admin_approves_and_declines_shop_applications(client, session):
    # Create an application in a listed city and approve it.
    apply_res = client.post(
        "/api/public/shop-apply",
        json={
            "business_name": "Steel City Racks",
            "contact_name": "Samira",
            "email": "samira@steelcityracks.example",
            "phone": "905-555-0144",
            "city_name": "Hamilton",
            "region": "ON",
            "address": "220 Barton St E",
            "install_capacity_per_day": 5,
        },
    )
    assert apply_res.status_code == 201, apply_res.text
    app_id = apply_res.json()["application"]["id"]

    # Admin listing shows it as pending.
    listed = client.get("/api/admin/shop-applications", headers=ADMIN)
    assert listed.status_code == 200, listed.text
    assert any(a["id"] == app_id and a["status"] == "pending" for a in listed.json()["applications"])

    # Approve creates a Shop, issues its intake_token, and returns start_url + live customer link.
    approved = client.post(f"/api/admin/shop-applications/{app_id}/approve", headers=ADMIN)
    assert approved.status_code == 200, approved.text
    ab = approved.json()
    assert ab["application"]["status"] == "approved"
    assert ab["city_created"] is False
    assert ab["shop"]["name"] == "Steel City Racks"
    assert ab["shop"]["start_url"].endswith("/start")
    live_start = client.get(f"/api/shop/{ab['shop']['intake_token']}/start")
    assert live_start.status_code == 200
    assert live_start.json()["shop"]["city_public"] is True
    assert "source=shop_link" in live_start.json()["driver_link"]

    # Approving an unlisted geography (Calgary, AB) auto-provisions a non-public `planned` city
    # and opens /shop/{token}/start without leaking the unlaunched city to /api/public/locations
    # and without handing out a broken customer funnel URL while public_listing_enabled is False.
    calgary_app = client.post(
        "/api/public/shop-apply",
        json={
            "business_name": "Bow River Tires",
            "contact_name": "Devon",
            "email": "devon@bowrivertires.example",
            "city_name": "Calgary",
            "region": "AB",
        },
    ).json()["application"]["id"]
    calgary_approved = client.post(f"/api/admin/shop-applications/{calgary_app}/approve", headers=ADMIN)
    assert calgary_approved.status_code == 200, calgary_approved.text
    cb = calgary_approved.json()
    assert cb["city_created"] is True
    assert cb["shop"]["city"] == "Calgary"
    planned_start = client.get(f"/api/shop/{cb['shop']['intake_token']}/start")
    assert planned_start.status_code == 200
    assert planned_start.json()["shop"]["city_public"] is False
    assert planned_start.json()["driver_link"] == ""
    public_slugs = [c["slug"] for c in client.get("/api/public/locations").json()["cities"]]
    assert cb["shop"]["city_slug"] not in public_slugs

    # Create a third application and decline it.
    third = client.post(
        "/api/public/shop-apply",
        json={
            "business_name": "Duplicate Demo Tire",
            "contact_name": "Chris",
            "email": "chris@dup.example",
            "city_name": "Red Deer",
            "region": "AB",
        },
    ).json()["application"]["id"]
    declined = client.post(
        f"/api/admin/shop-applications/{third}/decline",
        json={"notes": "Not a tire installer"},
        headers=ADMIN,
    )
    assert declined.status_code == 200, declined.text
    assert declined.json()["application"]["status"] == "declined"


# ---- direct shop offer photo upload + cross-shop isolation ------------------

def test_shop_can_upload_list_and_delete_own_offer_photos_and_cannot_touch_another_shop(client, session):
    shop_a = make_shop(session, name="Shop Alpha")
    shop_b = make_shop(session, name="Shop Beta")
    offer_a = make_offer(session, shop_a)
    offer_b = make_offer(session, shop_b)
    token_a = intake.issue_token(session, shop_a)
    session.flush()

    # Upload with EXIF GPS metadata — must be stripped.
    exif = Image.Exif()
    exif[0x8825] = {1: "N", 2: (45.0, 25.0, 12.0), 3: "W", 4: (75.0, 41.0, 30.0)}
    raw = photo_bytes(exif=exif.tobytes())
    up = client.post(
        f"/api/shop/{token_a}/offers/{offer_a.id}/photos",
        files={"file": ("rack.jpg", raw, "image/jpeg")},
        data={"caption": "Tread depth 9/32"},
    )
    assert up.status_code == 201, up.text
    photo_id = up.json()["photo"]["id"]

    stored = session.get(OfferPhoto, uuid.UUID(photo_id))
    assert stored is not None
    with Image.open(io.BytesIO(stored.data)) as img:
        assert not img.getexif()

    # Confirming or pausing the offer keeps its photos in the serialized response.
    confirmed = client.post(f"/api/shop/{token_a}/offers/{offer_a.id}/confirm", json={})
    assert confirmed.status_code == 200
    assert confirmed.json()["offer"]["photo_count"] == 1

    # Shop view serializes the attached photo strip.
    shop_view = client.get(f"/api/shop/{token_a}").json()
    offer_row = next(o for o in shop_view["offers"] if o["id"] == str(offer_a.id))
    assert offer_row["photo_count"] == 1
    assert offer_row["photos"][0]["id"] == photo_id

    # Cross-shop isolation: Shop A's token cannot upload to or list Shop B's offer.
    denied_upload = client.post(
        f"/api/shop/{token_a}/offers/{offer_b.id}/photos",
        files={"file": ("hack.jpg", photo_bytes(), "image/jpeg")},
    )
    assert denied_upload.status_code == 404
    assert client.get(f"/api/shop/{token_a}/offers/{offer_b.id}/photos").status_code == 404

    # Delete removes the photo cleanly. The delete answers with what it deleted and the remaining
    # coverage - not a photo strip - so the absence is confirmed through the list the shop page reads.
    deleted = client.delete(f"/api/shop/{token_a}/offers/{offer_a.id}/photos/{photo_id}")
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] == photo_id
    remaining = client.get(f"/api/shop/{token_a}/offers/{offer_a.id}/photos")
    assert remaining.json()["photos"] == []


# ---- local demand feelers and matching_drivers on add_offer -----------------

def test_shop_start_and_add_offer_surface_real_local_driver_feelers(client, session):
    shop = make_shop(session, city_slug="hamilton", name="Escarpment Tires")
    token = intake.issue_token(session, shop)
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    target_size = "215/55R17"
    make_lead(session, hamilton, size=target_size, first_name="Taylor", phone="9055550177")

    start = client.get(f"/api/shop/{token}/start")
    assert start.status_code == 200, start.text
    demand_sizes = {g["tire_size"]: g["asked"] for g in start.json()["local_demand"]["sizes"]}
    assert demand_sizes.get(target_size, 0) >= 1

    added = client.post(
        f"/api/shop/{token}/offers",
        json={
            "package_type": "set_of_4",
            "tire_size": target_size,
            "brand": "Toyo",
            "brand_tier": "semi_known",
            "tire_type": "all_season",
            "condition": "new",
            "price_all_in": 540,
        },
    )
    assert added.status_code == 201, added.text
    assert added.json()["matching_drivers"] >= 1


def test_expired_active_offer_is_retired_cleanly_on_reload(client, session):
    shop = make_shop(session, city_slug="ottawa", name="Cycle Rack Shop")
    token = intake.issue_token(session, shop)
    now = datetime.now(timezone.utc)
    expired_offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Toyo",
        brand_tier="semi_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=["215/55R17"],
        price_all_in_cents=51000,
        status="active",
        valid_from=now - timedelta(days=14),
        valid_until=now - timedelta(days=1),
    )
    session.add(expired_offer)
    session.flush()

    # Shop can pause/reload an expired offer to free the slot, and add the same combo back cleanly.
    paused = client.post(f"/api/shop/{token}/offers/{expired_offer.id}/pause", json={"reason": "Sold — reloaded"})
    assert paused.status_code == 200
    reloaded = client.post(
        f"/api/shop/{token}/offers",
        json={
            "package_type": "set_of_4",
            "tire_size": "215/55R17",
            "brand": "Michelin",
            "brand_tier": "semi_known",
            "tire_type": "all_season",
            "condition": "new",
            "price_all_in": 590,
        },
    )
    assert reloaded.status_code == 201, reloaded.text
