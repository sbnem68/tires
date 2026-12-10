"""Row level security on the five tables that were added after `0012` looked away.

`0012` named its 17 tables explicitly, on purpose, so the change could be read line by line. The cost
of that choice is this migration: every table created afterwards is missing from the list, and nothing
failed loudly when it happened. Five more tables arrived - `0015` `email_messages`, `0016`
`shop_nudges`, `0017` `access_links` and `admin_sessions`, `0018` `email_settings` - and all five
shipped with `rowsecurity = false`.

What that means with the anon key, which is public by design and sits inside any browser bundle that
talks to the project: `access_links` holds the hashes of live sign-in links, `admin_sessions` holds the
hashes of live desk sessions, `email_messages` holds every message body this product has sent, and
`shop_nudges` holds who has been chased and how often. Readable with a key that is not a secret. That
is the same defect `0012` was written to close, reopened by five migrations that followed it.

This migration enables RLS on those five and creates no policies, exactly like `0012`: no policy means
no rows to `anon` or `authenticated`, which is right while nothing in this repository talks to Supabase
with either key. The application reaches the database with its own credentials and a table owner
bypasses RLS, so migrations and the product keep working.

`alembic_version` is still excluded - it is this tool's bookkeeping, not application data.

The real fix is the guard, not this list: `backend/tests/test_rls_guard.py` now fails the suite if any
table in `public` other than `alembic_version` has row security off, so the next migration that adds a
table cannot repeat this quietly.

Rollback: `alembic downgrade 0018` disables RLS on the same five and leaves no policies behind,
because none were created.

Revision ID: 0019
Revises: 0018
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0019"
down_revision: Union[str, None] = "0018"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Named explicitly, for the same reason `0012` named its own: a migration that discovered its targets
# at run time could silently skip the table somebody added an hour earlier.
TABLES = (
    "access_links",
    "admin_sessions",
    "email_messages",
    "email_settings",
    "shop_nudges",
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
