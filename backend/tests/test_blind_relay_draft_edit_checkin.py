"""Tests for Patch #3: Double-Blind Relay, Draft Editing & Blind Preview, and 24h Driver Check-In."""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import checkin  # noqa: E402
import intake  # noqa: E402
import notifications  # noqa: E402
import offers  # noqa: E402
import quotes  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

ADMIN = {"Authorization": "Bearer patch3-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "patch3-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    # The desk address is what a discrepancy alert is delivered to; without it the alert has
    # nowhere to go and the test would be asserting on a message that was never sent.
    monkeypatch.setenv("ADMIN_EMAIL", "desk@tires4today.test")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def _make_shop(session, city_slug="hamilton", name="Secret Bay Auto", postal="L8E 3H1"):
    city = session.query(City).filter_by(slug=city_slug).one()
    city.public_listing_enabled = True
    # A live city needs a recorded launch approval, or the check constraint refuses the row.
    now = datetime.now(timezone.utc)
    city.launch_status = "live"
    city.launch_approved_by = "operator"
    city.launch_approved_at = now
    city.launched_at = now
    city.seo_indexable = True
    shop = Shop(
        city_id=city.id,
        name=name,
        slug=f"shop-{uuid.uuid4().hex[:8]}",
        status="active",
        email="owner@secretbay.example",
        phone="+19055550199",
        address="555 Barton St E",
        postal_code=postal,
        install_capacity_per_day=5,
        sells_used_tires=True,
    )
    session.add(shop)
    session.flush()
    return city, shop


def _make_offer(session, shop, size="225/65R17", status="active", pkg="set_of_4", price=48000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type=pkg,
        tire_count=4 if pkg == "set_of_4" else 2,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="used",
        tire_sizes=[size],
        price_all_in_cents=price,
        status=status,
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now if status == "active" else None,
        price_week_start=offers.week_start(now),
        confirmed_via="intake" if status == "active" else None,
    )
    session.add(offer)
    session.flush()
    return offer


def test_double_blind_relay_hides_shop_until_booking_release_while_keeping_admin_snapshot(client, session):
    city, shop = _make_shop(session, name="Hidden Crown Tire", postal="L8E 2M4")
    offer = _make_offer(session, shop, size="225/65R17", status="active", price=49000)

    # 1. Public offers API & City Wall API both mask shop_name and null shop_slug.
    pub = client.get("/api/public/offers?city=hamilton&need=buy_4_tires&size=225/65R17")
    assert pub.status_code == 200, pub.text
    row = next(o for o in pub.json()["offers"] if o["id"] == str(offer.id))
    assert row["shop_identity_hidden"] is True
    assert row["shop_slug"] is None
    assert row["shop_name"] == "Verified Partner · Hamilton (L8E)"
    assert "Hidden Crown Tire" not in pub.text

    wall = client.get("/api/public/cities/hamilton/offers")
    assert wall.status_code == 200
    assert "Hidden Crown Tire" not in wall.text

    # 2. Submitting a lead still stores the real shop name on internal selected_offer_snapshot for /admin/leads.
    lead_res = client.post(
        "/api/public/leads",
        json={
            "idempotency_key": str(uuid.uuid4()),
            "city": "hamilton",
            "need": "buy_4",
            "selected_offer_id": str(offer.id),
            "vehicle": {"tire_size": "225/65R17"},
            "contact": {
                "first_name": "Samir",
                "email": "samir@example.com",
                "preferred_contact_method": "email",
                "consent": True,
            },
        },
    )
    assert lead_res.status_code == 201, lead_res.text
    lead = session.scalars(select(Lead).where(Lead.email == "samir@example.com")).one()
    assert lead.selected_offer_snapshot["shop_name"] == "Hidden Crown Tire"
    assert lead.selected_offer_snapshot["shop_identity_hidden"] is False

    # 3. Pre-release quote state & email keep real shop_name completely hidden; post-release unlocks it.
    now = datetime.now(timezone.utc)
    lead.assigned_shop_id = shop.id
    quote = Quote(
        lead_id=lead.id,
        shop_id=shop.id,
        offer_id=offer.id,
        public_token=f"qt-{uuid.uuid4().hex}",
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        condition="used",
        tire_size="225/65R17",
        price_all_in_cents=49000,
        status="sent",
        sent_at=now,
        expires_at=now + timedelta(hours=72),
    )
    session.add(quote)
    session.flush()

    pre = client.get(f"/api/public/quotes/{quote.public_token}")
    assert pre.status_code == 200, pre.text
    pre_body = pre.json()
    assert pre_body["released"] is False
    assert pre_body["shop"]["identity_hidden"] is True
    assert pre_body["shop"]["name"] == "Verified Partner · Hamilton (L8E)"
    assert "Hidden Crown Tire" not in pre.text

    delivery = quotes._deliver_link(session, quote, lead)
    assert delivery["ok"] is True
    assert "Hidden Crown Tire" not in notifications.OUTBOX[-1]["subject"]
    assert "Hidden Crown Tire" not in notifications.OUTBOX[-1]["body"]
    assert "Verified Partner · Hamilton (L8E)" in notifications.OUTBOX[-1]["body"]

    # After release, real shop name, street address, phone, and arrival_reference unlock.
    quote.status = "accepted"  # release follows acceptance
    lead.released_at = now
    lead.arrival_reference = "T4T-7742"
    session.flush()
    post = client.get(f"/api/public/quotes/{quote.public_token}").json()
    assert post["released"] is True
    assert post["shop"]["identity_hidden"] is False
    assert post["shop"]["name"] == "Hidden Crown Tire"
    assert post["shop"]["address"] == "555 Barton St E"
    assert post["arrival_reference"] == "T4T-7742"


def test_shop_can_edit_and_withdraw_draft_offers_and_preview_blind_driver_card(client, session):
    _city, shop_a = _make_shop(session, name="North End Tires", postal="L8L 1A1")
    _city2, shop_b = _make_shop(session, name="Other Shop", postal="L8H 1B1")
    token_a = intake.issue_token(session, shop_a)
    token_b = intake.issue_token(session, shop_b)

    active = _make_offer(session, shop_a, size="205/55R16", status="active", pkg="set_of_4", price=52000)
    draft = _make_offer(session, shop_a, size="225/65R17", status="draft", pkg="pair", price=25000)
    session.flush()

    # Shop view exposes 3-stage tracker, readiness checks, and blind driver_preview (no real shop name!).
    home = client.get(f"/api/shop/{token_a}").json()
    draft_row = next(o for o in home["offers"] if o["id"] == str(draft.id))
    assert draft_row["can_edit_draft"] is True
    assert draft_row["can_withdraw_draft"] is True
    assert draft_row["review_stage"]["step"] == 2
    assert draft_row["driver_preview"]["shop_identity_hidden"] is True
    assert draft_row["driver_preview"]["shop_name"] == "Verified Partner · Hamilton (L8L)"
    assert "North End Tires" not in draft_row["driver_preview"]["shop_name"]

    # PATCH updates draft size, brand (re-inferring brand_tier), price, and note while staying draft.
    patched = client.patch(
        f"/api/shop/{token_a}/offers/{draft.id}",
        json={
            "tire_size": "2155517",
            "brand": "Ironman",
            "price_all_in": "235",
            "availability_note": '8/32" matched pair',
        },
    )
    assert patched.status_code == 200, patched.text
    po = patched.json()["offer"]
    assert po["state"] == "draft"
    assert po["tire_size"] == "215/55R17"
    assert po["brand"] == "Ironman"
    assert po["brand_tier"] == "semi_known"
    assert po["price_all_in_cents"] == 23500
    assert po["availability_note"] == '8/32" matched pair'

    # Live offers cannot be edited via draft PATCH or withdrawn via DELETE (409).
    assert client.patch(f"/api/shop/{token_a}/offers/{active.id}", json={"price_all_in": "500"}).status_code == 409
    assert client.delete(f"/api/shop/{token_a}/offers/{active.id}").status_code == 409

    # Cross-shop isolation: Shop B cannot edit or withdraw Shop A's draft.
    assert client.patch(f"/api/shop/{token_b}/offers/{draft.id}", json={"price_all_in": "200"}).status_code == 404
    assert client.delete(f"/api/shop/{token_b}/offers/{draft.id}").status_code == 404

    # Withdraw draft deletes it immediately and frees the pair slot.
    deleted = client.delete(f"/api/shop/{token_a}/offers/{draft.id}")
    assert deleted.status_code == 200, deleted.text
    assert deleted.json()["deleted"] == str(draft.id)
    assert deleted.json()["capacity"]["packages"]["pair"]["used"] == 0


def test_24h_post_visit_checkin_flags_unreported_install_discrepancy_and_generates_whisper_twiml(client, session):
    city, shop = _make_shop(session, name="Main St Tire", postal="L8P 1A1")
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=city.id,
        assigned_shop_id=shop.id,
        first_name="Jordan",
        email="jordan.visit@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text=notifications.CONSENT_TEXT,
        consent_at=now - timedelta(days=3),
        need_type="buy_4",
        tire_size="225/65R17",
        tire_size_normalized="225/65R17",
        status="booked",
        released_at=now - timedelta(hours=30),
        arrival_reference="T4T-9911",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    quote = Quote(
        lead_id=lead.id,
        shop_id=shop.id,
        public_token=f"qt-{uuid.uuid4().hex}",
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        condition="used",
        tire_size="225/65R17",
        price_all_in_cents=46000,
        status="accepted",
        accepted_at=now - timedelta(hours=32),
        appointment_at=now - timedelta(hours=28),
        expires_at=now + timedelta(hours=24),
    )
    session.add(quote)
    session.flush()

    # 1. Dry run previews without sending or writing checkin_sent_at.
    dry = client.post("/api/admin/checkins/run?confirm=false", headers=ADMIN)
    assert dry.status_code == 200, dry.text
    assert dry.json()["due"] >= 1
    assert dry.json()["sent"] == 0
    session.refresh(lead)
    assert lead.checkin_sent_at is None

    # 2. Confirm run sends the 24h check-in email & mints checkin_token.
    real = client.post("/api/admin/checkins/run?confirm=true", headers=ADMIN)
    assert real.status_code == 200, real.text
    assert real.json()["sent"] >= 1
    session.refresh(lead)
    assert lead.checkin_token and lead.checkin_sent_at is not None

    # 3. Scanner-safe GET renders 1-tap HTML form without recording any response.
    page = client.get(f"/api/public/checkin/{lead.checkin_token}")
    assert page.status_code == 200
    assert "installed_as_quoted" in page.text
    session.refresh(lead)
    assert lead.checkin_response is None

    # 4. POST 'installed_as_quoted' while lead is still 'booked' flags discrepancy + alerts operator.
    ans = client.post(
        f"/api/public/checkin/{lead.checkin_token}",
        json={"response": "installed_as_quoted", "note": "Super fast bay!"},
    )
    assert ans.status_code == 200, ans.text
    body = ans.json()
    assert body["recorded"] is True
    assert body["discrepancy_flagged"] is True

    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    event_types = {e.event_type for e in events}
    assert "driver_checkin_recorded" in event_types
    assert "driver_reported_install_discrepancy" in event_types
    assert any("Install discrepancy flagged" in m["subject"] for m in notifications.OUTBOX)

    # 5. Repeating the same POST is idempotent.
    again = client.post(
        f"/api/public/checkin/{lead.checkin_token}",
        json={"response": "installed_as_quoted"},
    )
    assert again.status_code == 200 and again.json()["already_recorded"] is True

    # 6. Phase-2 Twilio Whisper TwiML helper produces valid XML containing Arrival Code & shop phone.
    twiml = checkin.whisper_twiml_preview(lead, quote, shop.phone)
    import xml.etree.ElementTree as ET
    root = ET.fromstring(twiml)
    assert root.tag == "Response"
    assert "T4T-9911" in twiml
    assert "+19055550199" in twiml
