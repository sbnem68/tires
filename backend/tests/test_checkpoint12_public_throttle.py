"""Checkpoint 12: the ceiling on public submissions.

The two public POSTs are the only unauthenticated writes, and every one of them becomes a row somebody
phones. Idempotency already stops a refresh from sending a request twice; it does nothing about a
script with a fresh key each time. This counts submissions per connection and asks the caller to wait
once there have been too many.

The tests are about the refusals and about the two counters staying out of each other's way: a burst on
one form must not close the other, and neither may ever lock the desk out.
"""
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import server  # noqa: E402
import throttle  # noqa: E402
from db import engine, get_session  # noqa: E402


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
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def lead_body():
    return {
        "idempotency_key": str(uuid.uuid4()),
        "city": "ottawa",
        "need": "buy_4",
        "contact": {
            "first_name": "Dana", "phone": "(613) 555-0142", "email": "dana@example.com",
            "preferred_contact_method": "text", "consent": True,
        },
        "vehicle": {"year": "2018", "make": "Honda", "model": "Civic", "tire_size": "205/55R16"},
        "preferences": {"priority": "lowest_price", "budget": "400_600", "urgency": "this_week"},
        "attribution": {"city": "ottawa", "source": "google", "landing_url": "https://tires4today.ca/ottawa"},
    }


def interest_body():
    return {"city": "hamilton", "first_name": "Dana", "email": f"dana-{uuid.uuid4().hex[:6]}@example.com",
            "consent": True, "locale": "en-CA",
            "attribution": {"utm_source": "google", "landing_url": "https://t4t.example/hamilton"}}


def test_the_first_submissions_are_still_answered_normally(client):
    for _ in range(throttle.PUBLIC_LIMIT):
        assert client.post("/api/public/interest", json=interest_body()).status_code == 201


def test_the_next_one_asks_the_caller_to_wait(client):
    for _ in range(throttle.PUBLIC_LIMIT):
        client.post("/api/public/interest", json=interest_body())
    response = client.post("/api/public/interest", json=interest_body())
    assert response.status_code == 429
    assert int(response.headers["Retry-After"]) > 0
    assert "call us" in response.json()["detail"]


def test_the_two_forms_have_separate_budgets(client):
    """Interest for cities we do not serve must never block a driver trying to buy tires."""
    for _ in range(throttle.PUBLIC_LIMIT):
        client.post("/api/public/interest", json=interest_body())
    assert client.post("/api/public/interest", json=interest_body()).status_code == 429
    assert client.post("/api/public/leads", json=lead_body()).status_code == 201


def test_a_busy_form_cannot_lock_the_desk_out(client, monkeypatch):
    """The two counters are separate: filling one leaves sign-in untouched."""
    monkeypatch.setenv("ADMIN_TOKEN", "public-throttle-test-token")
    for _ in range(throttle.PUBLIC_LIMIT + 1):
        client.post("/api/public/interest", json=interest_body())
    assert throttle.attempts.wait_for("testclient") == 0.0
    assert client.get("/api/admin/metrics", headers={"Authorization": "Bearer nope"}).status_code == 401
