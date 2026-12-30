"""Checkpoint 7 acceptance: driver lead capture, attribution, notifications, admin lead view.

Runs inside a savepoint that is rolled back, so the preview database keeps no leads.
"""
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import leads  # noqa: E402
import notifications  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

ADMIN_TOKEN = "checkpoint7-test-token"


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
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "operator@example.com")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("ADMIN_TOKEN", ADMIN_TOKEN)
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def demo_offer(session):
    return session.scalar(
        select(ShopOffer).join(Shop).where(Shop.slug == "abc-auto", ShopOffer.package_type == "set_of_4")
    )


def payload(**overrides):
    body = {
        "idempotency_key": str(uuid.uuid4()),
        "city": "ottawa",
        "need": "buy_4",
        "contact": {
            "first_name": "Dana",
            "phone": "(613) 555-0142",
            "email": "dana@example.com",
            "preferred_contact_method": "text",
            "consent": True,
            "notes": "Car is in the shop until Friday.",
        },
        "vehicle": {"year": "2018", "make": "Honda", "model": "Civic", "trim": "LX",
                    "tire_size": "205/55R16", "tire_type": "All-season", "condition": "Worn"},
        "preferences": {"priority": "lowest_price", "budget": "400_600", "urgency": "this_week"},
        "location": {"postal_code": "K1A 0B1", "radius": "25"},
        "attribution": {
            "city": "ottawa", "source": "google", "campaign": "winter-2026", "shop": "abc-auto",
            "package": "set_of_4", "price": "390",
            "utm_source": "google", "utm_medium": "cpc", "utm_campaign": "winter-2026",
            "referrer_url": "https://www.google.com/", "landing_url": "https://tires4today.ca/ottawa?utm_source=google",
        },
    }
    body.update(overrides)
    return body


# ---- phone validation ----

@pytest.mark.parametrize("raw,expected", [
    ("6135550142", "+16135550142"),
    ("613-555-0142", "+16135550142"),
    ("(613) 555-0142", "+16135550142"),
    ("+1 613 555 0142", "+16135550142"),
    ("1-613-555-0142", "+16135550142"),
])
def test_phone_formats_are_normalized(raw, expected):
    assert leads.normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["555-0142", "613555014200", "0135550142", "6130550142", "", "abc"])
def test_invalid_phone_numbers_are_rejected(raw):
    assert leads.normalize_phone(raw) is None


def test_phone_is_rendered_for_operators():
    assert leads.format_phone("+16135550142") == "(613) 555-0142"


# ---- submission ----

def test_submission_creates_one_lead_with_attribution(client, session):
    offer = demo_offer(session)
    body = payload(selected_offer_id=str(offer.id))

    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    data = response.json()
    assert data["duplicate"] is False
    assert data["lead"]["status"] == "new"
    assert len(data["lead"]["reference"]) == 8
    assert data["confirmation"]["first_name"] == "Dana"
    assert "Thanks, Dana. Your Tire Match request has been received." in data["confirmation"]["message"]
    assert "2018 Honda Civic LX, 205/55R16, Ottawa" in data["confirmation"]["message"]

    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    assert lead is not None
    assert lead.phone == "+16135550142"
    assert lead.preferred_contact_method == "text"
    assert lead.consent_given is True
    assert lead.consent_text == "I agree to be contacted about my tire request."
    assert lead.consent_at is not None
    assert lead.tire_size == "205/55R16"
    assert lead.vehicle_make == "Honda"
    assert lead.vehicle_year == 2018
    assert (lead.priority, lead.budget, lead.urgency) == ("lowest_price", "400_600", "this_week")
    assert lead.driver_postal_code == "K1A 0B1"
    assert lead.travel_radius_km == 25
    assert lead.status == "new"
    assert lead.lead_origin == "tires4today"
    assert lead.is_demo is True  # a demo shop's offer was selected
    # Attribution is stored exactly as captured.
    assert lead.attr_city == "ottawa"
    assert lead.attr_source == "google"
    assert lead.attr_campaign == "winter-2026"
    assert lead.utm_source == "google"
    assert lead.utm_medium == "cpc"
    assert lead.utm_campaign == "winter-2026"
    assert lead.referrer_url == "https://www.google.com/"
    assert lead.landing_url.endswith("utm_source=google")
    assert lead.attribution_raw["submitted"]["package"] == "set_of_4"
    # The chosen offer is frozen on the lead so a later price change cannot rewrite history.
    assert lead.selected_offer_id == offer.id
    assert lead.selected_offer_snapshot["price_all_in_cents"] == offer.price_all_in_cents
    assert lead.selected_offer_snapshot["shop_name"] == "ABC Auto"


def test_shop_link_attribution_marks_lead_as_shop_organic_for_zero_fee_tracking(client, session):
    offer = demo_offer(session)
    body = payload(selected_offer_id=str(offer.id))
    body["attribution"] = {
        **body["attribution"],
        "source": "shop_link",
        "shop": "abc-auto",
    }

    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    assert lead.lead_origin == "shop_organic"
    assert lead.shop_link_shop_id == offer.shop_id


def test_consent_is_required(client, session):
    body = payload()
    body["contact"]["consent"] = False
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 422
    fields = [p["field"] for p in response.json()["detail"]["problems"]]
    assert "contact.consent" in fields
    assert session.scalar(select(func.count()).select_from(Lead)) == 0


def test_a_malformed_phone_is_reported_but_a_blank_name_is_not(client):
    """Email-first: a name is a nicety and a phone is optional, so neither is a reason to refuse a
    driver. A phone that is half-typed is still worth flagging, because text and call need it."""
    body = payload()
    body["contact"]["first_name"] = " "
    body["contact"]["phone"] = "12345"
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 422
    fields = {p["field"] for p in response.json()["detail"]["problems"]}
    assert fields == {"contact.phone"}


def test_a_lead_with_email_only_is_accepted(client, session):
    """The conversion path this step exists for: an address, no name, no number."""
    body = payload()
    body["contact"] = {"email": "dana@example.com", "consent": True}
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    lead = session.scalar(select(Lead).where(Lead.email == "dana@example.com"))
    assert lead is not None
    assert lead.first_name is None and lead.phone is None
    assert lead.preferred_contact_method == "email"
    driver_mail = next(m for m in notifications.OUTBOX if m["to"] == "dana@example.com")
    assert "We'll email you shortly" in driver_mail["body"]
    assert response.json()["confirmation"]["contact_method"] == "email"


def test_a_lead_with_no_reachable_channel_is_refused(client):
    body = payload()
    body["contact"] = {"first_name": "Dana", "consent": True}
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 422
    fields = {p["field"] for p in response.json()["detail"]["problems"]}
    assert fields == {"contact.email"}


def test_choosing_text_without_a_number_points_at_the_email_alternative(client):
    body = payload()
    body["contact"] = {"email": "dana@example.com", "preferred_contact_method": "text", "consent": True}
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 422
    fields = {p["field"] for p in response.json()["detail"]["problems"]}
    assert fields == {"contact.phone"}


def test_bad_email_and_unknown_city_are_rejected(client):
    body = payload(city="gatineau")
    body["contact"]["email"] = "not-an-email"
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 422
    fields = {p["field"] for p in response.json()["detail"]["problems"]}
    assert {"city", "contact.email"} <= fields


def test_need_is_required_and_aliases_are_accepted(client, session):
    bad = payload(need="")
    assert client.post("/api/public/leads", json=bad).status_code == 422

    ok = payload(need="buy_4_tires")
    assert client.post("/api/public/leads", json=ok).status_code == 201
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == ok["idempotency_key"]))
    assert lead.need_type == "buy_4"


def test_unknown_offer_reference_is_rejected(client):
    response = client.post("/api/public/leads", json=payload(selected_offer_id=str(uuid.uuid4())))
    assert response.status_code == 422
    assert "selected_offer_id" in {p["field"] for p in response.json()["detail"]["problems"]}


# ---- idempotency ----

def test_resubmitting_the_same_key_never_creates_a_second_lead(client, session):
    body = payload()
    first = client.post("/api/public/leads", json=body)
    second = client.post("/api/public/leads", json=body)
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert second.json()["lead"]["reference"] == first.json()["lead"]["reference"]
    assert session.scalar(select(func.count()).select_from(Lead)) == 1
    # And the confirmation is not sent twice.
    assert len([m for m in notifications.OUTBOX if m["to"] == "operator@example.com"]) == 1


def test_two_different_keys_create_two_leads(client, session):
    assert client.post("/api/public/leads", json=payload()).status_code == 201
    assert client.post("/api/public/leads", json=payload()).status_code == 201
    assert session.scalar(select(func.count()).select_from(Lead)) == 2


# ---- notifications ----

def test_operator_alert_carries_every_required_field(client, session):
    offer = demo_offer(session)
    client.post("/api/public/leads", json=payload(selected_offer_id=str(offer.id)))

    alert = next(m for m in notifications.OUTBOX if m["to"] == "operator@example.com")
    body = alert["body"]
    assert "Dana" in body and "(613) 555-0142" in body
    assert "Ottawa" in body
    assert "2018 Honda Civic LX" in body
    assert "205/55R16" in body
    assert "Buy 4 tires" in body
    assert "400_600" in body and "this_week" in body
    assert "google / cpc / winter-2026" in body
    assert "ABC Auto" in body
    assert "$390.00 all-in" in body
    assert "/admin/leads?lead=" in body
    assert body.startswith("New Tire Match request")


def test_driver_confirmation_is_sent_only_when_an_email_exists(client, session):
    with_email = payload()
    client.post("/api/public/leads", json=with_email)
    driver_messages = [m for m in notifications.OUTBOX if m["to"] == "dana@example.com"]
    assert len(driver_messages) == 1
    assert "We'll text you shortly" in driver_messages[0]["body"]

    notifications.reset_outbox()
    without_email = payload()
    del without_email["contact"]["email"]
    assert client.post("/api/public/leads", json=without_email).status_code == 201
    assert [m for m in notifications.OUTBOX if m["to"] == "dana@example.com"] == []
    assert len([m for m in notifications.OUTBOX if m["to"] == "operator@example.com"]) == 1


def test_lead_events_record_creation_and_delivery(client, session):
    body = payload()
    client.post("/api/public/leads", json=body)
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    kinds = {e.event_type for e in events}
    assert {"lead_created", "driver_confirmation_sent", "operator_alert_sent"} <= kinds


def test_production_without_smtp_does_not_fail_the_request(client, monkeypatch, session):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    body = payload()
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    assert any(e.event_type == "operator_alert_failed" for e in events)


# ---- admin lead view ----

def test_admin_lead_view_requires_the_token(client, session):
    body = payload()
    client.post("/api/public/leads", json=body)

    assert client.get("/api/admin/leads").status_code == 401
    response = client.get("/api/admin/leads", headers={"Authorization": f"Bearer {ADMIN_TOKEN}"})
    assert response.status_code == 200
    data = response.json()
    assert data["count"] == 1
    lead = data["leads"][0]
    assert lead["contact"]["first_name"] == "Dana"
    assert lead["contact"]["phone_display"] == "(613) 555-0142"
    assert lead["city"] == "Ottawa"
    assert lead["need_label"] == "Buy 4 tires"
    assert lead["vehicle"]["summary"] == "2018 Honda Civic LX"
    assert lead["attribution"]["utm_source"] == "google"
    assert lead["status"] == "new"


def test_admin_lead_detail_and_filters(client, session):
    client.post("/api/public/leads", json=payload())
    headers = {"Authorization": f"Bearer {ADMIN_TOKEN}"}
    listed = client.get("/api/admin/leads", headers=headers).json()["leads"][0]

    detail = client.get(f"/api/admin/leads/{listed['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["id"] == listed["id"]

    assert client.get("/api/admin/leads", headers=headers, params={"city": "toronto"}).json()["count"] == 0
    assert client.get("/api/admin/leads", headers=headers, params={"status": "matched"}).json()["count"] == 0
    assert client.get(f"/api/admin/leads/{uuid.uuid4()}", headers=headers).status_code == 404


RECORDING_ROUTES = {"/api/admin/leads/{lead_id}/verify-legacy-offer",
                    "/api/admin/leads/{lead_id}/withdrawn-booking/recover",
                    "/api/admin/leads/{lead_id}/assign", "/api/admin/leads/{lead_id}/ask",
                    "/api/admin/leads/{lead_id}/availability",
                    # Checkpoint 8, fourth slice: the quote drawn from the answer, and the booking
                    # that follows the driver accepting it.
                    "/api/admin/leads/{lead_id}/quote", "/api/admin/leads/{lead_id}/booking",
                    # Checkpoint 10: what happened after the booking - came, or did not come.
                    "/api/admin/leads/{lead_id}/visit",
                    # Desk hygiene: dismiss stale or mismatched open leads with an audit reason.
                    "/api/admin/leads/{lead_id}/close"}


def test_admin_lead_routes_are_read_only_except_the_availability_conversation():
    """Reading a lead never changes it. Checkpoint 8 adds five recording routes and nothing else.

    Each one records what happened with a shop - who was asked, that the ask went out, what the shop
    said, the quote drawn from that answer, and the booking the driver accepted. None of them
    publishes an offer or messages a driver, and the booking route refuses without a confirmation.
    """
    for route in server.app.routes:
        path = getattr(route, "path", "")
        if not path.startswith("/api/admin/leads"):
            continue
        if path in RECORDING_ROUTES:
            # `availability` reads the conversation on GET and records into it on POST.
            assert set(route.methods) <= {"GET", "POST"}, path
            continue
        assert set(route.methods) <= {"GET", "HEAD", "OPTIONS"}, path


def test_subscriber_database_error_does_not_lose_driver_request(client, session, monkeypatch):
    import audience
    from sqlalchemy import text

    def bad_subscriber(db, lead, now=None):
        db.execute(text("SELECT 1 / 0"))

    monkeypatch.setattr(audience, "upsert_from_lead", bad_subscriber)
    body = payload()
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    assert session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"])) is not None


def test_crash_after_lead_commit_leaves_a_recoverable_notification_job(client, session, monkeypatch):
    import lead_notifications
    from models import LeadNotificationJob

    real_notify = leads.notify
    def interrupted(*args, **kwargs):
        raise RuntimeError("simulated process interruption")
    monkeypatch.setattr(leads, "notify", interrupted)
    body = payload()
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    job = session.get(LeadNotificationJob, lead.id)
    assert job is not None and job.completed_at is None
    monkeypatch.setattr(leads, "notify", real_notify)
    from datetime import datetime, timedelta, timezone
    job.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    session.commit()
    assert lead_notifications.process_one(session, lead.id) is True
    session.refresh(job)
    assert job.completed_at is not None
    count = len(notifications.OUTBOX)
    assert lead_notifications.process_one(session, lead.id) is False
    assert len(notifications.OUTBOX) == count


def test_server_filters_sensitive_attribution_urls(client, session):
    body = payload()
    body["attribution"]["landing_url"] = "https://tires4today.ca/shop/sensitive-token"
    body["attribution"]["referrer_url"] = "https://example.com/?utm_source=ad&token=sensitive-token#secret"
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    assert lead.landing_url is None
    assert "sensitive-token" not in str(lead.attribution_raw)
    assert lead.referrer_url == "https://example.com/?utm_source=ad"


def test_retry_failed_operator_alert_does_not_resend_driver_confirmation(client, session, monkeypatch):
    from datetime import datetime, timedelta, timezone
    import lead_notifications
    from models import LeadNotificationJob

    real_send = notifications._send
    def sometimes_fails(to, subject, body, **kwargs):
        if to == "operator@example.com":
            return {"ok": False, "transport": "console", "error": "simulated mail failure"}
        return real_send(to, subject, body, **kwargs)
    monkeypatch.setattr(notifications, "_send", sometimes_fails)
    body = payload()
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    job = session.get(LeadNotificationJob, lead.id)
    assert job.completed_at is None and job.attempts == 1
    assert len([m for m in notifications.OUTBOX if m["to"] == "dana@example.com"]) == 1
    monkeypatch.setattr(notifications, "_send", real_send)
    job.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    session.commit()
    assert lead_notifications.process_one(session, lead.id)
    session.refresh(job)
    assert job.completed_at is not None
    assert len([m for m in notifications.OUTBOX if m["to"] == "dana@example.com"]) == 1
    assert len([m for m in notifications.OUTBOX if m["to"] == "operator@example.com"]) == 1


def test_desk_exposes_failed_notification_for_follow_up(client, session, monkeypatch):
    import desk
    from models import LeadNotificationJob
    def fail_send(to, subject, body, **kwargs):
        return {"ok": False, "transport": "console", "error": "simulated"}
    monkeypatch.setattr(notifications, "_send", fail_send)
    body = payload()
    assert client.post("/api/public/leads", json=body).status_code == 201
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    session.refresh(lead)
    day = desk.today(session, "ottawa", include_demo=True)
    assert any(item["lead_id"] == str(lead.id) for item in day["notification_attention"]["leads"])
    assert session.get(LeadNotificationJob, lead.id).completed_at is None


def test_production_console_keeps_notification_queued_until_real_mail(client, session, monkeypatch):
    from datetime import datetime, timedelta, timezone
    import lead_notifications
    import settings
    from models import LeadNotificationJob

    monkeypatch.setattr(settings, "APP_ENV", "production")
    body = payload()
    response = client.post("/api/public/leads", json=body)
    assert response.status_code == 201, response.text
    lead = session.scalar(select(Lead).where(Lead.idempotency_key == body["idempotency_key"]))
    job = session.get(LeadNotificationJob, lead.id)
    assert job.completed_at is None and job.attempts == 1
    assert not notifications.OUTBOX
    assert "transport" in job.last_error.lower()

    # Retry must not be suppressed by a console-delivered dedupe record.
    monkeypatch.setattr(notifications, "transport_name", lambda: "smtp")
    sent = []
    def fake_send(to, subject, body, **kwargs):
        sent.append(to)
        return {"to": to, "subject": subject, "transport": "smtp", "ok": True, "error": None}
    monkeypatch.setattr(notifications, "_send", fake_send)
    job.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    session.commit()
    assert lead_notifications.process_one(session, lead.id)
    session.refresh(job)
    assert job.completed_at is not None
    assert {"dana@example.com", "operator@example.com"} <= set(sent)
