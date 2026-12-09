"""A shop's whole experience, from the link in its inbox to the receipt at the end of the week.

This is the counterpart to `test_relay_end_to_end.py`: that one follows the driver's request round the
loop, this one sits where the shop does. Every other shop test checks one endpoint with its own fixture;
what is missing is the order a real shop meets them in, because that is where the seams are - a link that
opens but does not remember, a fifth beat that never appears, a price that goes live to nobody, a tap
that confirms work already done, a switch that says one thing and stores another.

The path exercised here is the shop's own:

    POST /api/admin/shops/{id}/welcome         the link, sent while the owner is still on the phone
    GET  /api/shop/{token}                     the page opens and says what needs doing
    GET  /api/shop/{token}/start               the four beats: numbers, price, weekly tap, what arrives
    POST /api/shop/{token}/profile             the details we wrote down at the counter, corrected
    POST /api/shop/{token}/numbers             its own two numbers
    POST /api/shop/{token}/step                resume where it stopped, never backwards
    POST /api/shop/{token}/offers              the first price, which goes live
    POST /api/shop/{token}/offers/{id}/confirm 'still this price this week', or a new one
    POST /api/shop/{token}/offers/confirm-all  the weekly ritual in one tap
    POST /api/shop/{token}/offers/{id}/pause   'we don't have this any more'
    POST /api/shop/{token}/quiet               the reminder switch
    GET  /api/public/shop-reply/{token}        the ask, opened from the email
    POST /api/public/shop-reply/{token}/answer the answer
    POST /api/access/shop                      'send me my link again' from the sign-in page

Nothing is mocked except delivery (`NOTIFY_TRANSPORT=console`), so every email is asserted on its words
and its recorded kind.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, Lead, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"
# One active price per size, tier and condition - so a shop's second price needs its own size.
SIZES = [SIZE, "215/65R16", "225/45R17", "235/40R18"]
SHARED = "shop-journey-token"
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


def signed_shop(session, status="onboarding", capacity=None, email=None, phone=None, address=None,
                contact=None, offers=0, confirmed_days_ago=None):
    """A shop exactly as it comes off the phone: a name, a city, and nothing filled in yet."""
    shop = Shop(city_id=a_city(session).id, name="Barton Auto & Tire",
                slug=f"journey-{uuid.uuid4().hex[:8]}", status=status,
                install_capacity_per_day=capacity, email=email, phone=phone, address=address,
                counter_contact_name=contact, sells_used_tires=True,
                referral_fee_set_cents=4500, referral_fee_pair_cents=2250)
    session.add(shop)
    session.flush()
    now = datetime.now(timezone.utc)
    for index in range(offers):
        confirmed = now - timedelta(days=confirmed_days_ago or 0)
        size = SIZES[index % len(SIZES)]
        session.add(ShopOffer(
            shop_id=shop.id, package_type="set_of_4", tire_count=4, brand=f"Brand{index}",
            brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[size],
            price_all_in_cents=48000 + index * 2000, status="active",
            valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
            confirmed_at=confirmed, price_week_start=offer_rules.week_start(confirmed),
            confirmed_via="migration", includes_tires=True, includes_mounting=True,
            includes_balancing=True, includes_disposal=True, includes_taxes=True))
    session.flush()
    session.refresh(shop)
    return shop


def first_price_body(price="520.00"):
    return {"package_type": "set_of_4", "tire_size": SIZE, "brand": "Michelin",
            "brand_tier": "well_known", "tire_type": "all_season", "condition": "new",
            "price_all_in": price}


def driver_payload():
    return {
        "idempotency_key": str(uuid.uuid4()),
        "city": "hamilton",
        "need": "buy_4",
        "contact": {"first_name": "Dana", "phone": "(905) 555-0142", "email": "dana@example.com",
                    "preferred_contact_method": "email", "consent": True},
        "vehicle": {"year": "2018", "make": "Honda", "model": "Civic", "tire_size": SIZE},
        "preferences": {"priority": "lowest_price", "budget": "400_600", "urgency": "this_week"},
        "location": {"postal_code": "L8P 1A1", "radius": "25"},
    }


def test_a_shop_opens_its_link_fixes_the_details_and_puts_up_a_first_price(client, session):
    shop = signed_shop(session)
    token = intake.issue_token(session, shop)

    # 1. The link in the inbox opens. Nothing is filled in, so the page says what is missing rather than
    #    showing an empty list and a dead button.
    page = client.get(f"/api/shop/{token}")
    assert page.status_code == 200, page.text
    view = page.json()
    assert view["shop"]["name"] == "Barton Auto & Tire"
    assert view["offers"] == [] and view["summary"]["total"] == 0
    assert view["visibility"]["showing"] is False and view["visibility"]["reason"]
    assert view["shop"]["onboarding_step"] == 0

    # A link that was guessed or rotated answers 404, and says so in a shop's words.
    missing = client.get("/api/shop/not-a-real-token")
    assert missing.status_code == 404

    # 2. The four beats open with the profile as we wrote it down on the call - empty here, because this
    #    shop was signed before anyone captured the address.
    start = client.get(f"/api/shop/{token}/start").json()
    assert start["profile"]["has_email"] is False
    assert start["arithmetic"] is None, "the page invented arithmetic from numbers the shop never gave"
    assert start["last_step"] == 5 and start["onboarding_step"] == 0
    assert start["capacity"]["limit"] >= 1 and start["capacity"]["left"] == start["capacity"]["limit"]

    # 3. The shop corrects the four lines. The email is the only channel the product has, so filling it
    #    in has to change something real - here it is what makes the ask deliverable later.
    fixed = client.post(f"/api/shop/{token}/profile", json={
        "email": "counter@bartonauto.test", "phone": "(905) 555-0111",
        "address": "88 Barton St E, Hamilton", "contact_name": "Dee", "capacity": 3})
    assert fixed.status_code == 200, fixed.text
    assert fixed.json()["profile"]["has_email"] is True
    assert fixed.json()["onboarding_step"] == 1
    session.refresh(shop)
    assert shop.email == "counter@bartonauto.test" and shop.install_capacity_per_day == 3

    # A missing '@' is refused in words a shop can act on, not a 500.
    bad = client.post(f"/api/shop/{token}/profile", json={"email": "dee-at-barton"})
    assert bad.status_code == 422 and "does not look right" in bad.text

    # 4. Its own two numbers. Both are optional; given, they produce the arithmetic, from the shop's
    #    figures times the shop's own weeks - never a projection about what we will send.
    numbers = client.post(f"/api/shop/{token}/numbers", json={"avg_set": "180.00", "wanted_sets_week": 12})
    assert numbers.status_code == 200, numbers.text
    assert numbers.json()["avg_set_cents"] == 18000
    start = client.get(f"/api/shop/{token}/start").json()
    maths = start["arithmetic"]
    assert maths["sets_per_month"] == 48 and maths["monthly_work_cents"] == 864000
    assert maths["fee_if_all_came_cents"] == 4500 * 48
    assert "Only charged when a driver actually turns up" in maths["note"]

    # 5. The page remembers where the shop stopped, and reopening it on another phone cannot send it
    #    backwards in the beats (a lower step is ignored rather than applied).
    assert client.post(f"/api/shop/{token}/step", json={"step": 5}).json()["onboarding_step"] == 5
    assert client.post(f"/api/shop/{token}/step", json={"step": 2}).json()["onboarding_step"] == 5

    # 6. The first price. A shop that enters it on the phone has to see it appear, or "live in a minute"
    #    is false - so the opening price is active, confirmed and published, and the shop goes live.
    added = client.post(f"/api/shop/{token}/offers", json=first_price_body())
    assert added.status_code == 201, added.text
    assert added.json()["went_live"] is True
    assert added.json()["offer"]["state"] in ("live", "expiring")
    session.refresh(shop)
    assert shop.status == "active" and shop.went_live_at is not None
    assert shop.onboarding_step >= 3

    page = client.get(f"/api/shop/{token}").json()
    assert page["summary"]["live"] == 1
    assert page["visibility"]["showing"] is True
    assert page["week"]["asked"] == 0 and page["week"]["answered"] == 0

    # A second price is an addition to a live listing, so it waits for a person - the distinction the
    # onboarding plan makes, and the only reason a decimal point cannot reach a driver unchecked.
    second = client.post(f"/api/shop/{token}/offers",
                         json={**first_price_body("610.00"), "brand": "Continental"})
    assert second.status_code == 201
    assert second.json()["went_live"] is False
    assert second.json()["offer"]["state"] == "draft"
    page = client.get(f"/api/shop/{token}").json()
    assert page["summary"]["live"] == 1 and page["summary"]["drafts"] == 1


def test_the_weekly_tap_a_price_change_and_the_reminder_switch(client, session):
    # Two prices confirmed eight days ago: both need this week's tap. One draft and one paused price must
    # be left alone, and the count the shop reads must be the work the tap actually did.
    shop = signed_shop(session, status="active", capacity=3, email="counter@bartonauto.test",
                       offers=2, confirmed_days_ago=8)
    paused = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Paused",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=["245/45R19"],
        price_all_in_cents=47000, status="inactive",
        valid_from=datetime.now(timezone.utc) - timedelta(days=1),
        valid_until=datetime.now(timezone.utc) + timedelta(days=6),
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True)
    session.add(paused)
    session.flush()
    token = intake.issue_token(session, shop)

    page = client.get(f"/api/shop/{token}").json()
    assert page["summary"]["needs_confirmation"] == 2
    assert page["summary"]["total"] == 3 and page["summary"]["live"] == 0

    tap = client.post(f"/api/shop/{token}/offers/confirm-all")
    assert tap.status_code == 200, tap.text
    assert tap.json()["confirmed"] == 2
    assert tap.json()["skipped"] >= 1
    assert tap.json()["message"] == "2 prices confirmed for this week."

    # Nothing needs a tap now, and the second tap says so instead of re-stamping the week.
    again = client.post(f"/api/shop/{token}/offers/confirm-all").json()
    assert again["confirmed"] == 0 and again["message"] == "Nothing needed a tap this week."

    # A small change is the shop standing behind a new number: inside the band it reaches drivers now.
    offer = session.query(ShopOffer).filter_by(shop_id=shop.id, status="active").first()
    small = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={"price_all_in": "500.00"})
    assert small.status_code == 200, small.text
    assert small.json()["offer"]["price_all_in_cents"] == 50000
    assert "showing to drivers" in small.json()["message"]

    # A big jump is exactly the change a person should see first: it goes to draft, with a sentence that
    # says why rather than a silent hold.
    session.refresh(offer)
    big = client.post(f"/api/shop/{token}/offers/{offer.id}/confirm", json={"price_all_in": "900.00"})
    assert big.status_code == 200, big.text
    assert big.json()["offer"]["state"] == "draft"
    assert "we will check it" in big.json()["message"]

    # A price the shop no longer holds disappears from the site immediately.
    keep = session.query(ShopOffer).filter_by(shop_id=shop.id, status="active").first()
    gone = client.post(f"/api/shop/{token}/offers/{keep.id}/pause", json={"reason": "Sold the last set"})
    assert gone.status_code == 200 and gone.json()["offer"]["state"] == "paused"

    # Another shop's offer id is not confirmable, and the answer does not reveal whether it exists.
    stranger = signed_shop(session, status="active", capacity=3, offers=1)
    theirs = session.query(ShopOffer).filter_by(shop_id=stranger.id).first()
    denied = client.post(f"/api/shop/{token}/offers/{theirs.id}/confirm", json={})
    assert denied.status_code == 404 and "not on your list" in denied.text

    # The switch: off, then on. It changes reminders only, and the sentence says what stays.
    off = client.post(f"/api/shop/{token}/quiet", json={"opt_in": False})
    assert off.status_code == 200 and off.json()["nudge_opt_in"] is False
    assert "weekly numbers still arrive" in off.json()["message"]
    session.refresh(shop)
    assert shop.nudge_opt_in is False
    on = client.post(f"/api/shop/{token}/quiet", json={})
    assert on.json()["nudge_opt_in"] is True
    assert client.get(f"/api/shop/{token}").json()["shop"]["nudge_opt_in"] is True


def test_the_shop_is_asked_answers_and_sees_its_own_week(client, session):
    shop = signed_shop(session, status="active", capacity=3, email="counter@bartonauto.test",
                       phone="(905) 555-0111", address="88 Barton St E, Hamilton", contact="Dee",
                       offers=1, confirmed_days_ago=0)
    token = intake.issue_token(session, shop)

    # 1. The welcome email is sent while the owner is still on the phone, and carries the link itself -
    #    the operator should not have to copy it out of a screen and paste it into a text message.
    welcome = client.post(f"/api/admin/shops/{shop.id}/welcome", headers=ADMIN)
    assert welcome.status_code == 200, welcome.text
    assert "/shop/" in welcome.json()["intake_url"]
    recorded = session.query(EmailMessage).filter_by(kind="shop_welcome").one()
    assert recorded.status == "sent" and recorded.to_address == "counter@bartonauto.test"
    assert token in recorded.body

    # 2. A driver asks, the desk picks this shop, and the ask goes out through the wire.
    created = client.post("/api/public/leads", json=driver_payload())
    assert created.status_code == 201, created.text
    lead = session.query(Lead).order_by(Lead.created_at.desc()).first()
    lead_id = str(lead.id)
    assigned = client.post(f"/api/admin/leads/{lead_id}/assign",
                           json={"shop_id": str(shop.id)}, headers=ADMIN)
    assert assigned.status_code == 200, assigned.text
    asked = client.post(f"/api/admin/leads/{lead_id}/ask", headers=ADMIN)
    assert asked.status_code == 200, asked.text
    session.refresh(lead)
    ask_token = lead.ask_reply_token
    assert ask_token

    # The ask is on the shop's own page as one open request, with the set and the price it agreed - and
    # no way to see the driver.
    page = client.get(f"/api/shop/{token}").json()
    assert page["week"]["asked"] == 1 and page["week"]["answered"] == 0
    reply_page = client.get(f"/api/public/shop-reply/{ask_token}")
    assert reply_page.status_code == 200
    assert "dana@example.com" not in reply_page.text and "555-0142" not in reply_page.text

    # 3. The shop answers on its phone. The yes draws the driver's quote by itself, which is the promise
    #    the answer page makes in words.
    answered = client.post(f"/api/public/shop-reply/{ask_token}/answer",
                           json={"outcome": "confirmed", "window": "tomorrow_morning"})
    assert answered.status_code == 200, answered.text
    assert answered.json()["driver_notified"] is True

    page = client.get(f"/api/shop/{token}").json()
    assert page["week"]["asked"] == 1 and page["week"]["answered"] == 1
    assert page["week"]["open"] == 0

    # The same link answered twice cannot send a second quote: the page says it is already answered.
    twice = client.get(f"/api/public/shop-reply/{ask_token}").json()
    assert twice["can_answer"] is False

    # 4. The shop's receipt counts the conversation it just had, and owes nothing yet because nobody has
    #    turned up. The fee appears only when a driver actually comes.
    receipt = client.get(f"/api/admin/shops/{shop.id}/receipt", headers=ADMIN).json()
    assert receipt["asked"] == 1 and receipt["answered"] == 1
    assert receipt["outcomes"]["confirmed"] == 1
    assert receipt["quotes"]["written"] == 1
    assert receipt["installs"] == 0
    assert receipt["referral"]["owed_cents"] == 0
    assert receipt["shop_name"] == "Barton Auto & Tire"

    # 5. "Send me my link again", from the sign-in page. The answer is identical whether or not the
    #    address is known, and a known one gets the link it already had rather than a new one.
    found = client.post("/api/access/shop", json={"email": "counter@bartonauto.test"})
    assert found.status_code == 200, found.text
    assert set(found.json()) == {"ok", "transport", "message"}
    stranger = client.post("/api/access/shop", json={"email": "nobody@example.com"})
    assert set(stranger.json()) == set(found.json())
    assert found.json()["message"] == stranger.json()["message"]

    linked = session.query(EmailMessage).filter_by(kind="shop_link").all()
    assert linked and linked[-1].to_address == "counter@bartonauto.test"
    assert token in linked[-1].body


def test_the_publish_band_has_a_floor_and_a_ceiling_not_only_a_percentage():
    # The band decides whether a shop's own price change reaches a driver unread. A bare percentage is
    # the wrong shape at both ends of a price list: it polices a $99 pair harder than a $2,000 set of
    # four, and 20% of $2,400 is a $480 promise nobody looked at. These are the numbers, so a later
    # change to them has to argue with a test rather than slip through.
    assert intake.PRICE_SELF_PUBLISH_BAND == 0.20
    assert intake.PRICE_SELF_PUBLISH_FLOOR_CENTS == 2500
    assert intake.PRICE_SELF_PUBLISH_CEILING_CENTS == 30000

    # A rounding, whatever the percentage: $99 -> $124 is 25% and still nobody's business but the shop's.
    assert intake.inside_publish_band(9900, 12400) is True
    # One cent past the floor and it is a change, not a rounding: 26% on a cheap pair waits.
    assert intake.inside_publish_band(9900, 12500) is False

    # The ordinary case: a fifth up or down on a normal price.
    assert intake.inside_publish_band(20000, 24000) is True
    assert intake.inside_publish_band(20000, 16000) is True
    assert intake.inside_publish_band(20000, 24100) is False

    # The ceiling is what stops a percentage becoming a large unread promise.
    assert intake.inside_publish_band(200000, 230000) is True      # $300 exactly
    assert intake.inside_publish_band(200000, 230100) is False     # $301 of a $2,000 set
    assert intake.inside_publish_band(240000, 288000) is False     # 20% of $2,400 is $480: held

    # A dropped decimal in either direction waits, because both are promises a shop cannot keep.
    assert intake.inside_publish_band(120000, 12000) is False      # 1200.00 -> 120.00
    assert intake.inside_publish_band(120000, 1200000) is False    # 1200.00 -> 12000.00
    assert intake.inside_publish_band(0, 48000) is False           # no previous price to compare


def test_a_cheap_pair_may_move_twenty_percent_but_an_expensive_set_may_not(client, session):
    # The same percentage is a different amount of money at each end of the list, so the page has to
    # treat them differently: this is the wiring, not just the constant.
    shop = signed_shop(session, status="active", capacity=4, offers=2)
    token = intake.issue_token(session, shop)
    cheap, pricey = session.query(ShopOffer).filter_by(shop_id=shop.id).order_by(
        ShopOffer.price_all_in_cents).all()
    cheap.price_all_in_cents = 20000
    pricey.price_all_in_cents = 240000
    session.flush()

    # $200 -> $240 is the whole allowance and publishes.
    up = client.post(f"/api/shop/{token}/offers/{cheap.id}/confirm", json={"price_all_in": "240.00"})
    assert up.status_code == 200, up.text
    assert up.json()["offer"]["state"] == "live"
    assert "showing to drivers" in up.json()["message"]

    # $2,400 -> $2,880 is the same 20% and waits, because $480 is not a change anyone should publish
    # unread.
    held = client.post(f"/api/shop/{token}/offers/{pricey.id}/confirm", json={"price_all_in": "2880.00"})
    assert held.status_code == 200, held.text
    assert held.json()["offer"]["state"] == "draft"
    assert "we will check it" in held.json()["message"]
    assert held.json()["offer"]["price_all_in_cents"] == 288000
