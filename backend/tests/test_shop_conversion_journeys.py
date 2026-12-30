"""The two doors a shop comes through, each walked all the way to "ready for installs".

`test_shop_journey_end_to_end.py` starts from the link already in a shop's inbox, and
`test_shop_onboarding_self_and_photos.py` checks the application and approval endpoints one at a
time. What neither covers is the seam between them: a shop that has never heard of us finding the
site from an outside link, asking to join, being approved, and ending up genuinely visible to a
driver - or a shop the operator signed after a call travelling the same last stretch. Those seams
are where a conversion is lost, so this file walks both doors in order:

    Door 1 - found us from an outside link (self-serve)
        POST /api/public/shop-apply                      the request from `/for-shops`
        (shop + desk email recorded)                     the confirmation and the desk alert
        GET  /api/admin/shop-applications                the desk sees it waiting
        POST /api/admin/shop-applications/{id}/approve   one click: shop, link, welcome mail
        GET  /api/shop/{token}/start                     the four beats, details pre-filled
        POST /api/shop/{token}/offers                    the first price
        GET  /api/public/offers                          a driver can now be shown it
        GET  /api/admin/shops                            the desk can see it showing

    Door 2 - signed by the operator after a call
        POST /api/admin/prospects/{id}/convert           the call ends in a yes
        POST /api/admin/shops/{id}/welcome               the link, sent while still on the phone
        ...same four beats, first price, driver-visible, desk-visible.

Nothing is mocked except delivery (`NOTIFY_TRANSPORT=console`), so every message is asserted on its
recorded kind and its words.
"""
import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, Prospect, Shop  # noqa: E402

SIZE = "205/55R16"
SHARED = "conversion-journey-token"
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
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("OPERATOR_ALERT_EMAIL", "desk@tires4today.test")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def a_city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def messages(session, kind):
    """Every recorded message of one kind, oldest first - the record, not the in-memory outbox."""
    return list(session.scalars(
        select(EmailMessage).where(EmailMessage.kind == kind).order_by(EmailMessage.created_at)
    ).all())


def first_price_body(price="520.00"):
    return {"package_type": "set_of_4", "tire_size": SIZE, "brand": "Michelin",
            "brand_tier": "well_known", "tire_type": "all_season", "condition": "new",
            "price_all_in": price}


def admin_row(client, shop_id):
    rows = client.get("/api/admin/shops", headers=ADMIN).json()["shops"]
    return next(row for row in rows if row["id"] == str(shop_id))


def test_a_shop_that_finds_us_from_an_outside_link_reaches_installs(client, session):
    """Door 1: `/for-shops` -> application -> one-click approval -> first price -> a driver sees it."""
    # 1. The request a shop sends from the lander. The city is already open, so the confirmation can
    #    honestly report the real requests waiting there (or an honest empty list).
    applied = client.post("/api/public/shop-apply", json={
        "business_name": "Concession Street Tire",
        "contact_name": "Samira",
        "email": "samira@concessiontire.example",
        "phone": "905-555-0177",
        "city_name": "Hamilton",
        "region": "ON",
        "address": "540 Concession St",
        "install_capacity_per_day": 5,
        "sells_used_tires": True,
        "sample_inventory": "Two sets of four on the rack, one pair.",
    })
    assert applied.status_code == 201, applied.text
    body = applied.json()
    application = body["application"]
    assert application["status"] == "pending"
    assert body["duplicate"] is False
    assert application["city_matched"] is True and application["city_slug"] == "hamilton"
    assert "install_capacity_per_day" not in application  # public response does not disclose prior details
    assert application["reference"] and len(application["reference"]) == 8
    # The demand snapshot is real data or an honest empty snapshot - never a made-up count.
    assert isinstance(body["local_demand"], dict)

    # 2. The shop hears back, and the desk is told - the relay that makes an application an action
    #    rather than a row nobody opens. Both messages are recorded, not just queued.
    shop_mail = messages(session, "shop_application_received")
    assert len(shop_mail) == 1
    assert shop_mail[0].to_address == "samira@concessiontire.example"
    assert "Concession Street Tire" in shop_mail[0].subject
    assert "$0 listing fee" in shop_mail[0].body
    desk_mail = messages(session, "admin_shop_application")
    assert len(desk_mail) >= 1
    assert "Concession Street Tire" in desk_mail[0].subject
    assert "/admin/prospects" in desk_mail[0].body

    # 3. The desk finds it waiting in the queue the alert points at.
    listed = client.get("/api/admin/shop-applications", headers=ADMIN)
    assert listed.status_code == 200, listed.text
    assert any(row["id"] == application["id"] and row["status"] == "pending"
               for row in listed.json()["applications"])

    # 4. One click turns the request into a shop that is still honestly `onboarding`, with a real
    #    private link and the welcome mail that carries it.
    approved = client.post(f"/api/admin/shop-applications/{application['id']}/approve", headers=ADMIN)
    assert approved.status_code == 200, approved.text
    approved_body = approved.json()
    assert approved_body["application"]["status"] == "approved"
    assert approved_body["city_created"] is False
    shop_id = approved_body["shop"]["id"]
    token = approved_body["shop"]["intake_token"]
    assert approved_body["shop"]["status"] == "onboarding"
    assert approved_body["shop"]["start_url"].endswith("/start")
    assert approved_body["welcome_email"]["ok"] is True
    assert approved_body["welcome_email"]["transport"] == "console"
    welcome = messages(session, "shop_welcome")
    assert len(welcome) == 1
    assert welcome[0].shop_id == uuid.UUID(shop_id)
    assert token in welcome[0].body and "Hi Samira," in welcome[0].body
    assert "five minutes" in welcome[0].body

    # 5. Nothing is visible yet, and the shop's own page says so before it spends a minute on it.
    page = client.get(f"/api/shop/{token}")
    assert page.status_code == 200, page.text
    assert page.json()["offers"] == []
    assert page.json()["visibility"]["showing"] is False
    assert page.json()["visibility"]["reason"]

    # 6. The beats open pre-filled from the application - the shop corrects rather than retypes. This
    #    is the difference between "five minutes" and a form that repeats questions already answered.
    start = client.get(f"/api/shop/{token}/start").json()
    assert start["profile"]["email"] == "samira@concessiontire.example"
    assert start["profile"]["address"] == "540 Concession St"
    assert start["profile"]["contact_name"] == "Samira"
    assert start["profile"]["capacity"] == 5
    assert start["shop"]["city_public"] is True
    assert start["driver_link"], "an approved shop in an open city must have a shareable driver link"

    # 7. The first price. It is the shop standing behind its own number, so it goes live itself.
    added = client.post(f"/api/shop/{token}/offers", json=first_price_body())
    assert added.status_code == 201, added.text
    assert added.json()["went_live"] is True
    offer_id = added.json()["offer"]["id"]
    assert added.json()["offer"]["state"] in ("live", "expiring")

    shop = session.get(Shop, uuid.UUID(shop_id))
    session.refresh(shop)
    assert shop.status == "active" and shop.went_live_at is not None

    # 8. The one email a shop never asked for: it is live, said once, so the first week is not silent.
    went_live = messages(session, "shop_went_live")
    assert len(went_live) == 1 and went_live[0].shop_id == shop.id

    # 9. Ready for installs means a driver can actually be shown the price - not just that the row
    #    says active. The public results are the only proof that matters to the shop.
    public = client.get(f"/api/public/offers?city=hamilton&need=buy_4_tires&size={SIZE}")
    assert public.status_code == 200, public.text
    assert any(offer["id"] == offer_id for offer in public.json()["offers"])

    # 10. And the desk can see the same thing from its side, with no reason to explain a blank row.
    row = admin_row(client, shop_id)
    assert row["showing"] >= 1
    assert row["not_showing_reason"] is None


def test_a_shop_the_operator_signs_after_a_call_reaches_installs(client, session):
    """Door 2: a call ends in a yes -> the link goes out during the call -> same last stretch."""
    prospect = Prospect(
        city_id=a_city(session).id,
        business_name="Mountain Tire & Auto",
        phone="+19055550188",
        address="700 Concession St",
        contact_status="interested",
        notes="sells used tires; asked about the flat fee",
    )
    session.add(prospect)
    session.flush()

    # 1. The yes becomes a shop that is deliberately not live: it has agreed to nothing yet.
    converted = client.post(f"/api/admin/prospects/{prospect.id}/convert",
                            json={"email": "counter@mountaintire.example", "installs_per_day": 4},
                            headers=ADMIN)
    assert converted.status_code == 200, converted.text
    shop_body = converted.json()["shop"]
    shop_id = shop_body["id"]
    assert shop_body["status"] == "onboarding"
    assert shop_body["install_capacity_per_day"] == 4
    assert converted.json()["prospect"]["contact_status"] == "converted"

    # 2. The link is sent while the person who said yes is still on the phone. This is the step that
    #    the welcome mail exists for, and the only moment the shop is guaranteed to be listening.
    sent = client.post(f"/api/admin/shops/{shop_id}/welcome", headers=ADMIN)
    assert sent.status_code == 200, sent.text
    token = sent.json()["intake_url"].rstrip("/").rsplit("/", 1)[-1]
    assert sent.json()["transport"] == "console"
    welcome = messages(session, "shop_welcome")
    assert len(welcome) == 1 and welcome[0].shop_id == uuid.UUID(shop_id)
    assert token in welcome[0].body

    # 3. The beats carry what the desk wrote down at the counter - the address and phone from the
    #    prospect, the capacity typed on the call - so the shop only fixes what is wrong.
    start = client.get(f"/api/shop/{token}/start").json()
    assert start["profile"]["email"] == "counter@mountaintire.example"
    assert start["profile"]["address"] == "700 Concession St"
    assert start["profile"]["capacity"] == 4
    assert start["visibility"]["showing"] is False and start["visibility"]["reason"]

    # 4. First price, live, and honestly announced once.
    added = client.post(f"/api/shop/{token}/offers", json=first_price_body("545.00"))
    assert added.status_code == 201, added.text
    assert added.json()["went_live"] is True
    offer_id = added.json()["offer"]["id"]
    shop = session.get(Shop, uuid.UUID(shop_id))
    session.refresh(shop)
    assert shop.status == "active" and shop.went_live_at is not None
    assert len(messages(session, "shop_went_live")) == 1

    # 5. A driver can be shown it, and the desk's row agrees - both sides of ready for installs.
    public = client.get(f"/api/public/offers?city=hamilton&need=buy_4_tires&size={SIZE}")
    assert public.status_code == 200, public.text
    assert any(offer["id"] == offer_id for offer in public.json()["offers"])
    row = admin_row(client, shop_id)
    assert row["showing"] >= 1 and row["not_showing_reason"] is None
