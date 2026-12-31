# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.
> Displaced snapshot lines, the 2026-12-09 and 2026-12-10 state narratives, and every superseded
> baseline bullet are kept verbatim in
> [`agent_log/WORKSPACE_STATE_ARCHIVE.md`](./agent_log/WORKSPACE_STATE_ARCHIVE.md), so this file holds
> one current line instead of a stack that has to be read from the top down.

- Updated: 2026-12-31 23:05 UTC (AG-0351 - the armed drain is proven against the live host: dispatched run `53052317892` authenticated with the shared scheduler credential on both outbox routes, read `Due: 0  Pending: 0  Gave up: 0` and drained `Attempted: 0  sent: 0`, so the fallback works and no message was waiting. Pull request #198 is on `main` as `c161ab5`. **Measured and unfixed:** the scheduled workflows here fire about three times a day - drain at 03:45, 11:38, 18:59 UTC, Uptime on the same beats two days running, reminders once all day on an hourly cron - so every guarantee resting on those clocks, the five-minute booking-release drain above all, is weaker than its comment says; the remedy is a hosted clock or rewritten guarantees and the choice is the owner's. No code changed, no secret created, read or printed, no hosted database read or written, no email sent.)

## Current baseline
- Current state (2026-12-30, AG-0305): `main` is `ae5f197`, the AG-0304 record of PR #154, which follows `5fa690e` (AG-0301, the squash of #153) and `c5ea0b0` (AG-0297, the squash of #151). It carries the launch-audit answers - a future visit needs a second confirmation, and the four-tire offer card reads as English - and the relay work: the seven AG-0301 findings fixed by the journey-recovery patch, the plan that ordered them, and the retired host out of both scheduler workflows and the roadmap. Nothing is deployed and no migration has run, so every fix here is code and not evidence.
- Test state (2026-12-30, AG-0305): the last green run is PR #154's `52793114674` at backend **850 passed, 14 deselected** in 57.72s, frontend **519 passed across 50 suites**, log 5s, and the same tree passed PR #153's `52792599419` at the same counts. Local frontend in the sandbox that built the journey-recovery slice agrees at 50 suites and 519 tests; the backend suite cannot run there (no PostgreSQL and no backend dependencies), so CI is its only authority. Before this week it was 511 across 49 suites, so eight tests and one suite are new on `main`.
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
- Emergent workspace at `/app` (AG-0342): the container can restart without warning, and PostgreSQL then comes back
  empty and stopped, so run `sh scripts/local_preview_db.sh` first. It rebuilds `tires_local` (what the preview reads
  through the gitignored `backend/.env`: review cities, demo shops, Hamilton and Toronto opened by the staging
  scenario) and `tires_test` (the CI seed, for the suite), on loopback with no credential, and prints the suite
  command. The agent cannot commit, branch or push from this workspace; the owner saves the tree to GitHub. The
  workspace also writes its own preview host into `CHECKPOINTS.md` and `test_reports/` - leave those files out of a
  commit, because they rewrite recorded evidence. A hosted connection is saved in the workspace under the name
  `SUPABASE_POOLER_URL`; nothing in the application reads that name, it connects as the owning role and can
  therefore write, and it has only been used inside read-only transactions

## Railway

Measured 2026-12-09 by AG-0062 with plain HTTP, because the notes in this section had drifted badly
(they said "no service" and a 404 on a different hostname).

**Re-measured 2026-12-31 by AG-0342, which supersedes every hostname and revision further down this section.** The
live site is `https://tires4today.com`: `GET /api/health` -> 200 with `migration_revision` `0033`, `environment`
staging and mail transport `resend` with `delivers` true; `/api/public/config` -> staging with
`site_indexing_enabled` false. A public search for Hamilton 205/55R16 returns four prices labelled "Verified
Partner A" and "Verified Partner B". `https://t4.up.railway.app` now answers 404 "Application not found". The hosted
database, read through its pooler in read-only transactions as the owning role: `0033`, 35 public tables; 45 cities
with Hamilton and Toronto `live`, Ottawa `onboarding` and none indexable; 349 shops, of which 339 real `onboarding`
(four hold a link, none has posted a price), 6 real `inactive` and 4 demo `active`; 44 offers, every one on a demo
shop, 36 of them active and last confirmed 2026-12-30 23:39 UTC, so they stop showing about 2027-01-06 23:40 UTC
unless confirmed again; 6 leads, 4 quotes and 3 installs, every install at a demo shop and two of the three flagged
real; all four loyalty tables present and empty. `0033` reached the host with no hand-run migration: a merge to
`main` deploys, and `Dockerfile:58` runs `alembic upgrade head` at every start.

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
- What the next agent must do first: read `AGENTS.md`, the `AGENT_LOG.md` Status Snapshot, this file's Current baseline, and `docs/SHOP_VALUE_MAP.md` before touching anything a shop sees, pays, or is trusted with. Demand work starts from `docs/DEMAND_LOG.md`, whose gate column says what must be true before each method can start. The loyalty and referral programme is planned in `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` revision 4 (AG-0338): decisions D1 to D5 are settled there, but D2 still needs the counsel sign-off already open at `docs/ROUTE_PAST_80.md` G3 before any shop-facing word promises reaching a shop's customer list. Its primary loop is now the pass-on after an install (section 3.10), which needs no shop staff to act, with the counter card as the offline complement, and the tie between a customer and a shop is resolved by cross-reference on the contact already stored (section 3.11), sharing one normaliser with erasure; the build order puts L0 — a test with no tables, counted in 100 handovers — before L1, because it decides whether the programme is worth building and which of its two loops leads. `main` is `053c75c` (protected by `backend`, `frontend`, and `log` checks); the backup mirror's level should be re-checked rather than assumed. Every change must survive the craft duty in `AGENTS.md` step 5 as well as conversion affinity: name the failure it prevents, the evidence behind it, and the answer you turned down. `ROADMAP.md` section 1a still binds every driver-facing screen. Open commercial/staging decisions live in `docs/SHOP_VALUE_MAP.md` **section 4** (items 1, 2, and 5: `source=shop_link` $0 billing, photo signage moderation, and staging mail transport); items 3 (same-FSA blind labels) and 4 (Rack Drop multi-match links) are already closed.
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
- Outstanding Sam decisions: `source=shop_link` $0 billing vs fee attribution, shop photo signage moderation policy, staging real mail transport credentials (`SMTP`/`Resend`/`Postmark` via `/admin/settings` or env) + verified delivery, Slice 2 product choices (`0027`, multi-shop asks, options compare), and production launch approval (authorizing hosted DB/domain/Wheel-Size/Railway ownership and budget tiers below $400 if desired); and, from AG-0342, what to do about the two installs recorded at demo shops but flagged real ($55 shown as owed and two installs counted in the channel report - correct the rows, or have the reports ignore any install at a demo shop), and which fee the planning documents should carry ($35 and $20 on all 349 shop rows and in code; $45 and $22.50 in `docs/INSTALL_GROWTH_PLAN.md` and `docs/GO_TO_MARKET_READINESS.md`).
- What the workflows need: `.github/workflows/post-visit-checkins.yml` runs every six hours and, like the receipt and nudge workflows beside it, needs `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` repository secrets; it fails loudly when absent. The `email-outbox.yml` clock is separate on purpose: its own `scheduler` account, `OUTBOX_SCHEDULER_TOKEN` (`python -m adminauth --name "Email outbox drain" --role scheduler`), so it can be revoked without stopping the other runs. It is armed today on the shared `SCHEDULER_TOKEN` instead (AG-0350), because the API and the allowlist already accept that credential on both outbox paths and a day of failed runs had left the queue with no clock behind it; the dedicated secret still wins the moment it is stored, with no edit to the workflow, and the one property the fallback costs is that revoking the shared token now also stops the drain. It fails loudly when `ADMIN_BASE_URL` and both tokens are absent.
