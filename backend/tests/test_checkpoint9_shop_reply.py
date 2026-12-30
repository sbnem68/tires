"""The shop's answer, in one tap.

The ask email was already complete except for a way to answer it. These tests hold the two things
that make the links safe to send: they can only record an answer (never a price on the site, a
message to a driver or a booking), and opening one answers nothing, because the mail scanner opens it
before the shop does.

The rules being reused are the operator's own (`routing.record_answer`): a confirmation needs a real
price, a different set needs a sentence, and an answer already recorded is not overwritten by a tap.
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

import notifications  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
import shop_reply  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"
ADMIN = {"Authorization": "Bearer reply-test-token"}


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
    monkeypatch.setenv("ADMIN_TOKEN", "reply-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email=email)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin",
        brand_tier="well_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=cents, status="active", valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6), confirmed_at=now,
        price_week_start=now - timedelta(days=now.weekday()), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.pop("status", "new"),
        requested_city_id=city(session).id, need_type="buy_4",
        tire_size=kw.pop("tire_size", SIZE),
        tire_size_normalized=kw.pop("tire_size_normalized", SIZE),
        tire_type="all_season", urgency="this_week",
        budget="400_600", email="driver@example.com", first_name="Dana",
        phone="9055550142", preferred_contact_method="email", consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def asked_lead(session, **kw):
    """A shop with a price, a lead, and the ask actually sent - the only state with a live link."""
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session, **kw)
    routing.assign(session, lead)
    routing.send_alert(session, lead)
    session.flush()
    return shop, lead


def state(client, token):
    return client.get(f"/api/public/shop-reply/{token}")


# --------------------------------------------------------------------------- the email

def test_the_ask_carries_three_links_and_one_token(client, session):
    shop, lead = asked_lead(session)
    assert lead.ask_reply_token

    message = [m for m in notifications.OUTBOX if m["to"] == shop.email][-1]["body"]
    base = f"https://tires4today.test/r/{lead.ask_reply_token}"
    assert f"{base}?choice=yes" in message
    assert f"{base}?choice=change" in message
    assert f"{base}?choice=gone" in message
    # The link is a credential: it must not be written into the audit trail.
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    assert all(lead.ask_reply_token not in str(e.payload) for e in events)


def test_without_a_public_url_the_ask_still_asks(client, session, monkeypatch):
    monkeypatch.delenv("PUBLIC_APP_URL", raising=False)
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    body = routing.shop_alert_text(lead, shop, "Hamilton", routing._lead_offer(session, lead, shop),
                                   reply_links={})
    assert "reply to this email" in body.lower()
    assert "/r/" not in body


def test_a_lead_nobody_asked_has_no_link(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session)
    routing.assign(session, lead)
    session.flush()
    assert lead.ask_reply_token is None
    assert state(client, "x" * 32).status_code == 404


# --------------------------------------------------------------------------- what the shop sees

def test_the_page_names_the_set_and_never_the_driver(client, session):
    shop, lead = asked_lead(session)
    body = state(client, lead.ask_reply_token).json()
    assert body["offer"]["price_display"] == "$520.00 all in"
    assert "Michelin" in body["offer"]["label"]
    assert body["request"]["tire_size"] == SIZE
    assert [c["outcome"] for c in body["choices"]] == ["confirmed", "alternative", "unavailable"]
    flat = str(body)
    for secret in ("Dana", "9055550142", "driver@example.com"):
        assert secret not in flat


def test_the_ask_names_the_vehicle_so_the_shop_can_check_fitment(client, session):
    shop = make_shop(session)
    make_offer(session, shop)
    lead = make_lead(session, vehicle_year=2018, vehicle_make="Honda", vehicle_model="Civic",
                     vehicle_trim="LX", tire_size_source="manual")
    routing.assign(session, lead)
    routing.send_alert(session, lead)
    session.flush()

    message = [m for m in notifications.OUTBOX if m["to"] == shop.email][-1]["body"]
    assert "- Vehicle: 2018 Honda Civic LX" in message
    # The size is the driver's own typing, which is the one worth a glance before ordering.
    assert "worth a glance" in message

    body = state(client, lead.ask_reply_token).json()
    assert body["request"]["vehicle"] == "2018 Honda Civic LX"
    assert body["request"]["tire_size_source"] == "manual"


def test_the_ask_says_what_the_all_in_price_covers(client, session):
    shop, lead = asked_lead(session)
    message = [m for m in notifications.OUTBOX if m["to"] == shop.email][-1]["body"]
    assert "nothing added at the counter" in message
    assert "taxes" in message

    body = state(client, lead.ask_reply_token).json()
    assert "nothing added at the counter" in body["offer"]["all_in"]


def test_the_all_in_sentence_names_anything_left_out():
    # An active offer must carry all five flags, so this is the shape a legacy or hand-edited row
    # would have. The sentence must say so rather than claim everything is covered.
    from types import SimpleNamespace

    legacy = SimpleNamespace(includes_tires=True, includes_mounting=True, includes_balancing=True,
                             includes_disposal=False, includes_taxes=True)
    text = routing.all_in_text(legacy)
    assert "nothing added at the counter" in text
    assert "Not included: taking the old tires away" in text


def test_a_lead_with_no_vehicle_still_asks_cleanly(client, session):
    shop, lead = asked_lead(session)
    message = [m for m in notifications.OUTBOX if m["to"] == shop.email][-1]["body"]
    assert "- Vehicle: not given" in message
    assert "worth a glance" not in message
    assert state(client, lead.ask_reply_token).json()["request"]["vehicle"] == ""


def test_an_unknown_link_is_not_a_lead(client):
    response = state(client, "nope-nope-nope-nope-nope")
    assert response.status_code == 404
    assert "not valid" in response.json()["detail"]


# --------------------------------------------------------------------------- the three answers

def test_yes_confirms_at_the_listed_price_and_names_the_shop_as_the_actor(client, session):
    shop, lead = asked_lead(session)
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "confirmed"})
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "answered"
    assert response.json()["answer"]["counts_as_confirmation"] is True

    session.expire(lead)
    assert lead.shop_confirmed_at is not None
    assert lead.shop_confirmation["price_all_in_cents"] == 52000
    event = session.scalars(select(LeadEvent).where(
        LeadEvent.lead_id == lead.id,
        LeadEvent.event_type == "shop_availability_confirmed")).one()
    assert event.actor == "shop"


def _shop_clock(value):
    """A stored timestamp read on the shop's own clock, so that two of them compare as dates."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(shop_reply.SHOP_TZ)


def test_a_yes_can_carry_a_time_and_the_driver_gets_a_real_date(client, session):
    shop, lead = asked_lead(session)
    # "Tomorrow morning" must become a date at the moment it is picked, not a word that drifts.
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "confirmed", "window": "tomorrow_morning"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["answer"]["window"].endswith("morning")

    session.expire(lead)
    assert lead.shop_confirmation["window"] == "tomorrow_morning"
    assert lead.shop_confirmation["appointment_at"]
    quote = session.scalars(select(Quote).where(Quote.lead_id == lead.id)).one()
    assert quote.appointment_at is not None
    # Both sides are read on the shop's clock, which is the clock the window was picked on. Stripping
    # each value to its own date compares a Toronto date against a UTC one, so this failed through the
    # Toronto evening, when UTC had already rolled over to the local tomorrow (AG-0132, AG-0133).
    assert _shop_clock(quote.appointment_at).date() > _shop_clock(lead.shop_confirmed_at).date()


def test_a_time_is_optional_and_only_an_offered_one_is_accepted(client, session):
    shop, lead = asked_lead(session)
    assert state(client, lead.ask_reply_token).json()["windows"]
    refused = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                          json={"outcome": "confirmed", "window": "sunday_brunch"})
    assert refused.status_code == 422
    assert "already passed" in refused.json()["detail"]
    # With no window at all the yes is still the whole answer.
    ok = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                     json={"outcome": "confirmed"})
    assert ok.status_code == 200, ok.text
    assert ok.json()["answer"]["window"] is None


def test_a_time_cannot_be_attached_to_a_gone(client, session):
    shop, lead = asked_lead(session)
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "unavailable", "window": "tomorrow_morning"})
    assert response.status_code == 422
    assert "only goes with the yes" in response.json()["detail"]


def test_windows_that_have_passed_are_not_offered():
    # At 4pm the morning is gone, so the page must not show it.
    from datetime import datetime, timezone
    from zoneinfo import ZoneInfo

    late = datetime(2026, 12, 9, 16, 0, tzinfo=ZoneInfo("America/Toronto"))
    keys = [item["key"] for item in shop_reply.offered_windows(late)]
    assert keys == ["tomorrow_morning", "tomorrow_afternoon"]


def test_the_second_tap_writes_nothing(client, session):
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 200
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 200
    events = session.scalars(select(LeadEvent).where(
        LeadEvent.lead_id == lead.id,
        LeadEvent.event_type == "shop_availability_confirmed")).all()
    assert len(events) == 1


def test_a_different_answer_after_one_is_refused(client, session):
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "unavailable"}).status_code == 200
    changed = client.post(url, json={"outcome": "confirmed"})
    assert changed.status_code == 409
    assert "already answered" in changed.json()["detail"]


def test_gone_is_recorded_and_never_confirms(client, session):
    shop, lead = asked_lead(session)
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "unavailable"})
    assert response.status_code == 200
    assert response.json()["answer"]["counts_as_confirmation"] is False
    session.expire(lead)
    assert lead.shop_confirmed_at is None
    assert routing.booking_blocked_reason(lead)


def test_a_different_set_needs_a_sentence(client, session):
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    refused = client.post(url, json={"outcome": "alternative"})
    assert refused.status_code == 422
    assert "what you can do instead" in refused.json()["detail"]

    accepted = client.post(url, json={"outcome": "alternative",
                                      "note": "Can do a set of 4 Nokian for $560 all in."})
    assert accepted.status_code == 200
    body = accepted.json()
    assert body["answer"]["outcome"] == "alternative"
    assert body["answer"]["counts_as_confirmation"] is False
    assert "Nokian" in body["answer"]["note"]


def test_only_the_three_answers_are_accepted(client, session):
    shop, lead = asked_lead(session)
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "no_answer"})
    assert response.status_code == 422


def test_when_the_price_has_gone_the_page_asks_for_one(client, session):
    """A set that was paused or ran out of week between the ask and the answer.

    There is nothing on file to confirm any more, so Yes cannot mean "at the price you listed".
    The page asks for the number instead of guessing it.
    """
    shop, lead = asked_lead(session)
    offer = session.scalars(select(ShopOffer).where(ShopOffer.shop_id == shop.id)).one()
    offer.status = "inactive"
    session.flush()

    body = state(client, lead.ask_reply_token).json()
    assert body["price_required"] is True
    assert body["offer"] is None

    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 422
    priced = client.post(url, json={"outcome": "confirmed", "price_all_in_cents": 61000})
    assert priced.status_code == 200
    session.expire(lead)
    assert lead.shop_confirmation["price_all_in_cents"] == 61000


def test_a_closed_lead_cannot_be_answered(client, session):
    shop, lead = asked_lead(session)
    lead.status = "lost"
    session.flush()
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "confirmed"})
    assert response.status_code == 409


def test_withdrawal_requires_explicit_confirmation_and_invalidates_quote(client, session):
    import quotes
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 200
    quote = session.scalars(select(Quote).where(Quote.lead_id == lead.id)).one()
    assert client.post(url, json={"outcome": "unavailable"}).status_code == 409
    changed = client.post(url, json={"outcome": "unavailable", "retract_confirmed": True})
    assert changed.status_code == 200, changed.text
    session.refresh(quote)
    session.refresh(lead)
    assert quote.status == "superseded"
    assert lead.shop_confirmed_at is None
    assert lead.shop_confirmation["outcome"] == "unavailable"
    with pytest.raises(quotes.QuoteError):
        quotes.accept_from_link(session, quote.public_token)
    # A repeated tap does not send a second update.
    assert client.post(url, json={"outcome": "unavailable", "retract_confirmed": True}).status_code == 200
    from models import DriverFollowup
    tasks = session.scalars(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id)).all()
    assert len(tasks) == 1
    assert tasks[0].resolved_at is None  # the worker has not accepted a real message


def test_failed_driver_notification_does_not_erase_shop_answer(client, session, monkeypatch):
    import emails
    import relay
    shop, lead = asked_lead(session)
    def fail(*args, **kwargs):
        raise RuntimeError("simulated mail outage")
    monkeypatch.setattr(emails, "send", fail)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    response = client.post(url, json={"outcome": "unavailable"})
    assert response.status_code == 200, response.text
    session.refresh(lead)
    assert lead.shop_confirmation["outcome"] == "unavailable"
    from models import DriverFollowup
    import driver_followups
    task = session.scalars(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id)).one()
    monkeypatch.setattr(notifications, "transport_name", lambda: "smtp")
    driver_followups.process_one(session, task.id)
    session.refresh(task)
    assert task.resolved_at is None
    assert task.attempts == 1
    rows = relay._gone(session, city(session), datetime.now(timezone.utc))
    row = next(item for item in rows if item["lead_id"] == str(lead.id))
    assert row["manual_contact_needed"] is True


def test_booked_withdrawal_stays_booked_and_is_urgent(client, session):
    import relay
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 200
    lead.status = "booked"
    session.flush()
    assert client.post(url, json={"outcome": "unavailable", "retract_confirmed": True}).status_code == 200
    session.refresh(lead)
    assert lead.status == "booked"
    rows = relay._gone(session, city(session), datetime.now(timezone.utc))
    assert rows[0]["lead_id"] == str(lead.id)
    assert rows[0]["was_booked"] is True
    with pytest.raises(routing.RoutingError):
        routing.assign(session, lead)


def test_local_appointment_rejects_dst_gaps_and_ambiguity():
    at = routing._appointment("2026-12-31T09:00", "America/Toronto")  # fixed date: EST offset regression
    assert at.astimezone(timezone.utc).isoformat() == "2026-12-31T14:00:00+00:00"  # fixed date: EST offset regression
    at = routing._appointment("2026-07-01T09:00", "America/Toronto")  # fixed date: EDT offset regression
    assert at.astimezone(timezone.utc).isoformat() == "2026-07-01T13:00:00+00:00"  # fixed date: EDT offset regression
    for local in ("2026-03-08T02:30", "2026-11-01T01:30"):  # fixed date: 2026 DST transitions
        with pytest.raises(routing.RoutingError):
            routing._appointment(local, "America/Toronto")


def test_desk_can_explicitly_record_a_shop_retraction(client, session):
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 200
    admin_url = f"/api/admin/leads/{lead.id}/availability"
    body = {"outcome": "unavailable", "previous_outcome": "confirmed"}
    assert client.post(admin_url, headers=ADMIN, json=body).status_code == 409
    response = client.post(admin_url, headers=ADMIN, json={**body, "retract_confirmed": True})
    assert response.status_code == 200, response.text
    assert response.json()["confirmation"]["outcome"] == "unavailable"
    event = session.scalars(select(LeadEvent).where(
        LeadEvent.lead_id == lead.id, LeadEvent.event_type == "shop_availability_retracted")).one()
    assert event.actor != "shop"
    assert session.scalars(select(Quote).where(Quote.lead_id == lead.id)).one().status == "superseded"
