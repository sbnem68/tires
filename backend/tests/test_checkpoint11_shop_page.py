"""One shop, read as one shop.

The risk in a page like this is not that it renders; it is that a number on it means something other than
what it says. So these tests pin the counts to the rows that make them: an ask is a lead with an ask
timestamp, a price counts once sent and only counts as accepted when the driver accepted it, and a shop's
activity is its own trail and no other shop's. They also pin the two refusals: no token, no page, and a
shop that does not exist is a 404 rather than an empty page that looks like a quiet shop.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, LeadEvent, Quote, Shop  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer shop-page-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "shop-page-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, name=None):
    shop = Shop(city_id=city(session).id, name=name or f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_lead(session, shop=None, status="quoted", asked=True, minutes_open=60):
    created = datetime.now(timezone.utc) - timedelta(minutes=minutes_open)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=status,
        requested_city_id=city(session).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE, tire_type="all_season",
        budget="600_800", urgency="this_week",
        email="driver@example.com", preferred_contact_method="email", consent_given=True,
        consent_text="ok", consent_at=created, created_at=created,
        assigned_shop_id=shop.id if shop else None,
        shop_alert_sent_at=created + timedelta(minutes=5) if (shop and asked) else None,
    )
    session.add(lead)
    session.flush()
    return lead


def make_quote(session, lead, shop, cents=55900, status="sent", accepted=False, minutes_ago=30):
    now = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status=status,
                  package_type="set_of_4", tire_count=4, brand="Michelin", condition="new",
                  tire_size=SIZE, price_all_in_cents=cents, sent_at=now,
                  expires_at=now + timedelta(hours=72), accepted_at=now if accepted else None,
                  is_demo=False)
    session.add(quote)
    session.flush()
    return quote


def event(session, lead, event_type, minutes_ago=10, notes=None):
    session.add(LeadEvent(lead_id=lead.id, event_type=event_type, actor="operator",
                          notes=notes,
                          payload={"shop_id": str(lead.assigned_shop_id)} if lead.assigned_shop_id else {},
                          created_at=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)))
    session.flush()


def test_counts_are_the_rows_that_make_them(client, session):
    shop = make_shop(session)
    asked = make_lead(session, shop)
    make_quote(session, asked, shop, accepted=True, status="accepted")
    make_quote(session, asked, shop, cents=61000)  # sent, never accepted
    make_lead(session, shop, status="booked")
    # An ask that was never sent is not an ask.
    make_lead(session, shop, asked=False)

    body = client.get(f"/api/admin/shops/{shop.id}", headers=ADMIN).json()
    counts = body["history"]["counts"]

    assert counts["asks_sent"] == 2, "two of the three assigned leads were asked, the third never was"
    assert counts["quotes_sent"] == 2
    assert counts["quotes_accepted"] == 1, "sent is not accepted"
    assert counts["bookings"] == 1
    assert counts["open_requests"] == 3


def test_a_lead_that_moved_shop_is_not_another_shops_history(client, session):
    old = make_shop(session)
    new = make_shop(session)
    lead = make_lead(session, old)
    make_quote(session, lead, old)
    session.add(LeadEvent(lead_id=lead.id, event_type="shop_assigned", actor="operator",
                          payload={"shop_id": str(old.id)}))
    session.flush()
    lead.assigned_shop_id = new.id
    session.flush()

    old_body = client.get(f"/api/admin/shops/{old.id}", headers=ADMIN).json()["history"]
    new_body = client.get(f"/api/admin/shops/{new.id}", headers=ADMIN).json()["history"]

    assert old_body["counts"]["asks_sent"] == 0, "the live relationship moved with the lead"
    assert old_body["counts"]["quotes_sent"] == 1, "the price it sent is still its price"
    assert old_body["activity"] == [], "but the trail follows the lead to the shop it stands with now"
    assert new_body["counts"]["asks_sent"] == 1
    assert new_body["recent_quotes"] == [], "and the new shop did not stand behind that price"
    assert [row["type"] for row in new_body["activity"]] == ["shop_assigned"]


def test_the_page_reads_as_a_history_newest_first(client, session):
    shop = make_shop(session, name="Mountain Tire Centre")
    lead = make_lead(session, shop)
    event(session, lead, "shop_alert_sent", minutes_ago=40)
    event(session, lead, "quote_sent", minutes_ago=20, notes="sent after the shop confirmed")

    body = client.get(f"/api/admin/shops/{shop.id}", headers=ADMIN).json()

    assert body["name"] == "Mountain Tire Centre"
    assert body["history"]["counts"]["open_requests"] == 1
    labels = [row["label"] for row in body["history"]["activity"]]
    assert labels == ["Price sent to the driver", "Ask sent"], "newest first"
    assert body["history"]["activity"][0]["notes"] == "sent after the shop confirmed"
    assert body["history"]["activity"][0]["lead_reference"] == str(lead.id)[:8].upper()


def test_the_lead_created_noise_stays_off_a_shops_page(client, session):
    shop = make_shop(session)
    lead = make_lead(session, shop)
    event(session, lead, "lead_created", minutes_ago=90)
    event(session, lead, "shop_alert_sent", minutes_ago=80)

    body = client.get(f"/api/admin/shops/{shop.id}", headers=ADMIN).json()

    assert [row["type"] for row in body["history"]["activity"]] == ["shop_alert_sent"]


def test_installs_count_what_came_in(client, session):
    shop = make_shop(session)
    lead = make_lead(session, shop, status="completed")
    quote = make_quote(session, lead, shop, accepted=True, status="accepted")
    now = datetime.now(timezone.utc)
    session.add(Install(lead_id=lead.id, quote_id=quote.id, shop_id=shop.id, package_type="set_of_4",
                        tire_size=SIZE, install_value_cents=55900, referral_fee_cents=2500,
                        completed_at=now, statement_week_start=now - timedelta(days=now.weekday()),
                        is_demo=False))
    session.flush()

    body = client.get(f"/api/admin/shops/{shop.id}", headers=ADMIN).json()
    assert body["history"]["counts"]["installs"] == 1


def test_a_shop_with_no_history_is_quiet_not_broken(client, session):
    shop = make_shop(session)
    body = client.get(f"/api/admin/shops/{shop.id}", headers=ADMIN).json()
    assert body["history"]["counts"]["open_requests"] == 0
    assert body["history"]["open_leads"] == []
    assert body["history"]["activity"] == []


def test_no_token_no_page(client):
    assert client.get(f"/api/admin/shops/{uuid.uuid4()}").status_code == 401


def test_a_shop_that_does_not_exist_is_a_404(client):
    response = client.get(f"/api/admin/shops/{uuid.uuid4()}", headers=ADMIN)
    assert response.status_code == 404
