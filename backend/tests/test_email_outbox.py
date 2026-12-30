"""The release notification must survive a bad minute at the mail provider.

Booking is the conversion event. Before this slice the driver's directions and the shop's notice left
inside the request, so a provider timeout after the booking committed lost them: the booking stood, and
nothing retried. The queue written here commits with the booking, and the worker owns delivery.

These tests hold the promises the plan makes, and only those. "Sent" means the provider accepted a
message; the suite never claims a person read it, and the at-least-once duplication in a crash after
acceptance is documented rather than tested away.
"""
import sys
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import email_outbox  # noqa: E402
import notifications  # noqa: E402
import quotes as quote_rules  # noqa: E402
from db import engine, SessionLocal  # noqa: E402
from models import (City, EmailMessage, EmailOutbox, Lead, LeadEvent, Quote,  # noqa: E402
                    Shop)

TORONTO = ZoneInfo("America/Toronto")
SIZE = "225/60R17"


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


def _future(days_ahead: int = 4, hour: int = 10) -> datetime:
    day = (datetime.now(TORONTO) + timedelta(days=days_ahead)).date()
    return datetime(day.year, day.month, day.day, hour, tzinfo=TORONTO).astimezone(timezone.utc)


def _booking(session, *, driver_email="driver@example.com", shop_email="shop@example.com"):
    """A lead one step from release: confirmed by the shop, with an accepted quote and a future slot."""
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Outbox {uuid.uuid4().hex[:6]}",
                slug=f"outbox-{uuid.uuid4().hex[:8]}", status="active",
                email=shop_email, address="9 Outbox Ave", phone="9055550100",
                install_capacity_per_day=4, sells_used_tires=True, nudge_opt_in=True)
    session.add(shop)
    session.flush()
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="new", requested_city_id=city.id,
                need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE,
                tire_type="all_season", first_name="Driver", phone="+16135550199",
                email=driver_email, preferred_contact_method="text", consent_given=True,
                consent_text="I agree.", consent_at=datetime.now(timezone.utc),
                assigned_shop_id=shop.id, shop_confirmed_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex,
                  status="accepted", package_type="set_of_4", tire_count=4, brand="Michelin",
                  condition="new", tire_size=SIZE, price_all_in_cents=64000,
                  appointment_at=_future())
    session.add(quote)
    session.flush()
    return lead, quote, shop


def _queued(session, lead=None, *, to="driver@example.com", kind="driver_release"):
    """One committed queue entry, standing in for anything the release path would enqueue."""
    return email_outbox.queue_many(session, [{
        "kind": kind, "to": to, "lead_id": getattr(lead, "id", None),
        "subject": "Where to go", "body": "Turn left at the lights.",
    }])[0]


def _ok(transport="console"):
    return {"ok": True, "transport": transport, "error": None}


def _timeout():
    return {"ok": False, "transport": "smtp", "error": "smtp timeout"}


def test_booking_commits_the_queue_rows_with_the_booking(session):
    lead, quote, shop = _booking(session)
    quote_rules.book(session, lead)
    assert lead.status == "booked"

    rows = session.scalars(select(EmailOutbox).where(EmailOutbox.lead_id == lead.id)).all()
    kinds = sorted(row.kind for row in rows)
    assert kinds == ["driver_release", "shop_booking"]
    # Written in the booking's own transaction, pointing at the one log row the worker will update.
    for row in rows:
        assert row.completed_at is None and row.failed_at is None
        assert row.email_message_id is not None
        message = session.get(EmailMessage, row.email_message_id)
        assert message is not None and message.status == "queued"
        assert message.lead_id == lead.id
    # The response says queued, because that is what has happened so far.
    assert session.scalar(select(func.count(EmailOutbox.id)).where(
        EmailOutbox.lead_id == lead.id, EmailOutbox.kind == "driver_release")) == 1


def test_booking_rollback_leaves_no_queue_row(session):
    lead, quote, shop = _booking(session)
    nested = session.begin_nested()
    quote_rules.book(session, lead)
    assert session.scalar(select(func.count(EmailOutbox.id)).where(
        EmailOutbox.lead_id == lead.id)) == 2
    nested.rollback()

    # A booking that never happened must not leave directions behind for a driver to act on.
    assert session.scalar(select(func.count(EmailOutbox.id)).where(
        EmailOutbox.lead_id == lead.id)) == 0
    assert session.scalar(select(func.count(EmailMessage.id)).where(
        EmailMessage.lead_id == lead.id)) == 0


def test_a_provider_failure_leaves_the_row_queued_and_retried(session, monkeypatch):
    lead, _, _ = _booking(session)
    queued = _queued(session, lead)
    now = datetime.now(timezone.utc)

    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())
    outcome = email_outbox.process_one(session, uuid.UUID(queued["id"]), now=now)
    assert outcome["ok"] is False and outcome["terminal"] is False

    row = session.get(EmailOutbox, uuid.UUID(queued["id"]))
    assert row.completed_at is None and row.failed_at is None
    assert row.attempts == 1
    assert row.next_attempt_at > now
    message = session.get(EmailMessage, row.email_message_id)
    assert message.status == "failed"
    assert "timeout" in (message.error or "")

    # The provider recovers; the retry is due at its own time and lands.
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _ok())
    later = row.next_attempt_at + timedelta(seconds=1)
    outcome = email_outbox.process_one(session, row.id, now=later)
    assert outcome["ok"] is True
    assert row.completed_at is not None
    assert session.get(EmailMessage, row.email_message_id).status == "sent"


def test_five_failures_end_in_a_desk_visible_event(session, monkeypatch):
    lead, _, _ = _booking(session)
    queued = _queued(session, lead)
    now = datetime.now(timezone.utc)
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())

    row = session.get(EmailOutbox, uuid.UUID(queued["id"]))
    for _ in range(email_outbox.MAX_ATTEMPTS):
        email_outbox.process_one(session, row.id, now=now)
        if row.next_attempt_at is not None and row.failed_at is None:
            now = row.next_attempt_at

    assert row.failed_at is not None
    assert row.attempts == email_outbox.MAX_ATTEMPTS
    # Giving up is not a log line: the desk reads lead_events, so the booking carries the failure.
    event = session.scalars(select(LeadEvent).where(
        LeadEvent.lead_id == lead.id, LeadEvent.event_type == "email_not_delivered")).one()
    assert event.payload["kind"] == "driver_release"
    assert event.actor == "email_outbox"


def test_a_completed_row_is_never_sent_again(session, monkeypatch):
    lead, _, _ = _booking(session)
    queued = _queued(session, lead)
    now = datetime.now(timezone.utc)
    calls = []

    def counting_send(*args, **kwargs):
        calls.append(args)
        return _ok()

    monkeypatch.setattr(notifications, "_send", counting_send)
    first = email_outbox.process_one(session, uuid.UUID(queued["id"]), now=now)
    second = email_outbox.process_one(session, uuid.UUID(queued["id"]), now=now)
    assert first["ok"] is True
    assert second is None
    assert len(calls) == 1


@pytest.fixture()
def committed_outbox_row():
    """A real committed row, so two database sessions can genuinely contend for it."""
    maker = SessionLocal()
    made = {}
    try:
        city = maker.query(City).filter_by(slug="hamilton").one()
        shop = Shop(city_id=city.id, name=f"Lock {uuid.uuid4().hex[:6]}",
                    slug=f"lock-{uuid.uuid4().hex[:8]}", status="active",
                    email="lock-shop@example.com", address="1 Lock St",
                    install_capacity_per_day=2, sells_used_tires=True, nudge_opt_in=True)
        maker.add(shop)
        maker.flush()
        lead = Lead(idempotency_key=str(uuid.uuid4()), status="new", requested_city_id=city.id,
                    need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE,
                    tire_type="all_season", first_name="Lock", phone="+16135550111",
                    email="lock-driver@example.com", preferred_contact_method="text",
                    consent_given=True, consent_text="I agree.",
                    consent_at=datetime.now(timezone.utc), assigned_shop_id=shop.id)
        maker.add(lead)
        maker.flush()
        message = EmailMessage(kind="driver_release", audience="driver", shop_id=shop.id,
                               lead_id=lead.id, to_address="lock-driver@example.com",
                               subject="Where to go", body="Directions.", status="queued")
        maker.add(message)
        maker.flush()
        row = EmailOutbox(kind="driver_release", audience="driver",
                          to_address="lock-driver@example.com", subject="Where to go",
                          body="Directions.", lead_id=lead.id, shop_id=shop.id,
                          email_message_id=message.id, payload={},
                          next_attempt_at=datetime.now(timezone.utc) - timedelta(minutes=1))
        maker.add(row)
        maker.commit()
        made = {"outbox_id": row.id, "lead_id": lead.id, "shop_id": shop.id,
                "message_id": message.id}
        yield made
    finally:
        maker.rollback()
        if made:
            maker.query(EmailOutbox).filter(EmailOutbox.id == made["outbox_id"]).delete(
                synchronize_session=False)
            maker.query(EmailMessage).filter(EmailMessage.id == made["message_id"]).delete(
                synchronize_session=False)
            maker.query(LeadEvent).filter(LeadEvent.lead_id == made["lead_id"]).delete(
                synchronize_session=False)
            maker.query(Lead).filter(Lead.id == made["lead_id"]).delete(synchronize_session=False)
            maker.query(Shop).filter(Shop.id == made["shop_id"]).delete(synchronize_session=False)
            maker.commit()
        maker.close()


def test_two_workers_cannot_send_the_same_row(committed_outbox_row, monkeypatch):
    """The row lock, not luck, decides who sends. Worker B must come back empty while A holds it."""
    started = threading.Event()
    release = threading.Event()
    sends = []

    def slow_send(*args, **kwargs):
        sends.append(args)
        started.set()
        assert release.wait(timeout=10)
        return _ok()

    monkeypatch.setattr(notifications, "_send", slow_send)
    outcome_a = {}

    def worker_a():
        session = SessionLocal()
        try:
            outcome_a["value"] = email_outbox.process_one(session, committed_outbox_row["outbox_id"])
            session.commit()
        finally:
            session.close()

    thread = threading.Thread(target=worker_a)
    thread.start()
    try:
        assert started.wait(timeout=10)
        other = SessionLocal()
        try:
            # A is inside the row lock; B sees nothing due and sends nothing.
            assert email_outbox.process_one(other, committed_outbox_row["outbox_id"]) is None
            other.commit()
        finally:
            other.close()
    finally:
        release.set()
        thread.join(timeout=15)

    assert outcome_a["value"]["ok"] is True
    assert len(sends) == 1
