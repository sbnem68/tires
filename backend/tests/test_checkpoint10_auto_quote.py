"""The shop's yes becomes a quote in the driver's inbox in the same minute.

The relay used to stall in the gap between "the shop said yes" and "an operator built the quote":
a warm answer sat in the desk until someone had a free minute. These tests hold the rule that closes
that gap - a recorded confirmation draws its own quote, itemises what "all in" covers, says when it
was checked and who checked it - and the guardrails that make it safe: it never invents a quote from
a no, never sends twice, and never raises away an answer that is already recorded.

The product model (ROADMAP section 1a) still binds the copy: a quote is a price the shop confirmed
for 72 hours, not stock held and not a booking.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import quotes  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "225/45R17"
ADMIN = {"Authorization": "Bearer auto-quote-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "auto-quote-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session):
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, **flags):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=now - timedelta(days=now.weekday()), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=flags.get("includes_disposal", True),
        includes_taxes=flags.get("includes_taxes", True),
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, email="driver@example.com", **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.pop("status", "new"),
        requested_city_id=city(session).id, need_type="buy_4",
        tire_size=SIZE, tire_size_normalized=SIZE,
        tire_type="all_season", urgency="this_week", budget="400_600",
        email=email, first_name="Dana", phone="9055550142",
        preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def asked_lead(session, **kw):
    shop = make_shop(session)
    make_offer(session, shop, **{k: v for k, v in kw.items() if k == "includes_disposal"})
    lead = make_lead(session, **{k: v for k, v in kw.items() if k != "includes_disposal"})
    routing.assign(session, lead)
    routing.send_alert(session, lead)
    session.flush()
    return shop, lead


def answer_as_shop(client, lead, outcome="confirmed", price=52000, note=None):
    body = {"outcome": outcome}
    if price is not None and outcome == "confirmed":
        body["price_all_in_cents"] = price
    if note:
        body["note"] = note
    return client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json=body)


def driver_emails(lead, since=0):
    return [m for m in notifications.OUTBOX[since:] if m["to"] == lead.email]


def quote_rows(session, lead):
    return session.scalars(select(Quote).where(Quote.lead_id == lead.id)).all()


# ------------------------------------------------------------------ the yes draws its own quote

def test_the_shop_tapping_yes_puts_the_price_in_the_driver_inbox(client, session):
    shop, lead = asked_lead(session)
    before = len(notifications.OUTBOX)

    response = answer_as_shop(client, lead)
    assert response.status_code == 200, response.text
    body = response.json()

    rows = quote_rows(session, lead)
    assert len(rows) == 1
    quote = rows[0]
    assert quote.status == "sent" and quote.sent_at is not None
    assert quote.expires_at is not None  # the 72-hour window is attached at the same moment
    assert quote.price_all_in_cents == 52000
    assert quote.shop_id == shop.id

    sent = driver_emails(lead, before)
    assert len(sent) == 1
    assert quote.public_token in sent[0]["body"]
    assert "$520.00" in sent[0]["body"]

    # The shop sees that its answer became something, without learning anything about the driver.
    assert body["driver_notified"] is True and body["price_sent_at"]
    session.refresh(lead)
    assert lead.status == "quoted"


def test_the_quote_itemses_what_all_in_covers_and_says_who_checked(client, session):
    shop, lead = asked_lead(session)
    before = len(notifications.OUTBOX)
    answer_as_shop(client, lead, price=52000)
    quote = quote_rows(session, lead)[0]

    public = client.get(f"/api/public/quotes/{quote.public_token}").json()
    listed = {item["label"]: item["included"] for item in public["inclusions"]}
    assert listed == {
        "The tires": True,
        "Mounting": True,
        "Balancing": True,
        "Taking the old tires away": True,
        "Taxes": True,
    }
    assert public["checked"]["confirmed_by"] == "shop"
    assert public["checked"]["confirmed_at"]

    body = driver_emails(lead, before)[0]["body"]
    assert "What the $520.00 all-in price covers:" in body
    assert "Taxes: yes" in body
    assert "Confirmed by the shop at" in body


def test_a_price_that_leaves_something_out_says_so():
    # The database refuses an active offer that excludes anything, so this shape only arrives from a
    # price taken by phone. The checklist must still show the gap rather than quietly drop it.
    from types import SimpleNamespace

    offer = SimpleNamespace(includes_tires=True, includes_mounting=True, includes_balancing=True,
                            includes_disposal=False, includes_taxes=True)
    listed = {item["label"]: item["included"] for item in quotes.inclusions(offer)}
    assert listed["Taking the old tires away"] is False
    assert len(listed) == 5
    assert quotes.inclusions(None) == []


def test_an_operator_who_types_the_answer_gets_the_same_quote(client, session):
    shop, lead = asked_lead(session)
    response = client.post(f"/api/admin/leads/{lead.id}/availability", headers=ADMIN,
                           json={"outcome": "confirmed", "price_all_in_cents": 51500})
    assert response.status_code == 200, response.text
    assert response.json()["auto_quote"]["quoted"] is True
    assert response.json()["auto_quote"]["sent"] is True

    quote = quote_rows(session, lead)[0]
    public = client.get(f"/api/public/quotes/{quote.public_token}").json()
    assert public["price_all_in_cents"] == 51500
    assert public["checked"]["confirmed_by"] == "operator"


# ----------------------------------------------------------------------------- the guardrails

def test_tapping_yes_twice_does_not_send_a_second_quote(client, session):
    shop, lead = asked_lead(session)
    before = len(notifications.OUTBOX)
    assert answer_as_shop(client, lead).status_code == 200
    assert answer_as_shop(client, lead).status_code == 200  # reload and tap again
    assert len(quote_rows(session, lead)) == 1
    assert len(driver_emails(lead, before)) == 1


def test_a_gone_answer_draws_no_quote(client, session):
    shop, lead = asked_lead(session)
    before = len(notifications.OUTBOX)
    response = answer_as_shop(client, lead, outcome="unavailable", price=None)
    assert response.status_code == 200, response.text
    assert quote_rows(session, lead) == []
    from models import DriverFollowup
    assert driver_emails(lead, before) == []  # not sent before the transaction commits
    task = session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id))
    assert task and task.resolved_at is None
    assert response.json()["driver_notified"] is False


def test_a_different_set_draws_no_quote(client, session):
    shop, lead = asked_lead(session)
    response = answer_as_shop(client, lead, outcome="alternative", price=None,
                              note="Only two of those left, but I have four of another brand.")
    assert response.status_code == 200, response.text
    assert quote_rows(session, lead) == []


def test_a_lead_without_an_email_keeps_its_quote_for_the_operator(client, session):
    shop, lead = asked_lead(session, email=None)
    response = answer_as_shop(client, lead)
    assert response.status_code == 200, response.text

    rows = quote_rows(session, lead)
    assert len(rows) == 1
    assert rows[0].sent_at is None  # drawn, not delivered: nothing was emailed anywhere
    assert response.json()["driver_notified"] is False

    state = client.get(f"/api/admin/leads/{lead.id}/quote", headers=ADMIN).json()
    assert state["current_quote"]["status"] == "draft"
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    assert any(e.event_type == "quote_auto_unsent" for e in events)


def test_the_answer_survives_a_quote_that_cannot_be_drawn(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    routing.assign(session, lead)
    routing.send_alert(session, lead)
    session.flush()
    # A confirmation whose price is wiped afterwards: the record stands, the quote is reported.
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 52000})
    lead.shop_confirmation = {**(lead.shop_confirmation or {}), "price_all_in_cents": None}
    session.flush()

    result = quotes.auto_quote_after_answer(session, lead)
    assert result["quoted"] is False and result["sent"] is False
    assert "price" in (result["reason"] or "").lower()
    session.refresh(lead)
    assert lead.shop_confirmed_at is not None


def test_the_auto_quote_never_leaks_the_driver_into_the_event_trail(client, session):
    shop, lead = asked_lead(session)
    answer_as_shop(client, lead)
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    quote = quote_rows(session, lead)[0]
    for event in events:
        assert quote.public_token not in str(event.payload)
        assert "driver@example.com" not in str(event.payload)
