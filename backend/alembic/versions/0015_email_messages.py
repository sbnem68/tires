"""One record of every email the product composes, whoever it is for.

`notifications._send` has always been the transport, and it has always been silent about what it sent:
the console transport keeps a message in a process-local list that dies with the process, and SMTP
leaves no trace at all. That was fine while the only recipient was Sam reading his own inbox. It is not
fine now that the product writes to shops, because two things become impossible:

- a shop that says "I never got that" cannot be checked, and
- a message composed while SMTP was unset is lost, not queued.

This table is the wire's own memory: one row per message, with the audience, the shop it belongs to, the
exact words, and what the transport did with them. It is deliberately not a queue - nothing resends from
it - and it is not a marketing list. It is the answer to "what did we tell this shop, and did it go".

`dedupe_key` is unique per kind when set, so a double-clicked button or a retried run cannot send the
same weekly receipt twice. Nulls are allowed to repeat, which is what a re-ask after a rotated link needs.

Revision ID: 0015
Revises: 0014
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0015"
down_revision: Union[str, None] = "0014"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

STATUSES = ("sent", "failed", "held", "skipped")


def upgrade() -> None:
    op.create_table(
        "email_messages",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("audience", sa.String(length=10), nullable=False),
        sa.Column("shop_id", sa.Uuid(as_uuid=True), sa.ForeignKey("shops.id", ondelete="SET NULL"),
                  nullable=True),
        sa.Column("to_address", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("subject", sa.String(length=300), nullable=False),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column("transport", sa.String(length=12), nullable=True),
        sa.Column("error", sa.String(length=200), nullable=True),
        sa.Column("dedupe_key", sa.String(length=200), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.CheckConstraint(
            "status IN ('" + "', '".join(STATUSES) + "')", name="ck_email_messages_status"
        ),
        sa.CheckConstraint("audience IN ('shop', 'admin')", name="ck_email_messages_audience"),
    )
    op.create_index("ix_email_messages_created_at", "email_messages", ["created_at"])
    op.create_index("ix_email_messages_shop_id", "email_messages", ["shop_id"])
    op.create_index("ix_email_messages_kind", "email_messages", ["kind"])
    # Partial unique index rather than a plain one: most messages are deliberately repeatable, and only
    # the ones that pass a dedupe key must be unique. Two receipts for the same week are a bug; two
    # requests for the same lead after a link rotation are the product working.
    op.create_index(
        "uq_email_messages_dedupe", "email_messages", ["kind", "dedupe_key"], unique=True,
        postgresql_where=sa.text("dedupe_key IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_email_messages_dedupe", table_name="email_messages")
    op.drop_index("ix_email_messages_kind", table_name="email_messages")
    op.drop_index("ix_email_messages_shop_id", table_name="email_messages")
    op.drop_index("ix_email_messages_created_at", table_name="email_messages")
    op.drop_table("email_messages")
