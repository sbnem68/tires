"""The shop's own reply link, so an ask can be answered in one tap.

The ask email already names the set, the price and the timing. What it lacked was a way to answer it
without finding a keyboard. One nullable token per lead is enough: minted when the ask is actually
sent, unique so it reaches exactly one lead, and empty on every lead nobody has asked about.

It is a credential, so it is treated like one - never logged, never in an event payload, and revoked
by clearing it, which no route does because an answered link only ever reads back the answer.

Revision ID: 0008
Revises: 0007
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: Union[str, None] = "0007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("ask_reply_token", sa.String(64), nullable=True))
    op.create_unique_constraint("uq_leads_ask_reply_token", "leads", ["ask_reply_token"])


def downgrade() -> None:
    op.drop_constraint("uq_leads_ask_reply_token", "leads", type_="unique")
    op.drop_column("leads", "ask_reply_token")
