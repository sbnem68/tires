"""What the listing did for the shop, counted from events rather than estimated.

The shop's half of this deal is unpaid work: four prices kept current and a reply to every request. The
receipt is the other half made checkable. These tests hold the line that matters - the numbers are real,
they are this shop's own, they show zero honestly, and no driver detail leaks into them.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import notifications  # noqa: E402
import offers  # noqa: E402
import receipt  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer receipt-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "receipt-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email=email)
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


def make_lead(session, name="Dana", email="dana@example.com", phone="+16135550142"):
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="matched",
                requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name=name,
                email=email, phone=phone, preferred_contact_method="email", consent_given=True,
                consent_text="ok", consent_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    return lead


def event(session, lead, shop, event_type, minutes_ago=30):
    # Match the current request state as well as the historical event being tested.
    if event_type in ("shop_alert_sent", "shop_asked_by_operator"):
        lead.assigned_shop_id = shop.id
        lead.shop_alert_sent_at = datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)
    elif event_type in ("shop_availability_confirmed", "shop_alternative_offered", "shop_availability_gone") and lead.assigned_shop_id == shop.id:
        lead.shop_confirmation = {"outcome": "confirmed" if event_type == "shop_availability_confirmed" else "alternative"}
        lead.shop_confirmed_at = datetime.now(timezone.utc)
    session.add(LeadEvent(lead_id=lead.id, event_type=event_type, actor="operator",
                          payload={"shop_id": str(shop.id), "shop_name": shop.name},
                          created_at=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)))
    session.flush()


# --------------------------------------------------------------------------- the honest zero

def test_a_shop_with_no_requests_gets_an_honest_zero(client, session):
    shop = make_shop(session, slug="receipt-zero")
    offer = make_offer(session, shop)
    body = client.get(f"/api/admin/shops/{shop.id}/receipt", headers=ADMIN).json()

    assert body["asked"] == 0 and body["answered"] == 0
    assert body["answer_rate_pct"] is None  # not 0%, which would read as a failure
    assert body["summary"].startswith("No driver requests came your way")
    assert body["listed"] == {
        "prices": 1,
        "confirmed_this_week": 1,
        "needs_confirmation": 0,
        "slot_limit": 4,
    }
    assert offer.id is not None


def test_receipt_never_calls_a_lapsed_active_price_current(session):
    """Active is not the same as fresh: a lapsed price is hidden from driver matching."""
    shop = make_shop(session, slug="receipt-lapsed", email="lapsed@example.com")
    offer = make_offer(session, shop)
    offer.confirmed_at = datetime.now(timezone.utc) - timedelta(days=8)
    token = intake.issue_token(session, shop)
    session.flush()

    body = receipt.shop_receipt(session, shop)
    message = receipt.receipt_text(session, shop)["text"]

    assert body["listed"]["prices"] == 1
    assert body["listed"]["confirmed_this_week"] == 0
    assert body["listed"]["needs_confirmation"] == 1
    assert "1 price needs a tap before it can match with drivers again" in body["ask_of_the_shop"]
    assert "Prices confirmed this week: 0 of 1 active" in message
    assert f"/shop/{token}#shop-rack-board" in message


# --------------------------------------------------------------------------- only this shop's work

def test_asked_and_answered_are_counted_for_this_shop_only(client, session):
    shop = make_shop(session, slug="receipt-asked")
    other = make_shop(session, slug="receipt-other")
    make_offer(session, shop)
    first, second, third = make_lead(session), make_lead(session), make_lead(session)

    event(session, first, shop, "shop_alert_sent")
    event(session, first, shop, "shop_availability_confirmed")
    event(session, second, shop, "shop_asked_by_operator")
    event(session, second, shop, "shop_alternative_offered")
    event(session, third, shop, "shop_alert_sent")
    # Belongs to the other shop: never this shop's credit.
    event(session, third, other, "shop_availability_confirmed")

    body = receipt.shop_receipt(session, shop)
    assert body["asked"] == 3
    assert body["answered"] == 2
    assert body["still_open"] == 1
    assert body["answer_rate_pct"] == 67
    assert body["outcomes"] == {"confirmed": 1, "alternative": 1, "gone": 0, "no_answer": 0}
    assert "We sent you 3 requests" in body["summary"]
    assert "1 request still waiting" in body["ask_of_the_shop"]


def test_an_answer_older_than_the_window_is_left_out(client, session):
    shop = make_shop(session, slug="receipt-window")
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent", minutes_ago=9 * 24 * 60)
    event(session, lead, shop, "shop_availability_confirmed", minutes_ago=9 * 24 * 60)
    assert receipt.shop_receipt(session, shop)["asked"] == 0
    assert receipt.shop_receipt(session, shop, days=14)["asked"] == 1


# --------------------------------------------------------------------------- the money end

def test_quotes_booked_installs_and_the_referral_are_counted(client, session):
    shop = make_shop(session, slug="receipt-money")
    make_offer(session, shop)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent")
    event(session, lead, shop, "shop_availability_confirmed")
    event(session, lead, shop, "booking_confirmed")

    now = datetime.now(timezone.utc)
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status="accepted",
                  package_type="set_of_4", tire_count=4, brand="Michelin", condition="new",
                  tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                  expires_at=now + timedelta(hours=72), accepted_at=now)
    session.add(quote)
    session.flush()
    session.add(Install(lead_id=lead.id, quote_id=quote.id, shop_id=shop.id, package_type="set_of_4",
                        tire_size=SIZE, install_value_cents=52000, referral_fee_cents=4500,
                        completed_at=now, statement_week_start=offers.week_start(now),
                        payment_status="pending"))
    session.flush()

    body = receipt.shop_receipt(session, shop)
    assert body["quotes"] == {"written": 1, "accepted": 1, "sent": 1}
    assert body["booked"] == 1
    assert body["installs"] == 1
    assert body["referral"]["owed_cents"] == 4500
    assert "1 install" in body["summary"] and "$45.00" in body["summary"]

    message = receipt.receipt_text(session, shop)
    assert "Referral owed to us: $45.00" in message["text"]
    assert "Appointments booked: 1" in message["text"]


# --------------------------------------------------------------------------- the promise kept

def test_the_receipt_names_no_driver(client, session):
    shop = make_shop(session, slug="receipt-private")
    make_offer(session, shop)
    lead = make_lead(session, name="Dana Whitfield", email="dana@example.com",
                     phone="+16135550142")
    event(session, lead, shop, "shop_alert_sent")
    event(session, lead, shop, "shop_availability_confirmed")

    message = receipt.receipt_text(session, shop)
    for private in ("Dana", "dana@example.com", "+1613", "5550142"):
        assert private not in message["text"]
    assert "Requests sent to you: 1" in message["text"]
    assert "Sam" in message["text"]


def test_the_shop_page_shows_this_weeks_two_numbers(client, session):
    shop = make_shop(session, slug="receipt-page")
    make_offer(session, shop)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent")
    token = intake.issue_token(session, shop)
    session.flush()

    body = client.get(f"/api/shop/{token}").json()
    assert body["week"]["asked"] == 1
    assert body["week"]["answered"] == 0
    assert body["week"]["open"] == 1


# --------------------------------------------------------------------------- sending it

def test_sending_the_receipt_uses_the_configured_transport(client, session, monkeypatch):
    shop = make_shop(session, slug="receipt-send")
    make_offer(session, shop)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent")
    event(session, lead, shop, "shop_availability_confirmed")
    notifications.OUTBOX.clear()

    response = client.post(f"/api/admin/shops/{shop.id}/receipt/send", headers=ADMIN)
    assert response.status_code == 200, response.text
    assert response.json()["transport"] == "console"
    assert len(notifications.OUTBOX) == 1
    assert notifications.OUTBOX[0]["to"] == "shop@example.com"
    assert "1 request" in notifications.OUTBOX[0]["subject"]


def test_a_shop_with_no_email_cannot_be_sent_a_receipt(client, session):
    shop = make_shop(session, slug="receipt-no-email", email=None)
    response = client.post(f"/api/admin/shops/{shop.id}/receipt/send", headers=ADMIN)
    assert response.status_code == 409
    assert "Add an email address" in response.json()["detail"]


def test_the_receipt_routes_need_the_admin_token(client, session):
    shop = make_shop(session, slug="receipt-token")
    assert client.get(f"/api/admin/shops/{shop.id}/receipt").status_code == 401
    assert client.post(f"/api/admin/shops/{shop.id}/receipt/send").status_code == 401


def test_the_receipt_is_read_only(client, session):
    shop = make_shop(session, slug="receipt-readonly")
    make_offer(session, shop)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent")
    before = (len(session.query(LeadEvent).all()), lead.status)
    client.get(f"/api/admin/shops/{shop.id}/receipt", headers=ADMIN)
    session.expire_all()
    assert (len(session.query(LeadEvent).all()), session.get(Lead, lead.id).status) == before


def test_the_receipt_states_the_listing_the_shop_actually_bought(session):
    """Slots are a commercial term. A shop that paid for more should read the number it paid for."""
    shop = make_shop(session, slug="receipt-slots", email="slots@example.com")
    make_offer(session, shop)
    text = receipt.receipt_text(session, shop)["text"]
    assert "Your listing holds 2 pair prices and 2 sets of 4." in text
    shop.offer_slot_limit = 8
    session.flush()
    wider = receipt.receipt_text(session, shop)["text"]
    assert "Your listing holds 4 pair prices and 4 sets of 4." in wider
    assert "more slots" in wider


# --------------------------------------------------------------------------- the Monday run
#
# The receipt is only half a product if remembering to send it is somebody's job. The run is what makes
# it a rhythm, and these tests hold the two things that make a rhythm trustworthy: it never sends the
# same shop twice in a week, and a failed delivery leaves the shop due rather than quietly cancelled.

def _due_ids(body):
    return [item["shop_id"] for item in body["due"]]


def _skip_reason(body, shop):
    return next((s["reason"] for s in body["skipped"] if s["shop_id"] == str(shop.id)), None)


def test_a_new_active_shop_is_due_and_the_plan_sends_nothing(client, session):
    shop = make_shop(session, slug="run-due")
    make_offer(session, shop)
    notifications.OUTBOX.clear()

    body = client.get("/api/admin/receipts/due", headers=ADMIN).json()
    assert str(shop.id) in _due_ids(body)
    mine = next(item for item in body["due"] if item["shop_id"] == str(shop.id))
    assert mine["shop_email"] == "shop@example.com"
    assert mine["last_sent_at"] is None
    assert mine["summary"].startswith("No driver requests")
    assert notifications.OUTBOX == []            # reading the plan never mails anyone
    assert shop.receipt_sent_at is None


def test_the_run_sends_once_and_the_second_run_leaves_the_shop_alone(client, session):
    shop = make_shop(session, slug="run-once")
    make_offer(session, shop)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent")
    event(session, lead, shop, "shop_availability_confirmed")
    notifications.OUTBOX.clear()

    first = client.post("/api/admin/receipts/run?confirm=true", headers=ADMIN).json()
    mine = [item for item in first["sent"] if item["shop_id"] == str(shop.id)]
    assert len(mine) == 1
    assert notifications.OUTBOX[-1]["to"] == "shop@example.com"
    assert "1 request" in notifications.OUTBOX[-1]["subject"]
    session.refresh(shop)
    assert shop.receipt_sent_at is not None

    sent_before = len(notifications.OUTBOX)
    second = client.post("/api/admin/receipts/run?confirm=true", headers=ADMIN).json()
    assert str(shop.id) not in _due_ids(second)
    assert _skip_reason(second, shop) == "already sent this week"
    assert len(notifications.OUTBOX) == sent_before


def test_a_dry_run_reports_the_plan_without_mailing(client, session):
    shop = make_shop(session, slug="run-dry")
    make_offer(session, shop)
    notifications.OUTBOX.clear()
    body = client.post("/api/admin/receipts/run", headers=ADMIN).json()
    assert body["confirmed"] is False
    assert str(shop.id) in _due_ids(body)
    assert notifications.OUTBOX == []


def test_a_shop_without_an_email_is_skipped_with_a_reason_rather_than_silently(client, session):
    shop = make_shop(session, slug="run-no-email", email=None)
    make_offer(session, shop)
    body = client.get("/api/admin/receipts/due", headers=ADMIN).json()
    assert str(shop.id) not in _due_ids(body)
    assert _skip_reason(body, shop) == "no email address"


def test_a_demo_shop_is_never_sent_a_receipt(client, session):
    shop = make_shop(session, slug="run-demo")
    shop.is_demo = True
    session.flush()
    body = client.get("/api/admin/receipts/due", headers=ADMIN).json()
    assert str(shop.id) not in _due_ids(body)
    assert _skip_reason(body, shop) == "demo shop"


def test_a_paused_shop_is_not_due(client, session):
    shop = make_shop(session, slug="run-paused")
    shop.status = "paused"
    session.flush()
    body = client.get("/api/admin/receipts/due", headers=ADMIN).json()
    assert _skip_reason(body, shop) == "status is paused"


def test_a_failed_send_leaves_the_shop_due(client, session, monkeypatch):
    shop = make_shop(session, slug="run-fail")
    make_offer(session, shop)

    def refuse(to_address, subject, body, **_kwargs):
        return {"to": to_address, "subject": subject, "transport": "console", "ok": False,
                "error": "mailbox unavailable"}

    real_send = notifications._send
    monkeypatch.setattr(notifications, "_send", refuse)
    body = client.post("/api/admin/receipts/run?confirm=true", headers=ADMIN).json()
    failed = [item for item in body["failed"] if item["shop_id"] == str(shop.id)]
    assert len(failed) == 1 and failed[0]["error"] == "mailbox unavailable"
    session.refresh(shop)
    assert shop.receipt_sent_at is None

    # Put the transport back by hand: monkeypatch.undo() would also undo the fixture's ADMIN_TOKEN.
    monkeypatch.setattr(notifications, "_send", real_send)
    again = client.get("/api/admin/receipts/due", headers=ADMIN).json()
    assert str(shop.id) in _due_ids(again)      # still owed, so the next run picks it up


def test_the_run_routes_need_the_admin_token(client, session):
    assert client.get("/api/admin/receipts/due").status_code == 401
    assert client.post("/api/admin/receipts/run").status_code == 401


def test_an_unknown_city_is_a_readable_404(client, session):
    response = client.get("/api/admin/receipts/due?city=atlantis", headers=ADMIN)
    assert response.status_code == 404
    assert "not in the directory" in response.json()["detail"]


def test_open_count_includes_requests_older_than_reporting_window(session):
    shop = make_shop(session)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent", minutes_ago=9 * 24 * 60)
    result = receipt.shop_receipt(session, shop)
    assert result["asked"] == 0
    assert result["still_open"] == 1
