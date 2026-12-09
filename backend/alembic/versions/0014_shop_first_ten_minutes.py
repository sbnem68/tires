"""The three things the first ten minutes need to remember.

`ONBOARDING_SHOPS.md` asks the shop two numbers it already knows before telling it anything, and it
promises that a half-finished onboarding is not a dead end. Neither is possible without somewhere to
put them:

- `avg_set_cents` - what a set of four usually works out to for the shop's own customer. Used only to
  reflect the shop's own arithmetic back to it in beat 4. Never a claim we make.
- `wanted_sets_week` - how many sets a normal week holds. Same: their number, not our projection.
- `onboarding_step` - 0 not started, 1-4 the beat they are on, 5 done. Monotonic: a shop that has
  already entered a price is not sent back to the first question because it reopened the link.

All three are nullable/defaulted so existing rows need no data migration, and none of them is ever
read by a driver-facing query.

Revision ID: 0014
Revises: 0013
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0014"
down_revision: Union[str, None] = "0013"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("shops", sa.Column("avg_set_cents", sa.Integer(), nullable=True))
    op.add_column("shops", sa.Column("wanted_sets_week", sa.Integer(), nullable=True))
    op.add_column(
        "shops",
        sa.Column("onboarding_step", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.create_check_constraint(
        "ck_shops_onboarding_step", "shops", "onboarding_step >= 0 AND onboarding_step <= 5"
    )
    op.create_check_constraint(
        "ck_shops_wanted_sets", "shops", "wanted_sets_week IS NULL OR wanted_sets_week >= 0"
    )


def downgrade() -> None:
    op.drop_constraint("ck_shops_wanted_sets", "shops", type_="check")
    op.drop_constraint("ck_shops_onboarding_step", "shops", type_="check")
    op.drop_column("shops", "onboarding_step")
    op.drop_column("shops", "wanted_sets_week")
    op.drop_column("shops", "avg_set_cents")
