"""Durable, retryable lead notification handoff.

Revision ID: 0027
Revises: 0026
"""
from alembic import op
import sqlalchemy as sa

revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "lead_notification_jobs",
        sa.Column("lead_id", sa.Uuid(), sa.ForeignKey("leads.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(200), nullable=True),
    )
    op.create_index("ix_lead_notification_jobs_pending", "lead_notification_jobs", ["next_attempt_at"],
                    postgresql_where=sa.text("completed_at IS NULL"))
    op.execute("ALTER TABLE public.lead_notification_jobs ENABLE ROW LEVEL SECURITY")


def downgrade():
    op.drop_table("lead_notification_jobs")
