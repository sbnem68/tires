# Tires4Today: fulfilment reliability and production release, both past 80%

Prepared December 30, 2026 (Toronto) against `main` at `b3285bc`. This is a plan. None of its fulfilment or production work has been built. The one related change since is a `.com`/`.ca` domain switch.

## Where the two scores start

The [readiness assessment](https://github.com/sbnem68/tires/blob/main/docs/GO_TO_MARKET_READINESS.md) puts fulfilment reliability at **70%** and production infrastructure at **45%**. Those are judgement scores, so the gains below are my estimates against the same list of gaps. A gain counts only when its "done when" test passes on a hosted system, not when the code merges.

## What I checked in the other agent's report

| Claim | Result |
|---|---|
| The email drain has never run | **Confirmed.** [Zero runs](https://github.com/sbnem68/tires/actions/workflows/email-outbox.yml). The workflow reached `main` less than three hours before the check |
| A missing `OUTBOX_SCHEDULER_TOKEN` also blocks it | **Confirmed.** The repository holds only `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` |
| Uptime runs every 15 minutes | **Wrong.** It is configured that way, but [recent runs](https://github.com/sbnem68/tires/actions/workflows/uptime.yml) were at 10:25, 17:51 and 23:06 UTC |
| Demo seeding runs on every staging boot | **Out of date.** Since [#179](https://github.com/sbnem68/tires/pull/179) it needs `SEED_DEMO_DATA=on` |
| Demo shops get no sign-in email | **Confirmed** in [`access.py`](https://github.com/sbnem68/tires/blob/main/backend/access.py) |
| Both domains report staging, indexing off | **Confirmed** ([.ca](https://tires4today.ca/api/public/config), [.com](https://tires4today.com/api/public/config)) |

**The main conclusion:** do not rely on GitHub's timer for anything a driver is waiting on. Setting the token would arm a drain that may fire hours apart. The app already runs a [background worker every 60 seconds](https://github.com/sbnem68/tires/blob/main/backend/lead_notifications.py), and timed work belongs there.

**Caution on shop sign-in testing:** the `--test-shop-email` tool creates a shop that is *not* marked demo and opens its city. On the live host, any price it posts is public and counts as real supply. Run it only on a separate test database.

## Fulfilment reliability: 70% to about 87%, then 98%

What already works: blind relay and release, booking capacity limit with a noted override, chase (90 minutes) and escalate (4 hours) flags on the desk, post-visit check-ins and shop nudges.

| Order | Work | Gain | Done when |
|---|---|---|---|
| F1 | Built (AG-0333). **Reliable clock.** Drain the email queue from the in-app worker. Show last drain time, pending and given-up counts in the health check | +5 | A deliberately failed message is retried within 2 minutes with nobody acting |
| F2 | **Reminder the day before, with confirm or reschedule.** In the same worker. Sends once per appointment time; skips cancelled and demo bookings; the link only records on a button press; desk lists unconfirmed visits | +12 | One real test booking receives exactly one reminder, and a reschedule reaches the desk |
| F3 | **Automatic chasing.** Email the operator at the existing 90-minute and 4-hour marks, counted in business hours. Report each shop's response time. Moving a request to another shop stays a human action | +8 | An unanswered test request alerts once at each mark, and never overnight |
| F4 | **Finish capacity and paging.** Route by the appointment day's load as well as today's; page desk lists past 100 rows | +3 | A full day is not recommended; row 101 is reachable |

F1 and F2 reach **about 87%**. F3 and F4 take it to about 98%.

One correction to the existing [reminder design](https://github.com/sbnem68/tires/blob/main/docs/P0_COMPLETION_PLAN.md): it uses an hourly GitHub job and a 23-to-25-hour window. With gaps of five hours or more, many bookings would get no reminder. The in-app worker avoids that. Use a wider catch-up rule too: any unreminded visit due within 24 hours, with at least a few hours' notice.

## Production and release: 45% to about 84%, then 100%

### A blocker to fix first

On a fresh production database, **no city can accept a request**. I ran all migrations and the normal seed with `APP_ENV=production`: 45 cities, none listed, none live. The only code that opens a city [refuses to run in production](https://github.com/sbnem68/tires/blob/main/backend/scenario_open_city.py), and the admin desk has no control for it. Switching over today would take the product offline.

| Order | Work | Who | Gain | Done when |
|---|---|---|---|---|
| P0 | Built (AG-0333). **Open and close a city** from the admin desk: owner only, records who and when, indexing stays separate | Me | required, not scored | A fresh production database takes a request after one click |
| P1 | **Separate production service and database**, as [already decided](https://github.com/sbnem68/tires/blob/main/docs/LAUNCH_DECISIONS.md). Do not just flip `APP_ENV` on the current host | You create; I supply the checklist | +15 | Health reports `production`; no demo rows; staging shares nothing with it |
| P2 | **One canonical address**: serve `.com` for now and `.ca` later; turn on the redirect with `CANONICAL_PUBLIC_APP_URL=auto`, keeping the path. `www.tires4today.ca` returned a 502 error when checked | Switch built; you set the variable | +8 | The other domain and `www` land on the chosen domain |
| P3 | **Backups and one restore rehearsal** | You and me | +8 | A backup is restored into an empty database and the app starts on it |
| P4 | **Error and uptime alerts** from an outside monitor, watching health and queue counts | You create account; me for checks | +8 | A forced failure reaches your phone or inbox within minutes |
| P5 | **One deploy definition, fewer services**: retire `backend/railway.json`; three services currently deploy `main` | Me; you approve removals | +5 | One production and one staging service, each with a known start command |
| P6 | **Named owner account and monitored mailbox** | You | +6 | Sign-in and a reply both arrive |
| P7 | **Scheduled jobs** point at production with their own tokens | You set secrets | +5 | Each job has a successful run |

P1 to P4 reach **about 84%**. P5 to P7 complete the list.

Release rules to adopt at the same time:

- Production deploys only from a tagged release or a manual promotion. Today every merge ships at once.
- Staging deploys from `main`, with test mail that cannot reach real people.
- Back up before any release that changes the database, because every start runs migrations.

## Sequence

1. **Now, no decisions needed:** F1 and P0.
2. **Next:** P2 code, P5 cleanup, F3, F4.
3. **After your approval:** F2 (it emails drivers and changes the database).
4. **Your setup session:** P1, P3, P4, P6, P7, then the switch-over.
5. **Proof:** one real shop, one booking, reminder, install and fee. Keep indexing off until that passes.

## Decisions for you

1. **Domain: decided.** `.com` for now, `.ca` later, switched on the admin Settings page. Before moving email to `.ca`, set up its mail records: it currently refuses all incoming mail.
2. **Paid database plan?** The launch decision recommends it, because a free project can pause.
3. **May the app email drivers a reminder?** Also confirm the wording and the reply-to address.
4. **Are 90 minutes and 4 business hours (8:00 to 18:00, Monday to Saturday) right?**
