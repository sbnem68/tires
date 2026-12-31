#!/bin/sh
# Rebuild the throwaway local PostgreSQL that this workspace's preview and test suite run on.
#
# Why this exists
# ---------------
# A hosted workspace container can restart without warning. When it does, PostgreSQL comes back as an
# empty, stopped cluster, the backend answers every request with a database error, and nothing on the
# screen says why. That happened on 2026-12-31 (AG-0342). This script puts the two local databases back
# in under a minute and is safe to run as often as you like:
#
#   tires_local   what the preview reads: the review cities and demo shops, with Hamilton and Toronto
#                 opened by the staging scenario so the driver journey can be walked
#   tires_test    what the backend suite reads: exactly the seed CI uses, and nothing else
#
# What it refuses to do
# ---------------------
# It never reaches a hosted database. Every command below names a loopback address explicitly, and any
# hosted connection variable is removed from the environment of each one, so a stray variable cannot
# redirect a migration or a seed. It holds no credential: the cluster accepts passwordless connections
# from this machine only.
#
# Usage:  sh scripts/local_preview_db.sh
set -eu

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${PYTHON:-/root/.venv/bin/python}"
[ -x "$PY" ] || PY="python3"
HOST=127.0.0.1
PORT=5432

VERSION="$(pg_lsclusters -h 2>/dev/null | awk 'NR==1 {print $1}')"
if [ -z "$VERSION" ]; then
  echo "No PostgreSQL cluster found. Install it first: sudo apt-get install -y postgresql" >&2
  exit 1
fi
HBA="/etc/postgresql/$VERSION/main/pg_hba.conf"

# Loopback only, and only on this throwaway cluster: no password exists, so none can leak into a file.
if ! sudo grep -q "t4t-local-trust" "$HBA"; then
  sudo sed -i '1i # t4t-local-trust: throwaway sample database, loopback only\nhost    all    all    127.0.0.1/32    trust\nhost    all    all    ::1/128         trust' "$HBA"
  RELOAD=1
else
  RELOAD=0
fi

if pg_lsclusters -h | awk 'NR==1 {print $4}' | grep -q online; then
  [ "$RELOAD" = 1 ] && sudo pg_ctlcluster "$VERSION" main reload
else
  sudo pg_ctlcluster "$VERSION" main start
fi

tries=0
until pg_isready -q -h "$HOST" -p "$PORT"; do
  tries=$((tries + 1))
  [ "$tries" -gt 30 ] && { echo "PostgreSQL did not come up on $HOST:$PORT" >&2; exit 1; }
  sleep 1
done

sql() { psql -h "$HOST" -p "$PORT" -U postgres -d "$1" -tAc "$2"; }

# Every backend command runs against a named local database, with hosted variables stripped.
backend() {
  db="$1"; shift
  (cd "$ROOT/backend" && env -u SUPABASE_POOLER_URL \
     DATABASE_URL="postgresql://postgres@$HOST:$PORT/$db" APP_ENV=staging NOTIFY_TRANSPORT=console "$@")
}

for db in tires_local tires_test; do
  if [ "$(sql postgres "SELECT 1 FROM pg_database WHERE datname='$db'")" != "1" ]; then
    sql postgres "CREATE DATABASE $db" >/dev/null
    echo "$db: created"
  fi
  backend "$db" "$PY" -m alembic upgrade head >/dev/null 2>&1
  # Seed only an empty database, so a second run never re-mints a demo shop's link.
  if [ "$(sql "$db" "SELECT count(*) FROM cities")" = "0" ]; then
    backend "$db" "$PY" seed.py --review-cities-only --with-demo-offers >/dev/null
    if [ "$db" = "tires_local" ]; then
      backend "$db" "$PY" scenario_open_city.py --city hamilton --demo >/dev/null
      backend "$db" "$PY" scenario_open_city.py --city toronto --demo >/dev/null
    fi
    echo "$db: seeded"
  fi
  echo "$db: revision $(sql "$db" "SELECT version_num FROM alembic_version"), $(sql "$db" "SELECT count(*) FROM cities") cities, $(sql "$db" "SELECT count(*) FROM shops") shops, $(sql "$db" "SELECT count(*) FROM shop_offers") offers"
done

echo "Done. The preview reads tires_local (see backend/.env); the suite runs on tires_test:"
echo "  cd backend && env -u SUPABASE_POOLER_URL DATABASE_URL=postgresql://postgres@$HOST:$PORT/tires_test APP_ENV=staging NOTIFY_TRANSPORT=console $PY -m pytest -n 0 -q"
