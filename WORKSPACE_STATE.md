# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.

Updated: 2026-12-08 (Checkpoint 7 built and verified; see `AGENT_LOG.md` AG-0002)

## Current baseline
- Repository remote: https://github.com/sbnem68/tires
- Current branch: `main`
- Current main HEAD before this commit: `2fe9e8b` (WORKSPACE_STATE handoff). Recovery merge: `db315c0` (PR #7, squash).
- Latest verified checkpoint: Checkpoints 0, 1, 3, 4, 5 and 6 approved by Sam on 2026-12-08 ("i approve all logical changes"). Checkpoint 2 remains approved for development only. Checkpoint 7 is approved 2026-12-08, conditional on the flow staying logical and high-converting for the driver and on keeping shop onboarding in view ("approved as long as it is logical and high converting to the user(driver)... onboarding of the shops is where the revenue and reason for the flow comes"). No tags were created.
- Latest recovery action: PR #7 merged. History-only merge commit `065ed1a` (`-s ours`) accepted by Sam. Backup branch `backup/main-before-rebaseline-20261208` (`d49df04`) and recovery branch `recovery/rebaseline-main-from-checkpoint-2` (`065ed1a`) both kept.
- Latest push (2026-12-08 21:57 EST): `main` pushed to https://github.com/sbnem68/tires, `2fe9e8b..eb65f07`, fast-forward. Local `main` and `origin/main` are identical (0 ahead, 0 behind).
- Latest build action (2026-12-08): driver-facing polish on Steps 3-5 - price-led offer cards, real price ordering, a budget cap that reveals above-budget offers instead of dead-ending, change-size recovery, two-column preference answers on phones, and a six-step progress track. Pushed to `origin/main` as `eb65f07`.
- Latest test status (local, 2026-12-08 after Checkpoint 7 interest slice): frontend 70 of 70 (7 suites); backend 113 pass and 14 fail on the three-city seed plus demo offers (by design: 13 assert the full 28-city directory, 1 asserts the architecture endpoint is hidden in production); 72 pass and 9 fail on the full 28-city seed (by design: they assert the restricted three-city state); browser Checkpoint 2 54 of 54; Checkpoint 3 manual checks pass; Checkpoint 4 browser run passes at 390x844 and 1440x900; production build compiles.
- Latest migration head: `0003_active_offer_unique_index` (single head). No new migration was needed for Checkpoints 4 to 6.
- Seed mode in use: local `python seed.py --review-cities-only --with-demo-offers` (Ottawa, Toronto, Hamilton plus the `is_demo` partner ABC Auto and four offers).
- Known product gaps: lead routing, quotes and booking do not exist yet (Checkpoints 8-9), so every request lands in the read-only operator inbox for a human reply; budget tiers start at "Under $400"; the city badge reads "Not open for requests yet" while demo prices are shown, because Ottawa is `onboarding` in the seed.
- Known blockers: no Railway access (credential request declined, dashboard logged out, preview domain returns Railway 404); **GitHub access is resolved** (GitHub CLI authenticated in the Perplexity cloud sandbox; `main` pushed 2026-12-08, see `AGENT_LOG.md` AG-0001) — pushes from a sandbox without `gh` still need Sam's token; Wheel-Size widget shows "Domain Not Authorized" and its selection events are undocumented, so widget selection is not captured; no real partner data; admin page is token-gated rather than account-based.
- Approved next action: Checkpoint 8 (lead routing and shop workflow), which is also where shop onboarding starts, only after Sam approves that checkpoint. Separately, the live preview needs `DATABASE_URL` and `alembic upgrade head` on Railway before any driver can get past the first screen.
- Prohibited next actions: starting Checkpoint 8 without approval, deploying, running migrations against Railway, modifying Railway settings, touching `asb1.up.railway.app` (unrelated application), force-push, reset, rebase.

## Local environment
- Local repository location: `/app` (remote `https://github.com/sbnem68/tires`; reuse it, do not re-clone)
- Backend run command: `cd backend && DATABASE_URL=... APP_ENV=staging /tmp/venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8001`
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
- What the next agent must do first: read this file, confirm `git status` and `git fetch origin`. If the working tree has local commits, they exist only on this machine; ask Sam how to authenticate a push before attempting to publish them.
- What the next agent must not do: deploy, run migrations on Railway, change Railway settings, touch `asb1.up.railway.app`, start Checkpoint 8, tag anything approved, put a secret in chat or in the repository.
- Current approval status: Checkpoints 3-7 approved 2026-12-08; Checkpoint 2 approved for development only. Deployment not approved.
- Outstanding Sam decisions: approve Checkpoint 8 and the shop onboarding path (and set `NOTIFY_TRANSPORT`, `SMTP_*`, `OPERATOR_ALERT_EMAIL` and `PUBLIC_APP_URL` when CP7 goes live); choose and enter the live `DATABASE_URL`; decide whether to add budget tiers below $400; authorize the Wheel-Size domains for the preview and production hosts; supply or approve real partner and offer data; decide which Railway project and service own `t4t.up.railway.app`; database choice (Railway Postgres or Supabase, and which pooler port); approve migrations and seed mode for preview; whether to delete the unused Railway Postgres.
