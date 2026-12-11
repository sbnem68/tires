"""The release gate: the driver learns where to go only once the visit is booked.

Until now the driver's quote page carried the shop's name, street address and phone from the moment
the desk sent the quote - before the driver accepted and before anything was booked. A driver could
walk in unannounced, the shop was not expecting them, and the visit could not be tied to the referral.
That is the opposite of the product model in `ROADMAP.md` section 1a: the shop is asked first, the
shop confirms, and the driver is released to that shop only when the visit is real.

Two nullable columns make the release a recorded fact rather than a screen's opinion:

- `leads.released_at` - when the desk booked and told the driver where to go.
- `leads.arrival_reference` - the short code the driver says at the counter. Unique, so two drivers
  cannot arrive holding the same one.

Both are null on every existing row, which is correct: no past booking was released under this rule,
and a quote that is already out keeps its page unchanged until the desk books it. Nothing is
backfilled, because inventing a release time for a booking nobody released would be a lie in the
audit trail.

Additive only: no column is dropped, no default is set, and the rollback removes exactly these two.

Revision ID: 0020
Revises: 0019
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0020"
down_revision: Union[str, None] = "0019"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("leads", sa.Column("released_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("leads", sa.Column("arrival_reference", sa.String(length=16), nullable=True))
    op.create_unique_constraint("uq_leads_arrival_reference", "leads", ["arrival_reference"])


def downgrade() -> None:
    op.drop_constraint("uq_leads_arrival_reference", "leads", type_="unique")
    op.drop_column("leads", "arrival_reference")
    op.drop_column("leads", "released_at")
