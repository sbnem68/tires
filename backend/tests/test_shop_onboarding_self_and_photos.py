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


def go_live(session, city):
    """Open a city the way the schema insists: a live city needs a recorded launch approval."""
    now = datetime.now(timezone.utc)
    city.launch_status = "live"
    city.launch_approved_by = "operator"
    city.launch_approved_at = now
    city.launched_at = now
    session.flush()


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

    # Delete removes the photo cleanly.
    deleted = client.delete(f"/api/shop/{token_a}/offers/{offer_a.id}/photos/{photo_id}")
    assert deleted.status_code == 200, deleted.text
    # `photos.remove` answers with what it deleted and the offer's remaining coverage, which is the
    # shape the admin routes already read.
    assert deleted.json()["deleted"] == photo_id
    assert deleted.json()["coverage"]["count"] == 0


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


def test_shop_photo_route_serves_unconfirmed_and_draft_photos_with_cross_shop_isolation(client, session):
    shop_a = make_shop(session, city_slug="hamilton", name="Barton Bay Tires")
    shop_b = make_shop(session, city_slug="hamilton", name="Other Bay Tires")
    token_a = intake.issue_token(session, shop_a)
    token_b = intake.issue_token(session, shop_b)

    # An unconfirmed (stale) offer returns 404 on the public photo route, but must still render on /shop/{token}.
    stale_offer = make_offer(session, shop_a, size="205/55R16")
    stale_offer.confirmed_at = datetime.now(timezone.utc) - timedelta(days=10)
    session.flush()

    uploaded = client.post(
        f"/api/shop/{token_a}/offers/{stale_offer.id}/photos",
        files={"file": ("rack.jpg", photo_bytes((40, 120, 60)), "image/jpeg")},
    )
    assert uploaded.status_code == 201, uploaded.text
    photo = uploaded.json()["photo"]
    assert photo["url"] == f"/api/shop/{token_a}/offers/{stale_offer.id}/photos/{photo['id']}"

    # Public route stays strictly gated (404 while unconfirmed).
    assert client.get(f"/api/public/offers/{stale_offer.id}/photos/{photo['id']}").status_code == 404

    # Shop's own token route returns 200 image/jpeg bytes.
    own = client.get(photo["url"])
    assert own.status_code == 200
    assert own.headers["content-type"].startswith("image/jpeg")
    assert len(own.content) > 100

    # Cross-shop token gets 404.
    stranger = client.get(f"/api/shop/{token_b}/offers/{stale_offer.id}/photos/{photo['id']}")
    assert stranger.status_code == 404


def test_brand_tier_auto_inferred_and_bay_fill_terms_and_admin_fee_override(client, session):
    shop = make_shop(session, city_slug="hamilton", name="Fair Split Auto")
    token = intake.issue_token(session, shop)

    # Default terms are $35/set, $20/pair, 2 free founding installs.
    home = client.get(f"/api/shop/{token}").json()
    assert home["terms"]["fee_set_cents"] == 3500
    assert home["terms"]["fee_pair_cents"] == 2000
    assert home["terms"]["founding_free_installs"] == 2

    # Posting without brand_tier infers well_known for Michelin and semi_known for lesser-known brands.
    first = client.post(
        f"/api/shop/{token}/offers",
        json={
            "package_type": "set_of_4",
            "tire_size": "2055516",
            "brand": "Michelin",
            "tire_type": "all_season",
            "condition": "used",
            "price_all_in": "440",
        },
    )
    assert first.status_code == 201, first.text
    assert first.json()["offer"]["tire_size"] == "205/55R16"
    assert first.json()["offer"]["brand_tier"] == "well_known"

    second = client.post(
        f"/api/shop/{token}/offers",
        json={
            "package_type": "pair",
            "tire_size": "225/65R17",
            "brand": "Ironman",
            "tire_type": "winter",
            "condition": "used",
            "price_all_in": "210",
        },
    )
    assert second.status_code == 201, second.text
    assert second.json()["offer"]["brand_tier"] == "semi_known"

    # Admin can set $0 founding trial fee cleanly without _terms falling back to defaults.
    patched = client.patch(
        f"/api/admin/shops/{shop.id}",
        headers=ADMIN,
        json={"referral_fee_set_cents": 0, "referral_fee_pair_cents": 0},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["shop"]["referral_fee_set_cents"] == 0
    assert patched.json()["shop"]["referral_fee_pair_cents"] == 0

    after = client.get(f"/api/shop/{token}").json()
    assert after["terms"]["fee_set_cents"] == 0
    assert after["terms"]["fee_pair_cents"] == 0


def test_public_city_offers_wall_and_admin_channel_kit(client, session):
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    hamilton.public_listing_enabled = True
    go_live(session, hamilton)
    shop = make_shop(session, city_slug="hamilton", name="Steel City Tires")
    offer = make_offer(session, shop, size="225/65R17")
    offer.condition = "used"
    offer.price_all_in_cents = 42000
    offer.availability_note = '8/32" tread'
    session.flush()

    wall = client.get("/api/public/cities/hamilton/offers?condition=used")
    assert wall.status_code == 200, wall.text
    body = wall.json()
    assert any(o["id"] == str(offer.id) for o in body["offers"])
    assert "225/65R17" in body["available_sizes"]
    assert body["counts"]["used"] >= 1

    kit = client.get("/api/admin/cities/hamilton/channel-kit", headers=ADMIN)
    assert kit.status_code == 200, kit.text
    kit_body = kit.json()
    assert kit_body["live_offer_count"] >= 1
    assert "225/65R17" in kit_body["channels"]["kijiji"]["body"]
    assert "source=kijiji" in kit_body["channels"]["kijiji"]["url"]
    assert "source=facebook" in kit_body["channels"]["facebook"]["url"]
    assert "-facebook-" in kit_body["channels"]["facebook"]["url"]
    assert "-google-" in kit_body["channels"]["google"]["landing_url"]
    assert "before publishing" in kit_body["publication_note"]
    assert any("225/65R17" in kw for kw in kit_body["channels"]["google"]["keywords"])
    assert any(sk["shop_name"] == "Steel City Tires" for sk in kit_body["shop_kits"])


def test_public_shop_showcase_and_dynamic_seo_routes_respect_privacy_and_indexing_gates(client, session, monkeypatch):
    import seo

    hamilton = session.query(City).filter_by(slug="hamilton").one()
    hamilton.public_listing_enabled = True
    hamilton.seo_indexable = True
    go_live(session, hamilton)
    shop = make_shop(session, city_slug="hamilton", name="Escarpment Wheel & Tire")
    offer = make_offer(session, shop, size="205/55R16")
    offer.price_all_in_cents = 46000
    session.flush()

    # Private shop flyer returns live offers with X-Robots-Tag: noindex & never leaks street address/phone/email.
    res = client.get(f"/api/public/cities/hamilton/shops/{shop.slug}")
    assert res.status_code == 200, res.text
    assert "noindex" in (res.headers.get("x-robots-tag") or "")
    payload = res.json()
    assert payload["shop"]["name"] == "Escarpment Wheel & Tire"
    assert payload["offers"][0]["tire_size"] == "205/55R16"
    raw_text = res.text
    assert shop.address not in raw_text
    assert shop.phone not in raw_text
    assert shop.email not in raw_text

    # Indexing disabled by default -> robots blocks and sitemap stays empty with noindex.
    monkeypatch.setenv("SITE_INDEXING_ENABLED", "false")
    assert "Disallow: /" in client.get("/robots.txt").text
    assert "<loc>" not in client.get("/sitemap.xml").text

    # Indexing enabled -> robots allows public pages, disallows /shop/ & /admin/, and sitemap lists shop + size pages.
    monkeypatch.setenv("SITE_INDEXING_ENABLED", "true")
    robots = client.get("/robots.txt").text
    assert "Disallow: /shop/" in robots and "Sitemap: https://tires4today.test/sitemap.xml" in robots
    sitemap = client.get("/sitemap.xml").text
    # Shop flyers are unlisted: a shop may share its own page, but the sitemap never advertises it.
    assert f"https://tires4today.test/hamilton/shops/{shop.slug}" not in sitemap
    assert "https://tires4today.test/hamilton/tires/205-55r16" in sitemap

    # The shop flyer keeps its own title, canonical and JSON-LD for a direct share, but stays
    # noindex: it is the shop's page to hand out, not a marketplace landing page.
    base_html = '<html><head><title>Tires4Today</title><meta name="robots" content="noindex, nofollow" /></head><body><div id="root"></div></body></html>'
    hydrated = seo.render_html_for_path(session, f"/hamilton/shops/{shop.slug}", base_html)
    assert "Escarpment Wheel &amp; Tire" in hydrated
    assert 'content="noindex, nofollow"' in hydrated
    assert f'href="https://tires4today.test/hamilton/shops/{shop.slug}"' in hydrated
    assert "AutoRepair" in hydrated
    assert shop.address not in hydrated
    assert shop.phone not in hydrated




def test_public_duplicate_does_not_reveal_prior_private_details_and_zero_capacity_is_preserved(client, session):
    payload = {"business_name": "Privacy Rack QA", "email": "privacy-rack@example.test",
               "city_name": "Hamilton", "phone": "9055550199", "address": "Secret details",
               "sample_inventory": "Confidential rack note", "install_capacity_per_day": 0}
    first = client.post("/api/public/shop-apply", json=payload)
    assert first.status_code == 201, first.text
    second = client.post("/api/public/shop-apply", json={k: payload[k] for k in ("business_name", "email", "city_name")})
    assert second.status_code == 200
    public = second.json()["application"]
    for field in ("phone", "address", "contact_name", "sample_inventory", "notes", "install_capacity_per_day", "converted_shop_id"):
        assert field not in public
    approved = client.post(f"/api/admin/shop-applications/{public['id']}/approve", headers=ADMIN)
    assert approved.status_code == 200, approved.text
    shop = session.get(Shop, uuid.UUID(approved.json()["shop"]["id"]))
    assert shop.install_capacity_per_day == 0
    assert client.post(f"/api/admin/shop-applications/{public['id']}/approve", headers=ADMIN).status_code == 409


def test_missing_capacity_is_not_invented_when_approving(client, session):
    applied = client.post("/api/public/shop-apply", json={"business_name": "No Capacity QA",
        "email": "unknown-capacity@example.test", "city_name": "Hamilton"})
    approved = client.post(f"/api/admin/shop-applications/{applied.json()['application']['id']}/approve", headers=ADMIN)
    assert approved.status_code == 200, approved.text
    shop = session.get(Shop, uuid.UUID(approved.json()["shop"]["id"]))
    assert shop.install_capacity_per_day == 0
