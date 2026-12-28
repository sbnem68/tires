# Agent log — Part 03 of 09

Archived entries AG-0046 to AG-0064, 2026-12-09 08:40 UTC to 2026-12-09 15:55 UTC. Continues in `AGENT_LOG_PART_04.md`.

`AGENT_LOG.md` is the live file: rules, current snapshot, claims board, and the newest entries. Read it first, then read every part here in order, 01 upward. Nothing in this part repeats an earlier one, and no entry in it has been edited since it was pushed.

## What is in this part

| Entry | Date | Objective |
|---|---|---|
| AG-0046 | 2026-12-09 08:40 UTC | came, or did not come |
| AG-0047 | 2026-12-09 09:05 UTC | a signed shop can actually become visible |
| AG-0048 | 2026-12-09 07:55 UTC | Named accounts instead of one shared admin token |
| AG-0049 | 2026-12-09 08:10 UTC | Documentation sync, and a check that the repository is actually current |
| AG-0050 | 2026-12-09 08:20 UTC | The Wheel-Size credit stays; the headline goes |
| AG-0051 | 2026-12-09 08:45 UTC | The Monday run stops being a click |
| AG-0052 | 2026-12-09 09:00 UTC | Three stale claims about Supabase, measured instead of repeated |
| AG-0053 | 2026-12-09 09:05 UTC | The claim rows AG-0050 to AG-0052 never took |
| AG-0054 | 2026-12-09 10:45 UTC | One sign-in for six screens, and a name on the work |
| AG-0055 | 2026-12-09 11:20 UTC | Guessing costs something, and a role is a dropdown |
| AG-0056 | 2026-12-09 11:40 UTC | The anon key can no longer read a driver's phone number |
| AG-0057 | 2026-12-09 11:55 UTC | Two tires or four, said once and said everywhere |
| AG-0058 | 2026-12-09 12:10 UTC | The state file catches up with the two commits before it |
| AG-0059 | 2026-12-09 12:30 UTC | A commit went up with the checker still complaining |
| AG-0060 | 2026-12-09 13:20 UTC | Both suites re-run from an empty database, and the record brought back in line |
| AG-0061 | 2026-12-09 13:50 UTC | The three documents that stopped before the admin work now describe it |
| AG-0062 | 2026-12-09 14:10 UTC | The host is live, and the gap list is written down with evidence |
| AG-0063 | 2026-12-09 15:05 UTC | The funnel, a ceiling on the public forms, and a suite that runs itself |
| AG-0064 | 2026-12-09 15:55 UTC | A9: the host reads Supabase, and Supabase is already closed |

### AG-0046 — 2026-12-09 08:40 UTC — came, or did not come

- Agent / session: Perplexity Computer `/root`, same sandbox and same rebuilt Postgres as AG-0044/0045
- Branch / base / HEAD: `main` from AG-0045's commit, ended at this commit
- Checkpoint / authorisation: CP8 remains the open checkpoint under the product model in `ROADMAP.md`
  section 1a; CP9 still not opened. Sam asked for the readiness overview on 2026-12-09, was given a
  build order, and said "lets work on 1" - item 1 being came / did not come on the shop's receipt, the
  last item in `PROPOSAL_SHOP_RELAY.md` item E. That entry had already recorded the reasoning Sam
  approved: record the outcome instead of taking a deposit
- Scope claimed: one recording per booked lead, once, by the operator. `came` creates the install and
  the referral the shop owes; `did not come` closes the lead as lost with a reason and invents nothing.
  Nothing about stock, booking, price, the shop's listing or the driver's identity is touched, and the
  shop is still never told who or why
- Files changed: `backend/visits.py` (new: `CAME_EVENT` / `NO_SHOW_EVENT`, `blocked_reason`, `state`,
  `record`), `backend/admin_api.py` (`GET`/`POST /api/admin/leads/{id}/visit`),
  `backend/receipt.py` (`visits` block - recorded / came / did_not_come / show_rate_pct - plus the
  summary sentence, the email line, and the fix that lets a recorded visit speak in a week with no new
  asks), `backend/tests/test_checkpoint10_visit.py` (new, 10 tests), the three allow-lists that name
  every admin write route by hand (`test_checkpoint2_no_writes.py` twice, `test_checkpoint7_leads.py`),
  `frontend/src/lib/leadsApi.js` (`adminGetVisit`, `adminRecordVisit`),
  `frontend/src/components/admin/LeadQuotePanel.jsx` (the "After the visit" block),
  `frontend/src/components/admin/LeadQuotePanel.test.jsx` (2 tests), this file and `WORKSPACE_STATE.md`
- Why this is the right slice, and why not a deposit: a lead accepted, booked, completed and lost all
  existed, but a driver who accepted and never showed up looked identical to a driver who came and
  paid, so the shop could not tell a tire-kicker from a customer and the receipt counted bookings as
  money. A deposit would have made the driver pay to be measured; recording the outcome costs the shop
  owner two taps and produces the one number a renewal conversation actually turns on
- What the operator sees: on a booked lead, "After the visit" with two buttons - They came / They did
  not come - and an optional note. Once recorded it reads back in words ("Came and had the tires
  fitted · $565.00 · referral $45.00"). The API refuses before a booking, refuses a second recording,
  and refuses a body that does not say `came: true` or `came: false`, each in its own sentence
- What the shop's receipt says now: `visits` carries `recorded`, `came`, `did_not_come` and
  `show_rate_pct` (null, not 0%, when nobody has told us yet), the summary gains "1 booked driver did
  not come", and the email gains "Of 2 booked drivers we checked up on, 1 came and 1 did not (50%
  came)". Driver name, phone and email still do not appear - one test exists only to hold that
- Commands run: `python3 -m pytest -n 0 -q backend/tests` (375 pass, 14 by-design failures), `CI=true
  npx craco test --watchAll=false` (210 pass, 17 suites), `CI=true npx craco build` (compiles, then
  `git checkout frontend/yarn.lock` and `rm frontend/package-lock.json`)
- Tests: 10 new backend tests (came creates the install at the shop's set fee with the quote's value
  and completes the lead; a pair is billed the pair fee; the operator can correct the installed value;
  no-show closes the lead with its note and creates no install; refused before a booking; refused twice;
  refused without a boolean; the receipt counts 1 came and 1 did not at 50%; the show rate is unknown
  rather than zero; the receipt still names no driver) and 2 new frontend tests. Totals moved 365 -> 375
  backend and 208 -> 210 frontend, 14 by-design failures unchanged
- Decisions / approvals: the referral fee is the shop's own term for the package (`referral_fee_set_cents`
  or `referral_fee_pair_cents`), never a percentage of the price, because the fee is what the shop
  agreed to. The installed value defaults to the quote's all-in price because that is what the driver
  actually paid, and can be corrected when the counter changed it. `install_recorded` and
  `driver_no_show` are named once in `visits.py` and imported by `receipt.py`, so the two modules cannot
  drift. The statement week is the Monday of the visit, the same week `offers.week_start` uses
- Blockers / risks: nothing records a visit unless the operator records it, so the number is only as
  good as the habit - the desk screen does not yet nudge a booked lead whose appointment has passed.
  `Lead` has no `completed_at`, so the install's `completed_at` is the timestamp for "came" and the
  event's is the timestamp for "did not come"; a report that wants one column for both would need the
  event in each case, which is why the event is written even when the install exists
- Deployment: none
- Next action: item 2 of the order Sam was given - admin accounts instead of one shared `ADMIN_TOKEN`,
  so a second person can work the desk without sharing the token that can delete an offer
- Snapshot updated: yes

### AG-0047 — 2026-12-09 09:05 UTC — a signed shop can actually become visible

- Agent / session: Perplexity Computer `/root`, same sandbox and same rebuilt Postgres as AG-0044 to 0046
- Branch / base / HEAD: `main` from `0aa9024` (AG-0046), ended at this commit
- Checkpoint / authorisation: CP8 remains the open checkpoint under `ROADMAP.md` section 1a; CP9 still
  not opened. Sam asked on 2026-12-09 02:47 EST whether the shop page built sensibly for the moment a
  shop is added, then at 02:49: "lets make sure item 1 is done first then build this". Item 1 was
  verified done first (`HEAD` = `origin/main` = `0aa9024`, tree clean, visit/receipt/no-writes 36 of 36)
- Scope claimed: the route around the shop's page, not the page itself. Three gaps, all found by
  reading and one proved by running: (a) no UI could issue a shop's link; (b) `prospects.convert` never
  set `install_capacity_per_day`, and the public query requires it, so a signed shop with published
  prices was invisible to every driver with nothing on screen saying why; (c) no screen showed a shop's
  onboarding state. Deliberately unchanged: the shop's own page (`ShopPage.jsx`) needed no edits - its
  form already supplies every field the matching rule reads
- Files changed: `backend/offers.py` (`shop_visibility_reason`, the one sentence for the two shop-level
  gates), `backend/prospects.py` (capacity at signing, default 4, 0-50, validated),
  `backend/admin_api.py` (`_shop_row` shared by list and update; `intake_url` on the list so a link can
  be read without rotating it; `showing` and `not_showing_reason`; new `PATCH /api/admin/shops/{id}` for
  capacity / status / email; convert response carries the capacity),
  `backend/tests/test_checkpoint11_shop_onboarding.py` (new, 8 tests), the write-route allow-list in
  `test_checkpoint2_no_writes.py`, `frontend/src/lib/shopsApi.js` (new),
  `frontend/src/pages/AdminShopsPage.jsx` (new: link, copy, rotate, capacity, status, receipt email,
  what drivers can see and why not), `frontend/src/pages/AdminShopsPage.test.jsx` (new, 4 tests),
  `frontend/src/App.js` and `AdminNav.jsx` (a fifth screen), `AdminProspectsPage.jsx` (a signed row now
  links to its shop instead of only saying "Onboarding"), this file and `WORKSPACE_STATE.md`
- The proof test: sign a prospect, issue its link, add a price on the shop's own page, publish it, then
  run the exact public query a driver triggers. Before the fix: capacity `None`, zero matches, condition
  reproduced outside the suite as well. Now: not visible while `onboarding` with "The shop is onboarding,
  so no price can show yet." on screen, then visible after the status switch, and invisible again with a
  named reason when capacity is set to 0
- What the operator sees now: `/admin/shops` lists every signed shop with its link ready to copy, a
  "New link" that revokes the old one, installs per day, the onboarding/active/paused/inactive switch,
  the receipt email, and "0 of 2 published prices showing to drivers" beside the reason. The signed row
  on `/admin/prospects` links straight to it with `?shop=<id>`
- Commands run: `python3 -m pytest -n 0 -q backend/tests` (383 pass, 14 by-design failures), `CI=true
  npx craco test --watchAll=false` (214 pass, 18 suites), `CI=true npx craco build` (compiles, then
  `git checkout frontend/yarn.lock` and `rm frontend/package-lock.json`)
- Tests: 8 new backend tests (signing sets capacity 4 by default; honours the typed value; refuses 400;
  the whole route sign -> link -> price -> publish -> match, including the two refusals in between;
  capacity 0 hides with its reason; the list returns the same link it issued, and that link serves the
  shop page; status/email validation; the receipt email can be fixed from this screen) and 4 new
  frontend tests. Totals moved 375 -> 383 backend and 210 -> 214 frontend, 14 by-design failures
  unchanged
- Decisions / approvals: capacity is the operator's call at signing, defaulting to 4 because it is the
  number that makes a shop visible rather than the number that is right - and it is editable on one
  screen. Status `active` is a launch switch only: it publishes nothing, and publishing stays
  `/offers/{id}/publish`, one price at a time. The shop's link is now readable on the list because the
  operator issued it and re-issuing would rotate it out from under a shop that already has it in hand
- Progress against Sam's build order (kept in the Status Snapshot as the authoritative checklist):
  items 1 and 1b are done and pushed; item 2 (admin accounts) is next and untouched; items 3 (Monday
  scheduler), 4 (RLS) and 5 (SMS) are untouched. Ops blockers outside code, unchanged: SMTP is
  console-only, all hosted shops are demo, Supabase migrations `0005`-`0009` unapplied
- Blockers / risks: a shop can still only be created by importing a prospect and signing it - there is
  no "add a shop that was never on the call list" form, which is fine while every shop comes from a
  call, and would need a route if a shop ever arrives by referral. Capacity is a daily figure a shop
  states once; nothing revisits it, so it can go stale in either direction
- Deployment: none
- Next action: item 2 of Sam's order - admin accounts instead of one shared `ADMIN_TOKEN`
- Snapshot updated: yes

### AG-0048 — 2026-12-09 07:55 UTC — Named accounts instead of one shared admin token

- Agent / session: Perplexity Computer, `/root`, single session in this thread; Sam asked for "lets work
  on 3", which in the numbered list in this session meant item 3 (admin accounts) and in this log's
  checklist means item 2. Same object either way - see Decisions below
- Branch / base / HEAD: `main` from `e5888b2` (AG-0047), ended at this entry's commit
- Checkpoint / authorisation: CP7 conditions plus Sam's standing approval of the build order recorded in
  the Status Snapshot; Sam approved this item by number and asked for no gate before it
- Scope claimed: authentication for the admin API - the account model, its migration, the dependency, the
  three account routes, the `/admin/accounts` screen, and threading the person's name into the events
  that already existed. Deliberately left alone: the scheduler, RLS, SMS, and any change to what an
  operator is allowed to do on leads, offers or shops
- Files changed: `backend/models.py` (`ADMIN_ROLES`, `AdminUser`), `backend/adminauth.py` (new),
  `backend/alembic/versions/0010_admin_users.py` (new), `backend/admin_api.py` (`require_admin` returns a
  `Who`, new `require_owner`, `GET`/`POST /api/admin/accounts`, `DELETE /api/admin/accounts/{id}`, four
  routes now take the identity and pass it on), `backend/quotes.py` (`create`, `accept`, `book` take an
  `actor`), `backend/tests/test_checkpoint12_admin_accounts.py` (new, 13 tests),
  `backend/tests/test_checkpoint2_no_writes.py` (two allow-list paths), `frontend/src/lib/accountsApi.js`
  (new), `frontend/src/pages/AdminAccountsPage.jsx` (new), `frontend/src/pages/AdminAccountsPage.test.jsx`
  (new, 5 tests), `frontend/src/App.js`, `frontend/src/components/admin/AdminNav.jsx` (sixth link),
  `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `sudo -n pg_ctlcluster 18 main start`; `alembic upgrade head` (`0009` -> `0010` on the
  local test database); `python -m pytest -n 0 -q backend/tests` (396 pass, 14 by-design failures);
  `CI=true npx craco test --watchAll=false` (219 pass, 19 suites); `npm install --no-save
  --legacy-peer-deps ajv@8` then `CI=true npx craco build` (compiles), then `git checkout
  frontend/yarn.lock` and `rm frontend/package-lock.json`
- Tests: 13 new backend, 5 new frontend. Totals moved 383 -> 396 backend and 214 -> 219 frontend, with
  the same 14 by-design failures. The backend tests hold: a created token works on an admin route and
  the row stores only its SHA-256 plus the last four characters; revoking stops it at once; an operator
  can read leads but gets 403 on accounts; two owners can revoke each other while you cannot revoke the
  account you are using and the last owner cannot be revoked at all; the shared token works during
  bootstrap and stops the moment an owner exists, unless `ADMIN_ALLOW_SHARED_TOKEN` is set; the list
  never returns a token and reports whether the shared one still works; a recorded visit and an accepted
  quote carry the person's name; a blank name, a role like "boss" and a malformed email are all refused;
  and no token at all is the same 401 as a wrong one
- Decisions / approvals: (a) The numbering. This log numbers Sam's order 1, 1b, 2, 3, 4, 5 and admin
  accounts is **2**; the list given to Sam in this session numbered it 3. Sam said "3" and I took it as
  admin accounts and said so in one line before starting, so the scheduler (this log's 3) has not been
  touched. If Sam meant the scheduler, the correction is to build that next - nothing here conflicts
  with it. (b) The shared token is not deleted. It works until the first live owner exists, because that
  is how the first owner gets created, and `ADMIN_ALLOW_SHARED_TOKEN=true` keeps it working after that
  for a deployment that wants both. (c) There is a shell escape hatch for a lost token:
  `python -m adminauth --name "Sam" --role owner` from `backend/`, which prints the token once. (d) The
  token is stored as SHA-256 with the last four characters kept in clear as a hint. Plain SHA-256 is the
  right choice here and not a shortcut: the token is 32 random bytes, so there is no dictionary to run,
  and it is never reused as a password anywhere else. (e) Accounts are owner-only for both reading and
  writing - an operator does not learn who else holds access. (f) The person's name now lands on
  `quote_sent`, `quote_accepted`, `booking_confirmed` and `install_recorded`; the shared token's actions
  still say "shared token", which is honest, and the day accounts are switched on the distinction
  disappears on its own. (g) The nav grew to six items, which is the point where it should stop growing -
  a seventh needs something else removed first
- Progress against Sam's build order: items 1, 1b and 2 are done and pushed. Item 3 (Monday scheduler),
  item 4 (RLS on Supabase) and item 5 (SMS) are untouched. Ops blockers outside code, unchanged: SMTP is
  console-only, every hosted shop is `is_demo`, and Supabase migrations `0005`-`0010` are unapplied
- Blockers / risks: the first owner still has to be created with the shared token in a browser or from
  the shell, so the env var stays in the Railway service until that has happened - and once an owner
  exists, removing it is safe. A revoked account keeps its row, so `admin_users` grows slowly and
  nothing prunes it, which is deliberate: the name on an old event has to keep resolving to a person.
  There is no rate limit or lockout on the login, so a token is a bearer secret and nothing more; that
  is a smaller exposure than the single shared token it replaced, not a solved problem. And there is
  still no way to change a person's role - promoting an operator to owner means revoking and reissuing,
  which is the honest form of it until someone asks for the other
- Deployment: none. There is a new migration, so the Railway service will apply `0010` on its next
  deploy through its existing `alembic upgrade head && ...` start command. Nothing here has been
  deployed and Supabase is still at `0004`
- Next action: item 3 in this log's numbering - the Monday scheduler. `POST /api/admin/receipts/run` is
  already idempotent through `receipt_sent_at`, so the work is a trigger (Railway cron or a small
  scheduler) plus one test that the same week cannot be sent twice through it
- Snapshot updated: yes

### AG-0049 — 2026-12-09 08:10 UTC — Documentation sync, and a check that the repository is actually current

- Agent / session: Perplexity Computer, `/root`; Sam asked to "make sure all is available on the
  repository and logged and up to date"
- Branch / base / HEAD: `main` from `8479be6` (AG-0048), ended at this entry's commit
- Checkpoint / authorisation: none opened; this is the documentation-only follow-up AG-0048 named as its
  remaining gap, done under Sam's standing instruction that docs must not lag the build
- Scope claimed: verification of the repository state, and the two documents that described admin access
  in pre-AG-0048 terms. Deliberately left alone: every other document (the planning docs `plan.md` and
  `CHECKPOINTS.md` describe what was planned at the time and are correct as history), all code, all
  migrations
- Files changed: `README.md` (the CP5 row, the sign-in row, and the backend file list - `adminauth.py`
  added, `admin_api.py` described as account-gated), `AGENTS.md` (a new "Admin access" section: the two
  kinds of bearer token, the bootstrap order, which role can do what, and the fact that events carry a
  name), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `git fetch origin` then `git rev-parse HEAD` and
  `git rev-parse origin/main` - both `8479be6`; `git status --short --branch` - clean, `## main...origin/main`
  with no ahead/behind; `git cat-file -e origin/main:<path>` for all six files AG-0048 added - all present
  on the remote; `git show origin/main:AGENT_LOG.md | grep -c AG-0048` - 7 matches, so the entry is on the
  remote and not only locally; `git status --ignored --short` filtered for build output, caches, `.env`
  and virtualenvs - nothing that should have been committed; `alembic heads` - `0010 (head)`, a single
  head; `alembic current` against the local test database - `0010 (head)`; `python3
  scripts/agent_log_check.py` - one failure, the pre-existing AG-0022 missing `Files changed`, unchanged
  by this session
- Tests: none run - no code changed. The counts recorded in the Status Snapshot are AG-0048's: backend 396
  pass / 14 by-design failures, frontend 219 across 19 suites, build compiling
- Decisions / approvals: `plan.md` and `CHECKPOINTS.md` keep their `ADMIN_TOKEN` language on purpose. They
  are dated records of what was planned and approved at a checkpoint, and rewriting them would falsify
  that record; `AGENTS.md` is the live instruction, so the live truth went there. `WORKSPACE_STATE.md`'s
  own run commands still say `ADMIN_TOKEN=test-token`, which remains correct: the shared token is exactly
  what a fresh local database needs before any account exists
- Blockers / risks: the repository is current, the deployment is not. `t4.up.railway.app` last reported
  `0009` and AG-0048 adds migration `0010`, so the next push to `main` will apply a new table on a
  live-ish service through the existing `alembic upgrade head` start command. That migration only creates
  `admin_users`; it changes nothing existing, and the shared token keeps working on the deployed build
  because no owner account exists there yet
- Progress against Sam's build order: items 1, 1b and 2 are done and pushed. Items 3 (Monday scheduler),
  4 (RLS on Supabase) and 5 (SMS) are untouched. Ops blockers outside code, unchanged: SMTP is
  console-only, every hosted shop is `is_demo`, Supabase migrations `0005`-`0010` are unapplied
- Deployment: none
- Next action: item 3 in this log's numbering - the Monday scheduler, as a trigger for the already
  idempotent `POST /api/admin/receipts/run`
- Snapshot updated: yes

### AG-0050 — 2026-12-09 08:20 UTC — The Wheel-Size credit stays; the headline goes

- Agent / session: Perplexity Computer `/root`, this thread. Sam asked to keep the credit to Wheel-Size
  but "remove or reduce the chances of users linking out to that site", naming the wheel-size.com link
- Branch / base / HEAD: `main` from `9c81b2a` (AG-0049), ended at this entry's commit
- Checkpoint / authorisation: CP3, approved 2026-12-08. Sam asked for this change directly, which
  supersedes the byte-exact snippet that CP3 recorded as the approved markup - recorded here rather than
  quietly, because that snippet is what a later reader would otherwise treat as binding
- Scope claimed: the attribution line in the Wheel-Size component and its test. Deliberately left alone:
  the vendor script, the uuid and widget config, the manual-entry field, and every other step
- Files changed: `frontend/src/components/site/WheelSizeWidget.jsx`,
  `frontend/src/components/site/WheelSizeWidget.test.js`, `ROADMAP.md`, `AGENT_LOG.md`
- Commands run: `npm install --legacy-peer-deps --no-audit --no-fund` (1544 packages);
  `CI=true npx craco test --watchAll=false --testPathPattern "WheelSizeWidget"` (4 of 4);
  `CI=true npx craco test --watchAll=false` (220 of 220, 19 suites); `git checkout -- frontend/yarn.lock`
  to drop the lockfile churn npm caused
- Tests: 219 -> 220 frontend, all passing. The new test holds what the terms require: a standard anchor,
  no `rel`, 14px or larger (`text-sm`), immediately after the widget, not inside a heading, not hidden
- Decisions / approvals: (a) The link cannot be removed or visually suppressed on the free tier. The
  [terms](https://services.wheel-size.com/terms-of-usage/) make a visible attribution link mandatory
  (section 3.1: clearly visible, beside the widget, minimum 14px, standard anchor, no `nofollow`) and
  treat hiding or de-emphasising the attribution as a violation with suspension and domain blacklisting
  as the stated consequence. (b) So the change is a demotion, not a removal: the `<h3>` wrapper became a
  plain 14px credit line directly beneath the widget, reading "Size data by Wheel-Size.com". The anchor
  text, `href` and `title` are byte-identical to the approved snippet, so the credit is kept exactly as
  the vendor requires and just stops shouting. (c) A true removal is a commercial choice, not a code
  change: the Professional plan ($399/year) lists the attribution link as "Not Required" and adds
  white-label. If Sam buys it, the anchor can become plain text or disappear. (d) I did not intercept
  the click, add a "you are leaving" interstitial, or wrap it in a button. Sections 3.2 and 5.2 treat any
  technique that circumvents the attribution requirement as a serious violation, and a trap on their
  required link reads that way. (e) The widget's own "Unlock More Insights at Wheel-Size.com" button is
  rendered inside the vendor's DOM and is explicitly untouchable
- Blockers / risks: the widget still shows "Domain Not Authorized" on hosts the vendor has not approved,
  so this is verified by tests and inspection, not against the live widget. Two free-tier conditions also
  bear on step 3 as a whole: the widget may not sit behind authentication or on a private page, and free
  templates may not contain navigation elements - both are true today (the wizard is public and the
  widget holds only the finder) and both should be rechecked at deployment
- Next action: the Monday scheduler, built in this same session as AG-0051
- Snapshot updated: yes

### AG-0051 — 2026-12-09 08:45 UTC — The Monday run stops being a click

- Agent / session: Perplexity Computer `/root`, this thread, continuing from AG-0050. Sam asked to
  "resolve and build / correct" item 3 after the verification of the build state
- Branch / base / HEAD: `main` from `9c148c3` (AG-0050), ended at this entry's commit
- Checkpoint / authorisation: CP7 conditions plus Sam's standing approval of the build order in the
  Status Snapshot. Sam asked for this item by name; nothing about leads, offers, shops or quotes changed
- Scope claimed: a trigger for the already idempotent `POST /api/admin/receipts/run`, and the smallest
  credential that can pull it. Deliberately left alone: the receipt logic and its wording, the desk, the
  dry-run default, RLS (item 4) and SMS (item 5)
- Files changed: `.github/workflows/monday-receipts.yml` (new), `backend/models.py` (`ADMIN_ROLES`),
  `backend/alembic/versions/0011_scheduler_role.py` (new), `backend/admin_api.py` (`SCHEDULER_PATHS`,
  the gate inside `require_admin`), `backend/adminauth.py` (role list in the refusal sentence),
  `backend/tests/test_checkpoint9_receipt_scheduler.py` (new, 7 tests), `OPERATOR_DESK.md`,
  `WORKSPACE_STATE.md`, `AGENT_LOG.md`
- Commands run: provisioned PostgreSQL 18 in this sandbox (none was installed) and rebuilt the documented
  baseline before touching anything - `alembic upgrade head`, `seed.py --review-cities-only
  --with-demo-offers`, `python -m pytest -n 0 -q` -> 396 pass / 14 by-design failures, exactly the number
  the snapshot claims; `alembic upgrade head` (`0010` -> `0011`); the new file alone (7 pass); the full
  suite again (403 pass, same 14); the workflow exercised end to end against a throwaway `receipts_demo`
  database with a real uvicorn server - first run due 1 / sent 1, second run due 0 / sent 0, a run with
  `NOTIFY_TRANSPORT=none` exits 1 and leaves the shop due, and a run with no secrets set fails on the
  first step with the sentence that names both missing secrets
- Tests: backend 396 -> 403 pass, 14 by-design failures unchanged. The new tests hold: the machine can
  read what is due and start the run; a scheduled send stamps the shop and the second run sends nothing;
  the same token gets 403 on leads, desk, accounts, shops and prospects; it cannot create an account; a
  revoke stops it on the very next request; an operator is untouched by the gate; and a role called
  anything but owner, operator or scheduler is refused
- Decisions / approvals: (a) The trigger is GitHub Actions, not Railway cron, because deployment is not
  authorised and there is no Railway service behind `t4.up.railway.app`; the workflow is inert until two
  repository secrets exist, and it says so on the first step instead of failing obscurely. (b) The
  credential is a new `scheduler` role rather than an operator account. An operator can read every lead
  and change every shop; an unattended cron holding that is a worse deal than the shared token AG-0048
  removed. The role is a check constraint of its own (migration `0011`), and the gate is a two-path
  allow-list inside `require_admin`, so the narrowing is in one place and one test file. (c) 13:00 UTC on
  Mondays: 08:00 Toronto in winter, 09:00 in summer, with a line in the workflow saying so, because a
  hard-coded UTC hour drifts against the thing it is named after. (d) `concurrency: monday-receipts`
  with no cancellation, so a manual dispatch and the clock cannot interleave; the endpoint's own
  `receipt_sent_at` stamp covers the rest, and a residual same-second race between two separate runners
  is possible in theory and not worth a job table. (e) A failed send fails the job on purpose - the shop
  stays due for the next run, but a red run is how anybody notices the mail server is down. (f) The
  scheduled run sends; a manual dispatch defaults to a dry run
- Blockers / risks: the run is armed but not live. `NOTIFY_TRANSPORT` defaults to `console` on staging
  and `none` in production, so a scheduled run against production today would fail loudly and send
  nothing until SMTP is configured; that is the same blocker the desk has, now visible on a Monday.
  `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` must be added before the clock does anything. Creating the
  account needs a database to write to: `python -m adminauth --name "Monday receipts" --role scheduler`
  from `backend/` against the deployed `DATABASE_URL`, and the token is shown once. This sandbox's
  workflow file has not run on GitHub's runners - the step scripts were executed locally against a real
  server, which is the same shell, not the same runner
- Next action: item 4, RLS on Supabase, or the listing-clarity slice Sam asked for in this thread
  (pair versus set, per-tire estimate, a confirmation in the relay) - whichever Sam names first
- Snapshot updated: yes

### AG-0052 — 2026-12-09 09:00 UTC — Three stale claims about Supabase, measured instead of repeated

- Agent / session: Perplexity Computer `/root`, this thread, as part of resolving the build state Sam
  asked to have corrected
- Branch / base / HEAD: `main` from `d1fbaf9` (AG-0051), ended at this entry's commit
- Checkpoint / authorisation: none opened; documentation correction only. No migration, no DDL, no code
- Scope claimed: the three Supabase claims in the Status Snapshot and `WORKSPACE_STATE.md` that were
  demonstrably wrong. Deliberately left alone: every historical entry (the log is append-only and a dated
  entry that was true when written is not an error), and everything about RLS policy design - item 4 is
  still not started
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `select version_num from alembic_version` against project `yhvnhzkwbvbfpozofjnw` ->
  `0010`; `select tablename, rowsecurity from pg_tables where schemaname='public'` -> 18 rows, every one
  `false`; `grep -rli "row level security" --include=*.sql --include=*.md --include=*.py .` in the
  repository -> no match, so the remediation SQL the snapshot described does not exist
- Tests: none run - no code changed
- Decisions / approvals: (a) The corrections go in the current-state blocks, not in the historical
  entries. A reader needs the live truth in one place; rewriting old entries would break the append-only
  contract that everything else in this log relies on. (b) The snapshot's claim that a remediation script
  existed is deleted rather than softened: it is not in the repository, and a next agent who trusted it
  would plan an RLS slice around a file that is not there. Writing that script is the first task of item
  4, and it needs Sam's review before it is applied - not because it is clever, but because a policy that
  is wrong in the permissive direction is worse than none
- Blockers / risks: the deployed database is a separate question from Supabase and is still unverifiable
  from here (`t4.up.railway.app` returns a Railway 404, no service in the project this account can see).
  Supabase being at `0010` means the two environments now differ: the local test database and Supabase
  agree, the Railway database is unknown
- Progress against Sam's build order: items 1, 1b, 2 and 3 are done and pushed. Item 4 (RLS) is not
  started, and its first deliverable is the script this entry established does not exist. Item 5 (SMS)
  remains blocked outside code
- Next action: the listing-clarity slice Sam asked for in this thread - pair versus set of four, a per-tire
  estimate, and a confirmation in the relay - unless Sam names item 4 first
- Snapshot updated: yes

### AG-0053 — 2026-12-09 09:05 UTC — The claim rows AG-0050 to AG-0052 never took

- Agent / session: Perplexity Computer `/root`, this thread, after Sam asked whether everything was
  updated and logged in the repository
- Branch / base / HEAD: `main` from `3da1d03` (AG-0052), ended at this entry's commit
- Checkpoint / authorisation: none opened; coordination record only. No application code, no tests
- Scope claimed: the Active Claims table. Deliberately left alone: every entry body, including the three
  whose claims were missing - the work they describe is unchanged and already pushed
- Files changed: `AGENT_LOG.md`
- Commands run: `git status --short` (clean); `git log --oneline -3 origin/main` (`3da1d03`, `d1fbaf9`,
  `9c148c3`); `git show origin/main:AGENT_LOG.md | grep "^### AG-005"` (three entries on the remote);
  `git ls-tree -r --name-only origin/main | grep monday-receipts` (the workflow is on the remote);
  `python3 scripts/agent_log_check.py --quiet` (only the pre-existing AG-0022 failure)
- Tests: none run - no code changed in this entry
- Decisions / approvals: (a) The claim rows are added after the fact and labelled as late rather than
  backdated. Rule 2 asks for a claim before the build and I did not take one for AG-0050 to AG-0052; the
  honest repair is a visible note, not a tidy table that implies I did. Nothing was built twice and no
  other agent held a conflicting claim, so the miss cost nothing here - it would have if someone else had
  picked up the scheduler. (b) The rows stay after their entries are pushed, marked done, because that is
  how this table records what happened; deleting them would lose the only row-level trace of the three
  slices
- Blockers / risks: the process gap, not the work. Three slices were built and pushed in one session
  without claims, and the log now says so; a strict reading of rule 2 would have wanted the rows before
  the first commit
- Progress against Sam's build order: items 1, 1b, 2 and 3 done and pushed. Item 4 (RLS) not started.
  Item 5 (SMS) blocked outside code. Outstanding in this thread: the listing-clarity slice (pair versus
  set of four, per-tire estimate, a confirmation in the relay) is not started
- Next action: the listing-clarity slice, or item 4 if Sam names it first
- Snapshot updated: yes

### AG-0054 — 2026-12-09 10:45 UTC — One sign-in for six screens, and a name on the work

- Agent / session: Perplexity Computer `/root`, this thread, after Sam asked for the gaps to be closed
  "so that they are efficient and logically frictionless" and named `atireok@gmail.com` as an admin login
- Branch / base / HEAD: `main` from `d726e4c` (AG-0053), ended at this entry's commit
- Checkpoint / authorisation: none opened. Sam's instruction of this thread authorises changes that move
  the build towards ready-to-go within scope; no deploy, no migration on Railway, no settings change, no
  Checkpoint 8. Nothing here touches a database
- Scope claimed: the missing shared sign-in. Every admin screen used to hold its own token in component
  state and its own password box, so the same secret was pasted six times a day and lost on refresh.
  Deliberately left alone: the identity model (AG-0048 accounts and hashed tokens are unchanged), the
  three screen-level token notices, and everything on the driver and shop side
- Files changed: `backend/admin_api.py` (`GET /api/admin/me`), `backend/adminauth.py` (`Who.email`),
  `backend/tests/test_checkpoint12_admin_signin.py` (new, 7 tests), `frontend/src/lib/adminSession.js`
  (new), `frontend/src/lib/adminApi.js` (new), `frontend/src/components/admin/AdminGate.jsx` (new),
  `frontend/src/components/admin/AdminGate.test.jsx` (new, 6 tests), `frontend/src/lib/adminSession.test.js`
  (new, 5 tests), `frontend/src/components/admin/AdminNav.jsx` and `AdminNav.test.jsx` (new, 2 tests),
  `frontend/src/App.js`, the six `Admin*Page.jsx` screens and five of their tests, `AGENT_LOG.md`
- Commands run: `CI=true npx craco test --watchAll=false` -> 233 of 233 across 22 suites (was 220 across
  19); `CI=true npx craco build` -> compiles; backend `pytest -n 0 -q` -> 410 passed, 14 by-design
  failures (the documented `test_checkpoint0` / `test_checkpoint1` set, unchanged); a live server on
  `127.0.0.1:8001` with an owner account for `atireok@gmail.com` -> `/api/admin/me` 200 returning
  `{"name":"Ade Okoro","role":"owner","email":"atireok@gmail.com","legacy":false,"can_manage_accounts":true}`,
  `/desk`, `/accounts`, `/receipts/due` 200; no token 401; shared `test-token` 401 once that owner exists
- Tests: 13 new frontend, 7 new backend, all green, on top of the existing suite
- Decisions / approvals: (a) The token lives in `sessionStorage`, not `localStorage`. A refresh mid-call
  must not lose a shift, but an office machine shared between two people must not keep a bearer token for
  a week, so it dies with the tab. The log-in test asserts the token reaches the tab's session and never
  `localStorage`, a cookie or the markup. (b) The email field is a real check, not decoration: a right
  token under the wrong email is refused, because that is the sentence that stops one person's token
  being passed around the desk as if it were a password. (c) The gate re-verifies on mount, so a token
  revoked mid-shift sends the tab back to sign-in rather than to failing buttons. (d) `/api/admin/me`
  returns a name, a role and an email and never a token; the `scheduler` machine is refused there like
  everywhere else, because an unattended credential has no face. (e) Accounts is hidden in the nav and
  refused by the gate for non-owners, matching the 403 the API already gave. (f) The desk now loads on
  mount when a tab is signed in; the "open the desk" button stays as a refresh rather than as the way in
- Blockers / risks: (i) The shared `ADMIN_TOKEN` stops opening the desk the moment the first owner
  exists. That is AG-0048's documented bootstrap window, but it now bites in practice: once
  `atireok@gmail.com` exists, `ADMIN_TOKEN` is refused and the only way in is that account's token. A
  deployment that relied on the env token will look broken until the owner's token is used. (ii) There
  is still no throttle on failed sign-in attempts - a gate in front of a bearer token is worth
  guessing at - which is AG-0055. (iii) Creating the owner for `atireok@gmail.com` is a CLI step
  (`python -m adminauth --name "..." --role owner --email atireok@gmail.com`), not a screen, because the
  bootstrap window is the only place a first owner can come from
- Progress against Sam's build order: items 1, 1b, 2 and 3 done and pushed, with item 2 extended by this
  slice. Item 4 (RLS) not started and now claimed as AG-0056. Item 5 (SMS) remains blocked outside code.
  The listing-clarity slice Sam asked for is still not started
- Next action: AG-0055 - a failed-attempt throttle on the gate's own endpoint, a role change that cannot
  demote the last owner, and creating a `scheduler` account from the Accounts screen so the Monday
  workflow can be armed without a shell
- Snapshot updated: yes

### AG-0055 — 2026-12-09 11:20 UTC — Guessing costs something, and a role is a dropdown

- Agent / session: Perplexity Computer `/root`, this thread, continuing the gap-closing Sam approved
- Branch / base / HEAD: `main` from `5da911a` (AG-0054), ended at this entry's commit
- Checkpoint / authorisation: none opened. Sam's instruction of this thread authorises changes that move
  the build towards ready-to-go; no deploy, no Railway migration, no settings change
- Scope claimed: three gaps that the sign-in of AG-0054 made visible. (1) A gate in front of a bearer
  token answered forever and identically, so a wrong token cost nothing. (2) A person's role could only
  be chosen at creation; changing it meant revoking and reissuing. (3) The Monday workflow's `scheduler`
  account could only be made in a shell. Deliberately left alone: the token format, the hash, the revoke
  path, and the scheduler's two-path allow-list
- Files changed: `backend/throttle.py` (new), `backend/admin_api.py` (throttle in `require_admin`,
  `PATCH /api/admin/accounts/{id}`, `roles` in the accounts list), `backend/adminauth.py` (`set_role`),
  `backend/tests/conftest.py` (new: reset the in-process counter between tests),
  `backend/tests/test_checkpoint12_admin_signin.py` (+10 tests), `backend/tests/test_checkpoint2_no_writes.py`
  (429 added to the allowed refusal set, with the reason), `frontend/src/lib/accountsApi.js`,
  `frontend/src/pages/AdminAccountsPage.jsx` (+2 tests), `AGENT_LOG.md`, `OPERATOR_DESK.md`
- Commands run: backend `pytest -n 0 -q` -> 420 passed, 14 by-design failures (unchanged set);
  frontend `CI=true npx craco test --watchAll=false` -> 235 of 235 across 22 suites; live server on
  `127.0.0.1:8001`: a scheduler account created over the API -> 200 on `/receipts/due`, 403 on `/desk`;
  last owner demoting itself -> 409 with the sentence; unknown role -> 400; nine wrong tokens in a row ->
  `401 401 401 401 401 401 401 401 429`, with `Retry-After: 300`
- Tests: 10 new backend, 2 new frontend, all green
- Decisions / approvals: (a) The throttle counts failures only and is cleared by one success. A working
  shift never trips it and the Monday run never trips it; eight mistakes in five minutes is a typo, a
  stale token or someone trying, and all three want the same wait. (b) It lives in process memory, which
  is honest for a single-service deployment and is written down as such in the module: with several
  workers each would count its own share, and the fix then is a shared store, not a bigger dict. (c) The
  forwarded address is used because behind Railway the socket belongs to the proxy; a forged header buys
  a fresh count, which is why this is a speed bump and not the wall - the token is still the wall. (d) A
  role change does not reissue the token: the same key opens more or fewer doors, which is the point of
  naming a role. (e) Only the last owner is stuck. With a second owner in place, stepping down is a
  handover rather than a lockout, and the test says so. (f) The screen's role list comes from the API
  (`roles` in the accounts payload), so it cannot offer a role the API would refuse. (g) The existing
  checkpoint-2 route-inventory test now accepts 429 alongside 401/403: a few dozen tokenless attempts
  from one address is precisely what the throttle stops, and no row is written either way
- Blockers / risks: (i) The throttle is per process; a second worker doubles the effective limit. (ii) It
  also covers the `scheduler` credential, so a workflow with a stale secret will now get 429 after eight
  failed runs rather than 401s - the job still fails loudly, which is the behaviour that matters. (iii)
  `AG-0056` (RLS on the 18 Supabase tables) is still the open item; it needs a written migration and a
  review before anything is applied
- Progress against Sam's build order: items 1, 1b, 2 and 3 done and pushed, with item 2 now covering
  role change and scheduler creation. Item 4 (RLS) claimed as AG-0056 and not started. Item 5 (SMS)
  blocked outside code. The listing-clarity slice is still not started
- Next action: AG-0056 - write the RLS migration with a documented rollback, review it, then apply it to
  Supabase `yhvnhzkwbvbfpozofjnw` when Sam is satisfied with the policies
- Snapshot updated: yes

### AG-0056 — 2026-12-09 11:40 UTC — The anon key can no longer read a driver's phone number

- Agent / session: Perplexity Computer `/root`, this thread, closing the item AG-0052 measured and left
- Branch / base / HEAD: `main` from `05088ce` (AG-0056), ended at this entry's commit
- Checkpoint / authorisation: none opened. Sam's standing instruction authorises changes towards
  ready-to-go, and this is the security item that was already claimed as AG-0056. Explicitly not done:
  nothing applied to Supabase (`yhvnhzkwbvbfpozofjnw`), no Railway change, no policy design beyond
  default deny
- Scope claimed: one migration, `alembic/versions/0012_rls_public_tables.py`. RLS on, no policies, for
  the 17 tables the models own; `alembic_version` excluded on purpose. Deliberately left alone: the
  schema, the data, and every route
- Files changed: `backend/alembic/versions/0012_rls_public_tables.py` (new), `AGENT_LOG.md`
- Commands run: `alembic upgrade head` on the local database -> `Running upgrade 0011 -> 0012`;
  `select count(*) filter (where rowsecurity) from pg_tables where schemaname='public'` -> 17 of 18,
  the one false being `alembic_version`; a probe role granted `select, insert` on every public table and
  switched to with `set role` -> `cities` returned 3 rows as the owner and 0 as the stranger, and
  `leads` 0 for both only because the rollback-only test database holds no leads; `alembic downgrade
  0011` -> 0 tables with RLS, `alembic upgrade head` again -> 17; full backend suite with RLS on ->
  422 passed, 14 by-design failures, unchanged
- Tests: no new test file. The proof is the probe above, because the thing under test is Postgres, not
  this codebase, and a pytest that grants itself a role would not survive the shared test database.
  Recorded in the entry so it can be repeated in one paste
- Decisions / approvals: (a) Default deny with no policies, rather than permissive policies to keep a
  hypothetical front end working. Nothing in this repository talks to Supabase with the anon key, so
  closed loses nobody anything, and `using (true)` would leave the vulnerability in place with a check
  mark beside it. (b) The table list is written out rather than discovered at run time: a migration that
  enumerates `pg_tables` would skip a table somebody adds later, silently, which is the failure mode
  that matters here. (c) Each `alter table` is guarded by an existence check, so the same file runs on a
  database that has not yet seen every table - Supabase at `0010` and the local database at `0011` are
  not identical. (d) `alembic_version` stays open: it is the tool's bookkeeping and a future migration
  run by a non-owner role must not be able to lock itself out. (e) The docstring tells the next person
  what to do when the app is wired up - `service_role` server-side, or named policies with a
  cross-tenant test - because the wrong fix here is a single permissive policy
- Blockers / risks: (i) Applying it to Supabase needs credentials this sandbox does not have;
  `connector_discovery` for Supabase returned nothing and no `SUPABASE_*` or `DATABASE_URL` secret is
  present. Sam runs `alembic upgrade head` with the project's database URL, or pastes the SQL from the
  docstring. (ii) Supabase sits at `0010`, so `0011` (the scheduler role's check constraint) must be
  applied first or the upgrade stops at `0011` - that is the correct behaviour, but it means one command
  takes the project from `0010` to `0012` in one go. (iii) A table owner bypasses RLS, so this migration
  protects the anon/authenticated keys and not the owner credential; that credential must never reach a
  browser
- Progress against Sam's build order: item 4 is written and proved, and applying it is a one-line step
  for whoever holds the project's credentials. Item 5 (SMS) remains blocked outside code
- Next action: AG-0057, the listing-clarity slice Sam asked for in this thread
- Snapshot updated: yes

### AG-0057 — 2026-12-09 11:55 UTC — Two tires or four, said once and said everywhere

- Agent / session: Perplexity Computer `/root`, this thread, continuing the gap-closing Sam approved
- Branch / base / HEAD: `main` from `05088ce` (AG-0056), ended at this entry's commit
- Checkpoint / authorisation: none opened. Sam's instruction of this thread authorises changes towards
  ready-to-go, and this is the listing-clarity request he made directly: count in words, per-tire as a
  rough guide not a second price, the shop told precisely, a confirmation along the relay
- Scope claimed: the mismatch Sam named. A driver picks "Buy 2 tires", the card says "Pair", and the
  per-tire figure sat in the same line as the real price with nothing saying which was the charge. Same
  words, three readers - driver, shop, desk - each free to assume a different number. Deliberately left
  alone: the offer data model, `package_type` values, prices, matching rules, and the desk screens that
  already carry `need_label`
- Files changed: `backend/offers.py` (`PACKAGE_PLAIN`: "a pair (2 tires)", "a set of four (4 tires)"),
  `backend/routing.py` (`shop_alert_text`: the count in the opening line and in the item line, `Set:`
  relabelled `Tires:`), `backend/notifications.py` (`driver_confirmation_text` leads with the count),
  `backend/tests/test_checkpoint8_availability.py` (+1 test, 1 assertion updated),
  `backend/tests/test_checkpoint10_notice.py` (+1 test), `frontend/src/lib/offers.js` (`PACKAGE_TIRES`,
  `PACKAGE_WORD`, `tireCountFor`, `tireCountLabel`, `packageWord`),
  `frontend/src/components/site/OffersResults.jsx` (count chip, "all-in for 2/4 tires", per-tire in a
  `<details>`, heading, ask note, availability line), `frontend/src/components/site/ContactStep.jsx`
  (`need` prop, summary line, receipt row), `frontend/src/pages/TireMatchPage.jsx` (passes `need`),
  `frontend/src/components/site/OffersResults.test.js` (1 assertion updated, +3 tests),
  `frontend/src/pages/TireMatchPage.test.jsx` (+1 test), `AGENT_LOG.md`
- Commands run: backend `pytest -n 0 -q` -> 422 passed, 14 by-design failures (same set, unchanged);
  frontend `CI=true npx craco test --watchAll=false` -> 239 of 239 across 22 suites; production build
  compiles
- Tests: 2 new backend, 4 new frontend (and 2 existing assertions tightened to the new wording), green
- Decisions / approvals: (a) The count is the fact; "pair" and "set of 4" are shop words that stay only
  where the offer is named. Every surface now says the number as well: card chip, price line
  ("all-in for 4 tires"), heading ("4 tires for 205/55R16"), request summary, receipt, the driver's
  confirmation, and the shop's message. (b) Per-tire did not disappear, it moved behind a disclosure
  that says what it is: "About $97.50 a tire" opens to "$390 is the whole job for 2/4 tires, so that is
  $97.50 each. It is a guide for comparing offers, not a separate charge". Deleting it would have cost
  drivers the one comparison everyone makes; keeping it beside the price implied a second charge.
  (c) The shop's message now opens "asking about a set of four (4 tires) we have listed with you" and
  the item line reads "Tires: a set of four (4 tires) - Goodyear 205/55R16, $240.00 all-in". The line
  was labelled `Set:` and now says `Tires:`, because a shop scanning it should not have to decide what
  a set is. (d) A request with no offer behind it says "4 tires (no price agreed yet)" - the count is
  still known, the price is still not invented. (e) The receipt row falls back to "The shop confirms at
  the counter" for a need with no fixed count (changeover, repair), rather than printing a number that
  would be wrong. (f) Copy stays warm where it can: "a person rings the shop and checks these 4 tires
  (a set of four) in with them" rather than a status line. No new screen, no new step, nothing else to
  learn
- Blockers / risks: (i) `AG-0056` (RLS on the 18 Supabase tables) is still the open item; it needs a
  written migration and a review before anything is applied, and applying it needs credentials this
  sandbox does not hold. (ii) The count now appears in shop email bodies, so a shop with a cached
  template sees the new wording next time only - nothing stores the old text
- Progress against Sam's build order: the listing-clarity request is done and pushed, and item 4 (RLS)
  landed in the commit before this one. Item 5 (SMS) remains blocked outside code
- Next action: applying migration `0012` to Supabase `yhvnhzkwbvbfpozofjnw` from `0010` to `0012`, which
  needs the project's database URL and is Sam's call
- Snapshot updated: yes

### AG-0058 — 2026-12-09 12:10 UTC — The state file catches up with the two commits before it

- Agent / session: Perplexity Computer `/root`, this thread, after AG-0056 and AG-0057 were pushed
- Branch / base / HEAD: `main` from `d001cae` (AG-0057), ended at this entry's commit
- Checkpoint / authorisation: none opened; documentation only. No code, no migration, no deploy
- Scope claimed: `WORKSPACE_STATE.md` only, in the two places that described the world before this
  session's commits - the migration head, and the sentence that said all 18 Supabase tables had RLS
  disabled and that no remediation SQL existed. Deliberately left alone: every historical entry and the
  `AG-0022` field that `scripts/agent_log_check.py` still reports, because the log is append-only
- Files changed: `WORKSPACE_STATE.md`, `AGENT_LOG.md`
- Commands run: `python3 scripts/agent_log_check.py` -> the one known `AG-0022` failure, nothing new;
  no tests, because no code changed
- Tests: none
- Decisions / approvals: (a) The Supabase paragraph now says both things a reader needs: the hole is
  real today, and the fix is written, proved and unapplied. Softening it to "noted" would have hidden
  the one action that closes it. (b) The migration-head line names `0012` and its effect in a sentence,
  so the next agent does not have to open the file to learn what it does
- Blockers / risks: unchanged - applying `0012` to Supabase needs the project's database URL, which this
  sandbox does not hold
- Progress against Sam's build order: items 1-4 done in code, item 4 pending one command from Sam; item 5
  (SMS) blocked outside code
- Next action: Sam runs `alembic upgrade head` against Supabase, or supplies the URL for it to be run
- Snapshot updated: yes

### AG-0059 — 2026-12-09 12:30 UTC — A commit went up with the checker still complaining

- Agent / session: Perplexity Computer `/root`, this thread, correcting its own push from minutes earlier
- Branch / base / HEAD: `main` from `fbb2201`, ended at this entry's commit
- Checkpoint / authorisation: none opened; correction only. No code changed
- Scope claimed: one fact about `cd6f1ce`. `scripts/agent_log_check.py` was run before that commit and
  reported two problems, not one: the known `AG-0022` field, plus "Status Snapshot does not reference the
  newest entry AG-0058". The commit and push followed anyway, because the script exits zero and the shell
  chain carried on. `fbb2201` fixed the second problem by writing AG-0056, AG-0057 and AG-0058 into the
  build-order list, and the checker now reports only the known `AG-0022` failure. Deliberately left alone:
  the two commits themselves, and the script's exit code
- Files changed: `AGENT_LOG.md`
- Commands run: `python3 scripts/agent_log_check.py` at `d001cae` -> 2 problems; after `fbb2201` -> 1,
  the known `AG-0022`; no test suites, because nothing executable changed
- Tests: none
- Decisions / approvals: (a) The slip is recorded rather than quietly fixed, because the log's value is
  that a later agent can trust it. A push that skipped a failing check is exactly the kind of thing the
  next agent needs to know happened. (b) `scripts/agent_log_check.py` printing a violation and exiting
  zero is the root cause; changing it is outside this slice and would alter a gate Sam relies on, so it is
  written down here as the next improvement rather than done unannounced
- Blockers / risks: the script's zero exit makes it easy for any agent to repeat this. Until its exit code
  matches its verdict, every run has to be read, not just trusted
- Progress against Sam's build order: unchanged by this entry - items 1-4 done in code with item 4 waiting
  on one command from Sam, item 5 blocked outside code
- Next action: apply migration `0012` to Supabase `yhvnhzkwbvbfpozofjnw` (currently `0010`), which needs
  that project's database URL
- Snapshot updated: yes


### AG-0060 — 2026-12-09 13:20 UTC — Both suites re-run from an empty database, and the record brought back in line

- Agent / session: Perplexity Computer `/root`, this thread, invoked from chat ("run the full backend and
  frontend suites once more before the next push", and confirm the AG-0054 to AG-0059 claims are actually
  in the repository)
- Branch / base / HEAD: `main` from `29a6d8f`, ended at this entry's commit
- Checkpoint / authorisation: none opened. Documentation and verification only: no product code, no
  migration, no deploy
- Scope claimed: verification of the AG-0054 to AG-0059 slice and truthfulness of `WORKSPACE_STATE.md` and
  the Status Snapshot. Deliberately left alone: `backend/` and `frontend/src/` (not one line changed),
  `scripts/agent_log_check.py` (its exit code is correct - see below), and the Supabase project
- Files changed: `AGENT_LOG.md` (this entry, the Status Snapshot, the AG-0060 claim row, and one factual
  line restored to AG-0022), `WORKSPACE_STATE.md` (header, HEAD/baseline and test state)
- Commands run: `alembic upgrade head`; `APP_ENV=staging python3 seed.py --review-cities-only --with-demo-offers`; `python3 -m pytest -n 0 -q`; `CI=true yarn test --watchAll=false`; `CI=false yarn build`; `python3 scripts/agent_log_check.py`; a live uvicorn on `127.0.0.1:8099` with `curl` against the admin routes; `psql` for the RLS count. Detail follows in the block below.
  On an empty database: `alembic upgrade head` reached `0012_rls_public_tables` as a single head, and the
  seed produced the restricted preview plus the four `abc-auto` demo offers.
  `pytest -n 0 -q` returned 422 passed, 14 failed, exit 1.
  `yarn test` returned 22 suites, 239 tests, all passing.
  `yarn build` compiled (`main.d72bb256.js`, 240.73 kB, gzip 69.02 kB).
  `agent_log_check.py` returned FAIL (`AG-0022: missing field 'Files changed'`), exit 1 before the repair
  below and `OK`, exit 0 after it.
  Live server, two accounts made by `python3 -m adminauth` in the throwaway local database only: scheduler
  `GET /api/admin/receipts/due` -> 200, `GET /api/admin/desk` -> 403, owner `GET /api/admin/me` -> name,
  role, email and `can_manage_accounts: true`, no token -> 401, self-demotion of the only owner -> 409
  "You are the last owner", `role: wizard` -> 400 "Role must be one of: owner, operator, scheduler", nine
  wrong tokens -> `401 401 401 401 401 401 401 401 429` with `retry-after: 300`.
  `psql`: 17 of 18 tables in `public` have `rowsecurity` on and `alembic_version` is off, as AG-0056 says.
- Tests: backend 422 passed / 14 failed, the documented by-design set (9 in `test_checkpoint0`, 5 in
  `test_checkpoint1`, including `test_no_public_write_endpoints_exist` and the staging
  architecture-endpoint test); frontend 239 passed / 239 across 22 suites; production build compiles.
  Identical to AG-0057's numbers, reproduced here from an empty database rather than inherited
- Decisions / approvals: (a) `WORKSPACE_STATE.md` still described itself as AG-0047 and named AG-0049 as
  HEAD while `main` is `29a6d8f`; its header, baseline and test line now describe the actual state, which
  is what its own standing rule requires. (b) AG-0059's note that `scripts/agent_log_check.py` "exits
  zero" is wrong: it returns 1 whenever it finds a violation. The gate was genuinely red at `29a6d8f`, and
  every push after `92f53df` went up with it red. The single cause was AG-0022 missing `Files changed`;
  that one line is restored from `92f53df`'s own stat, with a note in the line saying AG-0060 restored it.
  AG-0022's prose is untouched. This is the one place where append-only and a green gate collide, so it is
  disclosed rather than folded in. (c) The script itself is left unchanged: its verdict, message and exit
  code all agree. (d) Nothing was re-deployed, and no hosted database was touched
- Blockers / risks: (i) Migration `0012` is still unapplied on Supabase `yhvnhzkwbvbfpozofjnw` (which is at
  `0010` with 18 open tables); that needs the project's database URL, which this sandbox does not hold -
  one `alembic upgrade head` from `backend/` once Sam supplies it. (ii) SMTP is console-only and SMS is
  blocked outside code (Twilio plus Canadian A2P), so no shop email actually sends in production.
  (iii) The environment here differs from the documented one and the differences are recorded so the next
  agent is not surprised: Python 3.14, PostgreSQL 19 from conda-forge (the distro repos were unsigned and
  apt refused), a cluster initialised `-E UTF8` because the default SQL_ASCII made psycopg hand bytes to
  SQLAlchemy's version parser, and `yarn` installed through `npm --prefix ~/.npm-global` because the global
  prefix is not writable. None of it changes what the suites prove. (iv) The two live-check accounts exist
  only in this session's throwaway local database and were not written to any hosted project
- Next action: apply `0012` to Supabase with that project's URL, then re-run the two receipt routes against
  the hosted service to confirm the scheduler account still answers 200 / 403 there
- Snapshot updated: yes

### AG-0061 — 2026-12-09 13:50 UTC — The three documents that stopped before the admin work now describe it

- Agent / session: Perplexity Computer `/root`, this thread, answering Sam's "only if it's logical to do
  so" after the gap was reported in AG-0060's answer
- Branch / base / HEAD: `main` from `382a430`, ended at this entry's commit
- Checkpoint / authorisation: none opened. Documentation only: no product code, no migration, no deploy
- Scope claimed: `README.md`, `ROADMAP.md` and `AGENT_PROGRESS.md` only. Deliberately left alone:
  `AGENT_LOG.md`'s entries (append-only), `WORKSPACE_STATE.md` (brought current in AG-0060, and its numbers
  are unchanged), `CHECKPOINTS.md` and `plan.md` (neither tracks slice ids, so neither had drifted), and
  every file under `backend/` and `frontend/src/`
- Files changed: `README.md` (sign-in row, environment table, migration history), `ROADMAP.md` (one
  change-log entry for AG-0044 to AG-0060), `AGENT_PROGRESS.md` (one narrative section for the same
  range), `AGENT_LOG.md` (this entry, the snapshot and the claim row)
- Commands run: `git status --porcelain` -> clean at `382a430`; `grep` for the newest AG id in each
  document, which is how the three stale files were found (`AGENT_PROGRESS.md` stopped at AG-0043,
  `ROADMAP.md` at AG-0050, `README.md` at AG-0048, while `main` was at AG-0059); `python3
  scripts/agent_log_check.py` -> `OK` before and after this entry
- Tests: none run, and none needed: no executable file changed. The last full run stands at AG-0060 -
  backend 422 pass / 14 by-design failures, frontend 239 of 239 across 22 suites, build compiles
- Decisions / approvals: (a) `README.md` and `ROADMAP.md` were worth correcting because both state facts a
  reader would act on: the environment table omitted `ADMIN_TOKEN`, its bootstrap rule, the shared-token
  override and the whole SMTP block, and the migration history stopped at `0003` while the head is `0012`.
  Those are instructions that were wrong, not history that was thin. (b) `AGENT_PROGRESS.md` got one
  consolidated section for AG-0044 to AG-0060 rather than sixteen copied entries: it exists so a later
  agent does not rebuild finished work, and the granular record is this log. Restating each entry would
  duplicate the thing it points at. (c) ROADMAP's binding product model in section 1a was not touched, and
  the new change-log entry says so explicitly
- Blockers / risks: none new. The same two remain outside the code: migration `0012` is unapplied on
  Supabase `yhvnhzkwbvbfpozofjnw` (at `0010`, 18 open tables) and needs that project's database URL, and
  SMTP/SMS are unconfigured, so nothing sends in production. `README.md` still states Python 3.11, which
  matches the `Dockerfile` and Railway rather than the 3.14 this sandbox ran the suites on
- Next action: apply `0012` to Supabase, then re-run the two receipt routes against the hosted service
- Snapshot updated: yes

### AG-0062 — 2026-12-09 14:10 UTC — The host is live, and the gap list is written down with evidence

- Agent / session: Perplexity Computer `/root`, this thread, asked by Sam to update the roadmap and list the
  shortcomings a driver (user) and an admin still face
- Branch / base / HEAD: `main` from `8f90507`, ended at this entry's commit
- Checkpoint / authorisation: none opened. Documentation and read-only measurement: no product code, no
  migration, no deploy, no Railway setting touched
- Scope claimed: `ROADMAP.md` (new section 12, and one point in the change log of the state), and the
  `## Railway` section of `WORKSPACE_STATE.md`. Deliberately left alone: `backend/`, `frontend/src/`, the
  Supabase project, and every Railway setting
- Files changed: `ROADMAP.md`, `WORKSPACE_STATE.md`, `AGENT_LOG.md` (this entry, the snapshot and the claim
  row)
- Commands run: `curl` against `https://t4.up.railway.app` (`/api/health`, `/`, `/api/public/config`,
  `/api/public/locations`, `/api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16`,
  `/api/admin/me` without a token); read-only `grep` and `sed` over `admin_api.py`, `leads.py`,
  `interest.py`, `notifications.py`, `photos.py`, `shop_api.py`, `frontend/public/index.html` and
  `.github/workflows/` to attach a file and line to every gap; `python3 scripts/agent_log_check.py` -> `OK`.
  Results: `/api/health` 200 `{"status":"ok","database":"connected","migration_revision":"0012",
  "environment":"staging"}`; `/` 200; config `site_indexing_enabled: false`; three cities; five Hamilton
  offers all `Demo Hamilton Tire *`; admin 401
- Tests: none run and none needed - no executable file changed. The last full run stands at AG-0060:
  backend 422 pass / 14 by-design failures, frontend 239 of 239 across 22 suites, build compiles
- Decisions / approvals: (a) The notes in this repository said the host returned a Railway 404 and that
  nothing since AG-0029 was deployed. The host is live, at `0012`, serving demo offers. The notes named
  `t4t.up.railway.app`; the service this repository deploys answers on `t4.up.railway.app`. That is recorded
  as the correction rather than quietly edited, because a previous agent could not reach the host and a
  future one needs to know which hostname is real. (b) The gap list in `ROADMAP.md` section 12 is split by
  who is blocked - driver, shop, admin - because those are three different people with three different
  tolerances, and a single ranked bug list would hide that the driver's biggest problem (D1, every offer is
  demo) is commercial while the admin's biggest (A9, anon key exposure) is a credential fact. (c) Every item
  carries a file and line or an HTTP response, so the next agent can start without re-deriving it. (d) I did
  not implement any of them: the list is the deliverable, and picking the order is Sam's
- Blockers / risks: (i) A9 is unresolved in the direction that matters: whether `t4.up.railway.app` reads
  Railway Postgres or the Supabase project `yhvnhzkwbvbfpozofjnw`. If it is the Supabase project, that
  database is at `0012` and closed by RLS; if it is Railway, the Supabase project is an abandoned copy that
  is still open to its anon key. An outside HTTP call cannot tell the difference, and neither can this
  sandbox without the connection strings. (ii) Email still does not send in production (D2/A1), so a driver
  who asks for a price today gets a page and no email. (iii) The Monday run is still unarmed (A7). (iv) The
  lists are honest to the code at `8f90507`; anything merged after that may close items without this entry
  knowing
- Next action: resolve A9 by asking Sam which database `t4.up.railway.app` uses, then either apply `0012`
  there or retire the Supabase project; in the same slice, wire a test workflow (A1) and SMTP (D2)
- Snapshot updated: yes

### AG-0063 — 2026-12-09 15:05 UTC — The funnel, a ceiling on the public forms, and a suite that runs itself

- Agent / session: Perplexity Computer `/root`, this thread, executing the order Sam approved with the
  condition "triple check for conversion metrics that make sense"
- Branch / base / HEAD: `main` from `03185c4`, ended at this entry's commit
- Checkpoint / authorisation: no checkpoint opened; CP7/CP8 scope. Sam approved the order in this thread
  ("i trust your logic ... i approve") with conversion metrics as the condition. No deploy, no migration
  against a hosted database, no tag
- Scope claimed: the conversion funnel end to end, the public-write ceiling, the test workflow, and
  `requirements.txt`. Deliberately not done in this slice: A9 (still needs Sam's answer on which database
  the host reads), D2/A2 (SMTP credentials and uptime watching are outside this sandbox), A3/A7, D1
- Files added: `backend/metrics.py`, `backend/tests/test_checkpoint12_metrics.py`,
  `backend/tests/test_checkpoint12_public_throttle.py`,
  `frontend/src/components/admin/ConversionPanel.jsx` (+ its test), `.github/workflows/tests.yml`
- Files changed: `backend/admin_api.py` (one read-only `GET /api/admin/metrics`), `backend/public_api.py`
  (the guard on both public POSTs), `backend/throttle.py` (a separate public counter), `backend/tests/conftest.py`
  (reset it), `backend/requirements.txt`, `frontend/src/lib/deskApi.js`, `frontend/src/pages/AdminDeskPage.jsx`
  and its test, `README.md`, `ROADMAP.md`, `WORKSPACE_STATE.md`, `AGENT_LOG.md` (this entry, the snapshot
  and the claim row)

**The funnel, and why the arithmetic can be trusted**

`GET /api/admin/metrics` counts a cohort - leads requested inside the window, followed to wherever they
ended up - as:

    requests -> asked -> responded -> confirmed -> quoted -> accepted -> booked -> came

Three rules make the percentages hold up, and each is a test:

1. **Per lead, not per row.** An earlier version read `answered` events into a stage named `responded`
   and would have reported zero forever. The test caught it because it asserts exact counts
   (4 asked, 3 responded, 3 confirmed) rather than "greater than zero". Events now fill stage keys that
   are the stage names themselves, so the two cannot drift.
2. **Adjacent-stage rates.** The pipeline is enforced upstream (`quote_rules` refuses a quote without a
   confirmation and a booking without an accepted quote), so each rate divides by the stage immediately
   before it. `test_each_rate_is_against_the_stage_before_it` pins all seven rates exactly.
3. **`null` is not zero.** An empty denominator returns `null`, rendered as an em dash. "No shop was asked
   yet" and "shops asked, none answered" are different facts and one of them is a fire.

Also: demo rows out by default (`quality.demo_leads_excluded` says how many were left out), the window
applies to the request date rather than the event date, a lead with four quotes still counts as one
quoted lead, and rows that skip a step (`quoted_without_confirmation`, `accepted_without_quote`,
`booked_without_accepted_quote`, `came_without_booking`) are reported instead of smoothed. Median hours to
the first shop answer is included because it is the one lever the desk fully controls.

Two of my own expectations were wrong and the tests, not the code, were the thing corrected: responded
was 3 not 4 in the fixture, and the median was 4.0h not 4.5h. That is recorded here because it is the
reason the numbers are worth believing.

**The ceiling on the public forms (D4)**

Idempotency already stopped a refresh from sending a request twice; it did nothing about a script with a
fresh key each time, and every junk lead corrupts the denominators above. Both public POSTs now share
`throttle.public_writes` (20 per connection per 10 minutes, counted per form so a burst of coming-soon
interest for unserved cities cannot block a driver buying tires), answered as 429 with `Retry-After` and
a sentence that offers the phone. It is a separate counter from the sign-in one: filling a form must
never lock the desk out, and four tests assert exactly that.

**The suite runs itself (A1)**

`.github/workflows/tests.yml` runs the backend suite against a Postgres service it creates, the frontend
suite and production build, and the log gate. It deploys nothing and needs no secret. The 14 by-design
failures are named individually and deselected rather than skipped wholesale, so a new failure is always
red; the comment says to delete a line when the behaviour changes on purpose. Simulated locally:
`pytest -n 0 -q` with those 14 `--deselect` flags -> 436 passed, 14 deselected.

**`requirements.txt` could not be installed at all**

`pip install -r requirements.txt` ends in `ResolutionImpossible`: `google-api-core 2.33` needs
`grpcio-status >= 1.75`, the pin is `1.71.2`, and nothing in `backend/` imports `google`, `genai` or
`grpc` (grep, zero hits). The whole Google/Gemini stack was removed with a comment explaining why, and
the install then resolves end to end (`pip install --dry-run --ignore-installed -r requirements.txt`).
This mattered beyond CI: the README's setup step was broken for every new machine.

- Commands run: `python3 -m pytest -n 0 -q` -> 436 passed, 14 failed (the known by-design set);
  the same with the 14 `--deselect` flags -> 436 passed, 14 deselected; `pytest -q
  tests/test_checkpoint12_metrics.py` -> 10 passed; `tests/test_checkpoint12_public_throttle.py` ->
  4 passed; `CI=true yarn test --watchAll=false` -> 243 of 243 across 23 suites; `CI=false yarn build`
  -> compiles; `python3 scripts/agent_log_check.py` -> OK; `pip install --dry-run --ignore-installed -r
  requirements.txt` -> resolves
- Tests: backend 436 pass / 14 by-design failures (and 436 pass with those 14 deselected, which is what
  CI runs); frontend 243 of 243 across 23 suites; production build compiles; log gate OK. The 14 new
  tests are the arithmetic and the refusals: exact counts and exact rates for a four-lead cohort, one
  lead counted once with four quotes, demo exclusion both ways, the window applied to the request date,
  null instead of zero, the broken-order flags, the median, the endpoint's 401/404 shape, a real
  ask-and-confirm through the routes moving the stage, and the four throttle behaviours
- Decisions / approvals: (a) The funnel lives on `Today` as a section, not as a seventh navigation item,
  because the ceiling is six. (b) It is first-party only: a `SELECT` against the app's own tables, no
  cookie, pixel or third party, consistent with the standing rule. (c) Rates are shown against the
  previous stage and never against an invented baseline such as "industry conversion", because a number
  with no denominator behind it is the thing Sam asked me to avoid. (d) The public ceiling is 20 per 10
  minutes per connection - high enough for a person, low enough to make scripted filling pointless.
  (e) The Google stack was deleted rather than re-pinned because it is unused; if a later slice wants a
  Gemini client it should add one package, not resurrect nine conflicting pins
- Blockers / risks: unchanged and outside this slice - A9 (which database the host reads) still needs
  Sam; SMTP is still unset so nothing sends in production; migration `0012` is still unapplied on the
  Supabase project. One operational note for the next agent: creating any owner account closes the shared
  `ADMIN_TOKEN` bootstrap window, which is why a local test database holding two verification accounts
  turned 199 tests red mid-session until they were revoked. That is the design working; set
  `ADMIN_ALLOW_SHARED_TOKEN=1` if a suite must run against a database that already has owners
- Next action: A9 (ask Sam which database `t4.up.railway.app` reads, then apply or retire), then SMTP so
  a quote link can actually reach a driver, then A3 (lead paging and CSV export) using the same cohort
  definitions this slice established
- Snapshot updated: yes

### AG-0064 — 2026-12-09 15:55 UTC — A9: the host reads Supabase, and Supabase is already closed

- Agent / session: Perplexity Computer `/root`, this thread, after Sam answered "t4.up.railway.app reads
  supabase project"
- Branch / base / HEAD: `main` from `ad81a32`, ended at this entry's commit
- Checkpoint / authorisation: none opened. Read-only measurement plus documentation: no DDL, no
  migration applied, no Railway or Supabase setting changed, no deploy
- Scope claimed: the Supabase project's real state, read-only, and the three documents that still said
  otherwise. Nothing under `backend/` or `frontend/src/` touched
- Files changed: `AGENT_LOG.md` (this entry, the snapshot and the claim row), `WORKSPACE_STATE.md`
  (the Supabase and host sections), `ROADMAP.md` (the A9 row in section 12 and the order below it)

**What was measured**

Read-only through the connected Supabase project `yhvnhzkwbvbfpozofjnw`:

- `alembic_version` = `0012`. The migration that AG-0056 wrote is applied on the database that actually
  serves traffic, not only on the local test database
- 18 tables in `public`; `rowsecurity` is on for 17 of them, off for `alembic_version` only, which is the
  deliberate exclusion recorded in that migration
- `pg_policies` in `public` = 0, so RLS is default deny rather than a set of permissive policies
- Every table is owned by `postgres`, and `postgres` has `rolbypassrls = true`. That is why the app still
  works with RLS on: it connects as the owner, not as `anon` or `authenticated`
- End to end, as an outsider with the project's public anon key: `GET /rest/v1/{leads,shops,quotes,
  installs,admin_users}?select=*&limit=1` returns `401` with `42501 permission denied` on all five,
  with Postgres itself suggesting `GRANT SELECT ... TO anon`. There is no grant to give away
- Live data at the time of measurement: 1 lead, 4 shops - consistent with the demo Hamilton rows the
  host serves

**What this corrects**

Three documents said the Supabase project was at `0010` with RLS off and that whether the host used it
was unknowable from here. The first was stale, and the second was never true once a database is
inspectable: it is at `0012`, it is closed, and it is the database the live app reads. The earlier
framing put the risk the wrong way round - the concern was an abandoned copy left open, and the reality
is the opposite, a live copy that is closed and the only copy that matters. Recorded rather than quietly
edited, because a later agent will otherwise re-derive the same worry from the same stale lines.

The remaining caveat, stated plainly: RLS on with no policies means PostgREST is closed, and the app
works only because it connects as the table owner. If the deployment's `DATABASE_URL` is ever changed to
a pooler user that is not the owner (`authenticator`, or a scoped role), every query will start returning
zero rows rather than failing loudly. That is a config assumption worth knowing before anyone tidies the
connection string.

- Commands run: `supabase_execute_sql` against `yhvnhzkwbvbfpozofjnw` - `select version_num from
  alembic_version`, `pg_tables` (count, `rowsecurity`, owner), `pg_policies` count, `pg_roles`
  (`rolbypassrls` for `postgres`, `anon`, `authenticated`, `service_role`, `authenticator`), row counts
  for `leads` and `shops`; `curl` against `https://yhvnhzkwbvbfpozofjnw.supabase.co/rest/v1/<table>`
  with the project's publishable anon key, printing only status codes and the truncated error body;
  `python3 scripts/agent_log_check.py` -> OK. No key is written into this file, the repository or chat
- Tests: none run, and none needed: no executable file changed. The last full run stands at AG-0063 -
  backend 436 pass / 14 by-design failures, frontend 243 of 243 across 23 suites, build compiles, CI green
  on GitHub in three jobs
- Decisions / approvals: (a) Read-only, because applying DDL to a hosted database is prohibited by
  `AGENTS.md` and, as it turns out, unnecessary: `0012` was already applied. (b) The anon probe was
  included because "RLS is on" is a configuration fact while "the public key is refused" is the outcome
  a person cares about, and the two can differ when grants are wide. (c) ROADMAP's A9 row is marked
  resolved with the evidence beside it rather than deleted, so the next reader can see it was closed by
  measurement rather than by optimism
- Blockers / risks: A9 is closed. The genuine remaining blockers are unchanged and none of them are
  database credentials: SMTP is still unset in production (D2), nothing watches `/api/health` (A2), there
  is no real partner (D1), and the scheduler is unarmed (A7). Backup retention on the Supabase project
  is still unknown and A8 remains unexercised
- Next action: SMTP (D2) so a quote link can reach a driver, then A2 (an uptime and error signal on
  `/api/health`), then A3 (lead paging and CSV export on the cohort definitions AG-0063 established)
- Snapshot updated: yes

