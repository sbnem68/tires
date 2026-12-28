# Railway agent brief — production cutover for tires4today.ca

Paste everything from "TASK" to "REPORT BACK" into the Railway agent. Fill the inputs first.

---

## TASK

You are the agent creating the first production deployment of this repository on Railway.
Sam authorised this scope on 2026-12-17. That authorisation covers, and only covers:

- creating one new Railway service and one new environment for production,
- running the existing boot migrations against the NEW production database,
- adding the custom domains to that service.

It does not cover changing application code, merging to `main`, touching the existing `t4`
staging service, DNS changes at a registrar, Resend account changes, or section 10 steps 4-8
of `docs/LAUNCH_DECISIONS.md`.

Read `AGENTS.md`, `AGENT_LOG.md` in full (rules, current snapshot, claims board, newest entries), the index
of every part in `agent_log/`, `WORKSPACE_STATE.md`, and `docs/LAUNCH_DECISIONS.md` sections 2, 3, 10 before you act. Where
this brief conflicts with `AGENTS.md`, `AGENTS.md` wins except for the two exceptions above
(deploy, and hosted migrations against the new production database only). Record both
exceptions as approved in your `AGENT_LOG.md` entry.

## INPUTS

If an input is missing, stop before creating anything and say which one. Do not substitute a
value, and never read one from chat, screenshots or a file.

1. `PRODUCTION_DATABASE_URL` — connection string for the new production Supabase project,
   entered by Sam in Railway's variable UI.
2. `RESEND_SMTP_PASSWORD` — the Resend API key, entered the same way.

`docs/LAUNCH_DECISIONS.md` step 2 sets `NOTIFY_TRANSPORT=smtp` with the full SMTP block, so a
missing Resend key is a stop condition. The one exception: if Sam has explicitly told you to
deploy before Resend exists, omit the entire SMTP block and `NOTIFY_TRANSPORT`, leave email on
the production default (`none`, `delivers: false`), and record that deviation in your entry.

## HARD STOPS

Stop and report instead of proceeding if any of these is true:

1. `PRODUCTION_DATABASE_URL` is empty, or its host contains `yhvnhzkwbvbfpozofjnw` (the staging
   Supabase project). Staging and production never share a database.
2. The production database is unreachable, not empty, or has no backup policy you can confirm.
   Section 3.2 requires a fresh database with no production data to lose before a migration runs.
3. No `RESEND_SMTP_PASSWORD` and no explicit instruction from Sam to deploy before Resend exists.
4. A required change would need an application code edit. This brief is configuration only.
5. The workspace has no remaining credit, or a step would add a paid addon, a replica, or a
   second database. Report the cost consequence instead of proceeding.

## STEPS

### 1. Claim and branch

Add a row to Active Claims in `AGENT_LOG.md` for scope "production service cutover", branch
`deploy/production-cutover`, and the start time. Commit that claim before any other change.

### 2. Create the production environment and service

In the existing project, create environment `production` and service `t4-production` in it. Do
not copy variables from `t4`, and do not attach a Railway Postgres.

Build and deploy from the repository root using the existing `Dockerfile`, with no start command
override. Do not set the root directory to `backend`. `backend/railway.json` is a Nixpacks config
with no frontend build and no `startCommand`; a backend-root service serves no site and never
migrates. Step 2 of the decisions doc says the same, as corrected.

The image's start command (`Dockerfile` CMD) runs `alembic upgrade head`, then `seed.py`, then
serves the API and the built bundle on `$PORT`. Do not set `APP_ENV` anywhere except as a service
variable below.

### 3. Set exactly these variables on `t4-production`

| Variable | Value |
| --- | --- |
| `DATABASE_URL` | the supplied `PRODUCTION_DATABASE_URL`, stored as a secret |
| `APP_ENV` | `production` |
| `SITE_INDEXING_ENABLED` | `false` |
| `CORS_ORIGINS` | `https://tires4today.ca` |
| `PUBLIC_APP_URL` | `https://tires4today.ca` |
| `EMAIL_FROM` | `Tires4Today <no-reply@tires4today.ca>` |
| `EMAIL_REPLY_TO` | `sam@tires4today.ca` |
| `OPERATOR_ALERT_EMAIL` | `sam@tires4today.ca` |
| `ADMIN_EMAILS` | `sam@tires4today.ca` |
| `ADMIN_TOKEN` | a fresh bootstrap secret |

`ADMIN_TOKEN` is the bootstrap for the first owner account and is removed at section 10 step 5.
Generate it inside Railway's variable UI. Its value must not pass through you, a log entry, a
commit, a PR body or any message. If you have no way to set a variable without seeing its value,
leave it unset, continue, and report it as a blocker for Sam.

Unless Sam instructed you to deploy before Resend exists, also set `NOTIFY_TRANSPORT=smtp`,
`SMTP_HOST=smtp.resend.com`, `SMTP_PORT=587`, `SMTP_USER=resend`, `SMTP_PASSWORD` (secret),
`SMTP_USE_TLS=true`.

Set nothing else. In particular no `SCENARIO_*`, no `T4T_*`, no demo flags.

### 4. Deploy and wait for the health probe

Deploy once. Wait for the service's `/api/health` to answer 200 on its generated
`*.up.railway.app` hostname. The first boot runs migrations; a slow first boot is expected. If the
probe never passes, fetch the deployment's build and runtime logs, report the first failing line
verbatim, and stop. Do not redeploy repeatedly.

### 5. Verify, and record the actual values

Capture and report exactly what these return:

- `GET https://<generated-host>/api/health` — `status: ok`, `database: connected`,
  `environment: production`, `migration_revision: 0020`, and `email.delivers` matching whichever
  email path you took. Any other revision is a stop condition: report it.
- `GET https://<generated-host>/` — 200 and the site itself, not a JSON error. If the site is not
  served, stop: the build path was wrong.
- No `is_demo` shops, offers, leads, quotes or installs exist in the production database. Use the
  app's read path or a single read-only query. Do not run mutations to check, and do not perform
  the controlled test lead from section 3.3 — that is a launch check for Sam.
- A read-only count of market and city rows matches the seed the repository expects.
- No page served from this service contains `t4.up.railway.app` or `localhost` in a driver-facing
  link.

### 6. Add the custom domains

Add `tires4today.ca` and `www.tires4today.ca` to `t4-production`, and only after step 5 passes.
Then report the exact DNS records Railway issues for each: record type, name, target, and whether
it requires CNAME flattening, ALIAS or ANAME at the apex.

Do not change DNS at any registrar. Do not add `tires4today.com` or `www.tires4today.com` here:
section 2.2 routes the `.com` and `http` redirects through a DNS or CDN layer, which is Sam's.

### 7. Stop, log, hand off

Stop before section 10 step 4. Do not add the Resend sending domain, send a test email, create
owner or operator accounts, touch tax configuration, run launch checks, or start any campaign.

Append an `AGENT_LOG.md` entry using the template: what now runs, the commands you ran with their
counts, what is still missing, and one next action. Refresh `WORKSPACE_STATE.md` (HEAD, blockers,
next action) in the same commit. Run `python3 scripts/agent_log_check.py` and report its output.
Commit the log with the variable names you set — never values — push `deploy/production-cutover`,
and open a PR. Do not merge it.

## PROHIBITIONS

- No secret, connection string, token or password in a commit, log entry, PR body, or chat. Names
  only.
- No change to the `t4` staging service, its variables, or its database.
- No DNS, registrar, Resend, Supabase plan, Kijiji, Facebook or ad changes.
- No seeding of demo offers, no `scenario_open_city.py` in production.
- No application code changes, no test changes, no dependency upgrades.
- No merge to `main`, no force-push, no tag.

## REPORT BACK

Reply with these nine lines and nothing speculative:

1. Service and environment created (names, IDs).
2. Deployment ID and final status.
3. Health JSON, verbatim.
4. Whether `/` returned 200.
5. Demo-data and seed-count check results.
6. Variables set, names only.
7. Whether the SMTP block was set or omitted, and which instruction decided it.
8. DNS records Railway issued for apex and `www`.
9. First thing still blocked, and the single next action.

If you stopped at a hard stop, lead with which one and the evidence for it.
