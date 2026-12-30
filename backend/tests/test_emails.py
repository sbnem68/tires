"""The wire: one record per message, one recipient list, and the two messages worth sending.

The point of these tests is not that email works - `notifications` already proves the transport. It is
that the product can answer for what it told a shop: which words, to which address, and whether a mailbox
ever saw them. A shop that says "I never got that" and a desk that says "I sent it" can both be checked
against one table instead of a memory.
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

import emails  # noqa: E402
import intake  # noqa: E402
import notifications  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import AdminUser, City, EmailMessage, Lead, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer wire-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "wire-test-token")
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


def make_shop(session, slug=None, status="onboarding", capacity=4, address=None, email="shop@example.com",
              **kw):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status=status, address=address,
                install_capacity_per_day=capacity, sells_used_tires=True, email=email, **kw)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, confirmed_at=None):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active",
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=confirmed_at if confirmed_at is not None else now,
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, **kw):
    city = session.query(City).filter_by(slug="hamilton").one()
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status="new", requested_city_id=city.id, need_type="buy_4",
        tire_size=SIZE, tire_size_normalized=SIZE, tire_type="all_season", urgency="this_week",
        budget="400_600", email="driver@example.com", first_name="Dana", phone="9055550142",
        preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def make_admin(session, email="desk@example.com", role="operator", revoked=False):
    row = AdminUser(name="Desk", email=email, role=role, token_hash=uuid.uuid4().hex + uuid.uuid4().hex,
                    token_hint="abcd", revoked_at=datetime.now(timezone.utc) if revoked else None)
    session.add(row)
    session.flush()
    return row


def rows(session):
    return session.scalars(select(EmailMessage).order_by(EmailMessage.created_at)).all()


# --------------------------------------------------------------------------- the record

def test_a_message_to_a_shop_is_recorded_with_its_words_and_its_outcome(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session)

    result = emails.send(session, "shop_receipt", shop=shop, subject="Your week", body="Two requests.")

    assert result["ok"] is True and result["status"] == "sent"
    assert result["transport"] == "console"
    stored = rows(session)[0]
    assert (stored.to_address, stored.subject, stored.body) == ("shop@example.com", "Your week",
                                                               "Two requests.")
    assert stored.audience == "shop" and stored.shop_id == shop.id
    # Console is honest about itself: the transport accepted it, no mailbox saw it.
    assert emails.serialize(stored)["delivered"] is False


def test_a_shop_with_no_address_is_recorded_as_skipped_rather_than_silently_dropped(session):
    shop = make_shop(session, email=None)

    result = emails.send(session, "shop_went_live", shop=shop, subject="Live", body="…")

    assert result["ok"] is False and result["status"] == "skipped"
    assert result["error"] == "no email address on file"
    assert rows(session)[0].status == "skipped"


def test_a_message_composed_with_no_transport_is_held_in_full(session, monkeypatch):
    """The reason the table exists: SMTP unset must not mean the words are lost."""
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    shop = make_shop(session)

    result = emails.send(session, "shop_went_live", shop=shop, subject="Live", body="You are showing.")

    assert result["status"] == "held"
    stored = rows(session)[0]
    assert stored.status == "held" and stored.body == "You are showing."
    assert stored.sent_at is None


def test_the_same_key_twice_is_one_row_and_one_send(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session)

    first = emails.send(session, "shop_receipt", shop=shop, subject="Your week", body="…",
                        dedupe_key="receipt:1")
    second = emails.send(session, "shop_receipt", shop=shop, subject="Your week", body="…",
                         dedupe_key="receipt:1")

    assert first["deduped"] is False and second["deduped"] is True
    assert len(rows(session)) == 1
    assert len(notifications.OUTBOX) == 1


def test_two_messages_without_a_key_are_two_messages(session, monkeypatch):
    """A re-ask after a rotated link is the product working, not a duplicate."""
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session)
    emails.send(session, "shop_request", shop=shop, subject="Can you do this set?", body="…")
    emails.send(session, "shop_request", shop=shop, subject="Can you do this set?", body="…")
    assert len(rows(session)) == 2


def test_an_unknown_kind_is_refused_rather_than_invented(session):
    with pytest.raises(emails.EmailError):
        emails.send(session, "shop_marketing", subject="x", body="y")


# --------------------------------------------------------------------------- who hears from us

def test_the_desk_list_is_the_named_people_then_the_bootstrap_address(session, monkeypatch):
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "bootstrap@example.com")
    make_admin(session, email="Sam@Example.com")
    make_admin(session, email="desk2@example.com", role="owner")
    make_admin(session, email="robot@example.com", role="scheduler")
    make_admin(session, email="gone@example.com", revoked=True)

    recipients = emails.admin_recipients(session)

    assert recipients == ["sam@example.com", "desk2@example.com", "bootstrap@example.com"]


def test_the_bootstrap_address_still_works_before_any_account_exists(session, monkeypatch):
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "sam@example.com")
    assert emails.admin_recipients(session) == ["sam@example.com"]


def test_a_new_request_reaches_every_person_who_can_price_it(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.delenv("OPERATOR_ALERT_EMAIL", raising=False)
    make_admin(session, email="one@example.com")
    make_admin(session, email="two@example.com")
    lead = make_lead(session)

    result = emails.admin_request(session, lead, "Hamilton", "a set of four")

    assert result["ok"] is True and result["recipients"] == 2
    assert sorted(r.to_address for r in rows(session)) == ["one@example.com", "two@example.com"]
    assert all(r.kind == "admin_request" and "Dana" in r.body for r in rows(session))


# --------------------------------------------------------------------------- the shop's one unasked email

def test_going_live_tells_the_shop_once_with_the_link_that_keeps_it_true(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    shop = make_shop(session, status="onboarding", address="12 Main St", capacity=4)
    make_offer(session, shop)

    assert offers.maybe_activate(session, shop) is True
    stored = rows(session)
    assert len(stored) == 1
    assert stored[0].kind == "shop_went_live"
    assert stored[0].subject == f"{shop.name} is showing on Tires4Today"
    assert intake.intake_url(shop) in stored[0].body.split()
    assert "only charged when a driver actually turns up" in stored[0].body


def test_a_later_price_change_does_not_re_announce_a_live_shop(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, status="onboarding", address="12 Main St")
    make_offer(session, shop)
    offers.maybe_activate(session, shop)

    # A second activation attempt is a no-op for the status, so the wire must stay at one message.
    offers.maybe_activate(session, shop)
    assert len([r for r in rows(session) if r.kind == "shop_went_live"]) == 1


def test_a_demo_or_addressless_shop_never_gets_the_live_email(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    addressless = make_shop(session, status="onboarding", address=None)
    make_offer(session, addressless)
    assert offers.maybe_activate(session, addressless) is False
    assert [r for r in rows(session) if r.kind == "shop_went_live"] == []


# --------------------------------------------------------------------------- the desk digest

def test_the_digest_counts_only_what_needs_a_person(session):
    waiting_shop = make_shop(session)
    make_offer(session, waiting_shop)
    lead = make_lead(session, assigned_shop_id=waiting_shop.id,
                     shop_alert_sent_at=datetime.now(timezone.utc) - timedelta(days=3))
    # Asked moments ago: not yet a person's problem, so it must not appear.
    make_lead(session, assigned_shop_id=waiting_shop.id,
              shop_alert_sent_at=datetime.now(timezone.utc) - timedelta(hours=1))

    stale_shop = make_shop(session, slug="stale-wire", status="active")
    make_offer(session, stale_shop, confirmed_at=datetime.now(timezone.utc) - timedelta(days=30))

    draft_offer = make_offer(session, make_shop(session, slug="draft-wire"), cents=61000)
    draft_offer.status = "draft"
    session.flush()

    message = emails.digest_text(session)

    assert message["waiting"] == 1 and message["stale"] == 1 and message["drafts"] == 1
    assert "waiting on a shop's answer" in message["text"]
    assert "Dana" in message["text"]
    assert "One of those" not in message["text"]  # no invented urgency
    assert message["subject"].startswith("Desk digest")


def test_a_quiet_desk_digest_says_so_instead_of_listing_zeroes(session):
    message = emails.digest_text(session)
    assert "Nothing is waiting on a shop." in message["text"]
    assert message["waiting"] == 0


def test_the_digest_dry_run_writes_nothing_and_sends_nothing(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "sam@example.com")

    result = emails.send_digest(session, dry_run=True)

    assert result["sent"] is False
    assert result["recipients"] == ["sam@example.com"]
    assert rows(session) == [] and notifications.OUTBOX == []


def test_one_digest_reaches_two_people_and_a_second_tap_does_not(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.delenv("OPERATOR_ALERT_EMAIL", raising=False)
    make_admin(session, email="one@example.com")
    make_admin(session, email="two@example.com")

    first = emails.send_digest(session)
    second = emails.send_digest(session)

    assert first["recipients"] == 2 and first["sent"] is True
    assert second["deduped"] is True
    digests = [r for r in rows(session) if r.kind == "admin_digest"]
    assert sorted(r.to_address for r in digests) == ["one@example.com", "two@example.com"]


# --------------------------------------------------------------------------- the operator's screen

def test_the_record_is_readable_by_the_desk_and_closed_to_everyone_else(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session)
    emails.send(session, "shop_receipt", shop=shop, subject="Your week", body="…")

    assert client.get("/api/admin/emails").status_code == 401
    response = client.get("/api/admin/emails", headers=ADMIN)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["transport"] == "console" and body["delivers"] is False
    assert body["messages"][0]["subject"] == "Your week"
    assert {k["kind"] for k in body["kinds"]} == set(emails.KINDS)


def test_the_digest_route_previews_then_sends_once(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "sam@example.com")

    preview = client.post("/api/admin/emails/digest", params={"dry_run": True}, headers=ADMIN)
    assert preview.status_code == 200, preview.text
    assert preview.json()["sent"] is False
    assert rows(session) == []

    sent = client.post("/api/admin/emails/digest", headers=ADMIN)
    assert sent.status_code == 200, sent.text
    assert sent.json()["sent"] is True
    again = client.post("/api/admin/emails/digest", headers=ADMIN)
    assert again.json()["deduped"] is True
    assert len([r for r in rows(session) if r.kind == "admin_digest"]) == 1


# --------------------------------------------------------------------------- the link, sent during the call

def test_the_welcome_message_carries_the_link_the_shop_will_use(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    shop = make_shop(session, counter_contact_name="Dev")
    shop.intake_token = None
    session.flush()

    response = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["to"] == shop.email
    session.refresh(shop)
    assert body["intake_url"].endswith(shop.intake_token)

    sent = rows(session)[-1]
    assert sent.kind == "shop_welcome"
    assert shop.intake_token in sent.body
    assert "Hi Dev," in sent.body
    # The three promises a hands-on owner needs before they will open a link from a stranger.
    assert "five minutes" in sent.body
    assert "no listing fee" in sent.body
    assert "actually turns up" in sent.body


def test_sending_the_link_twice_never_replaces_the_one_the_shop_already_has(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    session.flush()

    first = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    second = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert first.status_code == 200 and second.status_code == 200
    session.refresh(shop)
    assert shop.intake_token == token
    assert second.json()["intake_url"].endswith(token)
    # Explicit resend delivers again while retaining the same private link.
    assert len([r for r in rows(session) if r.kind == "shop_welcome"]) == 2


def test_replacing_a_link_is_possible_but_has_to_be_asked_for(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    shop = make_shop(session)
    old = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/admin/shops/{shop.id}/welcome?rotate=true", headers=ADMIN)
    assert response.status_code == 200, response.text
    session.refresh(shop)
    assert shop.intake_token != old
    assert response.json()["intake_url"].endswith(shop.intake_token)


def test_a_shop_with_no_email_is_told_so_instead_of_a_link_going_nowhere(client, session):
    shop = make_shop(session, email=None)
    session.flush()

    response = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert response.status_code == 409
    assert "email" in response.json()["detail"].lower()


def test_rotating_a_welcome_link_always_sends_the_replacement_and_states_the_flat_fees(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    shop = make_shop(session)

    first = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert first.status_code == 200
    rotated = client.post(f"/api/admin/shops/{shop.id}/welcome?rotate=true", headers=ADMIN)
    assert rotated.status_code == 200
    # The endpoint reports the message it sent, not a dedupe flag: two distinct message ids are the
    # proof that the rotated link was delivered rather than swallowed by the first send.
    assert rotated.json()["message_id"] != first.json()["message_id"]
    session.refresh(shop)
    welcome_rows = [r for r in rows(session) if r.kind == "shop_welcome"]
    assert len(welcome_rows) == 2
    assert shop.intake_token in next(r for r in welcome_rows if str(r.id) == rotated.json()["message_id"]).body
    assert "$35" in welcome_rows[-1].body and "$20" in welcome_rows[-1].body
    assert "first 2 completed installs" in welcome_rows[-1].body


def test_a_held_message_does_not_permanently_block_a_later_send(session, monkeypatch):
    shop = make_shop(session)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    held = emails.send(session, "shop_welcome", shop=shop, subject="Welcome", body="First",
                       dedupe_key=f"shop:{shop.id}:welcome")
    assert held["status"] == "held"

    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    sent = emails.send(session, "shop_welcome", shop=shop, subject="Welcome", body="Second",
                       dedupe_key=f"shop:{shop.id}:welcome")
    assert sent["deduped"] is False and sent["status"] == "sent"
    assert len([r for r in rows(session) if r.kind == "shop_welcome"]) == 2


# --------------------------------------------------------------------------- driver & per-lead trail

def test_driver_and_lead_emails_are_recorded_and_filterable_by_lead_id(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session)
    lead = make_lead(session)

    res = emails.send(
        session, "driver_confirmation", to=lead.email, shop=shop, lead_id=lead.id,
        subject="Your Tires4Today request has been received", body="We received it.",
    )
    assert res["ok"] is True
    session.flush()

    listed = client.get(f"/api/admin/emails?lead_id={lead.id}", headers=ADMIN)
    assert listed.status_code == 200, listed.text
    messages = listed.json()["messages"]
    assert len(messages) == 1
    assert messages[0]["kind"] == "driver_confirmation"
    assert messages[0]["audience"] == "driver"
    assert messages[0]["lead_id"] == str(lead.id)
    assert messages[0]["to"] == lead.email


def test_driver_email_without_address_never_falls_back_to_shop_email(session, monkeypatch):
    """Only `audience == 'shop'` may fall back to `shop.email`; driver messages must skip instead."""
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, email="shop@example.com")
    lead = make_lead(session)
    lead.email = None
    session.flush()

    res = emails.send(
        session, "driver_quote", to="", shop=shop, lead_id=lead.id,
        subject="Your quote", body="Quote body",
    )
    assert res["ok"] is False and res["status"] == "skipped"
    assert res["to"] == ""
    assert notifications.OUTBOX == []


def test_manual_welcome_resend_uses_current_address_and_does_not_rotate(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session)
    token = intake.issue_token(session, shop)
    first = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    shop.email = "new-counter@example.test"
    session.flush()
    second = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert first.status_code == second.status_code == 200
    assert first.json()["message_id"] != second.json()["message_id"]
    assert second.json()["to"] == "new-counter@example.test"
    assert second.json()["transport"] == "console" and second.json()["deduped"] is False
    assert shop.intake_token == token
    message = session.get(EmailMessage, __import__("uuid").UUID(second.json()["message_id"]))
    assert token in message.body and "Thanks for the call" not in message.body
