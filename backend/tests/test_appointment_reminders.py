"""The day-before reminder: one email, its clock, and the two answers that must not move a booking.

Every test here passes its own `now` to the planner instead of reading the wall clock. That is not
tidiness: a reminder's moment depends on the appointment's weekday and on whether the desk is open, so a
test built on "two days from now" would pass on a Tuesday and fail on a Friday. The fixed instants below
are real Toronto dates - 8 June 2026 is a Monday, 10 June a Wednesday - so the Monday rule is exercised
by name rather than by luck.

The rules under test, from the build item: one email per appointment at 10:00 local the day before; a
Monday appointment is reminded on Saturday; an appointment before 10:00 is reminded at 16:00 two days
before; a booking made after its moment gets none; a skip is counted with its reason; and "I need another
time" alerts a person without moving the appointment.
"""
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import reminders  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Quote, Shop  # noqa: E402

SIZE = "225/45R17"
DESK = ZoneInfo("America/Toronto")
SHOP_PHONE = "+16135550100"


def local(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=DESK)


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


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    """Console transport, and an empty outbox per test so one message cannot hide another."""
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.delenv("SMTP_HOST", raising=False)
    notifications.reset_outbox()
    yield notifications.OUTBOX
    notifications.reset_outbox()


def booked(session, appointment_at, email="dana@example.com", accepted_at=None, status="accepted",
           phone="+16135550142"):
    """A lead, a shop and an accepted quote with an appointment - the smallest booking a reminder sees."""
    city = session.query(City).filter_by(slug="ottawa").one()
    shop = Shop(city_id=city.id, name="Bytown Commercial Tires", slug=f"s-{uuid.uuid4().hex[:8]}",
                status="onboarding", email="shop@example.com", phone=SHOP_PHONE,
                address="3165 Swansea Crescent", postal_code="K1G 3W5")
    session.add(shop)
    session.flush()
    now = datetime.now(ZoneInfo("UTC"))
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="quoted", requested_city_id=city.id, need_type="buy_4",
        tire_size=SIZE, tire_size_normalized=offer_rules.normalize_size(SIZE), tire_type="all_season",
        first_name="Dana", email=email, phone=phone, preferred_contact_method="text",
        vehicle_year=2018, vehicle_make="Honda", vehicle_model="Civic",
        consent_given=True, consent_text=notifications.CONSENT_TEXT, consent_at=now,
        assigned_shop_id=shop.id, routing_reason="operator_review",
    )
    session.add(lead)
    session.flush()
    quote = Quote(
        lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex + uuid.uuid4().hex[:8],
        status=status, package_type="set_of_4", tire_count=4, brand="Toyo", condition="new",
        tire_size=SIZE, price_all_in_cents=56500, appointment_at=appointment_at,
        accepted_at=accepted_at, sent_at=now, expires_at=now + timedelta(days=7),
        counter_contact_name="Marc")
    session.add(quote)
    session.flush()
    return lead, shop, quote


def reasons(result):
    return sorted(row["reason"] for row in result["skipped"])


def test_the_reminder_moment_follows_the_desk_clock():
    # An ordinary appointment: 10:00 the day before, in Toronto.
    assert reminders.reminder_moment(local(2026, 6, 10, 14)).astimezone(DESK) == \
        local(2026, 6, 9, 10)
    # Before the desk has been open an hour: 16:00 two days before.
    assert reminders.reminder_moment(local(2026, 6, 10, 9)).astimezone(DESK) == \
        local(2026, 6, 8, 16)
    # A Monday appointment is reminded on Saturday, because the desk is closed on Sunday.
    assert reminders.reminder_moment(local(2026, 6, 8, 14)).astimezone(DESK) == \
        local(2026, 6, 6, 10)


def test_the_reminder_is_sent_once_and_never_twice(outbox, session):
    now = local(2026, 6, 9, 10, 5)          # Tuesday, just after the send time
    _, shop, quote = booked(session, local(2026, 6, 10, 14), accepted_at=local(2026, 6, 5, 9))

    first = reminders.run(session, now, confirm=True)
    assert len(first["sent"]) == 1
    assert len(outbox) == 1
    message = outbox[0]
    assert message["to"] == "dana@example.com"
    assert message["subject"] == "Your tire installation is tomorrow at 2:00 pm"
    assert shop.name in message["body"]
    assert "$565.00" in message["body"]
    # Two taps, both on the driver's own quote page, and no phone number printed.
    assert f"/q/{quote.public_token}?reply=coming" in message["body"]
    assert f"/q/{quote.public_token}?reply=another_time" in message["body"]
    assert SHOP_PHONE not in message["body"]

    # The same hour again, and the hour after: nothing new, because the row already exists.
    second = reminders.run(session, now + timedelta(hours=1), confirm=True)
    assert second["sent"] == []
    assert len(outbox) == 1


def test_a_booking_made_after_its_moment_gets_no_reminder(outbox, session):
    now = local(2026, 6, 9, 10, 5)
    # Booked same-day, after the moment passed: the confirmation has just gone out instead.
    booked(session, local(2026, 6, 10, 14), accepted_at=local(2026, 6, 9, 10, 1))
    result = reminders.plan(session, now)
    assert result["due"] == []
    assert reasons(result) == ["late_booking"]
    assert outbox == []


def test_each_skip_is_counted_with_its_reason(session):
    now = local(2026, 6, 9, 10, 5)
    # No email address: nothing to send to.
    booked(session, local(2026, 6, 10, 14), email=None, accepted_at=local(2026, 6, 5, 9))
    # The appointment already happened.
    booked(session, local(2026, 6, 8, 14), accepted_at=local(2026, 6, 1, 9))
    result = reminders.plan(session, now)
    assert result["due"] == []
    assert reasons(result) == ["no_email", "past"]
    # Every reason carries a sentence a person can read, never a bare code.
    for row in result["skipped"]:
        assert row["reason_text"] == reminders.SKIP_REASONS[row["reason"]]


def test_another_time_does_not_move_the_appointment_and_the_desk_can_see_it(client, session):
    now = local(2026, 6, 9, 10, 5)
    _, _, quote = booked(session, local(2026, 6, 10, 14), accepted_at=local(2026, 6, 5, 9))
    sent = reminders.run(session, now, confirm=True)
    assert len(sent["sent"]) == 1
    booked_at = quote.appointment_at

    answer = client.post(f"/api/public/quotes/{quote.public_token}/reminder-reply",
                        json={"answer": "another_time"})
    assert answer.status_code == 200, answer.text
    assert answer.json()["reply"] == "another_time"

    session.refresh(quote)
    # The appointment is exactly where the shop agreed it. A person arranges the new time.
    assert quote.appointment_at == booked_at

    desk = reminders.tomorrow(session, now)
    assert desk["date"] == "2026-06-10"
    assert [row["state"] for row in desk["appointments"]] == ["another_time"]
    # The desk has a way to call, and the shop's phone is not what it calls.
    assert desk["appointments"][0]["driver_email"] == "dana@example.com"

    changed = client.post(f"/api/public/quotes/{quote.public_token}/reminder-reply",
                         json={"answer": "coming"})
    assert changed.status_code == 200, changed.text
    assert reminders.tomorrow(session, now)["appointments"][0]["state"] == "coming"


def test_an_answer_with_no_reminder_behind_it_is_refused(client, session):
    _, _, quote = booked(session, local(2026, 6, 10, 14), accepted_at=local(2026, 6, 5, 9))
    response = client.post(f"/api/public/quotes/{quote.public_token}/reminder-reply",
                          json={"answer": "coming"})
    assert response.status_code == 400
    assert "no reminder" in response.json()["detail"].lower()
