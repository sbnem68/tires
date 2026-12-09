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

    user = session.query(adminauth.AdminUser).filter_by(email="atireok@gmail.com").one()
    adminauth.revoke(session, user, adminauth.Who(name="Owner", role="owner", user_id="someone-else"))
    session.flush()

    assert client.get("/api/admin/me", headers=auth).status_code == 401
