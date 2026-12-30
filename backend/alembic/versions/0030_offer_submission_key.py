"""Give a shop's offer submission an idempotency key.

The shop composer saves the price first and uploads photos afterwards. If the save response was lost,
a retry created a second offer: the shop saw a duplicate, or a confusing refusal. The key is generated
once per submission by the composer, and the partial unique index makes a repeat return the row that
already exists. Nullable because CSV imports, admin edits and migrated rows have no client key.

Revision ID: 0030
Revises: 0029
"""
from alembic import op
import sqlalchemy as sa

revision = "0030"
down_revision = "0029"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("shop_offers", sa.Column("submission_key", sa.String(length=64), nullable=True))
    op.create_index(
        "uq_shop_offers_submission_key", "shop_offers", ["shop_id", "submission_key"],
        unique=True, postgresql_where=sa.text("submission_key IS NOT NULL"),
    )


def downgrade():
    op.drop_index("uq_shop_offers_submission_key", table_name="shop_offers",
                  postgresql_where=sa.text("submission_key IS NOT NULL"))
    op.drop_column("shop_offers", "submission_key")
