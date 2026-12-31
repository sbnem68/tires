"""The silent shop: measured in desk hours, recorded when it is left behind, and counted per shop.

A wall clock made every shop that answered on Monday morning look like it had ignored Friday's
request for three days, so the chase list named the wrong shop and the desk learned to ignore it.
These tests pin the four things that replace it: the desk-hours clock decides when to chase, a shop
that never answered leaves a record instead of a cleared timestamp, that shop cannot be asked again
without a written reason, and its own page can say how it behaves - including "no data" rather than
"0% answered" for a shop nobody has asked yet.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers  # noqa: E402
import relay  # noqa: E402
import routing  # noqa: E402
import shop_clock  # noqa: E402
import shop_history  # noqa: E402
from db import engine  # noqa: E402
from models import City, Lead, LeadEvent, Shop, ShopOffer  # noqa: E402

SIZE = "215/65R16"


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


def city(session, slug="hamilton"):
    return session.query(City).filter_by(slug=slug).one()


def make_shop(session, slug=None, email="shop@example.com"):
    shop = Shop(city_id=city(session).id, name=f"Shop {slug or uuid.uuid4().hex[:6]}",
                slug=slug or f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True, email=email)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, cents=52000, tier="well_known"):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand="Michelin", brand_tier=tier,
        tire_type="all_season", condition="new", tire_sizes=[SIZE], price_all_in_cents=cents,
        status="active", valid_from=now - timedelta(days=1), valid_until=now + timedelta(days=6),
        confirmed_at=now, price_week_start=offers.week_start(now), confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    return offer


def make_lead(session, **kw):
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=kw.pop("status", "matched"),
        requested_city_id=city(session, kw.pop("city_slug", "hamilton")).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE, tire_type="all_season",
        budget="600_800", urgency="this_week",
        email="driver@example.com", preferred_contact_method="email", consent_given=True,
        consent_text="ok", consent_at=datetime.now(timezone.utc), **kw,
    )
    session.add(lead)
    session.flush()
    return lead


def asked(session, lead, shop, desk_minutes_ago=30):
    """Asked this many **desk** minutes ago, so the test does not depend on the hour it runs."""
    lead.shop_alert_sent_at = shop_clock.shift_back(datetime.now(timezone.utc), desk_minutes_ago)
    session.add(LeadEvent(lead_id=lead.id, event_type="shop_alert_sent", actor="operator",
                          payload={"shop_id": str(shop.id), "shop_name": shop.name},
                          created_at=lead.shop_alert_sent_at))
    session.flush()
    return lead


def row_for(queue, lead):
    return next(item for item in queue["awaiting_shop"] if item["lead_id"] == str(lead.id))


def test_the_chase_list_counts_desk_time_not_wall_time(session):
    shop = make_shop(session, slug="quiet-desk")
    make_offer(session, shop)
    quiet = make_lead(session, assigned_shop_id=shop.id)
    asked(session, quiet, shop, desk_minutes_ago=150)
    fresh = make_lead(session, assigned_shop_id=shop.id)
    asked(session, fresh, shop, desk_minutes_ago=30)

    queue = relay.queue(session, "hamilton")
    quiet_row = row_for(queue, quiet)
    fresh_row = row_for(queue, fresh)

    assert quiet_row["chase"] is True
    assert quiet_row["desk_minutes"] >= 150
    assert quiet_row["chase_after_minutes"] in (45, 90)
    assert fresh_row["chase"] is False
    assert fresh_row["desk_minutes"] < 45


def test_the_move_on_mark_is_half_a_working_day_of_desk_time(session):
    shop = make_shop(session, slug="move-on")
    make_offer(session, shop)
    lead = make_lead(session, assigned_shop_id=shop.id)
    asked(session, lead, shop, desk_minutes_ago=200)

    row = row_for(relay.queue(session, "hamilton"), lead)
    assert row["move_on_after_minutes"] in (45, 90, 180)
    assert row["move_on_due"] is True


def test_a_silent_shop_is_recorded_as_not_answered_when_the_request_moves_on(session):
    quiet = make_shop(session, slug="silent-record")
    spare = make_shop(session, slug="silent-spare")
    make_offer(session, quiet)
    make_offer(session, spare, cents=53000)
    lead = make_lead(session, assigned_shop_id=quiet.id)
    asked(session, lead, quiet, desk_minutes_ago=240)

    routing.assign(session, lead, str(spare.id), actor="operator")
    session.flush()

    marks = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="shop_not_answered").all()
    assert len(marks) == 1
    mark = marks[0]
    assert mark.payload["shop_id"] == str(quiet.id)
    assert mark.payload["answered"] is False
    assert mark.payload["desk_minutes"] >= 240
    assert lead.assigned_shop_id == spare.id


def test_a_shop_that_never_answered_cannot_be_asked_again_without_a_written_reason(session):
    quiet = make_shop(session, slug="silent-again")
    spare = make_shop(session, slug="silent-again-spare")
    make_offer(session, quiet)
    make_offer(session, spare, cents=53000)
    lead = make_lead(session, assigned_shop_id=quiet.id)
    asked(session, lead, quiet, desk_minutes_ago=240)
    routing.assign(session, lead, str(spare.id), actor="operator")
    session.flush()

    with pytest.raises(routing.RoutingError) as refused:
        routing.assign(session, lead, str(quiet.id), actor="operator")
    assert refused.value.status_code == 409
    assert "never answered" in refused.value.message
    assert "Write why" in refused.value.message

    routing.assign(session, lead, str(quiet.id), actor="operator",
                   reason="The owner asked me to try this shop again by name.")
    session.flush()
    assert lead.assigned_shop_id == quiet.id
    # The written reason has to survive the routing label being derived, or the guard above could
    # not have been satisfied at all and the operator's words would be lost.
    assignments = session.scalars(
        select(LeadEvent).where(LeadEvent.lead_id == lead.id,
                                LeadEvent.event_type == "shop_assigned")).all()
    kept = [e for e in assignments if (e.payload or {}).get("written_reason")]
    assert len(kept) == 1
    assert kept[0].payload["written_reason"] == "The owner asked me to try this shop again by name."
    assert kept[0].payload["reason"] == "operator_review"


def test_the_desk_says_plainly_when_no_other_shop_holds_a_live_price(session):
    only = make_shop(session, slug="only-shop")
    make_offer(session, only)
    lead = make_lead(session, assigned_shop_id=only.id)
    asked(session, lead, only, desk_minutes_ago=200)

    row = row_for(relay.queue(session, "hamilton"), lead)
    assert row["chase"] is True
    assert row["alternatives"] == []
    assert "No other shop" in row["next_shop_note"]


def test_a_shop_never_asked_has_no_response_record_rather_than_zero_percent(session):
    shop = make_shop(session, slug="never-asked-here")

    record = shop_history.response_record(session, shop)

    assert record["has_data"] is False
    assert record["asked"] == 0
    assert record["within_target_share"] is None
    assert record["typical_minutes"] is None
    assert "No data" in record["note"]


def test_the_response_record_counts_asks_answers_and_the_share_inside_the_mark(session):
    shop = make_shop(session, slug="record-shop")
    lead = make_lead(session, status="matched")
    # Fixed moments, so the desk-minute arithmetic is the module's own and never the test clock's.
    base = datetime(2026, 6, 8, 14, 0, tzinfo=timezone.utc)  # Monday 10:00 in Toronto

    def event(kind, at, **payload):
        session.add(LeadEvent(lead_id=lead.id, event_type=kind, actor="operator",
                              payload={"shop_id": str(shop.id), **payload}, created_at=at))

    # Answered in 40 desk minutes: inside the 90-minute weekday mark.
    event("shop_alert_sent", base)
    event("shop_availability_confirmed", base + timedelta(minutes=40))
    # Answered after a night and a morning: 19 hours wall, but 480 desk minutes, so outside the mark.
    event("shop_alert_sent", base + timedelta(days=1))
    event("shop_availability_gone", base + timedelta(days=2, hours=-1))
    # Never answered at all, and the desk recorded moving on.
    event("shop_alert_sent", base + timedelta(days=3))
    event("shop_not_answered", base + timedelta(days=3, hours=4), answered=False, desk_minutes=300)
    session.flush()

    record = shop_history.response_record(session, shop)

    assert record["has_data"] is True
    assert record["asked"] == 3
    assert record["answered"] == 2
    assert record["not_answered"] == 1
    assert record["moved_on"] == 1
    assert record["within_target"] == 1
    assert record["within_target_share"] == 50
    # The median of 40 and 480 minutes, not the average of a fast answer and a slow one.
    assert record["typical_minutes"] == 260
    assert record["note"] is None


def test_the_response_record_says_no_answers_yet_rather_than_zero(session):
    shop = make_shop(session, slug="record-unanswered")
    lead = make_lead(session, status="matched")
    base = datetime(2026, 6, 8, 14, 0, tzinfo=timezone.utc)
    session.add(LeadEvent(lead_id=lead.id, event_type="shop_alert_sent", actor="operator",
                          payload={"shop_id": str(shop.id)}, created_at=base))
    session.flush()

    record = shop_history.response_record(session, shop)

    assert record["asked"] == 1
    assert record["answered"] == 0
    assert record["not_answered"] == 1
    assert record["within_target_share"] is None
    assert record["typical_minutes"] is None
    assert "No answers yet" in record["note"]
