"""AG-0280: live appointment bay-load preview on GET /leads/{id}/quote, strict boolean
override_capacity enforcement, and rescue-ranking invariant checker for live desk smoke walks.
"""
import importlib.util
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Quote, Shop, ShopOffer  # noqa: E402

SHARED = "ag0280-test-admin-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}
SIZE = "205/55R16"


def _load_smoke_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "verify_live_desk_and_mail.py"
    spec = importlib.util.spec_from_file_location("verify_live_desk_and_mail", path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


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
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def _make_shop_and_offer(session: Session, city: City, capacity: int = 1):
    slug = f"preview-bay-{uuid.uuid4().hex[:6]}"
    shop = Shop(
        city_id=city.id,
        name="Preview Bay Tire",
        slug=slug,
        address="10 Bay St",
        phone="+16135550111",
        email=f"{slug}@example.com",
        status="active",
        install_capacity_per_day=capacity,
    )
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=[SIZE],
        price_all_in_cents=62000,
        includes_tires=True,
        includes_mounting=True,
        includes_balancing=True,
        includes_disposal=True,
        includes_taxes=True,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=14),
        confirmed_at=now,
    )
    session.add(offer)
    session.flush()
    return shop, offer


def _make_lead_with_quote(session: Session, city: City, shop: Shop, offer: ShopOffer,
                          appt_dt: datetime, status: str = "quoted"):
    now = datetime.now(timezone.utc)
    lead = Lead(
        requested_city_id=city.id,
        assigned_shop_id=shop.id,
        selected_offer_id=offer.id,
        need_type="buy_4",
        tire_size=SIZE,
        status=status,
        shop_confirmed_at=now,
        shop_confirmation={"outcome": "confirmed", "price_all_in_cents": offer.price_all_in_cents},
        released_at=now if status == "booked" else None,
        arrival_reference=f"T4T-{uuid.uuid4().hex[:6].upper()}" if status == "booked" else None,
        idempotency_key=uuid.uuid4().hex,
        email="driver@example.com",
        consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=now,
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
        tire_size=SIZE,
        price_all_in_cents=offer.price_all_in_cents,
        appointment_at=appt_dt,
        status="accepted",
        sent_at=now,
        accepted_at=now,
        expires_at=now + timedelta(hours=72),
        public_token=uuid.uuid4().hex,
    )
    session.add(quote)
    session.flush()
    return lead, quote


def test_quote_capacity_preview_tracks_picked_date_and_rejects_string_override(client, session):
    city = session.query(City).filter_by(slug="ottawa").one()
    shop, offer = _make_shop_and_offer(session, city, capacity=1)
    day_one = (datetime.now(timezone.utc) + timedelta(days=2)).replace(hour=15, minute=0, second=0, microsecond=0)
    day_two = day_one + timedelta(days=1)

    _make_lead_with_quote(session, city, shop, offer, appt_dt=day_one, status="booked")
    candidate, _ = _make_lead_with_quote(session, city, shop, offer, appt_dt=day_one, status="quoted")

    # Day 1 is full (1/1).
    full_preview = client.get(f"/api/admin/leads/{candidate.id}/quote", headers=ADMIN)
    assert full_preview.status_code == 200
    assert full_preview.json()["capacity_status"]["full"] is True
    assert full_preview.json()["capacity_status"]["booked"] == 1

    # Previewing day 2 shows an open bay (0/1) without mutating the quote.
    open_preview = client.get(
        f"/api/admin/leads/{candidate.id}/quote",
        params={"appointment_at": day_two.isoformat()},
        headers=ADMIN,
    )
    assert open_preview.status_code == 200
    assert open_preview.json()["capacity_status"]["full"] is False
    assert open_preview.json()["capacity_status"]["booked"] == 0

    # A truthy non-boolean string "false" must NOT bypass the capacity guard.
    refused = client.post(
        f"/api/admin/leads/{candidate.id}/booking",
        json={"appointment_at": day_one.isoformat(), "override_capacity": "false"},
        headers=ADMIN,
    )
    assert refused.status_code == 409


def test_verify_live_desk_script_catches_inverted_rescue_ranking():
    smoke = _load_smoke_module()
    bad_desk = {
        "chase": [
            {
                "reference": "T4T-1111",
                "alternatives": [
                    {"shop_name": "Full Cheap", "at_capacity_today": True},
                    {"shop_name": "Open Bay", "at_capacity_today": False},
                ],
            }
        ],
        "gone": [],
        "alternatives": [],
    }
    violations = smoke.check_rescue_invariants(bad_desk)
    assert len(violations) == 1
    assert "Full Cheap" in violations[0] and "Open Bay" in violations[0]

    good_desk = {
        "chase": [
            {
                "reference": "T4T-1111",
                "alternatives": [
                    {"shop_name": "Open Bay", "at_capacity_today": False},
                    {"shop_name": "Full Cheap", "at_capacity_today": True},
                ],
            }
        ],
        "gone": [],
        "alternatives": [],
    }
    assert smoke.check_rescue_invariants(good_desk) == []
