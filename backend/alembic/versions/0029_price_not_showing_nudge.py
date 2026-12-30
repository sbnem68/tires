"""Allow the `price_not_showing` shop nudge kind.

A shop that posted a price but never activated was never told its price was invisible to drivers.
The trigger exists in `nudges.py`, but the `ck_shop_nudges_kind` check constraint still listed only the
three original kinds, so recording that decision would have failed at insert time. This widens the
constraint to include the new kind and narrows it back on downgrade.

Revision ID: 0029
Revises: 0028
"""
from alembic import op

revision = "0029"
down_revision = "0028"
branch_labels = None
depends_on = None

_OLD = ("first_price_missing", "request_waiting", "dormant")
_NEW = _OLD + ("price_not_showing",)


def _clause(values):
    listed = ", ".join(f"'{v}'" for v in values)
    return f"kind IN ({listed})"


def upgrade():
    op.drop_constraint("ck_shop_nudges_kind", "shop_nudges", type_="check")
    op.create_check_constraint("ck_shop_nudges_kind", "shop_nudges", _clause(_NEW))


def downgrade():
    # Any recorded `price_not_showing` rows would violate the narrower constraint, so clear them first.
    op.execute("DELETE FROM shop_nudges WHERE kind = 'price_not_showing'")
    op.drop_constraint("ck_shop_nudges_kind", "shop_nudges", type_="check")
    op.create_check_constraint("ck_shop_nudges_kind", "shop_nudges", _clause(_OLD))
