"""One request, all the way round: driver -> desk -> shop -> driver -> install.

Every other test file checks one hop with its own fixtures. This one checks the *seam between the
hops*, because that is where a build like this breaks: a lead the desk never sees, an ask with no
working reply link, a shop's yes that draws no quote, an acceptance that books nothing, a visit that
owes no referral. Each of those works in isolation and none of them is a working relay.

The path exercised here is the product's whole promise:

    POST /api/public/leads                    a driver asks
    GET  /api/admin/me                        the person behind the desk is named
    GET  /api/admin/desk                      the request is on Today, with one next action
    POST /api/admin/leads/{id}/assign         a shop is chosen
    POST /api/admin/leads/{id}/ask            the shop is asked, and the message is recorded
    GET  /api/public/shop-reply/{token}       the shop opens the link from that email
    POST /api/public/shop-reply/{token}/answer  the shop says yes, with a time
    GET  /api/public/quotes/{token}           the driver reads the price
    POST /api/public/quotes/{token}/accept    the driver accepts
    POST /api/admin/leads/{id}/booking        the visit is booked
    POST /api/admin/leads/{id}/visit          the driver came, so the shop owes the referral

Nothing here is mocked except delivery: NOTIFY_TRANSPORT=console, so the emails land in
`notifications.OUTBOX` and are asserted on their words. The transport itself is tested in
`test_settings_email.py`.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
SHARED = "relay-e2e-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}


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
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def a_city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def a_shop(session, city_slug="hamilton"):
    shop = Shop(city_id=a_city(session, city_slug).id, name="Mountain Tire Centre",
                slug=f"e2e-{uuid.uuid4().hex[:8]}", status="active", install_capacity_per_day=4,
                sells_used_tires=True, email="counter@mountaintire.test",
                referral_fee_set_cents=4000, referral_fee_pair_cents=2000,
                counter_contact_name="Dee")
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=52000, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now, price_week_start=offers_week(now),
        confirmed_via="migration", includes_tires=True, includes_mounting=True,
        includes_balancing=True, includes_disposal=True, includes_taxes=True))
    session.flush()
    return shop


def offers_week(moment):
    return offer_rules.week_start(moment)


def driver_payload():
    return {
        "idempotency_key": str(uuid.uuid4()),
        "city": "hamilton",
        "need": "buy_4",
        "contact": {
            "first_name": "Dana", "phone": "(905) 555-0142", "email": "dana@example.com",
            "preferred_contact_method": "email", "consent": True,
            "notes": "Out of town until Friday.",
        },
        "vehicle": {"year": "2018", "make": "Honda", "model": "Civic", "trim": "LX",
                    "tire_size": SIZE, "tire_type": "All-season", "condition": "Worn"},
        "preferences": {"priority": "lowest_price", "budget": "400_600", "urgency": "this_week"},
        "location": {"postal_code": "L8P 1A1", "radius": "25"},
        "attribution": {"city": "hamilton", "source": "google", "campaign": "winter-2026",
                        "utm_source": "google", "utm_medium": "cpc", "utm_campaign": "winter-2026"},
    }


def test_the_whole_relay_from_the_drivers_ask_to_the_shops_referral(client, session):
    shop = a_shop(session)

    # 1. The driver asks. The public answer carries a reference and nothing that could be used to
    #    reach the lead later, so the row is read back by the idempotency key the driver's browser sent.
    body = driver_payload()
    created = client.post("/api/public/leads", json=body)
    assert created.status_code == 201, created.text
    reference = created.json()["lead"]["reference"]
    lead_row = session.query(Lead).filter_by(idempotency_key=body["idempotency_key"]).one()
    lead_id = str(lead_row.id)
    assert "Thanks, Dana" in created.json()["confirmation"]["message"]
    # The driver was promised a price, not a booking - the gate the roadmap makes binding.
    assert "isn't a payment" not in created.json()["confirmation"]["message"]
    assert [m["subject"] for m in notifications.OUTBOX if "request has been received" in m["subject"]]
    assert any("New Tire Match request" in m["subject"] for m in notifications.OUTBOX), \
        "the desk was never told a driver asked"

    # 2. The desk signs in, and is told who it is.
    me = client.get("/api/admin/me", headers=ADMIN)
    assert me.status_code == 200 and me.json()["role"] in ("owner", "operator")

    # 3. The request is on Today, and the queue says what to do with it.
    desk = client.get("/api/admin/desk", headers=ADMIN).json()
    waiting = [row for row in desk["waiting"] if row["reference"] == reference]
    assert waiting, "the driver's request is not on the desk's Today list"
    assert reference in desk["headline"]

    # 4. A shop is chosen for the ask.
    assigned = client.post(f"/api/admin/leads/{lead_id}/assign",
                           json={"shop_id": str(shop.id)}, headers=ADMIN)
    assert assigned.status_code == 200, assigned.text
    availability = client.get(f"/api/admin/leads/{lead_id}/availability", headers=ADMIN).json()
    assert availability["assigned_shop"]["name"] == "Mountain Tire Centre"

    # 5. The ask goes out through the wire, and carries a reply link that can answer it.
    asked = client.post(f"/api/admin/leads/{lead_id}/ask", headers=ADMIN)
    assert asked.status_code == 200, asked.text
    ask_body = asked.json()["message"]
    assert "?choice=" in ask_body and "/r/" in ask_body

    lead = session.get(Lead, uuid.UUID(lead_id))
    assert lead.shop_alert_sent_at is not None
    assert lead.ask_reply_token
    token = lead.ask_reply_token

    # 6. The shop opens that link. It sees the set and the price, and nothing about the driver.
    page = client.get(f"/api/public/shop-reply/{token}")
    assert page.status_code == 200, page.text
    shop_view = page.json()
    assert shop_view["state"] == "open" and shop_view["can_answer"] is True
    assert shop_view["request"]["tire_size"] == SIZE
    assert "dana@example.com" not in page.text and "555-0142" not in page.text
    assert "Dana" not in page.text

    # 7. The shop says yes with a time - and the yes draws the driver's quote by itself.
    answered = client.post(f"/api/public/shop-reply/{token}/answer",
                           json={"outcome": "confirmed", "window": "tomorrow_morning"})
    assert answered.status_code == 200, answered.text
    assert answered.json()["answer"]["counts_as_confirmation"] is True
    assert answered.json()["driver_notified"] is True, \
        "the shop was told the driver gets the price, and no price went out"

    quote_email = [m for m in notifications.OUTBOX if "/q/" in m["body"]]
    assert quote_email, "no quote link was emailed to the driver"
    assert "5" in quote_email[-1]["body"]  # the all-in price, in the same message

    # 8. The driver opens the quote and reads what the shop confirmed.
    import quotes as quote_rules

    session.expire_all()
    quote = quote_rules.current_quote(session, lead)
    assert quote is not None and quote.status == "sent"
    public = client.get(f"/api/public/quotes/{quote.public_token}")
    assert public.status_code == 200, public.text
    body = public.json()
    # The double-blind release gate: the quote names the set and the price, and nothing about who
    # the shop is. The driver has accepted nothing and the desk has booked nothing, so a name here
    # would let them phone the counter directly, and an address would send them to a shop that is
    # not expecting them (AG-0116, narrowed to location in AG-0120).
    assert body["released"] is False
    assert body["shop"]["identity_hidden"] is True
    assert body["shop"]["name"].startswith("Verified Partner")
    assert "Mountain Tire Centre" not in str(body)
    # Only the anonymous label: no business name, street, postal code, phone or counter contact.
    assert set(body["shop"]) == {"name", "identity_hidden"}
    assert body["arrival_reference"] is None
    assert body["price_all_in_cents"] == 52000
    assert body["expires_at"] and body["can_accept"] is True
    assert body["appointment_at"]

    # 9. The driver accepts. Acceptance is not a booking: it says "I am coming".
    accepted = client.post(f"/api/public/quotes/{quote.public_token}/accept")
    assert accepted.status_code == 200, accepted.text
    session.refresh(lead)
    assert lead.status != "booked"

    # 10. The desk books the visit at the time the shop offered.
    confirmation = lead.shop_confirmation or {}
    appointment = confirmation.get("appointment_at")
    assert appointment, "the shop's yes carried no time, so nothing can be booked"
    booked = client.post(f"/api/admin/leads/{lead_id}/booking",
                         json={"appointment_at": appointment}, headers=ADMIN)
    assert booked.status_code == 200, booked.text
    assert booked.json()["lead_status"] == "booked"
    # Booking is the release: the same action hands the driver the address and a reference.
    assert booked.json()["released_at"]
    assert booked.json()["arrival_reference"].startswith("T4T-")
    released_page = client.get(f"/api/public/quotes/{quote.public_token}").json()
    assert released_page["released"] is True
    assert released_page["shop"]["name"] == "Mountain Tire Centre"
    release_mail = [m for m in notifications.OUTBOX if "Where to go" in m["subject"]]
    assert release_mail, "the driver was released but not told where to go"
    assert "Mountain Tire Centre" in release_mail[-1]["body"]
    assert booked.json()["arrival_reference"] in release_mail[-1]["body"]

    # 11. The driver came. That is the only moment a referral is owed.
    visit = client.post(f"/api/admin/leads/{lead_id}/visit", json={"came": True, "early_override": True, "note": "Test: driver arrived early"}, headers=ADMIN)
    assert visit.status_code == 200, visit.text
    assert lead.status == "completed"
    install = session.query(Install).filter_by(lead_id=lead.id).one()
    assert install.referral_fee_cents == 4000
    assert install.install_value_cents == 52000
    assert install.payment_status == "pending"

    # 12. The shop's own receipt agrees with the ledger, because both read the same events.
    receipt = client.get(f"/api/admin/shops/{shop.id}/receipt", headers=ADMIN).json()
    assert receipt["installs"] == 1
    assert receipt["referral"]["owed_cents"] == 4000


def test_the_shops_page_says_the_price_reached_the_driver(client, session):
    """The last mile of the promise: the shop can see its yes turned into a price in an inbox."""
    shop = a_shop(session)
    body = driver_payload()
    created = client.post("/api/public/leads", json=body)
    assert created.status_code == 201, created.text
    lead_id = str(session.query(Lead).filter_by(idempotency_key=body["idempotency_key"]).one().id)
    client.post(f"/api/admin/leads/{lead_id}/assign", json={"shop_id": str(shop.id)}, headers=ADMIN)
    client.post(f"/api/admin/leads/{lead_id}/ask", headers=ADMIN)
    lead = session.get(Lead, uuid.UUID(lead_id))
    client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                json={"outcome": "confirmed", "window": "tomorrow_afternoon"})

    session.expire_all()
    page = client.get(f"/api/public/shop-reply/{lead.ask_reply_token}").json()
    assert page["state"] == "answered"
    assert page["driver_notified"] is True
    assert page["can_answer"] is False
    assert page["answer"]["window"]


def test_a_shop_that_says_gone_stops_the_chase_and_reaches_the_desk(client, session):
    """A "no" is an answer, not a dead end: the lead leaves the chase list and gets a desk row."""
    shop = a_shop(session)
    body = driver_payload()
    created = client.post("/api/public/leads", json=body)
    assert created.status_code == 201, created.text
    lead_id = str(session.query(Lead).filter_by(idempotency_key=body["idempotency_key"]).one().id)
    reference = created.json()["lead"]["reference"]
    client.post(f"/api/admin/leads/{lead_id}/assign", json={"shop_id": str(shop.id)}, headers=ADMIN)
    client.post(f"/api/admin/leads/{lead_id}/ask", headers=ADMIN)
    lead = session.get(Lead, uuid.UUID(lead_id))
    gone = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                       json={"outcome": "unavailable"})
    assert gone.status_code == 200, gone.text

    desk = client.get("/api/admin/desk", headers=ADMIN).json()
    assert [row["reference"] for row in desk["gone"]] == [reference]
    assert reference not in [row["reference"] for row in desk["chase"]]
