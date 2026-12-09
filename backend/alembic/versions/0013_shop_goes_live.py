"""The shop's own switch, and the moment it first went live.

Two columns on `shops`, both from the onboarding plan rather than from a new idea:

- `went_live_at` records when `offers.maybe_activate` first found the three facts that make a listing
  real (one fresh confirmed price, `install_capacity_per_day > 0`, an address). It is written once, so
  the operator screen can say "went live at 14:02" instead of asking a person to remember flipping a
  status. A shop that is paused later keeps the timestamp: it is a history, not a state.
- `nudge_opt_in` is the reminder switch. Default `true`, because a shop that has just agreed to list
  four prices has already said yes to being told when one is about to stop showing. It is checked at
  send time, never at schedule time, and it does not gate the weekly numbers email - that is a report
  of requests we sent, not a reminder.

No data migration: `went_live_at` is null for existing rows (unknown is honest), and `nudge_opt_in`
defaults true for every shop that already exists, which matches what the plan asks of new ones.

Revision ID: 0013
Revises: 0012
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0013"
down_revision: Union[str, None] = "0012"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("shops", sa.Column("went_live_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "shops",
        sa.Column("nudge_opt_in", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )


def downgrade() -> None:
    op.drop_column("shops", "nudge_opt_in")
    op.drop_column("shops", "went_live_at")
