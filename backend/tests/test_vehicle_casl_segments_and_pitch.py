"""Vehicle capture, P/LT tire size prefix safety, CASL opt-in separation, audience segments,
Rack Drop alerts, and unconventional shop-onboarding pitch kits.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import audience  # noqa: E402
import notifications  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import (  # noqa: E402
    AudienceCampaignSend,
    City,
    DriverVehicle,
    EmailSubscription,
    Lead,
    Prospect,
    Shop,
    ShopOffer,
)

ADMIN = {"Authorization": "Bearer pitch-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "pitch-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    # CASL sender identification is required, not optional: commercial email is refused without it.
    monkeypatch.setenv("TIRES4TODAY_MAILING_ADDRESS", "12 Bay St N, Hamilton, ON L8R 2N8")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def go_live(session, city):
    """Open a city the way the schema insists: a live city needs a recorded launch approval."""
    now = datetime.now(timezone.utc)
    city.launch_status = "live"
    city.launch_approved_by = "operator"
    city.launch_approved_at = now
    city.launched_at = now
    session.flush()


def test_p_prefix_matches_plain_size_while_lt_stays_distinct():
    assert offers.normalize_size("P255/55R20") == "255/55R20"
    assert offers.normalize_size("p205 55 16") == "205/55R16"
    assert offers.normalize_size("LT265/70R17") == "LT265/70R17"
    assert offers.normalize_size("ST205/75R15") == "ST205/75R15"


def test_vehicle_classifiers_and_fsa_helpers():
    assert audience.extract_fsa("l8e 3h1") == "L8E"
    assert audience.extract_fsa("bad") is None
    assert audience.extract_rim_size("255/55R20") == 20
    assert audience.rim_tier(20) == "oversize_20_plus"
    assert audience.classify_vehicle_class("Ford", "Explorer", "Limited", "255/55R20") == "suv_crossover"
    assert audience.classify_vehicle_class("Ford", "F-150", "XLT", "LT265/70R17") == "light_truck_van"
    assert audience.classify_vehicle_class("Tesla", "Model Y", "", "255/45R19") == "ev_hybrid"
    assert audience.classify_vehicle_class("Honda", "Civic", "LX", "205/55R16") == "compact_sedan"
    assert audience.vehicle_age_band(2025, ref_year=2026) == "0_3_yrs"
    assert audience.vehicle_age_band(2020, ref_year=2026) == "4_8_yrs"
    assert audience.vehicle_age_band(2014, ref_year=2026) == "9_plus_yrs"


def test_casl_opt_in_is_strictly_separate_and_populates_household_garage(client, session):
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    hamilton.public_listing_enabled = True
    go_live(session, hamilton)

    # 1. Lead WITHOUT marketing_opt_in: transactional consent=True MUST NOT opt them in.
    r1 = client.post(
        "/api/public/leads",
        json={
            "idempotency_key": f"no-optin-{uuid.uuid4().hex}",
            "city": "hamilton",
            "need": "buy_4",
            "location": {"postal_code": "L8E 3H1"},
            "vehicle": {
                "year": 2020,
                "make": "Ford",
                "model": "Explorer",
                "trim": "Limited",
                "tire_size": "P255/55R20",
                "tire_type": "all_season",
            },
            "preferences": {"priority": "best_value", "budget": "800_1000", "urgency": "this_week"},
            "contact": {
                "first_name": "Jordan",
                "email": "jordan.noopt@example.com",
                "preferred_contact_method": "email",
                "consent": True,
                "marketing_opt_in": False,
            },
        },
    )
    assert r1.status_code == 201, r1.text
    sub1 = session.query(EmailSubscription).filter_by(email="jordan.noopt@example.com").one()
    assert sub1.opted_in is False
    assert sub1.postal_fsa == "L8E"
    dv1 = session.query(DriverVehicle).filter_by(subscription_id=sub1.id).one()
    assert dv1.tire_size_normalized == "255/55R20"
    assert dv1.vehicle_class == "suv_crossover"

    # 2. Lead WITH explicit marketing_opt_in=True -> opted in + unsubscribe works.
    r2 = client.post(
        "/api/public/leads",
        json={
            "idempotency_key": f"optin-{uuid.uuid4().hex}",
            "city": "hamilton",
            "need": "buy_2",
            "location": {"postal_code": "L9C 2A1"},
            "vehicle": {
                "year": 2014,
                "make": "Honda",
                "model": "CR-V",
                "tire_size": "225/65R17",
                "condition": "used",
            },
            "preferences": {"priority": "lowest_price", "budget": "400_600", "urgency": "tomorrow"},
            "contact": {
                "first_name": "Maya",
                "email": "maya.optin@example.com",
                "preferred_contact_method": "email",
                "consent": True,
                "marketing_opt_in": True,
            },
        },
    )
    assert r2.status_code == 201, r2.text
    sub2 = session.query(EmailSubscription).filter_by(email="maya.optin@example.com").one()
    assert sub2.opted_in is True
    assert sub2.consent_text == notifications.MARKETING_CONSENT_TEXT

    # Segment report counts only opted-in drivers (never Jordan) and exposes zero emails.
    seg = client.get("/api/admin/audience/segments?city=hamilton", headers=ADMIN)
    assert seg.status_code == 200, seg.text
    assert seg.json()["totals"]["opted_in_drivers"] == 1
    assert "maya.optin@example.com" not in seg.text
    assert "jordan.noopt@example.com" not in seg.text
    assert any(a["segment"] == "9_plus_yrs" for a in seg.json()["sponsor_angles"])

    # GET unsubscribe page does NOT unsubscribe (mail-scanner safe).
    get_u = client.get(f"/api/public/unsubscribe/{sub2.unsubscribe_token}")
    assert get_u.status_code == 200
    session.refresh(sub2)
    assert sub2.opted_in is True

    # POST unsubscribe executes idempotently.
    post_u = client.post(f"/api/public/unsubscribe/{sub2.unsubscribe_token}")
    assert post_u.status_code == 200 and post_u.json()["unsubscribed"] is True
    session.refresh(sub2)
    assert sub2.opted_in is False and sub2.unsubscribed_at is not None


def test_pitch_kit_uses_real_vehicles_and_rack_drop_respects_cooldown(client, session):
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    hamilton.public_listing_enabled = True
    go_live(session, hamilton)

    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=hamilton.id,
        first_name="Alex",
        email="alex.wait@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text=notifications.CONSENT_TEXT,
        consent_at=datetime.now(timezone.utc),
        marketing_opt_in=True,
        marketing_opt_in_text=notifications.MARKETING_CONSENT_TEXT,
        marketing_opt_in_at=datetime.now(timezone.utc),
        need_type="buy_4",
        vehicle_year=2020,
        vehicle_make="Ford",
        vehicle_model="Explorer",
        tire_size="255/55R20",
        tire_size_normalized="255/55R20",
        status="new",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    audience.upsert_from_lead(session, lead)

    prospect = Prospect(
        city_id=hamilton.id,
        business_name="Barton Bay Tire",
        email="owner@bartonbay.example",
        phone="(905) 555-0144",
        notes="Sells used tires",
    )
    session.add(prospect)
    session.flush()

    kit = client.get(f"/api/admin/prospects/{prospect.id}/pitch-kit", headers=ADMIN)
    assert kit.status_code == 200, kit.text
    kb = kit.json()
    assert kb["has_real_demand"] is True
    assert "255/55R20" in kb["scripts"]["call_script"]
    assert "2020 Ford Explorer" in kb["scripts"]["call_script"]
    assert "1 photo" in kb["scripts"]["email_body"]
    assert "alex.wait@example.com" not in kit.text

    sent_pitch = client.post(f"/api/admin/prospects/{prospect.id}/send-pitch", headers=ADMIN)
    assert sent_pitch.status_code == 200, sent_pitch.text
    assert sent_pitch.json()["status"] == "sent"
    session.refresh(prospect)
    assert prospect.contact_status == "contacted"

    # Once a shop posts a matching 255/55R20 offer, Rack Drop matches Alex once and enforces cooldown.
    shop = Shop(
        city_id=hamilton.id,
        name="Barton Bay Tire",
        slug=f"barton-bay-{uuid.uuid4().hex[:6]}",
        status="active",
        install_capacity_per_day=4,
    )
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="used",
        tire_sizes=["255/55R20"],
        price_all_in_cents=52000,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now,
        price_week_start=offers.week_start(now),
    ))
    session.flush()

    prev = client.get(f"/api/admin/audience/rack-drop-preview?shop_id={shop.id}", headers=ADMIN)
    assert prev.status_code == 200
    assert prev.json()["eligible_subscribers"] == 1
    assert "alex.wait@example.com" not in prev.text

    drop1 = client.post("/api/admin/audience/rack-drop-send", json={"shop_id": str(shop.id)}, headers=ADMIN)
    assert drop1.status_code == 200 and drop1.json()["sent"] == 1
    drop2 = client.post("/api/admin/audience/rack-drop-send", json={"shop_id": str(shop.id)}, headers=ADMIN)
    assert drop2.status_code == 200 and drop2.json()["sent"] == 0
    assert session.query(AudienceCampaignSend).count() == 1


def test_commercial_email_is_refused_when_the_mailing_address_is_unset(client, session, monkeypatch):
    """CASL wants an address, so an unset address stops the send rather than quietly dropping it."""
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    hamilton.public_listing_enabled = True
    go_live(session, hamilton)

    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=hamilton.id,
        email="refuse.me@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text=notifications.CONSENT_TEXT,
        consent_at=datetime.now(timezone.utc),
        marketing_opt_in=True,
        marketing_opt_in_text=notifications.MARKETING_CONSENT_TEXT,
        marketing_opt_in_at=datetime.now(timezone.utc),
        need_type="buy_4",
        tire_size="255/55R20",
        tire_size_normalized="255/55R20",
        status="new",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    audience.upsert_from_lead(session, lead)

    shop = Shop(
        city_id=hamilton.id,
        name="Refuse Bay Tire",
        slug=f"refuse-bay-{uuid.uuid4().hex[:6]}",
        status="active",
        install_capacity_per_day=4,
    )
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="used",
        tire_sizes=["255/55R20"],
        price_all_in_cents=52000,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now,
        price_week_start=offers.week_start(now),
    ))
    session.flush()

    monkeypatch.delenv("TIRES4TODAY_MAILING_ADDRESS", raising=False)
    before = len(notifications.OUTBOX)
    refused = client.post("/api/admin/audience/rack-drop-send",
                          json={"shop_id": str(shop.id)}, headers=ADMIN)
    assert refused.status_code == 409, refused.text
    assert "TIRES4TODAY_MAILING_ADDRESS" in refused.text
    # Refused before a single message: the campaign is not half-sent.
    assert len(notifications.OUTBOX) == before


def test_rack_drop_never_points_drivers_at_a_shop_that_is_not_open(client, session):
    """A paused shop's public page 404s, so its rack must not be emailed to anyone."""
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    hamilton.public_listing_enabled = True
    go_live(session, hamilton)

    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=hamilton.id,
        email="paused.rack@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text=notifications.CONSENT_TEXT,
        consent_at=datetime.now(timezone.utc),
        marketing_opt_in=True,
        marketing_opt_in_text=notifications.MARKETING_CONSENT_TEXT,
        marketing_opt_in_at=datetime.now(timezone.utc),
        need_type="buy_4",
        tire_size="215/60R16",
        tire_size_normalized="215/60R16",
        status="new",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    audience.upsert_from_lead(session, lead)

    shop = Shop(
        city_id=hamilton.id,
        name="Paused Bay Tire",
        slug=f"paused-bay-{uuid.uuid4().hex[:6]}",
        status="paused",
        install_capacity_per_day=4,
    )
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=["215/60R16"],
        price_all_in_cents=49000,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now,
        price_week_start=offers.week_start(now),
    ))
    session.flush()

    prev = client.get(f"/api/admin/audience/rack-drop-preview?shop_id={shop.id}", headers=ADMIN)
    assert prev.status_code == 200
    assert prev.json()["offers_matched"] == 0
    assert prev.json()["eligible_subscribers"] == 0

    sent = client.post("/api/admin/audience/rack-drop-send",
                       json={"shop_id": str(shop.id)}, headers=ADMIN)
    assert sent.status_code == 200
    assert sent.json()["sent"] == 0
    assert "paused" in sent.json()["reason"].lower()


def test_a_second_pitch_email_the_same_day_says_already_sent_instead_of_500(client, session):
    """The unique (kind, dedupe_key) index is the rule; a repeat send reports it, it does not crash."""
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    go_live(session, hamilton)
    prospect = Prospect(
        city_id=hamilton.id,
        business_name="Double Send Tire",
        email="owner@doublesend.example",
        phone="(905) 555-0199",
        notes="Sells used tires",
    )
    session.add(prospect)
    session.flush()

    first = client.post(f"/api/admin/prospects/{prospect.id}/send-pitch", headers=ADMIN)
    assert first.status_code == 200, first.text
    assert first.json()["status"] == "sent"
    second = client.post(f"/api/admin/prospects/{prospect.id}/send-pitch", headers=ADMIN)
    assert second.status_code == 200, second.text
    assert second.json()["status"] == "already_sent_today"


def test_the_unsubscribe_button_shows_a_page_and_a_mail_client_still_gets_json(client, session):
    """A driver pressing the button must not be shown the JSON body meant for a mail server."""
    hamilton = session.query(City).filter_by(slug="hamilton").one()
    go_live(session, hamilton)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=hamilton.id,
        email="page.unsub@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text=notifications.CONSENT_TEXT,
        consent_at=datetime.now(timezone.utc),
        marketing_opt_in=True,
        marketing_opt_in_text=notifications.MARKETING_CONSENT_TEXT,
        marketing_opt_in_at=datetime.now(timezone.utc),
        need_type="buy_2",
        status="new",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    sub = audience.upsert_from_lead(session, lead)
    assert sub is not None

    page = client.post(f"/api/public/unsubscribe/{sub.unsubscribe_token}?ui=1")
    assert page.status_code == 200
    assert "text/html" in page.headers["content-type"]
    assert "unsubscribed" in page.text.lower()
    session.refresh(sub)
    assert sub.opted_in is False

    machine = client.post(f"/api/public/unsubscribe/{sub.unsubscribe_token}")
    assert machine.status_code == 200
    assert machine.json()["unsubscribed"] is True
