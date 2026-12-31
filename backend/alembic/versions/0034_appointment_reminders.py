"""One row per appointment the reminder clock has considered: sent, or skipped with its reason.

Revision ID: 0034
Revises: 0033

The day-before reminder needs one durable fact the rest of the system does not hold: whether this
appointment has already been reminded. Everything else about a booking is on the quote, so this table
carries only what a re-run must not repeat and what the desk has to read back.

Why a table rather than a column on `quotes`:

- **A unique `quote_id` is the whole guarantee.** "Never sent twice" is enforced by the database, not
  by a careful caller. An hourly run that crashes after sending and before committing cannot produce a
  second message, because the insert that would record it collides instead.
- **A skip is a fact worth keeping.** "Each skip is counted with its reason" means a skipped reminder
  has to exist somewhere. Counting them from a `sent_at IS NULL` on the quote would say nothing about
  why, and the reasons are the part the owner acts on.
- **Nothing here writes to a quote.** A reminder is a message about an appointment; it never changes the
  appointment, the price or the fee. `reply` records what the driver tapped, and a reschedule request
  changes no time, which is the product rule: a person arranges the new time.

No contact detail is stored here. The reminder goes to the address already on the lead, and the driver
is reached by the quote's own link, so this table adds no way to identify a person.
"""
from alembic import op
import sqlalchemy as sa

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None

STATUSES = ("sent", "skipped")
REPLIES = ("coming", "another_time")


def upgrade():
    op.create_table(
        "appointment_reminders",
        sa.Column("id", sa.UUID(as_uuid=True), primary_key=True),
        # One reminder per appointment, enforced here rather than by the caller.
        sa.Column("quote_id", sa.UUID(as_uuid=True),
                  sa.ForeignKey("quotes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("skip_reason", sa.String(40), nullable=True),
        # The moment this reminder was due, so a late send can be told from an on-time one and a
        # skipped row can say what the clock said when it was considered.
        sa.Column("moment_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("transport", sa.String(20), nullable=True),
        # What the driver tapped. `another_time` never moves the appointment; it asks for a person.
        sa.Column("reply", sa.String(20), nullable=True),
        sa.Column("replied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"),
                  nullable=False),
        sa.CheckConstraint(sa.text("status IN " + str(STATUSES)), name="ck_reminders_status"),
        sa.CheckConstraint(sa.text("reply IS NULL OR reply IN " + str(REPLIES)),
                           name="ck_reminders_reply"),
        # A sent reminder has a send time; a skipped one has a reason. Anything else is a half-written
        # row, which is how a count becomes a guess.
        sa.CheckConstraint("(status = 'sent' AND sent_at IS NOT NULL AND skip_reason IS NULL) OR "
                           "(status = 'skipped' AND skip_reason IS NOT NULL AND sent_at IS NULL)",
                           name="ck_reminders_shape"),
    )
    op.create_index("ix_appointment_reminders_status", "appointment_reminders", ["status"])
    op.create_index("ix_appointment_reminders_moment", "appointment_reminders", ["moment_at"])
    # The reply is the driver's answer to a message about their own appointment, so it is reachable
    # from the quote's link and from nowhere else.
    op.create_index("ix_appointment_reminders_reply", "appointment_reminders", ["reply"])
    op.execute("ALTER TABLE public.appointment_reminders ENABLE ROW LEVEL SECURITY")


def downgrade():
    op.execute("ALTER TABLE public.appointment_reminders DISABLE ROW LEVEL SECURITY")
    op.drop_index("ix_appointment_reminders_reply", table_name="appointment_reminders")
    op.drop_index("ix_appointment_reminders_moment", table_name="appointment_reminders")
    op.drop_index("ix_appointment_reminders_status", table_name="appointment_reminders")
    op.drop_table("appointment_reminders")
