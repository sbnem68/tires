"""A committed queue for email that must not be lost to a provider timeout.

Revision ID: 0032
Revises: 0031

The booking release is the conversion event: a driver who is told where to go, and a shop told they are
coming. Today both messages leave inside the request, so a provider timeout after the booking is committed
means the directions are only in the log. This table is the durable half of the fix: the row is written in
the same transaction as `released_at`, and a worker owns the delivery from there.

Bodies arrive already composed, so the worker never needs the request-scoped objects that built them.
`email_message_id` points at the one `email_messages` row this queue entry owns - the desk's email log
therefore shows the message as `queued` from the moment of the booking, and the worker updates that same
row rather than writing a second, disagreeable record.
"""
from alembic import op
import sqlalchemy as sa

revision = "0032"
down_revision = "0031"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "email_outbox",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("audience", sa.String(length=10), nullable=False),
        sa.Column("to_address", sa.String(length=200), server_default="", nullable=False),
        sa.Column("subject", sa.String(length=300), nullable=False),
        sa.Column("body", sa.Text(), server_default="", nullable=False),
        sa.Column("dedupe_key", sa.String(length=200), nullable=True),
        sa.Column("lead_id", sa.Uuid(), nullable=True),
        sa.Column("shop_id", sa.Uuid(), nullable=True),
        sa.Column("email_message_id", sa.Uuid(), nullable=True),
        sa.Column("payload", sa.dialects.postgresql.JSONB(astext_type=sa.Text()),
                  server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.Column("last_error", sa.String(length=200), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(),
                  nullable=False),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["shop_id"], ["shops.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["email_message_id"], ["email_messages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    # The worker's only query: rows that are neither done nor given up on, oldest due first.
    op.create_index("ix_email_outbox_due", "email_outbox", ["next_attempt_at"],
                    postgresql_where=sa.text("completed_at IS NULL AND failed_at IS NULL"))
    op.create_index("ix_email_outbox_lead_id", "email_outbox", ["lead_id"])
    # The queue holds message bodies and recipients in plain text, exactly like email_messages. The anon
    # key must not read it: an unauthenticated reader could otherwise lift a driver's directions.
    op.execute("ALTER TABLE public.email_outbox ENABLE ROW LEVEL SECURITY")

    # A queued message is committed and waiting, not attempted. `held` already means "composed, no
    # mailbox to send it from"; `queued` has to be sayable before any transport is chosen.
    op.drop_constraint("ck_email_messages_status", "email_messages", type_="check")
    op.create_check_constraint(
        "ck_email_messages_status", "email_messages",
        "status IN ('queued', 'sent', 'failed', 'held', 'skipped', 'suppressed')",
    )


def downgrade():
    # Narrowing the constraint cannot succeed while queued rows exist. A queued row is an intention,
    # not evidence of anything that happened, so it is removed only on an explicit downgrade.
    op.execute("DELETE FROM email_messages WHERE status = 'queued'")
    op.drop_constraint("ck_email_messages_status", "email_messages", type_="check")
    op.create_check_constraint(
        "ck_email_messages_status", "email_messages",
        "status IN ('sent', 'failed', 'held', 'skipped', 'suppressed')",
    )
    op.execute("ALTER TABLE public.email_outbox DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_email_outbox_lead_id", table_name="email_outbox")
    op.drop_index("ix_email_outbox_due", table_name="email_outbox",
                  postgresql_where=sa.text("completed_at IS NULL AND failed_at IS NULL"))
    op.drop_table("email_outbox")
