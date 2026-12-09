"""Email-first driver contact, shop intake links, and weekly offer freshness.

Three changes that belong together because they answer the same question: can a price on the site be
trusted right now, and can a shop keep it true without an operator retyping it?

1. A lead is reachable by email alone. `first_name` and `phone` become nullable and a lead needs at
   least one of phone/email. `preferred_contact_method` gains 'email'.
2. A shop gets a private intake token: its own link, no account, no password. The token is the
   credential, exactly like a driver's quote link.
3. An offer records the last time the shop stood behind the price (`confirmed_at`) and which price week
   that confirmation belongs to (`price_week_start`). The public query uses this to stop showing a price
   nobody has confirmed this week.

Revision ID: 0005
Revises: 0004
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # -- 1. email-first contact ------------------------------------------------------------
    op.alter_column("leads", "first_name", existing_type=sa.String(80), nullable=True)
    op.alter_column("leads", "phone", existing_type=sa.String(32), nullable=True)
    op.drop_constraint("ck_leads_contact_method", "leads", type_="check")
    op.create_check_constraint(
        "ck_leads_contact_method",
        "leads",
        "preferred_contact_method IN ('email', 'text', 'call')",
    )
    # Existing rows all carry a phone number, so this validates on the first pass.
    op.create_check_constraint(
        "ck_leads_reachable", "leads", "phone IS NOT NULL OR email IS NOT NULL"
    )
    op.alter_column(
        "leads", "preferred_contact_method", existing_type=sa.String(10),
        server_default="email", existing_server_default="text",
    )

    # -- 2. shop intake link ----------------------------------------------------------------
    # Nullable: an existing shop keeps working without a link until the operator issues one.
    op.add_column("shops", sa.Column("intake_token", sa.String(64), nullable=True))
    op.create_unique_constraint("uq_shops_intake_token", "shops", ["intake_token"])
    op.add_column("shops", sa.Column("intake_issued_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("shops", sa.Column("intake_last_seen_at", sa.DateTime(timezone=True), nullable=True))

    # -- 3. weekly offer freshness -----------------------------------------------------------
    op.add_column("shop_offers", sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("shop_offers", sa.Column("price_week_start", sa.Date(), nullable=True))
    op.add_column("shop_offers", sa.Column("confirmed_via", sa.String(20), nullable=True))
    # Backfill: an offer that exists today was last stood behind when it was written.
    op.execute(
        "UPDATE shop_offers SET confirmed_at = updated_at, "
        "price_week_start = date_trunc('week', updated_at AT TIME ZONE 'UTC')::date, "
        "confirmed_via = 'migration' WHERE confirmed_at IS NULL"
    )
    op.create_check_constraint(
        "ck_shop_offers_confirmed_via",
        "shop_offers",
        "confirmed_via IS NULL OR confirmed_via IN ('import', 'intake', 'admin', 'migration')",
    )
    # The public query filters on status + package + freshness; the relay filters on city + package.
    op.create_index(
        "ix_shop_offers_public_fresh", "shop_offers",
        ["status", "package_type", "confirmed_at", "valid_until"],
    )
    op.create_index(
        "ix_shop_offers_sizes", "shop_offers", ["tire_sizes"], postgresql_using="gin",
    )


def downgrade() -> None:
    op.drop_index("ix_shop_offers_sizes", table_name="shop_offers")
    op.drop_index("ix_shop_offers_public_fresh", table_name="shop_offers")
    op.drop_constraint("ck_shop_offers_confirmed_via", "shop_offers", type_="check")
    op.drop_column("shop_offers", "confirmed_via")
    op.drop_column("shop_offers", "price_week_start")
    op.drop_column("shop_offers", "confirmed_at")

    op.drop_column("shops", "intake_last_seen_at")
    op.drop_column("shops", "intake_issued_at")
    op.drop_constraint("uq_shops_intake_token", "shops", type_="unique")
    op.drop_column("shops", "intake_token")

    op.drop_constraint("ck_leads_reachable", "leads", type_="check")
    op.drop_constraint("ck_leads_contact_method", "leads", type_="check")
    op.create_check_constraint(
        "ck_leads_contact_method", "leads", "preferred_contact_method IN ('text', 'call')"
    )
    op.alter_column(
        "leads", "preferred_contact_method", existing_type=sa.String(10),
        server_default="text", existing_server_default="email",
    )
    op.alter_column("leads", "phone", existing_type=sa.String(32), nullable=False)
    op.alter_column("leads", "first_name", existing_type=sa.String(80), nullable=False)
