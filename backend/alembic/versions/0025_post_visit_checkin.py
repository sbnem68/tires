"""Add post-visit driver check-in columns on leads for 24h anti-circumvention & price-integrity tracking.

Revision ID: 0025
Revises: 0024
Create Date: 2026-12-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0025"
down_revision: Union[str, None] = "0024"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("checkin_token", sa.String(length=64), nullable=True))
    op.add_column("leads", sa.Column("checkin_sent_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("leads", sa.Column("checkin_response", sa.String(length=30), nullable=True))
    op.add_column("leads", sa.Column("checkin_responded_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("leads", sa.Column("checkin_note", sa.String(length=400), nullable=True))
    op.create_unique_constraint("uq_leads_checkin_token", "leads", ["checkin_token"])
    op.create_check_constraint(
        "ck_leads_checkin_response",
        "leads",
        "checkin_response IS NULL OR checkin_response IN "
        "('installed_as_quoted', 'price_changed', 'did_not_go', 'rescheduled')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_leads_checkin_response", "leads", type_="check")
    op.drop_constraint("uq_leads_checkin_token", "leads", type_="unique")
    op.drop_column("leads", "checkin_note")
    op.drop_column("leads", "checkin_responded_at")
    op.drop_column("leads", "checkin_response")
    op.drop_column("leads", "checkin_sent_at")
    op.drop_column("leads", "checkin_token")
