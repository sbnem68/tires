"""The desk's half of the referral: seeing what is owed, and saying what arrived.

Checkpoint 10 records the money when a driver is marked as having come. Until this slice nothing could
say that a shop had paid, so "owed" was a number that only ever grew. These tests hold the four
promises of the panel: only a completed install is a referral, a demo install is never revenue, a
payment change is recorded once with the person who made it, and no driver contact detail appears in
anything the screen can read.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer referral-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "referral-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, set_fee=4500, pair_fee=2250):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com",
                referral_fee_set_cents=set_fee, referral_fee_pair_cents=pair_fee)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True)
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, status="booked", is_demo=False):
    lead = Lead(idempotency_key=str(uuid.uuid4()), status=status,
                requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name="Dana",
                email="dana@example.com", phone="+16135550142",
                preferred_contact_method="email", consent_given=True, consent_text="ok",
                consent_at=datetime.now(timezone.utc), is_demo=is_demo)
    session.add(lead)
    session.flush()
    return lead


def make_quote(session, lead, shop, package_type="set_of_4", tire_count=4, cents=52000):
    now = datetime.now(timezone.utc)
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status="accepted",
                  package_type=package_type, tire_count=tire_count, brand="Michelin",
                  condition="new", tire_size=SIZE, price_all_in_cents=cents, sent_at=now,
                  expires_at=now + timedelta(hours=72), accepted_at=now,
                  appointment_at=now - timedelta(hours=1))
    session.add(quote)
    session.flush()
    lead.assigned_shop_id = shop.id
    session.flush()
    return quote


def came(session, slug=None, is_demo=False, **shop_kw):
    """A booked lead that the operator has marked as having come, through the real route."""
    shop = make_shop(session, slug=slug, **shop_kw)
    make_offer(session, shop)
    lead = make_lead(session, is_demo=is_demo)
    make_quote(session, lead, shop)
    return shop, lead


def record_came(client, lead):
    response = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True}, headers=ADMIN)
    assert response.status_code == 200, response.text
    return response


def install_for(session, lead):
    return session.query(Install).filter_by(lead_id=lead.id).one()


# --------------------------------------------------------------------------- what counts
def test_a_completed_install_is_a_referral_and_a_demo_is_not(client, session):
    record_came(client, came(session, slug="ref-real")[1])
    record_came(client, came(session, slug="ref-demo", is_demo=True)[1])

    body = client.get("/api/admin/referrals", headers=ADMIN).json()

    assert body["count"] == 1
    assert body["summary"]["owed_cents"] == 4500
    assert body["summary"]["paid_cents"] == 0
    assert body["installs"][0]["payment_status"] == "pending"
    assert body["installs"][0]["referral_fee_display"] == "$45.00"


def test_demo_installs_appear_only_when_asked_for_by_name(client, session):
    record_came(client, came(session, slug="ref-demo2", is_demo=True)[1])

    hidden = client.get("/api/admin/referrals", headers=ADMIN).json()
    shown = client.get("/api/admin/referrals", headers=ADMIN,
                       params={"include_demo": "true"}).json()

    assert hidden["count"] == 0 and hidden["summary"]["owed_cents"] == 0
    assert shown["count"] == 1 and shown["installs"][0]["is_demo"] is True


def test_the_payload_carries_no_driver_contact_detail(client, session):
    shop, lead = came(session, slug="ref-private")
    record_came(client, lead)

    body = client.get("/api/admin/referrals", headers=ADMIN).json()
    text = str(body)

    assert "dana@example.com" not in text
    assert "+16135550142" not in text
    assert "Dana" not in text


# --------------------------------------------------------------------------- saying what arrived
def test_marking_paid_moves_the_money_and_names_the_person(client, session):
    shop, lead = came(session, slug="ref-paid")
    record_came(client, lead)
    install = install_for(session, lead)

    response = client.post(f"/api/admin/installs/{install.id}/payment",
                           json={"status": "paid", "note": "E-transfer matched"},
                           headers=ADMIN)

    assert response.status_code == 200, response.text
    row = session.get(Install, install.id)
    assert row.payment_status == "paid" and row.paid_at is not None
    body = response.json()
    assert body["summary"]["paid_cents"] == 4500
    assert body["summary"]["owed_cents"] == 0
    event = session.query(LeadEvent).filter_by(lead_id=lead.id,
                                               event_type="referral_payment").one()
    assert event.actor == "shared token"  # the bootstrap token's name, recorded not guessed
    assert event.payload["from"] == "pending" and event.payload["to"] == "paid"


def test_the_same_press_twice_writes_one_event(client, session):
    shop, lead = came(session, slug="ref-once")
    record_came(client, lead)
    install = install_for(session, lead)

    client.post(f"/api/admin/installs/{install.id}/payment", json={"status": "paid"}, headers=ADMIN)
    client.post(f"/api/admin/installs/{install.id}/payment", json={"status": "paid"}, headers=ADMIN)

    assert session.query(LeadEvent).filter_by(lead_id=lead.id,
                                              event_type="referral_payment").count() == 1


def test_a_disputed_fee_is_still_owed(client, session):
    shop, lead = came(session, slug="ref-dispute")
    record_came(client, lead)
    install = install_for(session, lead)

    body = client.post(f"/api/admin/installs/{install.id}/payment",
                       json={"status": "disputed", "note": "Shop says the driver was theirs"},
                       headers=ADMIN).json()

    assert body["install"]["payment_status"] == "disputed"
    assert body["summary"]["disputed_cents"] == 4500
    # Disputed is not paid, so it stays in what is owed until it is resolved.
    assert body["summary"]["owed_cents"] == 4500
    assert body["summary"]["paid_cents"] == 0


def test_an_unknown_status_is_refused_and_changes_nothing(client, session):
    shop, lead = came(session, slug="ref-refuse")
    record_came(client, lead)
    install = install_for(session, lead)

    response = client.post(f"/api/admin/installs/{install.id}/payment",
                           json={"status": "forgiven"}, headers=ADMIN)

    assert response.status_code == 422
    assert session.get(Install, install.id).payment_status == "pending"


def test_an_unknown_install_is_a_404(client):
    response = client.post(f"/api/admin/installs/{uuid.uuid4()}/payment",
                           json={"status": "paid"}, headers=ADMIN)
    assert response.status_code == 404


# --------------------------------------------------------------------------- filters
def test_status_and_city_filters_narrow_the_list_and_the_totals(client, session):
    shop, lead = came(session, slug="ref-filter")
    record_came(client, lead)
    install = install_for(session, lead)
    client.post(f"/api/admin/installs/{install.id}/payment", json={"status": "paid"}, headers=ADMIN)

    pending = client.get("/api/admin/referrals", headers=ADMIN,
                         params={"status": "pending"}).json()
    paid = client.get("/api/admin/referrals", headers=ADMIN,
                      params={"status": "paid"}).json()
    elsewhere = client.get("/api/admin/referrals", headers=ADMIN,
                           params={"city": "toronto"}).json()

    assert pending["count"] == 0
    assert paid["count"] == 1 and paid["summary"]["paid_cents"] == 4500
    assert elsewhere["count"] == 0 and elsewhere["summary"]["installs"] == 0


# --------------------------------------------------------------------------- the founding offer
def test_a_founding_partner_pays_nothing_for_its_first_two_completed_installs(client, session):
    shop = make_shop(session, slug="founding-two-free")
    shop.founding_partner = True
    make_offer(session, shop)

    fees = []
    for _ in range(3):
        lead = make_lead(session)
        make_quote(session, lead, shop)
        record_came(client, lead)
        fees.append(install_for(session, lead).referral_fee_cents)

    assert fees == [0, 0, 4500]


def test_a_shop_outside_the_founding_offer_pays_from_its_first_install(client, session):
    shop, lead = came(session, slug="not-founding")
    record_came(client, lead)

    assert install_for(session, lead).referral_fee_cents == 4500


def test_a_demo_install_never_uses_up_the_free_installs(client, session):
    shop = make_shop(session, slug="founding-demo")
    shop.founding_partner = True
    make_offer(session, shop)

    demo = make_lead(session, is_demo=True)
    make_quote(session, demo, shop)
    record_came(client, demo)

    fees = []
    for _ in range(3):
        lead = make_lead(session)
        make_quote(session, lead, shop)
        record_came(client, lead)
        fees.append(install_for(session, lead).referral_fee_cents)

    assert fees == [0, 0, 4500]


def test_the_free_installs_are_counted_per_shop(client, session):
    founding = make_shop(session, slug="founding-one")
    founding.founding_partner = True
    make_offer(session, founding)
    lead = make_lead(session)
    make_quote(session, lead, founding)
    record_came(client, lead)

    other, other_lead = came(session, slug="founding-other")
    record_came(client, other_lead)

    assert install_for(session, lead).referral_fee_cents == 0
    assert install_for(session, other_lead).referral_fee_cents == 4500


def test_an_install_at_a_demo_shop_is_left_out_and_counted(client, session):
    """The rule is the shop, not just the install's own flag.

    The hosted database holds two installs at demo shops flagged real. Left as stored, they must not
    reach a revenue-shaped number, and the desk has to be told how many were left out.
    """
    shop, lead = came(session, slug="ref-demoshop")
    shop.is_demo = True
    session.flush()
    record_came(client, lead)
    install_for(session, lead).is_demo = False
    session.flush()

    body = client.get("/api/admin/referrals", headers=ADMIN).json()

    assert body["count"] == 0
    assert body["summary"]["owed_cents"] == 0
    assert body["summary"]["demo_installs_excluded"] == 1
    # Asked for by name, a demo install still shows, and nothing is claimed to be left out.
    shown = client.get("/api/admin/referrals", headers=ADMIN,
                       params={"include_demo": "true"}).json()
    assert shown["count"] == 1 and shown["summary"]["demo_installs_excluded"] == 0
