# Railway agent brief — production cutover for tires4today.ca

Paste everything from "TASK" to "REPORT BACK" into the Railway agent. Fill the three
placeholders in INPUTS first. This brief is written to be executed, not interpreted.

---

## TASK

You are the agent creating the first production deployment of this repository on Railway.
Sam has authorised this scope on 2026-12-17. That authorisation covers, and only covers:

- creating one new Railway service and one new environment for production,
- running the existing boot migrations against the NEW production database,
- adding the custom domain `tires4today.ca` to that service.

It does not cover changing application code, merging to `main`, touching the existing
`t4` staging service, DNS changes, Resend account changes, or anything in
`docs/LAUNCH_DECISIONS.md` sections 4-9.

Read `AGENTS.md`, `AGENT_LOG.md` (Status Snapshot, Active Claims, last three entries),
`WORKSPACE_STATE.md`, and `docs/LAUNCH_DECISIONS.md` sections 2, 3, 10 before you act.
Where this brief conflicts with `AGENTS.md`, `AGENTS.md` wins except for the two exceptions
above (deploy, and hosted migrations against the new production database only). Record both
exceptions as approved in your `AGENT_LOG.md` entry.

## INPUTS

If either is missing, stop before creating anything and report what is missing. Do not
substitute a value, and do not read these from chat, screenshots or a file.

1. `PRODUCTION_DATABASE_URL` — connection string for the new production Supabase project,
   supplied by Sam in Railway's variable UI.
2. `RESEND_SMTP_PASSWORD` — optional. If absent, skip the SMTP variables entirely and say so;
   do not set `NOTIFY_TRANSPORT` by hand.

## HARD STOPS

Stop and report instead of proceeding if any of these is true:

1. `PRODUCTION_DATABASE_URL` is empty, or its host contains `yhvnhzkwbvbfpozofjnw` (the staging
   Supabase project). Staging and production never share a database.
2. The production Supabase project is not reachable with that string.
3. The project you are operating in contains no environment named `production`, and creating
   one would alter the existing `t4` service's configuration.
4. A required change would need an application code edit. This brief is configuration only.
5. The workspace has no remaining credit, or a step would add a paid addon, a replica, or a
   second database. Report the cost consequence instead of proceeding.

## STEPS

### 1. Claim and branch

Add a row to Active Claims in `AGENT_LOG.md` for scope "production service cutover", branch
`deploy/production-cutover`, and the start time. Commit that claim before any other change.

### 2. Create the production environment and service

In the existing project, create environment `production` and service `t4-production` in it.
Do not copy variables from `t4`, and do not attach a Railway Postgres.

Build and deploy from the repository root using the existing `Dockerfile`. Do not set the root
directory to `backend`: `backend/railway.json` is a Nixpacks path that drops the built frontend
and skips the boot command, and `docs/LAUNCH_DECISIONS.md` step 2 names that directory. If you
believe the backend-only path is intended, stop and report rather than choosing for Sam.

The root `Dockerfile` CMD already runs `alembic upgrade head`, then `seed.py`, then serves the
API and the built bundle on `$PORT`. Do not add a start command override. Do not set
`APP_ENV` anywhere except as a service variable below.

### 3. Set exactly these variables on `t4-production`

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | the supplied `PRODUCTION_DATABASE_URL`, stored as a secret |
| `APP_ENV` | `production` |
| `SITE_INDEXING_ENABLED` | `false` |
| `CORS_ORIGINS` | `https://tires4today.ca` |
| `PUBLIC_APP_URL` | `https://tires4today.ca` |
| `EMAIL_FROM` | `Tires4Today <no-reply@tires4today.ca>` |
| `OPERATOR_ALERT_EMAIL` | `sam@tires4today.ca` |

Only if `RESEND_SMTP_PASSWORD` was supplied, also set `NOTIFY_TRANSPORT=smtp`,
`SMTP_HOST=smtp.resend.com`, `SMTP_PORT=587`, `SMTP_USER=resend`,
`SMTP_PASSWORD` (secret), `SMTP_USE_TLS=true`.

Do not set `ADMIN_TOKEN`. The shared bootstrap token is Sam's to create and remove, and its
value must not pass through you. If Sam asks you to set it, take it from Railway's variable UI
directly, never from a message.

Set nothing else. In particular no `SCENARIO_*`, no `T4T_*`, no demo flags.

### 4. Deploy and wait for the health probe

Deploy once. Wait for the service's `/api/health` to answer 200 on its generated
`*.up.railway.app` hostname. The first boot runs migrations; a slow first boot is expected.
If the probe never passes, fetch the deployment's build and runtime logs and report the first
failing line verbatim, then stop. Do not redeploy repeatedly.

### 5. Verify, and record the actual values

Capture and report exactly what these return:

- `GET https://<generated-host>/api/health` — must be `status: ok`, `database: connected`,
  `environment: production`, `migration_revision: 0020`, and `email.delivers: false` when no
  SMTP password was supplied. Any other revision is a stop condition: report it.
- `GET https://<generated-host>/` — must be 200 and serve the site, not a JSON error.
- Confirm the demo scenario did not run: no `is_demo` shops, offers, or leads exist in the
  production database. Use the app's own read path or a single read-only query; do not run
  mutations to check.
- Confirm no page served from this service contains `t4.up.railway.app` or `localhost` in a
  driver-facing link.

### 6. Add the custom domain

Add `tires4today.ca` to `t4-production` only after step 5 passes. Then report the exact DNS
records Railway issues: record type, name, target, and whether it requires CNAME flattening,
ALIAS or ANAME at the apex.

Do not change DNS at any registrar. Do not add `www`, `.com` or `http` redirects — those are
Sam's steps against provider features this service does not control.

### 7. Log and hand off

Append an `AGENT_LOG.md` entry using the template: what now runs, the commands you ran with
their counts, what is still missing, and one next action. Refresh `WORKSPACE_STATE.md` (HEAD,
blockers, next action) in the same commit. Run `python3 scripts/agent_log_check.py` and report
its output. Commit the log with the variable names you set — never values — push
`deploy/production-cutover`, and open a PR. Do not merge it.

## PROHIBITIONS

- No secret, connection string, token or password in a commit, log entry, PR body, or chat.
  Names only.
- No change to the `t4` staging service, its variables, or its database.
- No DNS, registrar, Resend, Supabase plan, Kijiji, Facebook or ad changes.
- No seeding of demo offers, no `scenario_open_city.py` in production.
- No application code changes, no test changes, no dependency upgrades.
- No merge to `main`, no force-push, no tag.

## REPORT BACK

Reply with these eight lines and nothing speculative:

1. Service and environment created (names, IDs).
2. Deployment ID and final status.
3. Health JSON, verbatim.
4. Whether `/` returned 200.
5. Demo-data check result.
6. Variables set, names only.
7. DNS records Railway issued for `tires4today.ca`.
8. First thing still blocked, and the single next action.

If you stopped at a hard stop, lead with which one and the evidence for it.
