"""Self-driven shop onboarding applications, open to any geographical location.

Previously a shop could only enter the onboarding pipeline after an operator imported a prospect row
for an already-seeded city (`prospects.city_id` is NOT NULL). A shop visiting the site from a new
city or province had no way to request onboarding at all.

This table records inbound shop applications with a free-text `city_name` and `region` plus an
optional `city_id` foreign key (populated automatically when the city already exists in `cities`).
Approval converts the row into a real `Shop` and sends the private `/shop/{token}/start` link.

Row Level Security is enabled immediately in this migration to satisfy `test_rls_guard.py`.

Revision ID: 0021
Revises: 0020
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0021"
down_revision: Union[str, None] = "0020"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "shop_applications",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("city_id", sa.Uuid(), sa.ForeignKey("cities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("business_name", sa.String(length=200), nullable=False),
        sa.Column("contact_name", sa.String(length=120), nullable=True),
        sa.Column("email", sa.String(length=200), nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("address", sa.String(length=240), nullable=True),
        sa.Column("city_name", sa.String(length=120), nullable=False),
        sa.Column("region", sa.String(length=80), nullable=True),
        sa.Column("sells_used_tires", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("install_capacity_per_day", sa.Integer(), nullable=True),
        sa.Column("sample_inventory", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("converted_shop_id", sa.Uuid(), sa.ForeignKey("shops.id", ondelete="SET NULL"), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('pending', 'approved', 'declined')", name="ck_shop_applications_status"),
        sa.CheckConstraint(
            "install_capacity_per_day IS NULL OR install_capacity_per_day >= 0",
            name="ck_shop_applications_capacity",
        ),
    )
    op.create_index("ix_shop_applications_status_created", "shop_applications", ["status", "created_at"])
    op.execute("ALTER TABLE shop_applications ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    op.drop_index("ix_shop_applications_status_created", table_name="shop_applications")
    op.drop_table("shop_applications")
