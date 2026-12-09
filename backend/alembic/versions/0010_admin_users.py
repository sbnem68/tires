"""Named people behind the desk, instead of one shared token.

The admin API was gated by a single `ADMIN_TOKEN` environment variable. That keeps strangers out and
nothing else: two people share one secret, revoking a lost device changes it for both, and every action
in `lead_events` is attributed to the word "operator" rather than to a person.

This table holds a name, a role and a revocable token. Only the token's SHA-256 is stored, plus its last
four characters so a person can recognise their own row; the token itself is shown once at creation and
is not recoverable from the database.

Revision ID: 0010
Revises: 0009
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: Union[str, None] = "0009"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "admin_users",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("email", sa.String(200), nullable=True),
        sa.Column("role", sa.String(20), nullable=False, server_default="operator"),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("token_hint", sa.String(8), nullable=False),
        sa.Column("created_by", sa.String(120), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("role IN ('owner', 'operator')", name="ck_admin_users_role"),
    )
    op.create_index("ix_admin_users_token_hash", "admin_users", ["token_hash"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_admin_users_token_hash", table_name="admin_users")
    op.drop_table("admin_users")
