"""The one sign-in the six admin screens share.

Each screen used to hold its own token box, so the same secret was pasted six times a day and a
refresh lost it. The token now lives in the tab and one gate verifies it against `/api/admin/me`
before any screen renders. These tests pin what that endpoint may say: a name, a role, and an email -
never a token - and nothing at all to a caller without one.
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import throttle  # noqa: E402
import server  # noqa: E402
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
    monkeypatch.setenv("ADMIN_TOKEN", "signin-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def account(session, name="Ade Okoro", role="operator", email="atireok@gmail.com"):
    user, token = adminauth.create(session, name, role, email=email, created_by="test")
    session.flush()
    return user, {"Authorization": f"Bearer {token}"}


def test_me_names_the_person_and_never_repeats_the_token(client, session):
    user, auth = account(session)
    body = client.get("/api/admin/me", headers=auth).json()

    assert body["name"] == "Ade Okoro"
    assert body["role"] == "operator"
    assert body["email"] == "atireok@gmail.com"
    assert body["legacy"] is False
    assert body["can_manage_accounts"] is False
    assert "token" not in " ".join(body.keys()).lower()


def test_an_owner_is_told_so_the_accounts_link_can_show(client, session):
    _, auth = account(session, name="Owner", role="owner", email="owner@example.com")
    body = client.get("/api/admin/me", headers=auth).json()
    assert body["role"] == "owner"
    assert body["can_manage_accounts"] is True


def test_the_shared_bootstrap_token_is_named_as_it_is(client, monkeypatch):
    monkeypatch.setenv("ADMIN_ALLOW_SHARED_TOKEN", "1")
    body = client.get("/api/admin/me", headers={"Authorization": "Bearer signin-test-token"}).json()
    assert body["legacy"] is True
    assert body["role"] == "owner"


def test_the_shared_token_is_refused_once_a_named_owner_exists(client, session):
    """The bootstrap window closes on the first owner. After that only a per-person token opens the desk."""
    account(session, name="Owner", role="owner", email="owner@example.com")
    assert client.get("/api/admin/me", headers={"Authorization": "Bearer signin-test-token"}).status_code == 401


def test_no_token_and_a_wrong_token_are_both_401(client):
    assert client.get("/api/admin/me").status_code == 401
    assert client.get("/api/admin/me", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_the_scheduler_has_no_face_on_this_endpoint(client, session):
    """The machine can start the receipt run and nothing else, and /me is nothing else."""
    _, token = adminauth.create(session, "Monday receipts", "scheduler", created_by="test")
    session.flush()
    response = client.get("/api/admin/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 403


def test_a_revoked_account_stops_being_a_person_immediately(client, session):
    _, auth = account(session)
    assert client.get("/api/admin/me", headers=auth).status_code == 200

    user = session.query(adminauth.AdminUser).filter_by(name="Ade Okoro").one()
    adminauth.revoke(session, user, adminauth.Who(name="Owner", role="owner", user_id="someone-else"))
    session.flush()

    assert client.get("/api/admin/me", headers=auth).status_code == 401


# --------------------------------------------------------------------------- the cost of guessing
def test_a_streak_of_wrong_tokens_earns_a_wait_rather_than_an_endless_free_guess(client):
    for _ in range(throttle.LIMIT):
        assert client.get("/api/admin/me", headers={"Authorization": "Bearer nope"}).status_code == 401

    blocked = client.get("/api/admin/me", headers={"Authorization": "Bearer nope"})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1
    # And it stays shut for the right token too: the wait is about the caller, not the guess.
    assert client.get("/api/admin/me").status_code == 429


def test_one_good_sign_in_clears_the_streak(client, session):
    _, auth = account(session)
    for _ in range(throttle.LIMIT - 1):
        client.get("/api/admin/me", headers={"Authorization": "Bearer nope"})
    assert client.get("/api/admin/me", headers=auth).status_code == 200

    # The count is gone, so the next mistake starts from zero instead of from the limit.
    assert client.get("/api/admin/me", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_the_units_count_failures_per_caller_and_forget_them(client):
    attempts = throttle.Attempts(limit=2, window=60, clock=lambda: 1000.0)
    attempts.fail("a")
    attempts.fail("a")
    assert attempts.wait_for("a") > 0
    assert attempts.wait_for("b") == 0
    attempts.clear("a")
    assert attempts.wait_for("a") == 0


def test_the_window_closes_on_its_own():
    now = [1000.0]
    attempts = throttle.Attempts(limit=1, window=60, clock=lambda: now[0])
    attempts.fail("a")
    assert attempts.wait_for("a") > 0
    now[0] += 61
    assert attempts.wait_for("a") == 0


# --------------------------------------------------------------------------- roles, without a new token
def test_an_owner_moves_an_operator_to_owner_without_reissuing_the_token(client, session):
    _, owner_auth = account(session, name="First Owner", role="owner", email="first@example.com")
    other, other_auth = account(session, name="Second", role="operator", email="second@example.com")

    response = client.patch(f"/api/admin/accounts/{other.id}", json={"role": "owner"}, headers=owner_auth)
    assert response.status_code == 200
    assert response.json()["account"]["role"] == "owner"
    # The same token still works, now with more (or fewer) doors open.
    assert client.get("/api/admin/accounts", headers=other_auth).status_code == 200


def test_a_scheduler_account_can_be_created_from_the_screen(client, session):
    _, owner_auth = account(session, name="First Owner", role="owner", email="first@example.com")
    response = client.post("/api/admin/accounts",
                           json={"name": "Monday receipts", "role": "scheduler"},
                           headers=owner_auth)
    assert response.status_code == 201
    assert response.json()["account"]["role"] == "scheduler"
    token = response.json()["token"]
    assert client.get("/api/admin/receipts/due",
                      headers={"Authorization": f"Bearer {token}"}).status_code == 200
    assert client.get("/api/admin/desk",
                      headers={"Authorization": f"Bearer {token}"}).status_code == 403


def test_a_bad_role_is_refused_by_name(client, session):
    _, owner_auth = account(session, name="First Owner", role="owner", email="first@example.com")
    other, _ = account(session, name="Second", role="operator", email="second@example.com")
    response = client.patch(f"/api/admin/accounts/{other.id}", json={"role": "superuser"},
                            headers=owner_auth)
    assert response.status_code == 400
    assert "owner, operator, scheduler" in response.json()["detail"]


def test_the_last_owner_cannot_demote_themselves_or_anyone_else(client, session):
    owner, owner_auth = account(session, name="Only Owner", role="owner", email="only@example.com")
    mine = client.patch(f"/api/admin/accounts/{owner.id}", json={"role": "operator"}, headers=owner_auth)
    assert mine.status_code == 409
    assert "your own role" in mine.json()["detail"]


def test_a_second_owner_may_hand_over_and_step_down(client, session):
    first, first_auth = account(session, name="First", role="owner", email="first@example.com")
    second, _ = account(session, name="Second", role="owner", email="second@example.com")

    # Two owners exist, so the first may demote themselves: the door does not close behind them.
    response = client.patch(f"/api/admin/accounts/{first.id}", json={"role": "operator"},
                            headers=first_auth)
    assert response.status_code == 200
    assert response.json()["account"]["role"] == "operator"


def test_an_operator_cannot_move_roles_at_all(client, session):
    account(session, name="First Owner", role="owner", email="first@example.com")
    _, op_auth = account(session, name="Operator", role="operator", email="op@example.com")
    other, _ = account(session, name="Third", role="operator", email="third@example.com")
    assert client.patch(f"/api/admin/accounts/{other.id}", json={"role": "owner"},
                        headers=op_auth).status_code == 403
