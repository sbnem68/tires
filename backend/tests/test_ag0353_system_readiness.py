"""The system readiness readout: a rung earned from predicates, not judged from a score.

The assertions here are deliberately about the shape and the logic rather than about the absolute
rung, because the rung depends on the rows the suite runs against: a test that hard-coded "R0" would
pass today and lie the moment a real shop holds a price. What must hold in every database is that the
rung agrees with its own predicates, that an unproved predicate blocks the rung it belongs to, and
that adding a real price can only move the answer up.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

SHARED = "wiring-test-shared-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}
SIZE = "225/65R17"

# The predicate that cannot be proved today: nothing writes a record of a scheduled run. If that ever
# changes this test is the thing that says so, rather than the readout quietly claiming a rung.
UNPROVABLE_PREDICATE = "the_clocks_run_often_enough_to_make_the_chase_real"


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


def _make_shop(session: Session, name=None, address="100 Bank St", status="active", capacity=4):
    city = session.query(City).filter_by(slug="ottawa").one()
    shop = Shop(
        city_id=city.id,
        name=name or f"System Bay {uuid.uuid4().hex[:6]}",
        slug=f"sys-{uuid.uuid4().hex[:8]}",
        status=status,
        email="shop@example.com",
        phone="+16135550101",
        address=address,
        install_capacity_per_day=capacity,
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


def _predicates(payload):
    return {p["key"]: p for rung in payload["rungs"] for p in rung["predicates"]}


def test_system_readiness_reports_a_rung_that_agrees_with_its_predicates(client):
    res = client.get("/api/admin/agent/system-readiness", headers=ADMIN)
    assert res.status_code == 200, res.text
    payload = res.json()

    assert payload["rung"] in ("R0", "R1", "R2", "R3", "R4")
    assert payload["rung_name"]
    # The readout covers the four earnable rungs above doing nothing, in order.
    assert [rung["rung"] for rung in payload["rungs"]] == ["R1", "R2", "R3", "R4"]

    # The earned rung is the longest run of earned rungs from the bottom: never a rung whose
    # predecessor is unearned, which is the whole reason it is not an average.
    earned_run = 0
    for index, rung in enumerate(payload["rungs"], start=1):
        if not rung["earned"]:
            break
        earned_run = index
    assert payload["rung"] == f"R{earned_run}"

    # Every blocked rung names the predicate that blocks it, and the first blocked rung is the one
    # reported as what comes next.
    for rung in payload["rungs"]:
        if not rung["earned"]:
            assert rung["blocked_by"], rung
            assert set(rung["blocked_by"]).issubset({p["key"] for p in rung["predicates"]})
    first_blocked = next(rung for rung in payload["rungs"] if not rung["earned"])
    assert payload["next_rung"]["rung"] == first_blocked["rung"]
    assert {row["key"] for row in payload["next_rung"]["requires"]} == set(first_blocked["blocked_by"])

    # Five watch numbers, each naming where it comes from, and the one nobody measures says so
    # rather than reporting a number that would be remembered rather than read.
    assert len(payload["watch"]) == 5
    for row in payload["watch"]:
        assert row["source"]
        assert "value" in row and "available" in row
    desk_clock = next(r for r in payload["watch"] if r["number"] == "answer_rate_inside_desk_clock")
    assert desk_clock["available"] is False
    assert desk_clock["value"] is None


def test_unproved_clock_predicate_blocks_the_rung_that_needs_it(client):
    payload = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()
    clock = _predicates(payload)[UNPROVABLE_PREDICATE]

    if clock["holds"] is None:
        # Nothing records a run, so R3 cannot be earned however good everything else looks.
        assert payload["rung"] in ("R0", "R1", "R2")
        r3 = next(rung for rung in payload["rungs"] if rung["rung"] == "R3")
        assert UNPROVABLE_PREDICATE in r3["blocked_by"]
        assert payload["next_rung"]["rung"] in ("R1", "R2", "R3")
    else:
        # If this ever fires, a heartbeat now exists and the gap is closed - the test should be
        # updated to assert the proved form rather than deleted.
        assert clock["holds"] in (True, False)


def test_a_real_fresh_price_can_only_hold_the_first_predicate_open(client, session):
    before = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()
    first_key = "a_real_shop_holds_a_fresh_price"
    before_holds = _predicates(before)[first_key]["holds"]

    shop = _make_shop(session, name="Readout Price Bay")
    _make_offer(session, shop)
    session.flush()

    after = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()
    after_holds = _predicates(after)[first_key]["holds"]

    # A price at a real, addressed, active shop with capacity is exactly what R1 asks for.
    assert after_holds is True
    if before_holds is False:
        # Moving from nothing to something can only raise the rung, never lower it.
        assert before["rung"] == "R0"
        assert after["rung"] in ("R1", "R2", "R3", "R4")
        assert after["counts"]["priced_shops"] >= 1

    # While the predicate is false, the readout names the shop closest to changing it - unless there
    # are no real shops at all, in which case naming one would be inventing it.
    if before_holds is False:
        if before["counts"]["real_shops"] > 0:
            assert before["closest_shop"] is not None
            assert "has_fresh_offer" in before["closest_shop"]["missing"]
        else:
            assert before["closest_shop"] is None
    else:
        assert before["closest_shop"] is None


def test_a_stale_price_does_not_count_as_a_fresh_one(client, session):
    # The gate is offers.is_fresh, not "an offer row exists", so a confirmation older than the window
    # must leave the count where it was. This is the difference between a price and a memory of one.
    before = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()["counts"]
    shop = _make_shop(session, name="Readout Stale Bay")
    _make_offer(session, shop, fresh=False)
    session.flush()

    after = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()["counts"]
    assert after["fresh_offers"] == before["fresh_offers"]
    assert after["priced_shops"] == before["priced_shops"]


def test_system_readiness_requires_an_admin_token(client):
    assert client.get("/api/admin/agent/system-readiness").status_code in (401, 403)
