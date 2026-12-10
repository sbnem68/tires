"""The walkthrough shop: one non-demo staging shop with its own link, so a real reminder can be walked.

What these tests hold in place is the reason the shop is not demo-flagged: a demo shop is skipped by every
router and by every nudge, so it can never stand in for the thing a real shop experiences. This one is
treated like a partner from the moment it exists, and it starts where a partner starts - onboarding, no
email, no prices - because the first thing it is meant to do is open its own page and fill that in.
"""
import sys
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import intake  # noqa: E402
import nudges  # noqa: E402
import seed  # noqa: E402
from db import engine  # noqa: E402
from models import Shop  # noqa: E402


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


def _count(session) -> int:
    return session.scalar(select(func.count()).select_from(Shop).where(Shop.slug == seed.TEST_SHOP["slug"]))


def test_the_walkthrough_shop_is_a_real_shop_with_a_link(session):
    seed.seed_test_shop(session)

    shop = session.scalars(select(Shop).where(Shop.slug == seed.TEST_SHOP["slug"])).one()
    assert shop.is_demo is False, "a demo shop is skipped by the nudge rules, so it cannot stand in"
    assert shop.status == "onboarding", "it starts where a partner starts, not where a finished listing is"
    assert shop.address and shop.phone
    assert shop.install_capacity_per_day == 4
    assert shop.nudge_opt_in is True

    # The email is deliberately blank: filling it in is the first thing the hub is for.
    assert shop.email is None

    # The link exists and works before anyone opens the desk.
    assert shop.intake_token and len(shop.intake_token) >= 16
    assert intake.shop_from_token(session, shop.intake_token).id == shop.id


def test_reseeding_never_duplicates_and_never_rotates_the_link(session):
    seed.seed_test_shop(session)
    first = session.scalars(select(Shop).where(Shop.slug == seed.TEST_SHOP["slug"])).one()
    token = first.intake_token

    seed.seed_test_shop(session)

    assert _count(session) == 1
    again = session.scalars(select(Shop).where(Shop.slug == seed.TEST_SHOP["slug"])).one()
    assert again.intake_token == token, "rotating on a re-run would break a link someone was already given"


def test_a_reminder_treats_it_like_a_shop_and_not_like_a_demo(session):
    seed.seed_test_shop(session)
    due = nudges.nudges_due(session)

    entries = [b for b in due["skipped"] if b["shop_name"] == seed.TEST_SHOP["name"]]
    assert entries, "the walkthrough shop should appear in the preview's own accounting"
    assert entries[0]["reason"] == "no email address"

    # Once the shop fills its email in on its own page, that reason is gone - which is the walk.
    shop = session.scalars(select(Shop).where(Shop.slug == seed.TEST_SHOP["slug"])).one()
    shop.email = "walkthrough@example.com"
    session.flush()

    due = nudges.nudges_due(session)
    entries = [b for b in due["skipped"] if b["shop_name"] == seed.TEST_SHOP["name"]]
    assert all(b["reason"] != "no email address" for b in entries), "the hub's own save has to unblock it"
