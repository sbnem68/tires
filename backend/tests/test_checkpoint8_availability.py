"""Checkpoint 8: the availability conversation - ask a shop, record the answer, gate the booking.

The rules under test come from the product model in ROADMAP section 1a: a driver's request is the
gate, we never promise stock at display, and a booking is impossible until a shop has confirmed the
set is still there. Nothing here publishes an offer, contacts a driver or books anything.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import appointments  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

TOKEN = "availability-test-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
SIZE = "225/45R17"
APPOINTMENT = appointments.iso()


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
    monkeypatch.setenv("ADMIN_TOKEN", TOKEN)
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    notifications.reset_outbox()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()


def city(session, slug="ottawa"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, name="Signed Shop", status="onboarding", email="shop@example.com",
              city_slug="ottawa", capacity=None, used=True):
    shop = Shop(city_id=city(session, city_slug).id, name=name, slug=f"s-{uuid.uuid4().hex[:8]}",
                status=status, email=email, install_capacity_per_day=capacity, sells_used_tires=used)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, package="set_of_4", size=SIZE, price=52000, status="active",
               tire_type="all_season", condition="new", until_days=7):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type=package, tire_count=2 if package == "pair" else 4,
        brand="Toyo", brand_tier="well_known", tire_type=tire_type, condition=condition,
        tire_sizes=[size], price_all_in_cents=price, status=status,
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=until_days),
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, need="buy_4", size=SIZE, tire_type="all_season", city_slug="ottawa",
              **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.get("status", "new"),
        requested_city_id=city(session, city_slug).id, need_type=need, tire_size=size,
        tire_size_normalized=offer_rules.normalize_size(size), tire_type=tire_type,
        first_name="Dana", phone="+16135550142", email="dana@example.com",
        preferred_contact_method="text", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc),
    )
    session.add(lead)
    session.flush()
    return lead


def by_shop(data, name):
    """The preview seed also holds the demo partner, so candidate checks are scoped to our shop."""
    return [c for c in data["matches"] + data["near_misses"] if c["shop_name"] == name]


def state(client, lead):
    response = client.get(f"/api/admin/leads/{lead.id}/availability", headers=AUTH)
    assert response.status_code == 200, response.text
    return response.json()


def assign(client, lead, **body):
    return client.post(f"/api/admin/leads/{lead.id}/assign", headers=AUTH, json=body or None)


def ask(client, lead, **body):
    return client.post(f"/api/admin/leads/{lead.id}/ask", headers=AUTH, json=body or None)


def answer(client, lead, **body):
    return client.post(f"/api/admin/leads/{lead.id}/availability", headers=AUTH, json=body)


# --------------------------------------------------------------- what can be asked, and in what order


def test_a_signed_shop_can_be_asked_before_it_launches(client, session):
    """`onboarding` is a real partner: agreed prices exist, the shop just is not public yet."""
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    data = state(client, lead)["candidates"]
    assert data["count"] == 1
    assert data["matches"][0]["shop_name"] == "Signed Shop"
    assert data["matches"][0]["shop_status"] == "onboarding"
    assert data["matches"][0]["matches"] is True


def test_offers_from_another_city_are_never_offered(client, session):
    far = make_shop(session, name="Toronto Shop", city_slug="toronto")
    make_offer(session, far)
    lead = make_lead(session)
    data = state(client, lead)["candidates"]
    assert by_shop(data, "Toronto Shop") == []
    assert all(c["shop_name"] != "Toronto Shop" for c in data["matches"] + data["near_misses"])


def test_wrong_size_is_a_near_miss_not_a_match(client, session):
    shop = make_shop(session, name="Wrong Size Shop")
    make_offer(session, shop, size="205/55R16", price=40000)
    lead = make_lead(session)
    data = state(client, lead)["candidates"]
    mine = by_shop(data, "Wrong Size Shop")
    assert len(mine) == 1 and mine[0]["matches"] is False
    assert mine[0]["differences"] == ["Offer is 205/55R16, not 225/45R17."]
    assert all(c["shop_name"] != "Wrong Size Shop" for c in data["matches"])


def test_a_winter_request_is_not_answered_with_an_all_season_set(client, session):
    shop = make_shop(session, name="All Season Only")
    make_offer(session, shop, tire_type="all_season")
    lead = make_lead(session, tire_type="winter")
    data = state(client, lead)["candidates"]
    mine = by_shop(data, "All Season Only")
    assert mine and "all season" in mine[0]["differences"][0]
    assert all(c["shop_name"] != "All Season Only" for c in data["matches"])


def test_a_draft_offer_can_not_be_asked_about(client, session):
    shop = make_shop(session, name="Draft Only")
    make_offer(session, shop, status="draft")
    lead = make_lead(session)
    assert by_shop(state(client, lead)["candidates"], "Draft Only") == []
    response = assign(client, lead, shop_id=str(shop.id))
    assert response.status_code == 409
    assert "no agreed offer to check" in response.json()["detail"]


def test_the_cheapest_matching_offer_is_chosen_and_flagged_as_the_best_match(client, session):
    expensive = make_shop(session, name="Pricey")
    make_offer(session, expensive, price=78000)
    cheap = make_shop(session, name="Cheap")
    make_offer(session, cheap, price=44000)
    lead = make_lead(session)
    body = assign(client, lead).json()
    assert body["shop_name"] == "Cheap"
    assert body["reason"] == "best_match"
    assert body["reason_label"] == "closest agreed offer in the city"


def test_the_shop_the_driver_arrived_from_is_asked_first(client, session):
    other = make_shop(session, name="Other")
    make_offer(session, other, price=40000)
    linked = make_shop(session, name="Linked")
    make_offer(session, linked, price=90000)
    lead = make_lead(session)
    lead.shop_link_shop_id = linked.id
    lead.status = "new"
    session.flush()
    assert assign(client, lead).json()["shop_name"] == "Linked"
    assert lead.routing_reason == "shop_link"


def test_the_offer_the_driver_asked_about_is_asked_first(client, session):
    other = make_shop(session, name="Other")
    make_offer(session, other, price=30000)
    picked = make_shop(session, name="Picked")
    offer = make_offer(session, picked, price=88000)
    lead = make_lead(session)
    lead.selected_offer_id = offer.id
    lead.selected_offer_snapshot = {"shop_name": "Picked", "price_all_in_cents": 88000}
    session.flush()
    assert assign(client, lead).json()["shop_name"] == "Picked"
    assert lead.routing_reason == "selected_offer"


def test_a_changeover_request_has_nothing_to_check(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session, need="changeover")
    data = state(client, lead)["candidates"]
    assert data["count"] == 0
    assert "not a tire purchase" in data["reason"]
    assert assign(client, lead).status_code == 409


# --------------------------------------------------------------------------------- choosing the shop


def test_assigning_moves_a_new_lead_to_matched_and_records_why(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    lead = make_lead(session)
    response = assign(client, lead)
    assert response.status_code == 200, response.text
    session.refresh(lead)
    assert lead.status == "matched" and lead.assigned_shop_id == shop.id
    assert lead.routing_reason == "best_match"
    event = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="shop_assigned").one()
    assert event.payload["offer_id"] == str(offer.id)
    assert event.payload["price_all_in_cents"] == offer.price_all_in_cents


def test_a_shop_in_another_city_can_not_be_assigned(client, session):
    far = make_shop(session, name="Toronto Shop", city_slug="toronto")
    make_offer(session, far)
    make_offer(session, make_shop(session, name="Local"))
    lead = make_lead(session)
    response = assign(client, lead, shop_id=str(far.id))
    assert response.status_code == 409
    assert "does not install in Ottawa" in response.json()["detail"]


def test_a_shop_that_has_not_signed_can_not_be_assigned(client, session):
    paused = make_shop(session, name="Paused Shop", status="paused")
    make_offer(session, paused)
    lead = make_lead(session)
    response = assign(client, lead, shop_id=str(paused.id))
    assert response.status_code == 409
    assert "has not signed yet" in response.json()["detail"]


def test_a_shop_with_no_agreed_offer_has_nothing_to_check(client, session):
    empty = make_shop(session, name="Fresh Sign Up")
    make_offer(session, make_shop(session, name="Has Prices"))
    lead = make_lead(session)
    response = assign(client, lead, shop_id=str(empty.id))
    assert response.status_code == 409
    assert "no agreed offer to check" in response.json()["detail"]


def test_assigning_an_unknown_shop_is_a_clean_404(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assert assign(client, lead, shop_id=str(uuid.uuid4())).status_code == 404


def test_a_closed_lead_can_not_be_routed(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session, status="lost")
    response = assign(client, lead)
    assert response.status_code == 409
    assert "closed" in response.json()["detail"]


def test_a_confirmed_lead_can_not_be_quietly_reassigned(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    answer(client, lead, outcome="confirmed", price_all_in_cents=54000)
    response = assign(client, lead)
    assert response.status_code == 409
    assert "already confirmed availability" in response.json()["detail"]


# ---------------------------------------------------------------------------------------- asking


def test_asking_sends_the_shop_one_message_with_no_driver_details_in_it(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    assign(client, lead)
    response = ask(client, lead)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["transport"] == "console"
    assert len(notifications.OUTBOX) == 1
    sent = notifications.OUTBOX[0]
    assert sent["to"] == "shop@example.com"
    text = sent["body"]
    assert "a set of four (4 tires)" in text
    assert "a set of four (4 tires) - Toyo 225/45R17, $520.00 all-in" in text
    assert "Tire size: 225/45R17" in text
    assert "3. Your best appointment time in the next few days." in text
    assert text.rstrip().endswith("Tires4Today") and "\nSam\n" in text
    # The shop reads the request, never the driver.
    assert "Dana" not in text and "+16135550142" not in text and "dana@example.com" not in text
    session.refresh(lead)
    assert lead.shop_alert_sent_at is not None
    assert session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="shop_alert_sent").count() == 1


def test_asking_without_an_assignment_is_refused(client, session):
    lead = make_lead(session)
    response = ask(client, lead)
    assert response.status_code == 409
    assert "Assign a shop before asking" in response.json()["detail"]


def test_a_shop_with_no_email_says_so_instead_of_failing_silently(client, session):
    shop = make_shop(session, email=None)
    make_offer(session, shop)
    lead = make_lead(session)
    assign(client, lead)
    response = ask(client, lead)
    assert response.status_code == 409
    assert "Add an email address for Signed Shop" in response.json()["detail"]


def test_a_phone_call_counts_as_asking(client, session):
    shop = make_shop(session, email=None)
    make_offer(session, shop)
    lead = make_lead(session)
    assign(client, lead)
    response = ask(client, lead, how="phone")
    assert response.status_code == 200, response.text
    assert response.json()["how"] == "phone"
    session.refresh(lead)
    assert lead.shop_alert_sent_at is not None
    events = [e.event_type for e in session.query(LeadEvent).filter_by(lead_id=lead.id).all()]
    assert "shop_asked_by_operator" in events


def test_a_failed_send_is_recorded_on_the_lead_and_reported(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "none")
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    assign(client, lead)
    response = ask(client, lead)
    assert response.status_code == 502
    assert "did not send" in response.json()["detail"]
    session.refresh(lead)
    assert lead.shop_alert_sent_at is None
    failed = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="shop_alert_failed").one()
    assert failed.payload["to"] == "shop@example.com"


# ------------------------------------------------------------------------------------- the answer


def test_an_answer_can_not_be_recorded_before_the_shop_was_asked(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    response = answer(client, lead, outcome="confirmed", price_all_in_cents=52000)
    assert response.status_code == 409
    assert "Ask Signed Shop first" in response.json()["detail"]


def test_a_confirmation_needs_the_all_in_price(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    response = answer(client, lead, outcome="confirmed")
    assert response.status_code == 422
    assert "all-in installed price" in response.json()["detail"]


def test_a_confirmed_answer_unlocks_the_booking_gate(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    assert state(client, lead)["can_book"] is False
    response = answer(client, lead, outcome="confirmed", price_all_in_cents=56000,
                      appointment_at=APPOINTMENT)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["can_book"] is True and body["booking_blocked"] is None
    assert body["confirmation"]["price_all_in_cents"] == 56000
    assert body["confirmation"]["appointment_at"].startswith(APPOINTMENT[:16])
    session.refresh(lead)
    assert lead.shop_confirmed_at is not None
    # The yes draws its own quote now (AG-0038): the driver should not wait for an operator to
    # retype a price the shop just confirmed.
    assert lead.status == "quoted"
    assert body["auto_quote"]["quoted"] is True
    assert body["auto_quote"]["sent"] is True  # console transport in tests


def test_a_booking_is_blocked_before_any_shop_is_asked(client, session):
    lead = make_lead(session)
    body = state(client, lead)
    assert body["can_book"] is False
    assert body["booking_blocked"] == "No shop has been asked yet."


def test_an_alternative_needs_to_say_what_it_is(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    response = answer(client, lead, outcome="alternative")
    assert response.status_code == 422
    assert "what the shop offered instead" in response.json()["detail"]


def test_a_gone_set_is_recorded_without_confirming_anything(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    body = answer(client, lead, outcome="unavailable", note="Sold this morning.").json()
    assert body["can_book"] is False
    assert body["confirmation"]["outcome"] == "unavailable"
    assert body["confirmed_at"] is None
    types = [e["type"] for e in body["events"]]
    assert "shop_availability_gone" in types


def test_no_answer_only_records_the_attempt(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    body = answer(client, lead, outcome="no_answer").json()
    assert body["can_book"] is False
    assert "shop_did_not_answer" in [e["type"] for e in body["events"]]


def test_an_outcome_must_be_one_of_the_four(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    response = answer(client, lead, outcome="maybe")
    assert response.status_code == 422
    assert "Outcome must be one of" in response.json()["detail"]


def test_availability_can_not_be_confirmed_twice(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    answer(client, lead, outcome="confirmed", price_all_in_cents=52000)
    response = answer(client, lead, outcome="confirmed", price_all_in_cents=52000)
    assert response.status_code == 409
    assert "already confirmed" in response.json()["detail"]


def test_an_impossible_price_is_refused(client, session):
    make_offer(session, make_shop(session))
    lead = make_lead(session)
    assign(client, lead)
    ask(client, lead)
    assert answer(client, lead, outcome="confirmed", price_all_in_cents=0).status_code == 422
    assert answer(client, lead, outcome="confirmed", price_all_in_cents=5_000_000).status_code == 422


# ------------------------------------------------------------------- the public gate stays intact


def test_a_signed_shop_can_agree_offers_without_becoming_public(client, session):
    """Part one of the model: agree the prices, then ask privately. Visibility is a separate gate."""
    shop = make_shop(session, name="Agreed Shop", capacity=None)
    offer = make_offer(session, shop)
    assert set(offer_rules.why_not_public(session, offer)) == {
        "Shop is not active yet (status: onboarding).", "Shop has no install capacity."}
    public = client.get("/api/public/offers", params={"city": "ottawa", "need": "buy_4_tires",
                                                      "size": SIZE}).json()
    assert all(o["id"] != str(offer.id) for o in public["offers"])


def test_the_admin_routes_require_the_token(client, session):
    lead = make_lead(session)
    assert client.get(f"/api/admin/leads/{lead.id}/availability").status_code == 401
    for path in ("assign", "ask", "availability"):
        assert client.post(f"/api/admin/leads/{lead.id}/{path}", json={}).status_code == 401


def test_an_unknown_lead_is_a_clean_404(client):
    missing = uuid.uuid4()
    assert client.get(f"/api/admin/leads/{missing}/availability", headers=AUTH).status_code == 404
    assert client.post(f"/api/admin/leads/{missing}/assign", headers=AUTH, json={}).status_code == 404


# ------------------------------------------------------------------------------- the message itself


def test_the_shop_is_told_the_tire_count_in_words_it_cannot_misread():
    """A shop reading "set" alone has to guess. Every message names the count."""
    shop = Shop(name="Bytown Commercial Tires", slug="bytown")
    pair = ShopOffer(brand="Goodyear", package_type="pair", tire_count=2,
                     tire_sizes=["205/55R16"], price_all_in_cents=24000, condition="new")
    pair_lead = Lead(need_type="buy_2", tire_size="205/55R16", tire_type="all_season",
                     budget="200_400", urgency="this_week")
    text = routing.shop_alert_text(pair_lead, shop, "Hamilton", pair)
    assert "asking about a pair (2 tires) we have listed with you" in text
    assert "- Tires: a pair (2 tires) - Goodyear 205/55R16, $240.00 all-in" in text

    four_lead = Lead(need_type="buy_4", tire_size="205/55R16", tire_type="all_season",
                     budget="400_600", urgency="this_week")
    text = routing.shop_alert_text(four_lead, shop, "Hamilton", None)
    assert "4 tires (no price agreed yet)" in text
    assert "Timing: this week" in text


def test_the_shop_message_names_the_set_the_budget_and_the_timing():
    shop = Shop(name="Bytown Commercial Tires", slug="bytown")
    lead = Lead(need_type="buy_2", tire_size="205/55R16", tire_type="winter", budget="400_600",
                urgency="this_week")
    text = routing.shop_alert_text(lead, shop, "Ottawa", None)
    assert "No agreed offer on file - please price this request" in text
    assert "Pair" not in text  # there is no offer to describe, and none is invented
    assert "Budget: $400-$600" in text
    assert "Timing: this week" in text
    assert "Reply STOP" in text
