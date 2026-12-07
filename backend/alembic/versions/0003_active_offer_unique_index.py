"""Database-level duplicate protection for live offers.

At most one ACTIVE offer per shop, tire size, package type, brand tier and condition.
Offers imported from CSV carry exactly one tire size (tire_sizes[1]).

Revision ID: 0003
Revises: 0002
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "uq_shop_offers_active_combo", "shop_offers",
        ["shop_id", sa.text("(tire_sizes[1])"), "package_type", "brand_tier", "condition"],
        unique=True, postgresql_where=sa.text("status = 'active'"),
    )


def downgrade() -> None:
    op.drop_index("uq_shop_offers_active_combo", table_name="shop_offers")
