# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.
> Displaced snapshot lines, the 2026-12-09 and 2026-12-10 state narratives, and every superseded
> baseline bullet are kept verbatim in
> [`agent_log/WORKSPACE_STATE_ARCHIVE.md`](./agent_log/WORKSPACE_STATE_ARCHIVE.md), so this file holds
> one current line instead of a stack that has to be read from the top down.

Updated: 2026-12-29 01:52 UTC (AG-0267 - **both shop onboarding doors walked end to end and pinned with tests, the gaps logged with advice, and the missing demo application seeded, no DB migration.** Read the application, approval, conversion, welcome-mail, activation, visibility, nudge and seed code, then wrote `test_shop_conversion_journeys.py`, which follows a self-serve shop from `/for-shops` through the desk queue, one-click approval, the pre-filled four beats, its first price, the single `shop_went_live` mail, and the price appearing in public results, and follows an operator-signed shop from the prospect list through the welcome send to the same end state. `docs/SHOP_CONVERSION_AUDIT.md` records what already works, five verified gaps with advice (a converted prospect gets no link until the welcome is sent, so a later price reminder has no URL to point at; no redirects for guessed shop URLs; the shop history page has no link controls; planned-city public visibility unproven; the lander's jump anchor untested) and a five-question conversion micro-check now referenced from `AGENTS.md` and `docs/SHOP_VALUE_MAP.md` section 5. `seed.py` gains `--with-shop-application-demo`, one pending application in the desk queue so the approve-and-follow-the-link walk can be rehearsed, guarded to staging/development, idempotent by email, and creating no shop of its own. **Next: get CI green on the PR (`backend`, `frontend`, `log`), then take the five gaps in `docs/SHOP_CONVERSION_AUDIT.md` section 4 to Sam, starting with minting the intake link at conversion.**)

## Current baseline
- Current state (2026-12-29, AG-0267): `main` at `59514a9`, carrying PR #123 (the driver copy and root SEO polish from the AG-0265/AG-0266 patch stack); the shop conversion audit lives on `audit/shop-conversion-journey`. Schema is unchanged at `0026`: no migration landed with any of them, and no agent deployed by hand
- Test state (2026-12-29, AG-0267): the AG-0266 pull-request run was green on all three jobs (backend, frontend, log) after the copy and parity tests landed. The last totals recorded before it were backend **790 passed, 14 deselected** and frontend **451 across 45 suites**; CI is the authority on the current totals because the sandbox cannot run either suite
- Environment (2026-12-28, AG-0251): PostgreSQL 18 local cluster at `18/main`, role `postgres`/`postgres`, database `tires_test`; `DATABASE_URL="postgresql://postgres:postgres@localhost/tires_test" APP_ENV=staging NOTIFY_TRANSPORT=console`, then `python3 -m alembic upgrade head` and `python3 seed.py --review-cities-only --with-demo-offers` from `backend/`. Frontend needs `npm install --legacy-peer-deps --no-package-lock` because the repository has no `package-lock.json`, and runs with `CI=true npx craco test --watchAll=false`
- Repository remote: https://github.com/sbnem68/tires

## Local environment
- Local repository location: `~/work/tires` in the sandbox that built AG-0001 to AG-0013. The sandbox
  that built AG-0014 and AG-0015 had no such directory and cloned fresh to `/tmp/tires` (remote
  `https://github.com/sbnem68/tires`). Check which one exists before cloning again. Earlier sessions
  used `/app`; that path is historical.
- Backend run command: `cd backend && DATABASE_URL="postgresql+psycopg://t4t:t4tlocal@127.0.0.1:5432/tires" APP_ENV=staging ADMIN_TOKEN=test-token python3 -m uvicorn server:app --host 127.0.0.1 --port 8001`. Use `python3`; there is no `/tmp/venv` here. A stale API process serves 404 for newly added routes, so restart it after pulling.
- Frontend run command: `cd frontend && PORT=3000 BROWSER=none yarn start` (proxies `/api` to 127.0.0.1:8001)
- Python in the AG-0014 and AG-0015 sandbox: 3.14 with `/tmp/venv`. `requirements.txt` does not resolve there (a
  `google-api-core` 2.33.0 / `grpcio-status` conflict), so the backend was installed by hand:
  `fastapi==0.110.1 uvicorn==0.25.0 sqlalchemy>=2.0.43 alembic==1.20.1 psycopg==3.3.9 pydantic==2.14.3
  pytest==9.2.0 python-dotenv python-multipart httpx email-validator requests`. SQLAlchemy 2.0.36 fails
  on 3.14; 2.1.x works. `ADMIN_TOKEN=test-token` must be in the environment: `AGENTS.md` documents it
  and the admin tests depend on it
- Seed in that sandbox: `APP_ENV=staging` is required or `--with-demo-offers` refuses to run
- Frontend in that sandbox: Node 20 with `yarn` 1.22.22 installed globally; `node_modules` was not
  committed, so every fresh clone needs `yarn install --frozen-lockfile`
- Test commands: `cd backend && DATABASE_URL=postgresql://t4t:t4tlocal@127.0.0.1:5432/tires APP_ENV=staging ADMIN_TOKEN=test-token /tmp/venv/bin/python -m pytest -n 0 -q`; `cd frontend && CI=true yarn test --watchAll=false`; browser: `tests/e2e/checkpoint2_browser.py`, `tests/e2e/checkpoint3_browser.py`, `tests/e2e/checkpoint4_browser.py` (set `T4T_BASE_URL`, `PLAYWRIGHT_CHROME_EXECUTABLE_PATH`)
- Production build command: `cd frontend && CI=true yarn build`
- Local Postgres status: system cluster 18/main on port 5432; role `t4t` (password `t4tlocal`); databases `tires` and `full28`. Background services may not survive a machine sleep; restart uvicorn and the dev server if a request fails.
- Seed status: `tires` has the three review cities plus the four demo offers; `full28` has the full 28-city seed without demo offers.

## Railway

Measured 2026-12-09 by AG-0062 with plain HTTP, because the notes in this section had drifted badly
(they said "no service" and a 404 on a different hostname).

**Re-measured 2026-12-13 by AG-0142, AG-0143, AG-0157, AG-0159, AG-0167 and AG-0182, so the figures in the bullets
below are historical:** `GET /api/health` -> 200 with `migration_revision` `0020`, `environment` staging and mail transport
console with `delivers` false; `GET /` -> 200 serving bundle `main.ba7220bf.js` (963,104 bytes, the PR #55 button build,
unchanged through the #56 and #57 merges because neither touched frontend source); the page is served
`no-cache, must-revalidate` with an ETag and the hashed bundle `immutable`. The hosted database is at `0020` with 23 public
tables, 22 of them with row level security and 0 policies - the `0012` and 17-of-18 figures below predate six migrations.


- Live host: `https://t4.up.railway.app` (note: `t4`, not `t4t`, which is the hostname older notes name
  and which is not the service this repository deploys)
- `GET /api/health` -> 200 `{"status":"ok","database":"connected","migration_revision":"0012","environment":"staging"}`
  so the host is at the same migration head as `main` and the local test database
- `GET /` -> 200, the built frontend; `/api/public/config` -> `{"environment":"staging","preview_enabled":true,"site_indexing_enabled":false}`
- `GET /api/public/locations` -> three cities; `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16`
  -> five offers, every one `Demo Hamilton Tire North` / `South` (demo data, `is_demo = true`)
- `GET /api/admin/me` without a token -> 401, so the admin gate is live on the host too
- Which database backs it: **answered by Sam (2026-12-09) - the Supabase project**. Measured read-only in
  AG-0064: that database is at `0012`, RLS is on for 17 of 18 public tables (`alembic_version` off by
  design), there are zero policies so it is default deny, every table is owned by `postgres` (which
  bypasses RLS, which is why the app works), and the project's anon key is refused with `42501` on
  `leads`, `shops`, `quotes`, `installs` and `admin_users`. A9 is closed
- Railway project ownership, service name, backup retention and whether the deployment is the one Sam
  intends to keep: still unknown from this sandbox, and changing any Railway setting is prohibited
- Deployment authorisation: still not approved by Sam for production traffic. The staging host is
  reachable and is being treated here as staging, not as a launch

## Handoff
- What the next agent must do first: read `AGENTS.md`, the `AGENT_LOG.md` Status Snapshot (the newest block names the real HEAD, test counts and next action), then this file's Current baseline, then `docs/SHOP_VALUE_MAP.md` before touching anything a shop sees, pays or is trusted with. Run `git fetch origin` and `git log --oneline -10`; HEAD at handoff (2026-12-28, AG-0251) is `dcce3e1` and the tree is clean. `ROADMAP.md` section 1a still binds every driver-facing screen. The instruction outstanding from the newest entries is not code: the five leaks in `docs/SHOP_VALUE_MAP.md` section 4 are commercial decisions for Sam, and the free `source=shop_link` path is the one that costs money, because a shop can publish that link and never pay for a visit it generated
- What the next agent should know before touching prices: the self-publish band is 20% with a $25 floor
  and a $300 ceiling (`intake.inside_publish_band`, AG-0096). A change outside it still lands as `draft`,
  so the shop's live price comes off the site until an operator approves - that trade-off is a recorded
  open product question (AG-0094), not a defect, and changing it needs a schema change and Sam's word
- What the next agent must not do: deploy, run migrations on Railway, change Railway settings, touch `asb1.up.railway.app`, start Checkpoint 8, tag anything approved, put a secret in chat or in the repository.
- Supabase (connected 2026-12-09, and confirmed by Sam as the database the live host reads; the numbers
  below are the AG-0064 measurement and have not been re-measured since - AG-0090 read the hosted project
  at `0017`, and the Railway host now reports `0018`): project
  `sbnem68's Project` (`yhvnhzkwbvbfpozofjnw`, us-east-1, ACTIVE_HEALTHY). Measured read-only on
  2026-12-09 (AG-0064): `alembic_version` = `0012`, 18 public tables, `rowsecurity` on for 17
  (`alembic_version` off by design), `pg_policies` = 0, all tables owned by `postgres`
  (`rolbypassrls = true`), and the anon key refused with `42501 permission denied` on `leads`, `shops`,
  `quotes`, `installs` and `admin_users` through PostgREST. Migration `0012` is therefore applied where
  it matters; the earlier note that this project sat at `0010` with every table open was stale and is
  corrected here. The one assumption to keep in mind: the app works with RLS on because it connects as
  the table owner - pointing `DATABASE_URL` at a non-owner role would make queries return zero rows
  instead of failing loudly
- Current approval status: Checkpoints 0, 1 and 3-8 approved on 2026-12-08 (Checkpoint 1 from
  2026-11-24); Checkpoint 2 approved for development only. Deployment not approved.
- Outstanding Sam decisions: review the CP8 quote/booking slice and approve a driver-facing quote page
  if that is the next step; approve Checkpoint 8 and the shop onboarding path (and set `NOTIFY_TRANSPORT`, `SMTP_*`, `OPERATOR_ALERT_EMAIL` and `PUBLIC_APP_URL` when CP7 goes live); choose and enter the live `DATABASE_URL`; decide whether to add budget tiers below $400; authorize the Wheel-Size domains for the preview and production hosts; supply or approve real partner and offer data; decide which Railway project and service own `t4t.up.railway.app`; database choice (Railway Postgres or Supabase, and which pooler port); approve migrations and seed mode for preview; whether to delete the unused Railway Postgres.

## Handoff
- What the next agent must do first: read `AGENTS.md`, then `AGENT_LOG.md` - the Rules, the one Status Snapshot line and the live entries - then the index of every part in `agent_log/`. `main` is `e227a48` and no code work is queued behind it. What stays open is decisions, not build: Slice 2's three product choices (`0027`, multi-shop asks and options compare) and the four commercial decisions in `docs/SHOP_VALUE_MAP.md` section 4 are Sam's
- What protects the work: `main` requires the `backend`, `frontend` and `log` checks with admins enforced, refuses force pushes and deletion, and is mirrored to the private `sbnem68/tires-backup`, refreshed after every merge
- What the workflows need: `.github/workflows/post-visit-checkins.yml` runs every six hours and, like the receipt and nudge workflows beside it, needs `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` repository secrets; it fails loudly when they are absent
- What is recorded, not decided: `source=shop_link` attribution, shop photo signage moderation, Rack Drop single-match locking, `install_per_day` capacity enforcement, the console mail transport and the rest of `docs/SHOP_VALUE_MAP.md` section 4 stay open until Sam answers them
