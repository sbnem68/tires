"""Add the `agent` admin role for audited AI / automation scaling.

`operator` is for human counter/desk staff and `scheduler` is restricted solely to the weekly
receipt and nudge runs. `agent` introduces a dedicated revocable credential for AI assistants and
automation workflows: every action it takes carries its account name in `lead_events`, while
owner-only surfaces (account management, email credentials) stay strictly 403.

Revision ID: 0022
Revises: 0021
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0022"
down_revision: Union[str, None] = "0021"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OLD = "role IN ('owner', 'operator', 'scheduler')"
NEW = "role IN ('owner', 'operator', 'scheduler', 'agent')"


def upgrade() -> None:
    op.drop_constraint("ck_admin_users_role", "admin_users", type_="check")
    op.create_check_constraint("ck_admin_users_role", "admin_users", NEW)


def downgrade() -> None:
    op.execute("DELETE FROM admin_users WHERE role = 'agent'")
    op.drop_constraint("ck_admin_users_role", "admin_users", type_="check")
    op.create_check_constraint("ck_admin_users_role", "admin_users", OLD)
