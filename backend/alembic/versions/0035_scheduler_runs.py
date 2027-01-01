"""One row per call an unattended scheduler credential made.

Revision ID: 0035
Revises: 0034

The chase on the desk, the day-before reminder and the email-outbox drain are all started by an outside
scheduler. Until now nothing recorded that a scheduled call had happened, so "the clocks run often enough"
could only be answered by a person reading run history by hand - which is what AG-0351 did, and found
about three firings a day against a workflow that declares one every five minutes.

Why a table rather than a column:

- **One row per call, not one row per account.** A single `last_seen_at` column would say the clock ticked
  once and nothing about the gaps, and the gaps are the whole question: a clock that runs once a day
  cannot honour a 90-minute chase, and a liveness timestamp cannot tell that from a healthy one.
- **Recorded at authentication, whichever route was called.** The fact worth keeping is that the
  scheduler woke up. A per-route history would let one working workflow cover for a dead one.
- **Pruned as rows arrive.** The row is only useful inside the window the readout asks about, and a
  retention job would need the clock this table exists to watch.

Nothing here identifies a person or carries a credential: the account name is kept for attribution, and
the token is never written.
"""
from alembic import op
import sqlalchemy as sa

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scheduler_runs",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        # Which scheduled route the clock called, so a clock that only ever polls status reads as that.
        sa.Column("path", sa.String(120), nullable=False),
        sa.Column("account", sa.String(120), nullable=True),
        sa.Column("ran_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
    )
    # Every read is "the runs since some moment", so the timestamp is the index that matters.
    op.create_index("ix_scheduler_runs_ran_at", "scheduler_runs", ["ran_at"])
    op.create_index("ix_scheduler_runs_path_ran_at", "scheduler_runs", ["path", "ran_at"])
    op.execute("ALTER TABLE public.scheduler_runs ENABLE ROW LEVEL SECURITY")


def downgrade():
    op.execute("ALTER TABLE public.scheduler_runs DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_scheduler_runs_path_ran_at", table_name="scheduler_runs")
    op.drop_index("ix_scheduler_runs_ran_at", table_name="scheduler_runs")
    op.drop_table("scheduler_runs")
