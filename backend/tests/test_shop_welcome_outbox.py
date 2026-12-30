"""The shop welcome is durable now, without giving up the "during the call" promise.

Phase 1 gave booking release a queue. The welcome is the other message a shop is promised on the
phone, so a provider timeout at that moment cannot be allowed to lose it. These tests hold the
promises that matter: the message survives an outage, re-activation does not mail a shop twice, a
console-held record never blocks a real send, and the desk is told "queued" rather than a false
"sent" or a false failure.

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
from models import City, EmailMessage, EmailOutbox, Shop  # noqa: E402

ADMIN = {"Authorization": "Bearer welcome-outbox-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "welcome-outbox-token")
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


def make_shop(session, email="welcome@example.com"):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Welcome {uuid.uuid4().hex[:6]}",
                slug=f"welcome-{uuid.uuid4().hex[:8]}", status="onboarding",
                email=email, install_capacity_per_day=4, sells_used_tires=True)
    session.add(shop)
    session.flush()
    return shop


def _ok(transport="console"):
    return {"ok": True, "transport": transport, "error": None}


def _timeout():
    return {"ok": False, "transport": "smtp", "error": "smtp timeout"}


def _welcome_count(session, shop=None):
    stmt = select(func.count(EmailMessage.id)).where(EmailMessage.kind == "shop_welcome")
    if shop is not None:
        stmt = stmt.where(EmailMessage.shop_id == shop.id)
    return session.scalar(stmt)


def _row_for(session, message_id):
    return session.scalar(select(EmailOutbox).where(
        EmailOutbox.email_message_id == uuid.UUID(str(message_id))))


def test_a_welcome_queued_during_an_outage_is_delivered_once_when_the_provider_returns(
        session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())

    queued = emails.shop_welcome(session, shop)
    # Queued, not sent, and the id callers already read still resolves to the message record.
    assert queued["status"] == "queued" and queued["deduped"] is False
    message = session.get(EmailMessage, uuid.UUID(queued["id"]))
    assert message is not None and message.status == "queued"
    row = _row_for(session, queued["id"])
    assert row is not None and row.completed_at is None and row.failed_at is None

    sends = []
    monkeypatch.setattr(notifications, "_send",
                        lambda *a, **k: (sends.append(a), _ok("smtp"))[1])
    outcome = email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    assert outcome["status"] == "sent"
    assert session.get(EmailMessage, message.id).status == "sent"
    assert len(sends) == 1

    # A completed row is never sent again, so the retry did not double the welcome.
    assert email_outbox.process_one(session, row.id, now=row.next_attempt_at) is None
    assert len(sends) == 1
    assert _welcome_count(session, shop) == 1


def test_reactivating_a_shop_with_a_welcome_still_queued_does_not_queue_a_second(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")

    first = emails.shop_welcome(session, shop)
    second = emails.shop_welcome(session, shop)

    # The first delivery is still owed, so a second activation must not create another message.
    assert second["deduped"] is True
    assert second["id"] == first["id"]
    assert _welcome_count(session, shop) == 1
    assert session.scalar(select(func.count(EmailOutbox.id)).where(
        EmailOutbox.email_message_id == uuid.UUID(first["id"]))) == 1


def test_reactivating_a_shop_after_a_console_send_does_not_mail_twice(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")

    first = emails.shop_welcome(session, shop)
    row = _row_for(session, first["id"])
    assert email_outbox.process_one(session, row.id, now=row.next_attempt_at)["status"] == "sent"

    second = emails.shop_welcome(session, shop)
    assert second["deduped"] is True and second["status"] == "sent"
    assert _welcome_count(session, shop) == 1
    assert len(notifications.OUTBOX) == 1


def test_a_console_held_welcome_does_not_block_a_later_real_send(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")

    held = emails.shop_welcome(session, shop)
    row = _row_for(session, held["id"])
    assert email_outbox.process_one(session, row.id, now=row.next_attempt_at)["status"] == "held"
    assert session.get(EmailMessage, uuid.UUID(held["id"])).status == "held"

    # Turning on a real transport must not leave the earlier console record as a permanent blocker.
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    real = emails.shop_welcome(session, shop)
    assert real["deduped"] is False and real["status"] == "queued"
    assert real["id"] != held["id"]
    assert _welcome_count(session, shop) == 2


def test_the_welcome_route_reports_queued_when_the_provider_times_out(client, session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())

    response = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    # A retry is scheduled, so this is not a failure the operator should act on as if it were lost.
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "queued"

    message = session.get(EmailMessage, uuid.UUID(body["message_id"]))
    assert message is not None and message.status == "failed"
    row = _row_for(session, body["message_id"])
    assert row.completed_at is None and row.failed_at is None and row.attempts == 1

    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _ok("smtp"))
    outcome = email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    assert outcome["status"] == "sent"
    assert session.get(EmailMessage, message.id).status == "sent"
