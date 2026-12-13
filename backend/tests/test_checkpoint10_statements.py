"""Checkpoint 10's weekly statement: one shop, one week, the work, the fee, and how to pay.

A statement is a bill, so it has to be exact about three things: which shop, which week, and which
completed referred installs. A demo install is not work, an install from another week is not this bill,
and a request or a quote is not an install at all. The payment instructions are configuration, not
something a generator invents when they are missing.
"""
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import referrals  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Install, Lead, Quote, Shop  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer statement-test-token"}
WEEK = date(2026, 11, 30)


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
    monkeypatch.setenv("ADMIN_TOKEN", "statement-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def make_shop(session):
    target = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=target.id, name=f"Statement Tire {uuid.uuid4().hex[:4]}",
                slug=f"st-{uuid.uuid4().hex[:8]}", status="active", is_demo=False,
                install_capacity_per_day=4, sells_used_tires=True)
    session.add(shop)
    session.flush()
    return shop


def make_install(session, shop, week, fee=4500, status="pending", is_demo=False):
    now = datetime.now(timezone.utc)
    lead = Lead(idempotency_key=str(uuid.uuid4()), status="completed",
                requested_city_id=shop.city_id, need_type="buy_4", tire_size=SIZE,
                tire_size_normalized=SIZE, tire_type="all_season", first_name="Dana",
                email="dana@example.com", preferred_contact_method="email",
                consent_given=True, consent_text="ok", consent_at=now, is_demo=is_demo)
    session.add(lead)
    session.flush()
    quote = Quote(lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex, status="accepted",
                  package_type="set_of_4", tire_count=4, brand="Michelin", condition="new",
                  tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                  expires_at=now + timedelta(hours=72), accepted_at=now,
                  appointment_at=now + timedelta(hours=20))
    session.add(quote)
    session.flush()
    install = Install(lead_id=lead.id, quote_id=quote.id, shop_id=shop.id,
                      package_type="set_of_4", tire_size=SIZE, install_value_cents=52000,
                      referral_fee_cents=fee, completed_at=now, statement_week_start=week,
                      payment_status=status, paid_at=now if status == "paid" else None,
                      is_demo=is_demo)
    session.add(install)
    session.flush()
    return install


def fetch(client, shop, week=WEEK):
    return client.get("/api/admin/referrals/statement",
                      params={"shop_id": str(shop.id), "week": week.isoformat()}, headers=ADMIN)


def test_the_statement_lists_exactly_this_shops_completed_week(client, session, monkeypatch):
    monkeypatch.delenv("REFERRAL_PAYMENT_INSTRUCTIONS", raising=False)
    shop = make_shop(session)
    make_install(session, shop, WEEK, fee=4500, status="paid")
    make_install(session, shop, WEEK, fee=4500, status="pending")
    make_install(session, shop, WEEK - timedelta(days=7))          # another week
    make_install(session, shop, WEEK, is_demo=True)                # not work
    make_install(session, make_shop(session), WEEK)                # another shop

    body = fetch(client, shop).json()

    assert [row["fee_cents"] for row in body["installs"]] == [4500, 4500]
    assert body["totals"]["count"] == 2
    assert body["totals"]["fee_cents"] == 9000
    assert body["totals"]["paid_cents"] == 4500
    assert body["totals"]["owed_cents"] == 4500
    assert body["totals"]["owed_display"] == "$45.00"
    assert body["week_start"] == WEEK.isoformat()
    assert body["week_end"] == (WEEK + timedelta(days=6)).isoformat()


def test_the_statement_speaks_plainly_and_does_not_invent_payment_details(client, session, monkeypatch):
    monkeypatch.delenv("REFERRAL_PAYMENT_INSTRUCTIONS", raising=False)
    shop = make_shop(session)
    make_install(session, shop, WEEK)

    body = fetch(client, shop).json()

    assert body["instructions_configured"] is False
    assert "have not been configured" in body["payment_instructions"]
    assert shop.name in body["text"]
    assert "Total referral fees: $45.00" in body["text"]
    assert body["payment_instructions"] in body["text"]
    # No bank detail is ever fabricated to fill the gap.
    assert "e-transfer" not in body["text"].lower()


def test_configured_instructions_appear_verbatim(client, session, monkeypatch):
    monkeypatch.setenv("REFERRAL_PAYMENT_INSTRUCTIONS", "Interac to pay@example.com, memo the week.")
    shop = make_shop(session)
    make_install(session, shop, WEEK)

    body = fetch(client, shop).json()

    assert body["instructions_configured"] is True
    assert body["payment_instructions"] == "Interac to pay@example.com, memo the week."
    assert "Interac to pay@example.com" in body["text"]


def test_any_day_in_the_week_normalizes_to_its_monday(client, session):
    shop = make_shop(session)
    make_install(session, shop, WEEK)

    body = fetch(client, shop, week=WEEK + timedelta(days=2)).json()

    assert body["week_start"] == WEEK.isoformat()
    assert body["totals"]["count"] == 1


def test_a_quiet_week_says_so_instead_of_showing_a_zero_bill(client, session):
    shop = make_shop(session)

    body = fetch(client, shop).json()

    assert body["totals"]["count"] == 0
    assert "No completed referred installs" in body["text"]


def test_generating_a_statement_changes_no_payment_state(client, session):
    shop = make_shop(session)
    install = make_install(session, shop, WEEK, status="pending")

    fetch(client, shop)

    session.refresh(install)
    assert install.payment_status == "pending"
    assert install.paid_at is None


def test_unknown_shop_and_malformed_week_are_clean_errors(client, session):
    shop = make_shop(session)

    missing = client.get("/api/admin/referrals/statement",
                         params={"shop_id": str(uuid.uuid4()), "week": WEEK.isoformat()}, headers=ADMIN)
    malformed = client.get("/api/admin/referrals/statement",
                           params={"shop_id": str(shop.id), "week": "not-a-week"}, headers=ADMIN)

    assert missing.status_code == 404
    assert malformed.status_code == 422


def test_the_statement_requires_the_admin_token(client, session):
    shop = make_shop(session)
    response = client.get("/api/admin/referrals/statement",
                          params={"shop_id": str(shop.id), "week": WEEK.isoformat()})
    assert response.status_code == 401
