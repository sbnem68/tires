"""How many prices a shop may list, so the free slot is a product, not an invisible limit.

A shop's listing is four prices: two pairs and two sets of four, each at one size. That is enough to
be genuinely useful to a driver and small enough that a shop can keep all four current in under a
minute a week, which is the only reason the weekly promise holds. Anything beyond it is a paid
addition, recorded per shop so the cap can be raised for one shop without a deploy.

Why this is a database column rather than a constant in code: the number is a commercial term. A
shop that buys more slots keeps its offers; the cap moves, nothing is rewritten.

Revision ID: 0006
Revises: 0005
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_SLOTS = 4


def upgrade() -> None:
    op.add_column(
        "shops",
        sa.Column("offer_slot_limit", sa.Integer(), nullable=False, server_default=str(DEFAULT_SLOTS)),
    )
    op.create_check_constraint(
        "ck_shops_offer_slots", "shops", "offer_slot_limit >= 2 AND offer_slot_limit % 2 = 0"
    )
    # Existing shops all sit at or under the free listing; nothing needs trimming.
    op.execute(f"UPDATE shops SET offer_slot_limit = {DEFAULT_SLOTS}")


def downgrade() -> None:
    op.drop_constraint("ck_shops_offer_slots", "shops", type_="check")
    op.drop_column("shops", "offer_slot_limit")
