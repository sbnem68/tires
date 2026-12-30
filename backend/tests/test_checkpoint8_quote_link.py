"""Checkpoint 8, fifth slice: the driver's own view of a quote, and the driver accepting it.

The product model in `ROADMAP.md` section 1a says the request is the gate and nothing is promised
until a shop confirms. By the time a quote exists, both have happened - so this slice is about the
driver deciding. Two rules matter here:

1. The token in the link is the only credential, and it exposes one quote and nothing else: no other
   shops, no pipeline state, and no contact details from the pipeline.
2. Accepting is the one public write in the flow. It can only move a sent quote to accepted. It never
   books, never notifies a shop and never touches a lead's status.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import appointments  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "225/45R17"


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
def client(session):
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session):
    return session.query(City).filter_by(slug="ottawa").one()


def make_shop(session, name="Bytown Commercial Tires"):
    shop = Shop(city_id=city(session).id, name=name, slug=f"s-{uuid.uuid4().hex[:8]}",
                status="onboarding", email="shop@example.com", phone="+16135550100",
                address="3165 Swansea Crescent", postal_code="K1G 3W5", sells_used_tires=True)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, price=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Toyo",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=price, status="active",
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=7),
    )
    session.add(offer)
    session.flush()
    return offer


def make_confirmed_lead(session, price=56500):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="matched", requested_city_id=city(session).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=offer_rules.normalize_size(SIZE),
        tire_type="all_season", first_name="Dana", phone="+16135550142", email="dana@example.com",
        preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), assigned_shop_id=shop.id,
        routing_reason="operator_review", shop_alert_sent_at=datetime.now(timezone.utc),
        shop_confirmed_at=datetime.now(timezone.utc),
        shop_confirmation={"outcome": "confirmed", "price_all_in_cents": price,
                           "appointment_at": appointments.at().isoformat()},
    )
    session.add(lead)
    session.flush()
    return lead, shop


def make_quote(session, lead, shop, price=56500, status="sent", hours=72, token=None):
    now = datetime.now(timezone.utc)
    quote = Quote(
        lead_id=lead.id, shop_id=shop.id, public_token=token or uuid.uuid4().hex + uuid.uuid4().hex[:8],
        status=status, package_type="set_of_4", tire_count=4, brand="Toyo", condition="new",
        tire_size=SIZE, price_all_in_cents=price,
        appointment_at=now + timedelta(days=3),
        sent_at=now, expires_at=now + timedelta(hours=hours),
        accepted_at=now if status == "accepted" else None,
    )
    session.add(quote)
    session.flush()
    return quote


def view(client, quote):
    return client.get(f"/api/public/quotes/{quote.public_token}")


def accept(client, quote):
    return client.post(f"/api/public/quotes/{quote.public_token}/accept")


# ---------------------------------------------------------------------- what the driver can see

def test_before_the_release_the_link_shows_the_set_the_blind_area_and_no_shop(client, session):
    """The gate, from the driver's side: a set, a price, a shop, a city and an area - and no street.

    The line is drawn at location, not identity (AG-0120). The driver picked this offer from a card
    that already carried the shop's name, so the name comes back; the address, the postal code, the
    phone and the person at the counter do not, because a driver who has the street can walk in
    before the shop is expecting them. Those are absent from the payload, not hidden by the page.
    """
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    response = view(client, quote)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["price_all_in_cents"] == 56500
    assert body["price_display"] == "$565.00"
    assert body["package_label"] == "Set of 4"
    assert body["tire_size"] == SIZE
    assert body["brand"] == "Toyo"
    assert body["released"] is False
    assert body["shop"]["identity_hidden"] is True
    assert body["shop"]["name"].startswith("Verified Partner")
    assert shop.name not in str(body)
    assert body["arrival_reference"] is None
    assert body["city"] == "Ottawa"
    # The first three characters of the postal code: a neighbourhood, not a street.
    assert body["area"] == shop.postal_code.replace(" ", "").upper()[:3]
    for withheld in (shop.address, shop.phone, shop.postal_code, "Moe"):
        assert withheld not in str(body), withheld
    assert body["can_accept"] is True
    assert body["expired"] is False


def test_after_the_release_the_link_names_the_shop_and_the_arrival_reference(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    quote.status = "accepted"  # release follows acceptance
    lead.released_at = datetime.now(timezone.utc)
    lead.arrival_reference = "T4T-ABC234"
    session.flush()
    body = view(client, quote).json()
    assert body["released"] is True
    assert body["shop"]["name"] == shop.name
    assert body["shop"]["address"] == shop.address
    assert body["arrival_reference"] == "T4T-ABC234"


def test_the_link_carries_nothing_about_the_pipeline(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    body = view(client, quote).json()
    flat = str(body)
    # The driver's own contact details are not echoed, and no pipeline field is exposed.
    for leaked in ("dana@example.com", "+16135550142", "assigned_shop_id", "routing_reason",
                   "lead_status", "is_demo", "public_token"):
        assert leaked not in flat, leaked
    assert set(body) == {
        "status", "accepted", "can_accept", "expired", "package_label", "tire_count", "brand",
        "condition", "tire_size", "price_all_in_cents", "price_display", "appointment_at",
        "expires_at", "expires_in_seconds", "accepted_at", "shop", "city", "timezone",
        # The release gate (AG-0116): whether the desk has booked and released, when, the code the
        # driver says at the counter, and the general area that stands in for the shop until then.
        "released", "released_at", "arrival_reference", "area",
        # The shop's pictures of the set the driver is accepting. Public by design, and the only
        # addition since this allow-list was written.
        "photos",
        # What the all-in price covers and who confirmed it (AG-0038). Both are about this one
        # quote and this one shop, so neither leaks the pipeline.
        "inclusions", "checked",
        # The driver's one-tap fresh-check request (AG-0039): its own state, nothing about the pipeline.
        "recheck",
        # How much notice a shop needs, when no time has been named (AG-0044). One default and a
        # sentence about it: no lead, no shop internals, no promise of a slot.
        "earliest_notice",
        # The vehicle the driver described (AG-0168), carried from their own request: their words,
        # no plate, no VIN, and nothing about the pipeline.
        "vehicle",
        # What happened to the email (AG-0116): the masked address and whether a message left, so the
        # page can say it truthfully. Masked because this payload travels to whoever holds the link.
        "email",
    }


def test_a_wrong_or_missing_token_is_a_clean_404(client):
    assert client.get("/api/public/quotes/not-a-real-token").status_code == 404
    assert client.get("/api/public/quotes/%20").status_code == 404


# ------------------------------------------------------------------------------- the acceptance

def test_the_driver_accepting_moves_the_quote_and_is_recorded_as_the_driver(client, session, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "link-test-token")
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    response = accept(client, quote)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["quote"]["accepted"] is True
    assert body["quote"]["can_accept"] is False
    assert body["already_accepted"] is False
    session.refresh(quote)
    assert quote.status == "accepted" and quote.accepted_at is not None

    event = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="quote_accepted").one()
    assert event.actor == "driver"
    assert event.payload["how"] == "driver_link"


def test_accepting_does_not_book_or_change_the_lead_status(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    assert accept(client, quote).status_code == 200
    session.refresh(lead)
    assert lead.status == "matched"
    # The booking is still the operator's step, on the admin route.
    assert client.post(f"/api/admin/leads/{lead.id}/booking", json={}).status_code in (401, 403)


def test_a_second_click_is_not_an_error(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop)
    assert accept(client, quote).status_code == 200
    again = accept(client, quote)
    assert again.status_code == 200
    assert again.json()["already_accepted"] is True
    assert again.json()["quote"]["accepted"] is True


def test_an_expired_quote_cannot_be_accepted_from_the_link(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop, hours=-1)
    response = accept(client, quote)
    assert response.status_code == 409
    assert "expired" in response.json()["detail"]
    session.refresh(quote)
    assert quote.status != "accepted"


def test_a_superseded_quote_cannot_be_accepted_from_the_link(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop, status="superseded")
    response = accept(client, quote)
    assert response.status_code == 409
    assert "no longer the one on offer" in response.json()["detail"]


def test_an_accepted_quote_still_shows_its_price_when_the_link_is_reopened(client, session):
    lead, shop = make_confirmed_lead(session)
    quote = make_quote(session, lead, shop, status="accepted")
    body = view(client, quote).json()
    assert body["accepted"] is True
    assert body["can_accept"] is False
    assert body["price_all_in_cents"] == 56500


def test_the_link_names_the_vehicle_the_driver_described(client, session):
    """The quote is unmistakably about the driver's own car (checkpoint 9 review).

    The vehicle is the driver's own description carried from the request: a year, make and model, no
    plate, no VIN, no lookup. It belongs on the quote because it is how the driver recognises the thing
    being priced.
    """
    lead, shop = make_confirmed_lead(session)
    lead.vehicle_year = 2018
    lead.vehicle_make = "Honda"
    lead.vehicle_model = "Civic"
    quote = make_quote(session, lead, shop)

    body = view(client, quote).json()

    assert body["vehicle"] == "2018 Honda Civic"


def test_a_quote_without_a_vehicle_simply_omits_it(client, session):
    lead, shop = make_confirmed_lead(session)
    lead.vehicle_year = None
    lead.vehicle_make = None
    lead.vehicle_model = None
    quote = make_quote(session, lead, shop)

    body = view(client, quote).json()

    assert body["vehicle"] is None
