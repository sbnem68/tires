"""Vehicle household garage, separate CASL marketing opt-in, and audience campaign log.

Adds:
1. Nullable/default-safe CASL marketing consent columns on `leads` (distinct from transactional
   `consent_given`, which only covers replying to the driver's tire request).
2. `email_subscriptions`: one row per email address with express CASL opt-in proof, neighbourhood
   FSA (first 3 chars of postal code), and a unique one-click unsubscribe token.
3. `driver_vehicles`: one-to-many household garage per subscriber, automatically populated from
   `leads` and enriched with rule-based segments (`vehicle_class`, `vehicle_age_band`, `rim_size`).
4. `audience_campaign_sends`: append-only send/dedupe log for Rack Drop alerts and targeted offers,
   preventing duplicate sends inside the cooldown window.

Row Level Security is enabled on all three new tables with no policies, matching `0012` and `0019`
so `backend/tests/test_rls_guard.py` stays green and the public anon key reads zero rows.

Revision ID: 0024
Revises: 0023
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0024"
down_revision: Union[str, None] = "0023"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_TABLES = (
    "email_subscriptions",
    "driver_vehicles",
    "audience_campaign_sends",
)

RLS_TEMPLATE = """
do $$
declare
    target text;
begin
    foreach target in array array[{names}] loop
        if exists (select 1 from pg_tables where schemaname = 'public' and tablename = target) then
            execute format('alter table public.%I {verb} row level security', target);
        end if;
    end loop;
end
$$;
"""


def _rls_names() -> str:
    return ", ".join(f"'{table}'" for table in NEW_TABLES)


def upgrade() -> None:
    # 1. Separate optional CASL marketing opt-in columns on `leads`.
    op.add_column("leads", sa.Column(
        "marketing_opt_in", sa.Boolean(), server_default=sa.text("false"), nullable=False))
    op.add_column("leads", sa.Column("marketing_opt_in_text", sa.Text(), nullable=True))
    op.add_column("leads", sa.Column("marketing_opt_in_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("leads", sa.Column("marketing_opt_in_source", sa.String(length=40), nullable=True))
    # The "also include used tires" tick is a buying preference, not a claim about the tires already
    # on the car, so it gets its own column instead of overloading `current_tire_condition`, whose
    # check constraint has no room for it.
    op.add_column("leads", sa.Column(
        "wants_used_tires", sa.Boolean(), server_default=sa.text("false"), nullable=False))

    # 2. `email_subscriptions` — one CASL-auditable profile per normalized email address.
    op.create_table(
        "email_subscriptions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("email", sa.String(length=200), nullable=False),
        sa.Column("first_name", sa.String(length=80), nullable=True),
        sa.Column("city_id", sa.Uuid(), sa.ForeignKey("cities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("postal_fsa", sa.String(length=6), nullable=True),
        sa.Column("opted_in", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("consent_text", sa.Text(), nullable=True),
        sa.Column("consent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("consent_source", sa.String(length=40), nullable=True),
        sa.Column("unsubscribe_token", sa.String(length=64), nullable=False),
        sa.Column("unsubscribed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_emailed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_campaign_key", sa.String(length=160), nullable=True),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("email", name="uq_email_subscriptions_email"),
        sa.UniqueConstraint("unsubscribe_token", name="uq_email_subscriptions_unsub_token"),
    )
    op.create_index("ix_email_subscriptions_city_optin", "email_subscriptions", ["city_id", "opted_in"])
    op.create_index("ix_email_subscriptions_fsa", "email_subscriptions", ["postal_fsa"])

    # 3. `driver_vehicles` — household garage linked to `email_subscriptions`.
    op.create_table(
        "driver_vehicles",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("subscription_id", sa.Uuid(),
                  sa.ForeignKey("email_subscriptions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("lead_id", sa.Uuid(), sa.ForeignKey("leads.id", ondelete="SET NULL"), nullable=True),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("make", sa.String(length=80), nullable=True),
        sa.Column("model", sa.String(length=80), nullable=True),
        sa.Column("trim", sa.String(length=120), nullable=True),
        sa.Column("tire_size_normalized", sa.String(length=20), nullable=True),
        sa.Column("rim_size", sa.Integer(), nullable=True),
        sa.Column("vehicle_class", sa.String(length=30), server_default="unknown", nullable=False),
        sa.Column("vehicle_age_band", sa.String(length=20), server_default="unknown", nullable=False),
        sa.Column("tire_type", sa.String(length=20), nullable=True),
        sa.Column("wants_used", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("last_need_type", sa.String(length=20), nullable=True),
        sa.Column("priority", sa.String(length=30), nullable=True),
        sa.Column("budget", sa.String(length=20), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("is_demo", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "vehicle_class IN ('compact_sedan', 'suv_crossover', 'light_truck_van', 'ev_hybrid', 'unknown')",
            name="ck_driver_vehicles_class",
        ),
        sa.CheckConstraint(
            "vehicle_age_band IN ('0_3_yrs', '4_8_yrs', '9_plus_yrs', 'unknown')",
            name="ck_driver_vehicles_age_band",
        ),
    )
    op.create_index("ix_driver_vehicles_sub", "driver_vehicles", ["subscription_id"])
    op.create_index("ix_driver_vehicles_size", "driver_vehicles", ["tire_size_normalized"])
    op.create_index("ix_driver_vehicles_class", "driver_vehicles", ["vehicle_class"])

    # 4. `audience_campaign_sends` — append-only log & cooldown guard.
    op.create_table(
        "audience_campaign_sends",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("city_id", sa.Uuid(), sa.ForeignKey("cities.id", ondelete="SET NULL"), nullable=True),
        sa.Column("shop_id", sa.Uuid(), sa.ForeignKey("shops.id", ondelete="SET NULL"), nullable=True),
        sa.Column("subscription_id", sa.Uuid(),
                  sa.ForeignKey("email_subscriptions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("segment_key", sa.String(length=160), nullable=True),
        sa.Column("subject", sa.String(length=300), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("dedupe_key", sa.String(length=200), nullable=True),
        sa.Column("payload", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("dedupe_key", name="uq_audience_campaign_sends_dedupe"),
    )
    op.create_index("ix_audience_campaign_sends_sub_sent", "audience_campaign_sends", ["subscription_id", "sent_at"])
    op.create_index("ix_audience_campaign_sends_shop", "audience_campaign_sends", ["shop_id"])

    # Close all three new tables to anon/authenticated keys immediately.
    op.execute(RLS_TEMPLATE.format(names=_rls_names(), verb="enable"))


def downgrade() -> None:
    op.execute(RLS_TEMPLATE.format(names=_rls_names(), verb="disable"))
    op.drop_table("audience_campaign_sends")
    op.drop_table("driver_vehicles")
    op.drop_table("email_subscriptions")
    op.drop_column("leads", "marketing_opt_in_source")
    op.drop_column("leads", "wants_used_tires")
    op.drop_column("leads", "marketing_opt_in_at")
    op.drop_column("leads", "marketing_opt_in_text")
    op.drop_column("leads", "marketing_opt_in")
