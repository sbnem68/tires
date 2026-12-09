# Tires4Today — Build State and Roadmap Reconciliation Report

- Repository: https://github.com/sbnem68/tires
- Audit date: 2026-12-09
- Audited `main` at `d49df04` (PR #6). Every remote branch, tag and pull request was read from the code, not from names or messages.
- Scope of this audit: read-only. No application code, migration, seed, deploy, merge, PR or checkpoint was touched. This file is the only artifact and is **not committed or pushed**.
- Tests I ran myself (throwaway Postgres 16 container and git worktrees, since removed): `main` backend 66 passed; `main` frontend 60 passed; `checkpoint-offers-hardening` backend 73 passed, frontend 62 passed; migration 0003 on that branch upgrades and downgrades cleanly. I did not run a production build, a browser test, or the E2E suites on the older branches (their results below are what their own reports claim).

---

## 0. Superseded in part — read this before the audit below (added 2026-12-09, AG-0082)

Everything from section 1 onward describes the tree as it stood at `d49df04` on 2026-12-08. It is kept
because its branch archaeology is still useful, and it is wrong about the following, which were measured
again on 2026-12-09 and are the state that matters:

| Claim below | What is true now |
|---|---|
| "`main` is not the approved build"; approved Checkpoint 2 never merged | Superseded. `main` is at `88d3fb8` (AG-0081) and carries Checkpoints 2 through 8 plus the built, unapproved slices of 9, 10 and 11. PR #7, #8 and #10 to #14 are merged; the only open PR, #4, was assessed as superseded (AG-0081). |
| PostHog and `emergent-main.js` still load on `main` | Superseded. Removed 2026-11-24; `noAnalytics.test.js` and browser test 19 fail if any tracker returns. |
| Strict city precedence not implemented | Superseded. URL city, then saved progress, then nothing, is implemented and tested in `lib/tireMatchWizard.js`. |
| Only Checkpoint 1 verified | Superseded. Measured on merged `main` at AG-0079: backend 511 passed / 14 by-design, frontend 274 across 26 suites, production build compiles. |
| Tires4Today has no verified deployment; `asb1` is a different app | Half superseded. `asb1` is still unrelated and must not be touched. Tires4Today is served at `https://t4.up.railway.app` (not `t4t`), staging, `migration_revision: 0016`, database connected, reading the Supabase project. Production traffic is not approved. |
| Location directory is 14 groups / 28 cities | Superseded. 14 groups and **45** cities: the brief's 28 plus the 17 markets the Overture shop import placed prospects in (all `planned`, unlisted). The seed now carries all 45. |

Where this report and `AGENT_LOG.md` disagree, the log wins for "what is happening right now" and
`ROADMAP.md` section 12 wins for "what is measured".

---

## 1. Executive summary

1. **`main` is not the approved build.** Checkpoints 0 and 1 are on `main` and tagged. The Checkpoint 2 on `main` is the earlier, unverified Replit-agent wizard. It is byte-identical in `tireMatchWizard.js` to branch `checkpoint-2-tire-match-wizard`. The Checkpoint 2 that Sam conditionally approved, then approved subject to follow-ups, lives only on `checkpoint-2-wizard-steps-1-2-continuation` (and its backups) and has **never been merged**.
2. **Both required Checkpoint 2 fixes are absent from `main`.**
   - `frontend/public/index.html` on `main` still loads the PostHog snippet (session recording on, `recordCrossOriginIframes: true`, host `ap.emergent.sh`) and `emergent-main.js`. It is byte-identical to the Checkpoint 1 file. The page also embeds a third-party iframe (TireShopper), and the recorder is configured to record cross-origin iframes.
   - Strict city precedence (URL city, then saved progress, then none) is not implemented. `createInitialWizardState` falls back to the site-wide `selectedCitySlug`, which Sam explicitly rejected.
3. **The build ran ahead of the roadmap.** `main` contains a Checkpoint 3 partial (tire size only), a Checkpoint 5 partial (CSV intake only, no shop management), a Checkpoint 6 partial (public results and cards), and a Checkpoint 4 gap (priority, budget, urgency were skipped; Step 4 is the results screen).
4. **Highest completed and verified checkpoint: Checkpoint 1** (tag `checkpoint-1-approved`). Checkpoint 2 was verified and approved with conditions, but its approved code is not in `main` and its conditions are not met in `main`. Checkpoint 3 is not complete (Wheel-Size blocked, vehicle fields missing, never approved).
5. **The Railway URL `https://asb1.up.railway.app` is not Tires4Today.** It serves a different app ("Bitunix Trade Closer", Express, `robots: index, follow`). All Tires4Today routes return 404 or the other app's HTML. Nothing there can be treated as a deployment of this repository.
6. **Next checkpoint to build: Checkpoint 2 re-baseline (closing the approved follow-ups on `main`), then Checkpoint 3 completion.** Checkpoint 4 should not begin until both are approved. Details in section 9.

---

## 2. Where the build actually is today

| Layer | State on `main` | Roadmap owner |
|---|---|---|
| Schema (migrations 0001, 0002; 15 tables) | Present, tested | CP0 / CP1 |
| Location seed (14 groups, 28 cities, 3 subareas) | Present; Dockerfile runs it on every start | CP0 / CP1 |
| Public location API, city pages, selector, attribution lib | Present | CP1 (approved) |
| Wizard Steps 1-2 (city, postal, radius, need) | Present, but the wrong implementation (see 4.1) | CP2 |
| Step 3 tire size: manual entry plus TireShopper iframe | Present; only tire size is captured | CP3 (partial) |
| Step 4: priority, budget, urgency | **Absent**; Step 4 is the results screen | CP4 (missing) |
| CSV offers import, publish and pause API (bearer token) | Present, API only, no admin page on `main` | CP5 (partial) |
| Shop create / edit / pause admin, offer edit / expire admin | **Absent** | CP5 (missing) |
| ABC Auto and 4 demo offers | **Absent** (anywhere) | CP5 (missing) |
| `GET /api/public/offers`, `OffersResults` cards | Present | CP6 (partial) |
| Lead capture, notifications, routing, quotes, installs | Tables exist from CP0; no routes, no UI | CP7-10 |
| Admin sign-in | Absent; only a static `ADMIN_TOKEN` bearer | CP5 |
| Deployment | Single-service Dockerfile plus `railway.json` exist; no evidence of a Tires4Today deployment | CP13 (not authorized) |

Wizard steps on `main` (`TOTAL_WIZARD_STEPS = 6`): 1 city, 2 need, 3 tire size, 4 results. Steps 5 and 6 do not exist.

---

## 3. Evidence of approval state

- Tags: `checkpoint-0-approved` (`a1ee735`), `checkpoint-1-approved` (`6bd57cf`). No other tags, which is correct: Checkpoint 2 was explicitly not to be tagged.
- Pull requests (all by `sbnem68`; none for the verified Checkpoint 2 work):

| PR | Branch to base | State | Content |
|---|---|---|---|
| #1 | `fix-railway-build` to `main` | Merged 2026-12-06 (squash `e940950`) | Removes private `emergent`/`litellm` pins from requirements |
| #2 | `working-app` to `main` | Merged (squash `97d85c0`) | Brought in the Replit wizard, single-service Docker deploy, SPA serving |
| #3 | `embed-tire-size` to `main` | Merged (squash `0959095`) | TireShopper iframe |
| #4 | `hamilton-demo-offers` to `main` | **Open, draft** | Hamilton demo data, a second `/api/public/offers`, `LocalOffers` |
| #5 | `checkpoint-3-vehicle-tire-size-main` to `main` | Merged (squash `9cc7f0b`) | Step 3 tire size |
| #6 | `csv-offers-results` to `main` | Merged (squash `d49df04`) | CSV pipeline, public offers API, results step |

- Squash merges mean branch tips are not ancestors of `main`. I compared contents: `csv-offers-results` has **zero** file differences from `main`, so it is fully merged.
- Approval statements (Checkpoint 2 "conditionally approved, then approved subject to follow-ups") are recorded in the `checkpoint-3-vehicle-tire-size` copy of `CHECKPOINTS.md` and `ROADMAP.md` ("Approved for development only"). `main` still says Checkpoint 2 "Not started" and Checkpoint 3 "Built, awaiting review". `main`'s documentation does not match the stated approval history.

---

## 4. Checkpoint-by-checkpoint reconciliation

### 4.1 Checkpoint 2 — city, location, need selection, wizard Steps 1-2

What the approved branch (`checkpoint-2-wizard-steps-1-2-continuation`, tested at `b721fe4`, closeout `c05f0c7`) has that `main` lacks:

| Item | Approved branch | `main` |
|---|---|---|
| Analytics, PostHog, recorder, `emergent-main.js` removed from `index.html` (`f79a81c`) | Yes, plus guard test `noAnalytics.test.js` | **No. All still present.** |
| Strict city precedence: URL, saved, none (`9c0258f`) | Yes | **No.** Falls back to site-wide city |
| URL city applied once per session; a URL city that replaces a saved city returns to Step 1 | Yes | No |
| Neutral driver wording, no development language | Yes | Partly; "not part of this checkpoint" still shows to drivers in `StepTwo` and `VehicleTireStep` |
| `Referrer-Policy: no-referrer` on review previews, recorder switches forced off in `craco.config.js` | Yes (dev server only) | No |
| Backend test: API exposes no write or lead endpoints (7 tests) | Yes (`test_checkpoint2_no_writes.py`) | No |
| `--review-cities-only` seed and `test_checkpoint2_seed.py` | Yes | No (and `main` runs the full seed; see 7.4) |
| Real-browser suite (54 of 54 at 390 and 1440 px), screenshots, evidence folder | Yes (`tests/e2e/checkpoint2_browser.py`, `test_reports/cp2_review_evidence/`) | No |
| `ROADMAP.md` and change log (`406893a`) | Yes | **Missing from `main`** |
| Repair-issue description | Required (per brief) | Optional (`TireMatchPage.jsx` line ~233); the brief says "short description" |
| Frontend tests | 29 to 35 (incl. strict precedence, no analytics) | 60 total but none for the two required fixes |

Conclusion: the roadmap's Checkpoint 2 test criteria are only partly met on `main`; the two required follow-ups are not.

### 4.2 Checkpoint 3 — vehicle, tire size, Wheel-Size, manual entry

- `main` (from PR #3 and #5): manual tire-size entry with normalization (`225/45R17`, `ZR`, spaces); a TireShopper iframe (`tireshopper.com/embed/tire-size`) cropped with negative margin; saved in the browser only.
- **Not on `main`:** make, model, year, trim, tire type (Winter / All-season / Summer / Performance / Unknown), tire condition. Commit `80d914e` ("drop optional vehicle fields") removed them, and the original `checkpoint-3-vehicle-tire-size` branch is the only place they exist. The roadmap deliverable 5 requires them, and Checkpoint 7 needs "vehicle details" for lead attribution.
- **Wheel-Size widget: not implemented anywhere.** `ROADMAP.md` records it as blocked on vendor entitlement and storage rights. The roadmap states an alternate lookup "requires Sam's agreement and is not counted as a pass." TireShopper is that alternate. I found no change-log entry recording approval of the substitution. Treat it as an unapproved deviation until Sam confirms.
- Third-party iframe: the page now loads `tireshopper.com` content. Combined with PostHog still on the page (4.1), this violates the "no third-party scripts" rule written into the Checkpoint 2 fix.
- Checkpoint 3 has never been approved. `main`'s `CHECKPOINTS.md` says "awaiting review."

### 4.3 Checkpoint 4 — priority, budget, urgency

Entirely missing. The wizard jumps from tire size straight to results. The frontend never sends `max_price` or `condition` to the API (the backend accepts them). The roadmap options (Lowest price, Known brand, Quality used option, Fastest appointment, Best value; six budget bands; five urgency values) exist nowhere in the repository.

### 4.4 Checkpoint 5 — shops, offers, admin shop/offer management, CSV intake

Present on `main` (`backend/offers.py`, `backend/admin_api.py`):
- CSV template and guide, row-by-row validation (`evaluate_offer`), duplicate detection, drafts-only import, publish with revalidation, pause.
- Rules: shop must be active with capacity above 0, used offers need `sells_used_tires`, all five "includes" must be yes, not expired.
- Bearer `ADMIN_TOKEN`; fails closed when unset.

Missing:
- **No way to create or edit a shop.** CSV rows reference an existing active `shop_slug`, and no route, page or seed creates one on `main`. In production, the only path is manual SQL.
- No offer edit, reactivate or expire action; only publish and pause.
- No ABC Auto shop or its four offers (Ottawa, `is_demo`; $260 / $340 / $390 / $570). The Hamilton demo seed is a different data set (see 5.3).
- No admin sign-in (the plan says admin sign-in required; admin email in `plan.md`). The token is a stopgap.
- No admin page on `main`; `AdminOffersPage` exists only on `checkpoint-offers-hardening`.
- Hardening items (DB unique index, shop-first ordering, 10-offer limit, why-not-public) are only on `checkpoint-offers-hardening`.

### 4.5 Checkpoint 6 — offer matching and public offer cards

On `main`: `GET /api/public/offers?city&need&size[&condition][&max_price]`, a single visibility rule (`public_offers_query`), cards with all-in price, includes list, shop and city, and the no-match state. Demo data is hidden when `APP_ENV` is production.

Gaps against the roadmap: no tire-type match (the roadmap test says "four winter tires" sees the Goodyear offer; the backend ignores tire type), no budget or urgency match, no service-area or opt-in nearby-city match, `shop=` priority only on the hardening branch, "Request This Offer" only shows a note (correct, because lead capture is Checkpoint 7). The no-match copy on `main` is the older wording; the roadmap-exact copy is on the hardening branch.

### 4.6 Checkpoints 7-14

Not started, and nothing on any branch builds them. Checkpoint 0 tables (`leads`, `quotes`, `installs`, `lead_events`, `interest_registrations`, etc.) exist and are covered by CP0 tests, but no route or UI uses them. The Register-Interest form (decided to belong to Checkpoint 7) is not built.

---

## 5. Work beyond the approved roadmap sequence

1. Full Checkpoint 5 CSV pipeline plus Checkpoint 6 public offer API and results screen, merged (PR #6) while Checkpoints 2 follow-ups, 3 and 4 were open.
2. TireShopper iframe (PR #3) in place of the Wheel-Size widget.
3. Hamilton "test data" (PR #4, draft): 12 real shop names from the prospect sheet marked `is_demo` and `active`, with invented prices, and Hamilton forced to `live`. Details in 5.3.
4. Single-service Docker deploy (`Dockerfile`, `railway.json`) merged in PR #2. This is Checkpoint 13 infrastructure built early; no deploy authorization is recorded.
5. Rewrite of approved Checkpoint 1 hero copy in `CityHero.jsx` (commits `c77ec06`, `378a626`, in PR #5). "Your appointment is only set once the shop confirms it." became "Found tires that fit your needs and budget? We'll help you book with the shop, so you both stay in the loop and your time is confirmed." Sam approved the original wording; I found no change-log entry for the rewrite. The new text is softer on roadmap rule 8 ("do not promise appointments before shop confirmation") and should be re-approved or reverted.
6. `AdminOffersPage` and a selected-offer field in saved wizard progress (hardening branch, unmerged).
7. Platform leftovers on `main`: `.emergent/`, `.replit`, `test_result.md` (emergent testing protocol), `design_guidelines.md`, and `backend/requirements.txt` still pins unused packages (`pymongo`, `motor`, `stripe`, `openai`, `google-*`, `boto3`, `pandas`, `numpy`). Not harmful to function, but they enlarge the attack surface and violate "build for production."

---

## 6. Duplicated, conflicting, misplaced, and missing work

### Duplicated
- Two Checkpoint 2 wizards: Replit (`checkpoint-2-tire-match-wizard` lineage, on `main`) and Emergent verified (`checkpoint-2-wizard-steps-1-2-continuation`). Same UI, different `tireMatchWizard.js`, different test file extensions (`.test.js` vs `.test.jsx`).
- Two tire-size implementations: `checkpoint-3-vehicle-tire-size` (full vehicle fields, no embed) and `checkpoint-3-vehicle-tire-size-main` (on `main`: tire size plus embed, fields dropped).
- Two public offers endpoints with the same path `GET /api/public/offers` but different parameters and response shapes: `main` (`city, need, size`, flat list) vs Hamilton draft (`city, package, size`, grouped by shop).
- Two offers vocabularies for `brand_tier`: `semi_known` / `well_known` (CSV pipeline) vs `economy` / `mid` / `premium` / null (Hamilton seed).
- Multiple identical backup copies of the same stalled commit (`bb8e543` is on two branches; `ed98df1`'s content is on the Replit branch and `main`).

### Conflicting
- **Three different migrations named `0003`**, all `down_revision = "0002"`:
  1. `0003_active_offer_unique_index` (hardening branch): unique partial index on active offers.
  2. `0003_checkpoint1_seed_state_correction` (`checkpoint-2-tire-match-wizard`): flips review-city flags.
  3. `0003_seeded_review_city_defaults` (`backup/agent-work-stalled-…063718`): same intent, different file.
  Only one may be the head. Merging any two creates multiple Alembic heads. Migrations 2 and 3 are unneeded if the seed is correct on `main` (the `main` seed already sets Ottawa `onboarding` and the three listed cities). `AGENT_PROGRESS.md` on `main` already warns about the conflict.
- Hamilton demo seed cannot satisfy the public matching rule on `main`. Its offers have `valid_from` and `valid_until` as NULL and brand tier `economy/mid/premium/None`. `public_offers_query` requires `valid_from <= now()`, `valid_until >= now()` and `brand_tier IN (semi_known, well_known)`, so none would ever show. Its own `LocalOffers` component works only through its separate endpoint, which collides with `main`'s route.
- Hamilton demo seed sets Hamilton `live` (with `launch_approved_by = "demo seed"`), contradicting the approved Checkpoint 1 state (no city live; "Coming soon" everywhere) and the roadmap rule against fake inventory. It is guarded by `is_production()`, but the Dockerfile on that branch runs it at every container start.
- `main`'s `CHECKPOINTS.md`, `README.md`, `plan.md`, `AGENT_PROGRESS.md`, `memory/PRD.md` give Checkpoint 2 as "Not started" or "handoff in progress", Checkpoint 3 as awaiting review; PR #6's pipeline is not documented outside `backend/templates/README.md`. `AGENT_PROGRESS.md` on `main` is an old Replit handoff that says `main` "has only the Checkpoint 1 placeholder."
- `ROADMAP.md` (Sam's canonical file) is **not on `main`**, yet `CHECKPOINTS.md` on the Checkpoint 3 branch tells agents to read it. A fresh agent on `main` cannot see the rules.

### Misplaced
- CSV pipeline, public matching, results cards and `selectedOffer` storage: Checkpoint 5/6 work shipped before Checkpoints 3 and 4 were done.
- Docker and Railway config: Checkpoint 13.
- Hamilton demo shops: ABC Auto (Ottawa) is the specified Checkpoint 5 test shop; Hamilton data belongs, at most, to the Checkpoint 12 multi-city test.
- The "Register interest" form: unbuilt, decided for Checkpoint 7.

### Missing
- Fixes: analytics removal, strict city precedence, repair description requirement (Checkpoint 2).
- Wheel-Size widget (or Sam's recorded approval of TireShopper); vehicle fields and tire type and condition (Checkpoint 3).
- Priority, budget, urgency (Checkpoint 4).
- Shop and offer admin CRUD, ABC Auto and four offers, admin sign-in (Checkpoint 5).
- Tire-type, budget, urgency, service-area matching (Checkpoint 6).
- Tax verification admin task (before Checkpoint 13), a separate production database (before Checkpoint 13), split full-directory vs three-city test suites (before launch).
- Privacy and Terms wording (none exists; no links per approval).

---

## 7. Cross-cutting findings

1. **Privacy defect live in the shipped Docker image:** PostHog session recording and `emergent-main.js` in `index.html`, while the page carries attribution parameters in the URL. The approved fix exists only on the branch.
2. **Indexing:** `index.html` on `main` is `noindex, nofollow` and `SITE_INDEXING_ENABLED` defaults to false. Good. (The Railway URL above is the opposite: `index, follow`.)
3. **Admin security:** `/api/admin/*` uses a single static bearer token with `hmac.compare_digest`; no rate limit, no sign-in, no audit trail. Acceptable only as a temporary developer tool. The hardening branch's `/admin/offers` page is public HTML (noindex meta in React); the API protects data.
4. **Seed behavior:** the `main` Dockerfile runs `alembic upgrade head && python seed.py` on every start. The seed never touches operational state after first insert, so this is safe. It seeds 28 cities, while the Checkpoint 2 branch's preview seed holds only 3 (13 CP0/1 tests fail against that preview seed by design, as documented). On `main` the full seed is restored, which is why all 66 backend tests pass.
5. **Environment default:** `APP_ENV` defaults to production, which hides the architecture page and every `is_demo` offer. With no shop-creation path, a production database would show zero offers.

---

## 8. Branch-by-branch inventory

Status key: **Merged**, **Merged (squash)**, **Active**, **Unmerged**, **Stale**, **Backup**, **Duplicate**.
"Ahead/behind" is relative to `origin/main` (`d49df04`).

### 8.1 `main`
- Latest: `d49df04` "Offers CSV pipeline and driver results step (#6)" (2026-12-06).
- Status: default branch; deploy source.
- Files / features: the whole current build (section 2). 137 tracked files.
- Tests: backend 66 (CP0 21, CP1 15, offers 30); frontend 60 (4 suites). All passed in my run.
- Migrations: 0001, 0002. Seed: full 28-city directory. No shop, offer, or demo seed.
- Docs: `README.md`, `CHECKPOINTS.md`, `plan.md`, `AGENT_PROGRESS.md`, `memory/PRD.md`, `test_result.md`, `design_guidelines.md`, `backend/templates/README.md`. Largely stale (section 6).
- Ownership: CP0, CP1 (approved); CP2 (wrong implementation), CP3, CP5, CP6 partial.
- Conflicts: contains the privacy defect and missing CP2 fixes; ROADMAP.md absent.
- Action: **Do not deploy.** Repair through reviewed PRs (section 10). Do not force-push.

### 8.2 `checkpoint-1-city-landing`
- Latest: `6bd57cf` "docs: record Checkpoint 1 approval and decisions"; tag `checkpoint-1-approved`.
- Status: **Merged** (ancestor of `main`, behind 9).
- Content: Checkpoint 1 complete (migration 0002, public location API, pages, selector, attribution, 15 tests).
- Action: **Preserve** as the approved baseline. Keep the tag.

### 8.3 `checkpoint-2-wizard-steps-1-2-continuation`  (the approved CP2)
- Latest: `c05f0c7` "docs: Checkpoint 2 closeout follow-up at b721fe4 …" (2026-11-24). 30 ahead, 8 behind.
- Status: **Unmerged, active-quality, but superseded in time by `main`** (it is the correct source of truth for Checkpoint 2).
- Files: 111 files beyond CP1, of which about 70 are screenshots and evidence under `test_reports/cp2_review_evidence/`. Source changes: `TireMatchPage.jsx`, `tireMatchWizard.js` (297 lines), `attribution.js`, `index.html` (analytics removed), `craco.config.js` (no-referrer, recorder off), `seed.py` (`--review-cities-only`), `.replit`, `replit.md`, `ROADMAP.md`, `scripts/start-preview.sh`.
- Features: Steps 1-2, progress, back, local storage, strict city precedence, neutral wording, privacy fixes.
- Tests: frontend 29 to 35 (`TireMatchPage.test.jsx` 539 lines, `noAnalytics.test.js`); backend `test_checkpoint2_no_writes.py` (7), `test_checkpoint2_seed.py`; browser `tests/e2e/checkpoint2_browser.py` 54/54 at 390 px and 1440 px; `iteration_3.json`, `iteration_4.json` independent testing.
- Migrations: none new. Seed: adds a restricted-seed option; its default changed (all cities `planned`, none listed) so it conflicts with `main`'s seed behavior.
- Docs: `ROADMAP.md`, `CHECKPOINTS.md` (CP2 "Approved for development only"), `AGENT_PROGRESS.md`, README, plan, PRD, evidence.
- Ownership: Checkpoint 2.
- Overlap: replaces `main`'s wizard files; its seed.py default conflicts with `main`'s (do not take the seed change wholesale).
- Action: **Cherry-pick** (not merge) onto a new branch from `main`: the privacy fix `f79a81c` and guard test, strict precedence `9c0258f` and its tests, the no-writes test, `ROADMAP.md`, `craco.config.js` referrer and recorder switches, wording fixes. **Rework** the wizard and test files against `main`'s Step 3/4. **Do not** take the seed change, `.replit`, `replit.md`, `scripts/start-preview.sh`. **Preserve** the evidence folder on the branch (it is large; keep it out of `main` or add it in a separate docs PR).

### 8.4 `checkpoint-3-vehicle-tire-size`
- Latest: `ebaf751` "Document Checkpoint 3 verification and agent handoff". 33 ahead, 8 behind.
- Status: **Unmerged, stale** (explicitly not merged; diverges from `main`). It sits on top of 8.3.
- Files: everything in 8.3 plus `VehicleTireStep` logic in `TireMatchPage.jsx` and `tireMatchWizard.js` (vehicle: make, model, year, trim, tireSize, tireType, condition), `tests/e2e/checkpoint3_browser.py`.
- Features: manual vehicle and tire-size flow with all roadmap fields; Wheel-Size not integrated (blocked).
- Tests: 35 frontend; browser CP3 plus adapted CP2 regression (54/54), as reported (not rerun by me).
- Migrations / seed: none.
- Ownership: Checkpoint 3.
- Overlap: duplicates `checkpoint-3-vehicle-tire-size-main` in intent; differs in fields (this has them) and embed (this has none).
- Action: **Split**. Cherry-pick the vehicle and tire type / condition fields and tests into the Checkpoint 3 completion work; discard the rest after Checkpoint 2 is rebuilt.

### 8.5 `checkpoint-3-vehicle-tire-size-main`
- Latest: `80d914e` "Tire-size step: lookup first with friendlier title, cropped embed, drop optional vehicle fields" (2026-12-06). Behind 2, ahead 4.
- Status: **Merged (squash)** as PR #5 (`9cc7f0b`). 17 files differ from `main` only because `main` has moved.
- Content: `VehicleTireStep.jsx`, `TireSizeLookup` crop, CityHero copy rewrite, `CHECKPOINTS.md`, tests.
- Ownership: Checkpoint 3 (partial), plus a Checkpoint 1 copy change (5 in section 5).
- Action: **Archive** (already in `main`). Open follow-up for the CityHero copy and the missing fields.

### 8.6 `csv-offers-results`
- Latest: `85efd9b` "Offers CSV pipeline and driver results step" (2026-12-06).
- Status: **Merged (squash)** as PR #6; tree is identical to `main`.
- Action: **Archive / delete branch** after confirming the PR is closed and merged.

### 8.7 `checkpoint-offers-hardening`  (preserved WIP)
- Latest: `7e693bb` "wip: preserve offers CSV pipeline, public matching, results step, and tests" (2026-12-07). Contains `5968f0c` "wip: preserve offers CSV pipeline, admin offers page, and active-offer unique index". 2 ahead, 0 behind (clean fast-forward from `main`).
- Status: **Unmerged, active**. The commit messages are misleading: they say "preserve CSV pipeline", but that is already in `main`. The real delta is hardening.
- Files (15, +430/-50): `admin_api.py`, `offers.py`, `models.py`, `public_api.py`, `templates/README.md`, `alembic/versions/0003_active_offer_unique_index.py`, `tests/test_offers.py`; `App.js`, `AdminOffersPage.jsx` (new), `OffersResults.jsx` and test, `api.js`, `tireMatchWizard.js`, `TireMatchPage.jsx` and test.
- Features: (a) migration 0003, a partial unique index so only one active offer exists per shop, size, package, tier, condition, plus race-safe publish with a savepoint; (b) import report with row, shop name, size, package, status, error and saved-as-draft flag; (c) `why_not_public` explanation in admin list; (d) shop-first ordering via `shop=` and a 10-offer cap, ordered by price; (e) exact-size-only matching; (f) installation city on cards; (g) "Request This Offer" now stores `selectedOffer` locally; (h) roadmap-exact no-match copy; (i) `/admin/offers` page using a token held in memory.
- Tests: backend 73 pass (7 new); frontend 62 pass (2 new). Migration up and down verified by me. Browser not tested.
- Ownership: split. (a), (b), (c), (i) and admin work: **Checkpoint 5**. (d)-(f), (h): **Checkpoint 6**. (g) `selectedOffer`: **Checkpoint 7 prerequisite**, premature now.
- Overlap and conflict: its `0003` collides with the two other `0003` revisions on other branches (not with `main`). `TireMatchPage.jsx` touches the same file the Checkpoint 2 rework will change.
- Action: **Preserve** now. After Checkpoint 2 and 3 are re-baselined, **split**: Checkpoint 5 PR (migration 0003, admin page, import report, why-not-public); Checkpoint 6 PR (ordering, limit, `shop=`, copy). Hold `selectedOffer` for Checkpoint 7. **Rebase** onto the new `main`; renumber the migration only if another `0003` lands first.

### 8.8 `hamilton-demo-offers`  (open draft PR #4)
- Latest: `ea8f4f5` "Merge main into hamilton-demo-offers" (2026-12-06). Content: `ca3d49b` plus a merge of `d477192`. 3 ahead, 2 behind.
- Status: **Unmerged, stale, duplicate of CP5/6 intent**. PR #4 is still open.
- Files: `Dockerfile` (adds seed to CMD), `public_api.py` (second `/api/public/offers`), `seed_hamilton_demo.py`, `tests/test_hamilton_demo.py`, `LocalOffers.jsx`, `api.js`, `TireMatchPage.jsx`.
- Features: 12 Hamilton shops, sample offers, Hamilton set live, grouped shop list.
- Tests: 3 backend tests; they check generation and that non-live cities show no offers. They do not check compatibility with the public matching rule.
- Migrations: none. Seed: new demo seed (is_demo).
- Ownership: Checkpoint 5 demo data (but wrong city and vocabulary) and Checkpoint 12.
- Conflict: route collision, brand tier mismatch, NULL validity dates, forces a city live, invented prices attached to real shop names.
- Action: **Discard the code; preserve the shop list** (names, addresses, phones from the prospect sheet) as input for Checkpoint 12 or the prospect import. Close PR #4 without merging after Sam agrees. Build ABC Auto per the roadmap instead.

### 8.9 `embed-tire-size`
- Latest: `d477192` "Embed TireShopper tire-size lookup in the vehicle and tire-size step". PR #3, **Merged (squash)** `0959095`.
- Files: `TireSizeLookup.jsx`, `TireMatchPage.jsx`. No tests, migrations, seeds or docs.
- Action: **Archive.** The TireShopper question stays open (4.2).

### 8.10 `working-app`
- Latest: `e6c4905` "Serve SPA on HEAD requests". PR #2, **Merged (squash)** `97d85c0`.
- Files (22 vs current `main`): wizard, wizard tests, attribution tests, `Dockerfile`, `.dockerignore`, `railway.json`, `backend/server.py` SPA serving, `seed.py`, `craco.config.js`, `api.js`.
- Features: Replit wizard plus single-service deploy. Tests: wizard, attribution and tire-size unit tests (count not rerun). Migrations: none. Seed: small edit.
- Ownership: Checkpoint 2 (wrong version) and Checkpoint 13 infrastructure (early).
- Action: **Archive.** Replace the wizard through 8.3.

### 8.11 `fix-railway-build`
- Latest: `a86e9e6` "Drop private emergent/litellm packages that fail to install on Railway". PR #1, **Merged (squash)** `e940950`.
- Files: `backend/requirements.txt` (2 lines). Action: **Archive.**

### 8.12 `checkpoint-2-tire-match-wizard`
- Latest: `ed98df1` "Configure Replit environment settings". 3 ahead of CP1.
- Status: **Duplicate / superseded**. Its wizard lib is byte-identical to `main`'s.
- Files: `.replit`, `replit.md`, `scripts/start-preview.sh`, migration `0003_checkpoint1_seed_state_correction.py`, `seed.py`, wizard, wizard tests, `attribution.js` and test, docs.
- Features: unverified Steps 1-2. Tests: claims 33 frontend and 36 backend; I did not run. Migration: competing `0003`. Seed: forces `public_listing_enabled=False` default (differs from `main`).
- Ownership: Checkpoint 2. Overlap: same wizard as `main`; conflicting `0003`.
- Action: **Archive.** Discard the `0003` migration; it patches a seed-order problem the main seed does not have.

### 8.13 `docs/next-agent-handoff-foot-tires-synergy`
- Latest: `f0c8285` "docs: publish next-agent handoff for Foot/Tires4Today synergy". 2 ahead, 5 behind.
- Status: **Unmerged, stale handoff.**
- Files: `FOOT_TIRES_SYNERGY_HANDOFF.md` (280 lines), `AGENT_PROGRESS.md`, `.replit`. Docs only.
- Content: states that the analysis of the separate Foot repo was not saved, and tells the next agent to verify the analytics removal. Its repository-state claims are now out of date.
- Ownership: none (a Foot-related side workstream, outside Checkpoints 0-14).
- Action: **Preserve** for reference; do not merge; do not act on it without Sam. Its analytics task is covered by 8.3.

### 8.14 Backup branches (all 2026-11-24, none merged, all stale)

| Branch | Latest commit | Content | Duplicate of | Action |
|---|---|---|---|---|
| `backup/roadmap-20261124-110719` | `406893a` "docs: add canonical build roadmap and agent change log" | `ROADMAP.md` (832 lines) plus an earlier Checkpoint 2 snapshot (`seed.py` +149 lines, `test_checkpoint2_seed.py`, `TireMatchPage.test.jsx`) | `ROADMAP.md` is also in 8.3 | **Preserve.** Only `ROADMAP.md` is wanted on `main` (take from 8.3, which also has the change log) |
| `backup/checkpoint2-fixes-verified-20261124-170722` | `2c3eeb8` "docs: record backup branch after required Checkpoint 2 fixes" (23 ahead) | State after both required fixes | Ancestor of 8.3 | **Preserve** (tagged restore point); delete nothing |
| `backup/checkpoint2-verified-20261124-163933` | `495b4b5` "docs: record session backup branch in AGENT_PROGRESS.md" (17 ahead) | CP2 before the two fixes | Ancestor of 8.3 | **Archive** |
| `backup/checkpoint2-db-init-stalled-20261124-150752` | `d8daf86` "Update project documentation, seeding logic, and testing infrastructure" | Replit wizard plus restricted seed (3 ahead of CP1) | Ancestor of the roadmap backup | **Archive** |
| `backup/checkpoint2-stalled-20261124-034534` | `9faafb7` "Implement tire matching logic and update project configuration" | First Replit wizard, `.test.jsx` | Ancestor of next two | **Discard** after archive tag |
| `backup/checkpoint2-continuation-stalled-20261124-043142` | `2b9bc3d` "Update checkpoint documentation and project plan" | Same plus docs | Duplicate of above | **Discard** after archive tag |
| `backup/checkpoint2-preview-api-wiring-20261124` | `a452afd` "Configure project environment and update API integration settings" | Same plus API wiring and craco proxy | Duplicate | **Discard** after archive tag |
| `backup/agent-work-stalled-20261124-063718` and `backup/checkpoint2-db-seed-stalled-20261124-054323` | both `bb8e543` "Update configuration, documentation, and database migration script" | Early wizard, screenshots, competing `0003_seeded_review_city_defaults` | Duplicate of each other | **Discard** one; **archive** the other; never run its `0003` |
| `backup/replit-stalled-work` | `0d0f54a` "docs: add handoff to prevent duplicate agent work" | `AGENT_HANDOFF.md`, `.replit` | n/a | **Archive** |

All carry no unique tests beyond what 8.3 already includes.
"Archive" means: tag the head as `archive/<name>` first, then delete the branch only if Sam agrees. I did not delete anything.

---

## 9. Highest verified checkpoint and next build

- **Highest completed and verified checkpoint: Checkpoint 1.**
- **Checkpoint 2:** built, verified in a real browser, and approved with follow-ups, but unmerged, and the follow-ups are not on `main`. It is complete on a branch only.
- **Checkpoint 3:** partially built; unapproved; blocked on Wheel-Size.
- **Next checkpoint to build:** Checkpoint 2 re-baseline onto `main` (it is rework and reconciliation, not new scope), then finish Checkpoint 3. After Sam approves each, build **Checkpoint 4** (priority, budget, urgency), which is the first checkpoint whose scope is entirely unbuilt.

---

## 10. Recommended disposition

| Item | Action |
|---|---|
| `main` | Keep as is; do not deploy; repair by PRs |
| `checkpoint-1-city-landing`, tag | Preserve |
| `checkpoint-2-wizard-steps-1-2-continuation` | Cherry-pick the approved CP2 into a new branch off `main`; keep the branch as the evidence record |
| `checkpoint-3-vehicle-tire-size` | Split: take vehicle fields and tests; discard the rest |
| `checkpoint-3-vehicle-tire-size-main`, `csv-offers-results`, `embed-tire-size`, `working-app`, `fix-railway-build` | Archive (already in `main`) |
| `checkpoint-offers-hardening` | Preserve now; later split into a CP5 PR and a CP6 PR on a rebased branch; hold `selectedOffer` for CP7 |
| `hamilton-demo-offers` / PR #4 | Discard the code; preserve the shop list; close the PR after Sam agrees |
| `checkpoint-2-tire-match-wizard` | Archive; discard its `0003` |
| `docs/next-agent-handoff-foot-tires-synergy` | Preserve, do not merge |
| Backup branches | Preserve `…fixes-verified` and `…roadmap`; archive the rest per 8.14 |
| `ROADMAP.md` | Bring onto `main` first (docs only) |

### Checkpoint ownership of the existing work

| Checkpoint | Work that belongs there (existing) |
|---|---|
| 2 | Verified wizard Steps 1-2, analytics removal, strict precedence, no-writes test, seed and test split documentation |
| 3 | Manual entry (on `main`), vehicle fields and tire type / condition (`checkpoint-3-vehicle-tire-size`), TireShopper decision, Wheel-Size (blocked) |
| 4 | Nothing exists |
| 5 | CSV pipeline and admin API (on `main`), unique index migration, admin page, import report (hardening branch); still missing shop CRUD, ABC Auto, offer edit / expire, admin sign-in |
| 6 | `public_offers_query`, cards, no-match state (on `main`); shop-first ordering and exact-size rule (hardening branch); still missing tire-type, budget, urgency, service-area matching |
| 7 | `selectedOffer` stored in the browser (hardening); Register Interest form; tables already in schema |
| 8-10 | Schema only |
| 11 | None; `AdminOffersPage` is a seed for it |
| 12 | Hamilton shop list (salvage) |
| 13 | Dockerfile and `railway.json` (built early, not authorized); no deployment authorized |
| 14 | None |

---

## 11. What must be fixed before the next checkpoint begins

Blocking (must be done and approved first):
1. Land `ROADMAP.md` on `main` so every agent sees the rules.
2. Remove the PostHog snippet, session recorder and `emergent-main.js` from `frontend/public/index.html`; add the guard test. (Required Checkpoint 2 fix 1.)
3. Implement strict city precedence in `tireMatchWizard.js` and `TireMatchPage.jsx`; remove the `selectedCitySlug` fallback; add the tests. (Required fix 2.)
4. Decide the repair description (required per brief, or optional with Sam's approval).
5. Sam decides whether the TireShopper embed substitutes for Wheel-Size, and records it in the change log. Until then Checkpoint 3 cannot pass.
6. Restore the vehicle fields (make, model, year, optional trim, tire type, condition) in Step 3.
7. Decide the CityHero copy: restore the approved sentence or record approval for the new one.
8. Close or retire PR #4 so the `/api/public/offers` route and brand-tier vocabulary have one definition.
9. Reconcile documentation (`CHECKPOINTS.md`, `README.md`, `plan.md`, `AGENT_PROGRESS.md`, `memory/PRD.md`) with the real state and Sam's recorded approvals.
10. Keep one Alembic head: only `0003_active_offer_unique_index` (when its PR lands) should exist; do not import the other two.

Should fix before Checkpoint 5/6 resume:
- Admin sign-in design and shop create / edit / pause.
- ABC Auto and four offers as `is_demo`, matching the roadmap table.
- Trim `requirements.txt` to what the app imports.

Not authorized and not to be done: any deploy, any production data, tags for Checkpoint 2 or 3, any Railway change.

---

## 12. Railway URL inspection (`https://asb1.up.railway.app`, read-only GETs only)

| Request | Result |
|---|---|
| `/` , `/hamilton`, `/toronto`, `/ottawa`, `/tire-match`, `/admin/offers`, `/internal/architecture`, `/openapi.json` | HTTP 200, the same HTML shell titled "Bitunix Trade Closer"; meta description "built on Replit"; `robots: index, follow` |
| `/api/health`, `/api/public/config`, `/api/public/locations`, `/api/public/locations/hamilton`, `/api/public/offers…`, `/api/system/architecture`, `/api/admin/offers`, `/api/docs` | HTTP 404 from Express ("Cannot GET …") |
| Headers | `x-powered-by: Express`, `server: railway-hikari`, `access-control-allow-origin: *`; assets `/assets/index-*.js` mentions "bitunix", not "tires4today" |

Conclusions: this URL is a different application, not a Tires4Today deployment, and it is indexable. It does not expose `/api/health`, so there is no migration state to read. The audit project "Tires4Today Build Audit" in Railway has no services, so the URL belongs to something outside it. I changed nothing. Treat Tires4Today as having no verified deployment.

---

## 13. Limits of this audit

- I could not read GitHub PR review comments, CI status or issues, only PR metadata. Approval statements come from repository documents, not from conversation logs.
- I did not run the Checkpoint 2 and 3 browser suites, the production build, or the older branches' test suites. Their numbers are quoted from their own reports and flagged as such.
- I did not check the Wheel-Size or TireShopper vendor terms beyond what the repository records.
- Branch "stale" judgments use commit content, not age; all branches are less than two weeks old.
