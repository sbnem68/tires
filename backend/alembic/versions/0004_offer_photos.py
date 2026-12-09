"""Photographs a shop sends with an offer.

One row per picture, bytes included, ordered by position (1 is the picture a driver sees first).
3 to 11 per offer is the product rule; the database enforces the ceiling and the sane bounds, and the
application surfaces "needs more pictures" below three rather than refusing the upload.

Revision ID: 0004
Revises: 0003
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "offer_photos",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("offer_id", sa.Uuid(), sa.ForeignKey("shop_offers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("content_type", sa.String(length=30), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("width", sa.Integer(), nullable=False),
        sa.Column("height", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("caption", sa.String(length=120), nullable=True),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("position >= 1 AND position <= 11", name="ck_offer_photos_position"),
        sa.CheckConstraint("byte_size > 0 AND byte_size <= 2000000", name="ck_offer_photos_size"),
        sa.CheckConstraint(
            "content_type IN ('image/jpeg', 'image/png', 'image/webp')",
            name="ck_offer_photos_content_type",
        ),
        sa.CheckConstraint("width > 0 AND height > 0", name="ck_offer_photos_dimensions"),
        sa.UniqueConstraint("offer_id", "position", name="uq_offer_photos_position",
                            deferrable=True, initially="DEFERRED"),
        sa.UniqueConstraint("offer_id", "sha256", name="uq_offer_photos_digest"),
    )
    op.create_index("ix_offer_photos_offer", "offer_photos", ["offer_id", "position"])


def downgrade() -> None:
    op.drop_index("ix_offer_photos_offer", table_name="offer_photos")
    op.drop_table("offer_photos")
