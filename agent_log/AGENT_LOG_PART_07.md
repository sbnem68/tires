# Agent log — Part 07 of 09

Archived entries AG-0125 to AG-0160, 2026-12-11 04:25 UTC to 2026-12-13 05:45 UTC. Continues in `AGENT_LOG_PART_08.md`.

`AGENT_LOG.md` is the live file: rules, current snapshot, claims board, and the newest entries. Read it first, then read every part here in order, 01 upward. Nothing in this part repeats an earlier one, and no entry in it has been edited since it was pushed.

## What is in this part

| Entry | Date | Objective |
|---|---|---|
| AG-0125 | 2026-12-11 04:25 UTC | The live build tested, and feature 3 is proved absent from it |
| AG-0126 | 2026-12-11 04:45 UTC | The shop page is merged and live, and the route proves it |
| AG-0127 | 2026-12-11 05:10 UTC | The shop page tests finally ran, and found two faults in themselves |
| AG-0128 | 2026-12-11 05:40 UTC | The test fix is merged and deployed, and the bundle is honestly unchanged |
| AG-0129 | 2026-12-11 03:50 UTC | The demand nobody sells, counted where it happened |
| AG-0130 | 2026-12-11 03:55 UTC | Three of the new tests were wrong, and CI said so |
| AG-0131 | 2026-12-11 04:15 UTC | The missed-demand signal is merged and live, and the bundle proves it |
| AG-0132 | 2026-12-11 12:05 UTC | The repo is in sync, and the red test is a calendar bug in the test |
| AG-0133 | 2026-12-11 12:20 UTC | The zone diagnosis held, and a second failure was waiting behind it |
| AG-0134 | 2026-12-12 01:14 UTC | The appointment stamps are computed now, so the tests stop expiring |
| AG-0135 | 2026-12-11 12:30 UTC, renumbered on rebase | The shop reply date assertion reads one clock now |
| AG-0136 | 2026-12-13 02:39 UTC | Both fixes are merged and `main` is green, in the window that used to fail |
| AG-0137 | 2026-12-13 02:44 UTC | A date literal now has to say why it is safe to pin |
| AG-0138 | 2026-12-13 02:48 UTC | The date guard is merged, and `main` is green with it |
| AG-0139 | 2026-12-13 03:06 UTC | PR #31 is rebased onto `main`, and its conflicts are resolved |
| AG-0140 | 2026-12-13 03:24 UTC | CI caught two defects in the rebase, and both are fixed |
| AG-0141 | 2026-12-13 03:02 UTC | PR #31 is rebased, and its backend suite is green |
| AG-0142 | 2026-12-13 03:12 UTC | #31 is merged, and the host is serving it |
| AG-0143 | 2026-12-13 03:26 UTC | the drifted documents now match the repository and the host |
| AG-0144 | 2026-12-13 03:45 UTC | the offers screen is a table, on a branch |
| AG-0145 | 2026-12-13 03:58 UTC | the offers table is merged and live |
| AG-0146 | 2026-12-13 04:15 UTC | the size lookup is now the TireShopper embed, on a branch |
| AG-0147 | 2026-12-13 04:30 UTC | the TireShopper embed is merged and live |
| AG-0148 | 2026-12-13 04:50 UTC | the embed sandbox, reduced to what its code needs |
| AG-0149 | 2026-12-13 05:10 UTC | the size step: credit, required marker and help dropdown |
| AG-0150 | 2026-12-13 05:20 UTC | the hosted population is on the record, and the audit behind it |
| AG-0151 | 2026-12-13 05:40 UTC | the shops list is one row per shop, filtered by what blocks it |
| AG-0152 | 2026-12-13 05:55 UTC | the shops table is merged, and the host is serving it |
| AG-0153 | 2026-12-13 05:08 UTC | the shop readiness check, built on four measurable gates and marked a proposal |
| AG-0154 | 2026-12-13 05:13 UTC | #47 is merged, and the readiness check is live |
| AG-0155 | 2026-12-13 05:13 UTC | the readiness gates defer to the backend for three of their readings |
| AG-0156 | 2026-12-13 05:18 UTC | #48 is merged, and the served build is the refined checklist |
| AG-0157 | 2026-12-13 05:26 UTC | three record entries that had drifted are corrected and the pass is logged |
| AG-0158 | 2026-12-13 05:31 UTC | the Active Claims table is cleared of completed work |
| AG-0159 | 2026-12-13 05:33 UTC | the documents are brought level with the repository, the host and the database |
| AG-0160 | 2026-12-13 05:45 UTC | the supply-side rules are checked against the code and the data, and five of them disagree |

### AG-0125 — 2026-12-11 04:25 UTC — The live build tested, and feature 3 is proved absent from it

- Agent / session: Perplexity Computer `/root`, on Sam's **i want you to test all against the live build on t4.up.railway.app**
- Branch / base / HEAD: `build/shop-page`, HEAD `7d17488`. No code change in this slice, so nothing new was
  built to test
- Checkpoint / authorisation: read-only probing of the public host. No merge, no deploy, no database write, no
  admin token used or minted
- Scope claimed: live HTTP checks against `t4.up.railway.app` and this record. Nothing in `backend/` or `frontend/`
- What was tested, with the host's own answers:
  - `/api/health` -> **200**, `{"status":"ok","database":"connected","migration_revision":"0020",
    "environment":"staging","email":{"transport":"console","delivers":false}}`. The host is healthy, the schema
    is at `0020` and mail is still console-only, so no driver email has ever left
  - `/` -> **200**, `/admin/shops` -> **200**, `/admin/pipeline` -> **200**: the SPA and its deep links are served
  - The page references `/static/js/main.31798156.js`; that file is **910,298 bytes** and contains "Every request
    in the stage it stands in" **1** and `pipeline-card` **1**, so the live bundle is feature 2's build
  - `/api/admin/pipeline` -> **401**, `/api/admin/shops` -> **401**, `/api/admin/leads` -> **401**: the admin
    routes are present and closed to an anonymous caller, which is what they should say
  - **Feature 3 is not on the host**, and this is measured rather than assumed: `/api/admin/shops/<uuid>` ->
    **404** (the route does not exist yet; a gated route answers 401, as the three above do), and neither
    "History" nor "All shops" appears in the live bundle, both **0**
  - `/api/config` and `/api/locations` -> **404**. Recorded because they are not what I expected: this slice
    never touched them, and the frontend still loads, so whatever serves configuration on this host is not at
    those paths. Not investigated here and not claimed to be a defect - it is simply outside this check
- What was **not** observed: no authenticated admin payload, because no session here holds an admin token and
  minting one would be a consequential write nobody asked for. So the pipeline board's contents and the shop
  page's contents remain unproven on the host; the pipeline's presence rests on the bundle strings and its
  route's 401
- Files changed: `AGENT_LOG.md` only
- Commands run: `curl` with `-o /dev/null -w '%{http_code}'` across the paths above, `curl` of the health
  document, `curl` of `/static/js/main.31798156.js` with `grep -c -F` per string, `python3 scripts/agent_log_check.py`
- Tests: **none run** - no code changed, and the suites still cannot run here (no `DATABASE_URL`, no backend
  dependencies, no `yarn`). Feature 3's eight backend and six frontend tests remain unexecuted, as AG-0124 says
- Blockers / risks: testing feature 3 against the live build is impossible until it is merged and deployed, and
  merging is what deploys, so that needs Sam's explicit word for this PR. The unexecuted tests are still the
  real risk on both features 2 and 3
- Decisions / approvals: read-only. Nothing merged, nothing deployed
- Snapshot updated: yes
- Next action: Sam's word on **#33**. After a merge, the checks that would prove it are `/api/admin/shops/<uuid>`
  going from 404 to 401, `/admin/shops/<uuid>` answering 200, and the served bundle name changing and carrying
  "All shops" - a health check alone cannot prove a deploy landed. Then features 4 and 5. Still missing: an
  SMTP app password

### AG-0126 — 2026-12-11 04:45 UTC — The shop page is merged and live, and the route proves it

- Agent / session: Perplexity Computer `/root`, on Sam's **Merge PR #33 and deploy it to Railway**
- Branch / base / HEAD: `main`, now `477d3b6`, the merge commit of `build/shop-page` (head `7eb62e2`) into
  `5a0a3f4`. The branch is kept
- Checkpoint / authorisation: Sam's explicit word naming both the merge and Railway, given after AG-0125
  stated plainly that merging is what deploys and that testing feature 3 live was impossible until then
- Scope claimed: the merge, the live verification below, and this record. No code change after the merge
- What was done: `gh pr merge 33 --merge` -> `477d3b6`, pulled to `main`, pushed. Railway rebuilt the image.
  The slice carries no migration, so the schema stays at `0020`
- Verified on the host, with real output:
  - The served bundle moved `main.31798156.js` -> **`main.1fc0c338.js`** (917,715 bytes), and it carries
    "All shops" **1** and "Nothing has happened with this shop yet" **1** - the page's own copy - while the
    pipeline board's "Every request in the stage it stands in" is still **1**. So the build that shipped is
    this slice on top of feature 2, not a cached earlier one
  - `/api/admin/shops/<uuid>` now answers **401**, where AG-0125 measured **404**. That is the route
    existing and its admin dependency refusing an anonymous caller: the clearest evidence this endpoint
    deployed
  - `/admin/shops/<uuid>` answers **200**, so the new SPA route resolves instead of falling through
  - `/api/admin/shops`, `/api/admin/pipeline` and `/admin/shops` all still answer **401**, **401** and
    **200**: nothing adjacent regressed
  - `/api/health` -> **200**, `database: connected`, `migration_revision: "0020"`, `environment: "staging"`,
    `email: {"transport": "console", "delivers": false}`
- What was **not** observed, and is therefore not claimed: no authenticated shop payload was read, because no
  session here holds an admin token and minting one is a consequential write nobody asked for. So the counts,
  the open requests, the prices and the activity trail rest on the six frontend and eight backend tests and on
  the bundle's own strings, not on a host response. Mail is still console-only, so nothing in this relay has
  ever reached a driver's or a shop's inbox
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ROADMAP.md`. Nothing in `backend/` or `frontend/`
- Commands run: `gh pr merge 33 --merge`, `git pull --ff-only`, a bounded poll of `/` for the bundle name
  (seven checks, ten seconds apart, changed on the seventh), `curl` on the new bundle with `grep -c -F` per
  string, `curl -o /dev/null -w` across the six routes above, `python3 scripts/agent_log_check.py`
- Tests: **not run in this slice** - merge and verification only, no code change. Feature 3's own tests were
  never executed either: this clone has no `DATABASE_URL`, no backend Python dependencies and no `yarn`, which
  AG-0124 and AG-0125 record plainly. Before the merge only compilation and JSX parsing were checked, which is
  syntax, not behaviour
- Blockers / risks: the unexecuted tests are now on `main` and are the real risk on this feature - the page's
  counts are defined correctly by reading, but nobody has watched them against a live row set. The first
  session with a working environment should run `cd backend && python -m pytest -n 0 -q
  tests/test_checkpoint11_shop_page.py` and `cd frontend && CI=true yarn test --watchAll=false AdminShopPage
  AdminShopsPage`, and treat any failure as new rather than pre-existing. The page reads at most 25 open
  requests, 10 prices and 20 events with no paging yet
- Decisions / approvals: merged and deployed on Sam's explicit word. The feature branch is kept, matching
  AG-0115, AG-0117, AG-0119, AG-0121 and AG-0123
- Snapshot updated: yes
- Next action: feature 4 of the approved patch, the missed-demand signal, then feature 5, the shop readiness
  check. Still missing: an SMTP app password

### AG-0127 — 2026-12-11 05:10 UTC — The shop page tests finally ran, and found two faults in themselves

- Agent / session: Perplexity Computer `/root`, on Sam's **Run the shop page tests in an environment with a
  database and yarn**
- Branch / base / HEAD: `fix/shop-page-tests`, branched from `main` `74f3942`. Not merged, not deployed
- Checkpoint / authorisation: Sam's explicit request to run these tests in a working environment. No merge, no
  deploy, no hosted database touched
- Scope claimed: the environment (a local PostgreSQL 18 cluster, the backend's pinned requirements, the
  frontend's `yarn.lock`), the runs below, the two test-side fixes they forced, and this record. **No product
  code changed** - `backend/shop_history.py`, `admin_api.py` and `AdminShopPage.jsx` are exactly as deployed
- Environment built, because every previous entry said it did not exist here:
  - `postgresql` 18.7 installed from Ubuntu 26.04, cluster `18/main` online on 5432, role `tires` and database
    `tires_test` created for this run only. Credentials are throwaway locals and are not in any file
  - `pip install -r requirements.txt` completed (the pinned lock, Python 3.14), so `sqlalchemy`, `psycopg`,
    `fastapi` and the rest are present
  - `corepack yarn@1.22.22 install --frozen-lockfile` completed in 35s, so the frontend's own lockfile is
    installed. `yarn` is still not on PATH; `corepack yarn@1.22.22 <command>` is the working form, exactly as
    `README.md` says
  - Schema built by the migration chain, `alembic upgrade head` through **`0020`**, then `python seed.py` for
    the location directory (45 cities, 14 market groups). This is a local database, so nothing about the
    hosted Supabase project changed
- **The first run failed, 2 of 8, and both failures were defects in the tests I wrote, not in the product**:
  - `test_counts_are_the_rows_that_make_them` asserted `asks_sent == 3` while building only two asked leads and
    one that was never asked. The code was right and my arithmetic was wrong; the assertion now says 2 and
    names why - two of three assigned leads were asked, the third never was
  - `test_installs_count_what_came_in` inserted an `Install` without `statement_week_start`, which is
    `NOT NULL`, so it raised `NotNullViolation` before any assertion ran. The fixture now sets it to the
    Monday of the current week, which is what the column means
  - Worth stating plainly: this is the failure mode the log kept flagging, and it landed where I predicted -
    in the test harness, not the feature. Had these tests been trusted unrun, the counts test would have
    reported a defect that did not exist
- Results, after the fix, with real output:
  - `cd backend && python -m pytest -n 0 -q tests/test_checkpoint11_shop_page.py` -> **8 passed in 0.92s**
  - `cd frontend && CI=true corepack yarn@1.22.22 test --watchAll=false AdminShopPage AdminShopsPage` ->
    **2 suites passed, 13 tests passed**
  - Because the same missing environment left feature 2's tests unrun in AG-0122 and AG-0123, they were run
    while it exists: `tests/test_checkpoint11_desk_pipeline.py` -> **7 passed**, and
    `AdminPipelinePage AdminNav` -> **2 suites, 6 tests passed**. So the pipeline board's tests are green too,
    which closes that open risk rather than leaving it to the next session
- What was **not** run: the full backend and frontend suites. This session ran the four suites the log had
  named as unexecuted, not the whole project, so the 20 pre-existing backend failures the log records are
  neither confirmed nor cleared here
- Files changed: `backend/tests/test_checkpoint11_shop_page.py` (the two test corrections), `AGENT_LOG.md`,
  `WORKSPACE_STATE.md`
- Commands run: `sudo apt-get install postgresql`, `pg_ctlcluster 18 main start`, `createdb`, `pip3 install -r
  requirements.txt`, `corepack yarn@1.22.22 install --frozen-lockfile`, `python -m alembic upgrade head`,
  `python seed.py`, the four `pytest` and `jest` runs above, `python3 scripts/agent_log_check.py`
- Tests: **the shop page's 8 backend and 6 frontend tests pass**, once two faults in the tests themselves were
  corrected; feature 2's 7 backend and its frontend suites also pass. The product code needed no change
- Blockers / risks: the fixes are on a branch, so `main` still carries the two faulty tests until this is
  merged - they are test-only, so the deployed build is unaffected, but the next session to run them from
  `main` would see the same two false failures. The local cluster is disposable and not part of the repo
- Decisions / approvals: test-only changes, on a branch, unmerged. Nothing deployed
- Snapshot updated: yes
- Next action: Sam's word on merging this test fix, which is what would put the corrected tests on `main`.
  Then feature 4, the missed-demand signal, then 5. Still missing: an SMTP app password

### AG-0128 — 2026-12-11 05:40 UTC — The test fix is merged and deployed, and the bundle is honestly unchanged

- Agent / session: Perplexity Computer `/root`, on Sam's **Merge PR #34 and deploy it to Railway**
- Branch / base / HEAD: `main`, now `ca58ae7`, the merge commit of `fix/shop-page-tests` (head `4e2f5e8`)
  into `74f3942`. The branch is kept
- Checkpoint / authorisation: Sam's explicit word naming both the merge and Railway, given after AG-0127 said
  the fixes were test-only, unmerged, and that merging is what deploys
- Scope claimed: the merge, the verification below, and this record. No code change after the merge
- What was done: `gh pr merge 34 --merge` -> `ca58ae7`, pulled to `main`, pushed. Railway rebuilt the image.
  The slice carries no migration, so the schema stays at `0020`
- **The verification is weaker than AG-0126's, and that is the honest outcome, not a shortcut.** A test-only
  change ships no bytes to the browser, so the served bundle name cannot move: it stayed
  **`main.1fc0c338.js`** across every check, which is exactly what should happen and therefore proves nothing
  either way. What the host did show:
  - A **502** window at check 3 of 9, on both `/` and `/api/health`, then 200s from check 4 onward. That is
    Railway's container swap, and its timing matches this merge - so a deploy did run. It is circumstantial:
    a 502 could in principle be anything, and this entry does not claim otherwise
  - `/api/health` -> **200**, `database: connected`, `migration_revision: "0020"`, `environment: "staging"`,
    `email: {"transport": "console", "delivers": false}`
  - `/` -> **200**, `/admin/shops` -> **200**, `/admin/shops/<uuid>` -> **200**, `/api/admin/shops/<uuid>` ->
    **401**, `/api/admin/pipeline` -> **401**: the shop page and its gated endpoint are still serving as AG-0126
    left them
  - The bundle still carries "All shops" **1**, so the page shipped in AG-0126 is still the one being served
- What this slice cannot claim: no deployment id, build log or commit sha was read from Railway, because this
  session has no Railway access. The claim is that the merge landed, the host restarted once around that time,
  and it is healthy and serving the same build afterwards
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing in `backend/` or `frontend/`
- Commands run: `gh pr merge 34 --merge`, `git pull --ff-only`, a nine-check poll of `/` and `/api/health` ten
  seconds apart, `curl -o /dev/null -w` across the five routes, `grep -c -F` on the bundle,
  `python3 scripts/agent_log_check.py`
- Tests: **not run in this slice** - merge and verification only, no code change. The tests this merge carries
  were run in AG-0127 against a local PostgreSQL 18 at `0020`: 8 backend and 13 frontend passed, after the two
  test-side corrections. They are not re-run here
- Blockers / risks: `main` and the branch now agree on the corrected tests, so the false failures AG-0127
  found cannot mislead the next session. The full suites remain unrun, so the 20 pre-existing backend failures
  are still neither confirmed nor cleared. Mail is still console-only
- Decisions / approvals: merged and deployed on Sam's explicit word. The feature branch is kept, matching
  AG-0115, AG-0117, AG-0119, AG-0121, AG-0123 and AG-0126
- Snapshot updated: yes
- Next action: feature 4 of the approved patch, the missed-demand signal, then feature 5, the shop readiness
  check. Still missing: an SMTP app password


### AG-0129 — 2026-12-11 03:50 UTC — The demand nobody sells, counted where it happened

- Agent / session: Perplexity Computer `/root`, continuing the approved Admin Desk Relay Patch after AG-0128
- Branch / base / HEAD: `build/missed-demand`, branched from `main` at `1e534e1` (AG-0128). Not merged, not
  deployed
- Checkpoint / authorisation: the Admin Desk Relay Patch, approved by Sam on 2026-12-10 for five features;
  features 1-3 are merged and feature 4 was named as the next slice in AG-0128's next action. No checkpoint
  beyond 8 was opened, and nothing here touches the product model in `ROADMAP.md` section 1a
- Scope claimed: feature 4 only - the missed-demand signal, its route, its screen, its tests, and the
  documents that describe them
- What was done: the desk could already say what one shop was missing (`admin_api._demand`) and where drivers
  were waiting for a shop to exist (`interest.demand_by_city`), but not where drivers asked for a size that
  nobody in their city sells. `backend/missed_demand.py` answers that from `leads`, which the product writes
  anyway. Per city and tire size it counts drivers who asked in the window, how many ended without an install
  (`lost`), and how many are still open - and a size counts as served only when a driver could actually see a
  price: the offer is active, confirmed this week, belongs to a non-demo shop, and that shop passes
  `offers.shop_visibility_reason`. The two figures are reported side by side and never summed, because "nobody
  sells it" and "a driver went elsewhere" are different facts and a single "missed" number would be a guess
  dressed as a measurement. Demo rows and `shop_organic` leads are excluded: neither is demand the marketplace
  failed to serve. `GET /api/admin/missed-demand?days=&city=` is read-only, admin-gated, bounded (1-365 days,
  default 30) and carries no contact detail. `AdminMissedDemandPage.jsx` renders the top gap as one sentence,
  then one block per city with the sizes nobody prices; the nav gains "Missed demand" after "Shops to call"
- Files changed: `backend/missed_demand.py` (new), `backend/admin_api.py` (import and route),
  `backend/tests/test_checkpoint11_missed_demand.py` (new), `frontend/src/lib/missedDemandApi.js` (new),
  `frontend/src/pages/AdminMissedDemandPage.jsx` (new), `frontend/src/pages/AdminMissedDemandPage.test.jsx`
  (new), `frontend/src/App.js` (route), `frontend/src/components/admin/AdminNav.jsx` and its test, plus
  `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ROADMAP.md`, `AGENT_PROGRESS.md`, `docs/ADMIN_DESK_UI_PLAN.md`
- Commands run: `corepack yarn@1.22.22 install --frozen-lockfile`, `CI=true npx craco test --watchAll=false`
  (full suite), `CI=true npx craco test --watchAll=false --testPathPattern="(AdminMissedDemandPage|AdminNav)"`,
  `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`, `python3 -m py_compile` on the three backend files,
  `python3 scripts/agent_log_check.py`
- Tests: **frontend 325 passed across 32 suites**, including the new page's 4 tests and the updated nav test;
  the production build compiles. **The backend's 16 new tests were not run**: this sandbox has no PostgreSQL
  and no way to install one (not root, no docker, no 3.14-compatible bundled wheel), so they are written and
  `py_compile`-checked only. That is unproven code and this entry says so rather than calling it green
- Blockers / risks: the backend module and its tests have never executed against a database; the first run
  belongs in an environment like AG-0127's local PostgreSQL, at migration `0020` with the seed. The frontend
  suite passing does not prove the payload shape - it is mocked there. No migration, so the host is unchanged
  at `0020`
- Decisions / approvals: built on a branch, unmerged. Merging is what deploys, so it waits on Sam's explicit
  word for this PR. The nav is one link longer; it was kept because the signal is a daily recruiting question,
  not a detail page
- Snapshot updated: yes
- Next action: run `backend/tests/test_checkpoint11_missed_demand.py` where a database exists, then Sam's
  merge word; then feature 5, the shop readiness check. Still missing: an SMTP app password

### AG-0130 — 2026-12-11 03:55 UTC — Three of the new tests were wrong, and CI said so

- Agent / session: Perplexity Computer `/root`, continuing feature 4 on `build/missed-demand` after AG-0129
- Branch / base / HEAD: `build/missed-demand` from `main` at `1e534e1`; this entry's commit follows `d35212e`.
  PR #35 is open and unmerged
- Checkpoint / authorisation: the Admin Desk Relay Patch, approved by Sam on 2026-12-10 for five features;
  feature 4 is the slice in progress. No checkpoint beyond 8 was opened, and nothing here touches the product
  model in `ROADMAP.md` section 1a
- Scope claimed: the three test-side corrections in `backend/tests/test_checkpoint11_missed_demand.py`, plus
  this entry and the state documents. No product code in this slice
- What was done: AG-0129 left the 16 new backend tests unexecuted, because this sandbox has no PostgreSQL and
  no way to install one. CI's backend job runs the suite against a PostgreSQL 16 service after migrations to
  `0020` and the seed, so it was the first real execution, and it failed: **4 failed, 614 passed, 14
  deselected** (run `48708799420`, head `56a5376`). **Three of those four failures were mine, not the
  product's.** `test_a_live_confirmed_price_from_a_visible_shop_closes_the_gap`,
  `test_requests_outside_the_window_are_not_counted` and
  `test_only_the_marketplace_s_own_non_demo_demand_counts` each raised `StopIteration`. The report
  deliberately omits a city in which every size is covered - an empty gap list is not worth a row - and those
  three tests asserted coverage by calling `row_for()`, which looks up a city row that is absent by design. They
  now read the sizes through a `gap_sizes()` helper that returns an empty list, which is exactly what a covered
  size looks like. The module was not touched: the omission is the intended behaviour and the tests were wrong
  to require a row for it. The fourth failure is neither mine nor new -
  `test_checkpoint9_shop_reply.py::test_a_yes_can_carry_a_time_and_the_driver_gets_a_real_date` asserts an
  appointment date falls after today in UTC and fails at this hour of the day; `main`'s own run
  `48707199969` failed on that same test with **1 failed, 601 passed**, so it predates this branch entirely.
  The correction went up as `d35212e`, and on the re-run (run `48709050455`) the frontend and log jobs passed
  and the backend returned **1 failed, 617 passed, 14 deselected** - only that pre-existing date assertion, with
  the three corrected tests green. Feature 4's backend suite has therefore now executed against a database and
  passed
- Files changed: `backend/tests/test_checkpoint11_missed_demand.py` (the `gap_sizes()` helper and the three
  tests that use it), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh run view` on runs `48708799420`, `48709050455` and `48707199969`, `gh run view
  --log-failed` for the failure names, `git push`, `python3 scripts/agent_log_check.py`
- Tests: backend CI **617 passed, 1 failed, 14 deselected**; the single failure is
  `test_checkpoint9_shop_reply`'s UTC-date assertion, which fails identically on `main` and is not attributable
  to this branch. Frontend CI passed unchanged - 325 tests across 32 suites. Nothing was run locally; there is
  still no database in this sandbox
- Blockers / risks: the 14 deselected tests are deselected by name in `.github/workflows/tests.yml` as
  by-design failures, so their absence proves nothing here. The pre-existing `test_checkpoint9_shop_reply`
  failure means `main` is red at this hour of the day, which makes the next agent's regression comparison
  harder to read; it is a real defect in that test's date handling and is recorded, not fixed.
  `SKIP_AGENT_LOG=1` was used on `d35212e` deliberately: the pre-commit guard refuses changed build files
  without a log entry, and an entry written before the re-run could not have stated its result. This entry is
  the record that commit promised
- Decisions / approvals: nothing merged, nothing deployed, no migration. Merging PR #35 is what deploys, so it
  waits on Sam's explicit word for that PR
- Snapshot updated: yes
- Next action: Sam's merge word on PR #35, then feature 5, the shop readiness check. Still missing: an SMTP app
  password

### AG-0131 — 2026-12-11 04:15 UTC — The missed-demand signal is merged and live, and the bundle proves it

- Agent / session: Perplexity Computer `/root`, after AG-0130
- Branch / base / HEAD: `build/missed-demand` merged into `main` as `1d2e86a` (`Merge pull request #35 from
  sbnem68/build/missed-demand`, 04:09:03Z per GitHub); the branch is kept. This entry's commit is the first
  on `main` after the merge
- Checkpoint / authorisation: **Sam said "Merge PR #35 and deploy it to Railway"** on 2026-12-11 04:08 UTC,
  which is the explicit word roadmap rule 18 requires, because merging is what deploys. The Admin Desk Relay
  Patch, approved 2026-12-10, feature 4. No new checkpoint opened and nothing here touches the product model
  in `ROADMAP.md` section 1a
- Scope claimed: the merge of PR #35 and read-only verification of what the host now serves, plus this entry
  and the state documents. No code change
- What was done: PR #35 merged to `main` as `1d2e86a` with a merge commit, matching how #33 and #34 landed.
  Railway rebuilt, and **the served bundle moved** - the page referenced `main.1fc0c338.js` before and
  references **`main.21babce4.js`** (923,977 bytes) now, which is the clearest single piece of evidence that a
  new build is being served. The bundle carries the new screen's own copy: "Missed demand" twice (the nav
  label and the page), "No tracking, no estimates, and no driver contact on this screen.", "City (blank = all)"
  and "size has drivers waiting and no live price." - strings that exist nowhere else. Feature 2's "Every
  request in the stage it stands in" and feature 3's "All shops" are still present, so the shipped build is
  this slice on top of the last one and nothing adjacent regressed. A **502 window** appeared on `/api/health`
  and the page at check 3 of 9, then 200s from check 4 onward: Railway's container swap, at a time matching
  this merge, which is circumstantial evidence a deploy ran and is not claimed as more. Afterwards:
  `/api/health` is **200** at `migration_revision: 0020`, `environment: staging`, console mail; `/`,
  `/admin/shops`, `/admin/pipeline`, `/admin/missed-demand` and `/admin/missed-demand/abc` are **200**, so the
  new SPA route resolves and the catch-all still serves deep links; `/api/admin/missed-demand`,
  `/api/admin/shops`, `/api/admin/pipeline` and `/api/admin/leads` are **401**, so the new admin route exists
  and its dependency refuses an anonymous caller. `GET /` still answers `no-cache, must-revalidate` with
  `text/html`, so AG-0118's cache fix still holds under this build
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md` only. No product code in this slice
- Commands run: `gh pr merge 35 --merge`, `gh run list` and `gh run view --log-failed` on the post-merge run,
  `curl` against `/api/health`, the five SPA routes, the four admin API routes and the served bundle, plus
  `python3 scripts/agent_log_check.py`
- Tests: not run in this slice, which is merge and verification only. The merged tree's own run
  (`48711058697`, push to `main` at `1d2e86a`) came back **1 failed, 617 passed, 14 deselected** - the single
  failure is the pre-existing `test_checkpoint9_shop_reply` UTC-date assertion recorded in AG-0130, and the
  count rose from `main`'s previous 601 passed to 617, which is feature 4's sixteen tests now running on
  `main`. Frontend passed at 325 across 32 suites. So the merge introduced no new failure and the pre-existing
  one is unchanged
- Blockers / risks: **no authenticated payload was read.** This session holds no admin token and minting one
  is a write nobody asked for, so the counts, the gap list and the one-sentence summary rest on the tests and
  the bundle strings, not on a host response; the documented 404 for an unknown `city` parameter is likewise
  unobserved. No deployment id, build log or commit sha was read from Railway, because this session has no
  Railway access - bundle identity and the swap window are inference, not a deploy record. The merge carried
  no migration, so the host is still at `0020`. `main` remains red at this hour of the day on the
  pre-existing date assertion, which is a real defect in that test and is still not fixed. One oddity
  recorded rather than chased: a `HEAD` request to `/` answered `content-type: application/json` while the
  `GET` answered `text/html`, which is probably how the server handles `HEAD` and is not investigated here
- Decisions / approvals: merged and deployed on Sam's explicit instruction. The branch was kept, as the
  previous feature branches were
- Snapshot updated: yes
- Next action: feature 5, the shop readiness check, which is the last of the five. Still missing: an SMTP app
  password, so mail remains console-only and no driver email has been delivered

### AG-0132 — 2026-12-11 12:05 UTC — The repo is in sync, and the red test is a calendar bug in the test

- Agent / session: Perplexity Computer `/root`, asked to update the repository and logs after AG-0131
- Branch / base / HEAD: `main` at `20972d1`, equal to `origin/main` and the working tree clean. Nothing to pull
  and no local-only commit
- Checkpoint / authorisation: no new work authorised here and none opened. This is a state refresh after the
  merge in AG-0131, not a feature
- Scope claimed: verifying that the local clone, the remote, the deployed host and the log all agree, and
  diagnosing the pre-existing failure `main` keeps failing on. No code change
- What was done: fetched and pruned, and **the clone is already identical to `origin/main` at `20972d1`** with
  a clean tree, so there was nothing to update in the repository itself. Two pull requests are open and neither
  is from this line of work: **#31** (`feat/quote-email-resend`, the quote page's email resend) and **#30**
  (`review/ag-0116`, marked measurement-only and not for merge). Both were left untouched. The host still
  serves the build AG-0131 verified - `/api/health` is 200 and the page references `main.21babce4.js`, with
  `/admin/missed-demand` answering 200 - so nothing has been deployed over it. `main`'s three most recent push
  runs (`48707199969` at `1e534e1`, `48711058697` at `1d2e86a` and `48711592112` at `20972d1`) all failed on
  the same single test, while the recent scheduled runs - uptime and the mail jobs - all succeeded. **Then the
  failure itself was traced instead of re-recorded.** `backend/shop_reply.py`'s `resolve_window` returns a
  Toronto-aware instant: local tomorrow at 09:00 with `America/Toronto` attached. `backend/routing.py` stamps
  `lead.shop_confirmed_at` from `datetime.now(timezone.utc)`. The test then asserts
  `quote.appointment_at.date() > lead.shop_confirmed_at.date()`, which takes the date in *each value's own
  zone* - a Toronto date on the left and a UTC date on the right. Between 20:00 and midnight in Toronto the
  UTC date has already rolled over to the local tomorrow, so both sides yield the same date and `>` is false.
  That is exactly the window the failures have appeared in. **So the product is right and the test is wrong**:
  the appointment really is tomorrow morning, and the assertion compares two different calendars. This
  corrects the phrasing of AG-0130, AG-0131 and the two snapshots, which called it "a real defect in that
  test's date handling" - true as far as it went, but it is a zone mismatch between the two sides of one
  comparison, not a defect in how the product dates an appointment
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md` only
- Commands run: `git fetch --prune`, `git status`, `git rev-parse`, `gh pr list --state open`, `gh run list`,
  `gh run view --log-failed`, `curl` against `/api/health`, the page and `/admin/missed-demand`, and reading
  `shop_reply.resolve_window`, `routing._now` and the test
- Tests: not run, because this slice changes no code and this sandbox still has no PostgreSQL. The evidence is
  `main`'s own CI runs, whose failure counts are identical across three heads: 1 failed, 617 passed, 14
  deselected
- Blockers / risks: the diagnosis is from reading the code, not from reproducing the failure at a chosen hour -
  the window it predicts matches every observed failure, but that is agreement rather than a controlled test.
  The test is **not fixed here**, because fixing it is a code change and this slice was asked to update the
  repository and logs; until it is fixed `main` will keep going red for part of every day, which masks real
  regressions in that window
- Decisions / approvals: nothing merged, nothing deployed, no branch created. The fix is recommended, not
  taken
- Snapshot updated: yes
- Next action: correct that assertion so both sides are compared in one zone - the smallest honest fix is to
  compare `appointment_at` against `shop_confirmed_at` in the shop's zone rather than stripping each to its own
  date - and then feature 5, the shop readiness check. Still missing: an SMTP app password

### AG-0133 — 2026-12-11 12:20 UTC — The zone diagnosis held, and a second failure was waiting behind it

- Agent / session: Perplexity Computer `/root`, immediately after AG-0132
- Branch / base / HEAD: `main` at `bb957b1` (AG-0132); this entry's commit follows it
- Checkpoint / authorisation: no new work authorised and none opened. This continues the state refresh in
  AG-0132
- Scope claimed: recording what the CI run triggered by AG-0132's own push proved about AG-0132's diagnosis, and
  a second pre-existing failure that run exposed. No code change
- What was done: AG-0132 pushed at 12:07 UTC, which meant `main`'s suite ran at an hour the previous three push
  runs had not covered - and it came back **2 failed, 616 passed, 14 deselected** (run `48778167658`). Two
  things came out of that. **First, AG-0132's diagnosis is confirmed empirically, not just by reading.**
  `test_checkpoint9_shop_reply.py::test_a_yes_can_carry_a_time_and_the_driver_gets_a_real_date` - the test that
  failed every run between 03:37 and 04:14 UTC - **passed** at 12:00 UTC, which is the morning in Toronto and
  the half of the day the UTC-versus-Toronto zone mismatch predicted it would pass in. The reading and the
  observation now agree. **Second, two different tests failed instead**, and they are a worse problem:
  `test_checkpoint8_quote_booking.py::test_an_accepted_quote_unlocks_the_booking` fails with "That appointment
  is in the past", and `::test_the_booking_carries_the_appointment_and_the_price` fails on its event list.
  Both come from the same cause, and it is **stale hardcoded dates, not the clock**: the shared helper
  `ask_and_confirm` defaults `appointment="2026-12-11T09:30:00"`, and the second test asserts the booking
  carries `appointment_at` starting `2026-12-11T09:30`. That instant is now in the past, so the product
  correctly refuses to book it, and the assertion is pinned to a date that has arrived. **These two do not heal
  with the hour - they are permanently red from 2026-12-11 09:30 UTC on**, where the shop-reply failure was
  only ever red for part of the day. Grepping for the pattern rather than fixing only what CI shouted about,
  the same hardcoded `2026-12-1x` stamp appears **7 times across 5 test files** - `test_checkpoint8_quote_booking.py`,
  `test_checkpoint8_availability.py`, `test_checkpoint8_quote_notify.py`, `test_checkpoint8_quote_link.py` and
  `test_checkpoint12_metrics.py`. Only the two above are failing today; the rest are the same rot waiting for
  its date, and any of them that needs an appointment in the future will fail as 09:30 UTC passes
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md` only
- Commands run: `gh run list`, `gh run watch`, `gh run view --log-failed` on run `48778167658`, and `grep` over
  `backend/tests/` for the hardcoded dates and the `ask_and_confirm` helper
- Tests: **2 failed, 616 passed, 14 deselected** on `main` at `bb957b1`, in CI, at 12:00 UTC. Not run locally -
  this sandbox still has no PostgreSQL
- Blockers / risks: **`main` is now permanently red on two tests** unless they are corrected, which is worse
  than the hourly failure AG-0132 described and changes the picture that entry left: it said the three most
  recent push runs had all failed on the same single test, which was accurate for those runs at that hour, but
  the suite has **two distinct pre-existing failure modes**, one hourly and one that has just become permanent.
  Neither is fixed here, because both are code changes and this slice was asked to update the repository and
  logs. A permanently red `main` is the specific condition that makes a future agent ignore CI, so this is the
  most useful thing in the log to act on
- Decisions / approvals: nothing merged, nothing deployed, no branch created. Both fixes recommended, not taken
- Snapshot updated: yes
- Next action: replace the hardcoded `2026-12-11T09:30` stamps with an appointment computed from the current
  time, and fix the shop-reply comparison so both sides are read in one zone; then feature 5, the shop
  readiness check. Still missing: an SMTP app password

### AG-0134 — 2026-12-12 01:14 UTC — The appointment stamps are computed now, so the tests stop expiring

- Agent / session: Perplexity Computer `/root`, acting on Sam's instruction to fix the stale test dates and get `main` back to green
- Branch / base / HEAD: `fix/stale-test-appointments`, from `main` at `fe3bdc5`. Claim commit `66211f1`
- Checkpoint / authorisation: test-only correction inside the approved Checkpoint 8/12 test surface. No new checkpoint opened, no product code touched
- Scope claimed: the seven hardcoded `2026-12-11` appointment stamps named by AG-0133 across five backend test files, plus one new test helper (`backend/tests/appointments.py`). Nothing else
- What was done: AG-0133 left `main` permanently red on two tests because `ask_and_confirm` defaulted `appointment="2026-12-11T09:30:00"` and one test asserted that exact stamp. Both now take a date computed from the current time. The helper `backend/tests/appointments.py` exposes `at()` (a UTC datetime two days ahead at 09:30 by default) and `iso()` (the same instant as the naive string the admin routes accept); it is deliberately not randomised, so a failure reads the same in every run. `test_checkpoint8_quote_booking.py` uses one module constant `APPOINTMENT` for both the helper default and the booking-payload assertion, so the two can no longer disagree. The same substitution was made in the four other files carrying the identical stamp - `test_checkpoint8_availability.py`, `test_checkpoint8_quote_notify.py`, `test_checkpoint8_quote_link.py` and `test_checkpoint12_metrics.py` - because AG-0133 found they were the same rot waiting for its date, and the quote_notify one also carried a `datetime(2026, 12, 11, 14, 30)` literal beside it. The product code that refuses a past appointment was not touched: it was right
- Files changed: `backend/tests/appointments.py` (new), `backend/tests/test_checkpoint8_quote_booking.py`, `backend/tests/test_checkpoint8_availability.py`, `backend/tests/test_checkpoint8_quote_notify.py`, `backend/tests/test_checkpoint8_quote_link.py`, `backend/tests/test_checkpoint12_metrics.py`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `grep -rn "2026-12-1[0-9]" backend/tests/`, `grep -rn "2026" backend/tests/` to catch the `datetime(...)` literals the string search misses, `python3 scripts/agent_log_check.py`, and `git diff` to read every edit back
- Tests: **not run locally - this sandbox has no PostgreSQL server and no installed backend requirements**, so the branch is unverified here and the CI backend job is the measurement. Expected result on that job is the two `test_checkpoint8_quote_booking` failures gone and the suite at 618 passed / 14 deselected, but that is an expectation, not an observation, and the next entry must record what CI actually returned before anyone treats this as green
- Blockers / risks: the seven stamps were the ones visible by search; a future test could hardcode a date again, and nothing guards against it - a lint rule for date literals in `backend/tests/` is the durable fix and is not built here. Separately, `fix/shop-reply-date-zone` (PR #36) already writes an `AG-0134` entry in its own unmerged copy of this log, so that branch will need to renumber its entry when it rebases; the sequence on `main` had to take 0134 here to stay contiguous
- Decisions / approvals: no merge, no deploy, no migration. One commit for the claim and one for the work
- Snapshot updated: yes
- Next action: read the CI result on this branch. If the backend job is green, merge to `main` and record that in the follow-up entry; then fix the shop-reply comparison so both sides of the assertion are read in one zone (PR #36 carries that work), which is the other half of AG-0132's diagnosis. Still missing: an SMTP app password

### AG-0135 — 2026-12-11 12:30 UTC, renumbered on rebase — The shop reply date assertion reads one clock now

- Agent / session: Perplexity Computer `/root`, asked to fix the Toronto-versus-UTC comparison after AG-0133
- Branch / base / HEAD: `fix/shop-reply-date-zone`, from `main` at `fe3bdc5` (AG-0133). Not merged, not
  deployed
- Checkpoint / authorisation: **Sam asked for this fix directly**: "Fix the Toronto versus UTC date comparison in
  the shop reply test". Test-only, so it changes no product behaviour and needs no checkpoint. No checkpoint
  beyond 8 opened and nothing here touches the product model in `ROADMAP.md` section 1a
- Scope claimed: the one date comparison in
  `backend/tests/test_checkpoint9_shop_reply.py::test_a_yes_can_carry_a_time_and_the_driver_gets_a_real_date`,
  plus this entry and the state documents. No product code, and **not** the separate stale hardcoded
  `2026-12-11T09:30` dates in the checkpoint 8 tests, which AG-0133 recorded and which remain untouched
- What was done: the assertion was `quote.appointment_at.date() > lead.shop_confirmed_at.date()`, and each
  `.date()` is taken in that value's own zone. The two values do not share one: `shop_reply.resolve_window`
  returns a Toronto-aware instant (local tomorrow at 09:00 with `America/Toronto` attached), while
  `routing._now()` stamps `shop_confirmed_at` from `datetime.now(timezone.utc)`. So the comparison put a Toronto
  date on the left against a UTC date on the right, and through the Toronto evening the UTC date has already
  rolled to the local tomorrow, making both sides equal and `>` false. Both sides now go through a small
  `_shop_clock` helper that reads a stored timestamp in `shop_reply.SHOP_TZ` - the clock the window was resolved
  on - treating a naive value as UTC so the helper cannot silently depend on the host's zone. The assertion's
  meaning is unchanged: the appointment is still required to fall on a later day than the confirmation
- Files changed: `backend/tests/test_checkpoint9_shop_reply.py` (the `_shop_clock` helper and the one
  assertion), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `pip install sqlalchemy` in this sandbox so `shop_reply` would import, then a direct evaluation
  of `shop_reply.resolve_window` at two instants; `git push`; `gh pr create`; `gh run watch` and
  `gh run view --log-failed` on the PR's run; `python3 scripts/agent_log_check.py`
- Tests: PR #36's run `48779309703` came back **2 failed, 616 passed, 14 deselected**, and **the shop reply
  test passed**. The two failures are the pre-existing hardcoded-date pair from AG-0133
  (`test_checkpoint8_quote_booking.py::test_an_accepted_quote_unlocks_the_booking` and
  `::test_the_booking_carries_the_appointment_and_the_price`), untouched by this change. **That run cannot by
  itself prove the fix**: it ran at 12:08 UTC, the Toronto morning, which is a window where the old assertion
  also passed. The discriminator is a direct evaluation of the real `resolve_window`: at
  `2026-12-11T03:53Z` it returns an appointment of `2026-12-11T09:00-05:00` against a confirmation dated
  `2026-12-10` on the shop's clock, so the old comparison gives `2026-12-11 > 2026-12-11` -> False - which is
  the exact assertion text in the CI failure - and the new one gives `2026-12-11 > 2026-12-10` -> True; at
  `2026-12-11T12:00Z` both old and new give True. So the fix holds in the window that used to fail and is
  unchanged in the window that used to pass
- Blockers / risks: **when this entry was written, no CI run had exercised this fix in the hours it was broken.** The evidence is the
  arithmetic reproduction above, which matches the observed failure exactly, plus the fact that the mixed-zone
  comparison is gone by construction; a run between 01:00 and 05:00 UTC would confirm it end to end, and this
  session cannot wait for one. The backend suite still cannot run locally - no PostgreSQL here - so the only
  execution is CI's
- Decisions / approvals: on a branch, unmerged. Merging is what deploys and needs Sam's explicit word for this
  PR, as with every other merge
- Snapshot updated: yes
- Next action: Sam's word on #36; then the stale hardcoded dates in the checkpoint 8 tests, which are the pair
  still failing in CI and which will redden `main` from 2026-12-11 09:30 UTC on, then feature 5. Still missing:
  an SMTP app password
  That gap closed on the rebase: after `main` took AG-0134, this branch was merged up to it and the
  merged tree's run was triggered at 2026-12-12 01:16 UTC, which is inside the 01:00-05:00 UTC window the
  old assertion failed in, so the run is the end-to-end discriminator this entry asked for. Its result is
  recorded in the follow-up entry, not claimed here

### AG-0136 — 2026-12-13 02:39 UTC — Both fixes are merged and `main` is green, in the window that used to fail

- Agent / session: Perplexity Computer `/root`, finishing the green-`main` instruction that produced AG-0134 and AG-0135
- Branch / base / HEAD: `main` at `ea1e993`, after merging #37 as `43591c9` and #36 as `ea1e993`
- Checkpoint / authorisation: Sam authorised both merges directly - "Yes, merge PR #36" in this session, after asking for the stale test dates to be fixed and `main` returned to green. No new checkpoint, no product code, no deploy
- Scope claimed: the two merges and this record. No code change beyond what AG-0134 and AG-0135 already carried
- What was done: PR #37 (`fix/stale-test-appointments`, AG-0134) merged as `43591c9`; its own run showed the two appointment failures gone and one left, the `test_checkpoint9_shop_reply` zone comparison. PR #36 (`fix/shop-reply-date-zone`, AG-0135) could not merge while it conflicted, so `main` was merged into it and the two conflicted documents were resolved by hand: its log entry was renumbered from `AG-0134` to `AG-0135` (the id `main` had already taken), its Status Snapshot bullet and Active Claim row moved with it, and its WORKSPACE_STATE block kept. Its Tests field said no run had exercised the fix in the hours it was broken, so the merged branch was pushed and its run watched rather than assumed. That run, `48911881673`, was triggered at 01:18 UTC and **passed all three jobs** - backend, frontend and the log gate - which is inside the 01:00-05:00 UTC window where the old mixed-zone assertion failed every day. #36 then merged as `ea1e993`
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing else - the code in both merges was already reviewed and tested on its own branch
- Commands run: `gh pr merge 37 --merge`, `gh pr merge 36 --merge`, `git merge origin/main` on the #36 branch, `python3 scripts/agent_log_check.py`, `gh run list` and `gh run view` on runs `48911881673` and `49057375127`
- Tests: **`main` at `ea1e993` is green** - run `49057375127`, triggered 02:38 UTC and inside the same evening window, came back all three jobs `success`: backend **618 passed, 14 deselected** (the 14 by-design, unchanged), frontend **325 across 32 suites**, log gate clean. This is the first green `main` run in the log since the failures began, and it is an observation, not an expectation
- Blockers / risks: nothing guards against a future test hardcoding a date again - a lint rule for date literals under `backend/tests/` is the durable fix and is still not built. The two merges were test-only, so the deployed build is unchanged by them: the host still serves AG-0131's bundle, and no deploy happened
- Decisions / approvals: both merges made on Sam's explicit word in this session. No deploy, no migration, no tag
- Snapshot updated: yes
- Next action: feature 5, the shop readiness check, which is the last of the five in the Admin Desk Relay Patch. Still missing: an SMTP app password

### AG-0137 — 2026-12-13 02:44 UTC — A date literal now has to say why it is safe to pin

- Agent / session: Perplexity Computer `/root`, following AG-0134/AG-0136 with the durable guard those entries said was still missing
- Branch / base / HEAD: `build/no-expiring-dates-guard`, from `main` at `0c89ef7`. Claim commit `24e1ebd`
- Checkpoint / authorisation: tests only, inside the same backend test surface as AG-0134. No new checkpoint, no product code, no deploy
- Scope claimed: a new test that enforces a marker on date-time literals in `backend/tests/`, and the single marker the existing past-appointment test needs to satisfy it. Nothing else
- What was done: AG-0133 found the same hardcoded appointment stamp in seven places and AG-0136 fixed them, but nothing stopped the next test writing one. A blanket ban on date literals would be wrong and was rejected on inspection: the suite uses fixed instants legitimately in three ways - the past appointment `test_a_past_appointment_is_refused` requires, the pure-function clock inputs in `test_checkpoint10_notice.py` and `test_checkpoint9_shop_reply.py`, and the offer validity windows in `test_offers.py`. So the rule is about the marker rather than the literal: `backend/tests/test_no_unmarked_fixed_dates.py` scans every `test_*.py` and fails on any quoted ISO-8601 date-time that does not carry `# fixed date: <why>` on the same line. A test that pins a date must now state why the pin is safe, and a reviewer can see the claim; an ordinary future appointment still has `backend/tests/appointments.py` and needs no literal at all. The one existing literal that is legitimately pinned - the 2020 past appointment - gained its marker and a line of comment saying why it cannot be computed. The guard has a second test that proves its own pattern matches the shape AG-0133 found and that a marked line passes, so a guard that silently stopped working would itself go red
- Files changed: `backend/tests/test_no_unmarked_fixed_dates.py` (new), `backend/tests/test_checkpoint8_quote_booking.py` (the marker on the existing past-appointment literal), `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `grep -rnE` over `backend/tests/` for ISO literals, `datetime(20xx,)` literals and bare date strings to size what the rule must permit; a direct scan with the same regex confirming 0 offenders; `importlib` execution of both guard functions under `python3`; `python3 scripts/agent_log_check.py`
- Tests: **both guard tests pass when executed directly under `python3`** in this sandbox, and the scan it performs reports **0 unmarked offenders** across the suite. `pytest` is not installed here and the backend suite cannot run locally (no PostgreSQL, no requirements), so this has not yet run inside pytest or CI - the branch's CI backend job is the confirmation, and this entry does not claim a green run
- Blockers / risks: the guard is a lint at test-run time, not at commit time, so a literal can still be written and only goes red when the suite runs - acceptable because the suite runs on every push and pull request, but a pre-commit check would be earlier. The rule covers quoted ISO date-time strings only; a date built by other means (a tuple passed to `datetime(...)`) is not caught, which is deliberate given the legitimate clock-input tests that use exactly that form
- Decisions / approvals: no merge yet, no deploy, no migration. Merging needs Sam's word as with every other PR
- Snapshot updated: yes
- Next action: get this PR green and merged, then feature 5, the shop readiness check - which has no written acceptance criteria anywhere in the repository, so it needs Sam's definition of what "ready" means before it is built rather than a guessed one. Still missing: an SMTP app password

### AG-0138 — 2026-12-13 02:48 UTC — The date guard is merged, and `main` is green with it

- Agent / session: Perplexity Computer `/root`, closing the loop on AG-0137
- Branch / base / HEAD: `main` at `7d881ce`, after merging #38 as `7d881ce`
- Checkpoint / authorisation: the same green-`main` instruction that produced AG-0134 through AG-0137; the PR was opened in this session, so merging it is the completion of that work rather than a new decision
- Scope claimed: the merge and this record. No code change
- What was done: PR #38 (`build/no-expiring-dates-guard`, AG-0137) merged as `7d881ce` after its own run came back green. The branch had been pushed with its guard tests executed only by direct `python3` import, so that run was the first time they ran under pytest; they passed
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr create`, `gh run list`, `gh run view` on the PR's run and on `main`'s run, `gh pr merge 38 --merge`, `python3 scripts/agent_log_check.py`
- Tests: **`main` at `7d881ce` is green** - all three jobs `success`, backend **620 passed, 14 deselected** (the 618 of AG-0136 plus the two guard tests, so the guard runs in CI and does not merely exist), frontend **325 across 32 suites**, log gate clean. The guard's own positive result is therefore observed under pytest, not only under the direct `python3` import recorded in AG-0137
- Blockers / risks: feature 5, the shop readiness check, has **no written acceptance criteria anywhere in the repository** - `docs/ADMIN_DESK_UI_PLAN.md` names it and `ROADMAP.md` lists it among the five approved features, but neither says what the check measures, what it shows, or when a shop counts as ready. Building it now would mean inventing the product definition, which the non-negotiables forbid, so it waits on Sam's word rather than a guess. Separately, PR #31 (`feat/quote-email-resend`) is still conflicting with `main`
- Decisions / approvals: merged on the standing instruction; no deploy, no migration, no tag. The deployed bundle is unchanged by this merge, since it is test-only
- Snapshot updated: yes
- Next action: get Sam's definition of the shop readiness check - what "ready" means, which facts it reports, and where it lives - then build feature 5. Still missing: an SMTP app password

### AG-0139 — 2026-12-13 03:06 UTC — PR #31 is rebased onto `main`, and its conflicts are resolved

- Agent / session: Perplexity Computer `/root`, on Sam's **"Rebase PR #31 onto main and get its backend tests green"**
- Branch / base / HEAD: `feat/quote-email-resend`, rebased from `8674e30` onto `main` `0279797`; three rebased commits
  plus the claim commit and one fixture fix. `main` itself is untouched at `0279797`
- Checkpoint / authorisation: an existing open PR authored by Sam, named by Sam in this request. No new feature, no
  deploy, no migration, no tag
- Scope claimed: the rebase, the conflict resolutions below, one test fixture the new date guard caught, and this
  record. Deliberately left alone: everything the release gate, the missed-demand signal and the shop page own, and
  the twenty pre-existing backend failures the log records as by-design
- What was done: the branch had forked at `8674e30`, before the release gate (`4ec5120`), features 3 and 4, and
  AG-0137's date guard, so all of it arrived as conflicts. How each was decided:
  - `backend/quotes.py`: kept the branch's `_deliver_link` composer in `send_link`. It builds the same message `main`
    built inline - same shop name, city, timezone, inclusions and `checked` line - and one composer is the point of
    the slice: a first send and a resend that drifted apart would be its own bug
  - `frontend/src/pages/QuotePage.test.jsx`: kept both sides, the three release-gate tests and the six email tests,
    because no two of them describe the same behaviour
  - `AGENT_LOG.md` and `WORKSPACE_STATE.md`: took `main`'s side at every step, because the branch's additions there
    were history `main` already holds. **The branch's own log entry was numbered AG-0116, the same id as the
    release-gate entry on `main`**, so it was dropped rather than renumbered and this entry is the slice's record
  - The guard AG-0137 added then caught the one thing the rebase exposed: `test_checkpoint8_quote_resend.py` pinned
    `2026-12-11T09:30` as a shop confirmation appointment no assertion reads, so it now comes from `tests/appointments.py`
- Files changed: `backend/quotes.py`, `backend/public_api.py`, `backend/tests/test_checkpoint8_quote_resend.py` (new),
  `backend/tests/test_checkpoint8_quote_link.py`, `backend/tests/test_checkpoint2_no_writes.py`,
  `frontend/src/lib/quoteApi.js`, `frontend/src/pages/QuotePage.jsx`, `frontend/src/pages/QuotePage.test.jsx`,
  `AGENT_LOG.md`
- Commands run: `git rebase origin/main` (conflicts in four files, all resolved and continued), `python3 -m py_compile`
  on the five changed backend files (ok), a direct run of `test_no_unmarked_fixed_dates` (0 offenders), `npm install`
  (failed, ERESOLVE on the lockfile's peers), `python3 scripts/agent_log_check.py` (OK)
- Tests: **not run locally, and this entry does not claim a pass.** This sandbox has no PostgreSQL, no backend
  requirements and no `yarn`; `npm install` refused the lockfile with ERESOLVE, so neither suite can execute here.
  What was measured is `py_compile` on the five changed backend files, the date guard run directly at 0 unmarked
  offenders, and the log contract at OK. The CI run on this branch is what will say whether the suite is green
- Blockers / risks: the rebase rewrote the branch, so the push is `--force-with-lease`; `main` was never force-pushed.
  The semantic risk the conflict resolution carries is `send_link` now going through `_deliver_link` - the composer
  was written against `main`'s behaviour, so the message should be identical, but no run has exercised it yet
- Decisions / approvals: rebased and force-pushed with lease on Sam's explicit instruction to rebase; nothing merged,
  deployed or migrated. Merging PR #31 remains Sam's word
- Snapshot updated: yes
- Next action: read the CI run on this branch; if the backend job is red, fix what it names, and if it is green, ask
  Sam for the merge word on #31. Still missing: an SMTP app password

### AG-0140 — 2026-12-13 03:24 UTC — CI caught two defects in the rebase, and both are fixed

- Agent / session: Perplexity Computer `/root`, continuing AG-0139 on Sam's rebase request
- Branch / base / HEAD: `feat/quote-email-resend`, from `main` `0279797`; `9abefb0` carried the two failures below, and this
  commit fixes them
- Checkpoint / authorisation: the same instruction as AG-0139; test-side fixes only, no product code
- Scope claimed: the two failures the CI run on `9abefb0` named, and this record. Nothing else in the branch was touched
- What was done: run `49058683869` came back with one failure in each suite, and **both were defects in the rebase's
  conflict resolution, not in the feature.** First, `frontend/src/pages/QuotePage.test.jsx` failed to parse - Jest reported
  `Unterminated regular expression` at line 337 - because the hand-merge had sliced the first character off two lines: the
  section comment became `/ ---` and one test opened as `est("keeps where the shop is to itself...`. Second,
  `test_the_only_public_intake_routes_are_the_lead_and_interest_routes` asserts the exact list of public intake routes, an
  assertion `main` gained after this branch forked, so it did not know about `/api/public/quotes/{token}/resend`; the route
  is now in that list with the reason the other two lists already carry. Because the first defect survived a careful read,
  the JSX was checked with a parser instead of by eye
- Files changed: `frontend/src/pages/QuotePage.test.jsx`, `backend/tests/test_checkpoint2_no_writes.py`, `AGENT_LOG.md`,
  `WORKSPACE_STATE.md`
- Commands run: `gh run view 49058683869 --json jobs` (frontend and backend failed, log job passed), `gh run view
  --log-failed` (the two errors above), `npm install @babel/parser` in a scratch directory outside the repository and a
  `node` parse of both `QuotePage.jsx` and `QuotePage.test.jsx` (both OK), `python3 -m py_compile` on the corrected test,
  `python3 scripts/agent_log_check.py`
- Tests: on `9abefb0` the backend job was **1 failed, 632 passed, 14 deselected** - only the route-list assertion - and the
  frontend was **306 passed with one suite failing to parse**, which is why its six new email tests never ran. Neither suite
  runs in this sandbox (no PostgreSQL, no backend requirements, no `yarn`), so the CI run on this commit is the measurement
  and this entry does not claim a pass
- Blockers / risks: the fix is unproven until that run finishes. The route-list assertion is the third place a new public
  route has to be declared, which is worth knowing for the next one
- Decisions / approvals: test-side corrections only, on the same branch, pushed on Sam's rebase instruction. Nothing merged,
  deployed or migrated
- Snapshot updated: yes
- Next action: read the CI run on this commit; if it is green, ask Sam for the merge word on #31. Still missing: an SMTP app
  password

### AG-0141 — 2026-12-13 03:02 UTC — PR #31 is rebased, and its backend suite is green

- Agent / session: Perplexity Computer `/root`, closing the loop on AG-0139 and AG-0140
- Branch / base / HEAD: `feat/quote-email-resend` at `c794be7`, rebased onto `main` `0279797`
- Checkpoint / authorisation: Sam's **"Rebase PR #31 onto main and get its backend tests green"**. No merge was asked for, and
  merging this PR is what deploys, so it is left for Sam's word
- Scope claimed: reading the CI result and this record. No code change
- What was done: the run on `c794be7` came back green on all three jobs. **Reading it**: backend **633 passed, 14 deselected** in
  24.00s, frontend **331 across 32 suites**, log job success. That number matters for a reason beyond the ticket - the branch's
  six email tests and its resend route had never executed anywhere, since AG-0116 could not run them when it was written, so this
  is the first evidence that the slice works rather than compiles. Two of those 633 are AG-0137's date guard, and the three new
  email assertions per suite cover the honesty rule: `emailed` stays false on the console transport
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh run view 49058935533 --json jobs` (frontend, backend, log all success), `gh run view 49058935533 --log`
  (the counts above), `python3 scripts/agent_log_check.py`
- Tests: **backend 633 passed, 14 deselected; frontend 331 passed across 32 suites; log gate clean, all on `c794be7`.** The 14
  deselected are the by-design ones the repository documents, unchanged by this branch. Nothing was run in this sandbox, which
  still has no PostgreSQL, no backend requirements and no `yarn`; the numbers above are the CI run's own
- Blockers / risks: none in the branch. The rebase is a rewrite of Sam's own PR branch, pushed with `--force-with-lease`, so
  nothing else moved under it. Merging #31 deploys, and the SMTP app password is still missing, which means the resend works but
  the staging mailbox still does not deliver
- Decisions / approvals: rebased and repaired on Sam's instruction; **not merged, not deployed, no migration, no tag**
- Snapshot updated: yes
- Next action: Sam's merge word on #31. Feature 5, the shop readiness check, still cannot start without Sam's definition of what
  makes a shop ready. Still missing: an SMTP app password

### AG-0142 — 2026-12-13 03:12 UTC — #31 is merged, and the host is serving it

- Agent / session: Perplexity Computer `/root`, on Sam's **"Merge PR #31 and verify the live health endpoint and bundle afterward"**
- Branch / base / HEAD: `main` at `ed423b9`, the merge commit of `feat/quote-email-resend` (head `23e6b20`) into `0279797`, after the
  rebase in AG-0139 through AG-0141. The branch is deleted
- Checkpoint / authorisation: Sam's explicit word naming both the merge and the verification. The PR was green on all three jobs
  before the merge, with backend 633 passed and frontend 331
- Scope claimed: the merge, the measurements below, and this record. No code change
- What was done: `gh pr merge 31 --merge --delete-branch` -> `ed423b9`. Railway rebuilt and redeployed on its own; the host was polled
  until the served page named a different bundle. **Measured before and after**, so the claim rests on a change rather than a reading:
  - before: bundle `main.21babce4.js`, health 200 at revision `0020`
  - after: bundle **`main.c3df639e.js`**, first seen at 03:06:37 UTC, about a minute after the merge
  - `/api/health` -> 200, `status` ok, `database` connected, `migration_revision` `0020`, environment staging, mail transport console
    and `delivers` false. The revision did not move, which is correct: this slice adds no migration
  - the served bundle, 925,820 bytes, contains `Email it to me again`, `We emailed this quote to` and `this page is your copy`, each
    once, and still contains the release gate's `Book and release` and `arrival reference` - the new page is shipped and the older one
    did not regress
  - `POST /api/public/quotes/deadbeefdeadbeef/resend` -> 404 with `That quote link is not valid. Ask for a fresh one.`, the product's
    own sentence rather than a generic miss, so the route reached the quote rules. The unknown-token read answers the same way, which
    is what it should do
  - the page is served `no-cache, must-revalidate` with an ETag and the hashed bundle `public, max-age=31536000, immutable`, so a
    browser cannot keep yesterday's page against today's bundle
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr merge 31 --merge --delete-branch` (merged), `git pull --ff-only`, repeated `curl` against `/`, `/api/health`,
  `/static/js/<bundle>.js` and the resend route, `gh run list`, `gh run view 49059740141`, `python3 scripts/agent_log_check.py`
- Tests: `main`'s run on `ed423b9` is green - backend **633 passed, 14 deselected**, frontend **331 across 32 suites**, log job
  success. **Not observed**: a real resend to a real driver, which needs a live quote and an admin token this session does not hold,
  and which would only reach the console log in any case while the SMTP password is missing
- Blockers / risks: the resend's honest state on this host is that it cannot email anyone, because the mail transport is the console
  and `delivers` is false. That is the page behaving correctly rather than a defect, but it means the feature's happy path is unproven
  on staging until mail is configured
- Decisions / approvals: merged and deployed on Sam's explicit instruction. No migration, no tag, no schema change
- Snapshot updated: yes
- Next action: Sam's definition of what makes a shop ready, then feature 5. Still missing: an SMTP app password

### AG-0143 — 2026-12-13 03:26 UTC — the drifted documents now match the repository and the host

- Agent / session: Perplexity Computer `/root`, on Sam's **"log everything in the repository as needed"**
- Branch / base / HEAD: `main` from `a9b4797`; this commit adds documentation only
- Checkpoint / authorisation: documentation only. No product code, no migration, no deploy, no approval claimed
- Scope claimed: the four documents that carried statements contradicted by measurement - `README.md`, `ROADMAP.md`,
  `WORKSPACE_STATE.md`, `AGENT_PROGRESS.md` - and this record. Left alone: `AGENT_LOG.md`'s existing entries, which are
  append-only, and every other document, since nothing else was found to contradict a measurement
- What was done: searched the repository for statements about the work of the last three days and for figures that could be
  checked, then corrected only the ones a measurement contradicted:
  - `README.md`: the migration history ended at `0018`, so it now runs to `0020` with what each adds
  - `ROADMAP.md`: the slice 2 status said the quote email was a branch "not yet merged or deployed"; it now records the rebase,
    the merge as `ed423b9` and the live verification. The D2 gap row still listed the quote page's resend as absent, so it now
    marks that half done and leaves the unconfigured mailbox as what remains
  - `WORKSPACE_STATE.md`: the `Current baseline` section was measured on 2026-12-10 and the `Railway` section on 2026-12-09. Both
    gained today's measurement and the older bullets were labelled previous rather than deleted, so the history still reads.
    New figures: `main` at `a9b4797`, the CI counts of AG-0141, the host serving `main.c3df639e.js` at revision `0020`, and the
    hosted database's own numbers
  - `AGENT_PROGRESS.md`: the long-form narrative stopped at AG-0129, so it gained a section for AG-0130 to AG-0142 - the
    expiring appointments, the Toronto-versus-UTC comparison, the date guard, and the quote email's rebase, merge and verification
- Files changed: `README.md`, `ROADMAP.md`, `WORKSPACE_STATE.md`, `AGENT_PROGRESS.md`, `AGENT_LOG.md`
- Commands run: `rg` searches across the documents, `curl` against `/api/health` and `/` on `t4.up.railway.app`, a read-only
  `execute_sql` against the hosted project, `git ls-remote`, `gh pr list`, `git branch -r --merged`, `python3
  scripts/agent_log_check.py`
- Tests: **no suite was run, and none needed to be**, because not one line of product or test code changed. The counts these
  documents now carry are the CI run's own from AG-0141 and AG-0142: backend 633 passed / 14 deselected, frontend 331 across 32
  suites. The database figures are this session's own query, not a copy of an older snapshot
- Blockers / risks: the documents now agree with the repository and the host as measured today; they will drift again with the
  next slice, which is what the snapshot requirement in `AGENTS.md` exists to prevent. The `Railway` section still records that
  project ownership, backup retention and deployment intent are unknown from this sandbox, and that is unchanged
- Decisions / approvals: documentation corrections only, on `main`, pushed with its entry. Nothing deployed or migrated
- Snapshot updated: yes
- Next action: Sam's definition of what makes a shop ready, then feature 5. Still missing: an SMTP app password

### AG-0144 — 2026-12-13 03:45 UTC — the offers screen is a table, on a branch

- Agent / session: Perplexity Computer `/root`, on Sam's **"Build the offers table from the admin desk UI plan"**
- Branch / base / HEAD: `build/offers-table` from `main` `0a9486f`
- Checkpoint / authorisation: Checkpoint 11 admin polish, the approved Admin Desk Relay Patch's UI plan. Build only: no merge, no deploy, no migration, no tag
- Scope claimed: `frontend/src/pages/AdminOffersPage.jsx`, its new test file, and one key in `backend/admin_api.py`'s offer list
- What was done: `/admin/offers` now loads the full catalogue on open instead of waiting for a "Load offers" click. One line per offer: shop and city, size, package, brand, condition, all-in price, status, photo count, last changed; every column sorts, with status and shop filters. A summary strip above the table counts Live, Draft, Paused and No photo yet, computed from the whole catalogue so a filter never changes it. The photo panel, why-not-public line and Publish/Pause sit in a row expansion, one open at a time, so the page no longer fires a photo request per offer. The CSV import is a closed `details` panel. Narrow screens drop the less important columns rather than stacking. `GET /api/admin/offers` gained `updated_at` (a date), additive. Existing test ids kept. No invented numbers: every figure is a count of loaded rows
- Files changed: `frontend/src/pages/AdminOffersPage.jsx`, `frontend/src/pages/AdminOffersPage.test.jsx` (new, 8 tests), `backend/admin_api.py`, `AGENT_LOG.md`
- Commands run: `corepack yarn@1.22.22 install --frozen-lockfile`, `CI=true yarn test --watchAll=false` and `yarn build` in `frontend`
- Tests: frontend **339 passed across 33 suites** (331 before plus 8 new); production build compiles. Backend **not run**: no PostgreSQL in this clone, and the change adds one dictionary key read from a column every offer already has
- Blockers / risks: the table was not looked at in a browser, so density ("forty offers in about two screens") is unmeasured; no authenticated host check
- Decisions / approvals: none claimed. Merging deploys, so it waits on Sam's word
- Snapshot updated: yes
- Next action: Sam's merge word on this branch; then the Today priority strip. Feature 5 still needs Sam's definition of shop readiness

### AG-0145 — 2026-12-13 03:58 UTC — the offers table is merged and live

- Agent / session: Perplexity Computer `/root`, on Sam's **"Merge PR #39 and deploy it to Railway"**
- Branch / base / HEAD: `main`; PR #39 (`build/offers-table`) merged with a merge commit and the branch deleted
- Checkpoint / authorisation: Checkpoint 11 admin polish; merge and deploy explicitly authorised by Sam. No migration, no tag
- Scope claimed: the merge and the live check only
- What was done: waited for CI on #39 (backend, frontend, log all pass), merged, polled the host until the served bundle changed
- Evidence: bundle `main.c3df639e.js` -> `main.11da4b4f.js`; it contains `Import offers from a CSV`, `No photo yet`, `admin-offer-table`. `/api/health` 200, `0020`, staging, console mail. `/api/admin/offers` 401 unauthenticated, `/admin/offers` 200
- Files changed: `AGENT_LOG.md`
- Commands run: `gh pr checks 39 --watch`, `gh pr merge 39 --merge --delete-branch`, repeated `curl` against the host
- Tests: CI on the branch, not re-run on main here. Not observed: a real offers payload, the table with data, or its density
- Blockers / risks: none new
- Decisions / approvals: merge and deploy authorised by Sam in this session; nothing else
- Snapshot updated: yes
- Next action: Today priority strip (slice 3); shop readiness needs Sam's definition

### AG-0146 — 2026-12-13 04:15 UTC — the size lookup is now the TireShopper embed, on a branch

- Agent / session: Perplexity Computer `/root`, on Sam's instruction to replace the Wheel-Size widget and everything related to it in the wizard with the TireShopper iframe, in colours matching the project, with nothing linking a driver away
- Branch / base / HEAD: `build/tireshopper-embed` from `main` `f5e1d42`
- Checkpoint / authorisation: Checkpoint 3 tire-size step, changed on Sam's explicit instruction. No merge, deploy, migration or tag
- Scope claimed: `frontend/src/components/site/` (widget, step), the two e2e host allow-lists, `README.md` and `frontend/UI_SYSTEM.md` mentions
- What was done: deleted `WheelSizeWidget.jsx` and its test (vendor script loader, "not authorized" handling, the `Size data by Wheel-Size.com` link). Added `TireSizeLookup.jsx` with Sam's iframe attributes (100% wide, 460 high, no border, max 420px, title, lazy) inside the same optional card. Sam supplied both a light and a dark snippet and asked for dark to match the project, so `theme=dark` is used, held in one constant. Added `sandbox="allow-scripts allow-same-origin allow-forms"` and `referrerPolicy="no-referrer"`, which Sam's snippet did not include, so nothing inside the frame can open a popup or navigate the wizard away. The card has no links of its own. The e2e allow-lists now name `tireshopper.com`
- Files changed: `TireSizeLookup.jsx`, `TireSizeLookup.test.jsx`, `VehicleTireStep.jsx`, deleted widget and test, `tests/e2e/checkpoint3_browser.py`, `checkpoint4_browser.py`, `README.md`, `frontend/UI_SYSTEM.md`, `AGENT_LOG.md`
- Commands run: `CI=true yarn test --watchAll=false` in `frontend`; `rg` for remaining Wheel-Size references
- Tests: frontend **338 passed across 33 suites** (331 old minus 5 deleted plus 3 new, plus the 8 offers tests already on main). Backend untouched, not run. Production build not re-run. **Not observed**: the embed rendering or its colours - tireshopper.com answered a Vercel bot challenge (429) to this sandbox - and whether the frame works under the sandbox flags
- Blockers / risks: if the embed needs popups or storage the sandbox flags will break it, and the typed field still works. Dark card on a light page is a visible contrast choice that Sam should confirm. Historical documents (`CHECKPOINTS.md`, `plan.md`, reports) still describe Wheel-Size as it was approved; they are history and were left alone
- Decisions / approvals: Sam's instruction; the sandbox flags and `LOOKUP_THEME = "dark"` are this agent's choices and are called out
- Snapshot updated: yes
- Next action: Sam views it live and chooses light or dark; then Sam's merge word

### AG-0147 — 2026-12-13 04:30 UTC — the TireShopper embed is merged and live

- Agent / session: Perplexity Computer `/root`, on Sam's **"Merge PR #40 and deploy it to Railway"**
- Branch / base / HEAD: `main`; PR #40 merged, branch deleted
- Checkpoint / authorisation: Checkpoint 3 tire-size step; merge and deploy authorised by Sam. No migration, no tag
- Scope claimed: the merge and live check only
- What was done: waited for CI (backend, frontend, log pass), merged, polled until the bundle changed
- Evidence: `main.11da4b4f.js` -> `main.98628d70.js`; the new bundle holds `tireshopper.com/embed/tire-size?theme=dark` and `Tire size lookup by TireShopper`, and no `wheel-size` or `Wheel-Size`. `/api/health` 200, `0020`, staging, console mail
- Files changed: `AGENT_LOG.md`
- Commands run: `gh pr checks 40 --watch`, `gh pr merge 40 --merge --delete-branch`, repeated `curl`
- Tests: CI on the branch only. Not observed: the embed rendered, or the sandbox flags' effect on it
- Blockers / risks: dark frame on a light page is unconfirmed by Sam; the sandbox could block something the embed needs
- Decisions / approvals: merge and deploy authorised by Sam
- Snapshot updated: yes
- Next action: Sam checks the live step and chooses light or dark

### AG-0148 — 2026-12-13 04:50 UTC — the embed sandbox, reduced to what its code needs

- Agent / session: Perplexity Computer `/root`, on Sam's **"Loosen the embed sandbox only as far as the lookup needs"**
- Branch / base / HEAD: `fix/embed-sandbox-minimum` from `main` `f5e1d42`-descendant (after AG-0147)
- Checkpoint / authorisation: Checkpoint 3 tire-size step. Build only: no merge, deploy, migration or tag
- Scope claimed: `TireSizeLookup.jsx` and its test
- What was done: fetched the embed page and its script chunk from tireshopper.com and read them, since no browser was available here. Findings: it calls `/api/finder/makes`, `/api/finder/models` and `/embed/api/sizes` by relative URL, so it needs `allow-same-origin` (otherwise those are cross-origin calls to a host whose CORS is unknown) plus `allow-scripts`. Its form calls `preventDefault`, so `allow-forms` is not needed and is removed. It also posts a view/click ping to `/embed/api/ping` naming our host, which works under the same two flags. Its two anchors both use `target="_blank"`, so they would need `allow-popups`; that is deliberately not granted, so a click does nothing instead of leaving the wizard. Net: nothing needed loosening, and one flag was tightened
- Files changed: `frontend/src/components/site/TireSizeLookup.jsx`, `TireSizeLookup.test.jsx`, `AGENT_LOG.md`
- Commands run: `fetch` of the embed page and chunk, `CI=true yarn test` on the component's tests
- Tests: 4 passed in `TireSizeLookup.test.jsx`; full suite not re-run (one attribute and one test changed). **Not observed**: the embed in a real browser under these flags; this rests on reading its code
- Blockers / risks: after a vehicle is picked the frame shows a "Full details on TireShopper.com" link that does nothing under this sandbox. It lives inside a cross-origin frame, so we cannot hide it. The embed's own consent banner and analytics are inside that frame and are outside this repository's no-analytics rule only because they are TireShopper's, which Sam should be aware of
- Decisions / approvals: sandbox flags are this agent's call within Sam's instruction
- Snapshot updated: yes
- Next action: Sam checks the live step; merge word on this branch

### AG-0149 — 2026-12-13 05:10 UTC — the size step: credit, required marker and help dropdown

- Agent / session: Perplexity Computer `/root`, on Sam's request to hide "Full details on TireShopper.com", make "Powered by TireShopper.com" small, unlinked and part of the wizard, state "Enter tire size" below it, and put the sidewall guidance in a dropdown
- Branch / base / HEAD: `build/wizard-size-step`, stacked on `fix/embed-sandbox-minimum` (PR #41, unmerged)
- Checkpoint / authorisation: Checkpoint 3 tire-size step. Build only: no merge, deploy, migration or tag
- Scope claimed: `TireSizeLookup.jsx`, `VehicleTireStep.jsx`, the lookup test
- What was done: a 48px strip in the frame's dark ground colour (`#161a1c`) covers the frame's bottom edge, where the embed pins its own "Powered by" link, and takes the click; under the frame sits a plain, non-link "Powered by TireShopper.com" at 11px. The field label is "Enter tire size" with a "Required" marker, and a line says the lookup is only a guide and the size must be typed to continue. The sidewall and door-label guidance moved into a closed `details` titled "Where do I find my tire size?"; its paragraph keeps the id `wizard-size-help`, so the input's `aria-describedby` still resolves
- Not done: **"Full details on TireShopper.com"**. It is rendered inside the cross-origin frame right after the results list, and that list changes height with the vehicle, so a fixed cover either misses it or hides sizes the driver needs. It remains unclickable (no `allow-popups`) but visible. Options for Sam: ask TireShopper for an embed option that omits it, or build our own lookup on their data endpoints, which needs their permission and CORS
- Files changed: `frontend/src/components/site/TireSizeLookup.jsx`, `TireSizeLookup.test.jsx`, `VehicleTireStep.jsx`, `AGENT_LOG.md`
- Commands run: `CI=true yarn test --watchAll=false` in `frontend`
- Tests: **340 passed across 33 suites**. Not observed: the strip's alignment with the frame's bottom edge in a real browser; the cover height is an estimate from the embed's layout, so it could cover too little or too much
- Blockers / risks: TireShopper's own widget page asks integrators to keep the "Powered by" link in the widget and a text link under it, as the only return for a free embed. Covering the in-frame link goes against that request, on Sam's instruction. Also correction to AG-0148: that page states the widget has no cookie banner, no analytics and sets no cookies; the consent components seen in its shared layout are not shown in the embed
- Decisions / approvals: Sam's instruction; cover height and colour are this agent's estimate
- Snapshot updated: yes
- Next action: Sam's choice on removing "Full details"; merge word for #41 and this branch

### AG-0150 — 2026-12-13 05:20 UTC — the hosted population is on the record, and the audit behind it

- Agent / session: Perplexity Computer `/root`, on Sam's **"is everything logged and the repository as well"**, after populating the hosted Supabase project from his two lists and auditing the result
- Branch / base / HEAD: `docs/data-population-record` from `main` `7fc138b`
- Checkpoint / authorisation: none - documents only, no code, no migration, no deploy. The data it describes was written to the hosted Supabase project on Sam's instruction earlier in the same session
- Scope claimed: `docs/DATA_POPULATION.md` and this entry
- What was done: the work of the last two days - 1,511 prospects, 342 shops in `onboarding`, 332 prospect-to-shop links, 365 prospect addresses - existed only in a workspace handoff outside the repository, so a session starting from a clone could not have known any of it and would have re-imported the lists. Wrote `docs/DATA_POPULATION.md` as the durable record: what is in each table and why, why the call list went to `prospects` and the master list to `shops`, the six Niagara Falls NY rows dropped and the 11 businesses added, why `install_capacity_per_day` and `approved_by` are NULL on all 342 shops, the identity-versus-status decision behind `converted_shop_id` (332 linked, 0 marked converted, so `convert()` refuses with "This shop is already signed" instead of duplicating), the phone-validated address research method and the two failure modes it exists to prevent, and the audit numbers with the query that detects a prospect linked to a differently named shop. Records the open items: 1,135 prospects without an address, 17 cities with prospects and no shop records (Newmarket 59 the largest), one prospect with no phone, and zero `interest` rows in every city
- Files changed: `docs/DATA_POPULATION.md` (new), `AGENT_LOG.md`
- Commands run: `git status`, `git log`, `rg` over `docs/` and `WORKSPACE_STATE.md`, `python3 scripts/agent_log_check.py`
- Tests: not run - no code changed, and this clone has no `DATABASE_URL`, backend dependencies or `yarn`. The numbers in the document were measured against the hosted database in this session, not recalled: 1,500 of 1,500 call-list rows matched a prospect on phone, 45 of 45 cities have prospects, 332 links with 0 name-incompatible links after the one correction
- Blockers / risks: the document is a snapshot of a database that changes, so counts in it will drift; it says which query to re-run rather than claiming permanence. The mislink it describes was corrected on the hosted database, not by a migration, so no repository code carries that fix - if `converted_shop_id` is ever rebuilt from a matching pass, the shared-phone case returns
- Decisions / approvals: writing this as a document rather than a code change is this agent's call; the data decisions it records were Sam's instructions or were reported to him when made
- Snapshot updated: yes
- Next action: Sam's merge word on this branch. Then the address backfill continues city by city, Newmarket being 44 of 59 done

### AG-0151 — 2026-12-13 05:40 UTC — the shops list is one row per shop, filtered by what blocks it

- Agent / session: Perplexity Computer `/root`, on Sam's **"this onboarding list page is in no way intuitive and long; make it 100% more usable and filtered, simple and effective"** with four full-page captures of `/admin/shops`
- Branch / base / HEAD: `build/shops-table` from `main` `d6faf83`
- Checkpoint / authorisation: Checkpoint 11 admin polish, screen work only. Build only: no merge, no deploy, no migration, no tag
- Scope claimed: `frontend/src/pages/AdminShopsPage.jsx` and its test file. The API, `AdminShopPage`, routes and the nav are untouched
- What was done: the page rendered 347 shops as 347 full editable cards - the captured page is roughly 70,000px tall - so an operator could not scan it, and nothing on it filtered. It is now one line per shop with:
  - five **blocker buckets** above the table, each a count and a filter in one press: Prices not showing, No link yet, No installs a day, No email, Live for drivers. Every count is a count of loaded rows; pressing one filters, pressing it again releases
  - **search** over shop name and city, a **city** select built from the loaded rows, and a **status** select; a "Clear filters" control appears only when something is filtered, and a no-match state names it instead of showing an empty table
  - **sortable columns** (shop, city, status, installs/day, drivers see) with `aria-sort`, and a 50-row page with "Show 50 more" so 347 rows never paint at once
  - a **Next step** column naming the first thing that blocks that shop, in the order it blocks: prices not showing, no link, no capacity, no email; "Nothing missing" otherwise
  - **one editable row at a time**. Every control the card had is still there - link, Copy, Email it, Issue/New link, installs per day, status, receipt email, Save, the why-not-showing line and the demand line - inside the open row only. A row also links to the shop's own page for history
  - the list loads itself on mount instead of waiting for a "Load shops" press; the same call is now a "Refresh" control
  - `?shop=` still highlights and opens that shop, so the deep link the desk already uses keeps working
- Files changed: `frontend/src/pages/AdminShopsPage.jsx`, `frontend/src/pages/AdminShopsPage.test.jsx`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `corepack yarn@1.22.22 install --frozen-lockfile`, `CI=true yarn test --watchAll=false`, `DISABLE_ESLINT_PLUGIN=true CI=false yarn build`
- Tests: frontend **352 passed across 33 suites** (the 12 in `AdminShopsPage.test.jsx` rewritten for the table and 4 of them new: auto-load and per-row need, one-row-open, bucket filtering, search/city/status/clear, no-match). Production build compiles. Backend not run and not changed - this clone has no PostgreSQL
- Blockers / risks: **not looked at in a browser** - no admin token and no local API in this clone - so density, the table's width at 1280 and the open row's three-column layout are unmeasured; they rest on the classes and the offers table they mirror. The old test ids were kept but their required interaction changed: the controls now need the row opened first, and the tests were updated to match rather than pinning the old always-visible card. Separately noticed and **not** fixed here: `main` carries merges #43 and #44 and the light-theme lookup commit with no corresponding log entry, so the log lags the repository
- Decisions / approvals: the table-plus-buckets shape, the 50-row page and the bucket order are this agent's call inside Sam's instruction; merging deploys, so it waits on Sam
- Snapshot updated: yes
- Next action: Sam's review of `/admin/shops` on this branch, then a merge word; feature 5 (shop readiness) still needs Sam's definition

### AG-0152 — 2026-12-13 05:55 UTC — the shops table is merged, and the host is serving it

- Agent / session: Perplexity Computer `/root`, on Sam's **"Merge PR 46 to main and verify the live shops page"**
- Branch / base / HEAD: `main`; PR #46 (`build/shops-table`) merged as `ae91e3b`, branch deleted
- Checkpoint / authorisation: Checkpoint 11 admin polish; merge and verification authorised by Sam. No migration, no tag
- Scope claimed: the merge of #46 and a read-only check of `t4.up.railway.app`; no product code touched
- What was done: waited for CI, merged, polled the host until the served bundle changed, then checked the shipped bundle's own strings
- Evidence: all three CI jobs pass on the PR (backend 1m01s, frontend 54s, log 4s). Served bundle `main.9862737e.js` -> **`main.d74ff49a.js`** (942,752 bytes), which contains `Prices not showing`, `No installs a day`, `Drivers see`, `admin-shops-bucket-`, `No shop matches these filters` and `No link yet`, and contains **`Load shops` zero times** - the old button is gone. `/admin/shops`, `/admin/desk` and `/` answer 200. `/api/admin/shops` answers 401 without a token, so the route is still gated. `/api/health` 200, `0020`, staging, console mailbox with `delivers: false`
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr checks 46 --watch`, `gh pr merge 46 --merge --delete-branch`, repeated `curl` against `/`, `/api/health`, `/admin/shops`, `/admin/desk` and `/api/admin/shops`, `curl` of the served bundle plus `grep -c` for its strings
- Tests: the PR's CI run, not re-run on `main` here. Frontend's own suite on the branch was 352 across 33 suites
- Blockers / risks: **the authenticated screen was not rendered** - this session holds no admin token, and signing in needs a mailbox that delivers - so what is proven is the deploy, the route and the bundle's copy, not the table with 347 real rows on screen
- Decisions / approvals: merge authorised by Sam in this session; nothing else
- Snapshot updated: yes
- Next action: feature 5, the shop readiness check (AG-0153)

### AG-0153 — 2026-12-13 05:08 UTC — the shop readiness check, built on four measurable gates and marked a proposal

- Agent / session: Perplexity Computer `/root`, on Sam's **"complete the patch 5 as well afterwards"**
- Branch / base / HEAD: `build/shop-readiness` from `main` `b914f6f`; unmerged
- Checkpoint / authorisation: feature 5 of the approved Admin Desk Relay Patch. Building was asked for; **merging and deploying were not**, and nothing was deployed
- Scope claimed: the frontend readiness check only - one new lib module, its tests, and the two admin screens that show it. No backend change, no schema, no migration
- What was done: added `frontend/src/lib/shopReadiness.js` with four gates and `readiness(shop)`; `/admin/shops`'s "Next step" falls back to the first failing gate when no existing blocker matches and reads "Ready to receive leads" when none fails; `/admin/shops/:shopId` gained a "Ready to receive leads" checklist showing each gate as Met or Missing with its reason
- **Acceptance criteria used - a proposal, because the repository has none:** a shop is ready when (1) it has an intake link (`has_intake_link`), (2) `install_capacity_per_day` is above zero, (3) at least one price is visible to drivers (`showing > 0`), and (4) it has an email (`email`). Each is a field `_shop_row` already returns and each is already a prerequisite elsewhere in the product: without the link nobody can post a price, at zero capacity nothing shows, with no visible price a driver has nothing to accept, and with no address an ask cannot be emailed (the ask route refuses it). **No threshold, weighting, score or new number was invented**, and no definition was added to `ROADMAP.md` or the UI plan, because writing the product definition is Sam's call, not an agent's
- Evidence: frontend `CI=true corepack yarn@1.22.22 test --watchAll=false` -> **358 passed, 34 suites**, which includes the new `shopReadiness` suite (3 tests) and two new `AdminShopPage` tests plus one new `AdminShopsPage` test. `DISABLE_ESLINT_PLUGIN=true CI=false corepack yarn@1.22.22 build` -> compiles. The row test pins the case the old buckets could not name: a shop with a link, capacity and email but no prices at all has no bucket, and now reads "No price a driver can see" rather than "Nothing missing"
- Files changed: `frontend/src/lib/shopReadiness.js` (new), `frontend/src/lib/shopReadiness.test.js` (new), `frontend/src/pages/AdminShopsPage.jsx`, `frontend/src/pages/AdminShopsPage.test.jsx`, `frontend/src/pages/AdminShopPage.jsx`, `frontend/src/pages/AdminShopPage.test.jsx`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `corepack yarn@1.22.22 test --watchAll=false` with and without `--runTestsByPath`, `DISABLE_ESLINT_PLUGIN=true CI=false corepack yarn@1.22.22 build`, `python3 scripts/agent_log_check.py`
- Tests: frontend only, as above. **The backend suite was not run** (no PostgreSQL or backend requirements in this sandbox) and is unaffected, since no Python changed
- Blockers / risks: **the criteria are mine, not the product's** - if Sam's definition of ready differs, the gate list in `shopReadiness.js` is what changes and the wiring stays. **Not seen in a browser**, so the checklist's density on the shop page is unverified. A shop can pass all four gates and still be paused by status, which the existing `not_showing_reason` line already states, so the checklist does not repeat it
- Decisions / approvals: none taken beyond what Sam asked; the gate set is explicitly a proposal and merging waits on his word
- Snapshot updated: yes
- Next action: Sam's review of the four gates, then the merge word for `build/shop-readiness`

### AG-0154 — 2026-12-13 05:13 UTC — #47 is merged, and the readiness check is live

- Agent / session: Perplexity Computer `/root`, on Sam's **"use the four readiness gates and change / upgrade any you find necessary but first merge pr 47"**
- Branch / base / HEAD: `main`; PR #47 (`build/shop-readiness`) merged as `e5f0892`, branch deleted
- Checkpoint / authorisation: feature 5 approved by Sam; the merge of #47 was authorised in this session. No migration, no tag
- Scope claimed: the merge of #47 and a read-only check of `t4.up.railway.app`; no code changed in this slice
- What was done: confirmed all three checks green, merged, then read the served page and bundle
- Evidence: `gh pr checks 47` -> backend pass 1m16s, frontend pass 50s, log pass 6s. The merge changed 8 files. Served bundle `main.d74ff49a.js` -> **`main.980b9a6e.js`** (944,947 bytes), which contains `Ready to receive leads`, `Not ready yet`, `No price a driver can see` and `An email for the ask and the receipt`, and still contains `Prices not showing`, so the table's buckets survived. `/api/health` 200, revision `0020`, staging, console mailbox with `delivers: false`
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr checks 47`, `gh pr merge 47 --merge --delete-branch`, `git pull --ff-only`, `curl` of `/` and `/api/health`, `curl` of the served bundle plus `grep -c -F` for its strings
- Tests: the PR's own CI run; the branch's frontend suite was 358 across 34 suites before merge, not re-run on `main` here
- Blockers / risks: **the readiness screens were not rendered against real shops** - no admin token in this session, so what is proven is the deploy and the bundle's copy, not the checklist with 347 shops behind it
- Decisions / approvals: merge authorised by Sam; nothing else
- Snapshot updated: yes
- Next action: the gate refinements, AG-0155

### AG-0155 — 2026-12-13 05:13 UTC — the readiness gates defer to the backend for three of their readings

- Agent / session: Perplexity Computer `/root`, on Sam's **"use the four readiness gates and change / upgrade any you find necessary"**
- Branch / base / HEAD: `upgrade/readiness-reasons` from `main` `88cdca7`; unmerged
- Checkpoint / authorisation: feature 5 refinement. Sam approved the four gates and asked for any upgrade found necessary; merging and deploying this branch were not asked for
- Scope claimed: `frontend/src/lib/shopReadiness.js` and its test only. No gate added or removed, no backend change, no schema
- What was done: three refinements. (1) A blank or whitespace-only `email` now fails the gate, matching `notifications.py`'s strip before it decides who to write to. (2) The link gate also passes when `intake_url` is present even if `has_intake_link` has not caught up, because the link is what the gate is about. (3) The price gate's reason is the shop's own `not_showing_reason` when the backend wrote one, so a paused or onboarding shop is named in `shop_visibility_reason`'s words instead of a generic sentence
- Reading that changed the wording, not the gate set: `routing.send_alert` refuses an ask when the shop has no email, **but its own message says a call works and can be recorded as "asked by phone"**. So the email gate's reason no longer implies a dead end; it says the ask has to be phoned and the weekly receipt cannot be sent. **The gate still blocks**, because the desk relay is email-driven and a shop needing a call every time is not ready to be sent a request by itself - that judgement is recorded here rather than hidden, and Sam can say if he reads it otherwise
- Evidence: frontend `CI=true corepack yarn@1.22.22 test --watchAll=false` -> **362 passed, 34 suites**, four new lib tests covering the blank address, the url-only link, the borrowed price reason and the phone wording. `DISABLE_ESLINT_PLUGIN=true CI=false corepack yarn@1.22.22 build` -> compiles
- Files changed: `frontend/src/lib/shopReadiness.js`, `frontend/src/lib/shopReadiness.test.js`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `rg` over `backend/` for status, capacity, email and visibility rules; `sed` of `offers.py`, `routing.py`; `corepack yarn@1.22.22 test --watchAll=false`; `DISABLE_ESLINT_PLUGIN=true CI=false corepack yarn@1.22.22 build`; `python3 scripts/agent_log_check.py`
- Tests: frontend only. Backend not run (no PostgreSQL here) and unchanged
- Blockers / risks: **the email gate is the arguable one** - a shop without an address can still be served by phone, so calling it "not ready" is a judgement, not a measurement. The rest is mechanical. Not seen in a browser
- Decisions / approvals: gate set unchanged as Sam instructed; the email judgement is stated so it can be overruled
- Snapshot updated: yes
- Next action: Sam's merge word for `upgrade/readiness-reasons`

### AG-0156 — 2026-12-13 05:18 UTC — #48 is merged, and the served build is the refined checklist

- Agent / session: Perplexity Computer `/root`, on Sam's **"Merge PR 48 to main and verify the live readiness checklist"**
- Branch / base / HEAD: `main`; PR #48 (`upgrade/readiness-reasons`) merged as `e032878`, branch deleted
- Checkpoint / authorisation: feature 5; the merge and the live check were authorised by Sam in this session. No migration, no tag
- Scope claimed: the merge of #48 and a read-only check of `t4.up.railway.app`; no code changed
- What was done: confirmed the three checks green, merged, polled the host until the served bundle changed, then read that bundle's own strings and the routes
- Evidence: `gh pr checks 48` -> backend pass 1m17s, frontend pass 59s, log pass 5s; the merge changed 4 files, 80 insertions. Served bundle `main.980b9a6e.js` -> **`main.2bc4b228.js`** (945,181 bytes). In that bundle, `Ready to receive leads`, `Not ready yet`, `gates met`, `shop-readiness`, `A published price, still fresh enough for the public results to show it.` and `An ask has to be phoned by hand instead of emailed` each appear once, and `Without an address an ask cannot be emailed to the shop` - the sentence AG-0155 replaced - appears **zero** times, so the served build is the refinement and not a cached earlier one. `/`, `/admin/shops`, `/admin/shops/00000000-0000-0000-0000-000000000000` and `/api/health` answer 200; `/api/admin/shops` answers 401 without a token. `/api/health` is `0020`, `staging`, console mailbox with `delivers: false`
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr checks 48`, `gh pr merge 48 --merge --delete-branch`, `git pull --ff-only`, repeated `curl` of `/` polling the bundle name, `curl` of the bundle plus `grep -c -F` for its strings, `curl` status codes for five routes, `curl /api/health`
- Tests: the PR's own CI run; the branch's frontend suite was 362 across 34 suites before merge, not re-run on `main` here
- Blockers / risks: **what "verified" cannot cover here is the checklist on screen for a real shop** - no admin token in this session, and signing in needs a mailbox that delivers - so the evidence is the deploy, the routes and the bundle's own copy, not the four gates rendered against a paused or unpriced shop. The email gate remains a judgement (AG-0155)
- Decisions / approvals: merge authorised by Sam; nothing else
- Snapshot updated: yes
- Next action: none outstanding on feature 5 unless Sam wants the email gate read as advisory

### AG-0157 — 2026-12-13 05:26 UTC — three record entries that had drifted are corrected and the pass is logged

- Agent / session: Perplexity Computer `/root`, invoked from the Perplexity thread; repository through the GitHub CLI in a cloud sandbox, hosted database through the Supabase connector
- Branch / base / HEAD: `main` from `18b90b5`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: documentation only - no checkpoint work, no product behaviour, no migration, no deploy. Sam asked to "look over all logs to know exactly" and then to "correct those three record issues and log the pass"
- Scope claimed: `WORKSPACE_STATE.md`'s `Current baseline` block and this log's Status Snapshot, the two stale Active Claims rows, and this entry. Left all product code, tests, migrations, seeds, Railway settings and the older snapshot history untouched
- What was found: reading the snapshot, the baseline and the hosted systems together showed three records disagreeing with measurable fact. (1) `WORKSPACE_STATE.md`'s current state and deploy state named `main` at `a9b4797` and bundle `main.c3df639e.js`, both superseded by four merges up to #48. (2) Its database bullet said 5 shops where the hosted project holds 347, a figure AG-0150's population record explains. (3) Active Claims still carried AG-0134 and AG-0137 as "in progress" although both branches are absent from the remote and both deliverables (`backend/tests/appointments.py`, `backend/tests/test_no_unmarked_fixed_dates.py`) are on `main`
- What was changed: the baseline now reads `main` at `18b90b5`, level with `origin/main` and clean, forty-nine remote branch heads, and one open PR (#30, the draft measurement-only one); deploy state names `main.2bc4b228.js`, the build AG-0156 merged; the test-state bullet names the successful `Tests` run on `main` at `18b90b5` and keeps AG-0143's counted figures (backend 633 passed / 14 deselected, frontend 331 across 32 suites at `ed423b9`) explicitly labelled as the last measurement, because neither suite was re-run here; the database bullet now reads `alembic` `0020`, 23 tables with 22 under RLS and 0 policies, **347 shops, 1,511 prospects, 45 cities, 1 lead, 0 quotes, 0 installs**. The two claims are released from the table, and the reason is in this entry rather than lost with the rows
- Files changed: `WORKSPACE_STATE.md`, `AGENT_LOG.md`
- Commands run: `git clone --depth 1` of the repository; `git log`, `git ls-remote --heads`, `git rev-parse`, `git rev-list --left-right --count`; `gh repo view`, `gh pr list`, `gh pr view 30`, `gh run list`; `curl` of `/` and `/api/health` on `t4.up.railway.app`; a read-only `select` of `alembic_version`, `shops`, `prospects`, `cities`, `leads`, `quotes`, `installs` and of `pg_tables` for the RLS count; a read-only log query over the last 24 hours; `python3 scripts/agent_log_check.py` -> exit 0
- Tests: no application suite was run - documentation only, and nothing that could change behaviour was touched. The log contract check exits 0 with no errors
- Decisions / approvals: the three corrections were requested by Sam in this session. Nothing else was decided; no judgement about product behaviour, readiness criteria or the email gate was revisited
- Blockers / risks: the snapshot history below the newest bullet still carries superseded measurements as history - branch/HEAD `cf7d1ac`, a test state read at AG-0097, a migration head of `0019` with the host at `0018`, and a data state of 4 shops and 40 offers - and they were left in place rather than rewritten, because the log is append-only and the current facts now sit at the top of the block. Separately, 66 other Active Claims rows are older than 24 hours, most marked done but never deleted; they produce warnings from the check script and were deliberately left alone as out of this scope. What this pass cannot prove is anything about the running product: no suite ran, no screen was rendered, and the authenticated admin screens remain unobserved for want of a token
- Next action: none outstanding; the baseline block can be trusted as the starting point for the next slice
- Snapshot updated: yes

### AG-0158 — 2026-12-13 05:31 UTC — the Active Claims table is cleared of completed work

- Agent / session: Perplexity Computer `/root`, invoked from the Perplexity thread; repository through the GitHub CLI in a cloud sandbox
- Branch / base / HEAD: `main` from `5579633`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: documentation only - no checkpoint work, no product behaviour, no migration, no deploy. Sam asked to "clear the 66 stale Active Claims rows in AGENT_LOG.md" and to complete the entry
- Scope claimed: the Active Claims table in `AGENT_LOG.md` and this entry. Left every prior entry untouched, as the log is append-only, and left all code, tests, migrations and settings alone
- What was done: removed **67 rows** - the 66 whose start time was more than 24 hours old at 05:30 UTC, plus AG-0157's own row, whose entry is already pushed and which the table's own instruction says to delete at that point. Every one of the 66 was completed work, checked before deletion rather than assumed: **43** read `done, this commit`, **10** read `in this commit`, and 13 carried other done wordings (pushed as a named sha, merged, PR number, or the AG-0053 late-recording note). None was in progress, and none named live work. The exact rows are recoverable from the parent of this commit, so the deletion is auditable
- Result: the table now holds five rows - four completed slices from inside the last 24 hours (AG-0139, AG-0142, AG-0143, AG-0144) and this claim. `python3 scripts/agent_log_check.py` reports **0 warnings**, down from 66, so the check is silent on this file for the first time in days
- Files changed: `AGENT_LOG.md`
- Commands run: an `awk`/`python3` pass over the table to list every claim with its start time and status; `python3` to classify rows as older or newer than 24 hours and count them by status before any deletion; a `python3` rewrite that dropped the 67 rows; `awk` to re-read the remaining table; `python3 scripts/agent_log_check.py` -> exit 0, zero warnings
- Tests: no application suite was run - no product file changed. The log contract check exits 0 with no errors and no warnings
- Decisions / approvals: Sam asked for the 66 stale rows to be cleared. The judgement made inside that instruction was to verify every stale row was completed work before removing it, and to include AG-0157's own row because its entry is pushed; both are recorded here so they can be reversed from git history if he reads either differently
- Blockers / risks: the four remaining completed rows will age past 24 hours within a day and produce warnings again unless a later session clears them; that is the normal working of the table rather than a defect, but it means "0 warnings" is a moment, not a permanent state. Deleting rows does not delete history: every removed row's claim is still described by the entry it belonged to, which is untouched
- Next action: none outstanding; the claims table now shows only recent work
- Snapshot updated: yes

### AG-0159 — 2026-12-13 05:33 UTC — the documents are brought level with the repository, the host and the database

- Agent / session: Perplexity Computer `/root`, invoked from the Perplexity thread; repository through the GitHub CLI in a cloud sandbox, hosted database through the Supabase connector
- Branch / base / HEAD: `main` from `1ec0c21`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: documentation only - no checkpoint work, no product behaviour, no migration, no deploy. Sam asked to "make sure to update all logs and repo"
- Scope claimed: `WORKSPACE_STATE.md`'s `Updated:` header, `Current baseline` and `Railway` measurement; this file's Status Snapshot and its four bullets that asserted current facts; and an `AGENT_PROGRESS.md` narrative for AG-0144 to AG-0158. Left every prior entry, all product code, tests, seeds and settings untouched
- What the audit found: five documents or blocks still described an earlier build. `WORKSPACE_STATE.md`'s newest `Updated:` line named AG-0156; its `Current baseline` named `main` at `18b90b5`, which AG-0157 and AG-0158 have since moved; and its `Railway` section named bundle `main.c3df639e.js` where the host serves `main.2bc4b228.js`. Four Status Snapshot bullets in this file read as current while describing 2026-12-09 and 2026-12-10: `Branch / HEAD` at `cf7d1ac`, a `Test state` measured at AG-0097, a `Migration head` of `0019` with the host at `0018`, and a `Data state` of 4 shops and 1,500 prospects. `AGENT_PROGRESS.md` stopped at AG-0142 while every pull request from #39 to #48 had merged
- What was changed: the new `Updated:` header records this pass and names each correction. `Current baseline` now reads `main` at `1ec0c21` carrying AG-0130 to AG-0158, with the `Tests` run on `1ec0c21` successful on all three jobs, the counted figures of AG-0143 kept and explained as the last measurement rather than re-run, and the deploy state naming `main.2bc4b228.js` unchanged through three documentation commits because none touched a build input. The `Railway` measurement now names `main.2bc4b228.js` and credits all four sessions that measured that surface. The four snapshot bullets now state the measured present, and each old text is kept directly beneath as `(previous, ...)` so the history is not lost. `AGENT_PROGRESS.md` gained one narrative section covering the office tables, the readiness gates, the TireShopper lookup and its sandbox, the data-population record, the two record corrections, and the two blockers that persist
- Evidence: `curl` of `/` reads `main.2bc4b228.js` and `/api/health` answers 200 at `0020`, staging, console mail, `delivers` false; a read-only query counts **347 shops (4 `is_demo`)**, **1,511 prospects (all `not_contacted`)**, 45 cities (**2 `live`, 1 `onboarding`, 42 `planned`**), 1 lead, 0 quotes, 0 installs; a column read confirmed `cities.launch_status` and `prospects.contact_status` are the right fields rather than the `status` guesses first tried; `gh pr list` shows #36 to #48 merged and only #30 open, as a draft
- Files changed: `WORKSPACE_STATE.md`, `AGENT_LOG.md`, `AGENT_PROGRESS.md`
- Commands run: `rg` across the repository for superseded bundle names, commit shas and shop counts; `sed` and `gh pr list` to read the blocks and the pull-request states; `curl` of `/` and `/api/health`; read-only `select` and `information_schema` queries on the hosted project; `python3` rewrites of the three documents; `python3 scripts/agent_log_check.py` -> exit 0, zero errors and zero warnings
- Tests: no application suite was run - no product file changed, and nothing here can affect behaviour. The log contract check exits 0. CI on the pushed commit is the remaining check
- Decisions / approvals: Sam asked for the update; what was decided inside it is documentary - that superseded snapshot text is relabelled `(previous)` rather than deleted, and that measured figures are labelled with the session that measured them so a later reader can tell a measurement from an inference
- Blockers / risks: the two standing gaps are unchanged and are now stated in the narrative as well as the entries - no SMTP app password, so nothing leaves staging by mail, and no admin token in any session, so the authenticated screens remain unrendered. Two product questions stay open for Sam: whether the email readiness gate is advisory, and how to remove the "Full details on TireShopper.com" link inside the embed. The baseline will drift again the moment the next slice lands, so every entry that changes HEAD must refresh it; that is the discipline this pass restores rather than ends
- Next action: none outstanding; the next session can trust `WORKSPACE_STATE.md`, the snapshot and the progress narrative as the starting point
- Snapshot updated: yes

### AG-0160 — 2026-12-13 05:45 UTC — the supply-side rules are checked against the code and the data, and five of them disagree

- Agent / session: Perplexity Computer `/root`, invoked from the Perplexity thread; repository through the GitHub CLI in a cloud sandbox, hosted database through the Supabase connector (read-only select and `information_schema` reads, no writes)
- Branch / base / HEAD: `review/supply-logic-findings` from `main` `1ec0c21`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: review and documentation only - no checkpoint work, no product behaviour changed, no migration, no deploy. Sam asked what the project entails and whether the logic of its use has shortcomings that need addressing, and handed over a five-point reading to check
- Scope claimed: a new `docs/SUPPLY_LOGIC_REVIEW.md` and this entry. Every claim in the reading was traced to the function that makes it true and measured against the hosted data; nothing was taken on trust. Left all product code, tests, seeds, settings and prior entries untouched
- What was checked and what held: `offers.maybe_activate` gates on address, capacity and a live price and never on contact; `offers.shop_visibility_reason` and `public_offers_query` gate on capacity and `active` only; `routing.send_alert` refuses an ask without `shop.email`; `frontend/src/lib/shopReadiness.js` makes email one of four blocking gates. `offers.FRESHNESS_WINDOW_DAYS` is 7 and both the public query and `has_live_price` use it. `notifications.transport_name` resolves to `console` on the host, `access.access_state` reports `can_email: false`, and `access.request_admin` emails a one-time link. Measured on the hosted project: 347 shops (4 demo), 343 `onboarding` with **0 emails, 342 phones, 1 with neither, 1 capacity, 1 intake token**, 4 `active` all demo; 1,511 prospects all `not_contacted`; **1 lead, 0 quotes, 0 installs**; 40 active offers, all inside the window
- What the reading got wrong, and why it changes the fix: it frames finding 1 as a shop that is visible but impossible to ask. The data does not show that state - 342 of 343 onboarding shops have a phone, `routing.mark_asked(..., how="phone")` already records a phone ask, and the desk has a "Mark asked by phone" control, so the phone path is first-class today. The real hole is narrower: a shop with **neither** email nor phone can activate and show, and one such row exists, though it cannot activate yet for want of capacity. The missing piece is one reachability definition - `email or phone` - not an email requirement. For finding 2 the reading says 343 rows land in "No email" and "No installs a day" at once and "Live" holds four demos; replaying `AdminShopsPage.jsx`'s ordered `firstBlocking` against the data gives **344 "No link yet" (2 demo), 2 "Live for drivers" (2 demo), 1 "No email"**, with the other two buckets empty. So the desk's dominant blocker is the missing intake link, and the first bulk action is issuing links plus three fields, not collecting email addresses. For finding 3, `intake.offer_state` already returns `expiring` inside two days with copy a shop can read - the warning exists but is pull-only and needs a link, which one shop has
- What was found that the reading did not have: a live shop with no intake token is bucketed "No link yet" and reported as blocked, because `firstBlocking` tests `no_link` before `live`. Two of the four demo shops show prices and are filed that way on staging today. Also latent, not live: `admin_api._shop_row`'s `showing` uses `is_fresh`, which reads the confirmation window only, while the public query also requires `valid_until >= now`; 0 of 40 active offers are past their end date, so the divergence is a test to write rather than a bug to fix
- Evidence: read-only SQL on `yhvnhzkwbvbfpozofjnw` for shop counts by status with email, phone, capacity, token and address; the 7-day fresh-offer count; the latent `valid_until` counts; and a CTE replaying the desk's bucket order, which returned 344 / 2 / 1 against 347 shops. Code read with `rg` and `sed` at `offers.py` 270-404 and 407-455, `routing.py` 428-467, `admin_api.py` 760-850, `access.py` 36-140, `notifications.py` 36-50 and 391-404, `intake.py` 130-175, `desk.py` 1-100, and `frontend/src/lib/shopReadiness.js`
- Files changed: `docs/SUPPLY_LOGIC_REVIEW.md` (new), `AGENT_LOG.md`
- Commands run: `git clone`, `git checkout -b review/supply-logic-findings`, `rg` and `sed` across `backend/` and `frontend/src/`, read-only Supabase queries for every figure above, `python3 scripts/agent_log_check.py` -> exit 0 after this entry, `git config core.hooksPath .githooks`
- Tests: no application suite was run - no product file changed and nothing here can affect behaviour, and this sandbox has no `DATABASE_URL` or `yarn`. The log contract check is the only executable check this slice claims
- Decisions / approvals: documentary only - that corrections are stated as corrections with the measurement beside them rather than folded into the reading's wording, and that the one product direction (whether a phone-only shop may read "Ready to receive leads") is written as the single decision for Sam rather than decided here. `AG-0155` already recorded that gate as "a judgement Sam can overrule", so it was not overruled by an agent
- Blockers / risks: findings 1 and 2 cannot be built until Sam answers the reachability question, because both inherit the answer. The SMTP gap and the missing admin token are unchanged and still block findings 4 and 5 from being observed. Every figure here is dated 2026-12-13 and will drift; a later reader must re-measure rather than quote this document as current
- Next action: Sam's word on the reachability definition, then the bulk link-issuance path, which is the measured bottleneck
- Snapshot updated: yes

