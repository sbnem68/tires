# Agent log — Part 05 of 09

Archived entries AG-0083 to AG-0105, 2026-12-09 22:40 UTC to 2026-12-10 12:55 EST (17:55 UTC). Continues in `AGENT_LOG_PART_06.md`.

`AGENT_LOG.md` is the live file: rules, current snapshot, claims board, and the newest entries. Read it first, then read every part here in order, 01 upward. Nothing in this part repeats an earlier one, and no entry in it has been edited since it was pushed.

## What is in this part

| Entry | Date | Objective |
|---|---|---|
| AG-0083 | 2026-12-09 22:40 UTC | CI caught the rename, and the deselect list was the thing that was stale |
| AG-0084 | 2026-12-09 17:35 UTC | PR #15 merged, deployed and verified; the last two entries' clock corrected |
| AG-0085 | 2026-12-09 17:45 UTC | The admin dashboards and both feedback directions put on one map, with an earned-automation ladder |
| AG-0086 | 2026-12-09 17:55 UTC | The way in is an email, not a password |
| AG-0087 | 2026-12-09 17:40 UTC | The access portal is a pull request, and CI says so |
| AG-0088 | 2026-12-09 17:50 UTC | The access portal is deployed at `0017`, and an unknown token gets its own sentence |
| AG-0089 | 2026-12-09 22:40 UTC | Slice A: the recheck row on the desk, and an honest "gone" answer |
| AG-0090 | 2026-12-10 00:35 UTC | The relay in one test, and the mailbox as a screen |
| AG-0091 | 2026-12-09 18:40 UTC | Merged, deployed, `0018` applied |
| AG-0092 | 2026-12-09 19:10 UTC | The shop's journey walked end to end, and three silences closed |
| AG-0093 | 2026-12-09 18:50 UTC | PR #19 merged and deployed; the shop's first price is live on the host |
| AG-0094 | 2026-12-09 19:20 UTC | The onboarded shop's prices page, walked hour by hour, and two false sentences removed |
| AG-0095 | 2026-12-09 19:05 UTC | PR #20 merged and deployed; the prices page stops overclaiming |
| AG-0096 | 2026-12-09 19:50 UTC | The self-publish band becomes a shape, not a flat percentage |
| AG-0097 | 2026-12-09 19:40 UTC | PR #21 merged and deployed; the band on the host is 20% / $25 / $300 |
| AG-0098 | 2026-12-09 20:05 UTC | Documentation sync: the snapshot and the baseline tell the next agent the truth |
| AG-0099 | 2026-12-09 20:35 UTC | The open PR was not in scope, so it is closed; the roadmap is re-aimed |
| AG-0100 | 2026-12-09 20:45 UTC | One line in §12e that would have aged badly |
| AG-0101 | 2026-12-10 12:20 EST | The landing page gets both doors, and `/access` opens on the side you came from |
| AG-0102 | 2026-12-10 13:05 EST | The portal wrote nothing: a link was minted, emailed, and rolled back |
| AG-0103 | 2026-12-10 14:20 EST | Both doors are open on paper, CI agrees, and nothing is merged |
| AG-0104 | 2026-12-10 12:52 EST (17:52 UTC) | RLS on the five tables that arrived after `0012` |
| AG-0105 | 2026-12-10 12:55 EST (17:55 UTC) | #23 and #22 merged, then the deploy read back |

### AG-0083 — 2026-12-09 22:40 UTC — CI caught the rename, and the deselect list was the thing that was stale

- Agent / session: Perplexity Computer `/root`, this thread, following AG-0082's pull request
- Branch / base / HEAD: `reconcile/state-20261209`, on top of `64cd583` (AG-0082)
- Checkpoint / authorisation: same slice as AG-0082, same authorisation; no product behaviour changed
- Scope claimed: PR #15 CI repair only - the test name and the workflow's deselect list
- Files changed: `backend/tests/test_checkpoint0.py`, `.github/workflows/tests.yml`, `AGENT_LOG.md`

**What CI proved.** The backend job ran `1 failed, 511 passed, 13 deselected`: everything that existed before this slice passed, and the only failure was `test_01` asserting `3 == 14` against the three-city preview seed. The cause is not the seed. `.github/workflows/tests.yml` deselects the fourteen by-design failures **by node id**, and AG-0082 renamed `test_01_seed_has_exactly_14_groups_and_28_cities`, so the renamed test stopped matching its own deselection and ran against a database that has three market groups on purpose.

**The fix, and why the name changed again.** The node id was updated in the workflow, and the test was renamed to `test_01_seed_has_exactly_14_groups_and_the_full_directory`, dropping the city count from its name. A name that embeds a number has to be edited every time the directory grows, and each edit silently breaks a deselect list that lives in another file - which is exactly how this failed. The assertion still pins the integer (45); only the name stopped carrying it.

- Commands run: `gh pr checks 15`, `gh run view --log-failed`, `grep` over `.github/workflows/tests.yml`, `python3 -m py_compile`, `python3 scripts/agent_log_check.py`
- Tests: backend CI re-run after the fix - see the PR's checks. The full-directory assertions still are not exercised by this workflow, because it seeds the three-city preview; that limitation is unchanged and recorded in AG-0082
- Decisions / approvals: no new authorisation. The alternative - renaming the test back to its old 28-city id - would have made the name false, so the deselect list was moved instead
- Blockers / risks: a rename is a cross-file change in this repository. Any future rename of a checkpoint0/1 test must move its node id in `tests.yml` in the same commit
- Next action: merge PR #15 once green, then the three moves that turn this from demo to business - first owner account, SMTP with `EMAIL_REPLY_TO`, one signed shop's three real prices
- Snapshot updated: yes

### AG-0084 — 2026-12-09 17:35 UTC — PR #15 merged, deployed and verified; the last two entries' clock corrected

- Agent / session: Perplexity Computer `/root`, this thread, answering "update the logs and repository, make sure its up to date"
- Branch / base / HEAD: `main` at `1fa4ad7`, level with `origin/main`, working tree clean
- Checkpoint / authorisation: Sam authorised the merge explicitly ("Merge it") after being told that merging to `main` deploys the Railway staging host and re-runs the seed against the shared Supabase database. Nothing else was authorised and nothing else was done
- Scope claimed: record the merge, its deploy and its verification; correct a timestamp error in AG-0082 and AG-0083; refresh the snapshot and `WORKSPACE_STATE.md`. No product code, migration, seed or frontend file touched
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`

**The merge.** PR #15 (`reconcile/state-20261209`) merged as `1fa4ad7`, carrying `64cd583` (AG-0082, the reconciliation) and `df3da85` (AG-0083, the CI repair). The branch was deleted on merge. `main` is level with `origin/main` and the tree is clean; the only open PR left is #4, still a draft and still the superseded one AG-0081 assessed.

**The deploy, measured after it.** Railway rebuilt `main` and ran its own start command (`alembic upgrade head && python seed.py`). `GET https://t4.up.railway.app/api/health` returns `ok`, `database: connected`, `migration_revision: "0016"`, `environment: "staging"`. `/api/public/locations` returns the same three listed cities, Hamilton and Toronto `live` and Ottawa `onboarding`. The database afterwards: **45 cities** - 2 `live`, 1 `onboarding`, 42 `planned`, none indexable - with per-group counts identical to `seed_data.py` (2/1/7/1/2/4/4/4/3/3/4/2/4/4). So the seed re-run rewrote `sort_order` and nothing else, exactly as AG-0082 predicted, and `test_04b_rerunning_seed_preserves_launch_state` still describes the behaviour that happened.

**The correction.** AG-0082 and AG-0083 were stamped `22:10` and `22:40` UTC. The session's actual clock read 12:05 and 12:40 EST, which is `17:05` and `17:40` UTC - both entries are about five hours ahead. The log is append-only, so the error is corrected here rather than edited: AG-0082 happened at 17:05 UTC and AG-0083 at 17:30 UTC. The `Status Snapshot`, which AG-0082 wrote from the same wrong clock, is now stamped from the correct one.
- Commands run: `git fetch`, `git status --branch`, `git log --oneline -4`, `gh run list --branch main`, `gh pr list --state open`, `gh pr merge 15 --merge --delete-branch`, `git pull`, `curl /api/health`, `curl /api/public/locations`, `supabase_execute_sql` reads on `cities` grouped by `launch_status`, on the three review cities, and on cities joined to `market_groups`; `python3 scripts/agent_log_check.py`
- Tests: not re-run locally (this sandbox still has no PostgreSQL server and no SQLAlchemy/FastAPI). The measurement is CI: **green on `1fa4ad7`** for backend, frontend and log jobs. The full-directory assertions the workflow deselects remain unexercised by CI, as AG-0082 recorded
- Decisions / approvals: the merge proceeded only after Sam's explicit yes, because a merge to `main` here is a deploy and a seed write. No owner account was created, no SMTP configured, no migration run by hand
- Blockers / risks: unchanged and now the whole story - no real shop (`is_demo` only), no SMTP, no `EMAIL_REPLY_TO`, and still zero rows in `admin_users`, so `ADMIN_TOKEN` remains the only key to the desk. PR #4 lingers as a draft that looks like owed work
- Next action: create the first owner account in the hosted database with `python -m adminauth --name … --role owner --email …`, then set SMTP and `EMAIL_REPLY_TO`, then get one signed shop's three real prices in with `is_demo = false`
- Snapshot updated: yes

### AG-0085 — 2026-12-09 17:45 UTC — The admin dashboards and both feedback directions put on one map, with an earned-automation ladder

- Agent / session: Perplexity Computer `/root`, this thread, answering "check the full plan for the admin dashboards and interaction with the users (drivers) and the shops ... create or find the plan ... so manual work is able to be automated ... from actionable feedback to and from shops"
- Branch / base / HEAD: `main` from `d8844ca`, ended at this commit
- Checkpoint / authorisation: documentation only. No checkpoint claimed, no code, schema, seed, route or workflow changed; nothing was deployed and nothing was merged
- Scope claimed: one new document plus pointer edits in four existing files. Deliberately left alone: `PROPOSAL_SHOP_RELAY.md`, `PROPOSAL_SHOP_NUDGES.md`, `ONBOARDING_BUILD_PLAN.md` and `SHOP_AFTER_THE_CALL.md`, which are correct as written and are referenced rather than rewritten
- Files changed: `RELAY_AUTOMATION_PLAN.md` (new), `AGENTS.md` (documents table), `ROADMAP.md` (§12d pointer), `OPERATOR_DESK.md` (pointer from "still missing"), `WORKSPACE_STATE.md`, `AGENT_LOG.md`

**What was asked, and what was found.** The request was to review the plan for the admin dashboards and the driver/shop interaction, and to create or find the plan that turns manual work into automation driven by feedback in both directions. The repository already holds four plans that each own a piece - `OPERATOR_DESK.md` (the day), `PROPOSAL_SHOP_RELAY.md` (five shop features judged), `PROPOSAL_SHOP_NUDGES.md` (the scheduler and the upsell), `ONBOARDING_SHOPS.md` / `SHOP_AFTER_THE_CALL.md` / `ONBOARDING_BUILD_PLAN.md` (the first ten minutes and what followed, all built). No document owned the join: which screen belongs to which loop, which signals are captured and who consumes them, and on what evidence a manual step is allowed to become automatic. That gap is what `RELAY_AUTOMATION_PLAN.md` fills. It builds nothing.

**The content, in five parts.** (1) Three loops - demand, supply, desk - each with one number it must move, and the rule that a screen which only displays is a cost. (2) A measured inventory of what exists today on `main`: the driver's four surfaces, the shop's seven answers on one link, the desk's six screens and ~50 routes, and the five automations already running (auto-quote, Monday receipts, daily nudges, the 30% self-publish band, uptime). (3) The full signal table - fifteen signals, where each is written, what consumes it, and three that are captured and unused. (4) The consolidated gap list, G1-G19 in three priority bands, deduplicated across `ROADMAP.md` §12, both proposals and the runbook's "still missing". (5) The ladder: manual, drafted, auto-ask, auto-relay, with gates counted from `lead_events` and `shop_offers`, demotion on six named events, the shop's own off switch, and the three rails that keep it honest (never invent a price, never accept for the driver, always leave a row).

**Two defects the audit found, both recorded as gaps rather than fixed here.** `OPERATOR_DESK.md` states that a recheck request is sorted to the top of the desk because it is the warmest signal in the funnel. It is not: `recheck_requested_at` is written at `quotes.py:519` and read only by the quote page and the lead panel, while `relay._waiting` selects `status == "new"` with no shop assigned - so a recheck lead, already quoted, appears in neither list, and neither `desk.py` nor `relay.py` mentions the field. The email still goes out, so the signal arrives and then has nowhere to live (G2). Second, the shop's "gone" choice says "the driver gets the closest alternatives" (`shop_reply.py:57`, repeated in `notifications.py:122`) and no route, page or email produces them; `routing.candidates` can compute close sets, but only for the operator's call (G3). Both are sequenced as slice A, because a promise in copy with no code behind it is the one failure this product cannot afford.

**Why the ladder is the answer to the question asked.** The request was for automation that stays accurate and timely. The mechanism proposed is not a scheduler with judgement; it is evidence per shop: eight answered asks at 80% before a shop is asked without a person, twelve at 85% with 60% clean answers before the quote can go without one, a 6-hour silence dropping it a rung, and a switch on the shop's own page that always wins. The only new field it needs is whether an operator edited an answer before the quote went out, because a gate that cannot be measured is a mood. The state is three columns derived on read, so there is no second set of counters to keep true and no backfill.

- Commands run: `git log --oneline -3`, `git status -sb`, `date -u` (17:22Z), `grep`/`sed` reads across `backend/{admin_api,desk,relay,nudges,receipt,quotes,shop_reply,intake,offers,models,emails,notifications,routing,metrics,visits}.py` and `frontend/src/pages/*.jsx`, `frontend/src/App.js`, `.github/workflows/`; `python3 scripts/agent_log_check.py`
- Tests: not run - documentation only, and this sandbox still has no PostgreSQL server or SQLAlchemy/FastAPI to run `pytest` in. No test, route, schema or seed was touched, so the CI result on `main` (`d8844ca` green) still describes the code; the workflow will re-run on this commit as usual
- Decisions / approvals: none taken on Sam's behalf. The §5.2 gate numbers are written as defaults explicitly for him to change, and §9 lists the six decisions that are his: SMTP and `EMAIL_REPLY_TO`, the first owner account, the gate numbers, whether rung 3 should ever auto-quote, the provincial tax table, and whether a post-install driver tap is wanted
- Blockers / risks: the ladder's rungs 2 and 3 are blocked by SMTP, which is blocked by credentials, so the sequence puts four slices that need nobody's permission ahead of it. The risk in the document itself is drift: it names files and line numbers, so a later slice that moves `relay._waiting` should update G2's evidence rather than leave a stale citation
- Next action: slice A - add the recheck section to `relay.queue`/`desk.today` and order it first, and give "gone" either real alternatives or an honest sentence. That closes two existing promises and needs no credential
- Snapshot updated: yes

### AG-0086 — 2026-12-09 17:55 UTC — The way in is an email, not a password

- Agent / session: Perplexity Computer `/root`, this thread, answering "build the plan and if you discover
  pieces that can be added to elevate it, application is approved. make sure login is seamless for admin /
  shops from adding an access portal and page that allows for fast access without password use. receiving
  an email link to enter is probably best"
- Branch / base / HEAD: `build/access-portal`, cut from `a6f639a` (AG-0085), ended at this commit. `main`
  is untouched and the hosted database remains at `0016`
- Checkpoint / authorisation: checkpoint 12 (who works the desk), continuation of AG-0048/AG-0054/AG-0055,
  approved inside the request itself ("application is approved"). Nothing was merged, so nothing was
  deployed and no migration was run against Supabase - `0017` reaches the hosted database only when this
  branch lands, because `backend/railway.json` runs `alembic upgrade head` on deploy
- Scope claimed: the access portal only. Migration `0017`; `backend/access.py`, `backend/access_api.py`;
  session support in `backend/adminauth.py`; two email kinds in `backend/emails.py`; the three access
  routes added to the no-writes allow-lists deliberately; `frontend/src/pages/AccessPage.jsx`,
  `src/lib/accessApi.js`, the `/access` route, a link from `AdminGate`, and one test file each side.
  Not touched: `access.py`'s siblings in the shop, quote, lead or desk paths; no existing route changed
  shape; no seed, workflow or Supabase state
- Files changed: `backend/models.py`, `backend/alembic/versions/0017_access_links.py` (new),
  `backend/access.py` (new), `backend/access_api.py` (new), `backend/adminauth.py`, `backend/emails.py`,
  `backend/server.py`, `backend/tests/test_checkpoint2_no_writes.py`, `backend/tests/test_access_portal.py`
  (new), `frontend/src/lib/accessApi.js` (new), `frontend/src/pages/AccessPage.jsx` (new),
  `frontend/src/pages/AccessPage.test.jsx` (new), `frontend/src/App.js`,
  `frontend/src/components/admin/AdminGate.jsx`, plus `README.md`, `ROADMAP.md`, `WORKSPACE_STATE.md`,
  `RELAY_AUTOMATION_PLAN.md` and this file

**Why this was the piece worth adding.** The plan set written in AG-0085 gates every rung of the
automation ladder on a question the build cannot answer: *which named operator confirmed this ask*.
`ADMIN_TOKEN` is one secret for the whole desk, it writes `operator` on every event, it has to be reissued
for everybody when one device is lost, and nobody can be removed from it. On the shop side there was no
sign-in at all - a shop that loses its link has to telephone during business hours. So the first thing
built after the plan is the smallest thing that makes the plan measurable: an address that is already on
file becomes the credential.

**The shape, and why each part is this way.**

- `access_links` is the ask: an address, a SHA-256 of a 24-byte token, `expires_at` twenty minutes out,
  `used_at`. Rows survive use because "was this opened, and when" is a question worth answering. A second
  request from the same address within sixty seconds mints nothing, so a double tap is not a second email.
- `admin_sessions` is what a spent admin link becomes: a 12-hour session, `via="link"`, `last_seen_at`,
  `revoked_at`, cascading from `admin_users`. An emailed link is not a credential to keep - it sits in an
  inbox and gets forwarded - so it is spent on the spot for something with an ending. The account's own
  token is never in an email, and `adminauth.revoke` now ends every session in the same transaction.
- `adminauth.authenticate` accepts either kind and means the same thing to every caller, so no admin
  route, page or test needed to learn about sessions. Expired, spent, revoked and revoked-account all
  answer "not signed in", because telling them apart tells a stranger which one they hit.
- Shops get no row and no new token. `POST /api/access/shop` re-sends the link on file, because issuing a
  fresh one behind an email would kill the copy taped to the counter.
- The answer to both requests is byte-for-byte identical for a known address, an unknown address and an
  unparseable one. The one thing that does vary is whether this deployment can send mail at all, because
  inviting someone to wait for a message that cannot arrive is the single failure this page must not
  cause: with SMTP it says a link is on its way, on staging it says the mail goes to the log, and in
  production without SMTP it says nothing could be sent. Five requests per connection per fifteen minutes,
  ten bad verifies per ten minutes; both counters are in `access_api.py` and reset in the tests.
- `/access` does both jobs: it asks for the address, and it spends a `?token=` link on mount, saving the
  session through the existing `saveAdminSession` so every admin screen works unchanged. `AdminGate` now
  offers the link to anyone with no token, which is the actual locked-out path.

**What is honest about it.** The portal is not usable end to end on the hosted host yet, and the code says
so rather than pretending: with no SMTP, `emails.send` records the message `held`, the body is kept in
full, `GET /api/access/state` reports `can_email: false`, and the page prints that sentence where a
confirmation would go. The day SMTP is set, the same code delivers - there is no second build. That makes
`RELAY_AUTOMATION_PLAN.md` §9 decision 1 the switch, which is now written there.

- Commands run: `pip install -r requirements.txt`; `sudo apt-get install postgresql`; `alembic upgrade head`
  (applying `0016` then `0017`); `python3 seed.py --review-cities-only --with-demo-offers`;
  `python3 -m pytest -n 0 -q` with the fourteen CI deselects; `pytest tests/test_access_portal.py`;
  `pytest tests/test_checkpoint2_no_writes.py`; `corepack yarn install --frozen-lockfile`;
  `CI=true corepack yarn test --watchAll=false` (whole suite and the one file); `CI=false corepack yarn build`;
  `python3 -m py_compile`; `python3 scripts/agent_log_check.py`
- Tests: **backend 521 passed / 14 deselected** locally (PostgreSQL 18.7, `0017` applied) using the exact
  node ids from `.github/workflows/tests.yml`. Measured rather than assumed: the base commit `a6f639a`
  collects 525 tests and this branch collects 535, so the difference is exactly the 10 new portal tests and
  no existing test changed its result. `tests/test_access_portal.py` covers: the honest state, identical
  answers for known/unknown/malformed addresses, a link signing in once and then refusing, an expired link,
  session expiry and revocation, a shop being re-sent its existing link, the sixty-second dedupe, the
  per-connection ceiling, the no-mailbox sentence with the body still recorded, and a revoked account being
  unable to spend its link. **Frontend 279 passed across 27 suites** (274/26 before), and the production
  build compiles. CI has not run on this branch yet; the numbers above are local, which is why this entry
  names them as such
- Decisions / approvals: no new authorisation was requested - the portal was named in the request and the
  standing "application is approved" covers the additions. Three choices were made and are reversible:
  a shop gets a re-send rather than a new credential; a link is 20 minutes and a session 12 hours; the
  response never distinguishes a known address from an unknown one, including in its length
- Blockers / risks: **the branch is not merged**, so the portal is on no host and the hosted database is
  still `0016`; merging it applies `0017` automatically. **SMTP is still unset in production and
  `EMAIL_REPLY_TO` is still missing**, so a link is recorded `held` rather than delivered until Sam sets
  both - the page and `GET /api/access/state` say exactly that. Two smaller risks: the throttles are
  in-process like every other counter here, which is correct for a single-service deployment and wrong the
  day it runs with several workers; and `tests/test_checkpoint2_no_writes.py` asserts exact write-route
  lists, so any future public route must be added there in the same commit or CI fails by design
- Next action: merge `build/access-portal` (which applies `0017`), then set SMTP and `EMAIL_REPLY_TO`, then
  create the first owner account and check that `/access` emails a link that opens `/admin/desk`. After
  that, `RELAY_AUTOMATION_PLAN.md` slice A - the recheck row on the desk and an honest "gone" answer
- Snapshot updated: yes

### AG-0087 — 2026-12-09 17:40 UTC — The access portal is a pull request, and CI says so

- Agent / session: Perplexity Computer `/root`, this thread, after Sam asked that progress be logged and
  pushed as each task finishes so a successor can resume without duplicating work
- Branch / base / HEAD: `build/access-portal` at `e001c4d`, pushed; PR **#16** opened against `main`.
  `main` is still `a6f639a` and the hosted database is still at `0016`
- Checkpoint / authorisation: checkpoint 12, continuation of AG-0086. The request approved building, not
  deploying, so nothing was merged. Merging is Sam's word because it runs `alembic upgrade head` on the
  hosted database
- Scope claimed: log only. No code, migration, test or workflow changed in this commit
- Files changed: `AGENT_LOG.md`

**What CI proves.** `.github/workflows/tests.yml` runs only on pushes to `main` and on pull requests to it,
so a branch push alone produces no run; opening PR #16 is what put the branch in front of CI. Run
`48363356572` finished **success** on all three jobs: `backend` (the 14 by-design failures named and
deselected, migrations applied, preview seed), `frontend` (suite plus production build) and `log`
(`scripts/agent_log_check.py`). That confirms the local numbers in AG-0086 on a clean machine: 521 passed /
14 deselected backend, 279 frontend tests across 27 suites, build compiles.

**State a successor needs, in one place.** PR #16 is open, green and mergeable; nothing is queued behind it.
Merging applies `0017_access_links` and re-runs the seed (idempotent, and this migration adds no seed rows).
The portal then needs two environment variables - SMTP credentials and `EMAIL_REPLY_TO` - before a link can
reach an inbox; until then `/access` prints the honest sentence and `emails.send` records `held` with the
full body kept. Then the first owner account, then `RELAY_AUTOMATION_PLAN.md` slice A (the recheck row on
the desk, and an honest "gone" answer).
- Commands run: `git push -u origin build/access-portal`, `gh pr create`, `gh run list`, `gh run watch`,
  `gh run view 48363356572 --json status,conclusion,jobs`, `python3 scripts/agent_log_check.py`
- Tests: CI **green** on `e001c4d` - backend, frontend and log jobs all `success`. This is the first CI run
  for the branch; AG-0086's numbers were local, these are not
- Decisions / approvals: none taken. PR opened rather than merged - a merge here is a deploy and a
  migration, which needs Sam's explicit word
- Blockers / risks: the slice is finished but unshipped, so the portal exists only on the branch. If this
  session ends here, the resume point is PR #16: merge it, set SMTP and `EMAIL_REPLY_TO`, create the first
  owner, then slice A
- Next action: Sam merges PR #16 (or says not to), then SMTP, then the first owner account
- Snapshot updated: yes

### AG-0088 — 2026-12-09 17:50 UTC — The access portal is deployed at `0017`, and an unknown token gets its own sentence

- Agent / session: Perplexity Computer `/root`, this thread. Sam answered the merge question with "Merge it
  now", having been told that a merge to `main` deploys the Railway host and runs `alembic upgrade head`
  against the shared Supabase database
- Branch / base / HEAD: `main`, merged `ca1e8c9` (PR #16) and ended at this commit. `build/access-portal`
  deleted on merge
- Checkpoint / authorisation: checkpoint 12, the AG-0086 slice, now shipped. Authorisation was Sam's
  "Merge it now" for the deploy and the migration; the copy fix below was inside the same approved slice
- Scope claimed: merge and verification of the portal, plus one sentence corrected. No schema change, no
  route added or removed, no seed change, no frontend change
- Files changed: `backend/access.py` (one branch, one sentence), `backend/tests/test_access_portal.py` (one
  test), plus `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ROADMAP.md` and `README.md` state lines

**The merge and what it did.** PR #16 merged as `ca1e8c9`; the branch was deleted. Railway rebuilt `main`
and ran its own start command, so `0017_access_links` applied itself - no migration was run by hand. Measured
afterwards on `https://t4.up.railway.app`: `/api/health` returns `ok`, `database: connected`,
`migration_revision: "0017"`, `environment: "staging"`; `/access` serves 200; `GET /api/access/state` returns
`{"can_email": false, "transport": "console", "accounts": 0, "desk_open": false}` - which is the honest
picture, and exactly what the page prints. A `POST /api/access/admin` for an address nobody has returns the
preview sentence rather than a claim of delivery. The seed re-ran and changed nothing this migration touches:
`0017` creates two tables and adds no seed rows.

**The one correction.** The live check showed that a token we never issued answered "That link has already
been used", which is false and confusing - the usual cause is a link copied in halves. `access.confirm` now
tells the two apart: `link is None` is "That link is not valid. Ask for a fresh one." and a spent row is
still "That link has already been used." One new test pins the difference, and the sentence is deliberately
distinct because a person who half-copied a link should not go looking for who used it.

- Commands run: `gh pr merge 16 --merge --delete-branch`, `git checkout main`, `git pull`,
  `curl /api/health` (polled until `0017`), `curl /access`, `curl /api/access/state`,
  `curl -X POST /api/access/admin`, `curl -X POST /api/access/verify`, `python3 -m pytest -n 0 -q` with the
  fourteen CI deselects, `python3 scripts/agent_log_check.py`
- Tests: **backend 522 passed / 14 deselected** locally (one more than AG-0086 for the new test), frontend
  unchanged at 279 across 27 suites, `yarn build` compiles. CI: green on `6ee003d` (the branch's last
  commit) for backend, frontend and log; this commit's own run is the next thing to check, and the merge
  commit's deploy is the one measured above
- Decisions / approvals: the merge was Sam's explicit instruction. Nothing else was decided for him: SMTP is
  still unset and no owner account was created, because both need information only he has
- Blockers / risks: **the portal cannot deliver a link until `SMTP_*` and `EMAIL_REPLY_TO` are set** - it is
  deployed, honest and useless for its purpose until then, which is the state the page describes. `accounts:
  0` means `ADMIN_TOKEN` is still the only key to the desk. The two throttles are in-process, so they count
  per worker if this ever runs with several
- Next action: set `SMTP_HOST`/`SMTP_USER`/`SMTP_PASSWORD`/`EMAIL_FROM`/`EMAIL_REPLY_TO` on Railway, create the
  first owner account (`cd backend && python -m adminauth --name "Name" --role owner --email you@example.com`),
  then open `/access`, type that address and confirm the emailed link opens `/admin/desk`. After that,
  `RELAY_AUTOMATION_PLAN.md` slice A
- Snapshot updated: yes

### AG-0089 — 2026-12-09 22:40 UTC — Slice A: the recheck row on the desk, and an honest "gone" answer

- Agent / session: Perplexity Computer `/root`, this thread, on Sam's "Start slice A: put the recheck row on
  the desk and an honest gone answer". Standing authority from the same thread: "if you discover pieces that
  can be added to elevate it, application is approved"
- Branch / base / HEAD: `build/slice-a` from `191ecdc` (main), ended at this commit. Nothing merged, nothing
  deployed, no migration run
- Checkpoint / authorisation: checkpoint 9 (the desk) plus `RELAY_AUTOMATION_PLAN.md` Slice A, which AG-0085
  recorded and Sam approved by asking for it by name. The two defects are G2 and G3 in that plan's table
- Scope claimed: `backend/relay.py`, `backend/desk.py`, `backend/shop_reply.py`, `backend/notifications.py`
  (one sentence), two new backend test files, `frontend/src/pages/AdminDeskPage.jsx` and its test, and the
  documents that described the old behaviour. Deliberately left alone: `routing.py`'s ranking (reused, not
  rewritten), `tests/test_checkpoint2_no_writes.py` (no route was added), the quote page (the driver still
  sees no alternatives of their own - that is Slice D), the schema (no migration), and the seed
- Files changed: `backend/relay.py` (`_aware`, `CLOSED_STATUSES`, `GONE_ALTERNATIVES`, `_recheck`,
  `_gone`, `_awaiting_shop(..., skip=...)`, two counts, two list keys, recheck first and gone third in
  `next_action`), `backend/desk.py` (two counts, two lists, recheck and gone ahead of receipts in the
  headline), `backend/shop_reply.py` (one hint), `backend/notifications.py` (one driver sentence),
  `backend/tests/test_checkpoint9_desk_recheck.py` (new, 11 tests),
  `backend/tests/test_checkpoint9_desk_gone.py` (new, 9 tests), `frontend/src/pages/AdminDeskPage.jsx`
  (two sections, two count tiles), `frontend/src/pages/AdminDeskPage.test.jsx` (+3 tests, fixture), plus
  `ROADMAP.md`, `WORKSPACE_STATE.md`, `RELAY_AUTOMATION_PLAN.md`, `OPERATOR_DESK.md`, `README.md` and this
  log

**G2, the recheck row.** `quotes.request_recheck` stamps `lead.recheck_requested_at`, writes the event and
emails the desk. Until today the field was read only by the quote page and the lead panel: `relay._waiting`
selects `status == "new"` with no shop assigned, and a recheck lead is already quoted, so the warmest
signal in the funnel appeared on no list an operator works from. `relay._recheck()` is a third list: leads
with a request that has not been answered by a newer confirmation, a newer sent quote or an acceptance,
carrying the reference, the set, the shop, the price and the minutes the driver has waited. It leads
`next_action` ("Re-check T4T-4870 at 205/55R16 for Mountain Tire Centre: the driver asked 540 minutes
ago."), it is the first section on `Today`, and it owns the headline. The tests pin the three ways it
leaves - a fresh quote, a second confirmation, a booking - because a row that stays after the work is done
teaches the operator to ignore the section.

**G3, the honest gone.** The shop's page said "the driver gets the closest alternatives" and the driver's
confirmation email said "we'll send the closest alternatives", and no code produced any: the answer was
recorded, the lead kept its assignment, and the chase list rang a shop that had already said no.
`relay._gone()` reuses `routing.candidates` - already ranked, already aware of sizes and near misses - and
returns up to three alternatives with the shop that said no filtered out, exact matches first. The desk row
names the shop that said no, its note, the minutes since, and each alternative with its price and the
reason it is a near miss; one link opens the lead to ask the next shop. `_awaiting_shop` takes a `skip`
set so those leads leave the chase list the moment the answer lands. When nothing else in the city is
priced the row says so and the work is a call - the honest answer, not an invented list. Both copy lines
were rewritten to what one operator action keeps: the shop reads "We stop asking about this one. No reply
needed." and the driver reads "we'll come back with the closest alternatives we can confirm".

- Commands run: `python3 -m pytest -n 0 -q tests/test_checkpoint9_desk_recheck.py tests/test_checkpoint9_desk_gone.py`
  (11 + 9 passed after two fixes below), the full backend suite with the fourteen CI deselects,
  `CI=true corepack yarn test --watchAll=false`, `CI=false corepack yarn build`,
  `python3 scripts/agent_log_check.py`, `git push`
- Tests: **backend 539 passed / 14 deselected** (522 before this slice, +17), the fourteen deselects being
  the named checkpoint0/1 set and unchanged; **frontend 282 passed across 27 suites** (279 before, +3);
  `yarn build` compiles. `tests/test_checkpoint2_no_writes.py` untouched and passing, because no route was
  added. Two failures were found and fixed while writing the tests: `shop_confirmation` stores
  `recorded_at` as a JSON string, so `_aware` now parses strings as well as datetimes; and the desk headline
  fell through to the receipts sentence when a gone row existed, which would have printed "No driver is
  waiting" with a driver on the screen - gone now outranks receipts there
- Decisions / approvals: Sam's instruction, taken literally - one slice, the two defects, nothing else.
  No schema change, so no migration and no deployment risk beyond the usual merge. The driver's quote page
  was left without alternatives on purpose: the promise is kept through one operator action, and the copy
  now says exactly that, which is cheaper and more honest than a page that cannot quote. Automation of the
  next ask remains gated on §5.2, untouched
- Blockers / risks: the branch is unshipped, so the host still runs the old desk. The gone row's
  alternatives are only as good as the offers: a city with one priced shop produces an empty list and a
  call, which is stated rather than hidden. `_gone` and `_recheck` each add one query per queue read, both
  bounded by `MAX_ITEMS`. A lead whose shop answered "gone" and then had a *second* shop confirm needs
  nothing from this slice, but a lead that answers "alternative" (a near miss, recorded as
  `shop_confirmation`) is still not on the desk - that is G-something in the plan, not this slice
- Next action: open the PR against `main`, watch CI (backend, frontend, log), then ask Sam for the word to
  merge - merging deploys, and this slice needs no migration
- Snapshot updated: yes

### AG-0090 — 2026-12-10 00:35 UTC — The relay in one test, and the mailbox as a screen

- Agent / session: Perplexity Computer `/root`, on Sam's instruction in the working thread
- Branch / base / HEAD: `build/email-settings`, cut from `main` at `b130905` (the PR #17 merge of
  AG-0089). One commit, pushed with this entry
- Checkpoint / authorisation: checkpoint 8 and 11 territory (the relay, the desk, the shop's page) plus
  a new owner-only settings surface. Sam asked for exactly this in the thread - "work through use of the
  admin from login all the way to test all features that allow for the use case medium relay to the shop
  and back to user to make sure the wiring is sound and working. for any email setups create the setup /
  settings input". Read-only against the hosted Supabase project; no deployment, no hosted migration, no
  tag, no force-push, no secret in a file or a commit
- Scope claimed: (1) one end-to-end test of the relay, request to receipt; (2) a DB-backed email settings
  layer, its three owner-only routes and its screen; (3) a hop-by-hop audit document. Not in scope: the
  quote page's own alternatives (AG-0089's remaining item), SMS, automation gates in
  `RELAY_AUTOMATION_PLAN.md` section 5
- Files changed: `backend/models.py` (`EmailSettings`, one row, `id = 1`, transport CHECK);
  `backend/alembic/versions/0018_email_settings.py` (new, down_revision `0017`, no seed row);
  `backend/email_settings.py` (new: 15-second cache, saved value first and the
  environment second, `value`, `saved_value`, `port`, `use_tls`, `has_password`, `can_deliver`, `source_of`,
  `normalize`, `update`, `serialize`, `_audience`, `send_test`, `SettingsError`); `backend/notifications.py`
  (`transport_name`, `operator_email`, `email_from`, `email_reply_to`, `public_app_url` and the SMTP block
  now read through `email_settings`); `backend/emails.py` (one new kind, `settings_test`, audience
  `admin`); `backend/admin_api.py` (`GET/PUT /api/admin/settings/email`,
  `POST /api/admin/settings/email/test`, `_settings_error`, all `require_owner`);
  `backend/tests/test_settings_email.py` (new, 14 tests); `backend/tests/test_relay_end_to_end.py` (new,
  3 tests); `backend/tests/test_checkpoint2_no_writes.py` (two allow-list entries with their reason);
  `frontend/src/lib/settingsApi.js` (new); `frontend/src/pages/AdminSettingsPage.jsx` (new);
  `frontend/src/pages/AdminSettingsPage.test.jsx` (new, 6 tests); `frontend/src/App.js` (the route behind
  `<AdminGate role="owner">`); `frontend/src/components/admin/AdminNav.jsx` and its test (the seventh
  link, owner-only, "Email"); `RELAY_WIRING_AUDIT.md` (new); `README.md`, `ROADMAP.md`,
  `WORKSPACE_STATE.md` and this log
- Commands run: `python -m alembic upgrade head` against a local PostgreSQL 16.16;
  `python -m pytest -n 0 -q` with the fourteen `--deselect` nodes copied from
  `.github/workflows/tests.yml`; `python -m pytest -n 0 -q tests/test_relay_end_to_end.py`;
  `python -m pytest -n 0 -q tests/test_settings_email.py`; `CI=true corepack yarn test --watchAll=false`;
  `CI=false corepack yarn build`; `python3 scripts/agent_log_check.py`; read-only SQL against the hosted
  Supabase project (`alembic_version`, `shops`, `shop_offers`, `leads`, `quotes`, `email_messages`,
  `admin_users`, `installs`)
- Tests: **backend 556 passed / 14 by-design deselected** (539 before: +14 settings, +3 end to end);
  **frontend 288 passed across 28 suites** (282 before: +6); `yarn build` compiles. The end-to-end test
  walks `POST /api/public/leads` -> desk queue -> `assign` -> `ask` -> `POST /api/public/shop-reply/{token}`
  "confirmed" -> the automatic quote and its email -> `POST /api/public/quotes/{token}/accept` -> booking
  from `lead.shop_confirmation["appointment_at"]` -> `visit` with `came: true` -> the shop's receipt
  showing one install and `owed_cents = 4000`. Two assertions were wrong on the first run and fixed:
  the public request response carries no id (look the lead up by `idempotency_key`), and
  `receipt["installs"]` is a count with the money under `receipt["referral"]`, not a block
- Decisions / approvals: (a) `email_settings` is a single row rather than a key/value table, because
  there is exactly one mailbox and a row makes the "what is configured" question one read. (b) A saved
  value wins over the environment, a blank field returns that setting to the environment, and `auto`
  reproduces the previous behaviour exactly - so an operator can undo a change without a deploy. (c) The
  password is write-only: blank keeps it, `clear_password: true` removes it, and no response ever carries
  it. (d) The test-send goes through `emails.send` as a real kind instead of a bespoke SMTP probe, so what
  the desk proves is what the product does. (e) Owner-only, because the form edits credentials and the
  address the whole desk is written to. (f) The two new write routes went on the
  `test_checkpoint2_no_writes.py` allow-list with a reason rather than around it - that file is the
  guardrail, not an obstacle
- Blockers / risks: **the hosted project cannot email a shop today.** All four shops there have
  `email = null`, so `routing.send_alert` refuses every ask with its "add an email address, or record a
  phone call" 409. The new screen counts it ("0 of 4 shops have an address"); filling it in is a
  `PATCH /api/admin/shops/{id}` edit. `0018` is local only - merging this branch applies it to the hosted
  database through `backend/railway.json`'s `alembic upgrade head`, which is why the branch is unmerged.
  The settings cache is process-wide and 15 seconds long, so a save is visible to the next request rather
  than instant in a second worker; the tests reset it around each case. The live host has zero named
  accounts, so `/api/admin/me` still resolves the shared token to "shared token", owner
- Next action: open the PR against `main`, watch CI (backend, frontend, log), then ask Sam for the word
  to merge - and, separately, for the shop email addresses, since without them no ask can leave the
  building even with a perfect mailbox
- Snapshot updated: yes

### AG-0091 — 2026-12-09 18:40 UTC — Merged, deployed, `0018` applied

- Agent / session: Perplexity Computer `/root`, on Sam's "merge . approved." in the working thread
- Branch / base / HEAD: `main` at `a90f276` (the PR #18 merge of `564b7fc`), level with `origin/main`
- Checkpoint / authorisation: Sam gave explicit merge approval for PR #18 in the thread. Merging deploys,
  and this branch carries `0018`, so the merge itself is the authorisation to apply it to the hosted
  database - the same route PR #14 took
- Scope claimed: merge PR #18, verify the deploy and the migration on the host, correct the snapshot.
  Nothing else is touched in this entry
- Files changed: `AGENT_LOG.md` only (the branch is deleted after the merge)
- Commands run: `gh pr merge 18 --merge`, `git pull --ff-only`, `curl -s https://t4.up.railway.app/api/health`
  (four times, twenty seconds apart), one read-only `select count(*) from email_settings` against the
  hosted project
- Tests: no code changed, so the suites are AG-0090's, already green in CI on the merged commit
  (backend, frontend and log all passed on the PR). Verified instead: `/api/health` went `0017` -> one
  502 during the redeploy -> `0018` with `database: connected`; `email_settings` exists on the hosted
  database with **0 rows**, which is the designed first state (nothing saved means every setting falls
  back to the environment, exactly as before)
- Decisions / approvals: merge strategy `--merge`, matching PRs #10-#17, so the slice stays one readable
  commit. Branch `build/email-settings` is deleted after the merge
- Blockers / risks: the live mailbox is still unconfigured and still unreachable for shops (no shop has
  an address). The 502 during a Railway redeploy is the known blip `uptime.yml` retries through; it was
  not a lasting failure. The shared token remains the only key on the host, since there are still zero
  named accounts
- Next action: walk the shop's experience end to end as if it had been onboarded - intake link, the first
  ten minutes, prices, the ask, the reply, the receipt - and record what breaks
- Snapshot updated: yes

### AG-0092 — 2026-12-09 19:10 UTC — The shop's journey walked end to end, and three silences closed

- Agent / session: Perplexity Computer `/root`, on Sam's "then continue to testing the shops experience
  fully from login and use as if it has been onboarded"
- Branch / base / HEAD: `main` at `a2709b9` (AG-0091's log commit), level with `origin/main` before this
  entry
- Checkpoint / authorisation: 7 onward. Read-only against the hosted project; nothing deployed, nothing
  migrated there. Fixes here are ordinary code changes inside the already-approved shop-onboarding scope,
  and the first of them is a defect in code that is already live
- Scope claimed: walk the shop's whole experience - the welcome link, the four beats, its own prices, the
  weekly tap, the ask, the reply, the receipt, "send me my link again" - in one test and in a real browser,
  then fix what the walk found. `test_relay_end_to_end.py` covers the same loop from the driver's side;
  this one sits where the shop does
- Files changed: `backend/tests/test_shop_journey_end_to_end.py` (new, 3 tests, no stubs except
  `NOTIFY_TRANSPORT=console`), `backend/offers.py` (`has_live_price`), `backend/tests/test_checkpoint11_shop_onboarding.py`
  (one assertion corrected, see below), `frontend/src/pages/ShopStartPage.jsx` (+`ShopStartPage.test.jsx`
  +3 tests), `AGENT_LOG.md`, `ROADMAP.md`, `WORKSPACE_STATE.md`
- Commands run: `pytest -n 0 -q tests/test_shop_journey_end_to_end.py` (3 passed);
  `pytest -n 0 -q $(14 CI deselects)` -> **559 passed, 14 deselected**; `CI=true yarn test --watchAll=false`
  -> **291 passed across 28 suites**; `CI=false yarn build` compiles; then a local `uvicorn` + the built
  bundle, walked in a browser: the link opens, beat 1 saves the profile and the numbers, beat 2 puts up a
  price, beat 3 says "Nothing needed a tap this week.", beat 4 shows $8,640 of work a month, the prices
  page shows "1 of 1 prices are showing to drivers" and "Michelin · new · winter", and
  `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16&tire_type=winter` returns it
- Defects found and fixed (each one silent in production, none of them caught by 559 tests):
  1. **A shop's first price never went live.** `offers.has_live_price` iterated `shop.offers`, the
     relationship loaded when the request started, so the one request that had just inserted the price
     saw an empty collection, `maybe_activate` returned False, and the shop stayed `onboarding` with its
     price saved and invisible. The shop's own screen was told "That is your first price, and it is saved."
     - honest, and not what the four beats had promised one screen earlier. Now a database query on
     `ShopOffer` (active, priced, unexpired, fresh), so the caller sees the row it just wrote.
     `test_checkpoint11_shop_onboarding.py::test_a_shop_signed_this_way_can_actually_be_seen_by_a_driver`
     had asserted the old behaviour ("still onboarding after the first price, an operator flips it") and
     was passing *because* of the bug; it now asserts the documented behaviour - the first fresh price,
     an address and a capacity are what make a listing real (`offers.maybe_activate`, AG-0047) - and that
     the operator can still pause the shop back down. No other test's intent was changed
  2. **A finished shop was told it had not finished.** `intake.ONBOARDING_LAST_STEP` is 5 and the shop's
     page hides its setup banner below 5, but the four beats only ever numbered 1 to 4, so nothing wrote 5
     and the banner sat over a live shop forever. Reaching the last beat is now recorded as step 5, once,
     and failing to record it costs nothing
  3. **The first price was live and unfindable.** Beat 2 sent no `tire_type`, so the offer stored
     `unknown`: the shop's own card read "type not set", and a driver who filters for all-season or winter
     never matched it. Beat 2 now offers the same five types as the prices page, defaulting to all-season.
     Verified end to end: a winter price posted through the form is returned by the public query filtered
     on `tire_type=winter`
- Tests: backend **559 passed / 14 by-design deselected** (556 before: +3 journey tests); frontend
  **291 passed across 28 suites** (288 before: +3); production build compiles. One caution for the next
  agent: the 17 failures seen mid-slice were the two shops this walkthrough created in the *local*
  database, not code - `test_offers.py` and `test_scenario_open_city.py` assert on exactly the size a
  walkthrough price occupies. Delete the walkthrough shops (`slug like 'walk-%'`) before running the suite
- Decisions / approvals: (a) `has_live_price` asks the database rather than trusting a collection, because
  the caller that matters most holds a stale one; the alternative - refreshing the relation at five call
  sites - leaves the same trap for the sixth. (b) The stale checkpoint-11 assertion is corrected in the
  same commit as the fix, with the reason in its docstring, rather than deleted or skipped: the test's
  purpose (the shop must be visible to a driver) is unchanged, only the obsolete intermediate state is.
  (c) Step 5 is written when the last beat renders, not on a button, because a shop that closes the tab
  after reading the last beat has still finished. (d) The tire type is a visible field, not a silent
  default of `all_season`, because a winter-only shop is a real shop in Hamilton in December
- Blockers / risks: the hosted host still cannot email any shop - all four shops there have
  `email = null`, so `routing.send_alert` refuses every ask with its 409. That is unchanged by this entry
  and is the one thing standing between the product and a live relay. The walkthrough ran against a local
  database and a local build; nothing here has been exercised on Railway, and no hosted shop token was
  read for it
- Next action: on the host, fill in one shop's email address (`PATCH /api/admin/shops/{id}`) and configure
  the mailbox at `/admin/settings`, then walk the shop's weekly loop there - ask, reply, receipt - which
  is the only hop that has never run against the deployed host
- Snapshot updated: yes

### AG-0093 — 2026-12-09 18:50 UTC — PR #19 merged and deployed; the shop's first price is live on the host

- Agent / session: Perplexity Computer `/root`, on Sam's "if it allows for better understanding during
  tests, yes merge is approved"
- Branch / base / HEAD: `main` at `991f811` (the PR #19 merge of `d663d3d`), level with `origin/main`
- Checkpoint / authorisation: Sam gave explicit merge approval for PR #19 in the thread. The branch
  carries no migration, so merging deploys code only; the hosted database stays at `0018`
- Scope claimed: merge PR #19, verify the deploy actually carries the shop fix, and record the state.
  No new code in this entry
- Files changed: `AGENT_LOG.md` only (the branch is deleted after the merge)
- Commands run: `gh pr merge 19 --merge`, `git checkout main && git pull --ff-only`, six
  `curl -s https://t4.up.railway.app/api/health` twenty seconds apart, `curl` for the deployed bundle and
  three read-only hosted requests
- Tests: no code changed, so the suites are AG-0092's, already green in CI on the merged commit (backend,
  frontend and log all passed on the PR). Verified instead: `/api/health` stayed `0018` with
  `database: connected` through the redeploy, with no 502 this time; the served bundle
  (`/static/js/main.0258f31c.js`) contains `shop-start-type`, which only exists in the merged frontend, so
  the deploy is the new code and not a cached build; `GET /api/shop/not-a-real-token` answers
  `404 {"detail": "That link is not valid. Ask us for a new one."}`, and `/shop/not-a-real-token` serves
  the app shell with 200; `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16` returns
  the same five demo results as before
- Decisions / approvals: merge strategy `--merge`, matching PRs #10-#19. Branch
  `fix/shop-journey-silences` is deleted after the merge
- Blockers / risks: the shop-side loop still cannot be walked *on the host*. Two reasons, both outside
  this session: no shop there has an email address (so `routing.send_alert` refuses every ask), and the
  desk key is not available here, so no shop token can be issued or read. The 404 copy on the host says
  "Ask us for a new one" where one test fixture says "fresh"; the host is the source of truth and the
  fixture is only a mock string, so nothing is changed for it
- Next action: on the host, set one shop's email (`PATCH /api/admin/shops/{id}`) and configure the mailbox
  at `/admin/settings`, then walk ask -> shop reply -> receipt there, which is the one hop that has never
  run against the deployed host; or hand this session the desk key and it can do the walkthrough itself
- Snapshot updated: yes

### AG-0094 — 2026-12-09 19:20 UTC — The onboarded shop's prices page, walked hour by hour, and two false sentences removed

- Agent / session: Perplexity Computer `/root`, continuing Sam's standing instruction to "test the shops
  experience fully from login and use as if it has been onboarded"
- Branch / base / HEAD: `fix/shop-page-honest-copy`, cut from `main` at `4a9b829` (AG-0093)
- Checkpoint / authorisation: CP7 build scope as approved. Front-end copy only; no migration, so a merge
  deploys code only and leaves the hosted database at `0018`
- Scope claimed: walk the prices page of a shop that has finished onboarding, the way a real owner uses
  it once a week, and fix what the page says that is not true. No new features
- Files changed: `frontend/src/pages/ShopPage.jsx` (the showing line, the change-price helper),
  `frontend/src/pages/ShopPage.test.jsx` (+2 tests), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `CI=false corepack yarn build`; `STATIC_DIR=... ADMIN_TOKEN=... NOTIFY_TRANSPORT=console
  /tmp/py311/bin/python -m uvicorn server:app --port 8001` and a browser against `127.0.0.1:8001`; a
  local shop created through the four beats and left to lapse; `CI=true corepack yarn test --watchAll=false`
  (293 passed, 28 suites); the backend suite with the fourteen CI deselects (559 passed, 14 deselected);
  `python3 scripts/agent_log_check.py`
- Tests: frontend **293 passed across 28 suites** (291 before, +2). Backend **559 passed / 14 by-design
  deselected**, unchanged - no backend file was touched. The two new tests are written against the
  sentences, not the markup: one asserts the visibility line does *not* contain "Your prices are showing
  to drivers" when `summary.live` is 0 and does contain "Nothing is showing to drivers right now", the
  other asserts the change card does not contain "goes to us to check before it shows". The full backend
  run needs the walkthrough shop deleted first: leftover `walk-%` shops broke 17 unrelated tests once
  already, so the entry records the deletion as part of the run
- What the walk actually showed, in order, on a shop named Barton Auto & Tire with two prices:
  "Confirmed for this week." on a tile tap; "Price updated and showing to drivers." on a change from
  $1,200 to $1,180 (inside the band, so it published itself); "Price updated. That is a big jump from
  your last price, so we will check it before it shows." on a change to $1,900 (outside the band);
  "Waiting for us to publish it." on the card afterwards, with "Nothing is showing to drivers right now."
  in the header; "Taken off the site." on pause; and "Waiting for us to publish it." on a new size added
  from the form (225/45R17, Continental, $720, all season), which lands in Drafts and paused under the
  "2 of 4 prices used" listing counter. Every button did what it said. Nothing threw, nothing hung, and a
  reload showed the same state, so the writes stick
- Defects fixed:
  1. The page rendered "Your prices are showing to drivers. This listing went live on the day you
     confirmed your first price." whenever the shop was structurally visible - an address, a capacity, an
     active status - even when `summary.live` was 0 and every card underneath said "Hidden until you
     confirm this price for this week". Two facts, one sentence, and the sentence was the wrong one. It
     now only claims showing when `summary.live > 0`, and otherwise says either "Nothing is showing to
     drivers right now, because no price has been confirmed this week. One tap below brings them back."
     (when there is something to tap) or "Nothing is showing to drivers right now."
  2. The change-price helper read "A new price goes to us to check before it shows - the current price
     stays up until then." That is true of a big jump and false of a small one: `intake` publishes a
     change inside `PRICE_SELF_PUBLISH_BAND` immediately, so a shop was told its price would wait and
     then watched it appear. It now reads "A small change goes up straight away. A big jump we check
     first, because a misplaced decimal is a promise."
- Decisions / approvals: the two facts are said separately rather than one sentence trying to cover both,
  because "the shop exists" and "a price is up" are different questions and the page was answering the
  first while asking the second. The big-jump behaviour itself is **not** changed - see the risk below
- Blockers / risks: the big jump has a cost worth naming for Sam. A change outside the band sets the same
  row to `draft`, so the shop loses its *live* price while the jump is reviewed: the header drops to
  "0 of 3 prices are showing" and the tile reads "Waiting for us to publish it." until an operator
  approves. That protects a driver from a misplaced decimal, and it also means one typo takes a shop off
  the site for a day. Reported here, not changed, because the band and the draft-on-outside rule are
  pinned behaviour with tests behind them and a fix is a product decision (a cap on the absolute change,
  or keeping the old price live while the new one waits, are the two obvious ones). Unchanged and still
  blocking a *hosted* walkthrough: no shop on the host has an email address, and the desk key is not in
  this session
- Next action: on the host, set one shop's email (`PATCH /api/admin/shops/{id}`) and configure the
  mailbox at `/admin/settings`, then walk ask -> shop reply -> receipt there; or hand this session the
  desk key and it will walk the hosted shop loop itself. The prices page, the onboarding beats and the
  first price are now exercised end to end locally
- Snapshot updated: yes

### AG-0095 — 2026-12-09 19:05 UTC — PR #20 merged and deployed; the prices page stops overclaiming

- Agent / session: Perplexity Computer `/root`, on Sam's "Yes, merge #20" in the thread
- Branch / base / HEAD: `main` at `4054c34` (the PR #20 merge of `721da0b`), level with `origin/main`
- Checkpoint / authorisation: Sam gave explicit merge approval for PR #20 in the thread. The branch
  carries no migration, so the merge deployed code only; the hosted database stays at `0018`
- Scope claimed: merge PR #20, verify the deploy actually carries the new sentences, record the state. No
  new code in this entry
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr merge 20 --merge --delete-branch`, `git checkout main && git pull --ff-only`,
  `gh pr view 20 --json state,mergeable,statusCheckRollup`, twelve `curl` rounds against
  `https://t4.up.railway.app/api/health` twenty seconds apart, and `grep` for five sentences in the served
  bundle
- Tests: no code changed in this entry. The branch was green in CI before the merge (three jobs:
  backend, frontend, log) and both suites ran locally on it before the PR: frontend **293 passed across 28
  suites**, backend **559 passed / 14 by-design deselected**
- Verification on the host: the served bundle moved from `main.0258f31c.js` to `main.17c60a78.js`; it
  contains "A small change goes up straight away", "because a misplaced decimal is a promise" and
  "because no price has been confirmed this week", and no longer contains "goes to us to check before it
  shows" (0 occurrences). "Your prices are showing to drivers" is still present once, which is correct -
  it is the branch taken when something is live. `/api/health` reported `0018` with
  `database: connected` throughout; one round answered 502 mid-redeploy and the next was healthy, the
  usual single blip. `/shop/not-a-real-token` serves 200 and `GET /api/shop/not-a-real-token` answers
  `404 {"detail": "That link is not valid. Ask us for a new one."}`
- Decisions / approvals: merge strategy `--merge`, matching PRs #10-#20. Branch
  `fix/shop-page-honest-copy` is deleted after the merge
- Blockers / risks: unchanged. No shop on the host has an email address, so `routing.send_alert` refuses
  every ask, and the desk key is not in this session, so no shop token can be issued or read here. The
  big-jump trade-off named in AG-0094 (a change outside `PRICE_SELF_PUBLISH_BAND` takes a shop's live
  price off the site until an operator approves) is still a product question for Sam, not a defect
- Next action: on the host, set one shop's email (`PATCH /api/admin/shops/{id}`) and configure the
  mailbox at `/admin/settings`, then walk ask -> shop reply -> receipt there, which is the only hop that
  has never run against the deployed host; or hand this session the desk key
- Snapshot updated: yes

### AG-0096 — 2026-12-09 19:50 UTC — The self-publish band becomes a shape, not a flat percentage

- Agent / session: Perplexity Computer `/root`, on Sam's "if the 30 % doesn't make sense set logical
  parameters. make sure the repository is up to date and logs are as well"
- Branch / base / HEAD: `build/price-band`, cut from `main` at `6d701c8` (AG-0095)
- Checkpoint / authorisation: CP7 build scope as approved; the parameter change itself was asked for by
  Sam in the thread. No migration, so merging deploys code only and leaves the hosted database at `0018`
- Scope claimed: the self-publish band and the sentences that describe it. Nothing else about pricing,
  review or the operator queue
- Files changed: `backend/intake.py` (three constants and `inside_publish_band`, the call site, the held
  message), `backend/tests/test_shop_journey_end_to_end.py` (+2 tests),
  `backend/tests/test_checkpoint9_shop_intake.py` (comment corrected), `frontend/src/pages/ShopPage.jsx`
  and `ShopStartPage.jsx` (the change-price lines), `frontend/src/pages/ShopPage.test.jsx` (assertion
  follows the new sentence), `ROADMAP.md`, `ONBOARDING_BUILD_PLAN.md`, `RELAY_AUTOMATION_PLAN.md`,
  `PROPOSAL_SHOP_NUDGES.md`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `cd backend && /tmp/py311/bin/python -m pytest -n 0 -q tests/test_shop_journey_end_to_end.py`
  (5 passed), then the full backend suite with the fourteen CI deselects (561 passed, 14 deselected);
  `CI=true corepack yarn test --watchAll=false` (293 passed, 28 suites); `CI=false corepack yarn build`;
  `python3 scripts/agent_log_check.py`
- Tests: backend **561 passed / 14 by-design deselected** (559 before, +2). Frontend **293 across 28
  suites** (unchanged count; one assertion follows the new sentence). Build compiles. The new tests are
  `test_the_publish_band_has_a_floor_and_a_ceiling_not_only_a_percentage` (asserts the three constants and
  eight cases: $99 -> $124 publishes as a rounding, $99 -> $125 does not, 20% boundary in both
  directions, $300 exactly at $2,000 but not $301, 20% of $2,400 held because it is $480, a dropped
  decimal in both directions held, and no previous price held) and
  `test_a_cheap_pair_may_move_twenty_percent_but_an_expensive_set_may_not` (the wiring: $200 -> $240
  publishes, $2,400 -> $2,880 waits, through the real route)
- Why the 30% did not make sense: one percentage is the wrong shape at both ends of a price list. 30% of a
  $1,200 set of four is a $360 swing that reached drivers unread; 30% of a $99 pair is $30, which is a
  rounding, so the cheap listing was policed by a number too small to matter and the expensive one by a
  number too large to be safe. The band is now: publish when the change is at most $25 (a rounding,
  whatever the percentage), or at most both 20% and $300 (the largest swing that is still the same set of
  tires). Both directions, because an extra zero and a dropped decimal are both promises a shop cannot
  keep
- Copy: the held-change message is "Price updated. That is a big change from your last price, so we will
  check it before it shows." - "jump" was wrong for a large cut. The prices page and beat three now say
  "Most changes go up straight away. One big enough to look like a misplaced decimal waits for a person
  to check it first." Neither states the numbers, because the answer to any given change comes back in
  the response immediately and a number in copy would drift from the constant
- Decisions / approvals: the constants keep the existing name `PRICE_SELF_PUBLISH_BAND` for the
  percentage so the plans, the proposals and this log keep pointing at one identifier, with the floor and
  ceiling beside it. The out-of-band behaviour is unchanged: the change still lands as `draft` and the
  shop's live price still comes off the site until an operator approves, which AG-0094 raised as a
  product question and Sam has not answered - this entry only makes the boundary sane
- Blockers / risks: with a $300 ceiling, a shop whose set of four is above $1,500 will hit the ceiling
  before it hits 20%. That is the intent - $300 is the most a shop should promise unread - but it does
  mean expensive listings see the review queue more often than mid-priced ones. If that turns out to be
  wrong the ceiling is one constant and one test. Separately: no shop on the host has an email address
  and the desk key is not in this session, so the hosted weekly loop is still unwalkable
- Next action: on the host, set one shop's email (`PATCH /api/admin/shops/{id}`) and configure the
  mailbox at `/admin/settings`, then walk ask -> shop reply -> receipt there
- Snapshot updated: yes

### AG-0097 — 2026-12-09 19:40 UTC — PR #21 merged and deployed; the band on the host is 20% / $25 / $300

- Agent / session: Perplexity Computer `/root`, on Sam's "Yes, merge #21"
- Branch / base / HEAD: `main` at `2f18a5d` (the PR #21 merge of `0d1f016`), level with `origin/main`
- Checkpoint / authorisation: explicit merge approval from Sam in the thread. No migration in the branch,
  so the merge deployed code only; the hosted database stays at `0018`
- Scope claimed: merge PR #21, verify the deploy carries the new rule and the new copy, record the state
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr merge 21 --merge --delete-branch`, `git checkout main && git pull --ff-only`,
  twelve `curl` rounds against the host twenty seconds apart, `grep` for three sentences in the served
  bundle, and two read-only hosted requests
- Tests: no code changed here. The branch was green in CI before the merge (backend, frontend and log all
  `SUCCESS`) and both suites ran locally on it: backend **561 passed / 14 by-design deselected**,
  frontend **293 passed across 28 suites**
- Verification on the host: the served bundle moved from `main.17c60a78.js` to `main.71a56baf.js`; it
  contains "Most changes go up straight away" and neither "A small change goes up straight away" nor
  "and a big jump we check first" (0 each), so the deploy is this code and not a cached build.
  `/api/health` reported `0018` with `database: connected` on every round after one 502 mid-redeploy.
  `/shop/not-a-real-token` serves 200, `GET /api/shop/not-a-real-token` answers its own 404 sentence, and
  `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16` still returns results
- Decisions / approvals: merge strategy `--merge`, matching PRs #10-#21. Branch `build/price-band` is
  deleted after the merge. The server-side rule cannot be exercised from outside without a shop token, so
  the deployed behaviour is verified by the code path and its tests rather than by a live request; that is
  stated rather than implied
- Blockers / risks: unchanged - no shop on the host has an email address and the desk key is not in this
  session, so the hosted weekly loop is still unwalkable. The out-of-band change still lands as `draft`
  and still takes the shop's live price off the site until an operator approves; that remains the one
  open product question from AG-0094
- Next action: on the host, set one shop's email (`PATCH /api/admin/shops/{id}`) and configure the
  mailbox at `/admin/settings`, then walk ask -> shop reply -> receipt there
- Snapshot updated: yes

### AG-0098 — 2026-12-09 20:05 UTC — Documentation sync: the snapshot and the baseline tell the next agent the truth

- Agent / session: Perplexity Computer `/root`, on Sam's "is everything logged for the following agent in
  the repo"
- Branch / base / HEAD: `main` at `2aa23e1` (AG-0097), level with `origin/main`
- Checkpoint / authorisation: documentation only, CP7 build scope as approved. No code, no deploy
- Scope claimed: read the repo the way a new agent would and correct every block that described an older
  state. Nothing else
- Files changed: `AGENT_LOG.md` (Status Snapshot's static bullets and this entry), `WORKSPACE_STATE.md`
  (current baseline and handoff)
- Commands run: `git fetch --prune`, `git status -sb`, `git log --oneline -4`, `git branch -vv`,
  `git branch -r`, `gh pr list --state open`, `python3 scripts/agent_log_check.py`, and `grep` for stale
  counts across the markdown
- Tests: none run in this entry, and none should be inferred from it. The counts quoted are AG-0097's:
  backend **561 passed / 14 by-design deselected**, frontend **293 across 28 suites**, both green in CI on
  `2f18a5d` and `2aa23e1`
- What was actually stale, and is now correct:
  1. The Status Snapshot's `Branch / HEAD` bullet named `build/email-settings`; it now names `main` at
     `2aa23e1` with PRs #19, #20 and #21 merged and no other branch on the remote.
  2. The first `Test state` bullet still read 556 / 288 from AG-0090; it now reads 561 / 293, and carries
     the reproducible detail that leftover local `walk-%` shops must be deleted first (AG-0094).
  3. `Migration head` said the live host was at `0017` and waiting for Sam; the host has reported `0018`
     since PR #18 merged and every branch since has carried no migration.
  4. `WORKSPACE_STATE.md`'s current baseline said `main` was at `1fa4ad7` with four build branches on the
     remote. It now leads with `2aa23e1`, one branch on the remote, the open PR that matters (#4, still
     superseded), the current test and deploy state, and the one live blocker.
  5. The same file's handoff said HEAD was the AG-0033 commit; it now names `2aa23e1` and the AG-0097 next
     action, plus the note that the out-of-band price behaviour is a recorded open question rather than a
     defect, so a new agent does not "fix" it by accident.
  6. The Supabase bullet's AG-0064 measurement is kept but now says plainly that it has not been
     re-measured since, and what the two later reads were
- Decisions / approvals: the dated "Latest state" sections for AG-0084 to AG-0090 are left as written -
  they are the record of those sessions, and rewriting them would be editing history. Only the blocks
  that claim to describe the present were touched, which is what the rules allow
- Blockers / risks: none new. The hosted weekly loop is still unwalkable: no shop on the host has an email
  address, and the desk key is not in this session
- Next action: put one shop's email on the host (`PATCH /api/admin/shops/{id}`), configure the mailbox at
  `/admin/settings`, then walk ask -> shop reply -> receipt there; or hand this session the desk key
- Snapshot updated: yes

### AG-0099 — 2026-12-09 20:35 UTC — The open PR was not in scope, so it is closed; the roadmap is re-aimed

- Agent / session: Perplexity Computer `/root`, on Sam's "merge only those pr that are in scope of the
  project and effectively moves us forward towards completion. logically make the call what needs to be
  and what doesn't at this point so we can move on in the roadmap. also update what needs to be done in
  th roamap and give advice of next steps"
- Branch / base / HEAD: `main` at `939da50` (AG-0098), level with `origin/main`
- Checkpoint / authorisation: CP7 build scope as approved. Sam delegated the call on which PRs to merge;
  none qualified to merge, so this entry merges nothing and changes no product code
- Scope claimed: read every open PR, decide merge or close, act on the decision, and re-aim `ROADMAP.md`
  at what actually comes next
- Files changed: `ROADMAP.md` (§11 gate, §12 measurement, §12b note, §12d progress, new §12e and its
  change-log entry), `AGENT_LOG.md`, `WORKSPACE_STATE.md`. One GitHub action: PR #4 closed with a comment
- Commands run: `gh pr list --state open`, `gh pr view 4 --json ...`, `gh api
  repos/sbnem68/tires/compare/main...hamilton-demo-offers` (135 behind, 3 ahead, diverged), `grep` for
  `is_demo` and `LocalOffers` on `main`, two read-only `curl`s against the host, `gh pr close 4
  --comment`, `python3 scripts/agent_log_check.py`
- Tests: none run, and none are implied - no product code changed. The counts quoted in `ROADMAP.md` §12e
  are AG-0097's and were green in CI on `2f18a5d` and `939da50`
- The decision, with the evidence it rests on:
  - **#4 is closed, not merged.** It is 135 commits behind `main` and diverged by three. Its public route
    returns the older nested `{"shop": {...}}` shape where `main` answers a flat `shop_name`, and its
    wizard step is one `main` has since rebuilt, so the conflicts are semantic rather than textual. Its
    premise - a Hamilton driver seeing nothing - is already false: `seed.py` ships demo shops behind
    `is_demo`, and the host returns five offers from `Demo Hamilton Tire South` and `Demo Hamilton Tire
    North` in the current shape. Its one unique asset, twelve shops, is priced from imagination (the
    source sheet has no inventory), and more fictional shops do not move D1. It also fails three older
    checkpoint tests that assert "no city is live, no shops" on a loaded database, so it was never
    mergeable without touching those tests. The branch is left in place so the dataset is recoverable
  - **Nothing else was open.** PRs #10-#21 are all merged and every merge branch is deleted; `main` is the
    only branch on the remote. So "merge what is in scope" resolved to "close the one that is not"
- Decisions / approvals: closing rather than deleting keeps the dataset without keeping the liability.
  `ROADMAP.md` §11 now says plainly that each merge needs its own explicit word from Sam, because merging
  deploys and Railway runs `alembic upgrade head` on deploy
- Blockers / risks: the roadmap's new ordering puts the hosted relay walk first, and that walk needs two
  things this session does not have - SMTP credentials and the desk key (or Sam's hands). If those do not
  arrive, the honest next-best slice is the quote-page resend, which needs neither
- Next action: set one shop's email on the host and configure the mailbox at `/admin/settings`, then walk
  ask -> shop reply -> receipt on `t4.up.railway.app`. If credentials cannot be supplied now, build the
  quote-page resend (`ROADMAP.md` §12e item 2) instead
- Snapshot updated: yes

### AG-0100 — 2026-12-09 20:45 UTC — One line in §12e that would have aged badly

- Agent / session: Perplexity Computer `/root`, correcting its own AG-0099 text before stopping
- Branch / base / HEAD: `main` at `f5555d6` (AG-0099)
- Files changed: `ROADMAP.md` §12e first sentence, `AGENT_LOG.md`
- Checkpoint / authorisation: documentation correction inside CP7 build scope as approved. No code
- Scope claimed: one sentence in `ROADMAP.md` §12e. Nothing else
- Commands run: `python3 scripts/agent_log_check.py`, `git commit`, `git push origin main`
- Why: it said "`main` is at `939da50`", which was true of the commit the text was written against and
  false the moment the text was pushed - a next agent reading it would find `f5555d6`. It now says "`main`
  was at `939da50` when this was written, and the AG-0099 commit is the next one"
- Tests: none run and none implied; no code changed. Counts remain AG-0097's (backend 561 / 14 by-design,
  frontend 293 / 28)
- Decisions / approvals: corrected in place rather than left as a dated true-at-the-time statement,
  because a stale hash in the section that tells the next agent where to start is exactly the kind of
  drift AG-0098 went looking for
- Blockers / risks: none new
- Next action: unchanged - make one hosted shop reachable (set an email, configure the mailbox, walk ask
  -> reply -> receipt), or the quote-page resend if that walk stays blocked
- Snapshot updated: yes

### AG-0101 — 2026-12-10 12:20 EST — The landing page gets both doors, and `/access` opens on the side you came from

- Agent / session: Perplexity Computer `/root`, on Sam's "i need the entry route links on the main page
  for both admin or shop login. make sure it is done in a smart way and allows for the sign in link
  method that i believe is in the builds logs"
- Branch / base / HEAD: `feature/home-signin-links`, cut from `main` at `3d77eee`; two commits
  (`4555ce1`, `942d010`). PR **#22**, open, CI `Tests` green on `942d010`
- Checkpoint / authorisation: CP7 build scope. Sam asked for the entry links; opening the PR was approved
  in this session before it was created
- Scope claimed: the two entry points and the deep link behind them. No backend change, no migration
- Files changed: `frontend/src/pages/HomePage.jsx` (the band under Locations), `frontend/src/components/
  site/PageShell.jsx` (footer nav), `frontend/src/pages/AccessPage.jsx` (`?mode=`, tab/URL sync, and a
  sentence for a deployment with no desk account), `frontend/src/constants/testIds/home.js`,
  `frontend/src/pages/AccessPage.test.jsx` (+4 tests), `frontend/src/pages/HomePage.test.jsx` (new)
- Commands run: `CI=true npx craco test --watchAll=false` (295, then 299 after the follow-up commit),
  `CI=false npx craco build` (compiles), and the built bundle walked in headless Chrome at 1440x900 and
  390x844 - the band, the footer nav, and `/access?mode=shop` opening on "A shop"
- Tests: frontend **299 passed across 29 suites**; build compiles. Backend untouched in this slice
- Why `/access` and not a new page: the portal is the only thing that mints or spends a link (AG-0086,
  migration `0017`), so the entry points cannot drift away from the method. `?mode=shop` removes the one
  question a shop that tapped "Shop sign-in" has already answered; switching tabs rewrites the URL so a
  copied link carries the choice
- Decisions: quiet styling (dashed hairline, surface-2) so the band reads as somebody else's door and not
  a fourth thing for a driver to click; a footer copy on every page because a shop owner lands on a city
  or quote page more often than the home page; no extra fetch on the public landing page to decide
  whether to show the links, because the landing page has none today
- Blockers / risks: the band advertises a door whose links did not persist on the host until AG-0102.
  Merge #23 before, or with, #22 - the copy is only honest once a link survives its own request
- Decisions / approvals: land this as its own branch and PR rather than pushing to `main`, because the
  repo's merge rule (AG-0099) needs Sam's word per merge and merging deploys. The PR was opened only
  after Sam chose "Open the PR" in this session
- Snapshot updated: yes
- Next action: review #22 and #23 together, then merge both

### AG-0102 — 2026-12-10 13:05 EST — The portal wrote nothing: a link was minted, emailed, and rolled back

- Agent / session: Perplexity Computer `/root`, on Sam's "for 1: the first owner account email was
  stated as atireok@gmail.com" and "make sure to update the logs and repository as you finish"
- Branch / base / HEAD: `fix/access-writes-commit`, cut from `main` at `3d77eee`. PR **#23**, open
- Checkpoint / authorisation: CP7 build scope. Sam named the first owner's address and asked for the
  repository and logs to be updated as the work finished, which is what this slice does
- Scope claimed: make the four `/api/access` routes commit their writes, add the test that would have
  caught it, record the first owner account on the host, and update the two state documents
- Files changed: `backend/access_api.py` (three commits and the docstring that explains why),
  `backend/tests/test_access_portal.py` (one new test), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- How it was found: after creating the first owner directly in the hosted database,
  `POST /api/access/admin` answered 200 with the "preview: check the log" sentence and `access_links`
  stayed at **0 rows**; a token-authenticated `GET /api/admin/me` also left `admin_users.last_seen_at`
  null. `db.get_session` closes the session without committing, and every other router commits its own
  writes (`admin_api` has 20+ explicit `session.commit()` calls). `access_api` had none, so the portal
  answered politely and threw the link away - including `admin_sessions`, which is why a link that did
  arrive would have signed nobody in
- Commands run: `alembic upgrade head` against a fresh local PostgreSQL 18.7, `python -m seed`,
  `python -m pytest tests/test_access_portal.py -n 0` (11 before the test, 12 after),
  `python -m pytest -q` on the full backend suite twice - once with the fix and once with it stashed
- Tests: `tests/test_access_portal.py` **12 passed**. Full backend **534 passed / 42 failed** with the
  fix and **533 / 42** without it: the same 42 fail on the untouched tree in this environment, so they
  are local-data failures (restricted-seed and empty-database assumptions in older checkpoint suites),
  not this change. The one extra pass is the new test. Frontend **299 / 29 suites**
- The regression test: `test_a_minted_link_outlives_the_request_that_made_it` runs the route on its own
  `SessionLocal` - as production does - and reads `access_links` back on a different connection. Without
  the commits it fails with "the request answered but wrote no link", which is exactly the state the
  host was in
- First owner account, created out of band: `admin_users` now has one row - Sam, atireok@gmail.com,
  role `owner`, created by `perplexity-bootstrap`. The host answers `/api/access/state` with
  `accounts: 1, desk_open: true`, and `/api/admin/me` with that account's token returns
  `legacy: false, can_manage_accounts: true`. The token was handed over separately; per rule 9 it is not
  in this file
- Consequence to remember: the bootstrap window is now closed. The shared `ADMIN_TOKEN` stops working on
  the host unless `ADMIN_ALLOW_SHARED_TOKEN` is set, and with `can_email: false` the account token is the
  only way in until SMTP exists
- Blockers / risks: no SMTP on the host (`transport: console`, so a link goes to the server log); all
  four shops still have a null email, so `POST /api/access/shop` has nowhere to send; six tables still
  have RLS disabled - `access_links`, `admin_sessions`, `admin_sessions`' neighbour `email_settings`,
  `email_messages`, `shop_nudges` and `alembic_version` - because migration `0012` covered the older
  tables and missed the newer ones. `access_links` holds sign-in tokens and `admin_sessions` holds live
  sessions, so a `0019` is worth doing before either table carries real traffic
- Also observed, not touched: the `Shop nudges` workflow on `main` has been failing since 2026-12-10
  09:47 EST, before this session's changes
- Decisions / approvals: commit in the routes rather than in `db.get_session`, because a commit in the
  dependency would silently change every router that already commits (`admin_api`, `public_api`,
  `shop_api`) and would hide a missing commit instead of making it visible. On a refused verify the
  route deliberately commits nothing, so a spent or half-copied link leaves the row as it was
- Snapshot updated: yes
- Next action: merge #23 (no schema change, so no migration runs), then set SMTP and one shop's email on
  the host and walk a real link sign-in from `/access?mode=desk`

### AG-0103 — 2026-12-10 14:20 EST — Both doors are open on paper, CI agrees, and nothing is merged

- Agent / session: Perplexity Computer `/root`, on Sam's "make sure to update the logs and repository as
  you finish"
- Branch / base / HEAD: `fix/access-writes-commit` at `c35fc4f` (AG-0102), `feature/home-signin-links` at
  `942d010` (AG-0101). `main` still `3d77eee`
- Checkpoint / authorisation: CP7 build scope. This entry records CI outcomes only; it changes no code
- Scope claimed: read the two branches' check results and write them down
- Files changed: `AGENT_LOG.md` (this entry and the snapshot)
- Commands run: `GET /repos/sbnem68/tires/actions/runs` polled until the `fix/access-writes-commit` run
  finished; `GET /repos/sbnem68/tires/pulls?state=open`
- Tests: GitHub Actions `Tests` - **success** on `c35fc4f` (PR #23) and **success** on `942d010`
  (PR #22). Locally, AG-0102's numbers stand: `test_access_portal.py` 12 passed, full backend 534/42
  with the same 42 failing on an untouched tree, frontend 299 across 29 suites
- Open PRs: **#22** homepage entry links, **#23** the access-writes commit fix. Nothing else is open
- Decisions / approvals: none taken here. Merging is Sam's call under the repo's per-merge rule, and
  merging deploys
- Blockers / risks: unchanged from AG-0102 - no SMTP on the host (`transport: console`), no email on any
  of the 4 shops, 6 tables still without RLS. The `Shop nudges` workflow on `main` is still red from
  2026-12-10 09:47 EST and predates both branches
- Snapshot updated: yes
- Next action: on Sam's word, merge #23 then #22, and set SMTP plus one shop email so a link can
  actually arrive

### AG-0104 — 2026-12-10 12:52 EST (17:52 UTC) — RLS on the five tables that arrived after `0012`

- Agent / session: Perplexity Computer `/root`, on Sam's "correct all still open" and "keep an updated
  min by min to the log in the repositories"
- Branch / base / HEAD: `chore/rls-guard-0019`, cut from `main` at `3d77eee`. PR **#24**
- Checkpoint / authorisation: CP7 build scope. Sam asked for the open items to be corrected
- Scope claimed: the open RLS gap only, in one migration plus one guard test. No route, no screen
- Files changed: `backend/alembic/versions/0019_rls_for_the_newer_tables.py` (new),
  `backend/tests/test_rls_guard.py` (new), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- What was open, measured before touching anything: `select tablename, rowsecurity from pg_tables where
  schemaname = 'public'` returned `f` for exactly six tables - `access_links`, `admin_sessions`,
  `email_messages`, `email_settings`, `shop_nudges`, `alembic_version`. The first five are application
  data; `0012` could not have covered them because it listed its 17 tables by name and predates all five
- Why that mattered: the anon key is public by design and ships inside any browser bundle that talks to
  the project. With RLS off, `access_links` (hashes of live sign-in links) and `admin_sessions` (hashes
  of live desk sessions) are readable with a key that is not a secret. That is the defect `0012` closed,
  reopened by `0015` to `0018`
- Commands run: `python -m alembic upgrade head` on the local database (18 -> 0019); the catalogue query
  again after it; `python -m pytest tests/test_rls_guard.py tests/test_access_portal.py -n 0` (14
  passed); `python -m pytest -q` for the whole backend
- Tests: `test_rls_guard.py` 2 passed, `test_access_portal.py` 12 passed, full backend **536 passed /
  42 failed** - two more passes than AG-0102's 534 (the two new tests) and the same 42 local-data
  failures, which also fail on an untouched tree here. Only `alembic_version` is still open locally
- The guard, not the list: a migration that names its tables cannot stop the next table, which is exactly
  how this gap appeared. `test_rls_guard.py` reads `pg_tables` at run time and fails with the table names
  and the sentence to fix them, so `0020` cannot ship a new table without RLS
- Decisions / approvals: enable RLS and create no policies, matching `0012` - the application reaches the
  database with its own credentials and a table owner bypasses RLS, so nothing in this repo loses access;
  anon and authenticated get no rows, which is right while no front end talks to Supabase directly
- Blockers / risks: this is local only. The host applies migrations through Railway's start command on
  merge, so `0019` reaches the hosted database when a PR carrying it merges - the hosted project still
  shows five open tables until then
- Snapshot updated: yes
- Next action: merge, then re-run the catalogue query against the hosted project to confirm all five read
  `t` there as well

### AG-0105 — 2026-12-10 12:55 EST (17:55 UTC) — #23 and #22 merged, then the deploy read back

- Agent / session: Perplexity Computer `/root`, on Sam's "merge 23 and 22 of course prior to continuing"
- Branch / base / HEAD: `main` moved to **`cf7d1ac`** - `8a05653` is #23's merge, then #22 on top. One
  branch remains on the remote: `chore/rls-guard-0019`
- Checkpoint / authorisation: CP7 -> merge. Sam gave the merge in this message; the repo's per-merge rule
  (AG-0099) is satisfied for both PRs
- Scope claimed: merge the two PRs in the order that makes the landing page honest, then read the host
- Files changed: none on this branch. #23 brought `backend/access_api.py`, `backend/tests/
  test_access_portal.py` and the AG-0101 to AG-0103 log entries; #22 brought the five frontend files.
  This entry only updates `AGENT_LOG.md`'s snapshot and body
- Commands run: `PUT /pulls/23/merge` (result `merged: true`, `8a05653`), `PUT /pulls/22/merge`
  (`merged: true`, `cf7d1ac`), then `GET /api/health`, `GET /api/access/state` and
  `POST /api/access/admin` against `https://t4.up.railway.app` every 15 seconds until the deploy settled
- Tests: no test run in this entry - both merges carried CI-green heads (`Tests` success on `88d60ec` for
  #23 and `942d010` for #22) and `main` re-runs the workflow on the merge commits
- What the host says now: `/api/health` `{"status":"ok","database":"connected","migration_revision":
  "0018","environment":"staging"}` - correct, because neither PR carried a migration; `/api/access/state`
  `{"accounts":2,"desk_open":true,"can_email":false,"transport":"console"}`; `POST /api/access/admin`
  answers `{"ok":true,"transport":"console","message":"This deployment is a preview..."}` rather than
  failing, which it could not do before #23
- Not yet proven on the host: that the link row survives. Proving it needs either the server log (no
  access to Railway logs here) or a read of `access_links` on the Supabase project, which this session
  could not run. The local regression test proves the mechanism; the live proof is one query away and is
  named in the next action rather than claimed here
- Frontend deploy: `/` on the Railway host returns the app shell, but the `main.*.js` it references is a
  404 there, so the Railway service is not serving the bundle. The landing-page band therefore has not
  been seen on the live host; the static host is still unidentified in this workspace (Vercel config
  exists at `frontend/vercel.json`)
- Decisions / approvals: #23 first, then #22, because the band #22 adds advertises a door that could not
  hand out a working link until #23's commits existed; both merged as merge commits, matching #18 to #21,
  so each PR's reviewable history stays on `main`
- Blockers / risks: the scheduler account created during this session (see AG-0106) means
  `/api/admin/accounts` now lists two accounts - Sam (owner) and "Daily nudges" (scheduler). That account
  is harmless on its own: the admin API refuses it on every route but the receipt and nudge endpoints
- Snapshot updated: yes
- Next action: read `select count(*) from access_links` on the Supabase project to close the live proof,
  and identify the frontend host so the band can be seen

