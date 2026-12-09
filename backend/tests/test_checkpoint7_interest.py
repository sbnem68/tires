"""Checkpoint 7, second half: coming-soon interest registration.

The rule under test throughout: interest is never a lead. It creates no lead row, contacts no shop,
promises no availability, and refuses a live city so it can never become a shadow funnel.
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, InterestRegistration, Lead  # noqa: E402


@pytest.fixture()
def session():
    """Runs inside a savepoint that is rolled back, so the preview database keeps no registrations."""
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
def client(session):
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def payload(**overrides):
    body = {
        "city": "hamilton",
        "first_name": "Dana",
        "email": "Dana@Example.com",
        "consent": True,
        "locale": "en-CA",
        "attribution": {"utm_source": "google", "landing_url": "https://t4t.example/hamilton"},
    }
    body.update(overrides)
    return body


def test_interest_is_stored_with_consent_and_attribution(client, session):
    response = client.post("/api/public/interest", json=payload())
    assert response.status_code == 201
    assert response.json()["duplicate"] is False
    assert "hamilton" in response.json()["confirmation"]["message"].lower()

    row = session.scalar(select(InterestRegistration))
    assert row.email == "dana@example.com"
    assert row.consent_given is True
    assert row.consent_text == "I agree to be contacted when Tires4Today opens in my city."
    assert row.attribution_raw["utm_source"] == "google"


def test_interest_never_creates_a_lead(client, session):
    client.post("/api/public/interest", json=payload())
    assert session.scalar(select(func.count()).select_from(Lead)) == 0
    assert session.scalar(select(func.count()).select_from(InterestRegistration)) == 1


def test_asking_twice_with_the_same_email_is_one_registration(client, session):
    first = client.post("/api/public/interest", json=payload())
    second = client.post("/api/public/interest", json=payload(first_name="Dana R"))
    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["duplicate"] is True
    assert session.scalar(select(func.count()).select_from(InterestRegistration)) == 1


def test_asking_twice_with_the_same_phone_is_one_registration(client, session):
    client.post("/api/public/interest", json={"city": "hamilton", "phone": "(613) 555-0142", "consent": True})
    second = client.post("/api/public/interest", json={"city": "hamilton", "phone": "6135550142", "consent": True})
    assert second.status_code == 200
    assert session.scalar(select(func.count()).select_from(InterestRegistration)) == 1


def test_the_same_person_in_two_cities_is_two_registrations(client, session):
    assert client.post("/api/public/interest", json=payload(city="hamilton")).status_code == 201
    assert client.post("/api/public/interest", json=payload(city="toronto")).status_code == 201
    assert session.scalar(select(func.count()).select_from(InterestRegistration)) == 2


def test_consent_is_required_and_nothing_is_saved_without_it(client, session):
    response = client.post("/api/public/interest", json=payload(consent=False))
    assert response.status_code == 422
    fields = [p["field"] for p in response.json()["detail"]["problems"]]
    assert fields == ["consent"]
    assert session.scalar(select(func.count()).select_from(InterestRegistration)) == 0


def test_one_way_to_reach_the_driver_is_required(client):
    response = client.post("/api/public/interest", json={"city": "hamilton", "consent": True})
    assert response.status_code == 422
    assert [p["field"] for p in response.json()["detail"]["problems"]] == ["email"]


def test_a_bad_email_is_rejected(client):
    response = client.post("/api/public/interest", json=payload(email="dana@example"))
    assert response.status_code == 422
    assert [p["field"] for p in response.json()["detail"]["problems"]] == ["email"]


def test_a_bad_phone_is_rejected(client):
    response = client.post("/api/public/interest", json={"city": "hamilton", "phone": "555-0142", "consent": True})
    assert response.status_code == 422
    assert [p["field"] for p in response.json()["detail"]["problems"]] == ["phone"]


def test_an_unknown_city_is_rejected(client):
    response = client.post("/api/public/interest", json=payload(city="atlantis"))
    assert response.status_code == 422
    assert [p["field"] for p in response.json()["detail"]["problems"]] == ["city"]


def test_a_live_city_points_the_driver_at_the_real_request(client, session):
    from datetime import datetime, timezone

    city = session.scalar(select(City).where(City.slug == "hamilton"))
    # The schema refuses a live city without a recorded launch approval, so record one.
    city.launch_status = "live"
    city.launch_approved_by = "Sam"
    city.launch_approved_at = datetime.now(timezone.utc)
    city.launched_at = datetime.now(timezone.utc)
    session.commit()

    response = client.post("/api/public/interest", json=payload(city="hamilton"))
    assert response.status_code == 422
    message = response.json()["detail"]["problems"][0]["message"]
    assert "already open in Hamilton" in message
    assert "Start a request instead" in message
    assert session.scalar(select(func.count()).select_from(InterestRegistration)) == 0


def test_interest_routes_require_the_admin_token(client):
    assert client.get("/api/admin/interest").status_code == 401
    assert client.get("/api/admin/interest", headers={"Authorization": "Bearer wrong"}).status_code == 401


def test_the_admin_view_shows_registrations_and_demand_per_city(client):
    previous = os.environ.get("ADMIN_TOKEN")
    os.environ["ADMIN_TOKEN"] = "test-token"
    try:
        client.post("/api/public/interest", json=payload(city="hamilton"))
        client.post("/api/public/interest", json=payload(city="hamilton", email="second@example.com"))
        client.post("/api/public/interest", json=payload(city="toronto", email="third@example.com"))

        response = client.get("/api/admin/interest", headers={"Authorization": "Bearer test-token"})
        assert response.status_code == 200
        body = response.json()
        assert body["count"] == 3
        demand = {row["city_slug"]: row["count"] for row in body["demand_by_city"]}
        assert demand == {"hamilton": 2, "toronto": 1}
        # Demand is ordered by size, because it decides where shops get onboarded first.
        assert body["demand_by_city"][0]["city_slug"] == "hamilton"
        assert body["registrations"][0]["consent_text"]
    finally:
        # Put back whatever was there before: popping an ADMIN_TOKEN the suite was started with
        # turns every later admin test in the same run into a 401 through no fault of its own.
        if previous is None:
            os.environ.pop("ADMIN_TOKEN", None)
        else:
            os.environ["ADMIN_TOKEN"] = previous


def test_the_admin_view_filters_by_city(client):
    previous = os.environ.get("ADMIN_TOKEN")
    os.environ["ADMIN_TOKEN"] = "test-token"
    try:
        client.post("/api/public/interest", json=payload(city="hamilton"))
        client.post("/api/public/interest", json=payload(city="toronto", email="third@example.com"))

        response = client.get("/api/admin/interest?city=toronto", headers={"Authorization": "Bearer test-token"})
        assert response.status_code == 200
        assert response.json()["count"] == 1
        assert response.json()["registrations"][0]["city_slug"] == "toronto"

        assert client.get("/api/admin/interest?city=atlantis",
                          headers={"Authorization": "Bearer test-token"}).status_code == 404
    finally:
        if previous is None:
            os.environ.pop("ADMIN_TOKEN", None)
        else:
            os.environ["ADMIN_TOKEN"] = previous


def test_the_public_interest_view_never_leaks_other_drivers(client):
    client.post("/api/public/interest", json=payload())
    # There is no public read route for interest at all.
    assert client.get("/api/public/interest").status_code == 405
