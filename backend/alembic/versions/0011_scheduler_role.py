"""A role for the machine that starts the weekly run.

AG-0048 replaced one shared admin token with named accounts so access could be given and taken one
person at a time. The Monday receipt run still had no way to act without a person clicking, and the
obvious shortcut - hand the cron a full operator account - would give an unattended credential the
power to read every lead and change every shop.

`scheduler` is the narrow role instead: it can read what is due and start the run, and the admin API
refuses it everywhere else. The check constraint is widened here so such an account can exist.

Revision ID: 0011
Revises: 0010
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0011"
down_revision: Union[str, None] = "0010"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD = "role IN ('owner', 'operator')"
NEW = "role IN ('owner', 'operator', 'scheduler')"


def upgrade() -> None:
    op.drop_constraint("ck_admin_users_role", "admin_users", type_="check")
    op.create_check_constraint("ck_admin_users_role", "admin_users", NEW)


def downgrade() -> None:
    # A narrower constraint cannot hold scheduler rows, so they go first. They are machine accounts and
    # carry no history of their own: every action they took is already recorded against the lead.
    op.execute("DELETE FROM admin_users WHERE role = 'scheduler'")
    op.drop_constraint("ck_admin_users_role", "admin_users", type_="check")
    op.create_check_constraint("ck_admin_users_role", "admin_users", OLD)
