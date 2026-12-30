"""The desk must not lie about the size of its own lists.

Every queue section is bounded, which is right: a screen is not a database dump. What was wrong is
that the bound was applied *before* the answer filter and that the count was the length of the
trimmed list, so a busy city reported "100 waiting" when more were waiting and, worse, a genuinely
waiting driver could be pushed off the chase list by a hundred leads whose shops had already
answered. These tests pin both halves: the filter runs before the trim, and the screen is told when
it is showing the first hundred of something larger.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import desk  # noqa: E402
import relay  # noqa: E402
from db import engine  # noqa: E402
from models import City, Lead, Shop  # noqa: E402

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


def make_shop(session, city_slug="hamilton"):
    shop = Shop(city_id=city(session, city_slug).id,
                name=f"Shop {uuid.uuid4().hex[:6]}",
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active",
                install_capacity_per_day=4, sells_used_tires=True,
                email="shop@example.com")
    session.add(shop)
    session.flush()
    return shop


def make_lead(session, shop, *, alerted_minutes_ago=None, confirmation=None, status="matched",
              city_slug="hamilton", created_minutes_ago=30):
    created = datetime.now(timezone.utc) - timedelta(minutes=created_minutes_ago)
    alerted = (None if alerted_minutes_ago is None
               else datetime.now(timezone.utc) - timedelta(minutes=alerted_minutes_ago))
    lead = Lead(
        idempotency_key=str(uuid.uuid4()), status=status,
        requested_city_id=city(session, city_slug).id,
        need_type="buy_4", tire_size=SIZE, tire_size_normalized=SIZE, tire_type="all_season",
        budget="600_800", urgency="this_week",
        email=f"driver-{uuid.uuid4().hex[:8]}@example.com", preferred_contact_method="email",
        consent_given=True, consent_text="ok", consent_at=created, created_at=created,
        assigned_shop_id=shop.id, shop_alert_sent_at=alerted,
        shop_confirmation=confirmation,
    )
    session.add(lead)
    session.flush()
    return lead


def references(section):
    return [item["reference"] for item in section]


def test_a_waiting_driver_is_not_pushed_off_the_chase_list_by_answered_leads(session):
    """The defect: limit first, filter second. A hundred answered leads hid a live one."""
    shop = make_shop(session)
    gone = {"outcome": "unavailable", "recorded_at": datetime.now(timezone.utc).isoformat()}
    for minute in range(100):
        # Asked long ago and already answered "gone": not waiting on anybody.
        make_lead(session, shop, alerted_minutes_ago=600 + minute, confirmation=gone)
    # Asked a minute ago, no answer: the driver the desk exists to chase.
    waiting = make_lead(session, shop, alerted_minutes_ago=1)

    queue = relay.queue(session, "hamilton", include_demo=True)

    assert str(waiting.id)[:8].upper() in references(queue["awaiting_shop"])
    assert queue["truncated"]["awaiting_shop"] is False


def test_a_full_chase_list_says_it_is_showing_only_the_first_hundred(session):
    shop = make_shop(session)
    for minute in range(101):
        make_lead(session, shop, alerted_minutes_ago=10 + minute)

    queue = relay.queue(session, "hamilton", include_demo=True)

    assert len(queue["awaiting_shop"]) == relay.MAX_ITEMS
    assert queue["counts"]["awaiting_shop"] == relay.MAX_ITEMS
    assert queue["truncated"]["awaiting_shop"] is True
    assert queue["shown_limit"] == relay.MAX_ITEMS


def test_a_short_chase_list_does_not_claim_to_be_truncated(session):
    shop = make_shop(session)
    make_lead(session, shop, alerted_minutes_ago=10)

    queue = relay.queue(session, "hamilton", include_demo=True)

    assert queue["truncated"]["awaiting_shop"] is False


def test_an_alternative_answer_still_reaches_the_desk_after_filtering_first(session):
    shop = make_shop(session)
    confirmation = {"outcome": "alternative", "recorded_at": datetime.now(timezone.utc).isoformat(),
                    "note": "we have a different set"}
    lead = make_lead(session, shop, alerted_minutes_ago=30, confirmation=confirmation,
                     created_minutes_ago=40)

    queue = relay.queue(session, "hamilton", include_demo=True)

    assert str(lead.id)[:8].upper() in references(queue["alternatives"])
    assert queue["truncated"]["alternatives"] is False


def test_the_desk_reports_its_own_bounded_lists_honestly(session):
    day = desk.today(session, "hamilton", include_demo=True)

    assert day["shown_limit"] == desk.LIST_LIMIT
    assert set(day["truncated"]) >= {"unquoted_confirmations", "driver_followups",
                                    "awaiting_shop", "alternatives"}
