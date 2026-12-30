"""Two drivers, one bay, one day: the last slot must be won once, not twice.

The serial booking tests prove the gate refuses a full day. They cannot prove the gate is safe when two
operators book the same shop's last bay at the same moment, because a single test transaction is one
connection: both calls see the same pre-booking count. This test uses two real PostgreSQL sessions in
two threads, each with its own transaction, so the shop-row lock in `quotes.book()` is actually
contended. Without the `SELECT ... FOR UPDATE` on the shop before the count, both transactions read
0/1, both pass the gate, and the shop ends up with two visits in one bay.

The invariant asserted here is the one that matters commercially: for a one-per-day shop on one
appointment day, exactly one booking commits, the other is refused for capacity, and the database ends
with one booked lead and one booking event. It does not depend on which thread wins or on timing.
"""
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import quotes as quote_rules  # noqa: E402
from db import SessionLocal  # noqa: E402
from models import (City, EmailMessage, Lead, LeadEvent, Quote, Shop,  # noqa: E402
                    ShopOffer)
from quotes import QuoteError  # noqa: E402

TORONTO = ZoneInfo("America/Toronto")
SIZE = "235/55R18"


def _local_appointment(days_ahead: int, hour: int) -> datetime:
    """A future appointment on a Toronto calendar day, stored as the UTC instant."""
    day = (datetime.now(TORONTO) + timedelta(days=days_ahead)).date()
    return datetime(day.year, day.month, day.day, hour, tzinfo=TORONTO).astimezone(timezone.utc)


@pytest.fixture()
def committed_race():
    """Committed fixtures, because a second connection must be able to see them.

    The rest of the suite runs inside a rolled-back transaction; that isolation is exactly what makes a
    true concurrency test impossible there, so this fixture commits and then deletes everything it made.
    """
    maker = SessionLocal()
    created = {"shop": None, "leads": []}
    try:
        city = maker.query(City).filter_by(slug="hamilton").one()
        shop = Shop(city_id=city.id, name=f"Last Slot {uuid.uuid4().hex[:6]}",
                    slug=f"race-{uuid.uuid4().hex[:8]}", status="active",
                    email="lastslot@example.com", address="1 Bay St",
                    install_capacity_per_day=1, sells_used_tires=True, nudge_opt_in=True)
        maker.add(shop)
        maker.flush()
        created["shop"] = shop.id

        appointment = _local_appointment(3, 10)
        leads = []
        for index, hour in enumerate((10, 14)):
            lead = Lead(idempotency_key=str(uuid.uuid4()), status="new",
                        requested_city_id=city.id, need_type="buy_4", tire_size=SIZE,
                        tire_size_normalized="235/55R18", tire_type="all_season",
                        first_name=f"Driver{index}", phone=f"+1613555014{index}",
                        email=f"race{index}@example.com", preferred_contact_method="text",
                        consent_given=True, consent_text="I agree.",
                        consent_at=datetime.now(timezone.utc),
                        assigned_shop_id=shop.id,
                        shop_confirmed_at=datetime.now(timezone.utc))
            maker.add(lead)
            maker.flush()
            maker.add(Quote(
                lead_id=lead.id, shop_id=shop.id, public_token=uuid.uuid4().hex,
                status="accepted", package_type="set_of_4", tire_count=4, brand="Michelin",
                condition="new", tire_size=SIZE, price_all_in_cents=50000,
                appointment_at=_local_appointment(3, hour),
            ))
            leads.append(lead.id)
        maker.commit()
        created["leads"] = leads
        yield {"shop_id": shop.id, "lead_ids": leads, "appointment_day": appointment.date()}
    finally:
        maker.rollback()
        # Explicit order: not every child table cascades from `shops`, and leaving rows behind would
        # poison later runs that count bookings per shop.
        maker.query(EmailMessage).filter(EmailMessage.shop_id == created["shop"]).delete(
            synchronize_session=False)
        maker.query(ShopOffer).filter(ShopOffer.shop_id == created["shop"]).delete(
            synchronize_session=False)
        for lead_id in created["leads"]:
            maker.query(EmailMessage).filter(EmailMessage.lead_id == lead_id).delete(
                synchronize_session=False)
            maker.query(LeadEvent).filter(LeadEvent.lead_id == lead_id).delete(
                synchronize_session=False)
            maker.query(Quote).filter(Quote.lead_id == lead_id).delete(synchronize_session=False)
        for lead_id in created["leads"]:
            maker.query(Lead).filter(Lead.id == lead_id).delete(synchronize_session=False)
        if created["shop"]:
            maker.query(Shop).filter(Shop.id == created["shop"]).delete(synchronize_session=False)
        maker.commit()
        maker.close()


def _attempt(lead_id, barrier, results):
    """One operator's whole booking attempt: own session, own transaction, real commit."""
    session = SessionLocal()
    try:
        lead = session.get(Lead, lead_id)
        barrier.wait(timeout=10)
        try:
            quote_rules.book(session, lead)
            session.commit()
            results.append(("booked", None))
        except QuoteError as error:
            session.rollback()
            results.append(("refused", (error.status_code, str(error))))
        except Exception as error:  # pragma: no cover - surfaced below, not swallowed
            session.rollback()
            results.append(("error", repr(error)))
    finally:
        session.close()


def test_two_concurrent_bookings_for_the_last_slot_book_exactly_one(committed_race, monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("TIRES4TODAY_MAILING_ADDRESS", "100 Main St W, Hamilton, ON L8P 1H6")

    barrier = threading.Barrier(2)
    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(_attempt, lead_id, barrier, results)
                   for lead_id in committed_race["lead_ids"]]
        for future in futures:
            future.result(timeout=30)

    outcomes = [outcome for outcome, _ in results]
    assert sorted(outcomes) == ["booked", "refused"], results

    refusal = next(detail for outcome, detail in results if outcome == "refused")
    status_code, message = refusal
    assert status_code == 409, message
    # Refused for capacity, not for some earlier gate that would make the race meaningless.
    assert "already has 1/1 installs booked" in message, message

    check = SessionLocal()
    try:
        shop_id = committed_race["shop_id"]
        booked = check.query(Lead).filter(Lead.assigned_shop_id == shop_id,
                                          Lead.status == "booked").all()
        assert len(booked) == 1, [str(lead.id) for lead in booked]
        events = check.query(LeadEvent).filter(
            LeadEvent.lead_id.in_(committed_race["lead_ids"]),
            LeadEvent.event_type == "booking_confirmed").all()
        assert len(events) == 1, len(events)
        # The losing lead must be untouched: no half-written booking left behind by the rollback.
        loser_id = next(lead_id for lead_id in committed_race["lead_ids"] if lead_id != booked[0].id)
        loser = check.get(Lead, loser_id)
        assert loser.status != "booked"
        assert check.query(Quote).filter(Quote.lead_id == loser_id,
                                         Quote.status == "accepted").count() == 1
    finally:
        check.close()
