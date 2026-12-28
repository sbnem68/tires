# Agent Progress

> **Coordination moved.** Every agent interaction must be claimed and recorded in
> [`AGENT_LOG.md`](./AGENT_LOG.md), following the protocol in [`AGENTS.md`](./AGENTS.md). This file is
> the long-form narrative of completed checkpoint work and is no longer the live handoff record — do
> not treat it as current state. Update `AGENT_LOG.md` instead, then summarise here only if the
> checkpoint history genuinely changed.

Working branch: `checkpoint-3-vehicle-tire-size`, baseline `c05f0c7`. Never merge to `main` without Sam's approval.

## 2026-12-09 — AG-0068, the interface pass

Sam asked for a ~30% polish of the public interfaces, holding driver conversion and making a shop that
looks at the product feel it could work. The surfaces were rebuilt on one system rather than restyled
screen by screen: tokens and primitives in `index.css` (ink, slate, hairline, two surfaces, one CTA, one
price style with tabular figures, a skeleton, a global reduced-motion block), a home page that states the
promise beside a receipt of what the all-in price includes, a 12-column wizard with a summary rail that
keeps every answered question visible and editable, an offer deck of one row per offer with the price
opposite the title, and a request step that leads with how to reach the driver and shows a receipt of the
frozen offer. The rules a later agent must follow now live in `frontend/UI_SYSTEM.md`.

Merged as PR #8 (`68073a6`) with Sam's approval, deployed to `t4.up.railway.app`, and verified against the
live bundle rather than assumed from a green build. 243 of 243 frontend tests, build compiles, no backend
change.

## Current checkpoint

Checkpoint 3 — Vehicle and tire size, explicitly authorized by Sam on 2026-11-24: “Start Checkpoint 3 with
the approved handoff prompt on a separate branch.” Checkpoint 2 was accepted for development, not release.
The tested Checkpoint 2 code is `b721fe4`; its closeout is documented at `c05f0c7`. Keep the recorder off,
keep the development overlay with its no-referrer policy, and preserve Checkpoint 2's accepted limitations.
The historical audit and evidence below describe the Checkpoint 2 branch.

Checkpoint 3 manual flow: qualifying Step 2 intents route into an editable vehicle/tire-size step.
The manual path saves in the browser and shows confirmation without submitting a request.
Live widget and selection capture are blocked pending vendor permissions and entitlement; no calls to
the widget are made. Checkpoint 4, tag, merge, deployment and launch are not authorized.

Checkpoint 3 manual verification: `CI=true corepack yarn test --watchAll=false --runInBand`
(33/33), `corepack yarn build` (compiled), and `tests/e2e/checkpoint3_browser.py` (mobile and desktop
pass). The adapted Checkpoint 2 browser regression also passed 54/54. Browser tests use a locally
served production bundle with read-only snapshots of the three-city preview responses, not a new
backend or a live deployment; the backend and seed were not changed or rerun.

Standing instruction from Sam: push to GitHub the instant each approved change is complete and tested;
never hold finished work locally.

## Backup branches

- `backup/checkpoint2-fixes-verified-20261124-170722` — state after both required Checkpoint 2 fixes (same commit as the working branch).
- `backup/checkpoint2-verified-20261124-163933` — full Checkpoint 2 state at the end of this session (same commit as the working branch).
- `backup/roadmap-20261124-110719` — Sam's roadmap commit.

## Roadmap

`ROADMAP.md` (added by Sam in `406893a`) is the canonical build plan, checkpoint order, approval-gate
record and change log. Read it, `CHECKPOINTS.md`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`, this file, `README.md` and recent
commits before any work, and log the session in `AGENT_LOG.md` when you finish.
Sam's roadmap commit changed documentation only and is also saved on `backup/roadmap-20261124-110719`.

## Audit summary (starting point, commit `d8daf86`)

- Wizard Steps 1 and 2, progress indicator, back navigation, local-storage progress, and the
  attribution lock were already built. 21 frontend tests passed (18 numbered + 3 attribution) and
  the production build compiled. This work is kept; it is not being rebuilt.
- Not done at audit time: a database behind the API, a working preview, real-browser evidence,
  screenshots, and this file on the working branch.
- Weak tests found: 12 (checked CSS class names only), 15 (checked local-storage keys only),
  16 (mocked `fetch`, but the app uses axios).

## Decisions from Sam (2026-11-24)

- A. A valid listed city in the URL wins over saved progress; otherwise saved progress; otherwise
  nothing selected. Original attribution and landing city are never overwritten.
- B. Drivers see neutral wording only: "Next: vehicle and tire size (coming soon)." No checkpoint
  or development language in the UI.
- C. Use a local PostgreSQL in the Emergent workspace for the preview only. The Replit development
  database is untouched and unverified. Do not request or use its connection string.
- D. Pushing to the working branch after each completed, in-scope change is authorised. The token
  is supplied through the secure card only; never in a remote URL, file or chat.
- E. Run Checkpoint 0/1 backend tests against the three-city seed; report failures; do not run the
  full 28-city seed; do not change seed scope.
- F. Leave the three extra commits on `main` alone.

## Completed items

- `ROADMAP.md` created as the canonical roadmap, with references added to `README.md` and
  `CHECKPOINTS.md` (Sam, `406893a`).
- Working branch loaded into the Emergent workspace unchanged. Platform environment keys were not edited.
- Local preview database created: PostgreSQL 15, loopback only (`127.0.0.1:5433`), database
  `t4t_preview`. It was empty with no Alembic revision before the run.
- Ran `python -m alembic upgrade head` (applied existing `0001`, then `0002`). No new migration.
- Ran `python seed.py --review-cities-only`. Result: 3 cities (Ottawa onboarding, Toronto planned,
  Hamilton planned; all listed, none indexable), 3 parent market groups with zero planning counts,
  1 province. Zero subareas, prospects, shops, offers, leads, quotes, installs, registrations.
- `GET /api/health` returns 200 with revision `0002`; `GET /api/public/locations` returns 200 with
  the three cities. The earlier HTTP 500 was an unmigrated database.

- REQUIRED FIX 1 done: analytics, session recording and platform script removed from the page template.
- REQUIRED FIX 2 done: strict city precedence (URL city, saved wizard progress, none). This replaces
  the earlier fallback to the city last chosen on the site.
- Seed/test distinction documented in README ("Location seeds and what the tests expect").
- Decision A implemented (first version, since tightened). Precedence was: valid listed URL city, then saved wizard progress, then the
  city the driver last chose on the site, then nothing selected. A URL city is applied once per
  browser session, so a manual change afterwards survives refresh. If the URL city replaces a
  different saved city the wizard returns to Step 1 so the driver sees it; other answers are kept.
  Attribution is never read or written by this logic.
- Decision B implemented. Driver wording is now "Next: vehicle and tire size (coming soon)." and
  similar neutral lines. No checkpoint or development language remains in the UI.
- Tests strengthened: 12 (markup in Jest, real viewport in the browser suite), 15 and 16 (real
  SiteProvider and real axios client with only the transport replaced by a recorder; fetch,
  XMLHttpRequest and sendBeacon are also watched).

- Independent testing-agent verification completed with no application bugs.
- Documentation updated: `ROADMAP.md` (status and three change-log entries), `CHECKPOINTS.md`,
  `README.md`, `plan.md`, `memory/PRD.md`.

## Incomplete items

- Checkpoint 3: Wheel-Size embed, supported selection capture and live mobile verification are pending.

## Known issues

- RESOLVED — analytics. Sam required removal. The PostHog snippet, its recorder error shim and
  `emergent-main.js` are gone from `frontend/public/index.html`. Guard: `noAnalytics.test.js` and
  browser test 19. Do not add any analytics, tracking, cookies or session recording.
- Development preview only (not the application, not in the production bundle): the preview host
  injects its own CDN beacon (`static.cloudflareinsights.com`, `/cdn-cgi`), and the development
  server's overlay (dev dependency `@emergentbase/overlay`, wired in `craco.config.js`) injects an
  error overlay and a same-origin recorder (`/__emergent_overlay__/recorder.js`) and posts a small
  heartbeat (page path and error list). No wizard input appeared in any request. It can be switched
  off in a dev preview with `DISABLE_EMERGENT_OVERLAY=true`; left as is pending Sam's wish.
- Fonts load from Google Fonts (`fonts.googleapis.com`, `fonts.gstatic.com`): font files only, no
  script or cookie. Self-hosting them would remove the last third-party request. Not changed.
- The template's meta description still reads "A product of emergent.sh". Not changed (out of scope).
- A consequence of strict precedence: if a driver lands with `?city=ottawa`, picks Toronto in the
  header city selector, then opens the wizard, the wizard shows Ottawa (the URL city still carried
  in the query string), because the site-wide choice is never consulted.
- Backend tests against the three-city seed: 25 passed, 13 failed. Every failure asserts the full
  planning directory (14 groups, 28 cities, 3 Toronto subareas, planning total 348, Gatineau/Quebec
  rows). None is a Checkpoint 2 defect. Left unchanged per decision E.
  - `test_checkpoint0.py`: test_01, test_02, test_03, test_04, test_09, test_10, test_11, test_14,
    test_architecture_endpoint_is_hidden_in_production.
  - `test_checkpoint1.py`: test_toronto_subareas_are_not_cities,
    test_no_city_is_live_and_ottawa_is_onboarding, test_tax_components_are_unverified_placeholders,
    test_gatineau_is_french_first_and_unpublished.
- With the three-city seed there are no Toronto subareas, so subarea search in the city selector
  (North York, Scarborough, Etobicoke) finds nothing in this preview.
- `pip install -r backend/requirements.txt` fails in this workspace on a resolver conflict between
  two template packages unrelated to this project. Only the pinned database/API packages were
  installed; `requirements.txt` was not changed.
- The local PostgreSQL server binaries live outside the workspace's persistent folders. The data
  folder persists, but after a workspace restart the server may need reinstalling and restarting.
- `AGENT_PROGRESS.md` on `main` and `AGENT_HANDOFF.md` on `backup/replit-stalled-work` are stale.

## Next immediate task

Confirm the Wheel-Size widget entitlement, permitted use on a review preview and permission to persist
the driver-confirmed selection, or get approval to revise the lookup requirement. Do not rebuild the
manual flow or start Checkpoint 4.

## Files changed (this session)

- `AGENT_PROGRESS.md` — created, then merged with Sam's version from `406893a`.
- `frontend/src/lib/tireMatchWizard.js` — URL city precedence, session marker, neutral wording.
- `frontend/src/pages/TireMatchPage.jsx` — uses the new precedence; neutral privacy note; `data-outcome`.
- `frontend/src/components/site/CitySelector.jsx` — an explicit city choice outranks a carried `city` parameter.
- `frontend/public/index.html` — PostHog snippet, recorder shim and `emergent-main.js` removed.
- `frontend/src/lib/noAnalytics.test.js` — new guard test.
- `test_reports/checkpoint2_production_bundle.json` — browser results against the production bundle.
- `ROADMAP.md`, `CHECKPOINTS.md`, `README.md`, `plan.md`, `memory/PRD.md` — status and documentation.
- `test_reports/iteration_3.json` — independent testing-agent report.
- `tests/e2e/checkpoint2_browser.py` — new: real-browser suite (mobile and desktop) with network recording.
- `test_reports/checkpoint2_browser.json` — results of the latest browser run.
- `screenshots/checkpoint-2-step-{1,2,2-next}-{mobile,desktop}.jpg` — six screenshots.
- `frontend/src/lib/tireMatchWizard.js` (second change) — an explicit city choice now outranks a URL city already applied in the session (found by browser test A3).
- `backend/tests/test_checkpoint2_no_writes.py` — new: every API route is read-only; no lead or wizard endpoint; write attempts return 404/405 and create no records.
- `frontend/src/pages/TireMatchPage.test.jsx` — tests 3b, 3c, 3d added; 12, 15, 16 strengthened; wording test.

## Commands run

- `git clone`, `git checkout checkpoint-2-wizard-steps-1-2-continuation` (read-only audit)
- `cd frontend && yarn install --frozen-lockfile`
- `cd frontend && CI=true yarn test --watchAll=false --runInBand` → 21 passed
- `cd frontend && yarn build` → compiled
- `apt-get install postgresql` (workspace only), `initdb`, create role and database
- `cd backend && python -m alembic current` → none; `python -m alembic history`
- `cd backend && python -m alembic upgrade head`
- `cd backend && python seed.py --review-cities-only`
- `cd backend && python -m pytest tests -n 0` → 25 passed, 13 failed (see Known issues)

## Test log (newest first; add an entry and push immediately after every test run)

Times marked ~ are approximate (taken before the first commit of this session); the rest match commit times.

| 2026-12-09 ~07:10 | AG-0035: the operator's Today screen. Full backend suite, the new desk suite, full frontend suite, production build | `cd backend && DATABASE_URL="postgresql://postgres@/tires?host=/tmp/pgdata" APP_ENV=staging NOTIFY_TRANSPORT=console python -m pytest -n 0 -q`; `... tests/test_checkpoint9_desk.py`; `cd frontend && CI=true npx craco test --watchAll=false`; `CI=true npx craco build` | Backend 319 passed, 14 failed (the same by-design 9 in `test_checkpoint0` and 5 in `test_checkpoint1`); desk suite 7 of 7; frontend 181 of 181 across 16 suites; build compiles. Nothing deployed |

| 2026-12-09 ~06:45 | AG-0034: the weekly receipt run. Full backend suite on the three-city seed plus demo offers, the receipts suite alone, full frontend suite | `cd backend && DATABASE_URL="postgresql://postgres@/tires?host=/tmp/pgdata" APP_ENV=staging NOTIFY_TRANSPORT=console python -m pytest -n 0 -q`; `... tests/test_checkpoint9_receipt.py`; `cd frontend && CI=true npx craco test --watchAll=false` | Backend 312 passed, 14 failed (the same by-design 9 in `test_checkpoint0` and 5 in `test_checkpoint1`); receipts 20 of 20; frontend 175 of 175 across 15 suites. Local migration `0007` applied; nothing deployed |

| 2026-12-09 ~06:20 | AG-0033 slice: the shop's receipt and the driver's freshness line. Full backend suite on the three-city seed plus demo offers; the receipt suite alone; full frontend suite; production build | `cd backend && DATABASE_URL="postgresql://postgres@/tires?host=/tmp/pgdata" APP_ENV=staging NOTIFY_TRANSPORT=console python -m pytest -n 0 -q`; `... -q tests/test_checkpoint9_receipt.py`; `cd frontend && CI=true npx craco test --watchAll=false`; `CI=true npx craco build` | Backend 303 passed, 14 failed (the same by-design 9 in `test_checkpoint0` and 5 in `test_checkpoint1`); receipt suite 11 of 11; frontend 175 of 175 across 15 suites; build compiles. No hosted migration, nothing deployed |

| When (UTC) | What was tested | Command | Result |
|---|---|---|---|
| 2026-11-24 20:30 | Closeout follow-up at `b721fe4`: preview Referer behaviour (before/after, synthetic values, wire headers, 390x844 and 1440x900); affected suites; independent testing-agent check; backend baseline at `checkpoint-1-approved` on the same three-city database | `referrer_check.py`; `CI=true yarn test --watchAll=false --runInBand --verbose`; `python3 tests/e2e/checkpoint2_browser.py` (preview); `python -m pytest tests -n 0 -v` at `6bd57cf` and at `b721fe4`; `yarn build` | Referer with attribution: 17–18 requests before, 0 after, in application, overlay and Cloudflare traffic. Attribution still saved and kept; recorder off; no wizard input sent; health checks 200. Frontend 31 of 31; browser 54 of 54; build file unchanged. Testing agent: all ten requirements met (`test_reports/iteration_4.json`). Backend: 13 failed at baseline (23 passed) and at `b721fe4` (30 passed), identical errors, all from the three-city seed. One coverage gap recorded (architecture-endpoint test stops early; checked directly). Cloudflare beacon, challenge and cookies remain outside repository control |
| 2026-11-24 19:40 | Checkpoint 2 closeout at `ce3bfb0`: full frontend unit, backend, and browser acceptance suites (preview and production build, 390x844 and 1440x900); network check with attribution parameters, typed input and secret comparison; review of workspace commit `ca726a1` | `CI=true yarn test --watchAll=false --runInBand --verbose`; `python -m pytest tests -n 0 -v`; `python3 tests/e2e/checkpoint2_browser.py` on both targets; `closeout_network_check.py` | Frontend 30 of 30; backend 30 passed, 13 failed (same 13); browser 54 of 54 on both targets. Recorder off. No wizard input and no secret in any request. Overlay and Cloudflare messages contain no attribution parameters, but the browser's Referer header on them carries the full page address. Limitation recorded in `CHECKPOINTS.md`. No application code, test or seed changed |
| 2026-11-24 19:05 | Checkpoint 2 approved by Sam (not production-ready, not deployed). Required follow-up 1: development-preview session recorder switched off in `frontend/craco.config.js`. Verified on the preview at 390x844 and 1440x900 | `CI=true yarn test --watchAll=false --runInBand`; `python3 tests/e2e/checkpoint2_browser.py --only 19`; `yarn build` | Frontend 30 of 30 (new guard test); browser test 19 passes 2 of 2 with the stricter no-recorder assertions; no `recorder.js` request and no `window.rrweb`; production bundle unchanged (`main.6ba5c62b.js`). Still present on the preview and documented in README: the overlay's same-origin status message and the preview host's Cloudflare beacon. Evidence: `test_reports/cp2_review_evidence/followup_recorder_off/`. Full suites not rerun (already accepted) |
| 2026-11-24 18:33 | Independent re-verification of `2c3eeb8` in a new workspace for Sam's Checkpoint 2 review: frontend unit, backend, production build, browser suite on the preview and on the production build, network recording at 390x844 and 1440x900 | see `test_reports/cp2_review_evidence/CHECKPOINT2_VERIFICATION_REPORT.md` | Frontend 29 of 29; backend 30 passed, 13 failed (same 13 full-directory tests); build compiles; browser 54 of 54 on both targets. No PostHog or emergent.sh request; no wizard input in any request. Development preview still carries a platform-injected recorder (`/__emergent_overlay__/recorder.js`) and Cloudflare beacon, absent from the production build. No application file changed. Foot memo not started |
| 2026-11-24 17:06 | Full backend suite, three-city seed, after both fixes | `cd backend && python -m pytest tests -n 0` | 30 passed, 13 failed — the same 13 full-directory tests, expected on the preview seed; Checkpoint 2 files 7 of 7 |
| 2026-11-24 17:06 | Production build, then the browser suite against the built bundle served on its own (mobile and desktop) | `cd frontend && yarn build`; `T4T_BASE_URL=http://127.0.0.1:4173 T4T_API_URL=<preview> python3 tests/e2e/checkpoint2_browser.py --only ... --report checkpoint2_production_bundle.json` | PASS — build compiles; 40 of 40; one script tag (the app); no recorder, overlay, PostHog or platform script; only font files fetched from third parties |
| 2026-11-24 17:04 | Real-browser suite after BOTH required fixes (analytics removed; strict city precedence), mobile 390x844 and desktop 1440x900 | `T4T_BASE_URL=<preview> python3 tests/e2e/checkpoint2_browser.py --screenshots screenshots` | PASS — 54 of 54 (27 per viewport). No request to PostHog, `ap.emergent.sh` or `assets.emergent.sh`; no third-party write; no wizard input in any request. An earlier run the same minute had two desktop page-load timeouts (tests 12, 13) that did not recur |
| 2026-11-24 17:04 | Frontend unit suite after both fixes | `cd frontend && CI=true yarn test --watchAll=false --runInBand` | PASS — 29 of 29 (includes template guard test and strict-precedence tests) |
| 2026-11-24 16:39 | Independent verification by the testing agent: backend API, wizard at 390x844 and 1920x800, URL precedence, attribution, network recording, regression of `/`, city pages and city selector | testing agent, report `test_reports/iteration_3.json` | PASS — 49 checks passed, no application bugs. One of the agent's own mobile assertions was wrong (its logic, not the app). No source files changed; database unchanged |
| 2026-11-24 16:26 | Full backend suite, three-city seed | `cd backend && python -m pytest tests -n 0` | 30 passed, 13 failed — the same 13 full-directory tests (see Known issues); all Checkpoint 2 tests pass |
| 2026-11-24 16:26 | Production frontend build | `cd frontend && yarn build` | PASS — compiled successfully |
| 2026-11-24 16:26 | Real-browser acceptance (headless Chromium) at mobile 390x844 and desktop 1440x900: the 18 required tests, 3a/3b precedence, attribution A1-A3 | `T4T_BASE_URL=<preview> python3 tests/e2e/checkpoint2_browser.py --screenshots screenshots` | PASS — 46 of 46 (23 per viewport). Report: `test_reports/checkpoint2_browser.json` |
| 2026-11-24 16:26 | Frontend unit suite after the precedence fix (test 3e) | `cd frontend && CI=true yarn test --watchAll=false --runInBand` | PASS — 26 of 26 |
| 2026-11-24 16:14 | Backend Checkpoint 2 suites: no write/lead endpoint, write attempts rejected, three listed cities, restricted seed | `cd backend && python -m pytest tests/test_checkpoint2_no_writes.py tests/test_checkpoint2_seed.py -n 0` | PASS — 7 of 7 |
| 2026-11-24 16:13 | Frontend unit suite after decisions A and B and stronger tests 12, 15, 16 | `cd frontend && CI=true yarn test --watchAll=false --runInBand` | PASS — 25 of 25 (18 numbered, 3b/3c/3d precedence, wording, 3 attribution) |
| 2026-11-24 ~16:00 | Backend Checkpoint 0/1/2 suites against the three-city seed | `cd backend && python -m pytest tests -n 0` | 25 passed, 13 failed — all 13 assert the full 28-city directory (see Known issues); not changed |
| 2026-11-24 ~15:58 | Local API after migration and seed | `GET /api/health`, `GET /api/public/locations` | PASS — 200, revision `0002`, three cities |
| 2026-11-24 ~15:50 | Frontend unit suite and build at `d8daf86` (audit) | `yarn test`, `yarn build` | PASS — 21 of 21; build compiled |

## Recovery branch test log (2026-12-09, local only)

Branch `recovery/rebaseline-main-from-checkpoint-2`. Local Postgres 16, three-city seed, `APP_ENV=staging`. Nothing deployed.

| Check | Result |
|---|---|
| Frontend unit (`CI=true yarn test --watchAll=false`) | 45 of 45 pass (WheelSizeWidget 3, OffersResults 7 incl. display-only, CP2/CP3 wizard 28, attribution, noAnalytics) |
| Production build (`yarn build`) | compiles |
| Backend, three-city seed | 66 pass, 14 fail before the CP2 no-writes amendment; 13 are the known full-28-city tests, 1 (`test_every_api_route_is_read_only`) conflicted with the CP5 admin POST routes and is amended in its own commit; 13 known failures remain |
| Backend, full 28-city seed (scratch db) | 72 pass, 9 fail: the tests that assert the three-city restricted state, by design |
| Migrations | single head `0003`; downgrade to `0002` drops `uq_shop_offers_active_combo`; upgrade restores it; second upgrade is a no-op |
| Seed rerun | `--review-cities-only` twice: cities, market groups, province configs unchanged (3, 3, 1) |
| Browser `checkpoint2_browser.py` at 390x844 and 1440x900 | 54 of 54 |
| Browser `checkpoint3_browser.py` at both viewports | pass (its "no wheel-size.com request" assertion changed to "GET only, no typed value" after the approved widget) |
| Wheel-Size widget in a real browser | script and iframe load; the vendor shows "Domain Not Authorized" for `localhost`, so the domain must be authorised with Wheel-Size. Manual entry works. Selection events are undocumented, so the confirmed selection is not captured automatically |
| Third-party hosts on step 3 | `services.wheel-size.com`, `fonts.googleapis.com`, `fonts.gstatic.com`; no PostHog, `ap.emergent.sh` or `assets.emergent.sh` |

Screenshots: `docs/recovery-screenshots/`.

### Recovery cleanup re-run (2026-12-09, after Sam's conditional approval)

Removed the `index.html` Emergent meta description (replaced with a Tires4Today description), the Emergent dev-server overlay block in `craco.config.js` (switches, loader, plugin and wrapper) and the `@emergentbase/overlay` and `@emergentbase/visual-edits` dependencies (both were downloaded from `assets.emergent.sh`). No replacement analytics, cookies or recording.

| Check | Result |
|---|---|
| Frontend unit | 45 of 45 pass (guard test now asserts no `emergent`, `rrweb` or `visual-edits` in template, config or package.json) |
| Production build | compiled successfully; no `emergent` string in `build/` |
| Dev server HTML | no overlay script, no `/__emergent_overlay__` route (404) |
| Backend, three-city seed | 68 pass, 13 fail. **Expected by design:** the 13 tests assert the full 28-city directory |
| Backend, full 28-city seed | 72 pass, 9 fail. **Expected by design:** the 9 tests assert the restricted three-city preview state |
| Migrations | downgrade `0003` to `0002`, upgrade, upgrade again: clean, single head `0003` |
| Seed rerun | `--review-cities-only` twice: 3 cities, 3 market groups, 1 province config both times |
| Browser CP2 at 390x844 and 1440x900 | 54 of 54; no non-API writes at all (the earlier `/__emergent_overlay__` writes are gone), third-party hosts only fonts |
| Browser CP3 at both sizes | pass |

Seeds and tests were not changed to make either failure group pass.

Checkpoint 3 status: the exact Wheel-Size embed is implemented; the widget loads but is blocked by Wheel-Size domain authorization (Sam must authorize the domains); manual entry works and is always available; widget selection capture is not implemented because Wheel-Size selection events are undocumented; the driver can proceed without the widget.

## Decisions pending user approval

- Checkpoint 3 vendor entitlement and permissions, or approval of a revised lookup requirement. No tag,
  merge, deployment, launch or Checkpoint 4.
- Optional: switch off the development overlay in dev previews; self-host fonts; fix the template meta description.
- Launch-time: restore the full location seed or split the backend suites (see README).

## 2026-12-09 — Checkpoints 4, 5 and 6 completed and wired end to end

Session request: "logically complete everything". Authorization covered local build, test and
documentation only. No deployment, no Railway settings, no migrations against any hosted database,
no approval tags.

### What changed

| Area | Change |
|---|---|
| Step 3 dead end | Added `continue-vehicle`, so manual entry and the embed both hand off to Step 4 |
| Step 4 (CP4) | `frontend/src/lib/tireMatchWizard.js` holds priority, budget cap and urgency with a browser-only draft; `PreferencesStep.jsx` renders it and requires all three |
| Step 5 (CP6) | `TireMatchPage.jsx` renders `OffersResults` from the public matcher with exact size, package (pair or set of 4), city, condition, tire type and a hard budget cap; no-match copy included |
| Need mapping | `WIZARD_NEED_TO_API` maps wizard needs to API need values so winter requests filter correctly |
| Tire type (CP6) | `tire_type` filter added to `backend/offers.py` and `backend/public_api.py` and passed from `offersApi.js` |
| Demo partner (CP5) | `seed.py --with-demo-offers` creates ABC Auto (Ottawa, `is_demo`, capacity 6) with four 205/55R16 offers: Toyo pair $260, Bridgestone pair $340, Sumitomo set of 4 $390, Goodyear set of 4 winter $570, all-in, valid today +120 days |
| Production guard (CP5) | Demo rows hidden by the public matcher whenever `APP_ENV=production`; the demo seed refuses to run outside staging or development |
| Copy | "Semi-known brand" changed to "Value brand" on offer cards |

### Test log

| Check | Result |
|---|---|
| Backend, three-city seed + demo offers | 72 pass, 13 fail. **Expected by design:** the 13 tests assert the full 28-city directory |
| Frontend unit (`CI=true yarn test --watchAll=false`) | 50 of 50 pass (5 suites) |
| Production build (`CI=true yarn build`) | compiles |
| Checkpoint 2 browser suite | 54 of 54 |
| Checkpoint 3 manual checks | pass |
| Checkpoint 4 browser run (`tests/e2e/checkpoint4_browser.py`) | pass at 390x844 and 1440x900 |
| Migrations | single head `0003_active_offer_unique_index` |
| Seed rerun | `--with-demo-offers` twice: 4 demo offers both times, no duplicates |

### Known gaps carried forward

- Wheel-Size widget still shows "Domain Not Authorized" for localhost; the domains must be authorised by Sam. Widget selection capture is not built.
- The admin page at `/admin/offers` is reachable but the API behind it requires a bearer token; real admin sign-in is Checkpoint 5/11 work that was not in scope here.
- Demo partner data only. No real shop has supplied offers.
- The Request This Offer action is deliberately absent from the offer card until Checkpoint 7 can create a lead.
- No Railway access: `t4t.up.railway.app` returns a Railway "Application not found" page, the credential request was declined and the Railway dashboard is logged out. Nothing is deployed.
- No GitHub authentication in this environment, so the commits below are local only and could not be pushed.

## 2026-12-08 — Driver-facing polish (approved)

Sam approved Checkpoints 3, 4, 5 and 6 and asked that the flow convert drivers while staying
logical, efficient and intuitive. Work was limited to presentation: no new checkpoint, no lead
capture, no deployment.

### What changed

| Area | Change |
|---|---|
| Offer card | Price is the headline at 3xl, with the per-tire figure and a "nothing added at the counter" line; the heading no longer repeats the price |
| Ordering | Results sort by all-in price in the client so "lowest first" is true regardless of API order |
| Badge | "Lowest price" appears only when there is more than one offer |
| Budget cap | When a cap hides every offer, results say how many offers sit above it and the cheapest price, with one tap to show them |
| Recovery actions | "Change tire size" alongside "Change my preferences"; `edit-vehicle` now works from step 5 |
| Step 4 layout | Budget and timing options render two-up on a phone, so the step is about two screens instead of a long scroll |
| Progress | Step name on phones, full six-step track from 640px, plain "Back to Ottawa" instead of "Exit intake" |
| Copy | Step 1 explains only shops that install in the chosen city are shown; preference legend no longer duplicates the heading |

### Test log

| Check | Result |
|---|---|
| Frontend unit | 53 of 53 (3 new: budget reveal, price headline with badge, change-size action) |
| Backend, three-city seed | 72 pass, 13 by-design failures |
| Production build | compiles |
| Checkpoint 2 browser suite | 54 of 54 |
| Checkpoint 3 browser run | pass, both viewports |
| Checkpoint 4 browser run | pass, both viewports |
| Screenshots reviewed | Step 4 and Step 5 at 390x844 and 1440x900; one defect found and fixed (badge shown on a single offer, price printed twice) |

### Still open

- The funnel ends at the price list with no request action. That is Checkpoint 7 (lead capture and operator alert) and needs its own approval.
- The lowest budget tier is "Under $400", so a driver with a $300 budget cannot say so. Tier prices deserve a product decision.
- The city badge reads "Not open for requests yet" while demo prices are shown, because Ottawa is `onboarding` in the seed. Correct for staging, confusing in a demo.

## 2026-12-08 21:57 — Push to GitHub

`main` pushed to https://github.com/sbnem68/tires, `2fe9e8b..eb65f07`, fast-forward after the GitHub
connector was authorized. The six commits (Checkpoints 4/6 wiring, Checkpoint 5 demo seed, docs
reconciliation, the conversion pass, the offer-card tightening) are now on the remote, and local `main`
matches `origin/main` with 0 commits ahead and 0 behind.

No approval tags were created: Sam has tagged checkpoints himself (0 and 1) and Checkpoints 3-6 have no
tag. Say the word if you want `checkpoint-3-approved` through `checkpoint-6-approved` created and pushed.

## 2026-12-09 05:45 UTC — Email-first requests, the shop's own link, and the operator desk

Two slices in one session, both from Sam's questions in the working thread.

**AG-0029 — the shop side and email-first contact.** Step 6 now needs an email and nothing else: name
and phone are optional, the channel is inferred (email when an address is given, otherwise text), and
choosing a channel is what marks the field touched. A shop gets a rotatable private link
(`/shop/{token}`) with no account and no password; it can confirm a price for the week, change one into
a draft, take a set down, or add a size, and it can never publish itself. Every offer now carries
`confirmed_at`, `price_week_start` and `confirmed_via`, and the public query hides a price nobody
confirmed inside the seven-day window, so "current this week" is enforced rather than promised.

**AG-0030 — the listing and the queue.** A shop's listing is four prices, two pairs and two sets of 4,
held in `shops.offer_slot_limit` (migration `0006`) so more is a paid addition rather than a hidden
limit; a write over the cap is refused with shop-facing copy that names the way forward, and a paused
price frees a slot at once. `backend/relay.py` adds the operator's desk: chase a shop that went quiet
for 90 minutes, then work the waiting requests an agreed offer can answer exactly, then nudge the shops
whose prices are about to leave the site. Each request carries its three best shops and a turn count,
and the fairness rule is equalising rather than alternating. The queue is read-only; asking a shop stays
on `assign` + `ask`, so the lead's audit trail remains the only record. `OPERATOR_DESK.md` is the
runbook.

Test log: backend 292 pass with the 14 documented by-design failures on the three-city seed; frontend
170 pass across 15 suites; production build compiles. Nothing deployed, no hosted migration, Supabase
still at `0004`.

Still open: whether the four-price listing and the "reply to this email for more slots" copy read right
to a shop owner; the 90-minute chase threshold is an unvalidated guess; issuing a shop's link is still a
copy-paste with no email that carries it; and the batching of candidate lookups in the queue will be
needed when a city holds hundreds of open requests.

## 2026-12-09 06:20 UTC — The shop's receipt, and the price that says when it was checked

Both halves of one question: does this convert the two sides, or only one?

**The driver's half — the trust line.** The weekly confirmation was already enforced in the query and
then thrown away before it reached the screen, so the one thing no competitor does was invisible at the
moment the driver decides. `freshnessLine` now reads `confirmed_at` and puts "Confirmed by the shop
today / yesterday / 3 days ago / this week" on every card, above ask copy that says plainly that a
person rings the set in and that the details go to us, not the shop. No backend change: the public
payload already carried `confirmed_at` and `freshness`.

**The shop's half — the receipt.** A shop's side of this deal is unpaid work: four prices kept true and
a reply to every request. `backend/receipt.py` counts what the listing produced - requests sent,
answered, the answer rate, outcomes, quotes written and accepted, appointments, installs, referral owed
and paid - from `lead_events` and `installs`, never from an estimate. `GET
/api/admin/shops/{id}/receipt` returns JSON plus one summary sentence and exactly one ask; `POST
/api/admin/shops/{id}/receipt/send` emails it as plain text through the normal transport, and a shop
with no address gets a 409 rather than silence. The shop's own page carries the same two numbers in a
`week` block, so it does not have to wait for Monday. Nothing in it names a driver or says one went
elsewhere. `OPERATOR_DESK.md` has the runbook section.

Two smaller corrections made while testing: the offers card keeps "gave us this price" (the shop is
attribution, not the thing being chosen) now that the freshness line sits beside it, and the receipt's
closing line states the listing the shop actually bought rather than the default four.

Still open: the demand signal on the shop page ("11 drivers wanted this size and you had no price"), a
one-tap reply in the ask email (Yes / Change / Gone), and the 70% answer-rate line in the receipt's ask
is a judgement rather than data.

## 2026-12-09 06:50 UTC — The receipt becomes a Monday routine

The receipt was honest and reachable one shop at a time. That makes it a favour. What was missing was
the thing that turns it into a rhythm at three hundred shops: knowing who is owed one.

`receipts_due` returns two lists and nothing else - the shops owed a receipt this week with their two
numbers and the sentence they would receive, and the shops that are not getting one with the reason
(no email address, paused, demo row, already sent this week). A skip always has a reason an operator can
act on, because a silent skip is how a shop stops hearing from you and you never find out.

`run_receipts` is a dry run unless it is confirmed, and on confirmation it sends each due shop once and
stamps `shops.receipt_sent_at` - migration `0007`, one nullable column, because the receipt itself is
counted from events and needs no storage. The stamp is written only after a send succeeds, so a failed
delivery leaves the shop due and the next run picks it up. Demo shops and any shop that is not `active`
are never emailed, which means the run is safe to hand to a scheduler later without a second opinion.

Routes: `GET /api/admin/receipts/due` (read-only) and `POST /api/admin/receipts/run` (named in the
no-writes allow-list). Nine new tests, including the one that matters most: two runs in the same week
produce one email. The runbook section is in `OPERATOR_DESK.md`.

Test log: backend 312 pass with the same 14 by-design failures; receipts suite 20 of 20; frontend
unchanged at 175 across 15 suites; build compiles. Nothing deployed.

## 2026-12-09 07:15 UTC — The admin section becomes an operator's day

Sam's framing is the right one: a shop is not buying software, it is buying a pre-qualified driver with
a size, a budget and a day. So the admin section needed to stop being four tables reachable only by
curl and start being the day itself.

`backend/desk.py` is composition and nothing else - `GET /api/admin/desk` returns the queue plus the
receipts owed, with a headline that names whatever expires first. It does not re-rank anything; the
queue keeps its ordering and the fairness rotation, the receipt keeps its numbers, and a test holds the
two to the same counts so the screen and the rule can never drift.

`/admin/desk` is the screen. Calls to make now with a tappable number and a link to record the answer;
requests one message away with the driver's size, budget band and timing beside the shop's price for
it, and "Copy the ask" putting the exact words on the clipboard; requests with no price behind them;
shops whose prices are fading; receipts owed with their summary sentence, a per-shop Send and a Send all
that goes through the confirmed run. Only two actions: copy the ask, send the receipts. A lead is still
changed on its own panel, so the desk cannot become a second, quieter way to write to one. `AdminNav`
links the four screens.

Test log: backend 319 pass with the same 14 by-design failures; desk suite 7 of 7; frontend 181 across
16 suites; build compiles. Nothing deployed.

Still missing, in order: a one-tap reply in the ask email (Yes / Change / Gone), a per-shop page holding
its listing, receipt and link, a demand signal on the shop's page, and a scheduler for the Monday run.

## 2026-12-09 06:35 UTC — The shop answers the ask in one tap

The ask email was already complete except for the reply. It named the set, the price, the size and the
timing, then asked the shop to reply to an email - which means the answer arrives when the shop next
sits at a keyboard, and costs a transcription when it does. Three links - Yes, Change, Gone - make the
answer one decision on a phone at the counter.

`backend/shop_reply.py` is the whole of it. The token is minted only when the ask is actually sent, so
a lead nobody asked about has no link that could answer it, and it reaches exactly one lead. Opening
the link reads; a mail scanner must not be able to answer for a shop, so the choice in the URL only
preselects and the single POST records it.

The rules are not new. The answer goes through `routing.record_answer`, the same function the operator
types into, which is why a confirmation still needs a real price - the listed one where an offer
exists, typed in where the week's price has gone - and a different set still needs a sentence. The one
addition is `actor`, so the event trail says the shop answered rather than Sam. Repeating the same
answer writes nothing; changing one is refused, because that is a conversation.

Routes: `GET /api/public/shop-reply/{token}` (read-only) and `POST /api/public/shop-reply/{token}/answer`
(named in the no-writes allow-list). Migration `0008`, one nullable unique column on `leads`. The page
is `/r/{token}`; the email keeps "reply or call" when no public URL is configured, and prints no link
it cannot build.

Test log: backend 332 pass with the same 14 by-design failures; reply suite 13 of 13; frontend 191
across 17 suites; build compiles. Nothing deployed; Supabase still at `0004`.

Still missing, in order: a per-shop page holding its listing, receipt and link; a demand signal on the
shop's page; a scheduler for the Monday run.

## 2026-12-09 - The yes becomes a quote in the same minute (AG-0038)

The relay had one hand-off left in a person's hands: a shop taps yes, and then the price waits in the
desk for someone to open the lead, draw the quote and send it. That gap is where a warm answer goes
cold, and it is the operator's time spent on the happy path rather than on the exceptions.

`quotes.auto_quote_after_answer()` closes it. It runs after `routing.record_answer` in both the desk
route and the shop's one-tap reply, draws the quote from the confirmation the shop actually gave, and
emails the driver with the 72-hour window attached. It never raises - the recorded answer outranks the
quote - it reuses a live quote instead of duplicating one, a second tap sends nothing, and a lead with
no email gets a draft quote and a `quote_auto_unsent` event rather than a quote marked sent that nobody
received. Every skip names its reason in the trail.

The quote itself now answers the objection a cold shop site creates. `inclusions` lists the five parts
of "all in" from the shop's own flags, with a false flag shown as not included rather than hidden;
`checked` says who confirmed the price and when, and carries the shop's own words when it left a note.
Both appear on the driver's quote page and in the email. The shop's reply page now tells the shop when
its price has already reached the driver.

Test log: backend 342 pass with the same 14 by-design failures; auto-quote suite 10 of 10; frontend
194 across 17 suites; build compiles. Nothing deployed; Supabase still at `0004`.

Still missing, in order: a fresh-check request from the driver's quote page; an alternatives page for a
"gone" answer; a per-shop page holding its listing, receipt and link; a scheduler for the Monday run.

## 2026-12-09 - The driver can ask for a fresh check (AG-0039)

A quote holds for 72 hours, but the price behind it was only true on the day the shop said it. The
driver who opens it on day two is the warmest person in the funnel and the least likely to pick up a
phone. Until now their only options were to accept a number we could no longer stand behind, or to let
it expire in silence.

`POST /api/public/quotes/{token}/recheck` is that missing tap. It is offered only where it is honest -
more than 24 hours since the check, quote not accepted, no request in the last 6 hours - and where it
is not, the page says why instead of hiding the button. The route stamps `leads.recheck_requested_at`,
writes one `recheck_requested` event with actor `driver`, and emails the desk with the set, the price,
the shop and the dashboard link. A re-check is the warmest signal short of an acceptance, so it goes to
a person, not a queue. A second tap returns the same state rather than an error.

It cannot move a price, promise stock, book anything or touch another lead: the shop still answers, and
the answer comes back through the same availability route as the first one, drawing a fresh quote with
a new clock on it.

Test log: backend 349 pass with the same 14 by-design failures; recheck suite 7 of 7; frontend 197
across 17 suites; build compiles. Migration `0009` applied locally only; nothing deployed, Supabase
still at `0004`.

Still missing, in order: the alternatives a "gone" answer deserves; a per-shop page holding its
listing, receipt and link; a demand signal on the shop page; a scheduler, which the desk alert and the
Monday receipt both quietly need.

## 2026-12-09 - The shop sees the car before it answers (AG-0041)

The most common reason a shop answers an ask with "let me check and call you back" is that it does not
know what the car is. `PROPOSAL_SHOP_RELAY.md` ranked that first because it is the cheapest objection
to remove: the driver already gave the vehicle at intake, and until now only the driver's own page used
it.

`routing.vehicle_line()` joins the year, make, model and trim into one line, and `size_note()` adds
"(the driver typed this in - worth a glance)" when the size came from the driver's hands rather than a
lookup. Both land in the ask email and in the ask summary of the shop's one-tap reply page. A lead with
no vehicle says "not given" in the email and renders no Vehicle row at all, because an empty label
reads like a form the shop failed to fill.

The note is deliberately soft. The driver's own typing is the one input a shop can catch for free
before ordering rubber it cannot return, but the request is still a request, and nothing here asks the
shop to confirm anything before it answers.

Nothing else moved: the reply is still one tap with no new required field, no migration was needed, the
driver's name, phone and email still appear nowhere on the shop's side, and no copy implies stock,
confirmation or a booking.

Test log: backend 351 pass with the same 14 by-design failures; frontend 199 across 17 suites; build
compiles. Nothing deployed; Supabase still at `0004`.

Next in the proposal's order: the inclusion checklist and an exclusions line on the same ask, then a
structured "propose a time".

## 2026-12-09 - "All-in" means the same thing on both screens (AG-0042)

"Out the door" is the phrase a shop uses to add a fee at the counter, and the phrase a driver uses when
they suspect one. The driver's quote already itemised its inclusions; the shop's ask did not, so a shop
could confirm one number and mean another.

`routing.all_in_text()` builds the sentence from the shop's own five flags -
"The price covers the tires, mounting, balancing, taking the old tires away and taxes - nothing added at
the counter" - and it appears in the ask email and under the price on the reply page. A row missing a
flag is named ("Not included: taking the old tires away") rather than covered by silence.

Two things were considered and deliberately not built, because they would make the site harder rather
than more honest. An exclusions editor cannot apply to a live listing: `ck_shop_offers_all_in` already
requires all five inclusions on an active offer, and loosening that would let a shop publish a price
that is not all-in. A deposit or card on file would break the promise in `ROADMAP.md` section 1a and
make every "nothing has been charged" screen false; recording whether the driver came is the honest
version of that, and it is still on the list.

Test log: backend 353 pass with the same 14 by-design failures; frontend 200 across 17 suites; build
compiles. Nothing deployed; no migration, Supabase still at `0004`.

Next in the proposal's order: a structured "propose a time" on the shop's answer.

## 2026-12-09 - The yes can carry a time (AG-0043)

A shop that says "yes, still available" and stops there leaves the driver with a price and no idea when
to turn up, which is the phone call this whole flow exists to remove. The operator's form could already
take an appointment time; the shop's one-tap link never asked, because asking a person at a counter to
type a date into a phone is its own friction.

So the link offers four chips instead - today morning, today afternoon, tomorrow morning, tomorrow
afternoon - and none of them is required. The one the shop taps is resolved to a real date the instant
it is picked (`shop_reply.resolve_window`), so "tomorrow" cannot drift: the driver reads "Thu 10 Dec,
morning" on the quote, and the quote email, which already printed `appointment_at`, prints it too.
Windows whose time has already gone are not offered at all, judged in the shop's own timezone.

The rules stay as narrow as the rest of the flow: a time only goes with a yes (attaching one to "gone"
is refused, because it would be a promise nobody can keep), and the window is displayed rather than
enforced. Nothing reminds anybody of it yet, which is exactly the next item on the list - minimum
notice as display only.

Test log: backend 357 pass with the same 14 by-design failures; frontend 203 across 17 suites; build
compiles. No migration; nothing deployed; Supabase still at `0004`.


## 2026-12-09 - The desk signs in once, and the count is the fact (AG-0044 to AG-0060)

The slices after AG-0043 stopped adding screens and started making the existing ones honest. Notice,
promise, vehicle, "all-in" and the time a shop gives all became sentences the driver and the shop read
in the same words, each drawn from one function so two screens cannot drift. AG-0046 recorded the
outcome nobody had recorded: whether the booked driver came. AG-0047 closed the route from "signed" to
"visible to drivers" by setting capacity at signing and showing, on an operator screen, why a shop's
prices are not showing. AG-0048 replaced the single shared admin token with named accounts, so access
can be given and taken one person at a time and every recorded action carries a name.

AG-0054 then made that usable: one gate in front of all six admin screens, checked against
`GET /api/admin/me` before a screen renders, held in `sessionStorage` only, with a Sign out, an email
that must match the token's own, Accounts owner-only in both nav and API, and Today opening on the day's
work. AG-0055 gave guessing a cost - eight failures in five minutes from one address buys a 429 with
`Retry-After`, one good sign-in clears it - let a role change without reissuing a token, guarded the last
owner, and made a `scheduler` account creatable from the screen so the Monday run can be armed without a
shell.

AG-0056 wrote the migration that closes the database itself: RLS on the 17 application tables in
`public`, no policies, default deny, with a documented rollback and a local proof that the owner sees
rows a granted stranger cannot. It is written, proved and unapplied on Supabase, which is a credentials
problem rather than a code one. AG-0057 answered the listing question Sam kept asking: the tire count is
now the fact everywhere - a 2 / 4 chip on the card, "all-in for 4 tires" on the price line, the count in
the heading, the request summary, the receipt, the driver's confirmation and both lines of the shop's
message - and the per-tire figure moved into a disclosure that calls itself a guide for comparing rather
than a second charge.

AG-0060 was verification rather than product: both suites re-run from an empty database, the sign-in
contract checked against a live server, and the two documents that had drifted (`WORKSPACE_STATE.md`
and the log's Status Snapshot) put back in line with `main`.

Test log: backend 422 pass with the same 14 by-design failures; frontend 239 across 22 suites; production
build compiles. Migrations `0005`-`0012` exist locally and are unapplied on Supabase, which sits at
`0010`. Nothing is deployed; SMTP is console-only and SMS is blocked outside code.

## AG-0063 - the funnel, the ceiling and a suite that runs itself (2026-12-09)

The build could describe every stage of the business and could not count any of them. `backend/metrics.py`
and `GET /api/admin/metrics` now turn the existing audit trail into one funnel - requests, asked,
responded, confirmed, quoted, accepted, booked, came - counted per lead over a cohort of requests made in
the window, with every rate against the stage immediately before it and `null` where a denominator is
empty. Demo rows are excluded by default. The desk shows it on Today, because six navigation items is the
ceiling.

Two of my own expected numbers were wrong when the tests were first run (the responded stage and a
median), and the tests were corrected rather than the code: that is the reason the figures are worth
trusting. The module caught a real bug in that same pass - events were being written into a set named
`answered` while the stage was called `responded`, which would have reported zero forever.

The two public POSTs now share one ceiling (20 submissions per connection per ten minutes, counted per
form) so a script cannot fill the desk with rows nobody can phone, and the counter is separate from
sign-in so a busy form can never lock the desk out. `.github/workflows/tests.yml` runs both suites, the
build and the log gate on every push, with the 14 by-design failures named and deselected. Finally,
`requirements.txt` lost an unused Google/Gemini stack that made the documented install step fail
outright (`ResolutionImpossible`); nothing in `backend/` imported any of it.

Still open from the same list: A9 (which database the host reads), D2 (SMTP), A2 (uptime watching),
A3 (lead paging and export), D1 (a real partner).

## AG-0064 to AG-0066 - A9 answered, and something finally watches the host (2026-12-09)

Sam confirmed that `t4.up.railway.app` reads the Supabase project, which turned the largest open question in
the build from a worry into a measurement. The project was read directly: it is at `0012`, RLS is on for 17
of 18 public tables with `alembic_version` deliberately off, there are zero policies, every table is owned
by `postgres` (which bypasses RLS, so the app works), and the anon key is refused with `42501` on `leads`,
`shops`, `quotes`, `installs` and `admin_users`. The earlier note that it sat at `0010` with everything open
was stale, and it had the risk backwards: the live copy was never the abandoned one. The assumption worth
remembering is that this works because the app connects as the owner - pointing `DATABASE_URL` at a
non-owner role would return zero rows silently rather than failing.

`.github/workflows/uptime.yml` then put a clock on `/api/health`, the frontend root, the public config and the
locations list every fifteen minutes. Its first manual run went red on a 502 that was the service restarting
for the very deploy that added the workflow; each check now retries three times before it is called a
failure, because a redeploy lasts seconds and a real outage does not.


## AG-0122 to AG-0129 - the desk patch: a pipeline, one page per shop, and the demand nobody sells (2026-12-11)

The approved Admin Desk Relay Patch put five features on the desk. Three are shipped and one now waits on a
merge. The pipeline board (`backend/pipeline.py`, `/admin/pipeline`) puts every request in the stage its own
status names, oldest first, and invents no second vocabulary. One page per shop
(`backend/shop_history.py`, `/admin/shops/:shopId`) answers what a shop has done - asks, prices sent and
accepted, bookings, installs, no-shows - with each count defined beside the query that makes it. Both are
read-only; a lead is still edited on its own panel, and capacity and status keep their one control on the
list. The third, built on `build/missed-demand` and unmerged, is the missed-demand signal: `missed_demand.py`
counts, per city and tire size, the drivers who asked for a size that no shop there can show a live price
for, because that is the sentence that turns a recruiting call into a specific one. It measures supply the
way a driver meets it - active, confirmed this week, non-demo, past the shop gate - and it reports requests
that ended without an install beside that count rather than adding them into a single "missed" figure, since
one is a supply gap and the other is history. The frontend suite is green at 325 across 32 suites; the
signal's 16 backend tests have not run against a database, and the log says so.

## AG-0130 to AG-0142 - the suite stops expiring, and the quote email lands (2026-12-11 to 2026-12-13)

Three failures had been red on `main` long enough to look like the product. None were. Seven tests pinned the appointment
`2026-12-11T09:30`, so they passed until that date arrived and then failed forever; they now come from
`backend/tests/appointments.py`, which computes an instant two days ahead (AG-0134). The shop reply test compared a
Toronto-aware appointment date against a UTC confirmation stamp, which is why it failed only through the Toronto evening;
both sides now read the shop's clock (AG-0135). And because nothing stopped the next test hardcoding a date, a guard now
fails any quoted ISO-8601 date-time in the suite that does not carry a `# fixed date:` reason (AG-0137) - a stated reason
rather than a blanket ban, since three legitimate uses of a fixed instant exist.

With the suite trustworthy again, the quote email slice could finally be measured. It had been written in AG-0116 and
never run, because that session had no database. `feat/quote-email-resend` was rebased onto `main` after the release gate
and the guard (AG-0139), and the rebase's own defects - a sliced character in a test file and a route list that did not know
the new route - were caught by CI and fixed (AG-0140). Its first real run was green: backend 633 passed, frontend 331 across
32 suites, which is the first evidence those six email tests work rather than compile (AG-0141). Merged as `ed423b9` and
verified on the host (AG-0142): the bundle moved to `main.c3df639e.js`, it carries the resend copy, the release gate's copy
is still there, and the resend route answers an unknown token with the product's own sentence.

What the slice does matters more than the counts. The page says what actually happened to the email - "we emailed this
quote to d•••@example.com" only when a message left by SMTP, and "we could not email this quote, so this page is your
copy" when the transport is the console - and it offers one tap to send the identical message to the address already on the
lead, capped at three an hour per quote so a forwarded link cannot fill an inbox. Because the host still has no mailbox, the
honest state on staging is that it could not email anyone, which is the feature behaving correctly and the reason an SMTP app
password is still the first blocker in every entry.

## AG-0144 to AG-0158 - the desk gets tables, the wizard gets a real lookup, and readiness gets a definition (2026-12-13)

The desk stopped being a pile of cards. The offers screen became a sortable table with row expansion and a
collapsed import (AG-0144), then gained grouping by shop with search and clickable filters (PR #44). The shops
list was worse: `/admin/shops` rendered 347 shops as 347 fully editable cards, about 70,000 pixels of page with
no way to filter it. AG-0151 rebuilt it as one row per shop with five blocker buckets that double as filters
(prices not showing, no link, no installs a day, no email, live), search, city and status selects, sortable
columns, a 50-row page and a "Next step" column, with only the open row editable. Its merge (AG-0152) moved the
served bundle to `main.d74ff49a.js`.

Feature 5 of the desk patch was named but never defined, and agents had refused to invent it. AG-0153 built the
readiness check on four facts the API already returned and the product already needs: a link the shop can open,
an install capacity above zero, at least one price a driver can see, and an email for the ask and the receipt.
No threshold, score or new number was invented, and the gate set was recorded as a proposal rather than a product
decision; Sam approved it, and AG-0155 then made three of the four readings defer to the backend instead of
restating it - a blank address is no address, an `intake_url` satisfies the link gate even if the flag lags, and
the price gate repeats the shop's own `not_showing_reason`. The email gate's reason now says a phone call still
reaches the shop while the gate still blocks, because the desk relay is email-driven; that remains a judgement
Sam can overrule. #47 and #48 merged as `e5f0892` and `e032878`, moving the bundle to `main.980b9a6e.js` and then
`main.2bc4b228.js`.

The wizard's size lookup changed hands. The Wheel-Size widget and its script loader were deleted and the
TireShopper embed took their place (AG-0146, PR #40), with the sandbox cut back to only what the lookup's own
served code needs once that code was read (AG-0148, PR #41), and the step reworked so the frame's credit is
covered by a strip in its own colour, the field is labelled "Enter tire size" and marked Required, and the
sidewall help sits in a disclosure (AG-0149, PR #42). One gap was left open rather than papered over: "Full
details on TireShopper.com" sits after a result list of varying length inside a cross-origin frame, so no fixed
cover can hide it without hiding results; it stays visible but unclickable, and the choice is Sam's. Step 4's
"Quality used" option was removed in PR #43.

The record caught up with the data. 1,511 prospects, 342 onboarding shops, 332 prospect-to-shop links and 365
prospect addresses had existed only in a handoff file outside the repository, so a fresh clone would have
re-imported both lists; AG-0150 wrote `docs/DATA_POPULATION.md` with the population, the reasoning behind each
write and the audit behind it (PR #45). AG-0157 then corrected three records that had drifted - the baseline
naming `main` at `a9b4797` and a bundle four merges old, a database bullet claiming 5 shops, and two claims
still marked in progress after their work had landed - and AG-0158 cleared 67 completed rows from Active Claims,
taking the log gate from 66 warnings to zero.

Two things still block a real walkthrough, and every entry in this stretch says so. No SMTP app password exists,
so the host's transport is the console with `delivers: false` and no mail leaves staging. And no session has held
an admin token, so the authenticated screens are proven by the deploy, the routes and the bundle's own strings
rather than by being rendered with real rows. The CI run has been green on all three jobs before and after every
merge in this stretch.

## AG-0159 to AG-0181 - three checkpoints close, Toronto splits the map, and the embed lands (2026-12-13)

The desk and the supply side were already built; this stretch was mostly about making the repository tell the
truth about it and then closing the checkpoints that had been waiting. AG-0159 refreshed this file's sibling
documents against measurements rather than memory, AG-0160 read the supply logic end to end and found where
activation, visibility, readiness and the relay disagreed, AG-0161 fixed the one that mattered to a phone-only
shop (the readiness email gate became a channel gate), and AG-0163 built the bulk intake-link path for the 342
onboarding shops with a preview and a two-press confirm that never rotates an existing link. #51 merged, and
AG-0165 verified it on the host rather than trusting the merge.

The staging review bar stopped being public. Sam asked for the notification on the staging host to be corrected,
and AG-0166 made the bar render only when a reviewer adds `?review=1`, remembered for that tab and cleared by
`?review=0`; AG-0167 merged #53 and confirmed `t4t.review-tools` in the served bundle, which is the closest this
sandbox can get to watching the bar appear.

Checkpoints 9 and 10 were then audited and checkpoint 11 finished (AG-0168), on Sam's instruction to double check
the first two and finish the third. The audit found CP9 complete except that a quote never named the vehicle the
lead had stored, and CP10 with its install row and fee defaults but no workflow, so the payment-status route, the
Friday reconciliation view and the weekly statement generator were built; CP11 gained `/admin/referrals` and
`/admin/locations`, with the expansion gate held at five active partners and ten completed non-demo installs in the
last full week and no auto-launch. CI then found four defects in that work (AG-0169) and a fifth, the public quote
payload's allow-list, behind them (AG-0170) - each corrected rather than papered over, which is why the suite counts
in this stretch are worth trusting.

Sam's answer on the three checkpoints was to confirm them complete if they were good to go, and they were: AG-0174
recorded the approval in `CHECKPOINTS.md`, `ROADMAP.md`, `plan.md` and the audit document with its date and its two
honest limits - CP11's phone pass was never performed in a browser, and `REFERRAL_PAYMENT_INSTRUCTIONS` is still
unset, so statements say so instead of inventing payment details. The first fully green run of the audited code
measured backend 664 passed with 14 deselected and frontend 382 across 38 suites.

Checkpoint 12 needed data and proof rather than plumbing, because the city page was already city-generic and routing
already refused a shop outside the lead's city. AG-0175 seeded Toronto Tire Centre beside ABC Auto with the four
roadmap offers and its own intake link, and wrote the suite that proves the cities never mix; AG-0176 and AG-0177
then fixed the two stale assumptions CI found in it - the API's need vocabulary is `buy_2_tires`/`buy_4_tires`, and
the "city with no offers" example had to move twice, to Burlington in the end, because each city named before it had
quietly acquired a demo partner. Checkpoint 12 is built, merged as #56 and still unapproved: approval is Sam's, and
the staging seed and browser walk in `docs/CHECKPOINT_12_TORONTO.md` have not been run.

Checkpoint 13 splits cleanly in two. Its embed half is finished: AG-0178 wrote a WordPress plugin registering
`[tires4today_tire_match]` with the production match address fixed in code so a staging host cannot be embedded
publicly, escaped output, slug validation and a titled, lazy, referrer-limited frame, plus six source tests and
`docs/CHECKPOINT_13_DEPLOYMENT.md` as the runbook. Its deployment half - production host, custom domain, separate
production database, live WordPress test and production lead flow - has not been touched, because the roadmap forbids
it without Sam's explicit approval, and the runbook says exactly that. The plugin has never been activated on a real
WordPress site and the sandbox has no PHP binary to syntax-check it, so its rendering is unproven until someone does.

The merge sequence closed the stretch: #54 and #55 as `c803756` and `077aa96` with the button verified in the served
bundle, #56 as `fc6f6d5` with the checkpoint 12 suite running on `main`, and #57 as `ab11736` with the six embed
tests. `main` ended green at backend 676 passed with 14 deselected and frontend 384 across 39 suites. Two things
still block a real walkthrough, unchanged from before: no SMTP app password, so the staging host's transport is the
console and no mail leaves it, and no session here has held an admin token, so the authenticated screens are proven
by routes, tests and bundle strings rather than by being rendered with real rows.

## 2026-12-28 — The vehicle, CASL and blind relay work ships, and the log catches up with it

Two patches arrived from a session that had run out of credits, and both needed work before they could
carry a promise. The first, the vehicle-capture and CASL audience patch, arrived with a review that named
four blockers and a test suite that could not pass as written. The CASL mailing address was optional in
three modules although the law requires one in a commercial message, so a marketing send now refuses
with `MailingAddressMissing`; Rack Drop promoted shops without checking whether they were paused and now
checks; the unsubscribe link's sender duplicated the notification layer's own and now delegates to it;
and the unsubscribe page returned raw JSON until `?ui=1` rendered something a person can read. The
prospect pitch had no identification or unsubscribe footer, could 500 on a same-day resend, and stated an
invented $500 of "estimated work if all booked" - the footer and a same-day dedupe were added and the
number was deleted, because a figure no code produces is the kind of claim this repository has already
been burned by. Two data defects followed the patch: a used-tire lead had nothing to carry its condition,
so `lead.wants_used_tires` and the `_condition_for_db` restriction landed in migration
`0024_vehicle_casl_segments`, and `opted_in_count_for_size` ran one query per row until
`opted_in_counts_for_sizes` batched it. The patch's own two failing frontend cases and its backend test
that opened a city without the launch approval were fixed as tests; the schema was right and the test was
wrong. That branch ended green at 755 backend and 435 frontend tests and merged as PR #107, `b6b7d3c`.

The second patch, the double-blind relay, did not apply to this repository at all. It had been cut
against a base carrying an unpublished merchant-feed module - `_feed_item`, `_render_merchant_xml`,
`_load_city_feed_items` and the feed tests - that exists nowhere in git, so `git apply` refused it and
`--3way` had no blob to fall back on. The branch was rebuilt from the first patch's head with
`git apply --reject`, and the five rejected files were applied by hand against what the code actually
says: the Rack Drop link carrying `source=rack_drop` and copy that promises the shop's name and address
with the Arrival Code; the shop flyer `indexable = false` because it is unlisted; `public_city_shop`
serializing with `blind=False` inside a `noindex, nofollow` response, since a shop's own flyer must name
the shop while staying out of search; and `seo.py` dropping both the shop pages from the sitemap and the
`seller` object from the city JSON-LD, because a blind listing cannot name a seller without ending the
relay. Four defects surfaced beyond the patch and were fixed rather than logged: the admin channel kit
served two audiences through one serializer and anonymised a shop's own kit to itself; the quote email
printed its label twice; a check-in discrepancy alert had no desk address and vanished silently, which
now logs a warning; and a check-in run could sweep months-old visits until `CHECKIN_MAX_AGE_DAYS`
stopped it at fourteen days.

The relay's soundness was the question Sam actually asked, and it holds in both directions. Before
`lead.released_at`, no shop-side message carries a driver's name, phone or email, `shop_reply.public_state`
returns the area label with `identity_hidden: True`, and the driver's quote copy says the shop's name,
street address and phone arrive with the Arrival Code. After release, the full details unlock alongside
that code. The `blind=False` call sites are the unlisted flyer, the SEO shop flyer, the admin's internal
snapshot and the per-shop kits - the smallest set that lets a shop share its own page and an operator see
the truth - and adding a new one is a product decision, not an implementation detail. That branch ended
green at 758 backend and 435 frontend tests and merged as PR #108, `dcce3e1`, after a rebase onto the
squashed `main` was needed because squashing #107 left the branch with pre-squash history.

The log then had to catch up: its newest entry was AG-0246 at the PR #105 merge, so both merges were
invisible to the next agent. AG-0247 to AG-0250 now record them from the branches, checks and review
record, all 47 stale Active Claims rows were released, and `docs/SHOP_VALUE_MAP.md` was written so the
next agent can see what a shop pays and where the code charges it, how the relay creates that value,
which surface of the shop journey each improvement belongs to, and which five leaks are recorded rather
than patched - the free `source=shop_link` path first among them, because a shop can publish that link
and never pay for a visit it generated. On `dcce3e1` the suite re-measured at 758 backend tests and 435
frontend tests, matching what CI measured on both merges.

The three-slice plan from the review then ran to completion, and the log now names each step. AG-0252
carried PR #109: HTTPS transactional transport through Resend and Postmark so a host that blocks
outbound SMTP still reaches an inbox, a delivery signal that requires a verified send rather than saved
credentials, every driver and shop message recorded in `email_messages` with its lead, and a quote link
the desk can copy when mail fails. CI found two real defects in it that no local check could: the quote
path passed `city_name` into `driver_quote_text`'s `shop_name` slot and then named `shop_name` again,
which broke every quote, and the emailed flag and the `/access` portal still treated `smtp` as the only
transport that reaches anyone, which would have told Resend drivers we never wrote. Both were fixed on
the branch and the merge went in as `f958744`.

AG-0253 carried PR #110: the demo-shop `/access` request now writes a `skipped` row with its reason
instead of vanishing while the page claims a link is coming, `is_demo.is_(False)` stayed unconditional
so access routing never forks by environment, staging seeds shops at `onboarding_step = 5` with fresh
weekly confirmations and an offer limit that matches what was seeded, and the shop page gained a
zero-PII view of upcoming visits - Arrival Code, appointment, vehicle, tire set and price, never driver
contact detail. AG-0254 records the merge itself and why PR #110 went into the PR 1 branch first: squash
merging the parent would have stranded a stacked child, and rebasing the child would have needed the
force-push `AGENTS.md` forbids. The cost, a single `main` commit for both slices, is written down rather
than glossed.

The deploy was followed to completion. `/api/health` reports migration `0026`, a connected database, and
`delivers: false` with the mailbox configured - which is the point of the slice, because the badge used
to claim delivery it could not prove. Turning it true is configuration, not code: a Resend or Postmark
key with a verified From domain, then Send a test on `/admin/settings`.

AG-0255 carries the third pull request, the last of the three: the driver-facing dead end where a size with no confirmed
price read "No exact match" even though the desk could price it, a stale offer now nudging its shop and
badging itself for a one-click confirm, a tire size saving in one click instead of two, a contact step
that no longer defaults to texting without a phone, a `.com -> .ca` redirect that preserves the query
string so a sign-in token or quote link survives the hop, and a desk that hides demo rows in production
but not in staging. It applies onto `main` rather than stacking, because PR 1 and PR 2 are already there.
