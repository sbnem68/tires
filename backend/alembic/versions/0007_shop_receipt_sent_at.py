"""When a shop last received its receipt, so the Monday run can be idempotent without a job table.

The receipt itself needs no storage: it is counted from events every time it is asked for. What the
operator run needs to remember is narrower - that this shop has already been told this week - because
sending a shop the same figures twice is the fastest way to make the figures look automated.

A single timestamp on the shop is enough. It is stamped only after a send that actually succeeded, so a
failed delivery leaves the shop due and the next run picks it up.

Revision ID: 0007
Revises: 0006
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("shops", sa.Column("receipt_sent_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("shops", "receipt_sent_at")
