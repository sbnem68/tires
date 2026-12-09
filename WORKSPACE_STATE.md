# Tires4Today Workspace State

Updated: 2026-12-09

## Current baseline
- Repository remote: https://github.com/sbnem68/tires
- Current branch: `main`
- Current main HEAD before this commit: `398dfd37da7650a95f548d646c479d40a60a4f26` (verification report). Recovery merge: `db315c0` (PR #7, squash).
- Latest verified checkpoint: none approved beyond Checkpoints 0 and 1 (tags `checkpoint-0-approved`, `checkpoint-1-approved`). Checkpoints 2 and 3 are merged and verified locally; no approval tag exists. Sam has not tagged them.
- Latest recovery action: PR #7 merged. History-only merge commit `065ed1a` (`-s ours`) accepted by Sam. Backup branch `backup/main-before-rebaseline-20261208` (`d49df04`) and recovery branch `recovery/rebaseline-main-from-checkpoint-2` (`065ed1a`) both kept.
- Latest test status (local, recovery tree): frontend 45 of 45; backend 68 pass and 13 fail on the three-city seed (by design: they assert the full 28-city directory); 72 pass and 9 fail on the full seed (by design: they assert the three-city restricted state); browser 54 of 54 at 390x844 and 1440x900; production build compiles.
- Latest migration head: `0003_active_offer_unique_index` (single head)
- Seed mode in use: local `python seed.py --review-cities-only` (Ottawa, Toronto, Hamilton). No offers, shops or demo data seeded.
- Known blockers: Wheel-Size widget shows "Domain Not Authorized" until Sam authorizes domains with Wheel-Size. Preview service behind t4t.up.railway.app was not found (see Railway).
- Approved next action: inspection of the Railway preview only (done, read-only), then stop for Sam.
- Prohibited next actions: Checkpoint 4, tagging anything approved, deploying, running migrations against Railway, modifying Railway settings, touching `asb1.up.railway.app` (unrelated application), force-push, reset, rebase.

## Local environment
- Local repository location: `/app` (remote `https://github.com/sbnem68/tires`; reuse it, do not re-clone)
- Backend run command: `cd backend && DATABASE_URL=... APP_ENV=staging uvicorn server:app --host 127.0.0.1 --port 8001`
- Frontend run command: `cd frontend && PORT=8080 HOST=0.0.0.0 yarn start` (proxies `/api` to 127.0.0.1:8001)
- Test commands: `cd backend && pytest -n 0 -q`; `cd frontend && CI=true yarn test --watchAll=false`; browser: `tests/e2e/checkpoint2_browser.py`, `tests/e2e/checkpoint3_browser.py` (set `T4T_BASE_URL`, `PLAYWRIGHT_CHROME_EXECUTABLE_PATH`)
- Production build command: `cd frontend && yarn build`
- Local Postgres status: docker container `t4tpg` (postgres:16, port 5433, databases `tires` and `full28`); processes and containers may not survive a machine sleep.
- Seed status: `tires` has the three review cities; `full28` has the full 28-city seed.

## Railway
- Preview URL: https://t4t.up.railway.app
- Railway project: none found. The only project this agent can access is "Tires4Today Build Audit" (`0ad4232e`), and it has no service on that domain.
- Connected repository: none found for the preview URL
- Deployment branch: unknown (no service)
- Automatic deployment status: unknown (no service)
- Database status: the project has one Railway Postgres service (template, deployed 2026-12-09 by this agent, empty, no domain, no TCP proxy). Nothing is connected to it. Sam mentioned a Supabase pooler; undecided.
- Current deployed commit: none. `GET https://t4t.up.railway.app/` returns 404 "Application not found" (Railway fallback).
- Deployment authorization status: not authorized. Deployment gate (10 conditions) not met.

## Handoff
- What the next agent must do first: read this file, confirm `git status` and `git fetch origin`, then wait for Sam to say which Railway project and service own `t4t.up.railway.app` (or to create it).
- What the next agent must not do: deploy, run migrations on Railway, change Railway settings, touch `asb1.up.railway.app`, start Checkpoint 4, tag anything approved, put a secret in chat or in the repository.
- Current approval status: recovery merge approved. Checkpoints 2 and 3 not tagged. Deployment not approved.
- Outstanding Sam decisions: which project and service owns `t4t.up.railway.app`; database choice (Railway Postgres or Supabase, and which pooler port); approve migrations and seed mode for preview; Wheel-Size domain authorization; approve Checkpoints 2 and 3; whether to delete the unused Railway Postgres.
