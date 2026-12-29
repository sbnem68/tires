"""AG-0269: converting a prospect mints its intake token immediately.

The gap was that a signed shop had no link until someone sent the welcome, so a missed send left a shop
with nothing to act on and a later "your page" reminder with no URL. These tests hold the fix: the token
exists the moment the shop does, the convert response hands the operator the link, the reminder carries
it, and the welcome mail reuses it rather than rotating a link that was already copied.
"""
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nudges  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Prospect, Shop  # noqa: E402

ADMIN = {"Authorization": "Bearer ag0269-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "ag0269-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def test_convert_mints_the_link_and_the_reminder_and_welcome_reuse_it(client, session):
    city = session.query(City).filter_by(slug="ottawa").one()
    prospect = Prospect(
        city_id=city.id,
        business_name=f"Immediate Link Tire {uuid.uuid4().hex[:6]}",
        email="counter@immediate-tire.test",
        phone="+16135550199",
        import_source="test",
        contact_status="interested",
    )
    session.add(prospect)
    session.flush()

    res = client.post(f"/api/admin/prospects/{prospect.id}/convert", headers=ADMIN, json={})
    assert res.status_code == 200, res.text
    shop_payload = res.json()["shop"]
    shop = session.get(Shop, uuid.UUID(shop_payload["id"]))
    assert shop is not None
    assert shop.intake_token
    assert shop.intake_issued_at is not None
    assert shop_payload["has_intake_link"] is True
    assert shop_payload["email"] == "counter@immediate-tire.test"
    assert shop_payload["intake_url"].endswith(f"/shop/{shop.intake_token}")
    assert shop_payload["start_url"].endswith(f"/shop/{shop.intake_token}/start")

    # Even if the welcome email is never sent, the "one price is enough to start" nudge carries the URL.
    msg = nudges.nudge_text(session, shop, "first_price_missing")
    assert shop.intake_token in msg["body"]
    assert f"/shop/{shop.intake_token}" in msg["body"]

    # Sending the welcome email later reuses the exact same token (no broken copied link).
    minted = shop.intake_token
    welcome = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert welcome.status_code == 200, welcome.text
    assert welcome.json()["intake_url"].endswith(f"/shop/{minted}")
    session.refresh(shop)
    assert shop.intake_token == minted
