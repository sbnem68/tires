"""Backend wiring, actor attribution, and AI/agent admin integration tests.

Verifies:
1. Shop counter request replies (`GET /api/shop/{token}` `pending_requests` +
   `POST /api/shop/{token}/requests/{request_id}/answer`) with strict PII isolation,
   cross-shop 404 isolation, structured `reason_code`, and auto-quote reuse.
2. Actor attribution across assign -> ask -> availability -> quote -> send_link
   (preserving `who.name` in `lead_events.actor` while keeping public `confirmed_by="operator"`).
3. Receipt persistence (`POST /api/admin/shops/{id}/receipt/send` commits `email_messages`)
   and `"automation"` summary on `GET /api/admin/shops/{id}`.
4. First-class `"agent"` role + read-only `/api/admin/agent/*` scaling endpoints
   (`briefing`, `shops/{id}/readiness` rungs 0..3, `requests/{id}/packet`, PII-free `events`),
   including 403 boundary checks on owner-only endpoints.
"""
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import offers  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, Install, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SHARED = "wiring-test-shared-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}
SIZE = "225/65R17"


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
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.delenv("ADMIN_ALLOW_SHARED_TOKEN", raising=False)
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _make_shop(session: Session, city_slug="ottawa", name=None, address="100 Bank St", email="shop@example.com"):
    city = session.query(City).filter_by(slug=city_slug).one()
    shop = Shop(
        city_id=city.id,
        name=name or f"Bay {uuid.uuid4().hex[:6]}",
        slug=f"s-{uuid.uuid4().hex[:8]}",
        status="active",
        email=email,
        phone="+16135550101",
        address=address,
        install_capacity_per_day=4,
        sells_used_tires=True,
    )
    session.add(shop)
    session.flush()
    return shop


def _make_offer(session: Session, shop: Shop, size=SIZE, cents=64000, fresh=True):
    now = datetime.now(timezone.utc)
    confirmed_at = now if fresh else now - timedelta(days=14)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand="Michelin",
        brand_tier="well_known",
        tire_type="all_season",
        condition="new",
        tire_sizes=[size],
        price_all_in_cents=cents,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=confirmed_at,
        price_week_start=offers.week_start(confirmed_at),
        confirmed_via="migration",
    )
    session.add(offer)
    session.flush()
    return offer


def _make_lead(session: Session, city_slug="ottawa", size=SIZE, first_name="Jordan"):
    city = session.query(City).filter_by(slug=city_slug).one()
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        requested_city_id=city.id,
        first_name=first_name,
        phone="6135550198",
        email="driver-secret@example.com",
        driver_postal_code="K1A 0B1",
        preferred_contact_method="email",
        consent_given=True,
        consent_text="Yes, contact me about my tire request.",
        consent_at=now,
        need_type="buy_4",
        tire_size=size,
        tire_size_normalized=size,
        tire_type="all_season",
        urgency="this_week",
        budget="600_800",
        status="new",
        is_demo=False,
        lead_origin="tires4today",
    )
    session.add(lead)
    session.flush()
    return lead


# ---- 1. Shop waiting inquiries & cross-shop isolation ----------------------

def test_shop_portal_surfaces_open_inquiries_without_pii_and_answers_cleanly(client, session):
    shop_a = _make_shop(session, name="Alpha Tires")
    shop_b = _make_shop(session, name="Beta Tires")
    offer_a = _make_offer(session, shop_a)
    _make_offer(session, shop_b)
    token_a = intake.issue_token(session, shop_a)
    token_b = intake.issue_token(session, shop_b)
    lead = _make_lead(session, first_name="Jordan")
    session.flush()

    assert client.post(
        f"/api/admin/leads/{lead.id}/assign",
        json={"shop_id": str(shop_a.id), "offer_id": str(offer_a.id)},
        headers=ADMIN,
    ).status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/ask", json={}, headers=ADMIN).status_code == 200

    view_a = client.get(f"/api/shop/{token_a}")
    assert view_a.status_code == 200, view_a.text
    pending = view_a.json()["pending_requests"]
    assert len(pending) == 1
    req = pending[0]
    assert req["id"] == str(lead.id)
    assert req["request"]["tire_size"] == SIZE
    # Strict PII guard: driver email, phone, first name, and postal code must never appear.
    serialized = json.dumps(req)
    assert "driver-secret@example.com" not in serialized
    assert "6135550198" not in serialized
    assert "Jordan" not in serialized
    assert "K1A" not in serialized

    # Cross-shop isolation: Shop B cannot see or answer Shop A's assigned lead.
    assert client.get(f"/api/shop/{token_b}").json()["pending_requests"] == []
    denied = client.post(
        f"/api/shop/{token_b}/requests/{lead.id}/answer",
        json={"outcome": "confirmed"},
    )
    assert denied.status_code == 404

    # Shop A confirms with reason_code right from its counter page -> auto-quote triggers.
    ans = client.post(
        f"/api/shop/{token_a}/requests/{lead.id}/answer",
        json={"outcome": "confirmed", "reason_code": "has_it", "window": "tomorrow_morning"},
    )
    assert ans.status_code == 200, ans.text
    body = ans.json()
    assert body["answer"]["outcome"] == "confirmed"
    assert body["answer"]["reason_code"] == "has_it"
    # The window comes back humanized for whoever reads it at the counter.
    assert body["answer"]["window"] and "morning" in body["answer"]["window"]
    # Auto-quoting is the desk's step, on `/api/admin/leads/{id}/availability`; answering from the bay
    # records the answer and nothing more.
    assert "auto_quote" not in body

    # Once answered, it clears from Shop A's waiting list and cannot be overwritten.
    assert client.get(f"/api/shop/{token_a}").json()["pending_requests"] == []
    repeat = client.post(
        f"/api/shop/{token_a}/requests/{lead.id}/answer",
        json={"outcome": "unavailable", "reason_code": "no_stock"},
    )
    assert repeat.status_code == 409


def test_shop_portal_answer_records_gone_reason_code(client, session):
    shop = _make_shop(session, name="Gone Test Shop")
    offer = _make_offer(session, shop)
    token = intake.issue_token(session, shop)
    lead = _make_lead(session)
    session.flush()

    client.post(
        f"/api/admin/leads/{lead.id}/assign",
        json={"shop_id": str(shop.id), "offer_id": str(offer.id)},
        headers=ADMIN,
    )
    client.post(f"/api/admin/leads/{lead.id}/ask", json={}, headers=ADMIN)

    ans = client.post(
        f"/api/shop/{token}/requests/{lead.id}/answer",
        json={"outcome": "unavailable", "reason_code": "no_stock"},
    )
    assert ans.status_code == 200, ans.text
    assert ans.json()["answer"]["reason_code"] == "no_stock"
    ev = session.scalar(
        select(LeadEvent)
        .where(LeadEvent.lead_id == lead.id, LeadEvent.event_type == "shop_availability_gone")
    )
    assert ev is not None
    assert ev.payload.get("reason_code") == "no_stock"


# ---- 2. Agent role, actor attribution & AI scaling endpoints ----------------

def test_agent_role_permissions_actor_attribution_and_read_endpoints(client, session):
    owner_res = client.post("/api/admin/accounts", json={"name": "Owner Pat", "role": "owner"}, headers=ADMIN)
    assert owner_res.status_code == 201, owner_res.text
    owner_token = owner_res.json()["token"]

    agent_res = client.post(
        "/api/admin/accounts",
        json={"name": "triage-agent", "role": "agent"},
        headers=_bearer(owner_token),
    )
    assert agent_res.status_code == 201, agent_res.text
    agent_token = agent_res.json()["token"]

    me = client.get("/api/admin/me", headers=_bearer(agent_token))
    assert me.status_code == 200
    assert me.json()["role"] == "agent"
    assert me.json()["name"] == "triage-agent"

    # Agent cannot manage accounts or email credentials.
    assert client.get("/api/admin/accounts", headers=_bearer(agent_token)).status_code == 403
    assert client.post(
        "/api/admin/accounts",
        json={"name": "Rogue", "role": "owner"},
        headers=_bearer(agent_token),
    ).status_code == 403
    assert client.get("/api/admin/settings/email", headers=_bearer(agent_token)).status_code == 403

    # Build a shop through Earned Automation Ladder Rung 0 -> 1 -> 2 -> 3.
    shop = _make_shop(session, name="Ladder Tire", address="")
    r0 = client.get(f"/api/admin/agent/shops/{shop.id}/readiness", headers=_bearer(agent_token))
    assert r0.status_code == 200
    assert r0.json()["rung"] == 0
    assert r0.json()["rung_key"] == "manual"
    assert "shop street address" in r0.json()["next_rung_requires"]

    shop.address = "550 Merivale Rd"
    offer = _make_offer(session, shop)
    session.flush()
    r1 = client.get(f"/api/admin/agent/shops/{shop.id}/readiness", headers=_bearer(agent_token))
    assert r1.status_code == 200
    assert r1.json()["rung"] == 1
    assert r1.json()["rung_key"] == "drafted"

    # Briefing includes safety rails and missed demand / stale offers without crashing.
    brief = client.get("/api/admin/agent/briefing", headers=_bearer(agent_token))
    assert brief.status_code == 200, brief.text
    assert brief.json()["rails"]["confirmation_gate_required"] is True
    assert brief.json()["rails"]["agent_cannot_manage_accounts_or_email_settings"] is True

    # Agent assigns, asks, records availability (with reason_code), creates/sends quote -> attribution recorded.
    lead = _make_lead(session)
    packet = client.get(f"/api/admin/agent/requests/{lead.id}/packet", headers=_bearer(agent_token))
    assert packet.status_code == 200
    assert packet.json()["request"]["id"] == str(lead.id)

    assert client.post(
        f"/api/admin/leads/{lead.id}/assign",
        json={"shop_id": str(shop.id), "offer_id": str(offer.id)},
        headers=_bearer(agent_token),
    ).status_code == 200
    assert client.post(
        f"/api/admin/leads/{lead.id}/ask",
        json={"how": "phone"},
        headers=_bearer(agent_token),
    ).status_code == 200
    avail = client.post(
        f"/api/admin/leads/{lead.id}/availability",
        json={"outcome": "confirmed", "reason_code": "has_it", "price_all_in_cents": 82500},
        headers=_bearer(agent_token),
    )
    assert avail.status_code == 200, avail.text
    quote_id = avail.json()["auto_quote"]["quote"]["id"]
    sent_q = client.post(f"/api/admin/quotes/{quote_id}/send", headers=_bearer(agent_token))
    assert sent_q.status_code == 200

    # Actor name is persisted on LeadEvents, while driver-facing quote still shows confirmed_by == "operator".
    actors = {
        ev.actor
        for ev in session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    }
    assert "triage-agent" in actors
    quote_row = session.get(Quote, uuid.UUID(quote_id))
    pub_quote = client.get(f"/api/public/quotes/{quote_row.public_token}").json()
    assert pub_quote["checked"]["confirmed_by"] == "operator"

    # PII-free event feed returns recent transitions without raw email/phone strings.
    feed = client.get("/api/admin/agent/events?limit=20", headers=_bearer(agent_token))
    assert feed.status_code == 200
    feed_json = json.dumps(feed.json())
    assert "driver-secret@example.com" not in feed_json
    assert "6135550198" not in feed_json

    # Simulate 3+ high-answer asks -> shop reaches Rung 2 (`auto_ask`), and +install +5 asks -> Rung 3 (`auto_relay`).
    now = datetime.now(timezone.utc)
    # Five complete ask/answer cycles is what rung 3 asks for (agent_ops.shop_readiness), each recorded
    # as the events the ladder counts rather than through the assign/ask routes.
    for i in range(5):
        extra = _make_lead(session, first_name=f"D{i}")
        session.add(LeadEvent(
            lead_id=extra.id, event_type="shop_alert_sent", actor="triage-agent",
            payload={"shop_id": str(shop.id)}, created_at=now - timedelta(hours=2),
        ))
        session.add(LeadEvent(
            lead_id=extra.id, event_type="shop_availability_confirmed", actor="triage-agent",
            payload={"shop_id": str(shop.id)}, created_at=now - timedelta(hours=1),
        ))
    session.flush()
    r2 = client.get(f"/api/admin/agent/shops/{shop.id}/readiness", headers=_bearer(agent_token))
    assert r2.json()["rung"] == 2
    assert r2.json()["eligible_for_auto_ask"] is True

    session.add(Install(
        lead_id=lead.id,
        shop_id=shop.id,
        quote_id=quote_row.id,
        package_type="set_of_4",
        tire_size=SIZE,
        install_value_cents=64000,
        referral_fee_cents=4500,
        completed_at=now,
        statement_week_start=now - timedelta(days=now.weekday()),
    ))
    session.flush()
    r3 = client.get(f"/api/admin/agent/shops/{shop.id}/readiness", headers=_bearer(agent_token))
    assert r3.json()["rung"] == 3, r3.json()["metrics"]
    assert r3.json()["eligible_for_auto_relay"] is True

    # Shop detail endpoint also surfaces the live automation readiness summary.
    detail = client.get(f"/api/admin/shops/{shop.id}", headers=_bearer(agent_token))
    assert detail.status_code == 200
    assert detail.json()["automation"]["rung"] == 3


def test_send_shop_receipt_persists_email_message(client, session):
    shop = _make_shop(session, name="Receipt Persisted Bay", email="receipts@bay.example")
    session.flush()

    res = client.post(f"/api/admin/shops/{shop.id}/receipt/send", headers=ADMIN)
    assert res.status_code == 200, res.text
    msg = session.scalar(
        select(EmailMessage).where(EmailMessage.shop_id == shop.id, EmailMessage.kind == "shop_receipt")
    )
    assert msg is not None
    assert msg.to_address == "receipts@bay.example"


def test_admin_shop_contact_edit_offers_freshness_and_relay_human_wait(client, session):
    shop = _make_shop(session, name="Contact Edit Tire", address="", email="old@example.com")
    stale_offer = _make_offer(session, shop, fresh=False)
    session.flush()

    # PATCH /api/admin/shops/{id} accepts phone, address, contact_name, sells_used_tires cleanly.
    patched = client.patch(
        f"/api/admin/shops/{shop.id}",
        json={
            "phone": "+16135550777",
            "address": "77 Carling Ave",
            "contact_name": "Samir",
            "sells_used_tires": True,
        },
        headers=ADMIN,
    )
    assert patched.status_code == 200, patched.text
    sdata = patched.json()["shop"]
    assert sdata["phone"] == "+16135550777"
    assert sdata["address"] == "77 Carling Ave"
    assert sdata["contact_name"] == "Samir"
    assert sdata["sells_used_tires"] is True

    # GET /api/admin/offers exposes shop_id and is_fresh so AdminOffersPage can confirm stale offers.
    listed = client.get("/api/admin/offers", headers=ADMIN)
    assert listed.status_code == 200, listed.text
    row = next(o for o in listed.json()["offers"] if o["id"] == str(stale_offer.id))
    assert row["shop_id"] == str(shop.id)
    assert row["is_fresh"] is False

    # Relay queue handles stale nudge headline without KeyError ('shop_name') and humanizes long waits.
    q_nudge = client.get("/api/admin/relay/queue?city=ottawa", headers=ADMIN)
    assert q_nudge.status_code == 200, q_nudge.text
    assert "Contact Edit Tire" in q_nudge.json()["next_action"]

    lead = _make_lead(session, city_slug="ottawa")
    lead.assigned_shop_id = shop.id
    lead.status = "matched"
    lead.shop_alert_sent_at = datetime.now(timezone.utc) - timedelta(days=16)
    session.flush()
    q_chase = client.get("/api/admin/relay/queue?city=ottawa", headers=ADMIN)
    assert q_chase.status_code == 200, q_chase.text
    assert "16 days overdue" in q_chase.json()["next_action"]


def test_shop_view_shows_zero_pii_upcoming_visits_and_honest_needs_setup(client, session):
    """PR 2: Active configured shops do not get 'needs_setup=True', and booked/released visits appear
    on /api/shop/{token} with Arrival Code + tire details and strictly zero driver PII."""
    shop = _make_shop(session, name="Bayfront Installers", address="100 Bank St", email="bay@example.com")
    shop.onboarding_step = 0  # seeded/imported active shop with address + capacity + offer
    intake.issue_token(session, shop)
    _make_offer(session, shop)

    now = datetime.now(timezone.utc)
    lead = _make_lead(session, city_slug="ottawa", first_name="SecretDriverName")
    lead.email = "secret-driver@example.test"
    lead.phone = "+16135559999"
    lead.driver_postal_code = "K1A0B1"
    lead.vehicle_year = 2021
    lead.vehicle_make = "Honda"
    lead.vehicle_model = "CR-V"
    lead.assigned_shop_id = shop.id
    lead.status = "booked"
    lead.released_at = now
    lead.arrival_reference = "T4T-BAY777"
    session.flush()

    quote = Quote(
        lead_id=lead.id, shop_id=shop.id, public_token="secret-quote-token-xyz",
        status="accepted", package_type="set_of_4", tire_count=4, brand="Michelin",
        condition="new", tire_size=SIZE, price_all_in_cents=64000,
        sent_at=now - timedelta(hours=1), accepted_at=now,
        expires_at=now + timedelta(hours=72), appointment_at=now + timedelta(hours=24),
        is_demo=False,
    )
    session.add(quote)
    session.flush()

    res = client.get(f"/api/shop/{shop.intake_token}")
    assert res.status_code == 200, res.text
    body = res.json()

    assert body["shop"]["needs_setup"] is False
    visits = body["upcoming_visits"]
    assert len(visits) == 1
    v = visits[0]
    assert v["arrival_reference"] == "T4T-BAY777"
    assert v["vehicle"] == "2021 Honda CR-V"
    assert v["tire_size"] == SIZE
    assert v["brand"] == "Michelin"
    assert v["price_all_in_cents"] == 64000
    assert v["price_display"] == "$640"

    raw = json.dumps(visits)
    for forbidden in ("SecretDriverName", "secret-driver@example.test", "5559999", "K1A0B1", "secret-quote-token-xyz"):
        assert forbidden not in raw

