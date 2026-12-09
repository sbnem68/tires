"""One row per nudge the product considered, whether or not it was sent.

The five-trigger proposal in `PROPOSAL_SHOP_NUDGES.md` needs a memory before it needs a scheduler. Two
questions have to be answerable months later: "which of these emails actually got a price updated" and
"why did this shop get nothing for three weeks". Neither is a column on `shops` - both are a list of
events with a reason attached to each one.

So this table records every evaluation that mattered: the kind, the outcome (`sent`, `failed`, `held`,
`skipped`, `suppressed`), the reason in words, and a small payload with the facts the decision was made
from. Rows are the idempotency guard as well: one row per kind per shop per period is what stops a daily
cron from sending the same reminder every morning.

`held` is a real outcome here for the same reason it is in `email_messages`: with no SMTP configured the
words are composed and kept, not dropped. A `skipped` row is the honest record of a nudge that was due and
was not sent, so a shop that complains about being ignored can be answered with the reason.

Revision ID: 0016
Revises: 0015
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0016"
down_revision: Union[str, None] = "0015"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

KINDS = ("first_price_missing", "request_waiting", "dormant")
OUTCOMES = ("sent", "failed", "held", "skipped", "suppressed")


def upgrade() -> None:
    kinds = ", ".join(f"'{k}'" for k in KINDS)
    outcomes = ", ".join(f"'{o}'" for o in OUTCOMES)
    op.create_table(
        "shop_nudges",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("shop_id", sa.Uuid(as_uuid=True),
                  sa.ForeignKey("shops.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("outcome", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=True),
        sa.Column("subject", sa.String(length=300), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False, server_default=sa.text("'{}'")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"kind IN ({kinds})", name="ck_shop_nudges_kind"),
        sa.CheckConstraint(f"outcome IN ({outcomes})", name="ck_shop_nudges_outcome"),
    )
    op.create_index("ix_shop_nudges_shop_created", "shop_nudges", ["shop_id", "created_at"])
    op.create_index("ix_shop_nudges_kind", "shop_nudges", ["kind"])


def downgrade() -> None:
    op.drop_index("ix_shop_nudges_kind", table_name="shop_nudges")
    op.drop_index("ix_shop_nudges_shop_created", table_name="shop_nudges")
    op.drop_table("shop_nudges")
