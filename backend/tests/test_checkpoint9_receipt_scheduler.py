"""The machine that starts the Monday run, and the walls around it.

The weekly receipt run was a click on `/admin/desk`. Making it a schedule means an unattended
credential exists, and the whole value of AG-0048 was that access belongs to a named thing that can be
taken away. These tests hold the line that matters: the machine can list what is due and start the run,
it cannot read a lead or create an account, and revoking it stops it on the next request.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
SHARED = {"Authorization": "Bearer scheduler-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "scheduler-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email=email)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True)
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, name="Dana", email="dana@example.com"):
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="matched",
                requested_city_id=city(session).id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name=name,
                email=email, phone="+16135550142", preferred_contact_method="email",
                consent_given=True, consent_text="ok", consent_at=datetime.now(timezone.utc))
    session.add(lead)
    session.flush()
    return lead


def event(session, lead, shop, event_type, minutes_ago=30):
    session.add(LeadEvent(lead_id=lead.id, event_type=event_type, actor="operator",
                          payload={"shop_id": str(shop.id), "shop_name": shop.name},
                          created_at=datetime.now(timezone.utc) - timedelta(minutes=minutes_ago)))
    session.flush()


def due_shop(session, slug):
    """A shop the run is owed a receipt for: active, not a demo, has an email, never sent one."""
    shop = make_shop(session, slug=slug)
    make_offer(session, shop)
    lead = make_lead(session)
    event(session, lead, shop, "shop_alert_sent")
    return shop


def scheduler(session, name="Monday receipts"):
    user, token = adminauth.create(session, name, "scheduler", created_by="test")
    session.flush()
    return user, {"Authorization": f"Bearer {token}"}


# --------------------------------------------------------------------------- what the machine may do

def test_the_scheduler_can_see_what_is_due_and_preview_the_run(client, session):
    shop = due_shop(session, "sched-due")
    _, auth = scheduler(session)

    due = client.get("/api/admin/receipts/due", headers=auth)
    assert due.status_code == 200
    assert str(shop.id) in {row["shop_id"] for row in due.json()["due"]}

    preview = client.post("/api/admin/receipts/run", headers=auth)
    assert preview.status_code == 200
    body = preview.json()
    assert body["confirmed"] is False
    assert body["sent"] == []
    assert shop.receipt_sent_at is None  # a dry run never stamps


def test_a_scheduled_run_sends_once_and_the_second_run_sends_nothing(client, session):
    shop = due_shop(session, "sched-send")
    _, auth = scheduler(session)

    first = client.post("/api/admin/receipts/run?confirm=true", headers=auth).json()
    assert first["sent_count"] >= 1
    assert first["failed_count"] == 0
    assert str(shop.id) in {row["shop_id"] for row in first["sent"]}
    session.refresh(shop)
    assert shop.receipt_sent_at is not None

    second = client.post("/api/admin/receipts/run?confirm=true", headers=auth).json()
    assert second["sent_count"] == 0
    assert str(shop.id) not in {row["shop_id"] for row in second["due"]}


# --------------------------------------------------------------------------- and nothing else

def test_the_same_credential_is_refused_everywhere_else(client, session):
    _, auth = scheduler(session)

    for path in ("/api/admin/leads", "/api/admin/desk", "/api/admin/accounts",
                 "/api/admin/shops", "/api/admin/prospects"):
        response = client.get(path, headers=auth)
        assert response.status_code == 403, path
        assert response.json()["detail"] == "This account can only start scheduled runs."


def test_a_scheduler_cannot_hand_out_access(client, session):
    _, auth = scheduler(session)
    response = client.post("/api/admin/accounts", headers=auth,
                           json={"name": "Someone", "role": "owner"})
    assert response.status_code == 403
    assert "scheduled runs" in response.json()["detail"]


def test_revoking_the_scheduler_stops_it_on_the_next_request(client, session):
    user, auth = scheduler(session)
    assert client.get("/api/admin/receipts/due", headers=auth).status_code == 200

    adminauth.revoke(session, user, adminauth.Who(name="Sam", role="owner", user_id="other"))
    session.flush()

    assert client.get("/api/admin/receipts/due", headers=auth).status_code == 401
    assert client.post("/api/admin/receipts/run?confirm=true", headers=auth).status_code == 401


def test_the_gate_does_not_touch_a_person(client, session):
    _, token = adminauth.create(session, "Operator", "operator", created_by="test")
    auth = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/admin/desk", headers=auth).status_code == 200
    assert client.get("/api/admin/leads", headers=auth).status_code == 200


def test_scheduler_is_a_role_that_must_be_named_exactly(session):
    with pytest.raises(adminauth.AdminAuthError) as refused:
        adminauth.create(session, "Cron", "cron")
    assert "owner, operator, scheduler" in refused.value.message

    user, token = adminauth.create(session, "Monday receipts", "scheduler")
    assert user.role == "scheduler"
    assert adminauth.who_from_token(session, token).role == "scheduler"
