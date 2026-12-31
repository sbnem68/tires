# Production and operations: the route past 80%

Written 2026-12-30 (Toronto) after AG-0333. Scores are judgement estimates against
[GO_TO_MARKET_READINESS.md](GO_TO_MARKET_READINESS.md), not measurements. Detail for F and P items is
in [FULFILMENT_AND_PRODUCTION_PLAN.md](FULFILMENT_AND_PRODUCTION_PLAN.md).

## Targets

| Stage | Overall | Production | Operations |
|---|---|---|---|
| Today | 66 | 45 | 40 |
| 1. Mail and access | 67 | 45 | 55 |
| 2. Code | 75 | 45 | 60 |
| 3. Production session | 81 | 84 | 70 |
| 4. Live rehearsal with one shop | 83 or more | 84 or more | 90 |

Demand stays below 80 (about 45) until real outreach runs.

## Stage 1: mail and access (owner)

| Step | Done when |
|---|---|
| Mark the 2026-12-30 test "Not spam" in `sam@` | It is in the inbox |
| Hostinger DNS: replace the SPF TXT with `v=spf1 include:_spf.google.com include:_spf.mail.hostinger.com ~all` (one SPF record only) | Lookup shows the new value |
| Google Admin > Apps > Google Workspace > Gmail > Authenticate email: generate the key, add the TXT in Hostinger, Start authentication | A message from `sam@` shows DKIM pass for `tires4today.com` |
| Send a second outside test each way | Both arrive in an inbox |
| Create the named owner account; name who answers the desk and a backup | Both sign in |

SPF and DKIM govern mail sent from the domain. They do not explain the incoming test landing in spam;
marking it "Not spam" is the remedy, and a Google Admin approved-senders list is the option if a
known sender is filtered again.

## Stage 2: code and writing (agent, no decisions needed)

1. Operations runbook: desk hours, response targets, daily checks, what to do when mail, the site or
   the database fails, and how to restore.
2. F3 business-hours chase alerts to the operator, and F4 capacity and paging.
3. P5 one deploy definition; scripted backup and restore check; health check that fails on given-up mail.
4. E1 and E2 spend and channel definition; B1 and B2 shop price entry and link replacement; G2 legal pages;
   F-a marketing drafts.

F2, the driver reminder, waits for approval because it emails drivers. It adds about 1 point overall.

## Stage 3: production session (owner and agent together)

| Order | Step | Owner does | Done when |
|---|---|---|---|
| P1 | Separate production Railway service and Supabase project; choose a paid plan | Creates and pays | Health says `production`; no demo rows |
| P2 | One address, `.com` for now | Sets `CANONICAL_PUBLIC_APP_URL=auto` | Other addresses redirect |
| P3 | Backups and one restore | Enables backups | A restored copy starts the app |
| P4 | Outside uptime and error alerts | Creates the account | A forced failure reaches a phone |
| P7 | Scheduled jobs point at production | Sets secrets | Each job runs once |
| Cutover | Domain moves to production; owner opens the first city | Approves | A test request arrives and is erased afterwards |

Rules from cutover on: production deploys by deliberate promotion, not on every merge; back up before
any database change; search indexing stays off until stage 4 passes.

## Stage 4: live rehearsal

One signed shop, one booking, one install, one recorded fee. Time each desk response against the
runbook. Then turn on indexing and start paid or public promotion.

## Needed from the owner

- Hostinger and Google Admin sign-in for stage 1.
- Railway and Supabase access, and approval to pay for a plan, for stage 3.
- Yes or no on driver reminders; the first shop; who answers the desk.
