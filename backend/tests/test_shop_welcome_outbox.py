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

import admin_api  # noqa: E402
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
    assert queued["status"] == "queued" and queued["ok"] is False and queued["deduped"] is False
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
    assert body["status"] == "queued" and body["ok"] is False
    assert body["next_attempt_at"] is not None

    message = session.get(EmailMessage, uuid.UUID(body["message_id"]))
    assert message is not None and message.status == "failed"
    row = _row_for(session, body["message_id"])
    assert row.completed_at is None and row.failed_at is None and row.attempts == 1

    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _ok("smtp"))
    outcome = email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    assert outcome["status"] == "sent"
    assert session.get(EmailMessage, message.id).status == "sent"


def test_the_active_key_moves_only_on_an_explicit_real_retry_and_stays_in_outbox_history(
        session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    held = emails.shop_welcome(session, shop)
    held_message = session.get(EmailMessage, uuid.UUID(held["id"]))
    row = _row_for(session, held["id"])
    key = held_message.dedupe_key
    email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    assert held_message.status == "held" and held_message.dedupe_key == key
    # The old outbox row keeps the key, so the history still says which message it belonged to.
    assert row.dedupe_key == key

    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    # Turning on a real transport sends nothing by itself; it only stops the held record blocking.
    assert held_message.dedupe_key == key
    replacement = emails.shop_welcome(session, shop)
    assert replacement["status"] == "queued" and replacement["ok"] is False
    assert held_message.dedupe_key is None and row.dedupe_key == key
    new_message = session.get(EmailMessage, uuid.UUID(replacement["id"]))
    assert new_message.dedupe_key == key

    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _ok("smtp"))
    new_row = _row_for(session, replacement["id"])
    assert email_outbox.process_one(session, new_row.id, now=new_row.next_attempt_at)["status"] == "sent"
    assert emails.shop_welcome(session, shop)["deduped"] is True


def test_a_pending_retry_dedupes_as_queued_not_as_a_terminal_failure(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())
    original = emails.shop_welcome(session, shop)
    row = _row_for(session, original["id"])
    email_outbox.process_one(session, row.id, now=row.next_attempt_at)

    # The message row records the failed attempt; the outbox row still owes a delivery. A second
    # activation must read the queue, not the last attempt.
    retry = emails.shop_welcome(session, shop)
    assert retry["status"] == "queued" and retry["ok"] is False and retry["deduped"] is True
    assert retry["id"] == original["id"] and retry["next_attempt_at"] is not None
    assert _welcome_count(session, shop) == 1


def test_an_exhausted_welcome_reports_failed_not_queued(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _timeout())
    queued = emails.shop_welcome(session, shop)
    row = _row_for(session, queued["id"])
    row.attempts = email_outbox.MAX_ATTEMPTS - 1
    session.commit()

    # The final attempt fails, so nothing will try again. The leftover scheduled time on the row must
    # not be read as a pending retry.
    result = admin_api._deliver_queued_email(session, queued)
    assert result["status"] == "failed" and result["ok"] is False
    assert result["next_attempt_at"] is None
    assert row.failed_at is not None


def test_the_fast_path_reports_a_message_completed_by_a_worker_instead_of_queued(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")
    monkeypatch.setattr(notifications, "_send", lambda *a, **k: _ok("smtp"))
    queued = emails.shop_welcome(session, shop)
    row = _row_for(session, queued["id"])
    email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    session.commit()

    # A worker finished it first; the request should report the real outcome rather than a stale queued.
    result = admin_api._deliver_queued_email(session, queued)
    assert result["status"] == "sent" and result["ok"] is True


def test_a_fast_path_exception_never_claims_the_provider_accepted(session, monkeypatch):
    shop = make_shop(session)
    queued = emails.shop_welcome(session, shop)
    session.commit()

    def broken(*args, **kwargs):
        raise RuntimeError("simulated worker interruption")

    monkeypatch.setattr(email_outbox, "process_one", broken)
    result = admin_api._deliver_queued_email(session, queued)
    assert result["status"] == "queued" and result["ok"] is False
    assert _row_for(session, queued["id"]).failed_at is None


def test_replacing_a_held_message_rolls_back_the_key_and_the_replacement_together(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    held = emails.shop_welcome(session, shop)
    row = _row_for(session, held["id"])
    email_outbox.process_one(session, row.id, now=row.next_attempt_at)
    original = session.get(EmailMessage, uuid.UUID(held["id"]))
    original_key = original.dedupe_key
    monkeypatch.setenv("NOTIFY_TRANSPORT", "smtp")

    nested = session.begin_nested()
    new = emails.shop_welcome(session, shop)
    assert new["deduped"] is False and original.dedupe_key is None
    # If the replacement is rolled back, the old record must keep its key or the same mail could be
    # queued twice later.
    nested.rollback()
    session.refresh(original)
    assert original.dedupe_key == original_key
    assert _welcome_count(session, shop) == 1
