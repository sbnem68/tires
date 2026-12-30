"""The decline note is durable now, because silence is the one answer it cannot afford to give.

A decline is the end of a conversation the shop started, and the note that explains it is the only
thing that can make it a later yes. Phase 3 puts it on the same queue the welcome uses, in the
caller's transaction, with a post-commit attempt so the operator still learns what actually happened.
These tests hold the promises: the note survives an outage, declining twice does not send twice, an
old console-`held` note cannot block a real one, and the route tells the desk `queued` instead of
pretending the shop was reached.

"Sent" still means only that the provider accepted the message. Nothing here claims a person read it.
"""
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import email_outbox  # noqa: E402
import emails  # noqa: E402
import notifications  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import EmailMessage, EmailOutbox, ShopApplication  # noqa: E402

ADMIN = {"Authorization": "Bearer decline-outbox-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "decline-outbox-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.delenv("NOTIFY_TRANSPORT", raising=False)
    monkeypatch.delenv("SMTP_HOST", raising=False)
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def clean_outbox():
    notifications.reset_outbox()
    yield
    notifications.reset_outbox()


def make_application(session, email="samira@example.com", notes=None):
    app = ShopApplication(business_name=f"Declined {uuid.uuid4().hex[:6]}",
                          contact_name="Samira", email=email, address="220 Barton St E",
                          city_name="Hamilton", region="ON", status="pending", notes=notes)
    session.add(app)
    session.flush()
    return app


def _ok(transport="console"):
    return {"ok": True, "transport": transport, "error": None}


def _timeout():
    return {"ok": False, "transport": "smtp", "error": "smtp timeout"}


def _decline_count(session):
    return session.scalar(select(func.count(EmailMessage.id)).where(
        EmailMessage.kind == "shop_application_declined"))


def _row_for(session, message_id):
    return session.scalar(select(EmailOutbox).where(
        EmailOutbox.email_message_id == uuid.UUID(str(message_id))))


def test_a_decline_queued_during_an_outage_is_delivered_once_when_the_provider_returns(
        session, monkeypatch):
    app = make_application(session, notes="We could not confirm a tire installer at that address.")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())

    queued = emails.shop_application_declined(session, app)
    # The id callers read still resolves to the message record; the queue handle is separate.
    assert queued["status"] == "queued" and queued["deduped"] is False
    message = session.get(EmailMessage, uuid.UUID(queued["id"]))
    assert message is not None and message.status == "queued"
    # The operator's reason is the whole point of the note, so it travels with the queued row.
    assert "could not confirm a tire installer" in message.body
    row = _row_for(session, queued["id"])
    assert row is not None and row.completed_at is None and row.failed_at is None

    sends = []
    monkeypatch.setattr(notifications, "_send",
                        lambda *a, **k: (sends.append(a), _ok("smtp"))[1])
    outcome = email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    assert outcome["status"] == "sent"
    assert session.get(EmailMessage, message.id).status == "sent"
    assert len(sends) == 1

    # A completed row is never sent again, so the retry did not mail the shop twice.
    assert email_outbox.process_one(session, row.id, now=row.next_attempt_at) is None
    assert len(sends) == 1
    assert _decline_count(session) == 1


def test_declining_the_same_application_twice_does_not_queue_a_second_note(session, monkeypatch):
    app = make_application(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")

    first = emails.shop_application_declined(session, app)
    second = emails.shop_application_declined(session, app)

    # The first delivery is still owed, so a second decline must not create another message.
    assert second["deduped"] is True
    assert second["id"] == first["id"]
    assert _decline_count(session) == 1
    assert session.scalar(select(func.count(EmailOutbox.id)).where(
        EmailOutbox.email_message_id == uuid.UUID(first["id"]))) == 1


def test_a_console_held_note_does_not_block_a_later_real_send(session, monkeypatch):
    app = make_application(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")

    held = emails.shop_application_declined(session, app)
    row = _row_for(session, held["id"])
    assert email_outbox.process_one(session, row.id, now=row.next_attempt_at)["status"] == "held"
    assert session.get(EmailMessage, uuid.UUID(held["id"])).status == "held"

    # Turning on a real transport must not leave the earlier console record as a permanent blocker.
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    real = emails.shop_application_declined(session, app)
    assert real["deduped"] is False and real["status"] == "queued"
    assert real["id"] != held["id"]
    assert _decline_count(session) == 2


def test_the_decline_route_reports_queued_when_the_provider_times_out(client, session, monkeypatch):
    app = make_application(session, notes="Address could not be confirmed.")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())

    response = client.post(f"/api/admin/shop-applications/{app.id}/decline",
                           json={"notes": "Address could not be confirmed."}, headers=ADMIN)
    # A retry is scheduled, so the decline succeeds and the note is queued rather than called lost.
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["application"]["status"] == "declined"
    assert body["declined_email"]["status"] == "queued"
    assert body["declined_email"]["ok"] is False

    message = session.get(EmailMessage, uuid.UUID(body["declined_email"]["message_id"]))
    assert message is not None and message.status == "failed"
    row = _row_for(session, message.id)
    assert row.completed_at is None and row.failed_at is None and row.attempts == 1

    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _ok("smtp"))
    outcome = email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    assert outcome["status"] == "sent"
    assert session.get(EmailMessage, message.id).status == "sent"


def test_a_mail_exception_does_not_undo_the_decline(client, session, monkeypatch):
    app = make_application(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")

    def explode(*a, **k):
        raise RuntimeError("provider client blew up")

    monkeypatch.setattr(email_outbox, "process_one", explode)

    response = client.post(f"/api/admin/shop-applications/{app.id}/decline",
                           json={"notes": "Out of area."}, headers=ADMIN)
    # The decline is the promise; the committed queue row still owns the delivery. Reporting an error
    # here would tell the operator the decline failed when it did not.
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["application"]["status"] == "declined"
    assert body["declined_email"]["status"] == "queued"

    session.expire_all()
    stored = session.get(ShopApplication, app.id)
    assert stored.status == "declined"
    assert session.scalar(select(func.count(EmailOutbox.id)).where(
        EmailOutbox.email_message_id == uuid.UUID(body["declined_email"]["message_id"]))) == 1
