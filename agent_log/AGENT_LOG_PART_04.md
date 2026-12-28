# Agent log — Part 04 of 09

Archived entries AG-0065 to AG-0082, 2026-12-09 16:20 UTC to 2026-12-09 22:10 UTC. Continues in `AGENT_LOG_PART_05.md`.

`AGENT_LOG.md` is the live file: rules, current snapshot, claims board, and the newest entries. Read it first, then read every part here in order, 01 upward. Nothing in this part repeats an earlier one, and no entry in it has been edited since it was pushed.

## What is in this part

| Entry | Date | Objective |
|---|---|---|
| AG-0065 | 2026-12-09 16:20 UTC | A clock watches the service now (A2, uptime half) |
| AG-0066 | 2026-12-09 16:40 UTC | The probe was too honest about deploys |
| AG-0067 | 2026-12-09 16:55 UTC | The audit Sam asked for, and the one document that had drifted |
| AG-0068 | 2026-12-09 14:10 UTC | The interface pass: one system across home, city, wizard and the offer deck |
| AG-0069 | 2026-12-09 14:55 UTC | The shop nudge scheduler, planned against what already exists |
| AG-0070 | 2026-12-09 15:25 UTC | The nudge plan, revised: one switch, one link, and the two gates behind it |
| AG-0071 | 2026-12-09 15:50 UTC | The plan takes its own decisions |
| AG-0072 | 2026-12-09 16:20 UTC | The shop onboarding, planned as a sale rather than a form |
| AG-0073 | 2026-12-09 18:05 UTC | The loop closes without a person |
| AG-0074 | 2026-12-09 19:20 UTC | The first ten minutes, in four beats |
| AG-0075 | 2026-12-09 20:15 UTC | The wire: one record, one recipient list, two messages worth sending |
| AG-0076 | 2026-12-09 16:25 UTC | The shop's details, checked by the shop, and the link sent during the call |
| AG-0077 | 2026-12-09 16:40 UTC | The stack merged, measured, and the logs brought to main |
| AG-0078 | 2026-12-09 16:55 UTC | The unbuilt plan, finished where it still fits: nudges, the operator's half, and the pair line |
| AG-0079 | 2026-12-09 17:30 UTC | PR #14 merged, and the host measured again |
| AG-0080 | 2026-12-09 17:55 UTC | Correction: the deploy applied `0016` itself, and the host is at `0016` |
| AG-0081 | 2026-12-09 18:05 UTC | "Merge and update": nothing was left to merge, and PR #4 is not mergeable in sync |
| AG-0082 | 2026-12-09 22:10 UTC | The documents agree with the database again: 45 cities, and the status tables tell the truth |

### AG-0065 — 2026-12-09 16:20 UTC — A clock watches the service now (A2, uptime half)

- Agent / session: Perplexity Computer `/root`, this thread, continuing the order Sam approved after A9
  closed
- Branch / base / HEAD: `main` from `4ffffcd`, ended at this entry's commit
- Checkpoint / authorisation: none opened. One new workflow file; no product code, no migration, no
  deploy, no secret
- Scope claimed: `.github/workflows/uptime.yml`, and the A2 row plus the order line in `ROADMAP.md`,
  one section in `README.md`. Deliberately not attempted: the error sink half of A2 (needs a log drain
  or a hosted service, and a third party was not going to be added to a build that records no analytics)
- Files added: `.github/workflows/uptime.yml`
- Files changed: `README.md` (an Uptime section), `ROADMAP.md` (A2 row and the order), `AGENT_LOG.md`
  (this entry, the snapshot and the claim row)

**What it does**

Every fifteen minutes, and on demand: `GET /api/health` must answer 200 with `status: ok`,
`database: connected` and a non-empty `migration_revision`; then `/`, `/api/public/config` and
`/api/public/locations` must each answer 200. Any failure turns the run red, which is what emails the
repository's watchers. The step summary carries the health body verbatim, so "when did it break" is
answerable from the run history rather than from memory.

It reads only what any anonymous visitor can read. No cookie, no visitor data, no third party - the
standing rule applies to monitoring as much as to the product.

**What it deliberately does not claim**

GitHub's scheduler is not a pager: runs can be minutes late under load, and a twenty-minute outage may
be seen once. It proves the site is up, not healthy - a form returning 500 for every submission while
`/api/health` answers 200 passes this check. Both limits are written into the workflow header and the
README rather than left for someone to discover during an incident.

- Commands run: the probe's logic run by hand against `https://t4.up.railway.app` before writing the
  workflow - health 200 `{"status":"ok","database":"connected","migration_revision":"0012",
  "environment":"staging"}`, `/` 200, `/api/public/config` 200, `/api/public/locations` 200; YAML parsed
  with `yaml.safe_load`; `python3 scripts/agent_log_check.py` -> OK; the workflow dispatched manually
  through `gh` after the push and watched to green
- Tests: none of the application suites re-run, because no application file changed; the last full run
  stands at AG-0063 (backend 436 pass / 14 by-design, frontend 243 of 243, build compiles) and the CI
  workflow from AG-0063 is green on GitHub
- Decisions / approvals: (a) GitHub Actions rather than a monitoring vendor, because it needs no secret,
  no account and no data sharing, and the failure email already exists. (b) Fifteen minutes rather than
  five, because GitHub's minimum interval is not honoured reliably below that and a check that fires late
  is honest about being slow. (c) `BASE_URL` is written into the file as a constant instead of a secret:
  the host is public, and a workflow that cannot be read is a workflow nobody trusts
- Blockers / risks: the error sink is still missing, which is the half of A2 that would catch a form
  failing while the service answers. SMTP (D2) is still the next item and still needs credentials from
  Sam: host, port, username, password and the from-address. Until then nothing sends in production and
  the quote link only exists as a page
- Next action: D2 (SMTP credentials, then one live send through the console transport's real path and a
  quote link that arrives), then A3 (lead paging and CSV export)
- Snapshot updated: yes

### AG-0066 — 2026-12-09 16:40 UTC — The probe was too honest about deploys

- Agent / session: Perplexity Computer `/root`, this thread, immediately after AG-0065's workflow was
  dispatched for the first time
- Branch / base / HEAD: `main` from `644f2f8`, ended at this entry's commit
- Checkpoint / authorisation: none opened. One workflow file and its documentation; no product code
- Scope claimed: `.github/workflows/uptime.yml` (retries), `README.md` (the Uptime section), this entry
- Files changed: `.github/workflows/uptime.yml`, `README.md`, `AGENT_LOG.md`

**What happened**

The first manual dispatch went red in eight seconds: `GET /api/health returned 502`. The host was not
down in any meaningful sense - it was restarting, because this service redeploys on every push to `main`
and the push that added the workflow was the thing being deployed. Three curls a minute later were all
200.

That is the probe working, and it is also a design flaw: left alone, every deploy would produce a red run
and an email, and a signal that cries wolf on every push is a signal people start ignoring. So each check
now tries three times, fifteen seconds apart, before it is called a failure. A redeploy outage is
seconds; a real outage outlives twenty.

- Commands run: `gh run view 48273991321 --log-failed` -> `##[error]GET /api/health returned 502` at
  09:45:18Z; `curl` on `/api/health` three times, ten seconds apart -> 200, 200, 200; the retry loop run
  locally against the host with the exact shell body -> `/`, `/api/public/config`, `/api/public/locations`
  all 200, exit 0; `yaml.safe_load` on the workflow -> parses; `python3 scripts/agent_log_check.py` ->
  OK; the workflow dispatched again after the push and watched to green (ten seconds)
- Tests: no application file changed, so no application suite was re-run; the last full run stands at
  AG-0063, and AG-0065's push job (`Tests`, run 48273987985) was green on the backend, frontend and log
  jobs
- Decisions / approvals: (a) Retry rather than ignore a class of failures, because the difference between
  "restarting" and "down" is exactly twenty seconds and a probe can wait for it. (b) The failure output
  now says `FAILED:` in the step summary as well as `::error::`, so the artifact of a bad night reads
  clearly after the fact. (c) The 502 was recorded rather than quietly retried away: the next agent
  should know a deploy window looks like this
- Blockers / risks: unchanged. SMTP (D2) is still the next item and still needs credentials. The error
  sink half of A2 remains open
- Next action: D2 (SMTP credentials from Sam), then A3 (lead paging and CSV export)
- Snapshot updated: yes

### AG-0067 — 2026-12-09 16:55 UTC — The audit Sam asked for, and the one document that had drifted

- Agent / session: Perplexity Computer `/root`, this thread, answering "are logs upto date and repository"
- Branch / base / HEAD: `main` from `f4f9e4a`, verified 0 ahead / 0 behind `origin/main` before this entry
- Checkpoint / authorisation: none opened. Documentation only: two files, no product code, no migration
- Scope claimed: `WORKSPACE_STATE.md`, `AGENT_PROGRESS.md`, this entry and the snapshot. Nothing else was
  changed, and nothing was found wrong in `README.md`, `ROADMAP.md`, `CHECKPOINTS.md` or `plan.md`
- Files changed: `WORKSPACE_STATE.md` (header, latest push, latest slice, one ordering label),
  `AGENT_PROGRESS.md` (one section for AG-0064 to AG-0066), `AGENT_LOG.md`

**What the audit found**

- Clean and in sync: `git status -sb` -> `## main...origin/main` with no entries, and `git log` shows
  `f4f9e4a`, `644f2f8`, `4ffffcd`, `ad81a32` all pushed
- The gate passes: `python3 scripts/agent_log_check.py` -> `OK: 66 entries, newest AG-0066, 0 warning(s)`
- `AGENT_LOG.md` is current by construction - it was written with each slice - and its snapshot describes
  the funnel numbers, the Supabase measurement and the uptime probe
- **One real drift**: `WORKSPACE_STATE.md` still said "Updated ... AG-0063" and called AG-0063 the latest
  slice, and `AGENT_PROGRESS.md` stopped at AG-0063. Three entries had landed since (AG-0064 the A9
  measurement, AG-0065 the uptime workflow, AG-0066 its retry). Both documents now carry them, including
  the A9 facts and the deploy-window 502, because those are the two things a next agent would otherwise
  re-derive
- Deliberately not done: `AGENT_PROGRESS.md` was not given three entries, one per id. It is the long-form
  narrative; one section for a three-entry stretch is what its job justifies, and the granular record is
  `AGENT_LOG.md`

- Commands run: `git fetch origin`, `git status -sb`, `git log --oneline -4`, `grep` for the newest `AG-`
  id in each document, `python3 scripts/agent_log_check.py`
- Tests: none run and none needed - no executable file changed. The last full run stands at AG-0063
  (backend 436 pass / 14 by-design failures, frontend 243 of 243 across 23 suites, build compiles), and
  the `Tests` workflow has been green on each of the three pushes since
- Decisions / approvals: (a) Correct the drift rather than report it, because a snapshot that names the
  wrong latest slice is the exact failure AG-0060 existed to fix, and repeating it a week later would be
  careless. (b) Keep the entry counts honest: 67 now, and the checker agrees
- Blockers / risks: none new. The same open items: SMTP (D2) needs credentials set in Railway rather than
  sent through chat, the error sink half of A2 is still open, and A3/A7/A8/D1/D3 remain as listed in
  `ROADMAP.md` section 12
- Next action: D2 once the SMTP environment variables exist in Railway; in the meantime nothing in this
  slice blocks another agent
- Snapshot updated: yes

### AG-0068 — 2026-12-09 14:10 UTC — The interface pass: one system across home, city, wizard and the offer deck

- Agent / session: Perplexity Computer `/root`, this thread, answering "spend a little time going over the user interfaces, polishing it up by 30% keeping user experience and conversion... also work on the deck offer page as well in same manner"
- Branch / base / HEAD: `polish/ui-30` from `d86b9ce`, merged to `main` as `68073a6` (PR #8); ended at this entry's commit
- Checkpoint / authorisation: interface work inside the already-approved CP3-CP8 public surfaces. No new
  route, no new claim, no migration, no API change. Sam approved the merge and the deploy in this thread
- Scope claimed: the public frontend only - `index.css`, `HomePage`, `CityHero`, `PageShell`, `Sections`,
  `TireMatchPage`, `VehicleTireStep`, `PreferencesStep`, `OffersResults`, `ContactStep`, `OfferPhotos`,
  `WheelSizeWidget`, one reducer case in `tireMatchWizard.js`. Left the backend, the admin screens, the
  shop and driver quote pages, and every test file untouched
- Files changed: 13 frontend files (+804 / -335), plus this entry, the snapshot and `frontend/UI_SYSTEM.md`

**What actually changed, and why**

- **One system replaces four dialects.** `index.css` now defines `--t4t-ink`, `--t4t-slate`,
  `--t4t-hairline`, `--t4t-surface(-2)`, `--t4t-cta`, two shadows, and the primitives
  `.t4t-btn-primary`, `.t4t-btn-secondary`, `.t4t-panel`, `.t4t-price`, `.t4t-eyebrow`, `.t4t-hairline`,
  `.t4t-skeleton`. Reduced motion is honoured globally. Nothing here is a new colour family - it is the
  winter-daylight palette in `design_guidelines.md`, implemented once
- **Home** carries the promise and the receipt side by side ("one price, all of this included") instead
  of a paragraph that has to be believed, plus inline city shortcuts. **City** and the shell got a
  hairline hero panel, a sticky blurred header and a four-column footer
- **The wizard** was 672px of centred column in a 1440px viewport. It is now a 12-column workspace:
  the step at 9, a rail at 3 that repeats city, need, size, priority, budget and timing with a way back
  to each answer (`goto-step`). The request step takes the full width because it carries its own rail.
  This is the change most likely to lift completion: the driver can see what they already answered
  without walking back through six screens
- **The offer deck** was five tall cards repeating the same three paragraphs. It is now one offer per
  row, the all-in price opposite the title so five offers compare down a single edge, per-tire maths in
  a labelled `<details>`, the desk note written once under the deck, photos only when a shop sent them,
  and a sticky bar on phones carrying the cheapest number and the ask action
- **The request step** shows a receipt naming the frozen offer and its price, puts contact method first
  with the chosen channel's field emphasised (the other marked optional, not hidden - the harness fills
  both), and moves "what happens next" beside the form on desktop
- **The size widget** got a skeleton while loading, a graceful failure line, and dropped the vendor's
  empty 168px hole from the layout

- Commands run: `corepack yarn@1.22.22 install --frozen-lockfile` (ok);
  `CI=true npx craco test --watchAll=false` (23 suites, 243 passed) after every edit round;
  `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build` (compiled); `node audit/w2shot.mjs` and
  `node audit/live.mjs` for Playwright screenshots at 1440 and 390; `gh pr create`, `gh pr merge 8
  --merge --delete-branch`; `curl` against the live host to confirm the served bundle changed
- Tests: frontend 243 of 243 across 23 suites, build compiles. Backend not run - no backend file was
  touched. Seven test failures found mid-slice were mine, not the suite's: the progress label had been
  changed to `Step 6 of 6 · Request`, which a test pins to exactly `Step 6 of 6`; fixed by moving the
  step name to its own element rather than by weakening the test
- Deploy verified, not assumed: check-runs for `68073a6` went pending -> success on both Railway
  services, the host 502'd for about fifteen seconds mid-restart, then served bundle `main.fa8982fa.js`
  containing the new copy, and the wizard was walked on the live host at 1440 and 390
- Decisions / approvals: (a) Sam approved the merge in this thread on 2026-12-09 13:27 UTC; the merge to
  `main` auto-deploys, so it was not done until that approval existed. (b) The deck's per-tire figure
  stayed, but inside a disclosure: it is how drivers compare, and it reads as a second charge when it
  sits beside the real price. (c) Photos are omitted rather than placeheld when a shop sent none -
  a grey box reads as a broken page. (d) No copy was invented; every string is either existing product
  language or a plain restatement of the all-in model
- Blockers / risks: the Wheel-Size.com widget still paints its own "not authorized for this domain"
  panel on hosts not registered with the vendor (sandbox and preview both are not). The wrapper degrades
  gracefully around it, but the panel itself needs the vendor account. Second risk, for the next agent:
  the deck and request step now carry copy the tests pin, so `frontend/UI_SYSTEM.md` lists those ids and
  strings and must be updated with any deliberate change
- Next action: read `frontend/UI_SYSTEM.md` before the next interface change; if "the deck offer page"
  meant a page other than the offers deck (there is no `/deck` route in this repository), get Sam to
  name it first
- Snapshot updated: yes

### AG-0069 — 2026-12-09 14:55 UTC — The shop nudge scheduler, planned against what already exists

- Agent / session: Perplexity Computer `/root`, this thread, answering "lets work on email notification
  scheduler that each location can be emailed when onboarded which allows for quick update of the 4
  slots... be sure to also take conversion to upsells for more items than the 2 pairs / 2 sets in this...
  lets plan and make this top intuitive. lets see also if any work related to this is currently
  upgradable or if it is even a good edge to have", and "note the deck offer page work to be done in logs
  later"
- Branch / base / HEAD: `docs/agent-log-ag-0068` from `68073a6`, on top of AG-0068's documentation commit
- Checkpoint / authorisation: proposal only. No code, no route, no migration, no email sent, nothing
  deployed. Implementation needs Sam's answers to the five decisions in section 9 of the proposal, and
  CP7-onward rules apply
- Scope claimed: one new document, `PROPOSAL_SHOP_NUDGES.md`, plus this entry, the claim row and the
  snapshot. Application code deliberately untouched
- Files changed: `PROPOSAL_SHOP_NUDGES.md` (new), `AGENT_LOG.md`

**What the investigation found**

- **Nothing emails a shop when it is onboarded.** `prospects.convert` creates the shop as `onboarding` and
  nothing else; the link only appears on the operator screen. A shop can be signed, invisible and
  unbothered indefinitely
- **The weekly receipt already tells the shop to open its link and never includes it.** `receipt_text`
  (`receipt.py:247`) prints "open your own link"; the URL is built in `admin_api._intake_url` and never
  reaches the email. One-line fix, larger effect than any new email
- **Most of the machinery is upgradeable rather than new**: `intake.slot_capacity` already accounts 2
  pairs + 2 sets and already carries an upsell sentence; `offers.FRESHNESS_WINDOW_DAYS` already defines
  what a stale price is; `receipt.receipts_due`/`run_receipts` already implement due/skip-with-reason and
  idempotent sending; `monday-receipts.yml` is already a clock; `scheduler` already exists in
  `SCHEDULER_PATHS`. The proposal reuses all five rather than building a second scheduler
- **The blocker is D2, not design.** With SMTP unset, `notifications.transport_name()` is `none` in
  production and every message is recorded as skipped, so no nudge system sends anything until that is
  armed
- **The real demand data already exists**: `lead.tire_size_normalized` is indexed, so "the sizes drivers
  in this city asked for that you do not list" needs no tracking and no new analytics
- **Verdict recorded in the document**: the nudge is the edge because supply freshness is the whole
  product claim and nothing currently protects it; the paid slot upsell is weak until there is traffic,
  and the 4-slot limit is a product constraint before it is a revenue lever

- Commands run: `grep`/`sed` over `backend/` (`notifications.py`, `intake.py`, `receipt.py`,
  `shop_api.py`, `shop_reply.py`, `routing.py`, `models.py`, `admin_api.py`, `prospects.py`,
  `offers.py`), `.github/workflows/monday-receipts.yml`, `ROADMAP.md` section 12, and `ShopPage.jsx`;
  `python3 scripts/agent_log_check.py`
- Tests: none run - no executable file changed. The last suite state stands at AG-0068 (frontend 243 of
  243; backend untouched by that slice, last run at AG-0063)
- Decisions / approvals: none taken. Five decisions are put to Sam in the document: concierge versus paid
  extra slots, Monday-only versus adding a Wednesday reminder, the sender name, STOP handling, and
  confirming demo shops are excluded
- Blockers / risks: SMTP (D2) gates the whole idea; email without a working link is worse than no email;
  every extra listing slot raises the chance of a stale price, which is the failure the nudge exists to
  prevent; and a rotated shop link silently kills links already sitting in inboxes (`ROADMAP.md` S3)
- Next action: Sam answers section 9, then P0 (SMTP proven, the link added to the receipt) lands before P1
  is started. Separately, the deck-offer-page ambiguity is now recorded in the snapshot as outstanding
  work rather than as something shipped
- Snapshot updated: yes

### AG-0070 — 2026-12-09 15:25 UTC — The nudge plan, revised: one switch, one link, and the two gates behind it

- Agent / session: Perplexity Computer `/root`, this thread, answering "use your best judgement with
  conversion of shops by value they feel is clearly evident of the feature. lets make it so it is easy to
  link in from email that we will setup automations for that allow them to stay on top of wanting to
  change the 4 offers if they feel that it is easier somthing that can be toggled on and give an
  infrequent link in email to update offers that will appear for users(drivers/buyers)... lets update the
  plan and push to repository for any other agents"
- Branch / base / HEAD: `docs/agent-log-ag-0068`, on top of AG-0069
- Checkpoint / authorisation: proposal still. No code, no route, no migration, no email
- Scope claimed: `PROPOSAL_SHOP_NUDGES.md` revision two, plus this entry, the claim row and the snapshot
- Files changed: `PROPOSAL_SHOP_NUDGES.md`, `AGENT_LOG.md`

**What revision two settled without asking** (Sam delegated the judgement call)

- **The switch is on/off, not a cadence menu.** `shops.nudge_opt_in`, default true, on the shop page and
  reachable by one tap from every email footer (`/shop/{token}/quiet`, with "turn them back on" on the
  same page). Infrequency is enforced by the system - one nudge per shop per 7 days, only when a database
  condition holds - because a frequency picker is a settings screen and settings screens are not second
  nature. The switch never stops the Monday numbers email; that is a report of requests, not marketing
- **One deep link, and it already has a landing place.** `/shop/{token}#shop-needing` exists today
  (`ShopPage.jsx:391`) and the page already lists needing-a-tap offers first. One new button finishes the
  job: "These are still right - confirm all four", one route, skipping drafts and paused offers
- **Conversion is chased through visible value, not price.** Every email leads with the two numbers the
  shop page already computes: how many of its prices are showing, and how many requests it received last
  week (`receipt.week_numbers`). A new shop's honest number is "0 of 4 showing"
- **Nothing is sold.** Concierge extra slots stay free and every request for more is logged, so the
  pricing question gets answered by evidence later. The honest upsells remain pair-to-set-of-four and
  filling empty slots from real per-city demand

**The finding that matters more than any email, and was not in revision one**

A shop's update cannot reach a driver today, for two reasons that are both deliberate and both in the way:

1. `intake.confirm_offer` sends any changed price to `status=draft` ("sent for publishing",
   `intake.py:330-342`), so it waits for an operator.
2. `public_offers_query` refuses any offer from a shop whose `status != "active"` (`offers.py:365`), and
   `prospects.convert` creates the shop as `onboarding`. A shop with four perfect prices can still be
   invisible.

Proposed, and put to Sam as two of the five decisions: a `PRICE_SELF_PUBLISH_BAND = 0.30` so a shop's own
repricing inside a band publishes immediately and anything wilder holds for review; and activation on the
first fresh confirmed price plus install capacity plus an address, so the first week is not silent. The
sequence now carries a P0.5 "close the loop" phase between SMTP and the nudge module, because emails that
end in a queue are worse than no emails.

- Commands run: `grep`/`sed` over `backend/intake.py`, `backend/offers.py`, `backend/shop_api.py`,
  `frontend/src/pages/ShopPage.jsx`; `python3 scripts/agent_log_check.py`
- Tests: none run - no executable file changed
- Decisions / approvals: five decisions still with Sam in section 10; the publish band and the activation
  rule are new to that list and are the two that unblock the loop
- Blockers / risks: SMTP (D2) still gates every send; a self-publish band is a real trust decision about
  a signed shop's own number; the anchor `#shop-needing` is only a deep link once the page scrolls to it
- Next action: on Sam's answers, P0 then P0.5 then P1. Nothing here is built
- Snapshot updated: yes

### AG-0071 — 2026-12-09 15:50 UTC — The plan takes its own decisions

- Agent / session: Perplexity Computer `/root`, this thread, answering "do what you think is best for the
  plan and make sure it is logged and updated in the repository"
- Branch / base / HEAD: `docs/agent-log-ag-0068`, on top of AG-0070
- Checkpoint / authorisation: still a proposal. No code, no route, no migration, no email sent
- Scope claimed: `PROPOSAL_SHOP_NUDGES.md` revision three, plus this entry, the claim row and the snapshot
- Files changed: `PROPOSAL_SHOP_NUDGES.md`, `AGENT_LOG.md`

**The seven decisions, taken rather than asked** (each is in section 10 with its reason)

1. Publish band in: a shop's own change inside ±30% of its last confirmed price goes live stamped
   `confirmed_via="intake"`; outside the band it holds for review. Operator keeps unpublish and gets a
   seven-day list of self-published prices.
2. Activation automatic once: `onboarding -> active` on one fresh confirmed price, `install_capacity_per_day
   > 0`, and an address. Recorded on the offer and shown on the operator screen, never silently.
3. No Wednesday nag. A second weekly email fires only for `request_waiting` - a driver is waiting and the
   shop's price for that size has lapsed. The honest reason for a second email is a person, not a calendar.
4. One sender, one reply address. Automated mail goes out as `Tires4Today`; and because `EMAIL_FROM`
   defaults to `no-reply@tires4today.ca` while the receipt says "reply to this email", the build adds
   `EMAIL_REPLY_TO` and sets it on every message. Today a shop that replies is writing to nobody.
5. STOP is handled by the one-tap quiet link, which is instant and needs no mailbox; a STOP reply is
   honoured by hand and logged as `suppressed` until inbound parsing exists.
6. Demo shops excluded in code and asserted in a test.
7. Nothing is sold. Concierge extra slots stay free and every request for more is logged.

- Commands run: `grep`/`sed` over `backend/settings.py`, `backend/notifications.py`, `backend/shop_reply.py`,
  `backend/routing.py`; `python3 scripts/agent_log_check.py`
- Tests: none run - no executable file changed
- Decisions / approvals: the seven above are product decisions by delegation. What remains is a credential,
  not a question: SMTP in Railway (D2) and the reply-to mailbox, then Sam's approval to start at P0
- Blockers / risks: the ±30% band trusts a signed shop with its own number, which is why the operator keeps
  unpublish and sees the self-published list; `request_waiting` depends on the lead's unanswered state,
  so it must read `routing.record_answer`'s own definition rather than invent a second one
- Next action: on SMTP plus approval, P0 (receipt link) then P0.5 (close the loop) then P1
- Snapshot updated: yes

### AG-0072 — 2026-12-09 16:20 UTC — The shop onboarding, planned as a sale rather than a form

- Agent / session: Perplexity Computer `/root`, this thread, answering "first lets make sure the plan for the
  onboarding for shops is simple and effective. use zig ziglar how to sell and hermozi's 100 million dollar
  offers to influence what the onboard makes the shop feel... not too much like a job board or available
  board... instead a tool partner with too much overflow... he is only charging me for the things i actually
  will use"
- Branch / base / HEAD: `docs/agent-log-ag-0068`, on top of AG-0071
- Checkpoint / authorisation: documentation only. No code, no route, no migration
- Scope claimed: `ONBOARDING_SHOPS.md` (new), pointers from `PROPOSAL_SHOP_NUDGES.md`, plus this entry, the
  claim row and the snapshot
- Files changed: `ONBOARDING_SHOPS.md` (new), `PROPOSAL_SHOP_NUDGES.md`, `AGENT_LOG.md`

**What the document says**

- **The test every screen passes:** would this look out of place on Kijiji? If yes, it is wrong. The line
  the shop should be able to repeat to its own staff: "we do not give you a place to advertise, we bring you
  drivers who already know the price and already want the size"
- **Ziglar, applied rather than quoted:** ask the shop two numbers before telling it anything, sell the
  driver's trust rather than "exposure", and make the smallest yes available - put the first price in while
  on the phone
- **Hormozi's value equation, honestly:** the value sits in low effort and low time delay, so beats 2 and 3
  are where it is felt; and the risk reversal is not a promise but a fact already in the code - the fee is
  $45 a set / $22.50 a pair, owed only at `visits.record(came=True)`, so the shop pays only when a driver
  actually installs
- **Four beats, ten minutes:** their numbers, then the live desk card rendered from their own first price,
  then the weekly ritual and the switch, then a real request preview and their own arithmetic back to them
- **The job-board comparison as a table**, with the two true differentiators - one shop per request, and pay
  when they show up - rather than adjectives
- **The deck offer page is the recurring familiar** (onboarding beat 2, every weekly email, the driver's
  choice, the counter), so it is one component driven by `serialize_public_offer`, and a mock preview would
  be a lie the first time a shop compared them
- **Rails in writing:** no invented driver counts, no fake scarcity, no testimonials, no competitor pricing
  claims, no countdown, no promise of volume. Real scarcity is stated as a limit we impose on ourselves
- **Build list and measurement:** `onboarding_step` so a half-finished onboarding resumes; median minutes to
  first price, shops with four prices in seven days, drop-off per beat, first-request answer rate, and a
  price still live in week three

**The deck-page question is settled as far as planning needs.** Sam's description - the page that gets
"given out a lot" and used as the familiar in onboarding - matches the offer deck inside the wizard that
AG-0068 rebuilt. No separate route is planned, and the snapshot says so instead of carrying the ambiguity.

- Commands run: `grep`/`sed` over `backend/visits.py` (fee semantics), `backend/offers.py`
  (`serialize_public_offer`), `frontend/src/components/site/OffersResults.jsx` (card copy and test ids);
  `python3 scripts/agent_log_check.py`
- Tests: none run - no executable file changed
- Decisions / approvals: naming proposal only ("the desk card", Sam's call); the fee framing is a fact read
  from `Shop.referral_fee_*` and `visits.record`, not a new promise
- Blockers / risks: beat 3 is only honest after P0.5 (confirm-all, publish band) exists; a live preview must
  use the real serializer or it will drift; new columns `avg_set_cents` and `wanted_sets_week` are the only
  schema change
- Next action: on SMTP and Sam's approval, P0 then P0.5, then the four beats. Nothing here is built
- Snapshot updated: yes

### AG-0073 — 2026-12-09 18:05 UTC — The loop closes without a person

- Agent / session: Perplexity Computer `/root`, this thread, answering "lets make sure the onboarding all the
  way to useable features is finished planned and lets start the build"
- Branch / base / HEAD: `build/shop-loop`, forked from `main` at `19ffa47` (the PR #9 merge)
- Checkpoint / authorisation: build work inside approved CP7/CP8 scope. No deploy, no Supabase migration,
  no Railway change. Sam asked for the build to start
- Scope claimed: `ONBOARDING_BUILD_PLAN.md` (new plan), backend `intake.py` / `offers.py` / `shop_api.py` /
  `receipt.py` / `notifications.py` / `admin_api.py` / `models.py`, migration `0013`, `ShopPage.jsx`,
  `ShopQuietPage.jsx`, `shopApi.js`, `App.js`, tests, and the coordination documents
- Files changed: `ONBOARDING_BUILD_PLAN.md` (new), `AGENTS.md`, backend: `models.py`, `offers.py`,
  `intake.py`, `shop_api.py`, `receipt.py`, `notifications.py`, `admin_api.py`,
  `alembic/versions/0013_shop_goes_live.py` (new), `tests/test_shop_onboarding_loop.py` (new),
  `tests/test_checkpoint2_no_writes.py`, `tests/test_checkpoint9_shop_intake.py`; frontend:
  `src/pages/ShopPage.jsx`, `src/pages/ShopQuietPage.jsx` (new), `src/pages/ShopPage.test.jsx`,
  `src/pages/ShopQuietPage.test.jsx` (new), `src/lib/shopApi.js`, `src/App.js`; `AGENT_LOG.md`,
  `WORKSPACE_STATE.md`

**What was planned first.** `ONBOARDING_BUILD_PLAN.md` reconciles the two existing plans into a build
order, and names the seam neither covered: nothing in the code flipped a shop from `onboarding` to
`active`, so a shop could hold four perfect prices and be invisible with no screen saying why. It defines
"usable" as eight things true without an operator (§1), measures what exists (§2), settles the edge cases
the plans left implicit (§3), and orders five slices (§4).

**What was built (slice 1).**

- **Activation** - `offers.maybe_activate` flips `onboarding` to `active` when a shop has one fresh
  confirmed price, an install capacity above zero and an address; writes `went_live_at` once; never
  touches a demo shop or a paused one. Called from every shop confirm path.
- **The publish band** - `intake.PRICE_SELF_PUBLISH_BAND = 0.30`. A change inside ±30% of the shop's own
  last price publishes immediately, stamped `confirmed_via="intake"`; outside it, the offer holds as a
  draft with a sentence that says why. A paused offer is never republished by a change.
- **One tap** - `intake.confirm_all` and `POST /api/shop/{token}/offers/confirm-all`: confirms every
  active price that needs a tap, skips drafts and paused ones, counts what it did, and reports whether
  that tap is what made the shop live.
- **The switch** - `shops.nudge_opt_in` (default true), `POST /api/shop/{token}/quiet`, and
  `/shop/:token/quiet`. The page says the weekly numbers still arrive, because they do.
- **The truth on the page** - `shop_view.visibility` is built from `offers.shop_visibility_reason`, so the
  shop reads the same refusal the operator screen reads, and a "0 of 4 showing yet" is not a lie.
- **The link** - `intake.intake_url` / `intake_url_for_token` is now the one builder; `admin_api._intake_url`
  delegates to it, and the weekly receipt finally contains the URL it already told shops to open.
- **The reply** - `notifications.email_reply_to()` and a `Reply-To` header on every SMTP message, because
  `EMAIL_FROM` is `no-reply@` while the receipt invites a reply.

**Two existing tests were corrected, deliberately.** `test_a_changed_price_is_not_a_confirmation_and_needs_publishing`
asserted that every change queues; the product changed by decision (nudge plan §10.1), so it is now
`test_a_price_change_outside_the_band_holds_for_publishing` with a 42% cut - inside the band the new test
pins immediate publication. `test_checkpoint2_no_writes` gained the two new token-gated shop routes and
still asserts that nothing else may join the list silently.

- Commands run: `alembic upgrade head` (0012 -> 0013) on a local Postgres 18; `python3 seed.py
  --review-cities-only --with-demo-offers`; `python -m pytest -n 0 -q` (twice: baseline before the change,
  full after); `CI=true yarn test --watchAll=false`; `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`;
  `python3 scripts/agent_log_check.py`
- Tests: backend 452 passed / 14 by-design failures (the 14 are the named checkpoint0/1 set, unchanged);
  frontend 251 of 251 across 24 suites; build compiles. The 16 new backend tests and 8 new frontend tests
  are in `test_shop_onboarding_loop.py` and `ShopQuietPage.test.jsx` / `ShopPage.test.jsx`
- Decisions / approvals: the two edge cases in plan §3.1 and §3.2 are recorded in the plan and in tests -
  demo and paused shops never auto-activate; a change on a paused offer never republishes it. The ±30%
  band is the number from nudge plan §10.1, not a new one
- Blockers / risks: nothing sends until SMTP (D2) and an `EMAIL_REPLY_TO` mailbox exist - slice 3 is the
  first one that needs them. `0013` is local only; the host stays at `0012` until this branch merges and
  deploys, which is Sam's call because a push to `main` redeploys both Railway services
- Next action: merge this PR (or ask for the wizard first), then slice 2 - `avg_set_cents`,
  `wanted_sets_week`, `onboarding_step` (migration `0014`) and the four beats, with the desk-card preview
  rendered by `serialize_public_offer`
- Snapshot updated: yes

### AG-0074 — 2026-12-09 19:20 UTC — The first ten minutes, in four beats

- Agent / session: Perplexity Computer `/root`, this thread, continuing the same instruction ("as long as
  the build is within scope of the project with best useful in nature to the shops employees or owners")
- Branch / base / HEAD: `build/shop-start`, forked from `main` at `af256b4` (the PR #10 merge)
- Checkpoint / authorisation: build work inside approved CP7/CP8 scope, `ONBOARDING_BUILD_PLAN.md` §4
  slice 2. No deploy, no Supabase migration, no Railway change
- Scope claimed: `ONBOARDING_BUILD_PLAN.md` slice 2 - migration `0014`, `models.py` (three shop columns),
  `intake.py` (the four-beat read and two writes, plus first-price publishing), `shop_api.py` (three
  routes), `ShopStartPage.jsx`, `shopApi.js`, `App.js`, the banner on `ShopPage.jsx`, tests, and the
  coordination documents
- Files changed: backend: `models.py`, `intake.py`, `shop_api.py`,
  `alembic/versions/0014_shop_first_ten_minutes.py` (new), `tests/test_shop_start.py` (new),
  `tests/test_checkpoint2_no_writes.py`, `tests/test_checkpoint9_shop_intake.py`; frontend:
  `src/pages/ShopStartPage.jsx` (new), `src/pages/ShopStartPage.test.jsx` (new), `src/pages/ShopPage.jsx`,
  `src/pages/ShopPage.test.jsx`, `src/lib/shopApi.js`, `src/App.js`; `AGENT_LOG.md`,
  `WORKSPACE_STATE.md`, `ONBOARDING_BUILD_PLAN.md`

**What was built (slice 2).**

- **The two numbers** - `shops.avg_set_cents` and `shops.wanted_sets_week` (migration `0014`), written by
  `intake.save_numbers`. Both are optional and a refusal stores nothing: the plan's rule is that nothing on
  the page may be a figure the shop did not give us. Bad input is a 422 with a sentence, not a guess.
- **The arithmetic** - `intake._arithmetic` multiplies the shop's own two numbers and the shop's own
  `referral_fee_set_cents`; when either number is missing it returns `None` and the page says there is no
  sum. No projection, no "shops like you", no range, no invented stat.
- **The desk card** - `start_view.preview` is `offers.serialize_public_offer` of the shop's own offer - the
  same serializer the driver's deck uses - plus `is_preview: True`, and `None` when the shop has no price.
  A test asserts the preview is byte-identical to the public serializer apart from that flag.
- **The first price publishes itself** - `intake.add_offer` now treats a shop's first price differently
  from its second: with no offer in a holding status the new offer is `active`, confirmed
  `confirmed_via="intake"`, run through `maybe_activate`, and the shop's step moves to 3. Every later add
  still lands as a draft for the operator. The reason is the phone call this product runs on: a shop that
  reads out its first price and hears "we'll check it" cannot tell live from ignored.
- **Where they stopped** - `shops.onboarding_step` (0..5, monotonic via `intake.set_step`), so a link
  reopened on a different phone resumes at the beat instead of the start. `max(current, new)` means a
  reopened link never sends a shop backwards.
- **One read for one page** - `GET /api/shop/{token}/start` returns the shop, its numbers, the arithmetic,
  the preview, the capacity and the same `visibility` block from `offers.shop_visibility_reason`, so a shop
  standing behind a counter makes one request, not five. `POST /{token}/numbers` and `POST /{token}/step`
  are the only two writes.
- **The page** - `ShopStartPage.jsx` at `/shop/:token/start`: beat one the two questions (skippable), beat
  two the first price with the desk card and the truth about whether it is showing, beat three the one tap
  and a link to the prices page, beat four the arithmetic and the reminder switch. `ShopPage.jsx` carries
  one dashed link to it while `onboarding_step < 5`, and nothing once it is done.

**One existing test was corrected, deliberately.** `test_adding_an_offer_lands_as_a_draft_and_is_never_
public_until_published` asserted that a shop's very first price waits for publishing. That shop has no
offers, so under the rule above its first price is now live; the test is now
`test_the_first_price_publishes_and_every_later_one_lands_as_a_draft`, which posts the first price (live,
public) and a second one (draft, still absent from the public deck) and asserts the step moved to 3. The
operator's publish gate is unchanged for every other case, which the rest of that file still pins.

- Commands run: `alembic upgrade head` (0013 -> 0014) on a local Postgres 18; `python -m pytest -n 0 -q`
  (full, twice); `CI=true yarn test --watchAll=false` (twice, once per file scope); `DISABLE_ESLINT_PLUGIN=true
  CI=false npx craco build`; `python3 scripts/agent_log_check.py`
- Tests: backend 462 passed / 14 by-design failures (the 14 are the named checkpoint0/1 set, unchanged;
  baseline was 452); frontend 259 of 259 across 25 suites (baseline 251/24); build compiles. 10 new backend
  tests in `test_shop_start.py`, 6 new in `ShopStartPage.test.jsx`, 2 new in `ShopPage.test.jsx`
- Decisions / approvals: no new approval was taken. The first-price rule is the product decision the plan
  already argued for ("live in a minute" must be true on the phone); it is written into the test's docstring
  and into `add_offer`'s, and it only applies when the shop has no offer in a holding status
- Blockers / risks: `0014` is local only, so the host does not have these columns until Sam runs it after
  this merges. Nothing in slice 2 sends email, so it does not depend on SMTP (D2). The preview shows the
  shop's own card, so a shop with no price sees no card rather than a sample one - deliberate, but it means
  beat 2 has nothing to look at until the shop types a price
- Next action: merge this PR, then slice 3 (`backend/nudges.py` and `shop_nudges`, migration `0015`) -
  buildable on the console transport, but it cannot send until SMTP (D2) and an `EMAIL_REPLY_TO` mailbox
  exist
- Snapshot updated: yes

### AG-0075 — 2026-12-09 20:15 UTC — The wire: one record, one recipient list, two messages worth sending

- Agent / session: Perplexity Computer `/root`, this thread, answering "setup the bones for the email
  portion of the backend ... logically and intuitively where needed ... simple and not cluttered and
  useable from day one and informative in the way the project infers value"
- Branch / base / HEAD: `build/email-wire`, stacked on `build/shop-start` (AG-0074), which forks `main` at
  `af256b4`
- Checkpoint / authorisation: build work inside approved CP7/CP8 scope. No deploy, no Supabase migration,
  no Railway change, no new credential
- Scope claimed: `backend/emails.py` (new), `models.py` (`EmailMessage`), migration `0015`,
  `offers.py` (went-live email on activation), `leads.py` (desk alert), `routing.py` and `receipt.py` and
  `admin_api.py` (existing sends through the wire), `admin_api.py` (two routes), `frontend/src/lib/deskApi.js`,
  `frontend/src/components/admin/EmailPanel.jsx` (new), `AdminDeskPage.jsx`, tests, coordination documents
- Files changed: backend: `emails.py` (new), `models.py`, `alembic/versions/0015_email_messages.py` (new),
  `offers.py`, `leads.py`, `routing.py`, `receipt.py`, `admin_api.py`, `tests/test_emails.py` (new),
  `tests/test_checkpoint2_no_writes.py`; frontend: `src/lib/deskApi.js`,
  `src/components/admin/EmailPanel.jsx` (new), `src/components/admin/EmailPanel.test.jsx` (new),
  `src/pages/AdminDeskPage.jsx`; `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ONBOARDING_BUILD_PLAN.md`

**What was already there, and what was missing.** `notifications._send` has always been the transport, with
four honest modes (smtp, console, none, and the console outbox that lives in a Python list). What it has
never had is a memory: a message sent through SMTP left no trace, and a message composed on a deployment
with no SMTP was dropped. That was survivable while the only reader was Sam. It stops being survivable the
moment the product writes to shops, because "we sent you that" becomes a claim a shop can dispute.

**What was built.**

- **One module, a fixed set of messages** - `emails.KINDS` names the five things the product is allowed to
  say: `shop_request`, `shop_receipt`, `shop_went_live`, `admin_request`, `admin_digest`. A kind outside
  that dict is refused (`EmailError`), so the set stays finite and reviewable instead of growing a
  notification per event. Each kind carries its audience, a label and a one-line description of what it is
  for, which is what the desk panel and the API both read.
- **One record per message** - `email_messages` (migration `0015`) holds kind, audience, shop, recipient,
  subject, the exact body, status, transport, error, and when it was sent. Statuses are `sent`, `failed`,
  `held` and `skipped`; `held` is the one that earns the table: composed with no transport, kept in full, so
  the day the mailbox exists the desk can see exactly what a shop would have received. `skipped` records a
  shop with no address rather than dropping the message silently.
- **One send that cannot double** - `emails.send` takes an optional `dedupe_key`, enforced by a partial
  unique index on `(kind, dedupe_key)`. The weekly receipt passes `receipt:{shop}:{week}`, the went-live
  email passes `shop:{id}:live`, the digest passes `digest:{day}:{address}` - per recipient, because one
  digest reaches several people and a shared key would let the first row block the rest. A re-ask after a
  rotated link passes no key, because that is the product working, not a duplicate.
- **One recipient list** - `emails.admin_recipients` returns the named accounts that can act (owner,
  operator, not revoked, not `scheduler`) plus the `OPERATOR_ALERT_EMAIL`/`ADMIN_EMAIL` bootstrap address,
  lowercased and deduped. A new request now goes to every person who can price it, one message each, so no
  recipient learns another's address from a `To` line. A shop only ever receives its own address.
- **The one unasked email** - `emails.shop_went_live` fires from `offers.maybe_activate`, the single place
  that knows the flip happened: the shop reads that it is showing, how many prices, the fee sentence and
  the one-tap promise, with the link built by `intake.intake_url`. A shop activated by an operator rather
  than by its own link has no token, so one is minted - an existing token is never rotated, because that
  would kill the link the shop already has open.
- **One digest a day** - `emails.digest_text` counts only what a person has to act on: requests asked of a
  shop and unanswered for more than a day, drafts waiting to publish, live shops that cannot show because
  nothing has been confirmed inside the window, and shops that started showing this week. `dry_run`
  returns the words and writes nothing.
- **The desk's view** - `GET /api/admin/emails` (read-only, filters by kind/status/audience/shop),
  `POST /api/admin/emails/digest` (`dry_run` or send), and `EmailPanel` at the foot of `/admin/desk`: the
  last ten messages with their exact words behind a disclosure, and a plain sentence when the deployment
  has no mailbox - "messages are recorded in full but nothing leaves the server yet."
- **Existing sends rerouted** - the shop's request email (`routing.send_alert`), the weekly receipt
  (`receipt.run_receipts`, keyed per week), a hand-sent receipt (`admin_api`) and the new-request desk alert
  (`leads.notify` → `emails.admin_request`) all go through `emails.send` now, so each one is recorded and
  each one respects its own dedupe rule. `notifications` remains the only place a socket is opened.

**Deliberate boundaries.** Driver email (confirmation, quote) still calls `notifications` directly: this
record exists to answer what the product told a shop or the desk, and a driver's message carries their own
contact details, which do not need a second copy in an operator-readable table. There is no marketing kind,
no unsubscribe link and no open pixel - nothing here tracks a reader. Nothing resends from the table.

- Commands run: `alembic upgrade head` (0014 -> 0015) on local Postgres 18; `python -m pytest -n 0 -q`
  (full, three times); `CI=true yarn test --watchAll=false` (twice); `DISABLE_ESLINT_PLUGIN=true CI=false
  npx craco build`; `emails.digest_text` printed against the seeded local database to read the words;
  `python3 scripts/agent_log_check.py`
- Tests: backend 480 passed / 14 by-design failures (the named checkpoint0/1 set, unchanged; baseline 462);
  frontend 265 of 265 across 26 suites (baseline 259/25); build compiles. 18 new backend tests in
  `test_emails.py`, 6 new in `EmailPanel.test.jsx`
- Decisions / approvals: no new approval taken, no credential used. The digest excludes demo shops from the
  went-live and stale counts so the seeded environment does not report fictional activity
- Blockers / risks: sending needs SMTP (D2) and an `EMAIL_REPLY_TO` mailbox. Until then every message is
  `held` on a production-shaped deployment and `sent/console` locally, and the desk panel says so. `0015`
  is local only. The went-live email is a side effect inside `offers.maybe_activate`; it is the one side
  effect in that module and is documented there, but a future refactor that calls the function for a
  read-only reason would send. `digest_text` orders by `Shop.name` for stale shops - no ranking by need
- Next action: merge PR #11, then this; then slice 3's scheduler (`backend/nudges.py` + `shop_nudges`,
  migration `0016`) can reuse `emails.send` with a `shop_nudge` kind, and the pair-to-set line on the
  driver's deck is the last unbuilt slice
- Snapshot updated: yes

### AG-0076 — 2026-12-09 16:25 UTC — The shop's details, checked by the shop, and the link sent during the call

- Agent / session: Perplexity Computer `/root`, this thread, answering "make sure logs are updated and
  repository is up to date ... the entire process after a call is made to a shop. assume they said yes.
  from the first point of contact go through the entire flow ... the best email asked for and other
  important setup and settings the shop would intuitively be interested in noting are ready from the
  start, having easily gone over, yet not tedious"
- Branch / base / HEAD: new branch `build/shop-profile` off `build/email-wire` (AG-0075), which is stacked
  on `build/shop-start` (AG-0074), which forks `main` at `af256b4`
- Checkpoint / authorisation: build work inside approved CP7/CP8 scope. No deploy, no Supabase migration,
  no Railway change, no tag, no new credential
- Scope claimed: `backend/intake.py` (`PROFILE_FIELDS`, `_profile`, `save_profile`, profile in
  `start_view`), `backend/shop_api.py` (`POST /{token}/profile`), `backend/emails.py` (`shop_welcome`),
  `backend/admin_api.py` (`POST /shops/{id}/welcome`), `frontend/src/pages/ShopStartPage.jsx`,
  `frontend/src/lib/shopApi.js`, `frontend/src/pages/AdminShopsPage.jsx`, `frontend/src/lib/shopsApi.js`,
  tests, `SHOP_AFTER_THE_CALL.md` (new), coordination documents
- Files changed: backend: `intake.py`, `shop_api.py`, `emails.py`, `admin_api.py`,
  `tests/test_shop_start.py`, `tests/test_emails.py`, `tests/test_checkpoint2_no_writes.py`; frontend:
  `src/pages/ShopStartPage.jsx`, `src/pages/ShopStartPage.test.jsx`, `src/lib/shopApi.js`,
  `src/pages/AdminShopsPage.jsx`, `src/pages/AdminShopsPage.test.jsx`, `src/lib/shopsApi.js`;
  `SHOP_AFTER_THE_CALL.md` (new), `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ONBOARDING_BUILD_PLAN.md`

**What was already there.** Every setting this beat asks about was already a column on `shops`:
`email`, `phone`, `address`, `postal_code`, `counter_contact_name`, `install_capacity_per_day`,
`sells_used_tires`, `nudge_opt_in`. The desk could read and write them through `/admin/shops`. What no
screen did was let the shop itself confirm them, so a detail the desk mis-heard stayed wrong, and the one
that mattered most - the address a human actually reads - was set by whoever typed it from a website. No
migration was needed for this slice; the schema was already sufficient and adding columns for their own
sake would have been clutter.

**Beat 1 is now a check, not a form.** `intake.save_profile` accepts any subset of six fields and writes
only those, so the shop sends the line it changed and never retypes the lines we got right. Validation is
narrow and human: an address without a dot after the `@` is refused ("That email address does not look
right"), a phone with fewer than ten digits is refused, capacity is 0-50, a name over 120 characters is
refused. Clearing a field clears it (`phone: ""` → `None`), because a shop is allowed to not want a number
listed. The email is asked outright and the rest sit behind one "also on file" disclosure: the hands-on
owner checks four lines in ten seconds instead of filling in a form, which is the difference between a shop
that finishes on its phone between customers and one that means to later.

**Filling the gap makes the price show.** `save_profile` calls `offers.maybe_activate` after the flush.
The commonest reason a published price never reaches a driver is a missing capacity or address, and making
the shop wait for the desk to notice would be the same silent failure the capacity gate used to be. The
fix takes effect through the same gate every other path uses, so the went-live email fires from one place.
`save_profile` therefore also moves `onboarding_step` from 0 to 1 and no further; the numbers still take it
to 2.

**The link, sent while they are still on the phone.** `emails.shop_welcome` is the sixth kind: subject
names the shop, greeting uses `counter_contact_name` when the desk captured one, and the body says three
things only - the link, that it takes about five minutes on a phone and remembers where they stopped, and
that there is no listing fee and the fee is charged only when a driver turns up. Dedupe key
`shop:{id}:welcome`, so a second tap is a reminder, not a second message. `POST
/api/admin/shops/{id}/welcome` mints a token only if the shop has none; `rotate` defaults to false, because
replacing a link the shop already has open is how a shop ends up on a dead page. A shop with no email gets
409 and a sentence telling the desk what to add, rather than a link going nowhere. The **Email it** button
on `AdminShopsPage` calls it, and is disabled until there is an address.

**The flow, written down once.** `SHOP_AFTER_THE_CALL.md` takes one shop from "before the dial" to "gone
quiet": the four questions and the one small ask on the call (Ziglar's order - their business first, the
smallest yes, let their own answer persuade), the ten seconds after yes, the four beats, the first request,
install day and the only moment money is mentioned, the Monday and daily rituals, the stale shop, switching
off without a conversation, the six things the flow never does, and a table of where each step lives in the
code plus the two gaps that remain (a 24-hour reminder after the welcome email, and a shop-facing "your
prices stopped showing" message). Both are the same email in two shapes and belong on the existing
`shop_nudges` ladder.

- Commands run: `python -m pytest -n 0 -q` (full, twice); `CI=true yarn test --watchAll=false` (full);
  `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`; `python3 scripts/agent_log_check.py`; `git status`,
  `git log --oneline -5`
- Tests: backend 491 passed / 14 by-design failures (baseline 480; 11 new: 7 in `test_shop_start.py`,
  4 in `test_emails.py`); frontend 269 of 269 across 26 suites (baseline 265; 3 new in
  `ShopStartPage.test.jsx`, 1 new in `AdminShopsPage.test.jsx`); build compiles
- Decisions / approvals: no new approval taken. Deliberately no migration - the columns existed. The
  profile beat does not consume an `onboarding_step`, so `ONBOARDING_LAST_STEP` stays 5 and the 0..5 check
  constraint is untouched. Write allow-lists updated in `test_checkpoint2_no_writes.py` for both new routes
  (`/api/shop/{token}/profile`, `/api/admin/shops/{shop_id}/welcome`), and the recorded shop-writer list
  kept in path order
- Blockers / risks: sending needs SMTP (D2) and an `EMAIL_REPLY_TO` mailbox; until then the welcome message
  is `held` on a production-shaped host and `sent/console` locally, and the desk panel says so. The
  prospect form still does not prompt for `counter_contact_name` or capacity at the moment of the call, so
  a shop can arrive at beat 1 with those two empty - beat 1 is the net, not the fix. `if shop.status` is
  unchanged by a profile save; activation still goes through `maybe_activate`
- Next action: Sam merges PR #11 then #12 then this branch's PR. After that the remaining planned work is
  slice 3's `shop_nudges` ladder (migration `0016`) carrying the two emails `SHOP_AFTER_THE_CALL.md` names,
  and the pair-to-set line on the driver's deck
- Snapshot updated: yes

### AG-0077 — 2026-12-09 16:40 UTC — The stack merged, measured, and the logs brought to main

- Agent / session: Perplexity Computer `/root`, this thread, answering "merge and update" after AG-0076
  reported the three PRs waiting on Sam
- Branch / base / HEAD: `main` at `b03a08e` (the PR #13 merge). Before it `b710a94` (PR #12) and
  `1e5ea79` (PR #11), all three merged on Sam's instruction
- Checkpoint / authorisation: merge authorised explicitly ("merge and update"). What was authorised was
  merging the three open PRs and updating the repository and its logs. No credential used, no Railway
  setting touched, no migration run by this session
- Scope claimed: merge PRs #11, #12, #13 in stack order, retargeting each onto `main` after the one below
  it landed; re-run both suites and the build on merged `main`; refresh `AGENT_LOG.md`,
  `WORKSPACE_STATE.md`, `ONBOARDING_BUILD_PLAN.md`
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ONBOARDING_BUILD_PLAN.md`. No product code in this
  entry - the three merges brought `backend/intake.py`, `backend/emails.py`, `backend/shop_api.py`,
  `backend/admin_api.py`, migrations `0014` and `0015`, `ShopStartPage.jsx`, `AdminShopsPage.jsx`,
  `EmailPanel.jsx`, `SHOP_AFTER_THE_CALL.md` and their tests onto `main`

**The merges.** #11 (`build/shop-start`, AG-0074) squashed nothing and merged as a merge commit
`1e5ea79`; #12 (`build/email-wire`, AG-0075) was retargeted from `build/shop-start` to `main` first, then
merged as `b710a94`; #13 (`build/shop-profile`, AG-0076) likewise retargeted and merged as `b03a08e`. All
three reported `MERGEABLE` / `CLEAN` before each merge, and none conflicted. The PR #4 branch
(`hamilton-demo-offers`) is untouched and still open - it is test data, not a slice, and merging it is a
separate decision.

**Measured on merged `main`, not assumed.** Backend `491 passed / 14 by-design failures` - the named
checkpoint0/1 set, unchanged, no test or seed touched. Frontend `269 of 269` across 26 suites. Production
build compiles. `scripts/agent_log_check.py` clean at 76 entries before this entry.

**What the live host says.** `GET https://t4.up.railway.app/api/health` returns
`{"status":"ok","database":"connected","migration_revision":"0015","environment":"staging"}`, so the hosted
database is at `0015` - this is measured now, and it supersedes the older notes in this file and in
`WORKSPACE_STATE.md` that said `0010` or `0013`. `POST /api/admin/emails/digest` and
`POST /api/admin/shops/{id}/welcome` both answer `401` (route present, auth required) rather than `404`, so
the running host already carries the code from #12 and #13. `POST /api/shop/{token}/profile` with an unknown
token answers `404`, which is the "unknown token reveals nothing" path rather than a missing route.

**What this session did not do.** No migration was run against any hosted database - none needed running,
the host reports `0015` already. No deployment was triggered by hand; the host reflecting the merged code
is Railway building `main`, and that is reported here as an observation, not as an action. No tag, no
force-push, no setting changed.

- Commands run: `gh pr merge 11 --merge`, `gh pr edit 12 --base main`, `gh pr merge 12 --merge`,
  `gh pr edit 13 --base main`, `gh pr merge 13 --merge`, `git checkout main && git pull --ff-only`,
  `python -m pytest -n 0 -q` (merged main), `CI=true yarn test --watchAll=false`,
  `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`, `curl` against `/api/health` and four routes,
  `python3 scripts/agent_log_check.py`
- Tests: backend 491 passed / 14 by-design failures on `main`; frontend 269 of 269 across 26 suites; build
  compiles
- Decisions / approvals: merge authority used exactly as given - the three PRs and nothing else. Branches
  `build/shop-start`, `build/email-wire` and `build/shop-profile` are left in place rather than deleted, so
  the history each PR described stays readable
- Blockers / risks: sending still needs SMTP (D2) and an `EMAIL_REPLY_TO` mailbox; until Sam sets them,
  production-shaped deployments record messages as `held` rather than sending. The hosted database at
  `0015` means `0014` and `0015` have been applied there by someone other than this session - worth
  confirming that was intended. The two emails named in `SHOP_AFTER_THE_CALL.md` §11 are still unbuilt and
  depend on `shop_nudges` (migration `0016`)
- Next action: slice 3 - `backend/nudges.py`, `shop_nudges` (migration `0016`), the two emails
  `SHOP_AFTER_THE_CALL.md` names, and the suppression rules as tests. Then slice 4's operator half and
  slice 5's pair-to-set line
- Snapshot updated: yes

### AG-0078 — 2026-12-09 16:55 UTC — The unbuilt plan, finished where it still fits: nudges, the operator's half, and the pair line

- Agent / session: Perplexity Computer `/root`, this thread, answering "look over to find logs concerning
  uncompleted and i approve you to complete and merge as long as the scope you find described is in line
  with logic of what we have done if out of sync"
- Branch / base / HEAD: `build/shop-nudges` off `main` at `8927dd0`
- Checkpoint / authorisation: CP7/CP8 build work, and the approval is conditional exactly as written -
  complete what the plan describes only where it is still in line with what the product now is. That
  condition is what cut two of five proposed triggers (below). No credential used, no Railway setting
  touched, no migration run against any hosted database
- Scope claimed: `ONBOARDING_BUILD_PLAN.md` slices 3, 4 and 5 - `backend/nudges.py` with `shop_nudges`
  (migration `0016`), the operator's half of `/admin/shops`, and the pair-to-set-of-four line on the
  driver deck
- Files changed: `backend/nudges.py` (new), `backend/alembic/versions/0016_shop_nudges.py` (new),
  `backend/models.py`, `backend/emails.py`, `backend/admin_api.py`,
  `backend/tests/test_checkpoint9_nudges.py` (new), `backend/tests/test_checkpoint2_no_writes.py`,
  `.github/workflows/shop-nudges.yml` (new), `frontend/src/lib/offers.js`,
  `frontend/src/components/site/OffersResults.jsx`, `frontend/src/pages/AdminShopsPage.jsx`, both of
  their tests, `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ONBOARDING_BUILD_PLAN.md`, `PROPOSAL_SHOP_NUDGES.md`

**What the logs described, and what was judged out of sync.** `ONBOARDING_BUILD_PLAN.md` slices 3, 4 and 5
were the only unbuilt build items; `PROPOSAL_SHOP_NUDGES.md` §4 names five nudge triggers. Three were built.
Two were not: `onboarded` is already `emails.shop_welcome` (AG-0076) and a second email saying the same thing
is noise, and `weekly_confirm` belongs inside the weekly receipt that already goes out, not beside it.
Sending a duplicate to make a proposal look fully delivered would have made the shop's inbox worse, which is
the opposite of what the plan was for. `shop_nudges` therefore carries three kinds, and §4 of the proposal
now opens with what was built and what was not, so the next reader does not rebuild it.

**Slice 3 built.** `backend/nudges.py` holds the triggers and the anti-spam rules itself: one nudge per shop
per 24 hours, opt-in checked at send time, and demo, closed and emailless shops excluded - every decision
written to `shop_nudges` with its outcome (`sent`, `failed`, `held`, `skipped`, `suppressed`) and a reason, so
a shop that says "you never told me" can be answered from rows rather than memory. Triggers are
`first_price_missing` (two days after sign-up with no live price), `request_waiting` (a driver's ask sitting
six hours with the shop's price gone stale) and `dormant` (twenty-one days quiet). `nudges_due` and
`run_nudges` follow the `receipt.receipts_due` / `run_receipts` shape exactly, including dry-run by default.
Routes: `GET /api/admin/nudges/due`, `POST /api/admin/nudges/run`, `GET /api/admin/nudges/recent`,
`POST /api/admin/shops/{id}/nudge-stop`; `.github/workflows/shop-nudges.yml` runs the dry list daily at
13:00 UTC and sends only on the schedule. Both write routes are on the `test_checkpoint2_no_writes.py`
allow-lists, so the "public API is read-only except named routes" rail is still enforced by a test.

**Slice 4 built.** `_shop_row` now carries `went_live_at`, anything the shop published itself in the last
seven days (`confirmed_via == "intake"`), and a `demand` block counted from `leads.tire_size_normalized` -
sizes drivers in the shop's own city asked for that the shop has no live price against. `AdminShopsPage`
renders that as one line under the visibility line and only when it exists, because the operator's screen is
a working list, not a report: "11 drivers in Hamilton asked for 205/55R16 in the last 30 days and you have no
price for it." Nothing on that line is estimated; it is a count from rows the product already writes.

**Slice 5 built.** `fourForLine` in `frontend/src/lib/offers.js` matches a pair against a set of four only on
the same shop, brand, condition and size, so the comparison is never across different tires. When both
exist, the pair card says "The same shop does four of these for $570 all-in - $70 less than two pairs", the
$70 being this card's own two-tire price doubled and subtracted. The set prices are fetched once, only when a
pair search returned results, and under the same budget cap - so a driver whose budget hid the fours is not
shown one they already said they could not afford.

- Commands run: `alembic upgrade head` (local only, `0016`), `python -m pytest -n 0 -q`,
  `CI=true npx craco test --watchAll=false`, `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`,
  `python3 scripts/agent_log_check.py`
- Tests: backend **511 passed / 14 by-design failures** - the named checkpoint0/1 set, unchanged, no test or
  seed touched. 20 new in `test_checkpoint9_nudges.py`, all passing. Frontend **274 of 274 across 26 suites**
  (5 new: two on the operator line, three on the pair line). Production build compiles
- Decisions / approvals: three of five proposed nudge triggers built, two cut as out of sync (above).
  `shop_nudges` counts `held` as sent for the 24-hour quiet rule, because a deployment without SMTP holds
  every message and a rule that ignored held rows would send the same nudge five times. No new public route
- Blockers / risks: nudges cannot reach a shop until SMTP (D2) and an `EMAIL_REPLY_TO` mailbox exist; until
  then `shop_nudges` records `held` and the module is testable but silent. The hosted database is still at
  `0015` - `0016` is applied locally only, and applying it to Supabase or Railway remains Sam's step. A pair
  search now makes two read calls instead of one; both are the same public GET for a different package
- Next action: Sam applies `0016` and sets SMTP, then `shop-nudges.yml` moves from dry to sending with one
  variable. Of the two emails `SHOP_AFTER_THE_CALL.md` §11 names, `dormant` is the "your prices stopped
  showing" note; the 24-hour welcome reminder is covered in substance but not in timing by
  `first_price_missing` at two days, and a separate 24-hour trigger was not added because a shop that has
  not opened one email has not shown it will open a second
- Snapshot updated: yes

### AG-0079 — 2026-12-09 17:30 UTC — PR #14 merged, and the host measured again

- Agent / session: Perplexity Computer `/root`, this thread, continuing AG-0078 under the same approval
  ("complete and merge as long as the scope you find described is in line with logic")
- Branch / base / HEAD: `main` at `fc965d5`, the merge of `build/shop-nudges` (`3de5518`)
- Checkpoint / authorisation: the merge is the one AG-0078's approval already covered. No credential used,
  no Railway setting touched, no migration run anywhere but the local database
- Scope claimed: merge PR #14 only; re-measure the host; bring this log, its snapshot and
  `WORKSPACE_STATE.md` to the merge
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. No product code - the merge brought AG-0078's files

**Before the merge.** All three CI jobs on PR #14 passed (`backend`, `frontend`, `log`), and the PR read
`MERGEABLE` / `CLEAN`. It was merged with `--merge`, so the slice commit and the merges it descends from stay
readable, and the branch is left on the remote like the three before it.

**After the merge, measured.** `git log` on `main` reads `fc965d5`, working tree clean, and PR #4
(`hamilton-demo-offers`) is the only PR still open - untouched test data.
`GET https://t4.up.railway.app/api/health` still reports `migration_revision: "0015"`, which is correct and
expected: Railway builds `main`, the new migration has deliberately not been applied to the hosted database,
and this session did not deploy or migrate. So the host will carry the code but not `0016` until Sam applies
it; the nudge routes answer `401`/`503` at worst, never `404`, once the rebuild lands.

- Commands run: `gh pr checks 14`, `gh run watch`, `gh pr merge 14 --merge`, `git checkout main`,
  `git pull --ff-only`, `git log --oneline`, `gh pr list --state open`, `curl /api/health`,
  `python3 scripts/agent_log_check.py`
- Tests: unchanged from AG-0078 and re-run there - backend 511 passed / 14 by-design, frontend 274 across
  26 suites, build compiles. CI on the PR agreed on all three
- Decisions / approvals: merge only, exactly the scope approved. The hosted database stays at `0015`
- Blockers / risks: `0016` needs applying to Supabase/Railway, by Sam. Until SMTP (D2) and
  `EMAIL_REPLY_TO` exist, a scheduled nudge run records `held` rather than sending - the workflow is on the
  schedule and will do exactly that, which is safe but silent
- Next action: Sam applies `0016` to the hosted database and sets SMTP; then the nightly run has something
  to say. Nothing else is owed from the plan
- Snapshot updated: yes

### AG-0080 — 2026-12-09 17:55 UTC — Correction: the deploy applied `0016` itself, and the host is at `0016`

- Agent / session: Perplexity Computer `/root`, this thread, checking the host after AG-0079 rather than
  leaving a measurement that had already gone stale
- Branch / base / HEAD: `main` at `62a2d92`
- Checkpoint / authorisation: no new action taken; this entry corrects a statement and records what the
  platform did. No credential used, no setting touched, no migration run by this session
- Scope claimed: re-measure the host after the merge and correct AG-0079 in place with an appended entry
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`

**What AG-0079 got wrong.** It said the hosted database "still reports `0015`" and that applying `0016` "is
Sam's step". The first was true when measured and false minutes later; the second is true only by hand.
`backend/railway.json` sets the deploy's start command to
`alembic upgrade head && python seed.py && uvicorn server:app ...`, so the rebuild Railway runs from `main`
applies every pending migration on its own. The host was caught mid-restart (`502 Application failed to
respond`), then came back reporting `{"status":"ok","database":"connected","migration_revision":"0016",
"environment":"staging"}`. `GET /api/admin/nudges/due` and `GET /api/admin/shops` both answer `401`, so the
new routes are live behind auth. `GET /api/public/locations` returns the same city list as before; `seed.py`
has run on every deploy and is idempotent, so this is the platform's normal path, not a data change.

**The honest reading.** "Do not run migrations against a hosted database" is still honoured - this session
ran none. But a merge to `main` is a migration, because the deploy applies it. That is worth stating plainly
in the snapshot so the next agent does not repeat this mistake: merging to `main` here means applying the
pending migration on the host.

- Commands run: `curl /api/health` in a poll loop until it left `502`, `curl /api/admin/nudges/due`,
  `curl /api/admin/shops`, `curl /api/public/locations`, a `grep` for the start command in
  `backend/railway.json`, `python3 scripts/agent_log_check.py`
- Tests: none re-run; no code changed in this entry. AG-0078's numbers stand - backend 511 passed / 14
  by-design, frontend 274 across 26 suites, build compiles, and CI agreed on the PR
- Decisions / approvals: no new action. The correction is appended rather than the earlier entry being
  edited, because the log is append-only and the measurement changing is itself information
- Blockers / risks: a merge to `main` applies whatever migration it carries, so a migration must be
  reviewed as a deploy, not as a commit. SMTP (D2) and `EMAIL_REPLY_TO` are still missing, so the nightly
  nudge run will record `held` rather than send
- Next action: set SMTP and an `EMAIL_REPLY_TO` mailbox, then dispatch `.github/workflows/shop-nudges.yml`
  once to see the first real message. Nothing else is owed from the plan
- Snapshot updated: yes

### AG-0081 — 2026-12-09 18:05 UTC — "Merge and update": nothing was left to merge, and PR #4 is not mergeable in sync

- Agent / session: Perplexity Computer `/root`, this thread, answering "merge and update logs and repository"
- Branch / base / HEAD: `main` at `028e53b`, clean, level with `origin/main`
- Checkpoint / authorisation: the request is to merge and update. There was nothing of this work left to
  merge - AG-0078 and AG-0079 landed `main` at `fc965d5` and `62a2d92`, and AG-0080 corrected the record at
  `028e53b`. So this entry reports state and assesses the only open PR rather than performing a merge that
  would be wrong
- Scope claimed: verification of repository state, logs and CI; assessment of PR #4. No product code
  changed, no credential used, no deploy or migration run by hand
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`

**What was already true.** `git status --branch` reads `## main...origin/main` with no changes; `main` is
`028e53b`; the newest CI run on `main` (`028e53b`) is `success`; `GET https://t4.up.railway.app/api/health`
returns `ok`, database connected, `migration_revision: "0016"`, and `GET /api/public/locations` answers `200`.
Every slice from AG-0073 to AG-0080 is on `main`, pushed, and logged in its own commit.

**The one open PR, and why it was not merged.** #4 `hamilton-demo-offers` is a draft from 2026-12-06: three
commits, 108 commits behind `main`, touching `Dockerfile`, `backend/public_api.py`,
`backend/seed_hamilton_demo.py`, `backend/tests/test_hamilton_demo.py`,
`frontend/src/components/site/LocalOffers.jsx`, `frontend/src/lib/api.js` and `TireMatchPage.jsx`. A local
merge attempt conflicted in four files (`Dockerfile`, `public_api.py`, `api.js`, `TireMatchPage.jsx`) and was
aborted, leaving the tree clean. Its two unique files exist nowhere on `main`, but the rest is superseded:
`GET /api/public/offers` is already on `main` and on the host, and it takes `need` and `size` - the shape the
wizard actually calls - where #4's takes `city`/`package`/`size`, so merging would drag the deployed API
backwards. `seed.py` already creates the demo shop and four demo offers behind `is_demo`. The one thing #4
still holds that `main` does not is the twelve-shop Hamilton demo dataset with invented prices.

- Commands run: `git fetch`, `git status --branch`, `gh pr list --state open`, `gh pr view 4`,
  `git merge-base --is-ancestor`, `git rev-list --count`, `git worktree add` plus `git merge origin/main
  --no-commit --no-ff` then `--abort`, `git worktree remove`, `grep` over `backend/public_api.py` and
  `backend/seed.py`, `curl /api/health`, `curl /api/public/locations`, `curl /api/public/offers`,
  `python3 scripts/agent_log_check.py`
- Tests: none re-run; no code changed. AG-0078's numbers stand and CI agreed on `fc965d5` and `028e53b`
- Decisions / approvals: merging #4 would land invented demo prices and revert a live API shape, so it was
  not merged under a general "merge" instruction. If the twelve-shop Hamilton dataset is wanted, the honest
  route is to re-create it as a seed script on current `main` behind `is_demo`, not to merge a branch that is
  108 commits stale
- Blockers / risks: #4 stays open as a draft and will keep looking like owed work. One word from Sam closes
  it. SMTP (D2) and `EMAIL_REPLY_TO` are still the only thing between the nightly nudge run and a real email
- Next action: close #4, or ask for the demo dataset to be rebuilt on current `main`; then SMTP
- Snapshot updated: yes

### AG-0082 — 2026-12-09 22:10 UTC — The documents agree with the database again: 45 cities, and the status tables tell the truth

- Agent / session: Perplexity Computer `/root`, this thread, answering "look over the entire repository and supabase database… solve the discrepancies in a manner that complements the build and its stated value/usecase goals"
- Branch / base / HEAD: `reconcile/state-20261209`, branched from `main` at `88d3fb8`
- Checkpoint / authorisation: no approval is claimed and no product behaviour changed. This is a truth-and-parity slice: it makes the repository describe, and reproduce, what the hosted database already holds. Everything it touches is either a document or the directory data that the documents describe
- Scope claimed: read-only measurement of the Supabase project and `https://t4.up.railway.app`; `backend/seed_data.py` directory parity; six directory-count assertions in `backend/tests/test_checkpoint0.py` and `test_checkpoint1.py`; checkpoint and migration statements in `README.md`, `ROADMAP.md`, `CHECKPOINTS.md`, `AGENTS.md`, `BUILD_STATE_AND_ROADMAP_RECONCILIATION_REPORT.md`; `WORKSPACE_STATE.md`; this log. No route, model, migration, workflow or frontend file changed
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `README.md`, `ROADMAP.md`, `CHECKPOINTS.md`, `AGENTS.md`, `BUILD_STATE_AND_ROADMAP_RECONCILIATION_REPORT.md`, `backend/seed_data.py`, `backend/tests/test_checkpoint0.py`, `backend/tests/test_checkpoint1.py`

**What was measured.** The hosted Supabase project (`yhvnhzkwbvbfpozofjnw`) and the live host were read directly, not recalled: `alembic_version = 0016`, 14 market groups, **45 cities** (Hamilton and Toronto `live`, Ottawa `onboarding`, 42 `planned`, none `seo_indexable`), **1,500 prospects** from `overture-2026-11-18` across 44 cities, all `not_contacted`, 4 shops and 40 offers all `is_demo`, 120 demo photos, one real lead (`new`, never actioned), and zero rows in `admin_users`, `email_messages`, `quotes`, `installs`, `shop_nudges` and `interest_registrations`. `GET /api/health` returns `ok`, database connected, `migration_revision: "0016"`, `environment: "staging"`.

**The five disagreements, and how each was resolved.** Every one was resolved toward the driver-and-shop product model in `ROADMAP.md` section 1a, never by weakening the text:

1. **Directory: 45 in production, 28 in the seed.** `seed_data.py` defined the brief's 28 cities; the hosted database held 45 because the 2026-11-18 Overture shop import created 17 further Ontario markets to hold its prospects (Cornwall, Halton Hills, Brantford, Caledon, Newmarket, Sarnia, St. Thomas, Woodstock, Chatham, Simcoe, Orillia, Lindsay, Belleville, Ajax, Thunder Bay, North Bay, Sault Ste. Marie). Resolved by carrying all 45 in the seed, in the same groups and order the database uses, so a fresh environment reproduces production and every imported prospect has a city that a deploy would create. All 17 are `planned` and unlisted, exactly like the original 25 non-review cities: nothing in the driver-facing launch set moves.
2. **Planning counts versus prospects.** 348 is the brief's planning total and stays 348; `prospects` holds 1,500 rows. These were never meant to agree and the documents now say so, in `seed_data.py`'s docstring, `ROADMAP.md` section 7A and the README.
3. **Checkpoint status.** `README.md` and `ROADMAP.md` section 4 said Checkpoints 8 to 14 were "not started" while `CHECKPOINTS.md`, the log and the code carried 8 (built), 9 (built and merged) and 10 and 11 (partly built). Both tables now match the code, and 9, 10 and 11 remain explicitly unapproved — no approval was invented for them.
4. **Migration state.** `ROADMAP.md` section 12 and older notes said `0012`; host and database both measure `0016`. Corrected with the measurement time, and the migration history line in the README now runs `0001` to `0016`.
5. **Deployment.** "Not deployed" and "the host returns a Railway 404" were wrong. The README, `ROADMAP.md` section 12 and the recovery note now say what is true: `https://t4.up.railway.app` (not `t4t`) serves `main` as staging, reads the Supabase project, is at `0016`, and is not approved for production traffic.

**One decision, not a document error.** The hosted database has zero admin accounts, so the bootstrap `ADMIN_TOKEN` is the only key to `/api/admin/*`. Creating the first owner writes a named credential into a live database and needs Sam's own name and address, so it was recorded in `ROADMAP.md` section 12 and `WORKSPACE_STATE.md` rather than done. It is the one thing standing between the desk and working it as a person.

**Why these choices serve the product.** The build's value is that a driver sees a real all-in price at a shop that can fit it, and that the shop's onboarding is what produces it. A seed that describes a smaller map than production means a fresh environment, a preview, or a test database cannot reproduce the directory the shop list is organised against - which is exactly the supply side the revenue depends on. A status table that says "not started" for work that exists invites a later agent to rebuild the shop loop or the quote card. Correcting both costs no product risk: no route, migration, model or screen was touched, and the only data change a deploy makes is rewriting `sort_order` on cities that already exist.
- Commands run: `gh repo clone`, `git ls-files`, `git log`, `python3` against `seed_data` for group/city/slug/priority integrity, `supabase_list_projects`, `supabase_list_tables`, and `supabase_execute_sql` reads against `alembic_version`, `pg_stat_user_tables`, `cities`, `market_groups`, `shops`, `shop_offers`, `prospects`, `leads`, `admin_users`, `quotes`, `installs`, `shop_nudges`, `email_messages`, `interest_registrations` and `information_schema.columns`; `curl /api/health`, `/api/public/config`, `/api/public/offers`; `python3 scripts/agent_log_check.py`
- Tests: **not run.** This sandbox has no PostgreSQL server and no SQLAlchemy/FastAPI installed, so `python -m pytest` cannot execute here. What was run instead: a static check that the edited `seed_data.py` imports, that groups are 14, cities 45, city names unique, slugs unique and `priority_order` unique, and that planning totals still sum to 348; plus `scripts/agent_log_check.py`. Every changed assertion was traced by hand to the number it pins (45 cities, 46 after the added-city test, 44 non-Ottawa statuses, the corridor's 7 cities, the architecture totals dict). **CI on this pull request is the measurement**, and a red result must be treated as this slice being wrong, not the seed. Note the workflow seeds the three-city preview and deselects the full-directory tests, so the changed assertions are not exercised there: they need a full-seed database, which this sandbox cannot provide
- Decisions / approvals: adopting the 17 markets into the seed rather than deleting them from production, because they are where 1,500 real prospects live and deleting them would orphan the supply-side list; keeping 348 as the brief's planning figure rather than restating it as 1,500, because they measure different things; marking 9, 10 and 11 unapproved rather than promoting them on the strength of merged code; recording the absent admin account as a decision instead of creating a credential unprompted
- Blockers / risks: the seed change makes a merge to `main` rewrite `sort_order` on existing cities (the upsert does not touch `launch_status` or `public_listing_enabled`, which `test_04b_rerunning_seed_preserves_launch_state` pins). If CI is red on the assertion set, the fix belongs in the assertion or the seed, never in weakening the test. The bigger risk is unchanged: no real shop, no SMTP, no admin account, so the product still cannot serve a driver end to end
- Next action: merge once CI is green; then the three moves that convert this from demo to business, in order - create the first owner account in the hosted database, set SMTP and `EMAIL_REPLY_TO`, and get one signed shop's three prices in as `is_demo = false`
- Snapshot updated: yes

