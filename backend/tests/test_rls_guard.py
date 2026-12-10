"""Every table in `public` is closed to the anonymous key, and it stays that way.

`0012` turned row level security on for the 17 tables that existed when it was written, and `0015` to
`0018` added five more without it - including `access_links` and `admin_sessions`, which hold the hashes
of live sign-in links and live desk sessions. Migration `0019` closes those five.

A list in a migration cannot stop the next table. These tests can: they read the live catalogue rather
than a constant, so a new model that arrives without RLS fails here on the first CI run instead of
being noticed months later by whoever remembers to look.

`alembic_version` is excluded on purpose - it is the migration tool's bookkeeping, not application data,
and it holds no rows worth protecting.
"""
from sqlalchemy import text

from db import engine

EXEMPT = {"alembic_version"}


def _tables():
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                "select tablename, rowsecurity from pg_tables "
                "where schemaname = 'public' order by tablename"
            )
        ).all()
    return [(name, enabled) for name, enabled in rows if name not in EXEMPT]


def test_every_application_table_has_row_level_security_on():
    tables = _tables()
    assert tables, "no tables in public - has the database been migrated?"
    open_tables = sorted(name for name, enabled in tables if not enabled)
    assert not open_tables, (
        "row level security is off for: " + ", ".join(open_tables)
        + ". The public anon key could read these rows. Add the table to a migration that runs"
        ' "alter table ... enable row level security", the way 0012 and 0019 do.'
    )


def test_the_sign_in_tables_are_covered_by_name():
    """The two tables a stranger would most want: link hashes and session hashes."""
    states = dict(_tables())
    for name in ("access_links", "admin_sessions"):
        assert name in states, f"{name} is missing - was 0017 applied?"
        assert states[name] is True, (
            f"{name} holds hashes of live credentials and has row level security off. "
            "This is the exact state 0019 exists to prevent."
        )
