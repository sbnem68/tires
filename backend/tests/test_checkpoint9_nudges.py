"""The three reminders, and the rules that decide a shop hears nothing.

`PROPOSAL_SHOP_NUDGES.md` designed five triggers. Two are deliberately not built here - `onboarded` is
already `emails.shop_welcome` (AG-0076), and `weekly_confirm` belongs inside the weekly receipt rather than
in a second email - so what is pinned below is the three that describe a fact the database holds and no
email has said yet.

The tests read like the rules, in the order the proposal states them: the trigger fires, it fires once, a
shop that has acted is never mailed, a shop with the switch off is never mailed, a demo shop is never
mailed, and every decision lands in `shop_nudges` with its reason. The failure modes that matter are all
silent ones - a cron that mails the same shop every morning, or a shop told a driver is waiting when the
driver has been answered - so each one is a test rather than a comment.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import notifications  # noqa: E402
import nudges  # noqa: E402
import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, Lead, Shop, ShopNudge, ShopOffer  # noqa: E402

SIZE = "205/55R16"
ADMIN = {"Authorization": "Bearer nudge-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "nudge-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def clean_outbox():
    notifications.reset_outbox()
    yield
    notifications.reset_outbox()


def make_shop(session, name=None, status="onboarding", email="shop@example.com", age_days=0,
              opt_in=True, is_demo=False, address="12 Main St W", capacity=4, **kw):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=name or f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status=status, email=email, address=address,
                install_capacity_per_day=capacity, sells_used_tires=True, nudge_opt_in=opt_in,
                is_demo=is_demo, **kw)
    session.add(shop)
    session.flush()
    if age_days:
        # created_at is a server default, so age the row the way time would have.
        shop.created_at = datetime.now(timezone.utc) - timedelta(days=age_days)
        session.flush()
    return shop


def make_offer(session, shop, cents=52000, confirmed_days_ago=0, status="active"):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status=status,
        valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=now - timedelta(days=confirmed_days_ago),
        price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, shop, hours_asked=10, confirmed=False, status="new", size=SIZE):
    city = session.query(City).filter_by(slug="hamilton").one()
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=status, requested_city_id=city.id, need_type="buy_4",
        tire_size=size, tire_size_normalized=size, tire_type="all_season", urgency="this_week",
        budget="400_600", email="driver@example.com", first_name="Dana", phone="9055550142",
        preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.", consent_at=now,
        assigned_shop_id=shop.id, shop_alert_sent_at=now - timedelta(hours=hours_asked),
        shop_confirmed_at=now if confirmed else None,
    )
    session.add(lead)
    session.flush()
    return lead


def rows(session, shop=None, kind=None):
    query = select(ShopNudge)
    if shop is not None:
        query = query.where(ShopNudge.shop_id == shop.id)
    if kind is not None:
        query = query.where(ShopNudge.kind == kind)
    return session.scalars(query.order_by(ShopNudge.created_at)).all()


def emails_for(session, shop):
    return session.scalars(select(EmailMessage).where(EmailMessage.shop_id == shop.id)).all()


def only(plan, shop):
    """The one due entry for a shop, or None - so a test says which shop it is talking about."""
    return next((d for d in plan["due"] if d["shop_id"] == str(shop.id)), None)


def why(plan, shop):
    for item in plan["skipped"]:
        if item["shop_id"] == str(shop.id):
            return item["reason"]
    return None


# --------------------------------------------------------------------------- first price missing

def test_a_shop_with_no_price_hears_once_after_two_days(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, age_days=3)
    intake.issue_token(session, shop)
    session.flush()

    plan = nudges.nudges_due(session)
    entry = only(plan, shop)
    assert entry["kind"] == "first_price_missing"
    assert entry["payload"]["days_since_signup"] >= 2
    assert "one price is enough" in entry["subject"].lower()
    assert intake.intake_url(shop) in entry["link"]

    result = nudges.run_nudges(session, confirm=True)
    assert result["sent_count"] == 1
    stored = rows(session, shop, "first_price_missing")
    assert len(stored) == 1
    assert stored[0].outcome == "sent"
    body = emails_for(session, shop)[0].body
    assert intake.intake_url(shop) in body
    # The honest consequence, not a threat: nothing of theirs can show yet.
    assert "nothing of yours can appear" in body


def test_a_new_shop_is_left_alone_for_the_first_two_days(session):
    shop = make_shop(session, age_days=0)
    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None
    assert why(plan, shop) == "nothing waiting on this shop"


def test_one_price_ends_the_missing_price_email_for_good(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, age_days=10)
    make_offer(session, shop)

    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None


def test_the_second_run_does_not_send_the_same_email_again(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, age_days=3)
    nudges.run_nudges(session, confirm=True)
    assert len(rows(session, shop)) == 1

    again = nudges.run_nudges(session, confirm=True)
    assert again["sent_count"] == 0
    assert len(rows(session, shop)) == 1
    assert len(emails_for(session, shop)) == 1


# --------------------------------------------------------------------------- a driver waiting

def test_a_waiting_driver_is_named_when_their_price_has_lapsed(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, status="active")
    make_offer(session, shop, confirmed_days_ago=20)  # stale: no longer showing
    lead = make_lead(session, shop, hours_asked=10)
    intake.issue_token(session, shop)
    session.flush()

    entry = only(nudges.nudges_due(session), shop)
    assert entry["kind"] == "request_waiting"
    assert entry["payload"]["tire_size"] == SIZE
    assert entry["payload"]["lead_id"] == str(lead.id)
    assert entry["payload"]["hours_waiting"] >= 6
    assert SIZE in entry["subject"]


def test_a_driver_waiting_on_a_price_that_still_shows_is_not_an_email(session):
    # Nothing is broken, so there is nothing to ask the shop for. This is the rule that keeps the whole
    # system from feeling like nagging.
    shop = make_shop(session, status="active")
    make_offer(session, shop, confirmed_days_ago=0)
    make_lead(session, shop, hours_asked=10)

    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None


def test_a_shop_that_already_answered_the_driver_hears_nothing(session):
    shop = make_shop(session, status="active")
    make_offer(session, shop, confirmed_days_ago=20)
    make_lead(session, shop, hours_asked=10, confirmed=True)

    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None


def test_the_same_waiting_driver_is_not_mentioned_twice(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, status="active")
    make_offer(session, shop, confirmed_days_ago=20)
    make_lead(session, shop, hours_asked=10)

    nudges.run_nudges(session, confirm=True)
    assert len(emails_for(session, shop)) == 1

    # Two days later the price is still lapsed and the driver is still unanswered. One email was enough.
    later = datetime.now(timezone.utc) + timedelta(days=2)
    plan = nudges.nudges_due(session, later)
    assert only(plan, shop) is None
    assert "nothing waiting on this shop" == why(plan, shop)


def test_a_waiting_driver_outranks_a_tidy_up(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, status="active")
    make_offer(session, shop, confirmed_days_ago=40)
    make_lead(session, shop, hours_asked=30)

    entry = only(nudges.nudges_due(session), shop)
    assert entry["kind"] == "request_waiting"


# --------------------------------------------------------------------------- dormant

def test_a_shop_quiet_for_three_weeks_hears_once(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, status="active", age_days=60)
    offer = make_offer(session, shop, confirmed_days_ago=30)
    offer.updated_at = datetime.now(timezone.utc) - timedelta(days=30)
    shop.intake_last_seen_at = datetime.now(timezone.utc) - timedelta(days=30)
    session.flush()

    entry = only(nudges.nudges_due(session), shop)
    assert entry["kind"] == "dormant"
    assert entry["payload"]["days_quiet"] >= 21

    nudges.run_nudges(session, confirm=True)
    body = emails_for(session, shop)[0].body
    assert "stopped showing" in body
    # The exit is in the email, not hidden: one word, nothing owed.
    assert "take it down" in body


def test_a_shop_that_put_a_price_up_yesterday_is_not_dormant(session):
    shop = make_shop(session, status="active", age_days=60)
    make_offer(session, shop, confirmed_days_ago=1)
    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None


def test_a_shop_with_no_prices_is_never_called_dormant(session):
    # That case belongs to first_price_missing; sending both would be two emails about one fact.
    shop = make_shop(session, age_days=40)
    plan = nudges.nudges_due(session)
    entry = only(plan, shop)
    assert entry["kind"] == "first_price_missing"


# --------------------------------------------------------------------------- who never hears from us

def test_a_shop_with_reminders_off_gets_nothing(session):
    shop = make_shop(session, age_days=10, opt_in=False)
    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None
    assert why(plan, shop) == "reminders are switched off"


def test_a_demo_shop_is_never_mailed(session):
    shop = make_shop(session, age_days=25, is_demo=True)
    plan = nudges.nudges_due(session)
    assert only(plan, shop) is None
    assert why(plan, shop) == "demo shop"


def test_a_shop_with_no_address_or_no_longer_running_gets_nothing(session):
    quiet = make_shop(session, age_days=10, email=None)
    gone = make_shop(session, age_days=10, status="paused")
    plan = nudges.nudges_due(session)
    assert why(plan, quiet) == "no email address"
    assert why(plan, gone) == "status is paused"


def test_a_sent_nudge_quiets_the_shop_for_the_rest_of_the_day(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, age_days=3)
    nudges.run_nudges(session, confirm=True)

    later_same_day = datetime.now(timezone.utc) + timedelta(hours=2)
    plan = nudges.nudges_due(session, later_same_day)
    assert only(plan, shop) is None
    assert "already nudged" in why(plan, shop)


# --------------------------------------------------------------------------- the preview is free

def test_the_preview_sends_nothing_and_writes_nothing(session):
    shop = make_shop(session, age_days=5)
    plan = nudges.run_nudges(session, confirm=False)
    assert plan["confirmed"] is False
    assert shop.name in [d["shop_name"] for d in plan["due"]]
    assert rows(session, shop) == []
    assert emails_for(session, shop) == []


def test_a_stop_reply_is_honoured_at_once_and_recorded(session):
    shop = make_shop(session, age_days=10)
    man = make_shop(session, age_days=10)
    nudges.suppress(session, man)

    plan = nudges.nudges_due(session)
    assert only(plan, man) is None
    assert man.nudge_opt_in is False
    stored = rows(session, man, "dormant")
    assert stored[0].outcome == "suppressed"


# --------------------------------------------------------------------------- the desk's routes

def test_the_desk_can_preview_and_then_run(client, session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, age_days=4)

    preview = client.get("/api/admin/nudges/due", headers=ADMIN)
    assert preview.status_code == 200, preview.text
    assert any(d["shop_id"] == str(shop.id) for d in preview.json()["due"])
    assert rows(session, shop) == []

    sent = client.post("/api/admin/nudges/run?confirm=true", headers=ADMIN)
    assert sent.status_code == 200, sent.text
    assert sent.json()["sent_count"] >= 1
    assert len(rows(session, shop)) == 1


def test_the_recent_list_says_why_rather_than_only_what(session, monkeypatch):
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    shop = make_shop(session, age_days=4)
    nudges.run_nudges(session, confirm=True)

    listed = nudges.recent(session, 5)
    assert listed and listed[0]["shop_id"] == str(shop.id)
    assert listed[0]["kind"] == "first_price_missing"
    assert listed[0]["outcome"] == "sent"
    assert listed[0]["subject"]
