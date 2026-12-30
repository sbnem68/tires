"""Two shop-facing rules that decide whether a price can be posted at all.

Finding #15: a price's condition is a question, not a default. A shop that never said "new" was
having "new" saved for it, which puts a claim in front of drivers the shop never made. Creating a
price now requires an explicit new/used answer; editing still keeps the answer already on the row.

Finding #14: an expired price cannot show and cannot be booked, but it still occupied one of the
shop's listing slots. A shop at its limit was told to "take one down" when the thing in the way was
a price drivers could not see. Expired active prices are now retired before the slot count, under a
lock on the shop row so two simultaneous submissions cannot both take the last slot. Drafts keep
their slot even after their dates pass: a draft is unfinished work the shop can still finish.
"""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
from db import engine  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

SIZE = "205/55R16"
OTHER_SIZE = "215/65R16"
THIRD_SIZE = "225/45R17"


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


def a_shop(session, *, limit=4, sells_used=False):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name=f"Slot Test {uuid.uuid4().hex[:6]}",
                slug=f"slots-{uuid.uuid4().hex[:8]}", status="active",
                offer_slot_limit=limit, sells_used_tires=sells_used,
                email="counter@slottest.example")
    session.add(shop)
    session.flush()
    return shop


def an_offer(session, shop, *, size=SIZE, package="set_of_4", condition="new",
             status="active", days_left=7):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type=package, tire_count=2 if package == "pair" else 4,
        brand="Michelin", brand_tier="well_known", tire_type="all_season",
        condition=condition, tire_sizes=[size], price_all_in_cents=52000,
        status=status, valid_from=now - timedelta(days=8),
        valid_until=now + timedelta(days=days_left),
        confirmed_at=now, confirmed_via="migration",
        includes_tires=True, includes_mounting=True, includes_balancing=True,
        includes_disposal=True, includes_taxes=True,
    )
    session.add(offer)
    session.flush()
    session.refresh(shop, ["offers"])
    return offer


def price_body(*, size=SIZE, condition="new", price="520.00", package="set_of_4"):
    body = {"package_type": package, "tire_size": size, "brand": "Michelin",
            "brand_tier": "well_known", "tire_type": "all_season",
            "price_all_in": price}
    if condition is not None:
        body["condition"] = condition
    return body


# --------------------------------------------------------------------------- #15 explicit condition

def test_a_first_price_without_a_condition_is_refused(session):
    shop = a_shop(session)
    with pytest.raises(intake.IntakeError) as refused:
        intake.add_offer(session, shop, price_body(condition=None))
    assert refused.value.status_code == 422
    assert "new or used" in str(refused.value)
    assert session.query(ShopOffer).filter_by(shop_id=shop.id).count() == 0


def test_a_first_price_with_an_explicit_condition_is_saved(session):
    shop = a_shop(session, sells_used=False)
    result = intake.add_offer(session, shop, price_body(condition="used"))
    assert result["offer"]["condition"] == "used"
    # Saying "used" on the shop's own link still turns on the used-tire flag, as before.
    session.refresh(shop)
    assert shop.sells_used_tires is True


def test_editing_a_draft_without_a_condition_keeps_the_answer_already_given(session):
    shop = a_shop(session, sells_used=True)
    draft = an_offer(session, shop, condition="used", status="draft")
    result = intake.update_draft_offer(
        session, shop, str(draft.id), {"price_all_in": "505.00"},
    )
    assert result["offer"]["condition"] == "used"
    assert result["offer"]["price_all_in_cents"] == 50500


# --------------------------------------------------------------------------- #14 expired slot

def test_an_expired_price_no_longer_blocks_a_new_one(session):
    shop = a_shop(session, limit=4)  # two sets of four, per package
    an_offer(session, shop, size=SIZE, days_left=7)
    expired = an_offer(session, shop, size=OTHER_SIZE, days_left=-1)
    assert expired.valid_until < datetime.now(timezone.utc)

    # Before this fix the expired row counted, so the sets-of-four cap read as full.
    result = intake.add_offer(session, shop, price_body(size=THIRD_SIZE, condition="new"))
    assert result["offer"]["tire_size"] == THIRD_SIZE
    session.refresh(expired)
    assert expired.status == "inactive"


def test_slot_capacity_does_not_count_an_expired_active_price(session):
    shop = a_shop(session, limit=4)
    an_offer(session, shop, size=SIZE, days_left=7)            # counts
    an_offer(session, shop, size=OTHER_SIZE, days_left=-1)     # expired active: does not count
    an_offer(session, shop, size=THIRD_SIZE, package="pair",  # expired draft: still counts
             status="draft", days_left=-1)

    capacity = intake.slot_capacity(session, shop)
    assert capacity["used"] == 2
    assert capacity["packages"]["set_of_4"]["used"] == 1
    assert capacity["packages"]["pair"]["used"] == 1
    assert capacity["left"] == 2


def test_a_full_shop_still_refuses_a_price_when_nothing_has_expired(session):
    shop = a_shop(session, limit=4)
    an_offer(session, shop, size=SIZE, days_left=7)
    an_offer(session, shop, size=OTHER_SIZE, days_left=7)

    with pytest.raises(intake.IntakeError) as refused:
        intake.add_offer(session, shop, price_body(size=THIRD_SIZE, condition="new"))
    assert refused.value.status_code == 409
    assert "already has 2" in str(refused.value)


# ------------------------------------------------------- the last slot under real concurrency

def _race_offer(shop_id, size, barrier, results):
    """One shop's submission on its own connection, so the shop-row lock is actually contended."""
    from db import SessionLocal

    session = SessionLocal()
    try:
        shop = session.get(Shop, shop_id)
        barrier.wait(timeout=10)
        try:
            intake.add_offer(session, shop, price_body(size=size, condition="new", package="pair"))
            session.commit()
            results.append(("added", None))
        except intake.IntakeError as error:
            session.rollback()
            results.append(("refused", (error.status_code, str(error))))
    except Exception as error:  # surfaced by the assertions, never swallowed
        session.rollback()
        results.append(("error", repr(error)))
    finally:
        session.close()


def test_two_simultaneous_prices_cannot_both_take_the_last_free_slot(monkeypatch):
    """One free slot, two submissions at the same moment: exactly one may take it.

    The slow capacity check is deliberate: it holds each transaction just after the slot count, which
    is the window the shop-row lock exists to close. Without the lock both threads pass the count,
    both see the same free slot, and both insert.
    """
    import threading
    import time
    from concurrent.futures import ThreadPoolExecutor

    from db import SessionLocal
    from models import EmailMessage

    maker = SessionLocal()
    shop_id = None
    try:
        city = maker.query(City).filter_by(slug="hamilton").one()
        shop = Shop(city_id=city.id, name=f"Slot Race {uuid.uuid4().hex[:6]}",
                    slug=f"slot-race-{uuid.uuid4().hex[:8]}", status="active",
                    offer_slot_limit=4, sells_used_tires=False,
                    email="race@slottest.example")
        maker.add(shop)
        maker.flush()
        shop_id = shop.id
        now = datetime.now(timezone.utc)
        for index, (size, days_left) in enumerate(((SIZE, 7),)):
            maker.add(ShopOffer(
                shop_id=shop.id, package_type="pair", tire_count=2, brand=f"Brand{index}",
                brand_tier="well_known", tire_type="all_season", condition="new",
                tire_sizes=[size], price_all_in_cents=26000, status="active",
                valid_from=now - timedelta(days=8), valid_until=now + timedelta(days=days_left),
                confirmed_at=now, confirmed_via="migration",
                includes_tires=True, includes_mounting=True, includes_balancing=True,
                includes_disposal=True, includes_taxes=True,
            ))
        maker.commit()
    finally:
        maker.close()

    real_check = intake._check_capacity

    def slow_check(*args, **kwargs):
        result = real_check(*args, **kwargs)
        time.sleep(0.4)
        return result

    monkeypatch.setattr(intake, "_check_capacity", slow_check)

    results = []
    barrier = threading.Barrier(2)
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(_race_offer, shop_id, size, barrier, results)
                       for size in (THIRD_SIZE, "235/40R18")]
            for future in futures:
                future.result(timeout=30)
        assert sorted(kind for kind, _ in results) == ["added", "refused"], results
        refusal = next(detail for kind, detail in results if kind == "refused")
        assert refusal[0] == 409
        assert "already has 2" in refusal[1]

        check = SessionLocal()
        try:
            held = check.query(ShopOffer).filter(
                ShopOffer.shop_id == shop_id,
                ShopOffer.status.in_(("active", "draft")),
                ShopOffer.valid_until >= datetime.now(timezone.utc),
            ).count()
            # The pair that was already live, plus the winner's queued draft. The loser left
            # nothing behind.
            assert held == 2
        finally:
            check.close()
    finally:
        cleanup = SessionLocal()
        cleanup.query(EmailMessage).filter(EmailMessage.shop_id == shop_id).delete(
            synchronize_session=False)
        cleanup.query(ShopOffer).filter(ShopOffer.shop_id == shop_id).delete(
            synchronize_session=False)
        cleanup.query(Shop).filter(Shop.id == shop_id).delete(synchronize_session=False)
        cleanup.commit()
        cleanup.close()
