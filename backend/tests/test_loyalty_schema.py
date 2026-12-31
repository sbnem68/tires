"""The four tables a loyalty programme stands on, and the duplicates they refuse.

Migration `0033` is the source of truth for this schema - CI applies migrations rather than creating tables
from the models - so these tests ask the database rather than trusting the declaration. Two promises L1
makes are held here: every one of the four tables carries `is_demo`, and each unique constraint of plan
section 3.1 refuses its duplicate when the duplicate is actually attempted.

Two of those constraints, the unique `lead_id` and the unique `(install_id, event_type)`, are checked in
the catalogue rather than by inserting. Reaching them behaviourally needs a real `Lead` and a real
`Install`, and building those would make this file a test of the lead and install machinery instead of a
test of the loyalty schema. Their behaviour is exercised where those rows are minted, in L4 and L5.
"""
import hashlib
import sys
import uuid
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import engine  # noqa: E402
from models import LoyaltyCode, LoyaltyEvent, LoyaltyMember, LoyaltyReferral, Shop  # noqa: E402

TABLES = ("loyalty_members", "loyalty_codes", "loyalty_referrals", "loyalty_events")
MONDAY = date(2026, 12, 28)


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
def shop_id(session):
    shop = session.query(Shop).first()
    assert shop is not None, "the seed created no shop - has seed.py run?"
    return shop.id


def _token():
    return hashlib.sha256(uuid.uuid4().bytes).hexdigest()


def _member(session, shop_id, **overrides):
    fields = dict(shop_id=shop_id, token_hash=_token(), is_demo=False)
    fields.update(overrides)
    member = LoyaltyMember(**fields)
    session.add(member)
    session.flush()
    return member


def _code(session, member, **overrides):
    fields = dict(member_id=member.id, code=uuid.uuid4().hex[:8], window_start=MONDAY, is_demo=False)
    fields.update(overrides)
    code = LoyaltyCode(**fields)
    session.add(code)
    session.flush()
    return code


# --------------------------------------------------------------------------- the tables

def test_all_four_tables_exist_and_carry_is_demo(session):
    rows = session.execute(
        text(
            "select table_name from information_schema.columns "
            "where table_schema = 'public' and column_name = 'is_demo'"
        )
    ).all()
    with_demo = {table for (table,) in rows} & set(TABLES)
    assert with_demo == set(TABLES), (
        "is_demo is missing from: " + ", ".join(sorted(set(TABLES) - with_demo))
        + ". A card issued at a demo shop must never become a real liability figure."
    )


def test_the_ledger_is_append_only(session):
    """No updated_at on `loyalty_events`, because a ledger row that can be edited is not a ledger."""
    columns = {
        name for (name,) in session.execute(
            text(
                "select column_name from information_schema.columns "
                "where table_schema = 'public' and table_name = 'loyalty_events'"
            )
        ).all()
    }
    assert "created_at" in columns
    assert "updated_at" not in columns, (
        "loyalty_events gained an updated_at. A correction belongs in a reward_adjusted event, "
        "not in an edit to the row it corrects."
    )


# --------------------------------------------------------------------------- member

def test_a_member_token_hash_is_unique(session, shop_id):
    member = _member(session, shop_id)
    session.add(LoyaltyMember(shop_id=shop_id, token_hash=member.token_hash, is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_a_shop_cannot_import_the_same_customer_twice(session, shop_id):
    _member(session, shop_id, external_ref="PUNCH-0042")
    session.add(LoyaltyMember(shop_id=shop_id, token_hash=_token(), external_ref="PUNCH-0042"))
    with pytest.raises(IntegrityError):
        session.flush()


def test_members_without_a_reference_do_not_collide(session, shop_id):
    """The partial index has to let the common case through: most members enrol by tapping."""
    _member(session, shop_id)
    _member(session, shop_id)
    assert session.query(LoyaltyMember).count() >= 2


# --------------------------------------------------------------------------- code

def test_two_codes_differing_only_by_case_are_the_same_code(session, shop_id):
    """A friend reads the code aloud and types it, so case cannot mean a different code."""
    member = _member(session, shop_id)
    _code(session, member, code="abc123")
    other = _member(session, shop_id)
    session.add(LoyaltyCode(member_id=other.id, code="ABC123", window_start=MONDAY, is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_one_member_gets_one_code_per_price_week(session, shop_id):
    member = _member(session, shop_id)
    _code(session, member, window_start=MONDAY)
    session.add(LoyaltyCode(member_id=member.id, code=uuid.uuid4().hex[:8], window_start=MONDAY,
                            is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_the_same_member_can_hold_a_code_in_a_later_week(session, shop_id):
    member = _member(session, shop_id)
    _code(session, member, window_start=MONDAY)
    _code(session, member, window_start=date(2027, 1, 4))
    assert session.query(LoyaltyCode).filter_by(member_id=member.id).count() == 2


# --------------------------------------------------------------------------- referral

def _referral(session, code, **overrides):
    fields = dict(code_id=code.id, tap_nonce=_token(), source="tap", is_demo=False)
    fields.update(overrides)
    referral = LoyaltyReferral(**fields)
    session.add(referral)
    session.flush()
    return referral


def test_a_double_submitted_tap_is_one_referral(session, shop_id):
    code = _code(session, _member(session, shop_id))
    _referral(session, code, tap_nonce="nonce-abc")
    session.add(LoyaltyReferral(code_id=code.id, tap_nonce="nonce-abc", source="tap", is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_referrals_without_a_nonce_do_not_collide(session, shop_id):
    """An imported referral has no form behind it, so several may arrive against one code."""
    code = _code(session, _member(session, shop_id))
    _referral(session, code, tap_nonce=None, source="import")
    _referral(session, code, tap_nonce=None, source="import")
    assert session.query(LoyaltyReferral).filter_by(code_id=code.id).count() == 2


def test_an_unknown_source_is_refused(session, shop_id):
    """A word short enough to fit the column, so the CHECK is what refuses it and not the length."""
    code = _code(session, _member(session, shop_id))
    session.add(LoyaltyReferral(code_id=code.id, source="pigeon", is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_a_match_basis_naming_a_field_we_do_not_hold_is_refused(session, shop_id):
    code = _code(session, _member(session, shop_id))
    session.add(LoyaltyReferral(code_id=code.id, source="tap", match_basis="name", is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_the_lead_and_install_keys_are_unique_partial_indexes(session):
    """Checked in the catalogue: reaching them needs a real lead and a real install, which is L4 and L5."""
    rows = session.execute(
        text(
            "select indexname, indexdef from pg_indexes "
            "where schemaname = 'public' and indexname in (:lead, :install)"
        ),
        {"lead": "uq_loyalty_referrals_lead", "install": "uq_loyalty_events_install_type"},
    ).all()
    found = dict(rows)
    assert "uq_loyalty_referrals_lead" in found, "one lead could be claimed by two referral codes"
    assert "uq_loyalty_events_install_type" in found, "one install could be credited twice"
    for name, definition in found.items():
        assert "UNIQUE INDEX" in definition.upper(), f"{name} is not unique"
        assert "WHERE" in definition.upper(), (
            f"{name} lost its partial predicate, so NULLs would collide with each other"
        )


# --------------------------------------------------------------------------- event

def _event(session, member, **overrides):
    fields = dict(member_id=member.id, event_type="enrolled", actor="member", is_demo=False)
    fields.update(overrides)
    event = LoyaltyEvent(**fields)
    session.add(event)
    session.flush()
    return event


def test_an_unknown_event_type_is_refused(session, shop_id):
    """The vocabulary is closed in the database, which is what stops it drifting into free text."""
    member = _member(session, shop_id)
    session.add(LoyaltyEvent(member_id=member.id, event_type="felt_lucky", actor="system",
                             is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_an_unknown_actor_is_refused(session, shop_id):
    member = _member(session, shop_id)
    session.add(LoyaltyEvent(member_id=member.id, event_type="enrolled", actor="nobody",
                             is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_a_negative_reward_is_refused(session, shop_id):
    member = _member(session, shop_id)
    session.add(LoyaltyEvent(member_id=member.id, event_type="reward_granted", actor="system",
                             amount_cents=-1400, is_demo=False))
    with pytest.raises(IntegrityError):
        session.flush()


def test_a_member_can_enrol_once(session, shop_id):
    member = _member(session, shop_id)
    _event(session, member, event_type="enrolled")
    assert session.query(LoyaltyEvent).filter_by(member_id=member.id).count() == 1
