# Tires4Today — Tire Match Intake System

> **Agents: read [AGENTS.md](./AGENTS.md) first.** Every interaction must be claimed and logged in
> [AGENT_LOG.md](./AGENT_LOG.md) before and after the work; that log is the coordination record that
> prevents duplicated effort. For the canonical build plan, checkpoint order, approval gates, and
> approved scope changes, read [ROADMAP.md](./ROADMAP.md) before starting any work.

## Project purpose

Tires4Today matches drivers who need tires with local partner shops and sends them one clear
**all-in installed price** (tires, mounting, balancing, disposal, and taxes). This repository contains
the public city landing pages, the Tire Match intake (in progress), and the operator tooling for
routing leads, quoting, booking and referral reconciliation.

The system is built in approval-gated checkpoints. See [CHECKPOINTS.md](./CHECKPOINTS.md).

## Checkpoint status

| # | Scope | Status |
|---|---|---|
| 0 | Project setup and architecture | Approved (with conditions) |
| 1 | City-aware landing page | Approved |
| 2 | Tire Match wizard: city and need steps | Built and verified — awaiting approval |
| 3 | Tire-size entry (manual, plus the TireShopper lookup embed that replaced Wheel-Size on 2026-12-13) | Approved 2026-12-08; embed on branch `build/tireshopper-embed`, not merged |
| 4 | Preferences (priority, budget cap, urgency) | Approved 2026-12-08 |
| 5 | Shop and offer database, admin API and page | Approved 2026-12-08; demo data only, admin access is now named accounts (AG-0048) |
| 6 | Offer matching and display | Approved 2026-12-08 |
| 7 | Lead capture, driver confirmation, operator alert, admin lead inbox | Approved 2026-12-08, conditional on driver conversion |
| 8 | Lead routing and shop workflow | Approved 2026-12-08; all five deliverables built and merged |
| 9 | Quote card and booking | Approved 2026-12-13; built and merged (quote, 72-hour expiry, acceptance, booking, visit outcome) |
| 10 | Install and referral reconciliation | Approved 2026-12-13; built and merged: the install and the shop's referral term are recorded when a driver is marked as arrived, the receipt reports owed and paid, and the payment-status route, Friday reconciliation view and weekly statement generator followed in the audit |
| 11 | Admin dashboard polish | Approved 2026-12-13; built and merged: the operator's Today, the conversion funnel, the accounts screen, the shop screen and the shop's own first ten minutes, plus the referrals and locations views and the expansion gate added in the audit |
| 12 | Toronto multi-city test | Built and merged (PR #56); awaiting Sam's approval |
| 13 | WordPress embed and deployment | Embed built and merged (PR #57); deployment blocked on Sam's approval, and a Railway staging host serves `main` and is not approved for production traffic |
| 14 | Final end-to-end test | Not started |

## Stack

| Layer | Choice |
|---|---|
| Frontend | React 19 (Create React App + CRACO), Tailwind CSS, shadcn/ui, React Router |
| Backend API | Python 3.11, FastAPI |
| Database | PostgreSQL, SQLAlchemy 2 models, Alembic migrations, psycopg 3 driver |
| Hosting plan | Backend + PostgreSQL on Railway, frontend on Vercel (not deployed yet) |
| Notifications (Checkpoint 7) | Email first; structured so SMS can be added later |
| Sign-in | Drivers never sign in. The admin area has one gate in front of all seven screens: a named account per person (owner, operator or scheduler), checked against `GET /api/admin/me` before a screen renders, held in `sessionStorage` only, with an email that must match the token's own. Failed sign-ins are counted per caller - eight in five minutes buys a 429 with `Retry-After` (AG-0048, AG-0054, AG-0055). **There is also a way in without a token** (AG-0086): `/access` emails a one-use link to the address an account is already on file with, which becomes a 12-hour session; a shop can ask for its page link there too. Neither answer says whether an address is known, and the page states plainly when the deployment has no mail server |

## Project structure

```
backend/
  server.py              FastAPI app: /api/health, staging-only /api/system/architecture
  public_api.py          Public API: read-only config/locations/offers plus POST /api/public/leads
                         and POST /api/public/interest (coming-soon interest)
  leads.py               Checkpoint 7 lead validation, creation, idempotency, serialisation
  interest.py            Checkpoint 7 coming-soon interest: validation, de-duplication, demand_by_city
  prospects.py           Checkpoint 8 shop-list import (preview/confirm), duplicates, onboarding order
  notifications.py       Checkpoint 7 driver confirmation and operator alert (smtp | console | none)
  adminauth.py           Who works the desk: named accounts, hashed tokens, owner vs operator, revoke
  admin_api.py           Account-gated admin API: offers import/publish/pause, prospects import,
                         lead inbox and coming-soon demand (read-only), shop onboarding, receipts
  settings.py            Environment-driven settings (APP_ENV, SITE_INDEXING_ENABLED)
  db.py                  Engine + session (reads DATABASE_URL)
  models.py              All tables
  seed_data.py           Location directory data (14 groups, 45 cities, 3 subareas)
  seed.py                Idempotent seed
  alembic/versions/      Versioned migrations (never edited after approval; add a new one instead)
  tests/                 pytest acceptance tests, one file per checkpoint
  railway.json           Railway start command + health check
  .env.example
frontend/
  src/App.js             Routes
  src/pages/             HomePage, CityPage, TireMatchPage, NotFoundPage, ArchitectureReviewPage,
                         AdminOffersPage, AdminLeadsPage, AdminProspectsPage
  src/components/site/   PageShell (header/footer), CityHero, CitySelector, Sections, Seo, ReviewBar,
                         InterestDialog (coming-soon interest form)
  src/components/ui/     shadcn/ui primitives
  src/context/           SiteContext (locations, city state, staging preview)
  src/lib/attribution.js URL parameter capture and preservation
  vercel.json            Vercel build + SPA rewrites
  .env.example
CHECKPOINTS.md           Checkpoint log
docs/INSTALL_GROWTH_PLAN.md  Install-growth findings, channel routes and delivery plan
docs/P0_COMPLETION_PLAN.md   Production, measurement, fulfilment and retention completion plan
docs/LAUNCH_DECISIONS.md     Owner-confirmed launch decisions, channel order and deployment runbook
docs/FIRST_SHOP_PLAN.md      What keeps a shop from onboarding, and ten ways to close the first one
docs/SHOP_VALUE_MAP.md       What a shop pays and where the code charges it, the relay's blind-and-release rules, and where the shop journey can be improved
docs/LANDING_TIRE_IMAGES_PLAN.md  Built (AG-0195): real tire photos as examples on the landing page
design_guidelines.md     Visual design system
```

## Local setup

Requirements: Python 3.11+, Node 18+, Yarn, a PostgreSQL database.

### Emergent workspace preview

The Emergent workspace cannot reach the Replit database. It uses a local PostgreSQL (loopback only)
for the preview, with `DATABASE_URL`, `APP_ENV=staging` and `SITE_INDEXING_ENABLED=false` set in the
git-ignored `backend/.env`. The same two commands apply: `python -m alembic upgrade head`, then
`python seed.py --review-cities-only`. Install only the pinned API/database packages if the full
`requirements.txt` fails to resolve.

### Replit preview

The Replit preview uses the Replit **development** PostgreSQL database and a same-origin `/api`
proxy. No public backend URL is needed. After confirming the target is the development database:

```bash
cd backend
python -m alembic upgrade head
python seed.py --review-cities-only
cd ..
bash scripts/start-preview.sh
```

On the current branch, `alembic upgrade head` applies `0001_initial_schema.py` followed by
`0002_checkpoint1_listing_and_flags.py`. The restricted seed adds only Ottawa, Toronto, and Hamilton
as city records, plus required non-public province and market-group parent rows. The required
parent planning-count fields are zero placeholders. It does not add other cities, subareas, shops,
offers, prospects, leads, installs, customer data, or actual planning counts. Do not use the full
`python seed.py` command for this preview.

```bash
git clone https://github.com/sbnem68/tires.git && cd tires

# backend
cd backend
cp .env.example .env              # then set DATABASE_URL
pip install -r requirements.txt
alembic upgrade head              # create / update the schema
python seed.py                    # seed the location directory (safe to rerun)
python seed.py --review-cities-only --with-demo-offers --with-test-shop
                                  # the three-city preview plus the demo partner and one
                                  # non-demo walkthrough shop (staging/development only)
uvicorn server:app --port 8001 --reload

# frontend (second terminal)
cd frontend
# the sandbox has no `yarn` on PATH; use `corepack yarn@1.22.22 <command>`
# build with `npx craco build` (react-scripts build cannot resolve the @/index.css alias)
yarn install
yarn start                        # http://localhost:3000
```

## Environment variables

Templates only are committed (`backend/.env.example`, `frontend/.env.example`). Real `.env` files are
git-ignored. No secret is ever returned by an API.

| Variable | Where | Purpose |
|---|---|---|
| `DATABASE_URL` | backend | PostgreSQL connection string. Use a separate database per environment |
| `APP_ENV` | backend | `staging` or `production`. Anything else behaves as production |
| `SITE_INDEXING_ENABLED` | backend | Site-wide search indexing switch. Keep `false` until launch is approved |
| `CORS_ORIGINS` | backend | Comma-separated allowed frontend origins |
| `ADMIN_TOKEN` | backend | Bootstrap only: opens `/api/admin/*` while no owner account exists, then stops. Create the first owner with `cd backend && python -m adminauth --name "Name" --role owner --email you@example.com` |
| `ADMIN_ALLOW_SHARED_TOKEN` | backend | `true` keeps the shared token working after an owner exists. Deliberate exception, not the default |
| `NOTIFY_TRANSPORT`, `SMTP_*`, `EMAIL_FROM`, `EMAIL_REPLY_TO`, `OPERATOR_ALERT_EMAIL`, `PUBLIC_APP_URL` | backend | The mailbox's *defaults*. Unset means console in staging and none in production. Since AG-0090 an owner can set all of these at `/admin/settings` -> Email, where a saved value wins over the environment, a blank field hands the setting back to the environment, and the password is write-only (never returned, blank means keep the saved one). The screen has a "send a test" that goes through the same `emails.send` path as every real message |
| `REACT_APP_BACKEND_URL` | frontend | Optional backend override for a separately hosted frontend; omitted in the Replit preview |

## Database setup

Create an empty PostgreSQL database and put its connection string in `DATABASE_URL`
(`postgres://`, `postgresql://` and `postgresql+psycopg://` are all accepted).

### Migration commands

```bash
cd backend
alembic upgrade head                 # apply all migrations
alembic current                      # show the applied revision
alembic downgrade -1                 # roll back one migration
alembic revision --autogenerate -m "describe change"   # create a new migration after editing models.py
alembic check                        # verify models and database match
```

Migration history: `0001` initial schema → `0002` Checkpoint 1 flags and review-city listing → `0003` unique index for live offers (Checkpoint 5/6) → `0004` offer photos → `0005` email-first leads and offer freshness → `0006` shop listing slots → `0007` shop receipt timestamp → `0008` the shop's one-tap reply token → `0009` the driver's recheck request → `0010` named admin accounts → `0011` the `scheduler` role → `0012` RLS on the 17 application tables in `public`, default deny (`alembic_version` deliberately outside it) → `0013` a shop goes live on its first price → `0014` the shop's first ten minutes → `0015` one record per outbound email → `0016` the shop nudge ledger → `0017` access links and admin sessions → `0018` the email settings row → `0019` RLS on the five tables added after `0012` → `0020` the release gate: a booking releases the shop's details and mints an arrival reference (one Alembic head).
Approved migrations are never edited or deleted; changes are made in a new migration.

### Seed commands

```bash
cd backend
python seed.py --review-cities-only   # Replit preview: only Ottawa, Toronto, Hamilton
python seed.py                        # Full directory seed; not approved for this preview
```

The full seed is idempotent and refreshes planning metadata; use it only when the full location
directory is explicitly approved. The restricted Replit preview seed preserves existing records and
adds only the three review cities and required zero-count parent rows.

### Test commands

```bash
cd backend
python -m pytest tests               # all checkpoints
python -m pytest tests/test_checkpoint1.py
```

Tests run against `DATABASE_URL`. Tests that write do so inside a transaction that is rolled back.
Run serially with `-n 0`. `test_checkpoint0.py` and `test_checkpoint1.py` assert the full 45-city
directory, so 14 of them fail against the three-city preview seed and are the documented by-design
baseline; the Checkpoint 2 files pass on either.

The same suites now run themselves: `.github/workflows/tests.yml` (AG-0063) creates a Postgres service,
applies the migrations, seeds the three-city preview plus demo offers, runs the backend suite with those
14 by-design tests named and deselected, then runs the frontend suite, the production build and
`scripts/agent_log_check.py`. It deploys nothing and needs no secret. A local run must match it:

```bash
cd backend && python -m pytest -n 0 -q          # 539 passed, 14 by-design failures
```

One operational note: the shared `ADMIN_TOKEN` stops working as soon as the first owner account exists
(checkpoint 12). A local database that already holds an owner will refuse it, so suites that rely on the
bootstrap token need `ADMIN_ALLOW_SHARED_TOKEN=1` set, or a fresh database.

### Uptime

`.github/workflows/uptime.yml` (AG-0065) probes the hosted service every fifteen minutes: `/api/health`
must answer 200 with `database: connected` and a migration revision, and `/`, `/api/public/config` and
`/api/public/locations` must answer 200. A failure turns the run red and GitHub emails the repository's
watchers. Every check is retried three times, fifteen seconds apart, before it is called a failure, so
the 502 that a redeploy produces for a few seconds does not read as an outage - the first manual run
caught exactly that, live. It is a synthetic check only - no cookies, no visitor data, no third party -
and it proves the site is up rather than healthy: a 500 storm on one form still passes. Set `BASE_URL` in
that file if the service ever moves.

### Conversion metrics

`GET /api/admin/metrics?days=30&city=&include_demo=false` returns the funnel - requests, asked,
responded, confirmed, quoted, accepted, booked, came - counted per lead over a cohort of requests made in
the window, with each rate against the stage immediately before it and `null` where a denominator is
empty. Demo rows are excluded unless asked for by name. It is first-party only: a `SELECT` against the
app's own tables, with no cookie, pixel, tracker or third party of any kind. The desk shows it on Today.

Checkpoint 2 frontend unit tests:

```bash
cd frontend
CI=true yarn test --watchAll=false --runInBand
```

Checkpoint 2 real-browser suite (mobile and desktop, read-only, needs Python `playwright` and Chromium):

```bash
T4T_BASE_URL=https://<preview-host> python3 tests/e2e/checkpoint2_browser.py --screenshots screenshots
```

It runs the 18 acceptance tests plus precedence and attribution tests, records every network request,
and writes `test_reports/checkpoint2_browser.json`.

## Data model

```
province_configs 1─┐
                   ├─< cities >─┐ 1
market_groups   1──┘            ├──< location_subareas
                                ├──< prospects            (shops we may call)
                                ├──< shops ──< shop_offers (partners; offer city = shop city)
                                │      └──< shop_service_cities >── cities (explicit extra service area)
                                ├──< interest_registrations ("coming soon", never a lead)
                                ├──< expansion_overrides    (Sam-approved gate exceptions)
                                └──< leads ──< lead_events  (timestamp, actor, event type, notes)
                                       ├──< lead_additional_cities (driver opt-in nearby cities)
                                       └──< quotes ── installs
```

Rules enforced by the schema:

- Planning prospect counts live on `market_groups` only; cities have no count column. No prospect rows are created from counts.
- Prospects, partner shops and offers are separate tables.
- Offers have no city column; the installation city is always the shop's city.
- A lead keeps four separate locations: driver location, requested city, landing-page city and original attribution, and the assigned shop.
- A city cannot be `live` without a recorded approval. Nothing launches automatically.
- An offer cannot be `active` unless tires, mounting, balancing, disposal and taxes are all included.
- `is_demo` flags keep demo shops, offers, leads, quotes and installs out of production results, metrics, reconciliation and expansion thresholds.
- `leads.lead_origin` keeps shop organic leads out of referral reconciliation.
- Sharing a market group grants no service relationship; serving another city requires an explicit `shop_service_cities` row.
- Tax components are unverified placeholders (`tax_components_verified = false`) and are never shown publicly.

## Public pages (Checkpoint 1)

| Path | Purpose |
|---|---|
| `/` | Homepage with city selector |
| `/ottawa`, `/toronto`, `/hamilton` | City pages. One domain, one path per city |
| `/tire-match` | Checkpoint 2 wizard: city/location and need selection only |
| `/internal/architecture` | Staging-only schema and seed review |

**City states.** `live` shows the approved hero and CTA. `planned` and `onboarding` show
"Coming soon — register interest" and never imply availability. `paused` shows a paused notice.
Only cities with `public_listing_enabled` have a page; all others return "not found".

**Staging review tools.** When `APP_ENV=staging`, a dark bar at the top lets a reviewer preview any
state without changing the database (or use `?preview_state=live|planned|onboarding|paused|actual`)
and inspect captured attribution. The bar is hidden by default, including on city pages and on a
shop's own private link; it appears only when a reviewer adds `?review=1` to the address, and stays
for that tab so paging through cities does not drop it. `?review=0` hides it again. The API disables
these tools in production.

**Attribution.** `city, source, campaign, shop, package, price, utm_source, utm_medium, utm_campaign,
referrer_url, landing_url` are captured on first landing into local storage and never overwritten by
navigation or by changing city. The selected city is stored separately. Internal links also keep the
query string.

## Tire Match wizard (Checkpoint 2)

The `/tire-match` page contains the first two steps only: city/location, followed by tire need. The city
choices come from the public, database-backed locations API. Postal code and travel radius are optional.
Need selection supports two tires, four tires, winter changeover, repair/inspection, and guidance. The
winter and repair follow-up questions appear only when relevant.

City precedence is strict: (1) a valid listed city in the URL (`?city=ottawa`), (2) saved wizard
progress, (3) nothing selected, and the driver must choose. The city chosen elsewhere on the site or
on an earlier visit is never used. A URL city is applied once per browser session, so a refresh does
not undo a manual change. If a URL city replaces a different saved city, the wizard returns to Step 1
and keeps every other answer. None of this touches the original attribution record.

The wizard shows progress as steps 1 and 2 of 6 and saves partial answers in the browser. This checkpoint
does not collect contact information, create a lead, submit a request, or write to the server. Original
attribution stays in the existing 30-day store; the driver's selected city and wizard progress are stored
separately. Later wizard steps are not included.

**SEO.** Every page is `noindex` today. A city page becomes indexable only when
`SITE_INDEXING_ENABLED=true` **and** `cities.seo_indexable` **and** the city is `live`.

## Analytics and tracking

The application loads no analytics, tracking, session-recording or third-party scripts. The PostHog
snippet and the platform script that came with the original workspace template were removed from
`frontend/public/index.html` on 2026-11-24, and must not be replaced by another provider without Sam's
approval. `frontend/src/lib/noAnalytics.test.js` and browser test 19 fail if any return.

### Development-preview tooling (not application code)

A development preview (the workspace dev server, `yarn start`) carries tooling that the application
does not contain and that `yarn build` never includes:

| Item | Added by | Status |
|---|---|---|
| Session recorder `/__emergent_overlay__/recorder.js` (rrweb) | Workspace dev server, through the dev-only package `@emergentbase/overlay` | **Switched off** on 2026-11-24 at Sam's request. `craco.config.js` forces `EMERGENT_OVERLAY_RRWEB`, `EMERGENT_OVERLAY_NETWORK` and `EMERGENT_OVERLAY_FAB` off before the overlay loads. Guarded by `noAnalytics.test.js` and browser test 19 |
| Error overlay and preview health probe (`/__emergent_overlay__/report`, `/health`) | Same package | Still on. It posts a small same-origin status message (page path and any runtime errors) to the workspace's own dev server; the workspace uses it to know the preview is healthy. It can be removed completely by starting the dev server with `DISABLE_EMERGENT_OVERLAY=true` |
| Cloudflare beacon (`static.cloudflareinsights.com`, `/cdn-cgi/rum`) and `cf_clearance` cookie | The preview host's network edge | Cannot be controlled from this repository. It is not present when the build is served anywhere else |

The dev server also sends `Referrer-Policy: no-referrer` (set in `craco.config.js`, review previews only), so
campaign and attribution values in the page address are not attached as a Referer header to requests made by
the page, the overlay or the preview host's scripts. No production hosting setting is changed by this.

These are platform development tools, not application dependencies. The only third-party requests
the production bundle makes are font files from Google Fonts (a known third-party asset request: GET
only, no cookie, no script, no wizard input).

## Location seeds and what the tests expect

There are two seeds, and two kinds of backend test:

| | Full directory seed (`python seed.py`) | Three-city preview seed (`python seed.py --review-cities-only`) |
|---|---|---|
| Contents | 14 market groups, 45 cities, 3 Toronto subareas, 348 planning total, Ontario and Quebec | Ottawa, Toronto, Hamilton; 3 parent groups with zero counts; Ontario only |
| Used for | Staging and production | Checkpoint 2 preview only |
| Full-directory integrity tests (`test_checkpoint0.py`, `test_checkpoint1.py`) | Expected to pass | 14 fail by design |
| Three-city preview tests (`test_checkpoint2_seed.py`, `test_checkpoint2_no_writes.py`) | `test_checkpoint2_seed.py` refuses to run over a full directory | Pass |

The failures on the preview seed are expected and are not defects: those tests assert all 14 groups,
all 45 cities, the Toronto subareas, the 348 planning total and the Gatineau/Quebec rows. The directory
counts the brief's 28 cities plus the 17 markets the Overture shop import placed prospects in; see
`backend/seed_data.py` for the list and the reason each added city is `planned` and unlisted. Do not change
the seed or the tests merely to make them pass. **The three-city preview is not production-ready.**
Before public launch, either restore the full location seed or split the suites explicitly into
full-directory integrity tests and three-city preview tests.

## Deployment notes

A Railway staging host exists and is measured, not assumed: `https://t4.up.railway.app` serves the
built frontend, `GET /api/health` returns `ok` with `database: connected`, `migration_revision: "0017"`
and `environment: "staging"`, and that database is the Supabase project. `main` deploys itself - Railway
builds the branch and runs `alembic upgrade head && python seed.py` on start, so merging to `main` is
also a migration and a seed. Production traffic is not approved: indexing is off, every offer is demo,
and no shop has signed. Vercel is not used. Earlier notes here said nothing was deployed; they were
wrong and are corrected by this line.

The container start command seeds demo shops only when the host sets `SEED_DEMO_DATA=on` (staging or
development). Leave it unset on any host real visitors can reach.

Demo offers are loaded with `python seed.py --review-cities-only --with-demo-offers`. That command
creates the `is_demo` partner ABC Auto and four offers, refuses to run when `APP_ENV` is not `staging` or
`development`, and the public matcher hides `is_demo` rows whenever `APP_ENV=production`.

1. **Railway**: add a PostgreSQL service and a service from this repo with root directory `backend`.
   Set `DATABASE_URL`, `APP_ENV`, `SITE_INDEXING_ENABLED`, `CORS_ORIGINS`. `railway.json` runs
   `alembic upgrade head && python seed.py` before starting the API and uses `/api/health` as health check.
2. **Vercel**: import the repo with root directory `frontend` and set `REACT_APP_BACKEND_URL`.
3. Staging and production must use **separate databases**. A separate production database is mandatory
   before Checkpoint 13. Demo data is only ever loaded into staging.
4. Before Checkpoint 13: Sam verifies tax settings and marks them verified (admin task to be built).

## Adding a city or market

Add it to `backend/seed_data.py` and run `python seed.py`. New cities start as `planned` and unlisted.
No application code changes are required.
