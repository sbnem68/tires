"""The mailbox, owned from the desk instead of from a shell.

One row, one place, one owner: the SMTP server the product sends through, the From and Reply-To it
signs with, the address the desk is written to, and the public URL every link is built from. Before
this, each of those was an environment variable, so "the shop never got the ask" could only be fixed by
someone with host access and a redeploy.

No seed row is inserted on purpose. An absent row means "behave exactly as before this migration":
`email_settings` falls back to the same environment variables, and `notifications.transport_name()`
still answers smtp/console/none from them. That keeps a deployed environment unchanged until somebody
saves the form.

Revision ID: 0018
Revises: 0017
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0018"
down_revision: Union[str, None] = "0017"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TRANSPORTS = ("auto", "smtp", "console", "none")


def upgrade() -> None:
    transports = ", ".join(f"'{t}'" for t in TRANSPORTS)
    op.create_table(
        "email_settings",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("transport", sa.String(length=12), nullable=False, server_default="auto"),
        sa.Column("smtp_host", sa.String(length=200), nullable=True),
        sa.Column("smtp_port", sa.Integer(), nullable=True),
        sa.Column("smtp_user", sa.String(length=200), nullable=True),
        sa.Column("smtp_password", sa.Text(), nullable=True),
        sa.Column("smtp_use_tls", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("email_from", sa.String(length=200), nullable=True),
        sa.Column("email_reply_to", sa.String(length=200), nullable=True),
        sa.Column("desk_email", sa.String(length=200), nullable=True),
        sa.Column("public_app_url", sa.String(length=200), nullable=True),
        sa.Column("updated_by", sa.String(length=120), nullable=True),
        sa.Column("last_tested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_test_ok", sa.Boolean(), nullable=True),
        sa.Column("last_test_error", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("id = 1", name="ck_email_settings_single_row"),
        sa.CheckConstraint(f"transport IN ({transports})", name="ck_email_settings_transport"),
    )


def downgrade() -> None:
    op.drop_table("email_settings")
