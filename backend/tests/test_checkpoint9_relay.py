"""The operator's desk, and the listing that makes a shop worth paying for.

Two questions, both about the same thing - can one person run a full city:

1. Is four prices a listing or a restriction? Four is the offer (two pairs, two sets of four), and
   the shop has to be able to see what is left and why more costs money.
2. When three Hamilton shops all have a price, who gets asked? The answer has to rotate, or the shop
   that never gets asked stops answering.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shop_clock  # noqa: E402
import intake  # noqa: E402
import offers  # noqa: E402
import relay  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer relay-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "relay-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, city_slug="hamilton", email="shop@example.com"):
    shop = Shop(city_id=city(session, city_slug).id,
                name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email=email)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, package_type="set_of_4", cents=52000, status="active", size=SIZE,
               brand="Michelin", tier="well_known"):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type=package_type,
        tire_count=2 if package_type == "pair" else 4, brand=brand, brand_tier=tier,
        tire_type="all_season", condition="new", tire_sizes=[size], price_all_in_cents=cents,
        status=status, valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=now, price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, size=SIZE, city_slug="hamilton", need="buy_4", **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.pop("status", "new"),
        requested_city_id=city(session, city_slug).id, need_type=need, tire_size=size,
        tire_size_normalized=size, tire_type="all_season", email="driver@example.com",
        preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


# --------------------------------------------------------------------------- the four-price listing

def test_a_new_shop_has_four_prices_split_evenly(client, session):
    shop = make_shop(session, slug="slots-fresh")
    token = intake.issue_token(session, shop)
    session.flush()
    body = client.get(f"/api/shop/{token}").json()
    capacity = body["capacity"]
    assert capacity["limit"] == 4 and capacity["used"] == 0 and capacity["left"] == 4
    assert capacity["packages"]["pair"]["cap"] == 2
    assert capacity["packages"]["set_of_4"]["cap"] == 2
    assert capacity["upsell"] is None


def test_the_third_pair_is_refused_with_a_reason_and_a_way_forward(client, session):
    shop = make_shop(session, slug="slots-third-pair")
    for index, tier in enumerate(("well_known", "budget")):
        make_offer(session, shop, package_type="pair", cents=30000 + index, tier=tier)
    token = intake.issue_token(session, shop)
    session.flush()

    response = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "pair", "brand": "Kumho", "brand_tier": "semi_known", "condition": "new",
        "tire_size": SIZE, "price_all_in": "320",
    })
    assert response.status_code == 409
    detail = response.json()["detail"]
    assert "2 pair prices" in detail
    assert "reply to this email" in detail


def test_a_paused_price_frees_a_slot(client, session):
    """Taking a set down is how a shop makes room without waiting for anybody."""
    shop = make_shop(session, slug="slots-paused")
    first = make_offer(session, shop, package_type="pair", cents=30000)
    make_offer(session, shop, package_type="pair", cents=31000, tier="budget")
    token = intake.issue_token(session, shop)
    session.flush()
    assert client.post(f"/api/shop/{token}/offers", json={
        "package_type": "pair", "brand": "Kumho", "brand_tier": "semi_known", "condition": "new",
        "tire_size": SIZE, "price_all_in": "320"}).status_code == 409

    assert client.post(f"/api/shop/{token}/offers/{first.id}/pause").status_code == 200
    session.refresh(shop, ["offers"])
    assert intake.slot_capacity(session, shop)["packages"]["pair"]["left"] == 1
    response = client.post(f"/api/shop/{token}/offers", json={
        "package_type": "pair", "brand": "Kumho", "brand_tier": "semi_known", "condition": "new",
        "tire_size": SIZE, "price_all_in": "320"})
    assert response.status_code == 201, response.text


def test_buying_more_slots_is_an_operator_decision_and_shows_up_on_the_shop_page(client, session):
    shop = make_shop(session, slug="slots-bought")
    for index, tier in enumerate(("well_known", "budget")):
        make_offer(session, shop, package_type="pair", cents=30000 + index, tier=tier)
        make_offer(session, shop, package_type="set_of_4", cents=50000 + index, tier=tier)
    token = intake.issue_token(session, shop)
    session.flush()

    full = client.get(f"/api/shop/{token}").json()["capacity"]
    assert full["full"] is True and "Reply to this email" in full["upsell"]

    raised = client.patch(f"/api/admin/shops/{shop.id}/listing", headers=ADMIN,
                          json={"offer_slot_limit": 6})
    assert raised.status_code == 200, raised.text
    assert raised.json()["capacity"]["packages"]["pair"]["left"] == 1
    assert client.get(f"/api/shop/{token}").json()["capacity"]["upsell"] is None


def test_a_listing_cannot_be_shrunk_below_what_is_already_listed(client, session):
    shop = make_shop(session, slug="slots-shrink")
    for index, tier in enumerate(("well_known", "budget")):
        make_offer(session, shop, package_type="pair", cents=30000 + index, tier=tier)
        make_offer(session, shop, package_type="set_of_4", cents=50000 + index, tier=tier)
    response = client.patch(f"/api/admin/shops/{shop.id}/listing", headers=ADMIN,
                            json={"offer_slot_limit": 2})
    assert response.status_code == 409
    assert "already lists 4 prices" in response.json()["detail"]


def test_the_slot_count_must_stay_even(client, session):
    shop = make_shop(session, slug="slots-odd")
    response = client.patch(f"/api/admin/shops/{shop.id}/listing", headers=ADMIN,
                            json={"offer_slot_limit": 5})
    assert response.status_code == 422


# --------------------------------------------------------------------------- the queue

def test_a_request_a_shop_can_answer_comes_first_with_its_options_in_order(client, session):
    cheap = make_shop(session, slug="queue-cheap")
    dear = make_shop(session, slug="queue-dear")
    make_offer(session, cheap, cents=48000)
    make_offer(session, dear, cents=56000)
    lead = make_lead(session)
    # An older request nobody can answer must not hide the one that converts in a message.
    make_lead(session, size="195/65R15", created_at=datetime.now(timezone.utc) - timedelta(hours=9))
    session.flush()

    body = client.get("/api/admin/relay/queue", params={"city": "hamilton"}, headers=ADMIN).json()
    assert body["counts"]["waiting"] >= 1
    workable = body["waiting"][0]
    assert workable["reference"] == str(lead.id)[:8].upper()
    assert [o["shop_name"] for o in workable["options"]][:2] == [cheap.name, dear.name]
    assert workable["options"][0]["first_choice"] is True
    assert workable["why_now"].startswith("an agreed offer matches")
    assert "Ask" in body["next_action"]


def test_a_request_no_shop_can_answer_is_kept_separate_and_says_so(client, session):
    lead = make_lead(session, size="245/40R19")
    session.flush()
    body = client.get("/api/admin/relay/queue", params={"city": "hamilton"}, headers=ADMIN).json()
    blocked = [item for item in body["no_offer"] if item["reference"] == str(lead.id)[:8].upper()]
    assert blocked and blocked[0]["options"] == []
    assert "next shop call" in blocked[0]["why_now"]


def test_two_shops_at_the_same_price_take_turns(client, session):
    """The fairness rule: equally good means least recently asked goes first."""
    busy = make_shop(session, slug="turn-busy")
    quiet = make_shop(session, slug="turn-quiet")
    make_offer(session, busy, cents=50000)
    make_offer(session, quiet, cents=50000)
    for _ in range(3):
        make_lead(session, city_slug="hamilton", assigned_shop_id=busy.id, status="matched",
                  shop_alert_sent_at=datetime.now(timezone.utc) - timedelta(days=1))
    fresh = make_lead(session)
    session.flush()

    body = relay.queue(session, "hamilton")
    item = next(i for i in body["waiting"] if i["reference"] == str(fresh.id)[:8].upper())
    assert item["options"][0]["shop_name"] == quiet.name
    assert item["options"][0]["turn_count"] == 0
    assert item["options"][1]["turn_count"] == 3

    # The rule is equalising, not alternating: one turn each still leaves the quiet shop first.
    make_lead(session, assigned_shop_id=quiet.id, status="matched")
    session.flush()
    later = make_lead(session)
    session.flush()
    again = relay.queue(session, "hamilton")
    item = next(i for i in again["waiting"] if i["reference"] == str(later.id)[:8].upper())
    assert item["options"][0]["shop_name"] == quiet.name
    assert item["options"][0]["turn_count"] == 1
    assert item["options"][1]["turn_count"] == 3

    # Catch the counts up and the ordinary price order takes over again.
    for _ in range(2):
        make_lead(session, assigned_shop_id=quiet.id, status="matched")
    session.flush()
    level = make_lead(session)
    session.flush()
    tied = relay.queue(session, "hamilton")
    item = next(i for i in tied["waiting"] if i["reference"] == str(level.id)[:8].upper())
    assert [o["turn_count"] for o in item["options"][:2]] == [3, 3]


def test_a_shop_that_was_asked_and_went_quiet_becomes_a_call(client, session):
    shop = make_shop(session, slug="chase-shop")
    offer = make_offer(session, shop)
    lead = make_lead(session, status="matched", assigned_shop_id=shop.id,
                     shop_alert_sent_at=shop_clock.shift_back(datetime.now(timezone.utc), 140))
    session.flush()

    body = client.get("/api/admin/relay/queue", params={"city": "hamilton"}, headers=ADMIN).json()
    item = next(i for i in body["awaiting_shop"] if i["reference"] == str(lead.id)[:8].upper())
    assert item["chase"] is True
    assert item["waiting_minutes"] >= 140
    assert item["shop_phone"] is not None or item["shop_email"] == shop.email
    assert body["next_action"].startswith("Call")
    assert offer.id is not None


def test_a_shop_asked_a_minute_ago_is_not_worth_chasing_yet(client, session):
    shop = make_shop(session, slug="chase-fresh")
    make_offer(session, shop)
    lead = make_lead(session, status="matched", assigned_shop_id=shop.id,
                     shop_alert_sent_at=datetime.now(timezone.utc) - timedelta(minutes=10))
    session.flush()
    body = relay.queue(session, "hamilton")
    item = next(i for i in body["awaiting_shop"] if i["reference"] == str(lead.id)[:8].upper())
    assert item["chase"] is False
    assert not body["next_action"].startswith("Call")


def test_an_assigned_but_never_asked_lead_says_what_to_do(client, session):
    shop = make_shop(session, slug="never-asked")
    make_offer(session, shop)
    lead = make_lead(session, status="matched", assigned_shop_id=shop.id)
    session.flush()
    body = relay.queue(session, "hamilton")
    item = next(i for i in body["awaiting_shop"] if i["reference"] == str(lead.id)[:8].upper())
    assert item["chase"] is False
    assert item["asked_at"] is None
    assert item["shop_name"] == shop.name
    assert "never asked" in item["why_now"]


def test_the_queue_is_read_only(client, session):
    shop = make_shop(session, slug="queue-readonly")
    make_offer(session, shop)
    lead = make_lead(session)
    session.flush()
    before = (lead.status, lead.assigned_shop_id, lead.shop_alert_sent_at)
    client.get("/api/admin/relay/queue", headers=ADMIN)
    session.refresh(lead)
    assert (lead.status, lead.assigned_shop_id, lead.shop_alert_sent_at) == before


def test_the_ask_message_is_one_copy_however_it_is_sent(client, session):
    shop = make_shop(session, slug="ask-message")
    make_offer(session, shop)
    lead = make_lead(session)
    session.flush()
    body = client.get(f"/api/admin/leads/{lead.id}/ask-message", headers=ADMIN,
                      params={"shop_id": str(shop.id)}).json()
    assert body["shop_name"] == shop.name
    assert "Can you confirm three things" in body["text"]
    assert "driver@example.com" not in body["text"]  # nothing about the driver reaches the shop
    assert body["reference"] == str(lead.id)[:8].upper()


def test_an_unknown_city_is_a_404_not_an_empty_queue(client):
    assert client.get("/api/admin/relay/queue", params={"city": "atlantis"},
                      headers=ADMIN).status_code == 404


def test_the_queue_needs_the_admin_token(client):
    assert client.get("/api/admin/relay/queue").status_code == 401
