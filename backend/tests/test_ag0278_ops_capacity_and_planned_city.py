"""AG-0278: planned-city public offer/photo gating (G4), same-day completed bay capacity,
shop bay_today visibility, capacity-aware rescue backup ranking, and multi-size Rack Drop emails.
"""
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

import shop_clock  # noqa: E402
import audience  # noqa: E402
import intake  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import photos as photo_rules  # noqa: E402
import quotes as quote_rules  # noqa: E402
import relay  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
import shop_apply  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import (  # noqa: E402
    City,
    DriverVehicle,
    EmailMessage,
    EmailSubscription,
    Lead,
    Quote,
    Shop,
    ShopOffer,
)

SHARED = "ag0278-test-admin-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}
SIZE_A = "205/55R16"
SIZE_B = "225/65R17"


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
    monkeypatch.setenv("ADMIN_TOKEN", SHARED)
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "desk@tires4today.test")
    monkeypatch.setenv("TIRES4TODAY_MAILING_ADDRESS", "100 Main St W, Hamilton, ON L8P 1H6")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def _jpeg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), (80, 120, 160)).save(buf, format="JPEG")
    return buf.getvalue()


def _make_shop(session: Session, city: City, name: str, capacity: int = 4, status: str = "active") -> Shop:
    slug = f"{name.lower().replace(' ', '-')}-{uuid.uuid4().hex[:6]}"
    shop = Shop(
        city_id=city.id,
        name=name,
        slug=slug,
        address="100 Main St",
        phone="+16135550100",
        email=f"{slug}@example.com",
        status=status,
        install_capacity_per_day=capacity,
        sells_used_tires=True,
    )
    session.add(shop)
    session.flush()
    intake.issue_token(session, shop)
    return shop


def _make_offer(session: Session, shop: Shop, size: str = SIZE_A, price_cents: int = 62000,
                brand: str = "Michelin", fresh: bool = True) -> ShopOffer:
    now = datetime.now(timezone.utc)
    confirmed = now if fresh else now - timedelta(days=14)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand=brand,
        brand_tier="well_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=[size],
        price_all_in_cents=price_cents,
        includes_tires=True,
        includes_mounting=True,
        includes_balancing=True,
        includes_disposal=True,
        includes_taxes=True,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=14),
        confirmed_at=confirmed,
    )
    session.add(offer)
    session.flush()
    return offer


def _book_visit(session: Session, city: City, shop: Shop, offer: ShopOffer, appt_dt: datetime,
                lead_status: str = "booked") -> Lead:
    lead = Lead(
        requested_city_id=city.id,
        assigned_shop_id=shop.id,
        selected_offer_id=offer.id,
        need_type="buy_4",
        tire_size=offer.tire_sizes[0],
        status=lead_status,
        shop_confirmed_at=datetime.now(timezone.utc),
        shop_confirmation={"outcome": "confirmed", "price_all_in_cents": offer.price_all_in_cents},
        released_at=datetime.now(timezone.utc),
        arrival_reference=f"T4T-{uuid.uuid4().hex[:6].upper()}",
        idempotency_key=uuid.uuid4().hex,
        email="driver@example.com",
        consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    quote = Quote(
        lead_id=lead.id,
        shop_id=shop.id,
        offer_id=offer.id,
        package_type=offer.package_type,
        tire_count=offer.tire_count,
        brand=offer.brand,
        condition=offer.condition,
        tire_size=offer.tire_sizes[0],
        price_all_in_cents=offer.price_all_in_cents,
        appointment_at=appt_dt,
        status="accepted",
        sent_at=datetime.now(timezone.utc),
        accepted_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
        public_token=uuid.uuid4().hex,
    )
    session.add(quote)
    session.flush()
    return lead


def test_g4_planned_unlisted_city_offers_and_photos_stay_hidden_until_city_opens(client, session):
    """G4: an approved shop in an unlisted planned city stays off public offers, unconfirmed count, and photos."""
    applied = client.post("/api/public/shop-apply", json={
        "business_name": "Limestone Bay Tire",
        "contact_name": "Nadia",
        "email": "nadia@limestonebay.example",
        "phone": "613-555-0199",
        "city_name": "Kingston",
        "region": "ON",
        "address": "220 Princess St",
        "install_capacity_per_day": 4,
    })
    assert applied.status_code == 201, applied.text
    app_id = applied.json()["application"]["id"]

    approved = client.post(f"/api/admin/shop-applications/{app_id}/approve", headers=ADMIN)
    assert approved.status_code == 200, approved.text
    body = approved.json()
    city_slug = body["shop"]["city_slug"]
    token = body["shop"]["intake_token"]

    # First price activates the shop record for launch readiness, but never claims it is showing publicly yet.
    added = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "set_of_4",
        "tire_size": SIZE_A,
        "brand": "Michelin",
        "brand_tier": "well_known",
        "tire_type": "all_season",
        "condition": "new",
        "price_all_in": "640.00",
    })
    assert added.status_code == 201, added.text
    offer_id = added.json()["offer"]["id"]
    assert "showing to drivers now" not in added.json()["message"].lower()
    assert "opens to drivers" in added.json()["message"].lower()

    # Upload a photo onto that offer; public photo route must return 404 while city is unlisted.
    offer_obj = session.get(ShopOffer, uuid.UUID(offer_id))
    uploaded = photo_rules.add(session, offer_obj, _jpeg_bytes(), caption="Full set")
    photo_id = uploaded["photo"]["id"]

    public_resp = client.get(f"/api/public/offers?city={city_slug}&need=buy_4_tires&size={SIZE_A}")
    assert public_resp.status_code == 200
    assert public_resp.json()["offers"] == []
    assert public_resp.json()["unconfirmed_match_count"] == 0

    photo_resp = client.get(f"/api/public/offers/{offer_id}/photos/{photo_id}")
    assert photo_resp.status_code == 404

    reasons = offer_rules.why_not_public(session, offer_obj)
    assert any("not open to public listings" in r.lower() for r in reasons)

    # Shop portal truthfully says visibility.showing is False while the city is not open.
    view = client.get(f"/api/shop/{token}").json()
    assert view["visibility"]["showing"] is False
    assert "not open to public listings" in (view["visibility"]["reason"] or "").lower()

    # Opening the city flips both public offers and photos on immediately.
    city = session.query(City).filter_by(slug=city_slug).one()
    city.public_listing_enabled = True
    session.flush()
    assert client.get(f"/api/public/offers?city={city_slug}&need=buy_4_tires&size={SIZE_A}").json()["offers"]
    assert client.get(f"/api/public/offers/{offer_id}/photos/{photo_id}").status_code == 200


def test_completed_same_day_install_counts_toward_daily_capacity_and_shop_bay_today(session):
    """A bay that already completed its daily quota earlier today stays counted as full."""
    city = session.query(City).filter_by(slug="ottawa").one()
    shop = _make_shop(session, city, "Morning Bay Tire", capacity=1)
    offer = _make_offer(session, shop, size=SIZE_A, price_cents=59000)

    now = datetime.now(timezone.utc)
    _book_visit(session, city, shop, offer, appt_dt=now, lead_status="completed")

    assert quote_rules.booked_count_for_day(session, shop.id, now, city.timezone or "America/Toronto") == 1
    cap = quote_rules.capacity_for_appointment(session, shop, now, city.timezone or "America/Toronto")
    assert cap["booked"] == 1 and cap["capacity"] == 1 and cap["full"] is True

    booked_map = routing._booked_today_map(session, {shop.id}, now, city.timezone or "America/Toronto")
    assert booked_map.get(str(shop.id)) == 1

    # Shop portal exposes today's bay load cleanly without driver PII.
    view = intake.shop_view(session, shop)
    assert view["bay_today"]["booked"] == 1
    assert view["bay_today"]["capacity"] == 1
    assert view["bay_today"]["full"] is True


def test_rescue_backups_deprioritize_full_today_shop_and_escalate_leads_next_action(session):
    """Gone/chase backup lists put open-bay partners ahead of cheaper full-today shops, and 4h+ escalations surface in next_action."""
    city = session.query(City).filter_by(slug="ottawa").one()
    quiet_shop = _make_shop(session, city, "Silent Partner Tire", capacity=4)
    full_cheap = _make_shop(session, city, "Cheap Full Today Tire", capacity=1)
    open_backup = _make_shop(session, city, "Open Bay Rescue Tire", capacity=4)

    quiet_offer = _make_offer(session, quiet_shop, size=SIZE_A, price_cents=61000)
    full_offer = _make_offer(session, full_cheap, size=SIZE_A, price_cents=54000)
    _make_offer(session, open_backup, size=SIZE_A, price_cents=62000)

    now = datetime.now(timezone.utc)
    # Fill full_cheap for today.
    _book_visit(session, city, full_cheap, full_offer, appt_dt=now, lead_status="booked")

    # Lead silent for 5 hours on quiet_shop.
    lead = Lead(
        requested_city_id=city.id,
        assigned_shop_id=quiet_shop.id,
        selected_offer_id=quiet_offer.id,
        need_type="buy_4",
        tire_size=SIZE_A,
        status="matched",
        shop_alert_sent_at=shop_clock.shift_back(now, 300),
        idempotency_key=uuid.uuid4().hex,
        email="driver@example.com",
        consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()

    q = relay.queue(session, city_slug="ottawa")
    assert q["counts"]["escalate"] >= 1
    # The seeded Ottawa partners are real candidates too, so the assertion is about our own two
    # shops: the lead escalates, and the open-bay partner outranks the cheaper full-today one.
    assert "overdue" in q["next_action"]
    assert "Silent Partner Tire" in q["next_action"]
    assert "reassign" in q["next_action"]

    chase_row = next(row for row in q["awaiting_shop"] if row["lead_id"] == str(lead.id))
    assert chase_row["escalate"] is True
    names = [choice["shop_name"] for choice in chase_row["alternatives"]]
    assert "Open Bay Rescue Tire" in names
    if "Cheap Full Today Tire" in names:
        assert names.index("Open Bay Rescue Tire") < names.index("Cheap Full Today Tire")
    full_choice = next(c for c in chase_row["alternatives"] if c["shop_name"] == "Cheap Full Today Tire"
                       ) if "Cheap Full Today Tire" in names else None
    if full_choice is not None:
        assert full_choice["at_capacity_today"] is True


def test_multi_size_household_rack_drop_includes_every_matched_size_and_browse_link(client, session):
    """A two-vehicle household matching two sizes gets both sizes in the subject and per-size browse links."""
    city = session.query(City).filter_by(slug="ottawa").one()
    now = datetime.now(timezone.utc)
    city.public_listing_enabled = True
    city.launch_status = "live"
    city.launch_approved_by = "operator"
    city.launch_approved_at = now
    city.launched_at = now
    shop = _make_shop(session, city, "Two-Car Rack Tire", capacity=4)
    o1 = _make_offer(session, shop, size=SIZE_A, price_cents=58000, brand="Toyo")
    o2 = _make_offer(session, shop, size=SIZE_B, price_cents=69000, brand="Michelin")

    sub = EmailSubscription(
        city_id=city.id,
        email="twocar@example.com",
        first_name="Alex",
        opted_in=True,
        unsubscribe_token="unsub-multi-size-token-1234",
        is_demo=False,
    )
    session.add(sub)
    session.flush()
    session.add_all([
        DriverVehicle(subscription_id=sub.id, year=2020, make="Honda", model="Civic",
                      tire_size_normalized=SIZE_A, is_demo=False),
        DriverVehicle(subscription_id=sub.id, year=2022, make="Toyota", model="RAV4",
                      tire_size_normalized=SIZE_B, is_demo=False),
    ])
    session.flush()

    res = audience.send_rack_drop(session, shop, now=datetime.now(timezone.utc))
    assert res["sent"] == 1
    mail = session.query(EmailMessage).filter_by(kind="driver_rack_drop", shop_id=shop.id).one()
    assert SIZE_A in mail.subject and SIZE_B in mail.subject
    assert f"offer={o1.id}" in mail.body and f"offer={o2.id}" in mail.body
    assert "/ottawa/tires/205-55r16" in mail.body
    assert "/ottawa/tires/225-65r17" in mail.body
