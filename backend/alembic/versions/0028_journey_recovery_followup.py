"""Record assigned offers and durable driver follow-up work.

Revision ID: 0028
Revises: 0027
"""
from alembic import op
import sqlalchemy as sa

revision = "0028"
down_revision = "0027"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("leads", sa.Column("assigned_offer_id", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_leads_assigned_offer_id", "leads", "shop_offers", ["assigned_offer_id"], ["id"], ondelete="SET NULL")
    # Recover only when the latest assignment timestamp contains exactly one distinct valid
    # offer for the currently assigned shop. Ambiguous / absent history deliberately stays null.
    op.execute("""
        UPDATE leads l SET assigned_offer_id = x.offer_id
        FROM LATERAL (SELECT 1) unused,
        (SELECT e.lead_id, min(o.id::text)::uuid AS offer_id
         FROM lead_events e JOIN leads ll ON ll.id=e.lead_id
         LEFT JOIN shop_offers o ON o.id::text=e.payload->>'offer_id' AND o.shop_id=ll.assigned_shop_id
         WHERE e.event_type='shop_assigned'
           AND e.created_at=(SELECT max(e2.created_at) FROM lead_events e2
                             WHERE e2.lead_id=e.lead_id AND e2.event_type='shop_assigned')
         GROUP BY e.lead_id HAVING count(*)=count(o.id)
           AND count(DISTINCT e.payload->>'offer_id')=1
           AND count(*) FILTER (WHERE e.payload->>'shop_id'=ll.assigned_shop_id::text)=count(*)) x
        WHERE l.id=x.lead_id
    """)
    op.create_table(
        "driver_followups",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("lead_id", sa.Uuid(), sa.ForeignKey("leads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("shop_id", sa.Uuid(), sa.ForeignKey("shops.id", ondelete="SET NULL"), nullable=True),
        sa.Column("was_booked", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("asked_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("resolved_at", sa.DateTime(timezone=True)),
        sa.Column("resolution", sa.String(30)),
        sa.Column("resolved_by", sa.String(120)),
        sa.Column("resolution_note", sa.Text()),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(200)),
    )
    op.create_index("ix_driver_followups_pending", "driver_followups", ["next_attempt_at"],
                    postgresql_where=sa.text("resolved_at IS NULL"))
    op.execute("ALTER TABLE public.driver_followups ENABLE ROW LEVEL SECURITY")
    op.execute("""
        INSERT INTO driver_followups (id, lead_id, shop_id, was_booked, next_attempt_at, last_error)
        SELECT gen_random_uuid(), id, assigned_shop_id, status='booked',
               now() + interval '100 years', 'Historical update: verify driver contact manually.'
        FROM leads WHERE assigned_shop_id IS NOT NULL
          AND status IN ('new', 'matched', 'booked')
          AND shop_confirmation->>'outcome' = 'unavailable'
          -- Re-running this migration (a partial failure, a re-stamp) must not duplicate the
          -- desk's work or bury a live task under a second copy of history.
          AND NOT EXISTS (
              SELECT 1 FROM driver_followups f
              WHERE f.lead_id = leads.id
                AND f.shop_id IS NOT DISTINCT FROM leads.assigned_shop_id
                AND f.last_error = 'Historical update: verify driver contact manually.'
          )
    """)


def downgrade():
    op.drop_table("driver_followups")
    op.drop_constraint("fk_leads_assigned_offer_id", "leads", type_="foreignkey")
    op.drop_column("leads", "assigned_offer_id")
