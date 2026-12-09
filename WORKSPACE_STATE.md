# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.

Updated: 2026-12-08, 22:45 EST (Checkpoint 8 three slices in; see `AGENT_LOG.md` AG-0011 for the
newest entry and its Status Snapshot for the one-screen version of this file)

## Current baseline
- Repository remote: https://github.com/sbnem68/tires
- Current branch: `main`
- Current main HEAD: `88e0093` (Checkpoint 8, operator screen). Earlier this session: `d05c884`
  (availability conversation), `1a24584` (product model), `ba44dc5` (prospect status + sign shop),
  `960fdc2` (admin shop-onboarding page), `1fa8217` (prospect intake), `6c3d98e` and `118a585`
  (Checkpoint 7 close-out), `e5b1b64` (log rules). Recovery merge: `db315c0` (PR #7, squash).
- Latest verified checkpoint: Checkpoints 0, 1, 3, 4, 5 and 6 approved by Sam on 2026-12-08 ("i approve all logical changes"). Checkpoint 2 remains approved for development only. Checkpoint 7 is approved 2026-12-08, conditional on the flow staying logical and high-converting for the driver and on keeping shop onboarding in view ("approved as long as it is logical and high converting to the user(driver)... onboarding of the shops is where the revenue and reason for the flow comes"). No tags were created.
- Latest recovery action: PR #7 merged. History-only merge commit `065ed1a` (`-s ours`) accepted by Sam. Backup branch `backup/main-before-rebaseline-20261208` (`d49df04`) and recovery branch `recovery/rebaseline-main-from-checkpoint-2` (`065ed1a`) both kept.
- Latest push (2026-12-08 22:42 EST): `main` pushed to https://github.com/sbnem68/tires through `88e0093`. Local `main` and `origin/main` are identical (0 ahead, 0 behind). Every slice this session was pushed with its own `AGENT_LOG.md` entry and its own commit.
- Latest build action (2026-12-08): Checkpoint 8 in three slices on `main` - prospect intake from Sam's
  348-shop list with the onboarding order, call recording and prospect-to-shop conversion (`1fa8217`,
  `960fdc2`, `ba44dc5`); the availability conversation in `backend/routing.py` with a signed shop able
  to hold agreed offers before launch (`d05c884`); and the operator panel on `/admin/leads` (`88e0093`).
  Earlier the same day: the product model recorded as binding and the driver copy moved from
  "confirmed offers" to "available offers" (`1a24584`).
- Latest test status (local, 2026-12-08 after the Checkpoint 8 operator screen): frontend 92 of 92
  across 9 suites; backend 181 pass and 14 fail on the three-city seed plus demo offers (by design -
  the same 14 that failed before this slice: 9 full-28-city directory tests in `test_checkpoint0`,
  4 in `test_checkpoint1` including a stale `test_no_public_write_endpoints_exist` that predates the
  Checkpoint 7 public routes, and the staging architecture-endpoint test); production build compiles.
  Never "fix" a by-design failure by changing the test or the seed.
- Latest migration head: `0003_active_offer_unique_index` (single head). No new migration was needed for Checkpoints 4 to 6.
- Seed mode in use: local `python seed.py --review-cities-only --with-demo-offers` (Ottawa, Toronto, Hamilton plus the `is_demo` partner ABC Auto and four offers).
- Known product gaps: quotes and booking do not exist yet (Checkpoint 9), so a confirmed lead currently
  ends at "can book" with nothing to click; lead status transitions past `matched` are unbuilt; real
  shops hold no agreed offers locally, so the first real availability conversation needs one signed
  shop's prices imported; budget tiers start at "Under $400"; the city badge reads "Not open for
  requests yet" while demo prices are shown, because Ottawa is `onboarding` in the seed.
- Known blockers: no Railway access (credential request declined, dashboard logged out, preview domain returns Railway 404); **GitHub access is resolved** (GitHub CLI authenticated in the Perplexity cloud sandbox; `main` pushed 2026-12-08, see `AGENT_LOG.md` AG-0001) — pushes from a sandbox without `gh` still need Sam's token; Wheel-Size widget shows "Domain Not Authorized" and its selection events are undocumented, so widget selection is not captured; no real partner data; admin page is token-gated rather than account-based.
- Approved next action: continue Checkpoint 8 with quotes and booking on top of a recorded confirmation
  (quote with its 72-hour expiry, then a booking the backend refuses without a confirmation). The
  availability gate already refuses to open without one. Separately, the live preview needs
  `DATABASE_URL` set in the Railway environment before any driver can get past the first screen.
- Prohibited next actions: deploying, running migrations against Railway, modifying Railway settings,
  touching `asb1.up.railway.app` (unrelated application), force-push, reset, rebase, tagging an approved
  checkpoint, and beginning Checkpoint 9's wider scope without Sam's approval of the quote/booking
  slice.

## Local environment
- Local repository location: `~/work/tires` in this cloud sandbox (remote `https://github.com/sbnem68/tires`; reuse it, do not re-clone). Earlier sessions used `/app`; that path is historical.
- Backend run command: `cd backend && DATABASE_URL="postgresql+psycopg://t4t:t4tlocal@127.0.0.1:5432/tires" APP_ENV=staging ADMIN_TOKEN=test-token python3 -m uvicorn server:app --host 127.0.0.1 --port 8001`. Use `python3`; there is no `/tmp/venv` here. A stale API process serves 404 for newly added routes, so restart it after pulling.
- Frontend run command: `cd frontend && PORT=3000 BROWSER=none yarn start` (proxies `/api` to 127.0.0.1:8001)
- Test commands: `cd backend && DATABASE_URL=postgresql://t4t:t4tlocal@127.0.0.1:5432/tires APP_ENV=staging /tmp/venv/bin/python -m pytest -n 0 -q`; `cd frontend && CI=true yarn test --watchAll=false`; browser: `tests/e2e/checkpoint2_browser.py`, `tests/e2e/checkpoint3_browser.py`, `tests/e2e/checkpoint4_browser.py` (set `T4T_BASE_URL`, `PLAYWRIGHT_CHROME_EXECUTABLE_PATH`)
- Production build command: `cd frontend && CI=true yarn build`
- Local Postgres status: system cluster 18/main on port 5432; role `t4t` (password `t4tlocal`); databases `tires` and `full28`. Background services may not survive a machine sleep; restart uvicorn and the dev server if a request fails.
- Seed status: `tires` has the three review cities plus the four demo offers; `full28` has the full 28-city seed without demo offers.

## Railway
- Preview URL: https://t4t.up.railway.app
- Railway project: none found. The only project this agent can access is "Tires4Today Build Audit" (`0ad4232e`), and it has no service on that domain.
- Connected repository: none found for the preview URL
- Deployment branch: unknown (no service)
- Automatic deployment status: unknown (no service)
- Database status: the project has one Railway Postgres service (template, deployed 2026-12-09 by this agent, empty, no domain, no TCP proxy). Nothing is connected to it. Sam mentioned a Supabase pooler; undecided, and the connection string must be entered in Railway directly, never in chat.
- Current deployed commit: none. `GET https://t4t.up.railway.app/` returns 404 "Application not found" (Railway fallback).
- Deployment authorization status: not authorized. Deployment gate (10 conditions) not met.

## Handoff
- What the next agent must do first: read `AGENTS.md`, the `AGENT_LOG.md` Status Snapshot, then this
  file's current baseline. Run `git fetch origin` and `git log --oneline -10`; HEAD at handoff is
  `88e0093` and the tree is clean. Then read `ROADMAP.md` section 1a, which now binds every driver-facing
  screen, and continue with the next action named in the newest `AGENT_LOG.md` entry.
- What the next agent must not do: deploy, run migrations on Railway, change Railway settings, touch `asb1.up.railway.app`, start Checkpoint 8, tag anything approved, put a secret in chat or in the repository.
- Current approval status: Checkpoints 0, 1 and 3-8 approved on 2026-12-08 (Checkpoint 1 from
  2026-11-24); Checkpoint 2 approved for development only. Deployment not approved.
- Outstanding Sam decisions: approve Checkpoint 8 and the shop onboarding path (and set `NOTIFY_TRANSPORT`, `SMTP_*`, `OPERATOR_ALERT_EMAIL` and `PUBLIC_APP_URL` when CP7 goes live); choose and enter the live `DATABASE_URL`; decide whether to add budget tiers below $400; authorize the Wheel-Size domains for the preview and production hosts; supply or approve real partner and offer data; decide which Railway project and service own `t4t.up.railway.app`; database choice (Railway Postgres or Supabase, and which pooler port); approve migrations and seed mode for preview; whether to delete the unused Railway Postgres.
