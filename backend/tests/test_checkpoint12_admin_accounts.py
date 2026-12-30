"""Named people behind the desk.

One shared `ADMIN_TOKEN` keeps strangers out and does nothing else: two people hold one secret, revoking
a lost device changes it for both, and every event says "operator". These tests hold what an account has
to be worth: its token works, the token is never stored, revoking it stops it, an operator cannot hand
out access, the shared token steps aside once an owner exists, and the person's name lands on the thing
they recorded.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import offers  # noqa: E402
import quotes as quote_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import AdminUser, City, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
SHARED = "accounts-test-shared-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}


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
    monkeypatch.setenv("ADMIN_TOKEN", SHARED)
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.delenv("ADMIN_ALLOW_SHARED_TOKEN", raising=False)
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def make_account(client, name="Dana", role="owner", as_token=None):
    """Create through whoever has the right to: the shared token during bootstrap, then an owner."""
    headers = ADMIN if as_token is None else bearer(as_token)
    response = client.post("/api/admin/accounts", json={"name": name, "role": role}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["account"], response.json()["token"]


# --------------------------------------------------------------------------- the token works, once

def test_a_new_account_gets_a_token_that_works_and_is_never_stored(client, session):
    account, token = make_account(client)
    assert account["role"] == "owner" and account["token_hint"] == token[-4:]
    assert client.get("/api/admin/leads", headers=bearer(token)).status_code == 200

    row = session.get(AdminUser, uuid.UUID(account["id"]))
    assert row.token_hash != token
    assert row.token_hash == adminauth.hash_token(token)
    assert len(row.token_hash) == 64
    # Nothing anywhere in the row holds the token itself.
    assert token not in {str(value) for value in row.__dict__.values()}


def test_the_token_is_returned_with_a_warning_that_it_cannot_be_shown_again(client):
    response = client.post("/api/admin/accounts", json={"name": "Dana"}, headers=ADMIN)
    body = response.json()
    assert "shown once" in body["once"]
    assert body["account"]["role"] == "operator"


def test_a_revoked_account_stops_working_at_once(client):
    _, owner_token = make_account(client, name="Dana", role="owner")
    account, token = make_account(client, name="Chris", role="operator", as_token=owner_token)
    assert client.get("/api/admin/leads", headers=bearer(token)).status_code == 200
    revoked = client.delete(f"/api/admin/accounts/{account['id']}", headers=bearer(owner_token))
    assert revoked.status_code == 200
    assert revoked.json()["account"]["active"] is False
    assert client.get("/api/admin/leads", headers=bearer(token)).status_code == 401


# --------------------------------------------------------------------------- who may hand out access

def test_an_operator_can_work_the_desk_but_cannot_hand_out_access(client):
    _, owner_token = make_account(client, name="Dana", role="owner")
    _, second = make_account(client, name="Chris", role="operator", as_token=owner_token)

    assert client.get("/api/admin/leads", headers=bearer(second)).status_code == 200
    refused = client.post("/api/admin/accounts", json={"name": "X"}, headers=bearer(second))
    assert refused.status_code == 403
    assert "cannot manage accounts" in refused.json()["detail"]
    assert client.get("/api/admin/accounts", headers=bearer(second)).status_code == 403


def test_you_cannot_revoke_the_account_you_are_using(client):
    account, token = make_account(client)
    response = client.delete(f"/api/admin/accounts/{account['id']}", headers=bearer(token))
    assert response.status_code == 409
    assert "using" in response.json()["detail"]


def test_the_last_owner_cannot_be_revoked(session):
    owner, _ = adminauth.create(session, "Solo", role="owner")
    with pytest.raises(adminauth.AdminAuthError) as refused:
        adminauth.revoke(session, owner, adminauth.Who(name="someone else", role="owner", user_id="x"))
    assert "last owner" in str(refused.value)
    assert owner.revoked_at is None


def test_two_owners_can_revoke_each_other(client):
    first, first_token = make_account(client, name="Dana", role="owner")
    second, second_token = make_account(client, name="Chris", role="owner", as_token=first_token)
    assert client.delete(f"/api/admin/accounts/{first['id']}",
                         headers=bearer(second_token)).status_code == 200
    assert client.get("/api/admin/leads", headers=bearer(first_token)).status_code == 401
    assert client.get("/api/admin/leads", headers=bearer(second_token)).status_code == 200


# --------------------------------------------------------------------------- the shared token steps aside

def test_the_shared_token_stops_working_once_an_owner_exists(client, monkeypatch):
    assert client.get("/api/admin/leads", headers=ADMIN).status_code == 200  # bootstrap window
    _, token = make_account(client)
    assert client.get("/api/admin/leads", headers=ADMIN).status_code == 401  # stepped aside
    assert client.get("/api/admin/leads", headers=bearer(token)).status_code == 200

    monkeypatch.setenv("ADMIN_ALLOW_SHARED_TOKEN", "true")
    assert client.get("/api/admin/leads", headers=ADMIN).status_code == 200  # explicitly kept on


def test_the_accounts_screen_says_whether_the_old_secret_still_works(client):
    _, token = make_account(client)
    _, second = make_account(client, name="Chris", role="operator", as_token=token)
    body = client.get("/api/admin/accounts", headers=bearer(token)).json()
    assert body["you"]["name"] == "Dana"
    assert body["shared_token"] == {"configured": True, "still_works": False}
    assert body["active_owners"] == 1
    assert all("token" not in row or row.get("token") is None for row in body["accounts"])
    assert all("token_hint" in row for row in body["accounts"])


# --------------------------------------------------------------------------- the name lands on the work

def city(session):
    return session.query(City).filter_by(slug="hamilton").one()


def booked_lead(session):
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active", install_capacity_per_day=4,
                email="shop@example.com")
    session.add(shop)
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="booked", requested_city_id=city(session).id,
                need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE,
                tire_type="all_season", first_name="Driver", email="d@example.com",
                preferred_contact_method="email", consent_given=True, consent_text="ok",
                consent_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    lead.assigned_shop_id = shop.id
    now = datetime.now(timezone.utc)
    session.add(Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status="accepted",
                      package_type="set_of_4", tire_count=4, brand="Michelin", condition="new",
                      tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                      expires_at=now + timedelta(hours=72), accepted_at=now,
                      appointment_at=now + timedelta(hours=20)))
    session.flush()
    return lead


def sent_quote_lead(session):
    """A quote waiting on the driver - the state an operator is looking at when they take a call."""
    shop = Shop(city_id=city(session).id, name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active", install_capacity_per_day=4,
                email="shop@example.com")
    session.add(shop)
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="quoted", requested_city_id=city(session).id,
                need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE,
                tire_type="all_season", first_name="Driver", email="d@example.com",
                preferred_contact_method="email", consent_given=True, consent_text="ok",
                consent_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    now = datetime.now(timezone.utc)
    session.add(Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status="sent",
                      package_type="set_of_4", tire_count=4, brand="Michelin", condition="new",
                      tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                      expires_at=now + timedelta(hours=72)))
    session.flush()
    return lead


def test_a_recorded_visit_names_the_person_who_recorded_it(client, session):
    _, token = make_account(client, name="Dana", role="owner")
    lead = booked_lead(session)
    response = client.post(f"/api/admin/leads/{lead.id}/visit", json={"came": True, "early_override": True, "note": "Test: driver arrived early"},
                           headers=bearer(token))
    assert response.status_code == 200, response.text
    event = session.scalars(
        select(LeadEvent).where(LeadEvent.lead_id == lead.id, LeadEvent.event_type == "install_recorded")
    ).one()
    assert event.actor == "Dana"
    assert session.scalars(select(Install).where(Install.lead_id == lead.id)).one()


def test_a_quote_acceptance_names_the_person_too(client, session):
    _, token = make_account(client, name="Chris", role="owner")
    lead = sent_quote_lead(session)
    quote = session.scalars(select(Quote).where(Quote.lead_id == lead.id)).one()
    accepted = client.post(f"/api/admin/quotes/{quote.id}/accept", json={}, headers=bearer(token))
    assert accepted.status_code == 200, accepted.text
    event = session.scalars(
        select(LeadEvent).where(LeadEvent.lead_id == lead.id, LeadEvent.event_type == "quote_accepted")
    ).first()
    assert event.actor == "Chris"


# --------------------------------------------------------------------------- the shape it refuses

def test_an_account_needs_a_name_a_real_role_and_a_real_address(client):
    assert client.post("/api/admin/accounts", json={"name": " "}, headers=ADMIN).status_code == 422
    assert client.post("/api/admin/accounts", json={"name": "Dana", "role": "boss"},
                       headers=ADMIN).status_code == 422
    assert client.post("/api/admin/accounts", json={"name": "Dana", "email": "nope"},
                       headers=ADMIN).status_code == 422


def test_no_token_at_all_is_the_same_refusal_as_a_wrong_one(client):
    assert client.get("/api/admin/leads").status_code == 401
    assert client.get("/api/admin/leads", headers=bearer("wrong")).status_code == 401
