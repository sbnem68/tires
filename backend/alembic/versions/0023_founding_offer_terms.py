"""Make the founding offer real in the data, not only in the copy.

The shop pages promise a founding referral fee of $35 a set and $20 a pair, with the first two
completed installs free. Before this revision that was copy only: `shops.referral_fee_*` still
defaulted to $45 / $22.50, and `visits` charged the shop's rate on every completed install. This
revision moves the column defaults to the numbers the pages quote, moves the shops that still hold
the old defaults onto the new ones, adds `shops.founding_partner` so the waiver is an explicit,
auditable flag on named shops rather than an assumption about every shop, and
`installs.founding_free_install` so each waiver is recorded on the install that received it.

A shop whose fee an operator deliberately set to something other than the old default keeps its own
number: only rows still equal to $45 / $22.50 are moved.

Revision ID: 0023
Revises: 0022
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0023"
down_revision: Union[str, None] = "0022"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_SET_CENTS = 4500
OLD_PAIR_CENTS = 2250
NEW_SET_CENTS = 3500
NEW_PAIR_CENTS = 2000


def upgrade() -> None:
    op.execute(
        f"UPDATE shops SET referral_fee_set_cents = {NEW_SET_CENTS} "
        f"WHERE referral_fee_set_cents = {OLD_SET_CENTS}"
    )
    op.execute(
        f"UPDATE shops SET referral_fee_pair_cents = {NEW_PAIR_CENTS} "
        f"WHERE referral_fee_pair_cents = {OLD_PAIR_CENTS}"
    )
    op.alter_column("shops", "referral_fee_set_cents",
                    server_default=sa.text(str(NEW_SET_CENTS)))
    op.alter_column("shops", "referral_fee_pair_cents",
                    server_default=sa.text(str(NEW_PAIR_CENTS)))
    op.add_column("shops", sa.Column(
        "founding_partner", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    # The install row records when a fee was waived, so the two free installs can be counted
    # instead of inferred from a $0 fee that might have been a shop-link driver all along.
    op.add_column("installs", sa.Column(
        "founding_free_install", sa.Boolean(), server_default=sa.text("false"), nullable=False))


def downgrade() -> None:
    """Drop the flag and put the defaults back.

    The row update is deliberately not reversed: a fee of $35 or $20 is a legitimate stored value a
    shop may have been given on purpose, and the old default cannot be told apart from a deliberate
    choice. What goes back is the default a new shop gets.
    """
    op.drop_column("installs", "founding_free_install")
    op.drop_column("shops", "founding_partner")
    op.alter_column("shops", "referral_fee_set_cents",
                    server_default=sa.text(str(OLD_SET_CENTS)))
    op.alter_column("shops", "referral_fee_pair_cents",
                    server_default=sa.text(str(OLD_PAIR_CENTS)))
