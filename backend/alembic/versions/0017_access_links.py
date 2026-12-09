"""A way in that is an email, not a password.

Two tables, because a link and a session have different lifetimes and different risks.

`access_links` is the request: an email address that asked for a way in, the moment the ask expires
(twenty minutes), and the moment it was spent. The token is stored as a SHA-256, so this table is useless
to somebody who reads it. Rows are kept after use - "was this link opened, and when" is a question worth
being able to answer.

`admin_sessions` is what a spent admin link turns into: a 12-hour bearer token that names a person and
expires. It exists so an emailed link never carries the long-lived account token into an inbox that gets
forwarded. Revoking the account stops every session with it, because each read joins `admin_users`.

Shops get no row here on purpose. A shop's link is permanent, so "send me my link" is a re-send of that
link rather than a new credential.

Revision ID: 0017
Revises: 0016
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0017"
down_revision: Union[str, None] = "0016"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PURPOSES = ("admin", "shop")
VIA = ("link", "token")


def upgrade() -> None:
    purposes = ", ".join(f"'{p}'" for p in PURPOSES)
    via = ", ".join(f"'{v}'" for v in VIA)

    op.create_table(
        "access_links",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("purpose", sa.String(length=10), nullable=False),
        sa.Column("email", sa.String(length=200), nullable=False),
        sa.Column("admin_user_id", sa.Uuid(as_uuid=True),
                  sa.ForeignKey("admin_users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"purpose IN ({purposes})", name="ck_access_links_purpose"),
    )
    op.create_index("ix_access_links_token_hash", "access_links", ["token_hash"], unique=True)
    op.create_index("ix_access_links_email_created", "access_links", ["email", "created_at"])

    op.create_table(
        "admin_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("admin_user_id", sa.Uuid(as_uuid=True),
                  sa.ForeignKey("admin_users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("via", sa.String(length=10), nullable=False, server_default="link"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(f"via IN ({via})", name="ck_admin_sessions_via"),
    )
    op.create_index("ix_admin_sessions_token_hash", "admin_sessions", ["token_hash"], unique=True)
    op.create_index("ix_admin_sessions_user", "admin_sessions", ["admin_user_id"])


def downgrade() -> None:
    op.drop_index("ix_admin_sessions_user", table_name="admin_sessions")
    op.drop_index("ix_admin_sessions_token_hash", table_name="admin_sessions")
    op.drop_table("admin_sessions")
    op.drop_index("ix_access_links_email_created", table_name="access_links")
    op.drop_index("ix_access_links_token_hash", table_name="access_links")
    op.drop_table("access_links")
