"""The seeded demo application: a pending request the desk can actually approve on staging.

The value of this seed is not the row - it is that an operator can rehearse the walk a real shop
takes (queue -> approve -> welcome mail -> link -> four beats -> first price -> live) without
inventing a request first. So the tests hold three things: it appears in the queue the desk reads,
re-running never queues a duplicate for someone to decline, and it can never exist in production.
"""
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import seed  # noqa: E402
import settings  # noqa: E402
import shop_apply  # noqa: E402
from db import engine  # noqa: E402
from models import Shop, ShopApplication  # noqa: E402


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


def _applications(session):
    return session.scalar(
        select(func.count()).select_from(ShopApplication)
        .where(ShopApplication.email == seed.DEMO_SHOP_APPLICATION["email"])
    )


def test_the_demo_application_waits_in_the_desk_queue(session):
    result = seed.seed_shop_application_demo(session)
    assert result["created"] is True and result["status"] == "pending"

    pending = shop_apply.list_applications(session, status="pending")
    match = next((row for row in pending
                  if row["business_name"] == seed.DEMO_SHOP_APPLICATION["business_name"]), None)
    assert match is not None, "the seeded request is not where the desk looks for it"
    assert match["status"] == "pending"
    assert match["city_slug"] == "hamilton"

    # Approval is the step being demonstrated, so seeding must not create the shop for the operator.
    assert session.scalar(select(func.count()).select_from(Shop)
                          .where(Shop.name == seed.DEMO_SHOP_APPLICATION["business_name"])) == 0


def test_reseeding_never_queues_a_second_request(session):
    seed.seed_shop_application_demo(session)
    second = seed.seed_shop_application_demo(session)

    assert second["created"] is False and second["status"] == "pending"
    assert _applications(session) == 1


def test_the_demo_application_refuses_to_seed_in_production(session, monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")

    with pytest.raises(RuntimeError, match="outside staging or development"):
        seed.seed_shop_application_demo(session)
    assert _applications(session) == 0
