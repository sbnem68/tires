"""An auditable do-not-contact registry, enforced before outreach is sent.

Revision ID: 0031
Revises: 0030
"""
from alembic import op
import sqlalchemy as sa

revision = "0031"
down_revision = "0030"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "outreach_suppressions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("reason", sa.String(length=40), nullable=False),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("source_detail", sa.String(length=200), nullable=True),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("released_by", sa.String(length=120), nullable=True),
        sa.Column("release_note", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("uq_outreach_suppressions_active_email", "outreach_suppressions", ["email"],
                    unique=True, postgresql_where=sa.text("released_at IS NULL"))
    op.create_index("ix_outreach_suppressions_created_at", "outreach_suppressions", ["created_at"])
    # The registry holds addresses and the reason each asked us to stop. The anon key must not read it.
    op.execute("ALTER TABLE public.outreach_suppressions ENABLE ROW LEVEL SECURITY")

    # A suppressed message is recorded with its own status, so the desk can see that a send was
    # deliberately stopped rather than failed or lost.
    op.drop_constraint("ck_email_messages_status", "email_messages", type_="check")
    op.create_check_constraint(
        "ck_email_messages_status", "email_messages",
        "status IN ('sent', 'failed', 'held', 'skipped', 'suppressed')",
    )


def downgrade():
    # Narrowing the status constraint cannot succeed while suppressed rows exist; those rows are
    # evidence of a send that did not happen, so they are removed only on an explicit downgrade.
    op.execute("DELETE FROM email_messages WHERE status = 'suppressed'")
    op.drop_constraint("ck_email_messages_status", "email_messages", type_="check")
    op.create_check_constraint(
        "ck_email_messages_status", "email_messages",
        "status IN ('sent', 'failed', 'held', 'skipped')",
    )
    op.execute("ALTER TABLE public.outreach_suppressions DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_outreach_suppressions_created_at", table_name="outreach_suppressions")
    op.drop_index("uq_outreach_suppressions_active_email", table_name="outreach_suppressions",
                  postgresql_where=sa.text("released_at IS NULL"))
    op.drop_table("outreach_suppressions")
