"""HTTPS transactional email transports and complete driver/lead email logging.

Two changes that belong in the same slice:

1. `email_settings.transport` gains `resend` and `postmark` so deployments whose host blocks outbound
   SMTP ports (25/465/587) can send over HTTPS/443 with a verified domain instead of timing out.
2. `email_messages` widens `audience` to include `'driver'` and adds a nullable `lead_id` foreign key
   so driver confirmations, quote links, booking directions, check-ins, and shop booking notices are
   all recorded in the same wire table and filterable per lead.

No new table is created; row level security on both `email_messages` and `email_settings` (migration
`0019`) stays enabled untouched.

Revision ID: 0026
Revises: 0025
Create Date: 2026-12-28
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0026"
down_revision: Union[str, None] = "0025"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD_AUDIENCES = ("shop", "admin")
NEW_AUDIENCES = ("shop", "admin", "driver")
OLD_TRANSPORTS = ("auto", "smtp", "console", "none")
NEW_TRANSPORTS = ("auto", "smtp", "resend", "postmark", "console", "none")


def _in_clause(column: str, values: tuple[str, ...]) -> str:
    quoted = ", ".join(f"'{v}'" for v in values)
    return f"{column} IN ({quoted})"


def upgrade() -> None:
    op.drop_constraint("ck_email_messages_audience", "email_messages", type_="check")
    op.create_check_constraint(
        "ck_email_messages_audience",
        "email_messages",
        _in_clause("audience", NEW_AUDIENCES),
    )
    op.add_column(
        "email_messages",
        sa.Column(
            "lead_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("leads.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_email_messages_lead_id", "email_messages", ["lead_id"])

    op.drop_constraint("ck_email_settings_transport", "email_settings", type_="check")
    op.create_check_constraint(
        "ck_email_settings_transport",
        "email_settings",
        _in_clause("transport", NEW_TRANSPORTS),
    )


def downgrade() -> None:
    op.execute(
        "UPDATE email_settings SET transport = 'auto' WHERE transport IN ('resend', 'postmark')"
    )
    op.drop_constraint("ck_email_settings_transport", "email_settings", type_="check")
    op.create_check_constraint(
        "ck_email_settings_transport",
        "email_settings",
        _in_clause("transport", OLD_TRANSPORTS),
    )

    op.drop_index("ix_email_messages_lead_id", table_name="email_messages")
    op.drop_column("email_messages", "lead_id")
    op.execute("DELETE FROM email_messages WHERE audience = 'driver'")
    op.drop_constraint("ck_email_messages_audience", "email_messages", type_="check")
    op.create_check_constraint(
        "ck_email_messages_audience",
        "email_messages",
        _in_clause("audience", OLD_AUDIENCES),
    )
