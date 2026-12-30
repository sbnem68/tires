"""An address that said stop is honoured before outreach leaves, and only for outreach.

The guarantee is narrow on purpose: a pitch, a nudge, a shop request, or a rack-drop note is stopped,
while the directions and receipts that belong to a booking the person made still arrive. These tests
also prove the record is auditable: who asked, where the request came from, and who released it.
"""
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import emails  # noqa: E402
import notifications  # noqa: E402
import outreach  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import EmailMessage, OutreachSuppression  # noqa: E402

ADMIN = {"Authorization": "Bearer suppression-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "suppression-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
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


def suppress(session, email="shop@example.com", **kw):
    values = {"reason": "stop_reply", "source": "shop_reply", "actor": "desk@tires4today.test"}
    values.update(kw)
    return outreach.suppress(session, email, **values)


@pytest.mark.parametrize("kind", ["shop_request", "shop_nudge", "driver_rack_drop", "prospect_pitch"])
def test_every_outreach_sender_stops_at_a_suppressed_address(session, kind):
    suppress(session, "Shop@Example.com ")

    result = emails.send(session, kind, subject="A local driver", body="One photo?",
                         to="shop@example.com")

    assert result["status"] == "suppressed"
    assert result["ok"] is False
    assert notifications.OUTBOX == []
    row = session.scalars(select(EmailMessage).where(EmailMessage.id == uuid.UUID(result["id"]))).one()
    assert row.status == "suppressed"
    assert row.error == "address is on the do-not-contact list"


def test_transactional_mail_still_reaches_a_suppressed_address(session):
    suppress(session)
    # A shop that opted out of outreach still needs the link it asked for.
    result = emails.send(session, "shop_welcome", subject="Your page", body="Here it is",
                         to="shop@example.com")

    assert result["status"] == "sent"
    assert len(notifications.OUTBOX) == 1
    assert notifications.OUTBOX[0]["to"] == "shop@example.com"


def test_suppression_is_idempotent_and_keeps_the_first_source(session):
    first = suppress(session, note="said stop on the phone")
    second = suppress(session, source="admin", note="entered again")

    assert first["already_suppressed"] is False
    assert second["already_suppressed"] is True
    assert second["id"] == first["id"]
    assert second["source"] == "shop_reply"
    assert session.query(OutreachSuppression).count() == 1


def test_release_restores_outreach_and_keeps_the_history(session):
    created = suppress(session)
    released = outreach.release(session, uuid.UUID(created["id"]), actor="owner@tires4today.test",
                                note="address was entered by mistake")

    assert released["active"] is False
    assert released["already_released"] is False
    assert released["released_by"] == "owner@tires4today.test"
    assert session.query(OutreachSuppression).count() == 1

    result = emails.send(session, "prospect_pitch", subject="Hello", body="One photo?",
                         to="shop@example.com")
    assert result["status"] == "sent"


def test_admin_can_record_list_and_release_a_request(client):
    created = client.post("/api/admin/outreach-suppressions", headers=ADMIN, json={
        "email": "Owner@Example.com",
        "reason": "stop_reply",
        "source": "shop_reply",
        "note": "asked us to stop calling and emailing",
    })
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["email"] == "owner@example.com"
    assert body["created_by"]

    listed = client.get("/api/admin/outreach-suppressions", headers=ADMIN)
    assert listed.status_code == 200
    assert [row["email"] for row in listed.json()["suppressions"]] == ["owner@example.com"]

    released = client.post(f"/api/admin/outreach-suppressions/{body['id']}/release",
                           headers=ADMIN, json={"note": "verified with the owner"})
    assert released.status_code == 200, released.text
    assert released.json()["active"] is False

    active = client.get("/api/admin/outreach-suppressions", headers=ADMIN).json()
    assert active["count"] == 0
    history = client.get("/api/admin/outreach-suppressions",
                         headers=ADMIN, params={"include_released": True}).json()
    assert history["count"] == 1


def test_release_needs_a_recorded_reason(session, client):
    created = suppress(session)
    with pytest.raises(outreach.OutreachError):
        outreach.release(session, uuid.UUID(created["id"]), actor="owner@tires4today.test")

    response = client.post(f"/api/admin/outreach-suppressions/{created['id']}/release",
                           headers=ADMIN, json={})
    assert response.status_code == 422


def test_admin_suppression_needs_a_real_address_and_known_reason(client):
    bad_address = client.post("/api/admin/outreach-suppressions", headers=ADMIN,
                              json={"email": "not-an-address"})
    assert bad_address.status_code == 422

    bad_reason = client.post("/api/admin/outreach-suppressions", headers=ADMIN,
                             json={"email": "shop@example.com", "reason": "because"})
    assert bad_reason.status_code == 422
