"""The clock that drains the queue, and the one credential allowed to start it.

Phase 1 committed booking mail to `email_outbox` but only drained it in the request that booked the
visit. A message left over after that - a provider timeout, a crash between commit and dispatch - waited
for the next booking or a person. These tests hold the fix: a `scheduler` account can start the drain and
read the queue, cannot reach anything else, a drain delivers what is due, a second run sends nothing new,
and a message that exhausts its retries is reported as given up rather than disappearing.
"""
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import email_outbox  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import EmailMessage, EmailOutbox  # noqa: E402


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
    monkeypatch.setenv("ADMIN_TOKEN", "outbox-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def scheduler_auth(session, name="Email outbox drain"):
    _user, token = adminauth.create(session, name, "scheduler", created_by="test")
    session.flush()
    return {"Authorization": f"Bearer {token}"}


def queue_one(session, *, to="ops@example.com", subject="A queued message"):
    result = email_outbox.queue(session, kind="settings_test", to=to, subject=subject,
                                body="The body.", dedupe_key=f"test:{uuid.uuid4().hex}")
    session.flush()
    return result


def test_the_scheduler_can_read_the_queue_and_drain_it(client, session):
    auth = scheduler_auth(session)
    queued = queue_one(session)

    status = client.get("/api/admin/email-outbox/status", headers=auth)
    assert status.status_code == 200
    body = status.json()
    assert body["due"] >= 1 and body["pending"] >= 1

    drained = client.post("/api/admin/email-outbox/drain", headers=auth)
    assert drained.status_code == 200
    result = drained.json()
    assert result["attempted"] >= 1
    assert result["sent"] >= 1
    # The one queue row this test wrote is now on its email_messages row as sent, not failed.
    message = session.get(EmailMessage, queued["message_id"])
    assert message is not None and message.status == "sent"


def test_a_second_drain_sends_nothing_new(client, session):
    auth = scheduler_auth(session)
    queue_one(session)

    first = client.post("/api/admin/email-outbox/drain", headers=auth).json()
    assert first["attempted"] >= 1
    second = client.post("/api/admin/email-outbox/drain", headers=auth).json()
    assert second["attempted"] == 0
    assert second["sent"] == 0


def test_the_status_route_counts_a_message_that_was_given_up_on(client, session):
    auth = scheduler_auth(session)
    session.add(EmailOutbox(kind="settings_test", audience="admin", to_address="gone@example.com",
                            subject="Never landed", body="Body.", failed_at=datetime.now(timezone.utc),
                            attempts=email_outbox.MAX_ATTEMPTS, last_error="smtp timeout"))
    session.flush()

    body = client.get("/api/admin/email-outbox/status", headers=auth).json()
    assert body["gave_up"] >= 1


def test_a_message_that_exhausts_its_retries_is_reported_as_given_up(client, session, monkeypatch):
    auth = scheduler_auth(session)
    queued = queue_one(session)
    row = session.get(EmailOutbox, queued["id"])
    row.attempts = email_outbox.MAX_ATTEMPTS - 1  # one more failure is the last
    session.flush()

    def _refuse(*_args, **_kwargs):
        return {"ok": False, "transport": "smtp", "error": "smtp timeout"}

    monkeypatch.setattr(email_outbox.notifications, "_send", _refuse)

    result = client.post("/api/admin/email-outbox/drain", headers=auth).json()
    assert result["gave_up"] == 1
    assert result["failed"] == 1
    session.refresh(row)
    assert row.failed_at is not None


def test_the_scheduler_is_refused_outside_the_scheduled_runs(client, session):
    auth = scheduler_auth(session)
    # The queue routes are inside its scope.
    assert client.get("/api/admin/email-outbox/status", headers=auth).status_code == 200
    # Everything else is not, and says so in words a person can act on.
    refused = client.get("/api/admin/leads", headers=auth)
    assert refused.status_code == 403
    assert refused.json()["detail"] == "This account can only start scheduled runs."
