"""The mailbox, owned from the desk.

The build shipped an access portal that could not deliver a link, and a desk that could say "the ask
did not send" without any way to fix it from inside the product. These tests hold the fix: an owner
can save a mailbox, the very next message uses it, the password never comes back out, a blank field
returns a setting to the environment rather than to silence, and the test button proves the wire with
the same transport every other message uses.

Every test runs inside a savepoint that is rolled back, so no row survives into the preview database.
The settings cache is reset around each test because it is process-wide by design.
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import email_settings  # noqa: E402
import notifications  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import EmailMessage, EmailSettings  # noqa: E402

SHARED = "settings-test-shared-token"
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
    for name in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_USE_TLS",
                 "RESEND_API_KEY", "POSTMARK_SERVER_TOKEN",
                 "EMAIL_FROM", "EMAIL_REPLY_TO", "OPERATOR_ALERT_EMAIL", "PUBLIC_APP_URL"):
        monkeypatch.delenv(name, raising=False)
    email_settings._cache = {}
    email_settings._loaded_at = 0.0
    email_settings._env_verified_ok = None
    email_settings._env_verified_error = None
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        email_settings._cache = {}
        email_settings._loaded_at = 0.0
        email_settings._env_verified_ok = None
        email_settings._env_verified_error = None
        notifications.reset_outbox()


MAILBOX = {
    "transport": "smtp",
    "smtp_host": "smtp.postmarkapp.com",
    "smtp_port": 587,
    "smtp_user": "tires4today",
    "smtp_password": "s3cret-token",
    "smtp_use_tls": True,
    "email_from": "Tires4Today <desk@tires4today.ca>",
    "email_reply_to": "sam@tires4today.ca",
    "desk_email": "sam@tires4today.ca",
    "public_app_url": "https://t4.up.railway.app/",
}


# --------------------------------------------------------------------------- reading

def test_before_anyone_saves_it_the_page_reports_the_environment_it_is_using(client):
    """An untouched deployment must read honestly: console in staging, every field 'unset', no secret."""
    body = client.get("/api/admin/settings/email", headers=ADMIN).json()
    assert body["transport"] == "console"
    assert body["delivers"] is False
    assert body["has_password"] is False
    assert body["fields"]["smtp_host"] == {"value": "", "saved": None, "source": "unset"}
    # The fixture sets NOTIFY_TRANSPORT=console, so the honest source is the environment; an untouched
    # deployment with no variable at all reports "auto".
    assert body["fields"]["transport"]["source"] == "environment"
    assert body["audience"]["shops_total"] >= 1


def test_the_audience_counts_come_from_the_records_not_from_prose(client):
    """Who hears from the wire is a count of real rows, because a page that claims reach is a page that lies."""
    body = client.get("/api/admin/settings/email", headers=ADMIN).json()
    audience = body["audience"]
    assert audience["shops_total"] >= audience["shops_with_email"]
    assert isinstance(audience["shops_missing_email"], list)


# --------------------------------------------------------------------------- saving

def test_saving_the_mailbox_changes_how_the_next_message_leaves(client, session):
    response = client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["transport"] == "smtp"
    assert body["configured"] is True
    # Saving credentials alone proves intent, not egress: delivers stays False until a real send passes.
    assert body["delivers"] is False
    assert body["has_password"] is True
    assert body["fields"]["smtp_host"]["source"] == "saved"
    assert body["fields"]["public_app_url"]["value"] == "https://t4.up.railway.app"
    assert body["updated_by"] == adminauth.LEGACY_NAME

    # The process-wide answer moved with it: the next ask email picks smtp without a restart.
    assert notifications.transport_name() == "smtp"
    assert notifications.email_from() == "Tires4Today <desk@tires4today.ca>"
    assert notifications.email_reply_to() == "sam@tires4today.ca"
    assert notifications.operator_email() == "sam@tires4today.ca"
    assert notifications.public_app_url() == "https://t4.up.railway.app"

    row = session.get(EmailSettings, 1)
    assert row is not None and row.smtp_port == 587 and row.smtp_use_tls is True


def test_the_password_is_never_returned_and_a_blank_write_keeps_it(client, session):
    client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    # A reload posts the form without the secret, exactly as the page does.
    second = MAILBOX.copy()
    second.pop("smtp_password")
    response = client.put("/api/admin/settings/email", json=second, headers=ADMIN)
    assert response.status_code == 200, response.text
    assert "s3cret-token" not in response.text
    assert response.json()["has_password"] is True
    assert session.get(EmailSettings, 1).smtp_password == "s3cret-token"

    fetched = client.get("/api/admin/settings/email", headers=ADMIN)
    assert "s3cret-token" not in fetched.text


def test_clearing_the_password_takes_a_second_deliberate_act(client, session):
    client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    second = MAILBOX.copy()
    second.update({"smtp_password": "", "clear_password": True})
    assert client.put("/api/admin/settings/email", json=second, headers=ADMIN).json()["has_password"] is False
    assert session.get(EmailSettings, 1).smtp_password is None


def test_clearing_a_field_hands_it_back_to_the_environment(client, monkeypatch):
    monkeypatch.setenv("EMAIL_FROM", "env@tires4today.ca")
    email_settings.refresh()
    client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    assert notifications.email_from() == "Tires4Today <desk@tires4today.ca>"

    second = MAILBOX.copy()
    second["email_from"] = ""
    body = client.put("/api/admin/settings/email", json=second, headers=ADMIN).json()
    assert body["fields"]["email_from"] == {"value": "env@tires4today.ca", "saved": None,
                                           "source": "environment"}


def test_saving_twice_still_leaves_one_row(client, session):
    client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    client.put("/api/admin/settings/email", json={**MAILBOX, "smtp_host": "smtp.mailgun.org"},
               headers=ADMIN)
    rows = session.scalars(select(EmailSettings)).all()
    assert len(rows) == 1 and rows[0].smtp_host == "smtp.mailgun.org"


# --------------------------------------------------------------------------- refusals

def test_a_port_that_cannot_be_one_is_refused_and_the_field_is_named(client):
    response = client.put("/api/admin/settings/email", json={**MAILBOX, "smtp_port": 99999},
                          headers=ADMIN)
    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "smtp_port"
    assert "65535" in response.json()["detail"]["message"]


def test_an_address_that_is_not_one_is_refused_before_it_reaches_the_transport(client):
    response = client.put("/api/admin/settings/email", json={**MAILBOX, "desk_email": "sam at home"},
                          headers=ADMIN)
    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "desk_email"


def test_smtp_without_a_host_is_refused_with_the_way_out(client):
    response = client.put("/api/admin/settings/email",
                          json={**MAILBOX, "smtp_host": ""}, headers=ADMIN)
    assert response.status_code == 422
    assert response.json()["detail"]["field"] == "smtp_host"
    assert "auto" in response.json()["detail"]["message"]


def test_an_operator_cannot_read_or_change_the_mailbox(client):
    created = client.post("/api/admin/accounts", json={"name": "Dana", "role": "operator"},
                          headers=ADMIN).json()
    operator = {"Authorization": f"Bearer {created['token']}"}
    assert client.get("/api/admin/settings/email", headers=operator).status_code == 403
    assert client.put("/api/admin/settings/email", json=MAILBOX,
                      headers=operator).status_code == 403


# --------------------------------------------------------------------------- proving it

def test_the_test_button_sends_through_the_real_path_and_records_it(client, session):
    result = client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"},
                         headers=ADMIN)
    assert result.status_code == 200, result.text
    body = result.json()
    assert body["result"]["ok"] is True
    assert body["result"]["kind"] == "settings_test"
    assert body["settings"]["last_test_ok"] is True

    recorded = session.scalars(
        select(EmailMessage).where(EmailMessage.kind == "settings_test")
    ).all()
    assert len(recorded) == 1
    assert recorded[0].to_address == "sam@tires4today.ca"


def test_a_mailbox_that_cannot_connect_says_so_instead_of_pretending(client):
    client.put("/api/admin/settings/email",
               json={**MAILBOX, "smtp_host": "127.0.0.1", "smtp_port": 1}, headers=ADMIN)
    body = client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"},
                       headers=ADMIN).json()
    assert body["result"]["ok"] is False
    assert body["result"]["error"]
    assert body["settings"]["last_test_ok"] is False
    assert body["settings"]["last_test_error"]


def test_a_test_with_no_address_anywhere_is_refused_with_a_sentence(client):
    response = client.post("/api/admin/settings/email/test", json={}, headers=ADMIN)
    assert response.status_code == 422
    assert "address" in response.json()["detail"]["message"].lower()


# --------------------------------------------------------------------------- choosing a provider
#
# A mailbox is five values that each provider publishes on a help page, and the desk should not have to
# read four of them. The picker is reference data, not a vendor lock-in: `custom` is always there, and
# a preset saves through the same validation as a hand-typed host.

def test_the_picker_is_reference_data_and_always_offers_a_way_to_type_it_yourself(client):
    body = client.get("/api/admin/settings/email/providers", headers=ADMIN).json()
    keys = [entry["key"] for entry in body["providers"]]
    assert "custom" in keys
    assert len(keys) == len(set(keys)), "a duplicated key would shadow a provider in the form"
    for entry in body["providers"]:
        # Every entry the form renders needs all of these, or the picker breaks on that row alone.
        assert {"key", "label", "host", "port", "tls", "user", "user_hint", "note", "docs"} <= set(entry)
        assert isinstance(entry["port"], int) and 1 <= entry["port"] <= 65535
        assert isinstance(entry["tls"], bool)
    # Nothing here is a credential: a preset is a host and a hint, never a secret.
    assert not any("password" in field for entry in body["providers"] for field in entry)


def test_picking_a_provider_fills_values_that_save_and_deliver(client, session):
    providers = client.get("/api/admin/settings/email/providers", headers=ADMIN).json()["providers"]
    resend = next(entry for entry in providers if entry["key"] == "resend")
    payload = {
        "transport": "smtp",
        "smtp_host": resend["host"],
        "smtp_port": resend["port"],
        "smtp_user": resend["user"],
        "smtp_password": "re_test_key",
        "smtp_use_tls": resend["tls"],
        "email_from": "Tires4Today <no-reply@tires4today.ca>",
    }
    response = client.put("/api/admin/settings/email", json=payload, headers=ADMIN)
    assert response.status_code == 200, response.text
    assert response.json()["configured"] is True
    assert response.json()["delivers"] is False
    row = session.get(EmailSettings, 1)
    assert row.smtp_host == "smtp.resend.com" and row.smtp_port == 587 and row.smtp_use_tls is True
    assert notifications.transport_name() == "smtp"


# --------------------------------------------------------------------------- saying it out loud

def test_the_health_probe_says_whether_mail_can_leave(client, monkeypatch):
    """A deployment that records every message and sends none is a state the outside can now see.

    The probe is public, so it says only the transport's name and booleans - never a host, an address
    or anything that could be replayed. Saving a host and password sets `configured: True`, while
    `delivers: True` requires a real send to succeed on that mailbox.
    """
    before = client.get("/api/health").json()["email"]
    assert before == {"transport": "console", "configured": False, "delivers": False}

    client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    unverified = client.get("/api/health").json()
    assert unverified["status"] == "ok"
    assert unverified["email"] == {"transport": "smtp", "configured": True, "delivers": False}

    # Proving a real send flips `delivers` to True across settings and /api/health.
    monkeypatch.setattr(
        notifications, "_send",
        lambda to, subject, body, headers=None: {
            "to": to, "subject": subject, "transport": "smtp", "ok": True, "error": None
        },
    )
    tested = client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"}, headers=ADMIN)
    assert tested.status_code == 200 and tested.json()["settings"]["delivers"] is True
    after = client.get("/api/health").json()
    assert after["email"] == {"transport": "smtp", "configured": True, "delivers": True}
    for leaked in ("smtp.postmarkapp.com", "s3cret-token", "sam@tires4today.ca"):
        assert leaked not in str(after)


# --------------------------------------------------------------------------- a host is not delivery

def test_a_host_without_a_password_says_it_cannot_deliver(client, monkeypatch):
    """Saved credentials without a passing send are `configured` but never `delivers`, and changing
    the mailbox resets verification until a fresh send succeeds."""
    client.put("/api/admin/settings/email",
               json={**MAILBOX, "smtp_password": "", "clear_password": True}, headers=ADMIN)
    state = client.get("/api/admin/settings/email", headers=ADMIN).json()
    assert state["transport"] == "smtp"
    assert state["has_password"] is False
    assert state["configured"] is False
    assert state["delivers"] is False
    assert client.get("/api/health").json()["email"] == {
        "transport": "smtp", "configured": False, "delivers": False
    }

    # Adding the password marks it configured, still unverified until a send passes.
    client.put("/api/admin/settings/email", json=MAILBOX, headers=ADMIN)
    assert client.get("/api/admin/settings/email", headers=ADMIN).json()["configured"] is True
    assert client.get("/api/admin/settings/email", headers=ADMIN).json()["delivers"] is False

    monkeypatch.setattr(
        notifications, "_send",
        lambda to, subject, body, headers=None: {
            "to": to, "subject": subject, "transport": "smtp", "ok": True, "error": None
        },
    )
    client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"}, headers=ADMIN)
    assert client.get("/api/health").json()["email"]["delivers"] is True

    # Editing the host invalidates prior verification so stale proof never vouches for new settings.
    client.put("/api/admin/settings/email", json={**MAILBOX, "smtp_host": "smtp.mailgun.org"}, headers=ADMIN)
    assert client.get("/api/admin/settings/email", headers=ADMIN).json()["delivers"] is False


def test_https_resend_and_postmark_transports_deliver_over_443_and_verify_health(client, monkeypatch):
    """HTTPS API transports (Resend and Postmark) bypass blocked SMTP ports and prove delivery."""
    calls = []

    class FakeResp:
        def __init__(self, status_code=200, payload=None):
            self.status_code = status_code
            self._payload = payload or {"id": "msg_123"}
            self.text = str(self._payload)

        def json(self):
            return self._payload

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        return FakeResp(200)

    import httpx
    monkeypatch.setattr(httpx, "post", fake_post)

    # Resend HTTPS API
    saved = client.put("/api/admin/settings/email", json={
        "transport": "resend",
        "smtp_password": "re_live_secret_key",
        "email_from": "Tires4Today <desk@tires4today.ca>",
        "email_reply_to": "sam@tires4today.ca",
        "desk_email": "sam@tires4today.ca",
    }, headers=ADMIN)
    assert saved.status_code == 200, saved.text
    assert saved.json()["transport"] == "resend"
    assert saved.json()["configured"] is True
    assert saved.json()["delivers"] is False

    test_res = client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"}, headers=ADMIN)
    assert test_res.status_code == 200, test_res.text
    assert test_res.json()["result"]["ok"] is True
    assert test_res.json()["settings"]["delivers"] is True
    assert calls[-1]["url"] == "https://api.resend.com/emails"
    assert calls[-1]["headers"]["Authorization"] == "Bearer re_live_secret_key"
    assert calls[-1]["json"]["to"] == ["sam@tires4today.ca"]
    assert client.get("/api/health").json()["email"] == {
        "transport": "resend", "configured": True, "delivers": True
    }

    # Postmark HTTPS API
    pm_saved = client.put("/api/admin/settings/email", json={
        "transport": "postmark",
        "smtp_password": "pm_server_token_123",
        "email_from": "Tires4Today <desk@tires4today.ca>",
        "desk_email": "sam@tires4today.ca",
    }, headers=ADMIN)
    assert pm_saved.status_code == 200 and pm_saved.json()["delivers"] is False
    pm_test = client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"}, headers=ADMIN)
    assert pm_test.status_code == 200 and pm_test.json()["settings"]["delivers"] is True
    assert calls[-1]["url"] == "https://api.postmarkapp.com/email"
    assert calls[-1]["headers"]["X-Postmark-Server-Token"] == "pm_server_token_123"


def test_smtp_port_465_uses_implicit_ssl_instead_of_plain_starttls(client, monkeypatch):
    """Port 465 speaks implicit TLS from byte 0; plain smtplib.SMTP hangs until timeout."""
    import smtplib

    used = []

    class FakeSSL:
        def __init__(self, host, port, timeout=None):
            used.append(("SMTP_SSL", host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            raise AssertionError("starttls must never be called on implicit SSL port 465")

        def login(self, user, password):
            used.append(("login", user))

        def send_message(self, message):
            used.append(("send", message["To"]))

    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSSL)
    client.put("/api/admin/settings/email", json={
        **MAILBOX, "smtp_port": 465, "smtp_use_tls": True,
    }, headers=ADMIN)
    res = client.post("/api/admin/settings/email/test", json={"to": "sam@tires4today.ca"}, headers=ADMIN)
    assert res.status_code == 200 and res.json()["result"]["ok"] is True
    assert used[0][0] == "SMTP_SSL" and used[0][2] == 465
