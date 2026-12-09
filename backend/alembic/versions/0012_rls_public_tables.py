"""Row level security on every application table in public, default deny.

Supabase publishes every table in `public` to the `anon` and `authenticated` keys through PostgREST.
A table with row level security off is readable and writable by anyone holding the anon key, which
ships inside the browser bundle of any front end that talks to the project. At `0011` all 18 public
tables were `rowsecurity = false`, so a stranger with that key could read `leads` - names, phone
numbers, emails - and could write to `shop_offers`, which is the price a driver is shown.

This migration turns RLS on for the 17 tables the application owns and creates no policies at all.
That is deliberate: no policy means no rows to anon or authenticated, which is the correct state for
a project whose front end does not talk to Supabase yet. Nothing in this repository connects to
Supabase with the anon key, so nothing loses access. The application database (local, Railway) is
reached with its own credentials and does not go through PostgREST, and a table owner bypasses RLS
anyway, so migrations keep working.

When the application is wired to Supabase, do not add a permissive `using (true)` policy to make an
error go away. Either connect the server with `service_role` (which bypasses RLS and never reaches a
browser) and keep the tables closed, or write per-table policies that name who may see what, one
table at a time, with a test proving a second tenant cannot read the first.

Rollback: `alembic downgrade 0011` disables RLS on the same 17 tables and leaves no policies behind,
because none were created. Verify with
`select tablename, rowsecurity from pg_tables where schemaname = 'public' order by tablename;`.
`alembic_version` is excluded on purpose: it is this tool's bookkeeping, not application data.

Revision ID: 0012
Revises: 0011
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0012"
down_revision: Union[str, None] = "0011"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Every table the models own, named explicitly so the change is reviewable line by line. A migration
# that discovered its targets at run time could silently skip a table somebody added later.
TABLES = (
    "admin_users",
    "cities",
    "expansion_overrides",
    "installs",
    "interest_registrations",
    "lead_additional_cities",
    "lead_events",
    "leads",
    "location_subareas",
    "market_groups",
    "offer_photos",
    "prospects",
    "province_configs",
    "quotes",
    "shop_offers",
    "shop_service_cities",
    "shops",
)

_TEMPLATE = """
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


def _names() -> str:
    return ", ".join(f"'{table}'" for table in TABLES)


def upgrade() -> None:
    op.execute(_TEMPLATE.format(names=_names(), verb="enable"))


def downgrade() -> None:
    op.execute(_TEMPLATE.format(names=_names(), verb="disable"))
