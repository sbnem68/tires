"""The desk pipeline: every request in the stage it stands in.

The board is a read of the lead table, so the two things it can get wrong are the two things these
tests pin: a lead must appear under its own status and nowhere else, and the column's count must be the
count of the cards the screen actually shows. The third is a promise, not a feature: no contact detail
leaves this route, because the board is an index and the lead's own panel is the only place a driver's
phone number is read.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pipeline  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer pipeline-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "pipeline-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_lead(session, status="new", minutes_open=30, city_slug="hamilton", **kw):
    created = datetime.now(timezone.utc) - timedelta(minutes=minutes_open)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=status,
        requested_city_id=city(session, city_slug).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE, tire_type="all_season",
        budget="600_800", urgency="this_week",
        email="driver@example.com", preferred_contact_method="email", consent_given=True,
        consent_text="ok", consent_at=created, created_at=created, **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def column(body, key):
    return next(stage for stage in body["stages"] if stage["key"] == key)


def test_each_request_appears_under_its_own_status(client, session):
    new = make_lead(session, "new", minutes_open=10)
    quoted = make_lead(session, "quoted", minutes_open=90)
    booked = make_lead(session, "booked", minutes_open=200)

    body = client.get("/api/admin/pipeline", headers=ADMIN).json()

    assert str(new.id)[:8].upper() in [card["reference"] for card in column(body, "new")["leads"]]
    assert str(quoted.id)[:8].upper() in [card["reference"] for card in column(body, "quoted")["leads"]]
    assert str(booked.id)[:8].upper() in [card["reference"] for card in column(body, "booked")["leads"]]
    assert str(new.id)[:8].upper() not in [card["reference"] for card in column(body, "quoted")["leads"]]


def test_a_column_counts_the_cards_it_shows_and_the_oldest_waits_at_the_top(client, session):
    older = make_lead(session, "new", minutes_open=300)
    younger = make_lead(session, "new", minutes_open=5)

    body = client.get("/api/admin/pipeline", headers=ADMIN).json()
    column_new = column(body, "new")

    assert column_new["count"] == len(column_new["leads"])
    references = [card["reference"] for card in column_new["leads"]]
    assert references.index(str(older.id)[:8].upper()) < references.index(str(younger.id)[:8].upper())
    assert column_new["oldest_minutes"] >= 300


def test_age_is_measured_from_the_request_clock(client, session):
    make_lead(session, "new", minutes_open=125)
    body = client.get("/api/admin/pipeline", headers=ADMIN).json()
    card = next(c for c in column(body, "new")["leads"] if c["age_minutes"] is not None)
    assert card["age_minutes"] >= 125
    assert card["age_minutes"] < 130


def test_the_board_carries_no_contact_detail(client, session):
    make_lead(session, "new", minutes_open=10)
    body = client.get("/api/admin/pipeline", headers=ADMIN).json()
    card = column(body, "new")["leads"][0]
    for forbidden in ("phone", "email", "contact", "first_name"):
        assert forbidden not in card
    assert "driver@example.com" not in str(body)


def test_the_city_filter_narrows_the_board_and_an_unknown_city_is_a_404(client, session):
    make_lead(session, "new", minutes_open=10, city_slug="hamilton")
    body = client.get("/api/admin/pipeline", headers=ADMIN, params={"city": "hamilton"}).json()
    assert body["city"] == "Hamilton"
    assert all(card["city"] == "Hamilton" for stage in body["stages"] for card in stage["leads"])

    missing = client.get("/api/admin/pipeline", headers=ADMIN, params={"city": "atlantis"})
    assert missing.status_code == 404


def test_an_empty_board_says_zero_rather_than_hiding_the_stage(client, session):
    body = pipeline.board(session)
    assert len(body["stages"]) == len(pipeline.STAGES)
    assert tuple(body["counts"].keys()) == pipeline.STAGE_KEYS
    assert body["total"] == sum(stage["count"] for stage in body["stages"])


def test_the_route_needs_the_admin_token(client):
    assert client.get("/api/admin/pipeline").status_code == 401


def test_pipeline_filters_demo_leads_in_production_and_honors_toggle(client, session, monkeypatch):
    import settings as app_settings

    demo = make_lead(session, "new", minutes_open=20, is_demo=True)
    real = make_lead(session, "new", minutes_open=10, is_demo=False)

    monkeypatch.setattr(app_settings, "APP_ENV", "production")
    prod = client.get("/api/admin/pipeline", headers=ADMIN).json()
    refs = [c["reference"] for c in column(prod, "new")["leads"]]
    assert prod["include_demo"] is False
    assert str(demo.id)[:8].upper() not in refs
    assert str(real.id)[:8].upper() in refs

    shown = client.get("/api/admin/pipeline?include_demo=true", headers=ADMIN).json()
    shown_refs = [c["reference"] for c in column(shown, "new")["leads"]]
    assert shown["include_demo"] is True
    assert str(demo.id)[:8].upper() in shown_refs

