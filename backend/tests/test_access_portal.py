"""The way in: an address we already know, a link that works once, and nothing to remember.

The desk had one key - a shared token pasted six times a day - and no accounts at all. This portal is the
other direction: a person types the address their account is on file with, gets a link, opens it, and is
signed in for the day. A shop types the address its listing is on file with and gets the link it already
has.

Six things these tests hold, because each is easy to lose later:

1. **A stranger learns nothing.** The answer to "send me a link" is byte-for-byte the same whether the
   address is an owner's, an operator's, a shop's, or nobody's.
2. **A link is spent once.** A second open is a refusal, not a second session, and so is an old one.
3. **A session is not a password.** It expires, and revoking the account ends it.
4. **Shops are never issued a new credential behind an email.** A re-send re-sends the link on file.
5. **Nothing is claimed about delivery that is not true.** On a deployment without SMTP the answer says so.
6. **A double tap is not a second email.**
"""
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import access  # noqa: E402
import access_api  # noqa: E402
import adminauth  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import AccessLink, AdminSession, AdminUser, City, EmailMessage, Shop  # noqa: E402

SHARED = "portal-test-shared-token"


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


@pytest.fixture(autouse=True)
def _fresh_counters():
    for counter in (access_api.link_requests, access_api.verify_attempts):
        counter.reset()
    yield
    for counter in (access_api.link_requests, access_api.verify_attempts):
        counter.reset()


@pytest.fixture()
def client(session, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", SHARED)
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.delenv("ADMIN_ALLOW_SHARED_TOKEN", raising=False)
    monkeypatch.delenv("PUBLIC_APP_URL", raising=False)
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app, base_url="https://desk.test")
    finally:
        server.app.dependency_overrides.clear()


def make_owner(session, name="Dana Whitfield", role="owner", email="dana@tires4today.ca"):
    user, _token = adminauth.create(session, name, role, email=email, created_by="test")
    session.flush()
    return user


def make_shop(session, name="Barton Tire", email="counter@bartontire.ca", status="active"):
    city = session.scalar(select(City).order_by(City.name))
    shop = Shop(city_id=city.id, name=name, slug=f"{name.lower().replace(' ', '-')}-{uuid.uuid4().hex[:6]}",
                status=status, is_demo=False, email=email, approved_by="test",
                approved_at=datetime.now(timezone.utc),
                intake_token=uuid.uuid4().hex + uuid.uuid4().hex[:8])
    session.add(shop)
    session.flush()
    return shop


def token_from(body: str, pattern: str = r"/access\?token=([A-Za-z0-9_\-]+)") -> str:
    match = re.search(pattern, body)
    assert match, body
    return match.group(1)


def one_message(session, kind, to=None) -> EmailMessage:
    query = select(EmailMessage).where(EmailMessage.kind == kind).order_by(EmailMessage.created_at)
    if to:
        query = query.where(EmailMessage.to_address == to)
    rows = session.scalars(query).all()
    return rows


def test_state_is_honest_about_what_this_deployment_can_do(client, session):
    state = client.get("/api/access/state").json()
    assert state["transport"] == "console"
    # Console writes to the log, so the portal must not promise an inbox.
    assert state["can_email"] is False
    assert state["accounts"] == 0
    assert state["desk_open"] is False


def test_a_known_and_an_unknown_address_get_the_same_answer(client, session):
    make_owner(session)

    known = client.post("/api/access/admin", json={"email": "Dana@Tires4Today.ca"})
    unknown = client.post("/api/access/admin", json={"email": "nobody@example.com"})
    rubbish = client.post("/api/access/admin", json={"email": "not an address"})

    assert known.status_code == unknown.status_code == rubbish.status_code == 200
    assert known.json() == unknown.json() == rubbish.json()
    # And the sentence is about the deployment, not about the person.
    assert "preview" in known.json()["message"]


def test_a_link_signs_a_person_in_once_and_expires(client, session):
    owner = make_owner(session)
    client.post("/api/access/admin", json={"email": owner.email})
    message = one_message(session, "admin_signin")[-1]
    assert message.to_address == owner.email
    token = token_from(message.body)

    first = client.post("/api/access/verify", json={"token": token})
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["purpose"] == "admin"
    assert body["name"] == owner.name
    assert body["role"] == "owner"
    assert body["redirect"] == "/admin/desk"

    # The session works on every admin route, not just this one.
    me = client.get("/api/admin/me", headers={"Authorization": f"Bearer {body['token']}"})
    assert me.status_code == 200, me.text
    assert me.json()["name"] == owner.name

    # The account's own token was never in the email.
    stored = session.scalar(select(AdminUser).where(AdminUser.id == owner.id))
    assert stored.token_hash not in message.body

    # Spent means spent.
    again = client.post("/api/access/verify", json={"token": token})
    assert again.status_code == 410
    assert "already been used" in again.json()["detail"]


def test_an_unknown_token_is_told_apart_from_a_spent_one(client, session):
    """Both are refusals, but a half-copied link is the common cause and deserves its own sentence."""
    response = client.post("/api/access/verify", json={"token": "never-issued"})
    assert response.status_code == 410
    assert "not valid" in response.json()["detail"]
    assert "already been used" not in response.json()["detail"]


def test_an_expired_link_is_refused(client, session):
    owner = make_owner(session)
    link = AccessLink(purpose="admin", email=owner.email, admin_user_id=owner.id,
                      token_hash=access._hash("expired-token-value"),
                      expires_at=datetime.now(timezone.utc) - timedelta(minutes=1))
    session.add(link)
    session.flush()

    response = client.post("/api/access/verify", json={"token": "expired-token-value"})
    assert response.status_code == 410
    assert "expired" in response.json()["detail"]


def test_a_session_stops_when_the_account_or_the_session_ends(client, session):
    owner = make_owner(session, name="Ade Okoro", role="operator", email="ade@tires4today.ca")
    token, row = adminauth.issue_session(session, owner)
    session.flush()
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/admin/me", headers=headers).status_code == 200

    # Expiry, the ordinary end.
    row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    session.flush()
    assert client.get("/api/admin/me", headers=headers).status_code == 401

    # Revocation, the deliberate end: a new session dies with the account, not just its own row.
    token2, _ = adminauth.issue_session(session, owner)
    session.flush()
    adminauth.revoke(session, owner, adminauth.Who(name="Dana", role="owner"))
    session.flush()
    assert client.get("/api/admin/me", headers={"Authorization": f"Bearer {token2}"}).status_code == 401


def test_a_shop_is_sent_the_link_it_already_has(client, session):
    shop = make_shop(session)
    before = shop.intake_token

    response = client.post("/api/access/shop", json={"email": "Counter@BartonTire.ca"})
    assert response.status_code == 200, response.text
    # On this deployment the sentence is about the mailbox, not the shop: staging writes to the log.
    assert response.json()["message"] == client.post(
        "/api/access/shop", json={"email": "nobody@example.com"}).json()["message"]

    messages = one_message(session, "shop_link")
    assert len(messages) == 1
    body = messages[0].body
    assert f"/shop/{before}" in body
    assert shop.name in body
    # Nothing new was minted, and the row says the shop's page, not a fresh login.
    session.refresh(shop)
    assert shop.intake_token == before
    assert messages[0].audience == "shop"


def test_a_second_tap_does_not_send_a_second_email(client, session):
    owner = make_owner(session)
    client.post("/api/access/admin", json={"email": owner.email})
    client.post("/api/access/admin", json={"email": owner.email})
    assert len(one_message(session, "admin_signin")) == 1
    # One live link, because the first one is still good for twenty minutes.
    assert len(session.scalars(select(AccessLink).where(AccessLink.purpose == "admin")).all()) == 1


def test_link_requests_are_counted_per_connection(client, session):
    make_owner(session)
    codes = [client.post("/api/access/admin", json={"email": "dana@tires4today.ca"}).status_code
             for _ in range(6)]
    assert codes[:5] == [200] * 5
    assert codes[5] == 429


def test_nothing_is_promised_when_there_is_no_mailbox(client, session, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    owner = make_owner(session)

    state = client.get("/api/access/state").json()
    assert state["transport"] == "none" and state["can_email"] is False and state["desk_open"] is True

    response = client.post("/api/access/admin", json={"email": owner.email}).json()
    assert "no mail server" in response["message"]
    # The words are still kept, so the day SMTP is set the link is recoverable from the record.
    row = one_message(session, "admin_signin")[-1]
    assert row.status == "held"
    assert "/access?token=" in row.body


def test_a_revoked_account_cannot_use_its_link(client, session):
    owner = make_owner(session, name="Ade Okoro", role="operator", email="ade@tires4today.ca")
    link = AccessLink(purpose="admin", email=owner.email, admin_user_id=owner.id,
                      token_hash=access._hash("revoked-account-token"),
                      expires_at=datetime.now(timezone.utc) + timedelta(minutes=10))
    session.add(link)
    session.flush()
    adminauth.revoke(session, owner, adminauth.Who(name="Dana", role="owner"))
    session.flush()

    response = client.post("/api/access/verify", json={"token": "revoked-account-token"})
    assert response.status_code == 403
    # The link is spent even though it was refused, so it cannot be retried after an un-revoke.
    session.refresh(link)
    assert link.used_at is not None


def test_a_minted_link_outlives_the_request_that_made_it(monkeypatch):
    """The row a link request writes has to survive the request.

    Every other test here shares one session with the route, so a link that is flushed and never
    committed still reads back inside the test - and the portal looked healthy while production wrote
    nothing at all: `/api/access/state` said `desk_open: true`, the answer said "check the log", and
    `access_links` stayed empty because `get_session` closes without committing.

    So this one does what production does: a route with its own session, and an eye on the table from a
    different connection afterwards.
    """
    from db import SessionLocal, get_session as real_get_session

    monkeypatch.setenv("ADMIN_TOKEN", SHARED)
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.delenv("PUBLIC_APP_URL", raising=False)

    address = f"owner-{uuid.uuid4().hex[:8]}@tires4today.ca"
    setup = SessionLocal()
    try:
        user, _token = adminauth.create(setup, "Portal Persistence", "owner", email=address,
                                       created_by="test")
        setup.commit()
        user_id = user.id
    finally:
        setup.close()

    server.app.dependency_overrides[get_session] = real_get_session
    try:
        client = TestClient(server.app, base_url="https://desk.test")
        assert client.post("/api/access/admin", json={"email": address}).status_code == 200
    finally:
        server.app.dependency_overrides.clear()

    check = SessionLocal()
    try:
        links = check.scalars(select(AccessLink).where(AccessLink.email == address)).all()
        # One row, because the answer promised a link. A rolled-back insert is the failure this catches.
        assert len(links) == 1, "the request answered but wrote no link"
        assert links[0].used_at is None
    finally:
        # Committed rows outlive the test unless they are removed here, and a leftover owner would
        # make `accounts` non-zero for the tests that run after this one.
        for link in check.scalars(select(AccessLink).where(AccessLink.email == address)).all():
            check.delete(link)
        for message in check.scalars(select(EmailMessage).where(EmailMessage.to_address == address)).all():
            check.delete(message)
        user = check.get(AdminUser, user_id)
        if user is not None:
            check.delete(user)
        check.commit()
        check.close()


def test_demo_shop_access_request_stays_non_enumerating_and_logs_skipped_row(client, session, monkeypatch):
    """Decision 2: Shop.is_demo.is_(False) stays unconditional in every environment, but a demo
    shop hitting /access must record a skipped row in email_messages instead of vanishing silently."""
    city = session.scalar(select(City).order_by(City.name))
    demo_shop = Shop(
        city_id=city.id, name="Demo Counter Tire", slug=f"demo-counter-{uuid.uuid4().hex[:6]}",
        status="active", is_demo=True, email="demo-counter@example.test",
        intake_token=uuid.uuid4().hex + uuid.uuid4().hex[:8],
    )
    session.add(demo_shop)
    session.flush()

    for env in ("staging", "production"):
        monkeypatch.setattr(access.settings, "APP_ENV", env)
        resp = client.post("/api/access/shop", json={"email": "Demo-Counter@Example.Test"})
        unknown = client.post("/api/access/shop", json={"email": "nobody@example.test"})
        assert resp.status_code == 200
        assert resp.json() == unknown.json()

    rows = one_message(session, "shop_link", to="demo-counter@example.test")
    assert len(rows) == 1
    assert rows[0].status == "skipped"
    assert rows[0].shop_id == demo_shop.id
    assert "demo shop" in (rows[0].error or "").lower()
    # Never leaks or sends the intake token for a demo shop.
    assert demo_shop.intake_token not in rows[0].body


def test_access_state_recognizes_https_transports_resend_and_postmark(client, session, monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.example")
    for provider in ("resend", "postmark"):
        monkeypatch.setenv("NOTIFY_TRANSPORT", provider)
        st = client.get("/api/access/state").json()
        assert st["transport"] == provider
        assert st["can_email"] is True
        resp = client.post("/api/access/shop", json={"email": "nobody@example.test"}).json()
        assert "page link is on its way" in resp["message"]

