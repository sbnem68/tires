# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.
> Displaced snapshot lines, the 2026-12-09 and 2026-12-10 state narratives, and every superseded
> baseline bullet are kept verbatim in
> [`agent_log/WORKSPACE_STATE_ARCHIVE.md`](./agent_log/WORKSPACE_STATE_ARCHIVE.md), so this file holds
> one current line instead of a stack that has to be read from the top down.

- Updated: 2026-12-31 00:19 UTC (AG-0323 - `main` is `112b3b4`, the squash of PR #172; this slice is documentation on `docs/ag0323-phase4-plan`, nothing deployed, no hosted database migrated, no real email sent. **Phase 4 of the transactional outbox is planned and not built.** The plan is written from a review of what phases 1 to 3 actually delivered: four of twenty-six email kinds are queued, twenty-two still send inside the request, and three gaps have to close before any of them move - `queue_many` does not check the do-not-contact list that `send` checks, no kind whose body dies before the retry budget can be queued safely (`admin_signin` links last twenty minutes against a retry that lands at twenty-one), and one seven-hour budget fits no single audience. The finding that changes the shape of the work is that the call sites, not the queue, carry the risk: receipts mark themselves sent on `ok`, the manual receipt route turns a failure into a 502, the unavailable-driver followup closes on `ok`, and the shop ask raises 409 on suppression, so each has to be retaught `queued` the way the welcome and decline routes were. The plan orders the slices driver promise, shop operations, desk-internal, outreach, with access links never unless the drain learns expiry. **The logs were also brought level with reality**: the state baseline and test state had stood at AG-0305 while `main` moved through three more slices, and they now name PR #173's green run. **Evidence**: no code changed, so the last green run remains PR #173's `52868583864` at backend 953 passed with 14 deselected, frontend 543 across 52 suites, log green; the log gate passes on 323 entries. **Remaining**: the three gaps and the owner decisions the plan lists, then 4a.)

## Current baseline
- Current state (2026-12-31, AG-0323): `main` is `112b3b4`, the squash of PR #172, which follows `291c901` (the squash of #171, the scheduled outbox drain) and the phase-1 merge before it. On the trunk the transactional outbox covers four email kinds - the booking pair, the shop welcome and the decline note - with a five-minute scheduled drain, and the shared fast path reports a pending retry from the outbox row rather than a leftover scheduled time. PR #173, the decline slice plus that fast-path hardening, is green on all three jobs and open for review; it is not merged. Phase 4 is planned in `docs/TRANSACTIONAL_OUTBOX_PLAN.md`, not started. Nothing is deployed and no migration has run against a hosted database, so every claim here is code and test evidence.
- Test state (2026-12-31, AG-0323): the last green run is PR #173's `52868583864` at backend **953 passed, 14 deselected** in 50.57s, frontend **543 passed across 52 suites**, log 6s; the same branch's earlier run `52868250598` agreed at the same counts. The local sandbox that built the decline slice runs the backend suite itself - PostgreSQL 18 on `127.0.0.1:5432` with the `tires_test` database - and reproduced 953 passed with only the 14 by-design failures; the frontend suite still runs only in CI there because the sandbox has no `node_modules`. Before the outbox phases the trunk stood at 850 passed, so the queue work has added 103 backend tests and 24 frontend ones.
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
- What the next agent must do first: read `AGENTS.md`, the `AGENT_LOG.md` Status Snapshot, this file's Current baseline, and `docs/SHOP_VALUE_MAP.md` before touching anything a shop sees, pays, or is trusted with. `main` is `679753b` (protected by `backend`, `frontend`, and `log` checks; mirrored to `sbnem68/tires-backup`, level at that commit). Every change must survive the craft duty in `AGENTS.md` step 5 as well as conversion affinity: name the failure it prevents, the evidence behind it, and the answer you turned down. `ROADMAP.md` section 1a still binds every driver-facing screen. Open commercial/staging decisions live in `docs/SHOP_VALUE_MAP.md` **section 4** (items 1, 2, and 5: `source=shop_link` $0 billing, photo signage moderation, and staging mail transport); items 3 (same-FSA blind labels) and 4 (Rack Drop multi-match links) are already closed.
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
- Outstanding Sam decisions: `source=shop_link` $0 billing vs fee attribution, shop photo signage moderation policy, staging real mail transport credentials (`SMTP`/`Resend`/`Postmark` via `/admin/settings` or env) + verified delivery, Slice 2 product choices (`0027`, multi-shop asks, options compare), and production launch approval (authorizing hosted DB/domain/Wheel-Size/Railway ownership and budget tiers below $400 if desired).
- What the workflows need: `.github/workflows/post-visit-checkins.yml` runs every six hours and, like the receipt and nudge workflows beside it, needs `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` repository secrets; it fails loudly when absent. The `email-outbox.yml` clock is separate on purpose: it needs `ADMIN_BASE_URL` and a dedicated `OUTBOX_SCHEDULER_TOKEN` scheduler account (`python -m adminauth --name "Email outbox drain" --role scheduler`), so it can be revoked without stopping the other runs, and it fails loudly when either is absent.
