"""The driver asking for a fresh check on a price we took days ago.

A quote holds for 72 hours, but the number behind it is only as good as the day it was checked. When
a driver opens a quote that is a day or two old and wants it, the honest next step is one tap that
says "check again with the shop" - not a silent expiry and not a phone call they will not make.

One nullable timestamp per lead is enough: it says when the driver last asked, so the desk can sort by
it and the same driver cannot ring the bell every hour.

Revision ID: 0009
Revises: 0008
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: Union[str, None] = "0008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("recheck_requested_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("leads", "recheck_requested_at")
