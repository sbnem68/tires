"""The four tables a loyalty programme needs: a member, a code, a referral, a ledger.

Revision ID: 0033
Revises: 0032

Nothing in this migration moves money or sends an email. It exists so the rest of the loyalty plan has
somewhere to stand, and it is deliberately separate from anything that touches a fee.

The shape is fixed by three rules from `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` section 3.1:

- **No free-text name.** A member is a token plus an optional email or phone. A name with neither contact
  is personal data that `privacy._identifiers` could never find, which would make the Privacy page's
  deletion promise false for exactly the people this feature creates. There is no name column, and a
  migration that later adds one has to explain how erasure will reach it.
- **`is_demo` on all four tables**, defaulted from the shop at creation. A card issued at a demo shop must
  never become a real liability figure in a metric.
- **Two columns bought now:** `loyalty_members.external_ref` and `loyalty_referrals.source`. Without them a
  shop importing its punch-card list duplicates every member on a second run, and no row records where it
  came from.

Row level security is turned on in this same migration rather than a later one, the way `0032` does it.
An unauthenticated key that could read `loyalty_members` would see the contact details of every customer
of every shop on the platform.
"""
from alembic import op
import sqlalchemy as sa

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None

# Closed sets, enforced in the database. A status column that accepts any string is how a free-text
# vocabulary starts, and `models.py` records the house rule: VARCHAR plus a CHECK, extended by migration.
EVENT_TYPES = (
    "enrolled", "code_issued", "code_tapped", "referral_created", "lead_linked", "install_credited",
    "reward_granted", "reward_suppressed", "reward_adjusted", "self_referral_refused", "member_erased",
)
ACTORS = ("member", "driver", "shop", "system", "admin")
REFERRAL_SOURCES = ("tap", "pos", "api", "import")
MATCH_BASES = ("email", "phone")


def _check(column, values):
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def upgrade():
    op.create_table(
        "loyalty_members",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("shop_id", sa.Uuid(), nullable=False),
        # SHA-256 of the tap token, never the token. The same reasoning as `access_links`: a leaked copy
        # of this table must not let anyone mint referral codes as somebody else, because those codes
        # spend our fee. The clear token exists in the wallet URL the member keeps and nowhere else.
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=True),
        sa.Column("phone", sa.String(length=20), nullable=True),
        sa.Column("external_ref", sa.String(length=100), nullable=True),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_loyalty_members_token_hash", "loyalty_members", ["token_hash"], unique=True)
    # One membership per shop per imported customer. Partial, because the vast majority of members enrol
    # by tapping and carry no reference at all, and NULLs must not collide with each other.
    op.create_index(
        "uq_loyalty_members_shop_external_ref", "loyalty_members", ["shop_id", "external_ref"],
        unique=True, postgresql_where=sa.text("external_ref IS NOT NULL"),
    )
    op.create_index("ix_loyalty_members_shop", "loyalty_members", ["shop_id"])
    # The cross-reference in plan section 3.11 looks a member up by contact, so both are indexed. The
    # values stored here are already normalised by the one normaliser the erase path uses.
    op.create_index("ix_loyalty_members_email", "loyalty_members", ["email"])
    op.create_index("ix_loyalty_members_phone", "loyalty_members", ["phone"])

    op.create_table(
        "loyalty_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("member_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        # The Monday of the price week this code is good for. There is no expiry column on purpose: the
        # code's permission is one clock, the price's truth is another, and storing a second expiry here
        # would create a rival source of truth for freshness (plan section 3.4).
        sa.Column("window_start", sa.Date(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.ForeignKeyConstraint(["member_id"], ["loyalty_members.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    # A code is read aloud, copied off a screen and typed by a friend, so case cannot be the difference
    # between two live codes. Globally unique rather than unique per member: a tap carries only the code,
    # and the code has to be enough to find its shop.
    op.execute("CREATE UNIQUE INDEX uq_loyalty_codes_code_lower ON loyalty_codes (lower(code))")
    # One code per member per price week. Issuing this week's code twice is a no-op, not a second code.
    op.create_index("uq_loyalty_codes_member_window", "loyalty_codes", ["member_id", "window_start"],
                    unique=True)
    op.create_index("ix_loyalty_codes_member", "loyalty_codes", ["member_id"])

    op.create_table(
        "loyalty_referrals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code_id", sa.Uuid(), nullable=False),
        # The one-time form nonce behind a server-rendered tap. NULL for a referral that arrived from a
        # point of sale, an API client or an import, where there is no form to double-submit.
        sa.Column("tap_nonce", sa.String(length=64), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=True),
        sa.Column("source", sa.String(length=10), server_default="tap", nullable=False),
        # Which field matched, never its value: "email" or "phone". The value already lives on the lead
        # this row points at, so copying it here would be a second place erasure has to reach for no
        # audit benefit. NULL means no cross-reference was attempted, as on a plain code tap.
        sa.Column("match_basis", sa.String(length=20), nullable=True),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.CheckConstraint(_check("source", REFERRAL_SOURCES), name="ck_loyalty_referrals_source"),
        sa.CheckConstraint(_check("match_basis", MATCH_BASES), name="ck_loyalty_referrals_match_basis"),
        sa.ForeignKeyConstraint(["code_id"], ["loyalty_codes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    # A double-submitted tap is the duplicate this stops. NULL nonces do not collide, so imports are free
    # to record several referrals against one code.
    op.create_index("uq_loyalty_referrals_code_nonce", "loyalty_referrals", ["code_id", "tap_nonce"],
                    unique=True)
    # One lead comes from at most one referral: two codes cannot both claim the same install.
    op.create_index("uq_loyalty_referrals_lead", "loyalty_referrals", ["lead_id"], unique=True,
                    postgresql_where=sa.text("lead_id IS NOT NULL"))
    op.create_index("ix_loyalty_referrals_code", "loyalty_referrals", ["code_id"])

    op.create_table(
        "loyalty_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("member_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=30), nullable=False),
        sa.Column("actor", sa.String(length=10), nullable=False),
        sa.Column("referral_id", sa.Uuid(), nullable=True),
        sa.Column("install_id", sa.Uuid(), nullable=True),
        # Only ever set by a reward event, and only ever the discount we actually gave up out of our own
        # fee. There is no column for a balance, because the plan has no balance to hold.
        sa.Column("amount_cents", sa.Integer(), nullable=True),
        sa.Column("detail", sa.String(length=200), nullable=True),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        # Append-only, so there is a created_at and deliberately no updated_at: a ledger row that can be
        # edited is not a ledger. Corrections arrive as `reward_adjusted`, which is why that event exists.
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.CheckConstraint(_check("event_type", EVENT_TYPES), name="ck_loyalty_events_event_type"),
        sa.CheckConstraint(_check("actor", ACTORS), name="ck_loyalty_events_actor"),
        sa.CheckConstraint("amount_cents IS NULL OR amount_cents >= 0",
                           name="ck_loyalty_events_amount"),
        sa.ForeignKeyConstraint(["member_id"], ["loyalty_members.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referral_id"], ["loyalty_referrals.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["install_id"], ["installs.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    # The idempotency key for the money: a retried visit cannot credit the same install twice, because
    # the second insert for that pair is refused by the database rather than by a check in Python.
    op.create_index("uq_loyalty_events_install_type", "loyalty_events", ["install_id", "event_type"],
                    unique=True, postgresql_where=sa.text("install_id IS NOT NULL"))
    op.create_index("ix_loyalty_events_member_created", "loyalty_events", ["member_id", "created_at"])
    op.create_index("ix_loyalty_events_type_created", "loyalty_events", ["event_type", "created_at"])

    for table in ("loyalty_members", "loyalty_codes", "loyalty_referrals", "loyalty_events"):
        op.execute(f"ALTER TABLE public.{table} ENABLE ROW LEVEL SECURITY")


def downgrade():
    # Children first: referrals point at codes and events point at referrals, so dropping a parent early
    # would need the foreign keys dropped first.
    for table in ("loyalty_events", "loyalty_referrals", "loyalty_codes", "loyalty_members"):
        op.execute(f"ALTER TABLE public.{table} DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_loyalty_events_type_created", table_name="loyalty_events")
    op.drop_index("ix_loyalty_events_member_created", table_name="loyalty_events")
    op.drop_index("uq_loyalty_events_install_type", table_name="loyalty_events")
    op.drop_table("loyalty_events")
    op.drop_index("ix_loyalty_referrals_code", table_name="loyalty_referrals")
    op.drop_index("uq_loyalty_referrals_lead", table_name="loyalty_referrals")
    op.drop_index("uq_loyalty_referrals_code_nonce", table_name="loyalty_referrals")
    op.drop_table("loyalty_referrals")
    op.drop_index("ix_loyalty_codes_member", table_name="loyalty_codes")
    op.drop_index("uq_loyalty_codes_member_window", table_name="loyalty_codes")
    op.execute("DROP INDEX uq_loyalty_codes_code_lower")
    op.drop_table("loyalty_codes")
    op.drop_index("ix_loyalty_members_phone", table_name="loyalty_members")
    op.drop_index("ix_loyalty_members_email", table_name="loyalty_members")
    op.drop_index("ix_loyalty_members_shop", table_name="loyalty_members")
    op.drop_index("uq_loyalty_members_shop_external_ref", table_name="loyalty_members")
    op.drop_index("ix_loyalty_members_token_hash", table_name="loyalty_members")
    op.drop_table("loyalty_members")
