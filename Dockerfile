# One image for the whole product: the built React bundle and the FastAPI API in one container.
# The preview on Railway runs one service, so the browser's relative /api calls and the site
# share an origin. The database is external (Postgres / Supabase) and is reached over TLS.

# ---- Stage 1: build the React frontend ----
FROM node:20-slim AS web
WORKDIR /web

# Yarn 1 is pinned in package.json (packageManager). Use the same version here.
RUN corepack enable && corepack prepare yarn@1.22.22 --activate

# Install first, on the lockfile alone, so source edits do not refetch the world.
COPY frontend/package.json frontend/yarn.lock ./
RUN yarn install --frozen-lockfile --network-timeout 600000

COPY frontend/ ./
ENV CI=true
ENV DISABLE_ESLINT_PLUGIN=true
RUN yarn build


# ---- Stage 2: the API, serving that bundle ----
FROM python:3.12-slim AS api
WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

COPY backend/requirements.txt ./requirements.txt
RUN pip install -r requirements.txt

COPY backend/ ./
COPY --from=web /web/build ./static

# The API serves the bundle from here (see the static block at the end of server.py).
ENV STATIC_DIR=/app/static

# Every link the product sends is built from one stored public address, and a stored address can outlive
# the host it names: this deployment mailed a Railway host that had stopped existing for months while the
# site answered on its own domain. With this set, the app measures that address on a background thread
# and, when it provably does not serve this app while an address it has just served a page on provably
# does, corrects the stored value itself - attributed in the settings row to "public address repair". It
# only writes on that pair of measurements, so a value that answers is never touched and nothing is
# invented. Unset (as on a developer's machine and in the test suite), the app describes but never writes.
ENV PUBLIC_APP_URL_REPAIR=on

EXPOSE 8080

# Migrations and the idempotent location seed run on boot, then the API and the site come up.
# APP_ENV is deliberately not defaulted here: the host sets it, and an unset value fails closed
# to production behaviour rather than exposing staging data.
#
# On staging only, the preview also opens cities with the built-in demo pair, so a driver can walk
# the whole journey (prices, request, quote) instead of landing on "no matching offers". Hamilton and
# Toronto get the pair, because a driver testing from Toronto should not have to know to pick a city
# two hours away. Both the tool and the data are staging-gated: scenario_open_city.py refuses to run in
# production, and the flag it writes names the launch a staging scenario rather than a real approval.
# The step is idempotent (shops and offers are matched on slug), so every boot leaves the same four.
CMD ["sh", "-c", "alembic upgrade head && python seed.py && if [ \"$APP_ENV\" = \"staging\" ] || [ \"$APP_ENV\" = \"development\" ]; then python scenario_open_city.py --city hamilton --demo || echo 'demo scenario failed for hamilton'; python scenario_open_city.py --city toronto --demo || echo 'demo scenario failed for toronto'; fi; exec uvicorn server:app --host 0.0.0.0 --port ${PORT:-8080}"]
