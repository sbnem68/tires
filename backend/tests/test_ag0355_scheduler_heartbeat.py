"""The scheduler heartbeat: a scheduled call leaves a row, and the readout reads the gaps from it.

The point of this slice is that "the clocks ran often enough" stopped being something a person has to
establish by reading run history. These tests hold it to that: a call records itself, a refused call does
not, and the predicate answers from the recorded gaps rather than from nothing.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import adminauth  # noqa: E402
import scheduler_clock  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import SchedulerRun  # noqa: E402

SHARED = "wiring-test-shared-token"
ADMIN = {"Authorization": f"Bearer {SHARED}"}
SCHEDULED_READ = "/api/admin/email-outbox/status"
CLOSED_TO_SCHEDULER = "/api/admin/accounts"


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


@pytest.fixture()
def scheduler_token(session):
    name = f"Clock {uuid.uuid4().hex[:6]}"
    _user, token = adminauth.create(session, name, "scheduler", created_by="test")
    return name, token


def _rows(session: Session, path: str) -> int:
    return int(session.scalar(
        select(func.count(SchedulerRun.id)).where(SchedulerRun.path == path)) or 0)


def _seed(session: Session, stamps, path=SCHEDULED_READ):
    for stamp in stamps:
        session.add(SchedulerRun(path=path, account="clock", ran_at=stamp))
    session.flush()


def test_a_scheduled_call_records_itself_and_a_refused_one_does_not(client, session, scheduler_token):
    name, token = scheduler_token
    auth = {"Authorization": f"Bearer {token}"}
    before = _rows(session, SCHEDULED_READ)

    assert client.get(SCHEDULED_READ, headers=auth).status_code == 200
    assert _rows(session, SCHEDULED_READ) == before + 1

    row = session.scalars(
        select(SchedulerRun).where(SchedulerRun.path == SCHEDULED_READ)
        .order_by(SchedulerRun.ran_at.desc()).limit(1)
    ).one()
    assert row.account == name
    assert row.ran_at is not None

    # A path the scheduler cannot reach is refused and proves nothing, so it leaves no heartbeat: a
    # misconfigured clock must not be able to look alive by knocking on doors it cannot open.
    assert client.get(CLOSED_TO_SCHEDULER, headers=auth).status_code == 403
    assert _rows(session, CLOSED_TO_SCHEDULER) == 0


def test_an_operator_call_is_not_a_scheduled_run(client, session):
    before = _rows(session, SCHEDULED_READ)
    assert client.get(SCHEDULED_READ, headers=ADMIN).status_code == 200
    # The heartbeat answers "did the clock tick", and a person working the desk is not the clock.
    assert _rows(session, SCHEDULED_READ) == before


def test_a_clock_that_keeps_the_chase_mark_holds(session):
    now = datetime(2027, 1, 4, 18, 0, tzinfo=timezone.utc)
    _seed(session, [now - timedelta(minutes=30 * step) for step in range(48)])

    health = scheduler_clock.health(session, now)
    assert health["holds"] is True, health
    assert health["runs_24h"] >= 48
    assert health["longest_gap_minutes"] <= health["required_gap_minutes"]
    assert health["reason"] is None


def test_a_silent_stretch_longer_than_the_mark_fails(session):
    now = datetime(2027, 1, 4, 18, 0, tzinfo=timezone.utc)
    # Two runs at the edges and nothing in between: the shape a three-firings-a-day scheduler leaves, and
    # exactly the shape a liveness timestamp cannot distinguish from a healthy clock.
    _seed(session, [now - timedelta(hours=23), now - timedelta(hours=1)])

    health = scheduler_clock.health(session, now)
    assert health["holds"] is False
    assert health["runs_24h"] == 2
    assert health["longest_gap_minutes"] >= 22 * 60
    assert "past the" in health["reason"]


def test_no_recorded_run_is_a_failure_not_an_unknown(session):
    now = datetime(2027, 1, 4, 18, 0, tzinfo=timezone.utc)
    _seed(session, [now - timedelta(days=3)])  # outside the window, so not evidence about today

    health = scheduler_clock.health(session, now)
    assert health["holds"] is False
    assert health["runs_24h"] == 0
    assert "no scheduled run is recorded" in health["reason"]


def test_the_readout_asks_the_heartbeat_and_reports_it(client, session):
    now = datetime.now(timezone.utc)
    _seed(session, [now - timedelta(minutes=20 * step) for step in range(70)])

    payload = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()
    assert payload["clocks"]["holds"] is True
    assert payload["clocks"]["runs_24h"] >= 70

    predicate = next(
        p for rung in payload["rungs"] for p in rung["predicates"]
        if p["key"] == "the_clocks_run_often_enough_to_make_the_chase_real"
    )
    # The predicate no longer answers "unknown": the clock is now something the system can be asked about.
    assert predicate["holds"] is True
    assert "scheduler_runs" in predicate["source"]


def test_a_stopped_clock_reads_as_failed_in_the_readout(client, session):
    now = datetime.now(timezone.utc)
    _seed(session, [now - timedelta(hours=23), now - timedelta(hours=1)])

    payload = client.get("/api/admin/agent/system-readiness", headers=ADMIN).json()
    assert payload["clocks"]["holds"] is False
    predicate = next(
        p for rung in payload["rungs"] for p in rung["predicates"]
        if p["key"] == "the_clocks_run_often_enough_to_make_the_chase_real"
    )
    assert predicate["holds"] is False
    assert payload["rung"] in ("R0", "R1", "R2")
    # R3 needs the clock, so a stopped clock keeps the rung below it however good the rest looks.
    r3 = next(rung for rung in payload["rungs"] if rung["rung"] == "R3")
    assert "the_clocks_run_often_enough_to_make_the_chase_real" in r3["blocked_by"]


def test_recording_a_run_prunes_rows_past_retention(session):
    now = datetime(2027, 1, 4, 18, 0, tzinfo=timezone.utc)
    ancient = now - scheduler_clock.RETENTION - timedelta(days=1)
    _seed(session, [ancient])

    scheduler_clock.record_run(session, SCHEDULED_READ, account="clock", now=now)
    session.flush()

    # Pruned on write: the row is only useful inside the window, and a retention job would need the very
    # clock this table exists to watch.
    assert session.scalar(
        select(func.count(SchedulerRun.id)).where(SchedulerRun.ran_at == ancient)) == 0
