Updated: 2026-12-29 00:26 UTC (AG-0264 - **full-repository gap audit and wiring integrity patch over `main` `c7a64f6`, delivered as `ag0264-audit-and-wiring-fixes.patch` with zero DB migration (`0026` unchanged).** Fixes 12 verified coding/wiring gaps across dispatch/relay, demo hygiene, audience/SEO parity, revenue discrepancy flagging, post-visit check-in scheduling, and honest founding-partner/blind copy (`routing.py`, `relay.py`, `desk.py`, `emails.py`, `nudges.py`, `metrics.py`, `shop_history.py`, `leads.py`, `quotes.py`, `visits.py`, `audience.py`, `seo.py`, `email_settings.py`, `admin_api.py`, `agent_ops.py`, `checkin.py`, `intake.py`, `ShopPage.jsx`, `ForShopsPage.jsx`, `AdminDeskPage.jsx`, `AdminAccountsPage.jsx`, `.github/workflows/post-visit-checkins.yml`, and `backend/tests/test_ag0264_wiring_and_integrity.py`). Local `py_compile`, `esbuild --loader=jsx`, `yaml.safe_load`, `scripts/agent_log_check.py`, `git diff --check`, and clean-tree `git apply --check` pass; pytest and Jest run in CI on the PR. **Next: apply patch on a branch off `main` `c7a64f6`, open PR for CI (`backend`, `frontend`, `log`), archive `WORKSPACE_STATE.md`'s stacked `Updated:` lines, and take Slice 2 (`0027`) + remaining commercial/P0 items to Sam.**)

Updated: 2026-12-29 00:05 UTC (AG-0263 - **the roadmap records what PR #117 and #118 changed, so the closed FSA label leak is not re-opened as an open decision.** PR [#119](https://github.com/sbnem68/tires/pull/119) adds a `ROADMAP.md` section 8 entry naming both merges, the four review repairs, the counts at `fa2f47a`, and the instruction not to re-open leak 3. Documentation only: no application, seed, test or migration file touched, hosted schema still `0026`. **Next: archive this file's stacked `Updated:` lines, then take Slice 2's three product choices and the four remaining commercial decisions to Sam.**)

Updated: 2026-12-28 23:55 UTC (AG-0262 - **the multi-shop demo path is guarded on its own, and both label pills are tested.** PR [#118](https://github.com/sbnem68/tires/pull/118) over `main` `405f87c` moves a state setter out of another setter's updater in the results page, gives `seed_multi_shop_demo()` a production refusal that a test now protects, and covers a no-postal-code shop still getting neutral partner letters, plus the "Different area" and "Lower price" pills. Green on run `52412174661`: backend **781 passed, 14 deselected**, frontend **451 across 45 suites**. No migration, no deploy, hosted schema still `0026`. **Next: refresh the private mirror, archive this file's stacked `Updated:` lines, and take Slice 2's three product choices to Sam.**)

Updated: 2026-12-28 23:35 UTC (AG-0261 - **a driver sees every price posted for their size, and two partners in one FSA no longer look identical.** PR [#117](https://github.com/sbnem68/tires/pull/117) lifts the two-backup cut on the results page, orders backups so another area or another shop comes before a duplicate area, and gives distinct shops sharing a blind label a neutral slot letter in price order, closing item 3 of `docs/SHOP_VALUE_MAP.md` section 4; four commercial decisions remain for Sam. Green on run `52409359625` over `main` `34b1ef5`: backend **779 passed, 14 deselected**, frontend **450 across 45 suites**. No migration, no deploy, hosted schema still `0026`. **Next: refresh the private mirror, then archive this file's stacked `Updated:` lines into the indexed-part pattern.**)

Updated: 2026-12-28 23:15 UTC (AG-0260 - **`main` is protected and mirrored.** Protection requires the `backend`, `frontend` and `log` checks and a branch level with `main`, and refuses force pushes and deletion for every account including admins, so the route to `main` is now a pull request and a direct push is rejected by design. `sbnem68/tires-backup` is a private mirror verified at `1be42d9` with all 101 branch heads and both annotated tags matching; `refs/pull/*` cannot be mirrored. `main` is `1be42d9` plus this documentation commit, the hosted app and `0026` schema are untouched, and the repository stays public, which is Sam's call rather than a protection setting. **Next: refresh the mirror from a full `git clone --mirror` after the next large slice, and archive this file's 128 stacked `Updated:` lines the way `agent_log/` archives entries.**)

Updated: 2026-12-28 23:05 UTC (AG-0259 - **the agent log is split and merged, `main` is at `0f90a40`, and the hosted app is untouched by it.** PR [#114](https://github.com/sbnem68/tires/pull/114) squash-merged the split after run `52402884719` came back green on all three jobs. `AGENT_LOG.md` is now the live end at 441 lines - rules, one current snapshot line, claims board, template and the newest 18 entries - and entries AG-0001 to AG-0239 are archived verbatim in `agent_log/AGENT_LOG_PART_01.md` to `_09.md`, each opening with a table of what it covers; the 149 stacked Status Snapshot lines moved to `agent_log/STATUS_SNAPSHOT_HISTORY.md`. `scripts/agent_log_check.py` validates the parts in order then the live file as one corpus and enforces three limits - parts numbered 1..N with no gap, a part under 1,100 lines, the live file under 600 - and reports 258 entries, newest AG-0258, no warnings. Why it mattered: at 1.21 MB the log was above the 1 MB GitHub Contents API read limit, so a Gemini session could not edit it at all, and no agent read past the snapshot and the last three entries. Every log file is now 82-247 KB. No application code, no migration, no deploy, so the hosted app, the `0026` schema and every email setting are as AG-0256 left them. **Next: this file has the same defect the log had - 127 stacked `Updated:` lines and a `## Current baseline` of `Current state (date, AG-xxxx)` lines, 207 KB that no agent reads whole - so the next documentation slice archives those the way `agent_log/` archives entries.**)

Updated: 2026-12-28 20:45 UTC (AG-0256 - **PR 3 is merged to `main` as `62efa14`, and the hosted app is live and healthy on `0026`.** Sam said "Merge PR 112 now that CI is green", so PR [#112](https://github.com/sbnem68/tires/pull/112) was squash-merged after run `52377830460` came back green on all three jobs (776 backend passed and 14 deselected in 53.58s, 447 frontend passed, log gate clean). The slice carries no DB migration, so the deploy's `alembic upgrade head` had nothing to apply and `migration_revision` stayed `0026`. `/api/health` reports `status: ok`, `database: connected`, `migration_revision: "0026"`, `email: {transport: "smtp", configured: true, delivers: false}`, and the homepage returns 200. The query-preserving `.com -> .ca` 301 is shipped but inert: `https://tires4today.ca/q/abc` answers 200 with no `Location` header until `CANONICAL_PUBLIC_APP_URL=https://tires4today.ca` is set on Railway. **Next: nothing is pending in code. The two open threads are that env var, which is Sam's call, and a real send to turn `delivers` true.**)

Updated: 2026-12-28 20:30 UTC (AG-0255 - **PR 3 (`fix/pr3-driver-conversion-and-desk-hygiene`, applied straight onto `main` `ab4921e` because PR 1 and PR 2 are already merged; no DB migration): honest unconfirmed-match conversion copy plus demand-triggered stale-tap nudges, 1-click tire size save, email-first contact default, query-preserving `.com -> .ca` 301 redirect and origin-mismatch switcher, doubled-full-stop fix, environment-aware demo toggles, and `POST /api/admin/leads/{lead_id}/close`.** `offers.unconfirmed_offers_count()` and `GET /api/public/offers` return `unconfirmed_match_count` without leaking shop names or stale prices, so `OffersResults.jsx` replaces the false "No exact match" dead-end with honest price-confirmation copy; `leads.notify()` triggers deduped weekly stale-tap nudges for matching opted-in shops, and `routing._candidate()` with `LeadAvailabilityPanel.jsx` badges stale offers with a one-click confirm. `VehicleTireStep.jsx` stops `onBlur` layout shift from swallowing the save click and advances in one click on clean sizes; `contact.js` defaults a blank contact state to "email"; `server.py` adds a `CANONICAL_PUBLIC_APP_URL` 301 preserving full path and query string (`?token=`, `/q/{token}`, UTMs) while skipping `/api/*`; `QuotePage.jsx` fixes the doubled full stop; `relay.py`, `pipeline.py`, `desk.py`, `admin_api.py`, `AdminDeskPage.jsx` and `AdminLeadsPage.jsx` add environment-aware `include_demo` defaults (`True` in staging, `False` in production) with visible toggles. Shipped state: PR 1 and PR 2 are on `main` at `f958744` with the hosted schema on `0026`, and `/api/health` reports `email: {configured: true, delivers: false}` until a real send succeeds. **Next: read CI on PR 3; setting `CANONICAL_PUBLIC_APP_URL=https://tires4today.ca` on Railway is what activates the `.com -> .ca` redirect, and that is Sam's call.**)

Updated: 2026-12-28 20:14 UTC (AG-0254 - **PR 1 and PR 2 are merged to `main` as `f958744`, and the hosted schema is on `0026`.** PR #110 was merged into the PR 1 branch (`7931c68`) and the combined branch passed CI before PR #109 was squash-merged, so the stack landed without rewriting a published branch; the cost is one `main` commit for both slices, with the detail in AG-0252 and AG-0253. The deploy was watched to completion: `/api/health` reports `migration_revision: "0026"`, `database: "connected"`, and `email: {transport: "smtp", configured: true, delivers: false}` - delivery reads false by design until a real send succeeds on the current mailbox, so configure Resend or Postmark with a verified From domain and use Send a test on `/admin/settings`. **Next: PR 3 is unauthored; nothing else is pending.**)
Updated: 2026-12-28 19:25 UTC (AG-0253 - **PR 2 (`fix/pr2-shop-access-visits-and-clarity`, stacked on PR 1): unconditional demo-shop `/access` guard with logged skip visibility, staging non-demo test-shop helper, on-page zero-PII upcoming visits for shops, and shop counter clarity.** `access.py` now recognizes PR 1's HTTPS transports (`resend`/`postmark`) alongside `smtp` via `notifications.REAL_TRANSPORTS`, keeps `Shop.is_demo.is_(False)` unconditional across every environment (no `APP_ENV` branch in auth logic), and writes a `status="skipped"` row to `email_messages` when a demo shop's email hits `/access` so the silent black hole closes without enumerating addresses. `scenario_open_city.py` sets `onboarding_step = 5`, stamps fresh `confirmed_at`/`price_week_start` (`confirmed_via="admin"`) on staging boot, raises `offer_slot_limit` to cover seeded offers (always even >= 4, eliminating `"10 of 4 prices used"`), and adds staging-only `ensure_test_shop()` (`--test-shop-email` / `STAGING_TEST_SHOP_EMAIL`, strictly refused in production) so staging can walk the exact production `/access` path with a real test inbox. `intake.shop_view()` now returns `shop.needs_setup` (False when an active shop has address, capacity > 0, and >=1 offer) and zero-PII `upcoming_visits` (Arrival Code, appointment time, vehicle, tire set, all-in price — never driver contact details or quote tokens), rendered prominently in `ShopPage.jsx` alongside honest over-cap capacity copy. No database migration in PR 2. Local `py_compile`, `esbuild`, and stacked `git apply --check` clean; pytest/Jest run in CI. **Next: PR 3 (driver conversion unconfirmed-match copy + stale-tap trigger, env-aware demo toggle + lead close, query-preserving `.com -> .ca` 301 redirect, and UX polish).**)

Updated: 2026-12-28 19:10 UTC (AG-0252 - **PR 1 (`fix/pr1-mail-transport-log-quote-booking`, held unmerged for Sam's review): HTTPS transactional email transports (`resend`/`postmark`), verified delivery signal, complete `email_messages` log for driver/shop/desk emails, copyable quote link with `quote_link_copied` audit event, and booking state-machine/latency/failure-visibility fixes.** Migration `0026_email_transport_and_driver_log.py` widens `email_messages.audience` to `('shop', 'admin', 'driver')`, adds nullable `lead_id` FK/index, and allows `resend`/`postmark` on `email_settings.transport`; RLS remains enabled on all tables. `can_deliver()` / `delivers` across `/api/health`, `/api/admin/settings/email`, `/api/admin/emails`, and `agent_ops._email_health` now require a verified real send on the current mailbox configuration rather than saved credentials alone, and port 465 uses `smtplib.SMTP_SSL`. `quotes.state()` returns `link`, `last_quote_delivery`, and `release_delivery`; `POST /api/admin/quotes/{quote_id}/copied` logs `quote_link_copied` without storing raw tokens; `LeadQuotePanel` fixes `Ready to book` vs `Booking blocked`, reloads on 409/error, always exposes Copy quote link (highlighted on mail failure), and displays explicit per-recipient release delivery outcomes. Local checks: `python3 -m py_compile` clean across all 18 backend files, `esbuild` clean across all edited JS/JSX files; full pytest + Jest + log gate run in CI on the PR. Note: `AGENT_LOG.md` is 1.21 MB (>1 MB GitHub Contents API read limit) so it was not modified remotely to avoid truncation; the verbatim `AG-0252` entry is included in the PR body. **Next: review CI on PR 1 and await Sam's approval before merging/running migration 0026 on the hosted DB, then open PR 2 and PR 3.**)

Updated: 2026-12-28 18:25 UTC (AG-0251 - **every log is reconciled with what `main` carries, the stale claim board is empty, and `docs/SHOP_VALUE_MAP.md` now states the shop economics, the relay's deliberate exceptions, where the shop journey can be improved and which five leaks are recorded rather than fixed.** `main` is `dcce3e1`: PR #107 (`b6b7d3c`, vehicle capture and CASL audience, 21 files +2,432/-40) and PR #108 (`dcce3e1`, the double-blind relay, 36 files +1,922/-312) are both merged, and the log had no entry for either until AG-0247 to AG-0250 were written from the branches, the checks and the review record. `main` therefore carries migrations `0024_vehicle_casl_segments` and `0025_post_visit_checkin`; both deploys ran `alembic upgrade head` as part of the merge, so the hosted schema moved with them. Re-measured here with CI's exact 14 deselections: backend **758 passed** against PostgreSQL 18 at `0025`, frontend **45 suites / 435 tests**. The open commercial decisions are the free `source=shop_link` path, shop photos that can show signage, two shops sharing an FSA label, Rack Drop locking only its first match, and the `console` mail transport. **Next: read `docs/SHOP_VALUE_MAP.md` section 3 before any shop-facing change, and take section 4's decisions to Sam.**)

Updated: 2026-12-28 13:34 UTC (AG-0246 - **PR #105 is merged on Sam's instruction, the deploy ran migration 0023 on the hosted database, and the host reports revision 0023.** Merged as `39dece2` with the branch deleted. Before the merge `/api/health` read `migration_revision: "0022"`; after two 502s during the switchover it reads `status: "ok"`, `database: "connected"`, `migration_revision: "0023"`. The image's start command is `alembic upgrade head && python seed.py && ... uvicorn server:app`, so the migration ran as part of the deploy - no database credential was used here and none was needed. `/`, `/hamilton`, `/for-shops`, `/robots.txt` and `/sitemap.xml` all answer 200; `robots.txt` disallows everything and the sitemap is empty, correct while `site_indexing_enabled` is false in staging, so the new SEO routes resolve and the indexing gate holds. CI was green before the merge at backend 747 passed and 14 deselected, frontend 45 suites / 434 tests. Shops still holding the exact old 4500/2250 fee defaults were moved to 3500/2000 by the migration, which is its intended effect; shops with any other stored rate were untouched, no `founding_partner` flag was set and indexing was not enabled. **Next: no action outstanding from this instruction; open decisions are which shops become founding partners and whether to enable site indexing.** Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-28 13:20 UTC (AG-0245 - **CI is green on the applied shop UX/pricing/growth patch.** Backend 747 passed and 14 deselected, frontend 45 suites / 434 tests, log gate passed, all three jobs success on `072e6b5`. That run is the first time the patch's money rule met a real database: the four founding-fee tests pass - a founding partner's first two completed installs cost $0 and the third costs its own rate, a shop outside the offer pays from its first, a demo install never spends a free one, and the count is per shop - and the suite ran against a schema carrying migration 0023, so the migration applied cleanly and `models.py` matches it. The amended `test_checkpoint0` fee assertion and AG-0244's `go_live` repair both hold. Pull request #105 is open, mergeable and deliberately unmerged: merging deploys `main` and would run migration 0023 against the hosted database, moving fee defaults on live rows, which is Sam's call. The remaining questions are commercial - which shops become founding partners, and whether the fee-default move is wanted on rows still holding 4500/2250. **Next: Sam reviews and decides whether to merge #105.** Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-28 13:17 UTC (AG-0244 - **CI ran the applied shop UX/pricing/growth patch and found two of its own backend tests opening a city without the launch approval the schema requires; both are fixed.** On `5439db5` the frontend and log jobs passed and the backend job reported 2 failed, 745 passed, 14 deselected - `test_public_city_offers_wall_and_admin_channel_kit` and `test_public_shop_showcase_and_dynamic_seo_routes_respect_privacy_and_indexing_gates`, both IntegrityError with `new row for relation "cities" violates check constraint "ck_cities_live_requires_approval"`, because the tests set `launch_status = "live"` and left the approval and launch columns NULL. A `go_live(session, city)` helper now records the approval label, approval time and launch time, following `test_checkpoint7_interest.py`, and both tests call it with their assertions unchanged. The same run proved the rest of the patch against a real Postgres: every other backend test passed, including the four founding-fee tests and the amended `test_checkpoint0` fee assertion, and the schema carried migration 0023 - the `founding_partner` column would have failed it otherwise. Frontend and log stayed green. **Next: read CI on the fix and report; the merge and the migration on the hosted database stay Sam's decision.** Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-28 13:20 UTC (AG-0243 - **the revised shop UX/pricing/growth patch is applied on `feat/shop-ux-pricing-growth` and awaits Sam's review, not deployed.** Sam said to apply it if it serves the project's goals; the 39 files of `tires4today-shop-ux-pricing-growth-v2.patch` are in the tree on a branch off `main` `53c197f`. It adds public per-shop pages and city and size pages built only from verified fresh offers with no address, phone, email or token exposed, puts the shop's own screens on the $35 set and $20 pair the copy already quotes, implements the founding offer in billing (`Shop.founding_partner`, `visits.founding_free_installs_left`, a per-install `founding_free_install` marker, four new route-level tests) with migration `0023_founding_offer_terms.py` carrying the fee defaults and both boolean columns, and fixes `useCarry` so an ask CTA whose target has its own query string no longer breaks React Router on a live city page. Frontend 45 suites / 434 tests all passing and `yarn build` green, measured in the identical patched tree; backend not run here (no Postgres), so the new backend tests, the amended `test_checkpoint0` assertion and the migration reach a database for the first time in CI. Applying rather than merging is deliberate: Railway deploys `main` and this migration would run on the hosted database, which is Sam's call. **Next: read CI on the pull request, fix anything red, leave the merge to Sam.** Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-28 12:53 UTC (AG-0242 - **the shop UX/pricing patch is revised: its three broken tests are green, the founding fee is billed rather than only promised, and migration 0023 is drafted.** The deliverable is `tires4today-shop-ux-pricing-growth-v2.patch`, 39 files against `main` `b63a1d6`, applying cleanly to a fresh worktree and never applied to `main`. `useCarry` now splits a link target on its own `?` as well as `#` and merges those parameters over the page's query string, which is what was breaking `CityOfferWall`'s ask CTA on every live city page; targets without a query behave as before. The `PublicShopPage` copy assertion was corrected to the copy, `test_checkpoint0.py:228` to the 3500/2000 default, and a third failure the crash had hidden - the new size-page case in `CityPage.test.jsx` re-rendering a `MemoryRouter` that reads `initialEntries` only at mount, then inheriting a cached site address - was fixed in the test harness, not the product. The founding promise is now billing: `Shop.founding_partner` off by default, `visits.founding_free_installs_left` counting only waivers actually granted, each one recorded as `installs.founding_free_install` so the second install is free and the third charged, with demo and already-$0 installs never spending one, and `admin_api` exposing and accepting the flag. Migration `0023_founding_offer_terms.py` moves both fee defaults to 3500/2000, moves only rows still on the exact old 4500/2250, adds both boolean columns, and does not rewrite fee rows on downgrade. Frontend 45 suites / 434 tests all passing and `yarn build` green; backend not run here (no Postgres), so the four new founding-fee tests and the amended assertion are for CI, and the migration has not been run against a database. **Next: Sam reviews the revised patch and applies it on a branch when satisfied.** Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-28 12:50 UTC (AG-0241 - **Sam's shop UX/pricing/growth patch is reviewed and is not sound as it stands, and it is not applied to this repository.** 34 files, 3,365 insertions and 545 deletions, `git apply --check` clean on `main` `b63a1d6`. Run against CI's own `yarn --frozen-lockfile`, the patched tree gives **45 suites / 434 tests with 2 failing**, both in the patch's new code: `CityOfferWall` passes `carry("/tire-match?city=...")` and `useCarry` only splits on `#`, so React Router throws and every live city page with offers breaks on its own ask CTA; and `PublicShopPage`'s copy and its test disagree on a capital S. `backend/tests/test_checkpoint0.py:228` would also go red because it asserts the 4500/2250 fee default the patch changes to 3500/2000 - static reading only, since this sandbox has no Postgres. Two larger findings: the patch promises "first 2 completed installs at $0 fee for founding partner shops" in the welcome email, the shop terms payload, `ShopStartPage` and `ForShopsPage`, and nothing implements it (`visits.py` charges the fee on every completed install); and there is no alembic revision for the fee-default change, so schema and migration head disagree and existing rows keep 4500/2250 while the terms page now calls $35/$20 standard. Verified sound: the columns, routes and imports the new code assumes, `tire_type` values, the new shop photo route, SEO route ordering ahead of the SPA catch-all, privacy on the new public shop and JSON-LD surfaces, old `source=shop_link` links, and the wizard's step-6 hydration keeping consent. **Next: the revised patch - carry/CTA crash, the two tests, the founding-fee rule and the migration - delivered as a file, not applied.** Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-27 21:55 UTC (AG-0240 - **the deployed app has repaired its own public address, so links are no longer built from the dead host.** PR #101 squash-merged as `cac2c2c` with CI green: backend 739 passed and 14 deselected (701 + AG-0236's 16 + AG-0239's 22, so both earlier increases carry forward), frontend 44 suites / 429 tests, build compiles, log gate green. On the host, `/api/health` reads `status: "ok"`, `database: "connected"`, `migration_revision: "0022"`, and `/api/public/config` now reports `site_url: "https://tires4today.ca"` from both `tires4today.ca` and `tires4today.com` - it read `https://t4.up.railway.app` on both before the deploy. No owner session wrote anything. That the saved value itself was corrected rather than only the in-memory answer is shown by `.com` traffic: a verdict holds minutes and follows the most recently served host, so both domains would have followed the traffic to `.com` had the saved value still been the dead host. The bundle is still `main.67b1aa8a.js` because no frontend file changed, so the deploy is confirmed by behaviour. **Next: generate a fresh shop link and open it; it should begin `https://tires4today.ca/shop/`.** A link copied before this deploy still carries the old host. Unchanged: email `transport: "console"` with `delivers: false`, the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-27 22:00 UTC (AG-0239 - **the stored public app address repairs itself, so a newly issued link stops being built from a dead host.** Sam sent a screenshot of `/admin/shops` where a shop link still read `https://t4.up.railway.app/shop/?tfr=...`, saying a new link gives the same result. Measured rather than inferred: `/api/public/config` reports `site_url: "https://t4.up.railway.app"` from both `tires4today.ca` and `tires4today.com`, and that host's `/api/health` answers 404 - so the stored `public_app_url` is still the dead host and the token was new, not the host. `backend/public_address.py` now sits behind `notifications.public_app_url()`, which every link reads: it measures the stored address, and when that provably does not serve this app while an address the product has just served a page on provably does, it saves the proven one through `email_settings.update(..., actor="public address repair")`. A value that answers is never touched, a failure with no proven successor is left alone, and a measurement only speaks about the value it was taken against. `effective()` stays a non-probing read so nothing slows a driver's confirmation; probing and writing live on a startup thread enabled only by `ENV PUBLIC_APP_URL_REPAIR=on` in the image. **22 new backend tests; the backend suite was not run here (no Postgres, no `DATABASE_URL`) and is pushed for CI.** Still open: the links generated today stay on the dead host until this deploys, and deployment is merging to `main`, which is Sam's call. Unchanged: the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-27 21:45 UTC (AG-0238 - **fixing the address that breaks every link is now one click, on the screen that shows it is broken.** Sam asked for all the current links to be fixed, demo and otherwise. The audit that answers it: every outbound URL - a shop's private page, the shop reply links, a driver's quote, the dashboard link, the shop-application alert, the daily digest and the desk sign-in link - is built from one value, `notifications.public_app_url()`, across `access.py`, `intake.py`, `notifications.py`, `emails.py` and `shop_reply.py`, and demo shops are not special because `is_demo` changes visibility rather than how a link is composed. So one saved value repairs all of them, and that write needs an owner session this agent does not hold. What changed: the field's placeholder no longer names the dead Railway host, and when the configured address does not answer the panel offers `Use <this page's address>` - the address the operator is definitely reading the page on - which fills the field without saving, and a save now re-checks so the block turns green immediately. Frontend 44 suites / 429 tests, build at `main.67b1aa8a.js`. **The one open action is Sam's: press that button, press Save, then take a fresh shop link, since a token rotated after the screenshot would still answer "not valid" on a correct host.** Unchanged: the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-27 21:30 UTC (AG-0237 - **the AG-0236 deploy is live and has already named the wrong address out loud.** Merged as `9820e50`; the host 502ed twice, then served bundle `main.0c46904e.js`, the file the local build produced, and the new check route answers 401 without a token. `/api/public/config` now reports `site_url: "https://t4.up.railway.app"` from both `tires4today.ca` and `tires4today.com`, and that address's own health route answers 404 - so the stale setting is now measurable without an admin session, where AG-0235 could only infer it from a screenshot. **The one open thing, and it needs Sam: nobody has saved a correct Public app URL, so every emailed link still points at nothing and pages currently name that dead host as their canonical.** Nothing is indexed today, so the canonical costs nothing yet, and it corrects itself on save with no deploy. Unchanged: the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows.)

Updated: 2026-12-27 21:05 UTC (AG-0236 - **the address every email link is built from is now one stored value that reports when it has stopped answering, and pages name it as their canonical.** The shop link Sam could not open was built as `https://t4.up.railway.app/shop/...`, a host that answers Railway's `Application not found`; that base is one setting, `public_app_url`, and it also builds the shop welcome, the shop reply link, quote pages, the dashboard link and the daily digest, so one stale string had broken every link the product sends. Both `tires4today.com` and `tires4today.ca` were measured serving the same database with no redirect, so the guard asks the configured address's own health route rather than comparing hosts: `GET /api/admin/settings/links/check` says in one sentence whether it answered as this app, cached ten minutes with a Check now button in the email settings panel. The same value is published as `site_url` and the canonical tag uses it, so the two domains consolidate instead of each vouching for itself. Backend 16 new tests, frontend 44 suites / 426 tests, build compiles. **What remains: nobody has saved the correct address yet, so every emailed link still points at the dead host until Sam edits Public app URL in `/admin/settings` and presses Check now.** Also unchanged: the city H1 and title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, the small footer links, and the 47 stale Active Claims rows. On branch `feat/links-that-cannot-go-quiet`.)

Updated: 2026-12-27 20:24 UTC (AG-0235 - **The admin overhaul is merged and live; `main` is `af10550` and the hosted database is at migration `0022`.** Sam said to complete the merge and push, so PR #96 was squash-merged and Railway deployed it: the host answered 502 twice while the container restarted, then `/api/health` read `status: "ok"`, `database: "connected"` and `migration_revision: "0022"`. Verified live: `/for-shops` returns 200, the index serves `main.c5335974.js` - the same bundle the local build produced - an empty `POST /api/public/shop-apply` returns 422 naming its three missing fields, and `/api/admin/shops` and `/api/admin/agent/briefing` still return 401 without a token. Two things for whoever comes next: the host reports email `transport: "console"` with `delivers: false`, so a shop applying today gets no confirmation email and the desk no alert - the message is held in `email_messages` - and no page has been walked in a browser, so the four changed surfaces are verified as HTTP responses and a compiled bundle, not as screens. Still open for Sam: that mailbox, the city H1 and title dropping "Winter" at peak season, homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, and the pre-existing small footer links. Next action: a browser walk of `/for-shops`, `/admin/desk`, `/admin/prospects` and `/admin/shops` on the live host.)

Updated: 2026-12-27 20:03 UTC (AG-0234 - **CI ran the backend suite this environment could not, caught thirteen wrong expectations in the admin-overhaul patch's own tests, and every check is now green.** AG-0233 pushed the branch saying backend pytest had not run; the repository's `tests.yml` then ran it against Postgres and the suite failed on the patch's fixtures rather than its code. Across eight runs the counts went 8 failures, 5, 4, 2, 2, 1, 1 and finally **701 passed with 14 deselected**. The causes were a `confirmed_via` value the schema never allowed, `to_email` where the column is `to_address`, `postal_code` on `Lead` where it is `driver_postal_code`, a budget outside `BUDGETS`, `Install` built from columns it does not have, a photo delete response keyed `photos`, a humanized `window`, a shop-side answer asserted to return the desk's `auto_quote`, a confirmed availability posted without the price `routing.py:543` requires, and four seeded ask cycles where rung 3 wants five. One existing test changed with intent: the `quote_sent` actor is now expected to be `shared token`, because the overhaul records the acting account's name. Product code is unchanged throughout. On `9f12037`: backend 701 passed, frontend 43 suites and 416 tests, log check clean. PR #96, not merged, not deployed. Next action: Sam to review PR #96; the two decisions still waiting are `/api/public/shop-apply` as a second public write route and migration 0022 altering the live `ck_admin_users_role` constraint.)

Updated: 2026-12-27 19:43 UTC (AG-0233 - **Sam's admin-overhaul patch is reviewed and applied on branch `feat/admin-overhaul`, with two blocking defects in it found and fixed, and it is not merged or deployed.** The patch is 50 files and about 7,300 added lines: a read-only AI/automation layer at `/api/admin/agent/*`, self-service shop onboarding from any geography with migrations 0021 and 0022, shop photo upload from the bay, actor attribution and reason codes, a new `agent` admin role, and a visual pass across the admin pages plus a new public `/for-shops` page. `admin_api` read a `shop.contact_name` column that does not exist (it is `counter_contact_name`), which would have 500'd the entire admin shop list, and `agent_ops._email_health` read `["effective"]["transport"]` from a flat payload, which would have 500'd the agent briefing; both are fixed, along with a `public_api` docstring that still called the driver request the only public write route. Frontend **43 suites, 416 tests** passed and `CI=false corepack yarn@1.22.22 build` compiles; backend pytest was **not run** because this sandbox has no Postgres and no root, so no claim is made that the backend suite passes. Two decisions are left to Sam: `/api/public/shop-apply` is a second public write route against the documented read-only public API, and migration 0022 alters the `ck_admin_users_role` constraint on a live table. Next action: Sam to review the branch and the pull request.)

Updated: 2026-12-27 02:46 UTC (AG-0232 - **Step 1 of the Tire Match checks out at desktop width on the same live bundle that the phone pass covered.** Sam asked for the desktop look after AG-0230's 390x844 check. At 1440x900 on `https://tires4today.ca/tire-match`, served by `main.aef0537b.js`, Step 1 renders zero city chips so the City select is the only way to choose a city; it measures 52px tall by 754px wide with the four expected options, `scrollWidth` equals `clientWidth`, and the document has no horizontal overflow. The six named steps with City bold and "5 to go" are intact, the "Your request so far" rail reads "Not yet" down every row, and the saved-progress note and Continue sit where they did. Documents only: no code, no migration, no deploy. The open items from AG-0230 are unchanged.)

Updated: 2026-12-27 02:49 UTC (AG-0231 - **A note about the Step 1 city change now sits at the top of the Status Snapshot, at Sam's direction.** He asked for it in "the rollout summary"; no document by that name exists here, so I asked which document he meant and he named the Status Snapshot in `AGENT_LOG.md`. The bullet records that Step 1 now has one way to choose a city, that PR #91 removed the duplicate city buttons and left the select as the only control, that it merged as `0c068c1` and has been served as bundle `main.aef0537b.js` since 02:30:17, and that it was verified at 390x844 with zero city buttons, a 52px by 316px select with four options and no horizontal overflow - all figures AG-0229 and AG-0230 already recorded, with nothing re-measured. Documents only: no code, no migration, no deploy. The open items are unchanged.)

Updated: 2026-12-27 02:34 UTC (AG-0230 - **PR #91 is merged on Sam's word and the live host serves it, so the City select is the only way to choose a city on Step 1 in production.** Sam said "Merge PR #91 and deploy the Step 1 city change"; merging to `main` deploys itself through Railway, so the squash went through as `0c068c1` at 02:28:52Z with backend, frontend and log checks green beforehand, carrying AG-0229's chip removal as one commit. The host answered 502 briefly at 02:29:57 and then served bundle `main.aef0537b.js` in place of `main.b4ffb1e2.js` at 02:30:17. Verified live on `https://tires4today.ca/tire-match` at 390x844: zero city chips render, the City select measures 52px tall by 316px wide with the four expected options, `scrollWidth` equals `clientWidth`, and the page has no horizontal overflow. Still open for Sam: the city title and H1 dropping "Winter" at peak season, homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 `--input` border contrast, and the small footer links. `www.tires4today.ca` still has no DNS record.)

Updated: 2026-12-27 02:16 UTC (AG-0229 - **Sam said to remove the duplicate city chips from Step 1 of the Tire Match and keep the select, and that change is on branch `fix/wizard-city-select-only` awaiting his word to merge.** The `wizard-city-chips` button row above the City field is gone, so the `#wizard-city` select is the only way to choose a city; it was already labelled by `FieldLabel`, already driving the same `chooseCity` handler and already carrying `t4t-focus t4t-input`, so its behaviour, validation, saved progress and the "No cities are available yet" message are untouched, and neither `chooseCity` nor `cities` became dead. Verified on the built branch at 390x844 with the same fixture server as AG-0227: zero chips render, the select measures 52px tall by 316px wide with the four expected options, there is no horizontal overflow, and the rest of the step sits two rows higher. Frontend **42 suites, 412 tests** passed with nothing changed in the suite, since no test asserted the chips; `CI=false corepack yarn@1.22.22 build` compiles. Not merged, not deployed. The notes still open from AG-0228 - the city title dropping "Winter", homepage indexability following `SITE_INDEXING_ENABLED`, the 1.85:1 input-border contrast and the small footer links - are unchanged.)

Updated: 2026-12-27 02:11 UTC (AG-0228 - **PR #89 is merged on Sam's word and the live host serves it, so the conversion and trust pages, the design layer and the two mobile tap-target fixes are in production.** Sam said to merge once the Tire Match steps looked right on mobile; AG-0227 was that check and it passed, so the squash went through as `2815ce3` with backend, frontend and log checks green, folded into the repository's one-commit-per-PR shape. The host answered 502 briefly at 02:09:27 and then served bundle `main.b4ffb1e2.js` in place of `main.13586c11.js` at 02:09:53. Verified live: `/privacy` and `/terms` render on the new build, the privacy page carries the corrected "not saved to our servers" sentence and not the old one, and `/tire-match` at 390x844 shows the three real production city chips with no horizontal overflow. Still open for Sam: the city H1 and SEO title dropping "Winter" at peak winter-tire season, the homepage becoming indexable when `SITE_INDEXING_ENABLED` is on, the 1.85:1 `--input` border contrast, Step 1's duplicative city chip plus "Choose a city" select, and the pre-existing 16-18px footer links. `www.tires4today.ca` still has no DNS record.)

Updated: 2026-12-27 02:08 UTC (AG-0227 - **Sam said to merge PR #89 once the Tire Match steps look right on mobile, so all six steps were walked at 390x844 in a real browser and the two controls that failed the repository's own 44px tap-target rule were fixed.** The branch was built and served locally with fixture answers for `/api/public/*`, because this sandbox has no Postgres and `scripts/start-preview.sh` needs `DATABASE_URL`; the layout and tap sizes measured are the real built CSS, the offers shown were an empty list and the TireShopper frame showed a Vercel checkpoint. Clean on every step: no horizontal overflow, an 8px segmented progress track down to "Last step", a mobile summary strip that grows without breaking, 98px need and contact-method cards, 52px full-width fields, readable preference type, and a Step 5 empty state that explains itself. Fixed: Step 3's common-size quick picks measured 26px and the summary strip's edit chips 34px, both primary taps on a phone; they now carry `min-h-[44px]` and measure 44px with no overflow. Left for Sam rather than changed unasked: the 40px Back and consent controls, the pre-existing 16-18px footer links, and Step 1's duplicative city chip plus "Choose a city" select. Frontend **42 suites, 412 tests** passed; the build compiles. Merging PR #89 comes next, since that was Sam's condition.)

Updated: 2026-12-27 02:12 UTC (AG-0226 - **Sam's second patch is the first one plus a design pass, and the design pass is on branch `feat/conversion-trust-pages` after review, with one invented duration removed and two AG-0225 fixes restored.** The UI layer deepens the shared tokens towards contrast (`--t4t-slate` 8.07:1 on white, darker hairlines, calmer shadows), takes the focus ring to 3px on the focus token, lifts primary and secondary buttons plus a new `.t4t-input` primitive to 52px, raises paragraph line-height and the FAQ/Contact/Preferences type one step, lets a driver jump back to a completed wizard step, and adds a mobile summary strip and city chips beneath the progress bar. The patch is a superset of AG-0225, so it was applied against `main` `6ccf5e3` in a scratch worktree and only the six files that differ from this branch were taken; the other fourteen already match. Checked first, per file: the 52px targets clear `design_guidelines.md`'s 44px minimum, the focus ring uses the focus token as required, the field styling lives in one primitive as `UI_SYSTEM.md` asks, jump-back is gated on `canJumpBack` and the backwards-only `goto-step` so the ask-then-confirm model is untouched, the chips reuse the existing `cities`/`chooseCity` path, `body { font-size: 16px }` only restates the CSS default, and no analytics, cookie, session recorder, sign-in or locked-stock implication appears anywhere. Restored: the `useCarry` fragment split that keeps `carry("/terms#shops")` from crashing every page with the footer, and the privacy sentence that says answers are not saved rather than never sent, since Step 5 fetches offers with city and size. Removed: the last step's `~30 seconds`, a duration nothing measures. Updated: the mobile-markup test now accepts `t4t-input` carrying `w-full` and `min-h-12`. Frontend **42 suites, 412 tests** passed; `CI=false corepack yarn@1.22.22 build` compiles; `py_compile backend/notifications.py` passes; backend pytest not run (no Postgres here). Not merged, not deployed. Open for Sam: `--input` borders measure 1.85:1 on white, under WCAG's 3:1 for a control boundary though darker than the previous value, and the SEO trade-offs from AG-0225 - the city title dropping "Winter" at peak season and the homepage becoming indexable when `SITE_INDEXING_ENABLED` is on - are unchanged.)

Updated: 2026-12-27 02:05 UTC (AG-0225 - **Sam's conversion-and-trust patch is applied on branch `feat/conversion-trust-pages` after a full review, with one defect in it fixed and one dishonest sentence corrected.** The patch adds `/privacy`, `/terms` and `/contact` with routes and footer links, a privacy link beside the consent checkbox, partner-terms links across the shop-facing surfaces, an expired-quote restart button, common tire-size quick picks on Step 3, all-season/winter/used breadth copy in the city hero and SEO title, a reply-to fallback to the desk address, and an actionable empty-results state. Every referenced helper, identifier, import, reducer action, config flag and published fee figure was checked against the code first: `operator_email()` exists above `email_reply_to()`, `DESK_NAME`/`DESK_PROMISE` exist in `lib/desk`, `Seo` takes `indexable`/`path`, step 5 fetches offers by size without storing, and the $45/set, $22.50/pair, $0-own-link, seven-day expiry and Monday summary all match the backend. Fixed: `carry("/terms#shops")` put a `#` in an object `pathname`, which React Router rejects, so the new footer crashed every page that rendered it; `useCarry` now splits a fragment into `hash`. Corrected: the privacy page claimed nothing reaches the server before submission, but Step 5 fetches `/api/public/offers` with city and size, so it now says answers are not saved until the request is submitted. Frontend **42 suites, 412 tests** passed; `CI=false corepack yarn@1.22.22 build` compiles; `py_compile backend/notifications.py` passes; backend pytest not run (no Postgres here). Not merged, not deployed. Open for Sam: the city H1 and title drop "Winter" at peak season, and the homepage becomes indexable when `SITE_INDEXING_ENABLED` is on where it was hard-coded noindex.)

Updated: 2026-12-26 19:21 UTC (AG-0224 - **PR #86 is merged and the live host serves the lighter landing page, so Sam's slow-load report is answered in production, not only on a branch.** Sam said to merge once the CI checks stayed green: all three jobs were green and the PR cleanly mergeable, so it was squash-merged as `e066c30` at 19:18:50Z, matching the repository's one-commit-per-PR history. `main` deploys itself through Railway, so the merge was the deploy: the host answered 502 briefly during the swap, then served `main.13586c11.js` in place of `main.2b4576da.js` - the new bundle matches the locally built fixed bundle and carries the `400px 0px` observer margin the old one lacks. Re-measured on `https://tires4today.ca`: throttled mobile (390x844, 1.6 Mbps, 150ms RTT, 4x CPU) LCP **4100ms** and 529 KB total, against 9492ms and 2.2-2.5 MB before; mobile unthrottled LCP 716ms; desktop 1440x900 LCP 932ms and 1356 KB. Live behaviour checked: hero mounts 2 frames at both widths, and incremental scrolling takes the wall from 4 to 8 cards with photographs on desktop and 0 to 8 on mobile, with screenshots showing no grey placeholder. Main's Tests run on `e066c30` passed in 1m36s. Still open and unrelated: `www.tires4today.ca` has no DNS record, every database-backed API call costs about 0.43s more than a static read, and display-sized card images are the next performance lever.)

Updated: 2026-12-26 18:52 UTC (AG-0223 - **The landing page stops downloading photographs a visitor cannot see yet, after Sam reported the live site loading extremely slow and named the homepage when asked which surface.** Measured on `https://tires4today.ca` before changing anything: every public route reaches its load event in 464-594ms with zero console errors but the homepage alone transfers 2.2-2.5 MB in 22-26 requests, 1.9-2.2 MB of it photographs, against 296 KB on every other route, and its LCP on a throttled phone (390x844, 1.6 Mbps, 150ms RTT, 4x CPU) was 9492ms. Cause: `HeroShot` mounted all six of its photographs, which sit in the first screen, and each of the eight sold-tire cards mounted two frames, so 22 images were in flight at once. Fix: `HeroShot` mounts only the photograph on screen and the next, and a wall card mounts its frames and starts rotating only within 400px of the viewport through an `IntersectionObserver`, with an in-view fallback where no observer exists (the test runner). Measured on locally served gzip builds of both sides with reduced motion set: desktop 1440x900 total 2353 KB -> 1354 KB and LCP 492ms -> 380ms; mobile 390x844 image bytes 1889 KB -> 232 KB; mobile throttled LCP **7048ms -> 4084ms** and total 2183 KB -> 527 KB. All eight cards still show and load their photographs when scrolled at both widths. Frontend **41 suites, 409 tests** passed; `CI=false corepack yarn@1.22.22 build` compiles; `CI=true` build still fails on the pre-existing `AdminShopPage.jsx` hook warning; backend pytest not run. Branch `perf/landing-image-load`, not merged, not deployed. Also observed while measuring and unrelated to this slice: `www.tires4today.ca` has no DNS record and does not resolve, and every database-backed API call costs about 0.43s more than a static read.)

Updated: 2026-12-26 17:32 UTC (AG-0222 - **Fixed the staging `/api/admin/*` stall (QA D1) and unified `size-ready-badge` across both Step 3 states (QA D3).** Root cause of D1: `GET /api/admin/shops` ran `_demand()` once per shop (347 sequential SQL round-trips from Railway to Supabase, ~30-40s) while `require_admin()` held an uncommitted `admin_users.last_seen_at` row lock from `session.flush()`, blocking parallel `/api/admin/me` and `/api/admin/settings` calls until the 347-query loop finished. `list_shops()` now batches all cities' 30-day lead demand in one `GROUP BY` query (`_demand_by_city()`), and `require_admin()` commits `session.dirty` immediately before the route handler runs. `VehicleTireStep.jsx` now attaches `data-testid="size-ready-badge"` to both `"Required to continue"` and `"Ready to save"`. Prepared locally in `/workspace/deliverables/fix-admin-shops-stall.patch` against `main` `3ea6bea`; local `py_compile`, `esbuild`, `agent_log_check.py` (221 entries), and `git apply --check` passed; Jest/pytest not run locally.)

Updated: 2026-12-26 17:31 UTC (AG-0221 - **a browser QA pass over PR #82 and PR #83 on staging found the driver side sound and the admin side completely stalled, so no code changed and the shop-side half of the brief is still unverified.** At `https://tires4today.ca`, Step 3 holds the TireShopper shield at `top: 268px` / `bottom: 48px` and blocks left, middle and right clicks on the in-frame `Full details on TireShopper.com` link at 1440x900 and 390x844 with no new tab and no navigation, while every tire size stays readable, the drop-downs stay clear (Trim ends at 252px), a shield click focuses `#wizard-tire-size`, an empty submit raises the finder-aware alert, and typing `225/55R17` flips the badge to `Ready to save`. The default-new search for `225/55R17` shows no used offer until `Show used offer` is pressed, then renders the Goodyear used set at `$198` with its `Used` badge; ticking `Also include used tires` shows it inline. Zero console errors, zero horizontal overflow, zero application 4xx/5xx. Every authenticated `/api/admin/*` read returns no response within 7s while unauthenticated `/api/admin/me` answers `401`, `/api/admin/shops/` answers `404` and cache-busted `/api/public/*` reads answer `200`, which points at the database work inside the authenticated admin handlers rather than at the frontend or a sleeping instance; `/admin/shops` therefore sits on `Loading` with `0 shops` and `/admin/settings` on `Transport: loading`, blocking onboarding beats 1-4, the welcome-email and fee copy, `/shop/:token`, the populated buckets and the requested test shop for `sbtheg03@tires4today.com` (no public shop-creation route exists, shops come from `backend/prospects.py`). Also noted: staging holds no new-condition offer for any size probed, `size-ready-badge` exists only in the ready state, and the fallback button reads `Show used offer`. Log-only slice on `log/ag-0221` from `main` `850becb`: `AGENT_LOG.md`, `WORKSPACE_STATE.md`, no product code, no deploy, no migration, no hosted-data write. `python3 scripts/agent_log_check.py` exits 0 with 221 entries.)

Updated: 2026-12-26 16:40 UTC (AG-0220 - **Extensive shop onboarding, value-proposition, and staging multi-city wiring patch stacked on AG-0218 and AG-0219.** Fixes six verified supply-side shortcomings: (1) `emails.py` now delivers rotated welcome links, allows retry/SMTP upgrade over `held`/`failed`/`console` dedupe rows without violating `uq_email_messages_dedupe`, and states exact flat fees (`$45`/set, `$22.50`/pair, `$0` on own link); (2) `leads.py` + `visits.py` + `TireMatchPage.jsx` + `intake.py` wire true `shop_organic` / `shop_link_shop_id` tracking and `$0` referral fees for a shop's own customer link (`source=shop_link`), exposed with one-tap copy on `ShopPage.jsx` and `ShopStartPage.jsx`; (3) `ShopStartPage.jsx` Beat 1 asks about extra weekly sets, Beat 2 states missing visibility gates honestly, and Beat 4 always displays plain commercial terms (`$0` listing/monthly, flat fee only on install) plus net revenue kept per set; (4) `offers.confirm()` extends `valid_until` by a full 7-day rolling window so weekend confirmations do not expire Sunday night before Monday's email; (5) `ShopPage.jsx` removes `"Fields we accept"` debug text and polishes the subtitle; (6) `AdminShopsPage.jsx` stops bucketing live showing shops as `"No link yet"` (SUPPLY_LOGIC_REVIEW Finding #6); and (7) `scenario_open_city.py` adds staging-only `--all-cities` / `run_all_cities()` with minted intake tokens and placeholder emails across every location (refusing `APP_ENV=production`). Pushed on `feat/shop-onboarding-value-and-wizard` after review fixed a missing `Shop` import in `leads.py` and three new tests that asserted things the code never produces (a non-existent admin `data-testid`, and a `deduped` key the welcome route never returns); full frontend suite green at 41 suites, 409 tests, backend pytest left to CI.)

Updated: 2026-12-26 16:26 UTC (AG-0219 - **Driver search now defaults to new tires with a single "Also include used tires in my search" opt-in (replacing the New/Used checkbox pair), and the shop side is wired end-to-end so shops can mark used offers cleanly on `/shop/:token` and `/shop/:token/start` without hitting a hidden `sells_used_tires` rejection.** Driver side adds a `Used` badge on used cards and a one-tap `Show used offers` fallback when no new offer matches; shop side auto-enables `sells_used_tires` on authenticated used-offer intake, adds `Used` badges, adds `New or used` to Beat 2 onboarding, and exposes `We also sell used tires` in `DetailsCard`. Prepared locally in `/workspace/deliverables/all-changes-combined.patch`; GitHub push blocked by `403 Resource not accessible by integration`. Local `esbuild`, `py_compile`, and `agent_log_check.py` passed; Jest/pytest not run locally.)

Updated: 2026-12-26 16:14 UTC (AG-0218 - **Step 3 of the Tire Match wizard now blocks all pointer clicks on TireShopper's in-frame `"Full details on TireShopper.com"` link via a transparent results-zone shield (`top: 268px`, `bottom: 48px`) alongside the iframe sandbox, and makes it unmistakable that the driver must type their size into the box to continue.** Clicking the results zone or the new "Go to size box" button scrolls to and focuses `#wizard-tire-size`; `VehicleTireStep.jsx` highlights the `Enter tire size` block with a "Required to continue" / "Ready to save" badge, full-contrast above-input guidance, stronger input framing, and a finder-aware empty-submit alert. Pushed on `fix/wizard-size-clarity`; full frontend suite green at 41 suites, 401 tests. Local `esbuild` and `agent_log_check.py` passed.)

Updated: 2026-12-26 15:08 UTC (AG-0217 - **the wizard's progress line is live without the stage name: "Step 1 of 6" on the left, "5 to go" on the right, sitting level on one baseline.** `main` deployed itself at 15:07 UTC as `main.b4a2ea82.js`. Measured in a browser at `/tire-match?city=toronto`: the label and count read as above, the old step-name element is gone, and the list beneath still names all six steps with City bold. Step 6's "last step" wording is asserted by test, not seen live. Nothing outstanding from Sam's requests.)

Updated: 2026-12-26 15:06 UTC (AG-0216 - **the wizard's progress line no longer repeats the current stage's name, reading only "5 to go" instead of "City  5 to go".** Sam asked for the redundant title beside the stage to be removed; the count stays because nothing else on the screen says how many steps remain. The name still appears in the list under the progress bar with the current step bold, and in the step's own heading. Frontend 41 suites, 399 tests passed; `CI=false corepack yarn build` compiles. Branch `fix/wizard-stage-name`, not merged, not deployed, not yet looked at in a browser.)

Updated: 2026-12-26 06:20 UTC (AG-0215 - **the live site now answers example photographs as `image/webp` with `X-Content-Type-Options: nosniff`, and the wall still renders under that policy.** `main` deployed itself at 05:59 UTC; the same image URL that returned `text/plain` at 05:58 UTC returned `image/webp` a minute later. In a browser after the deploy: eight cards in Recently sold, 22 images with none failing to decode, hero at 640px. One probe during the restart returned 502, which is the host rebooting on deploy rather than this change. Backend static-serving tests 11 passed before the merge. Nothing outstanding from the requests in this thread.)

Updated: 2026-12-26 06:12 UTC (AG-0214 - **files served from `STATIC_DIR` now carry a content type stated in the code, plus `X-Content-Type-Options: nosniff`, so a photograph is answered as `image/webp` instead of `text/plain`.** The cause: `python:3.12-slim` has no `/etc/mime.types` and its Python has no WebP entry, so Starlette's guess fell back to text, which only rendered because no `nosniff` was sent. Unknown extensions are now downloads rather than guesses. Backend static-serving tests **11 passed**; the rest of the backend suite cannot run here without Postgres (628 connection errors). Branch `fix/static-media-types`, not merged, not deployed.)

Updated: 2026-12-26 05:58 UTC (AG-0213 - **the all-sold wall is live on `https://tires4today.ca`, served by `main.2c4da6b7.js` within two minutes of the merge, with no deploy command run by an agent.** `main` deploys itself; the live bundle moved from `main.39fff5e8.js` at 05:51 UTC to the new one at 05:52 UTC. Measured in a browser on the live site: eight cards in Recently sold with photo counts of 25, 13, 31, 15, 16, 17, 7 and 19, 22 images with none failing to decode, no sideways scroll at 390x844. Example images still serve as `text/plain` with no `nosniff`, the pre-existing condition from AG-0201, which works only because no `nosniff` is sent.)

Updated: 2026-12-26 05:56 UTC (AG-0212 - **pull request #75 is merged into `main` as `5e548e5`, so the wall drawing on all 41 sold sets and 546 photographs is in the repository.** No checks were configured on the branch; the pull request was MERGEABLE and CLEAN and the suite result is this session's local run, not CI. Nothing was deployed: the live host still serves the wall from before this change. No browser measurement of the new wall has been made.)

Updated: 2026-12-26 05:50 UTC (AG-0211 - **the recently sold wall draws on every sold set Sam has photographed: 41 sets, 546 photographs read from Google Drive, eight cards a day each turning through all of its own pictures.** Forty size-and-brand folders were used, two duplicate pairs merged; the 37 `bundle set`/`bundle pair` folders were left out because a card naming no brand or size gives a driver nothing to shop for. Frames were rotated from EXIF, resized to 640px wide, re-encoded from decoded pixels to WebP (no GPS), 47.6 MB, with the six `jan17-225-55r17` frames carried at 760px. The wall shows a date-chosen window of eight sets that moves one place a day, and a card mounts only the showing frame and the next. Frontend **41 suites, 398 tests** passed; `CI=false corepack yarn build` compiles; `python3 scripts/image_log_check.py` passes. Branch `feat/all-sold-photos`, not merged, not deployed, no browser measurement made. One Drive file in `cooper-zeon-c7` did not decode.)

# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.

Updated: 2026-12-26 05:01 UTC (AG-0210 - **the four example cards that rotate now turn through six photographs each instead of four, after Sam confirmed every photograph he supplied is of a set that was sold.** His word settles the question that held AG-0208 to one extra frame: the pictures are there as an incentive, what a driver can expect, not as an offer, and a shop's similar set is whatever the search turns up, so any of them may join a set's rotation. Eight more frames were read from the four source folders already connected through Drive and re-encoded to WebP at 760px wide with no EXIF, and each stayed inside its own set. What bounds a card is now weight rather than permission: six photographs keeps one card near a megabyte on a phone while still showing six views. Measured in a browser at 1440x900 and 390x844, each of those cards reports "6 photos", all six files decode at 760x1013, no image request fails, and neither layout overflows or clips. Frontend **41 suites, 397 tests** passed, the production build compiles, the image log check passes, and `npx impeccable detect` reports **0 anti-patterns** with the one pre-existing footer advisory. Branch `feat/six-photo-rotation`, pull request #74, not merged, not deployed. The two single-photo cards still hold one photograph each, which is a source limit rather than a decision, and nothing was imported from the 84 folders Sam pasted.)

Updated: 2026-12-26 04:58 UTC (AG-0209 - **pull request #73 is merged into `main` as `9fe7588` on Sam's word, and the live host has moved up to the build before it.** Measured in a browser on `https://tires4today.ca`: the EfficientGrip card serves its fourth photograph and reads "4 photos", which is #72 arriving on the site, while the four cards from #73 still show three photographs each and no `4.webp`, so that merge is in the repository and not yet deployed. Reading that page needs care, because three of those sets also supply a hero photograph: four images under a set's path does not mean the card has four, so the check looks for `4.webp` and for the card's own label. Nothing was deployed by hand; `main` deploys itself.)

Updated: 2026-12-26 04:54 UTC (AG-0208 - **five of the seven cards on the landing page now rotate through four photographs, up from three, using four more pictures read from Google Drive.** Google Drive was connected this session, so the four sets already on the page were revisited: each had unused photographs in its own source folder, one more was added to each, and every file in those folders was first matched against the three pictures already served so only genuinely different frames were kept. The chosen four were picked by eye from contact sheets for reading as a whole tire at thumbnail size. Measured in a browser: all four load at 760x1013 with no failed requests and each of those cards reports "4 photos". Frontend **41 suites, 397 tests** passed, the production build compiles, the image log check passes, and `npx impeccable detect` reports **0 anti-patterns** with the one pre-existing footer advisory. Branch `feat/more-photos`, pull request #73, not merged, not deployed. The 84 folders Sam pasted resolve to individual sold sets plus `bundle set 10` to `bundle set 20` and `all tires`; nothing was imported from them, because every card on that wall is labelled sold and only Sam can say which sets were. The two single-photo cards still cannot rotate: their folders hold one photograph each.)

Updated: 2026-12-26 04:46 UTC (AG-0207 - **pull request #72 is merged into `main` as `de7b618` on Sam's word, and the live host is still serving the build before it.** Checked in a browser on `https://tires4today.ca`: the hero photograph from #71 is live, and the EfficientGrip card still shows three photographs with no "4 photos" label, so the sidewall photograph is in the repository and not yet on the site. `/examples/efficientgrip-225-55r17/4.webp` answers `200` with 836 bytes of `text/html` - the app's fallback page - so a bare 200 on an image path is not evidence the image exists; the content type has to be read. Nothing was deployed by hand: `main` deploys itself, and this merge was one minute old when checked. `/api/health` is `ok` with `database: connected`, `migration_revision: "0020"`, `environment: "staging"`. Still open from AG-0201: example photographs are served as `text/plain`, which renders today but is fragile.)

Updated: 2026-12-26 04:42 UTC (AG-0206 - **pull request #71 is merged into `main` as `01a8fdc`, and the landing page shows a fourth photograph of the EfficientGrip set, the sidewall seen from above.** Sam asked for the Drive folder already held to be used and the photos he shared to be added. Google Drive is not connected in this sandbox - the connector is discoverable but not connected, and there is no Drive tool - so the folder already imported into this repository was used: five processed copies under `backend/demo_photos/goodyear-efficientgrip-performance-225-55r17/`. The plan of record had already ranked them, so the photograph it ranked fourth (`view5.jpg`, the sidewall from above) is now `4.webp` on that card and the fifth, a near-duplicate tread close-up, stays dropped as that plan decided. Measured in a browser: the card cycles `1,2,3,4,1,2` over 34 seconds, all four files load at 760x1013, and the card's label reads "4 photos"; screenshots at 1440x900 and 390x844. Frontend **41 suites, 397 tests** passed, the production build compiles, `python3 scripts/image_log_check.py` passes, and `npx impeccable detect` reports **0 anti-patterns** with one pre-existing footer advisory. Branch `feat/sidewall-photo`, pull request #72, not merged, not deployed. Open: six of the seven source folders still hold only the frames already used, and more photographs need Drive access this sandbox does not have.)

Updated: 2026-12-26 05:20 UTC (AG-0205 - **the hero photograph keeps the whole tire in frame at tablet widths.** Below the `lg` breakpoint the frame is capped at `28rem` and uncapped from it, because at 820px the picture spanned the whole hero panel and the wide crop cut the top off the tire. Measured in a browser rather than eyeballed: the frame is 3:4 at 1440x900, 4:5 at 820x1180 and 4:5 at 390x844. Frontend **41 suites, 397 tests** passed and the production build compiles. Branch `feat/hero-photograph`, pull request #71, not merged, not deployed.)

Updated: 2026-12-26 04:45 UTC (AG-0204 - **the landing page's hero now shows a real tire photograph, turning through six of Sam's supplied pictures, so the first screen has tires on it on phones as well as desktops.** Sam's ask was that the page instantly attract a driver with the photographs he says converted his past offers, and the photographs were all below the fold: on a 390x844 phone the first screen held a headline, a paragraph, a button, three chips, a trust line and the top of a checklist, and no tire. The hero's right-hand column is now the photograph where the bordered price panel used to be, the price promise is a full-width strip directly under the hero with the same four items and the same `home-included-list` test id, and the "or start in" label takes its own line on a phone. It carries the same "Sold" tag the wall's cards carry, so a pictured set still cannot be read as stock, and no price, city, shop, condition or tread depth is stated. Branch `feat/hero-photograph`, not merged, not deployed. Frontend **41 suites, 397 tests** passed, the production build compiles with one pre-existing eslint warning in `AdminShopPage.jsx`, and `npx impeccable detect` reports **0 anti-patterns** with one pre-existing footer advisory. Backend not run because it needs a database and no backend file changed. The hero photographs come from the same seventeen files the wall uses, because that is every photograph Sam has shared.)

Updated: 2026-12-25 23:26 UTC (AG-0203 - **#68, #69 and #70 are all merged with green checks, and the landing page's photographs are rotating on the live site.** Measured on `https://tires4today.ca`, not read off the source: over 11.5 seconds five cards each advanced to their next photograph, staggered 7.5s to 10.5s, while the two single-photo sets stayed put as designed. An earlier reading showed no movement because the pointer was resting on the strip, which pauses it on hover - found in the page, not assumed. Nothing was implemented because nothing is missing: the rotation shipped in #68 and is live. The two one-photo cards cannot rotate until Sam supplies more photographs from his source folders, which this sandbox cannot reach: `gws drive files get` returns 401 with no credentials.)

Updated: 2026-12-25 23:20 UTC (AG-0202 - **the 84 Google Drive folders Sam pasted are not used by this repository, and that answer is now logged so no agent repeats the check.** Every one of the 84 ids was matched against every Markdown, Python and JavaScript file in the repo and none appears, so the seven folders already recorded in `docs/IMAGE_LOG.md` remain the complete set feeding the landing page. The ids and names stay out of a public repository deliberately, and no Drive credentials exist in this sandbox, so the log records the review and its outcome rather than invented sources. `docs/LANDING_TIRE_IMAGES_PLAN.md` now also carries Sam's reason for the strip: the photos convince a driver the site is about their problem, so a folder earns a card only when it shows a brand, size or condition a driver is shopping for. Documents only; no image, no code, no deploy.)

Updated: 2026-12-26 03:29 UTC (AG-0201 - **pull request #70 is merged to `main` as `17be948` and `https://tires4today.ca` serves the new landing page.** The host moved from `main.f1237740.js` to `main.f6de97a8.js` after a redeploy 502; `/api/health` is `ok`, `database: connected`, `migration_revision: "0020"`, `environment: "staging"`. Measured live: "Recently sold" and "Ready when you are" present, both kickers gone, the CSS naming IBM Plex Sans and no Inter, and all seven sold cards rendering their photos. Deployed on Sam's explicit word; nothing was changed by hand on the host, which deploys `main` itself. Open: the example photos are served as `content-type: text/plain`, which renders today but is fragile.)

Updated: 2026-12-26 03:24 UTC (AG-0200 - **the body face is IBM Plex Sans instead of Inter, and Impeccable reports zero anti-patterns on the landing page.** Sam asked for the three open items to be decided the most intuitive way: the typeface changed because Inter was the last finding and Plex coheres with the Plex Mono already in the system; "Recently sold" was left exactly as it is, because whether those sets were sold is his business fact and not something an agent can verify; nothing was deployed, because `AGENTS.md` forbids an agent deploying and only his explicit word authorises it. Branch `design/plex-sans-body`, not merged, not deployed. Frontend 40 suites, 393 tests passed and the production build compiles; backend not run because it needs a database and no backend file changed.)

Updated: 2026-12-26 03:19 UTC (AG-0199 - **pull request #69 is merged to `main` as `cdd64d5`, so the landing page's audit fixes are on `main`.** Cleared: the eyebrow chip above the hero headline, the two kickers, the 3.6:1 step-number contrast, the card inside the hero card, and the one-word last lines. The only Impeccable finding still open is Inter as the primary typeface, which is Sam's decision, not an agent's. Its three checks passed before it merged. Nothing is deployed.)

Updated: 2026-12-26 03:20 UTC (AG-0198 - **pull request #68 is merged to `main` as `c0e842a`, and the landing page has been audited with Impeccable, which found six anti-patterns and now finds one.** Five were fixed: an eyebrow chip above the hero headline, 3.6:1 contrast on the step numbers, two kickers above headings, and a card inside the hero card. The one left, Inter as the primary typeface, is a system decision for Sam rather than an agent's. Branch `fix/landing-audit-cleanup`, not merged, not deployed. Frontend 40 suites, 393 tests passed and the production build compiles; backend not run because it needs a database and no backend file changed.)

Updated: 2026-12-26 03:10 UTC (AG-0197 - **the landing page's tire section is now "Recently sold", shows all seven sets at once, and steps each card's own photographs on every device, with the front page reworked for conversion.** Branch `feat/landing-recently-sold`, not merged, not deployed. Frontend 40 suites, 393 tests passed and the production build compiles; backend not run because it needs a database and no backend file changed. "Recently sold" is a factual claim and may only describe sets that were actually sold, which is recorded in the component, the plan and the log.)

Updated: 2026-12-26 02:44 UTC (AG-0196 - **Sam confirmed the photo permission and the landing page example strip merged to `main` as pull request #65 in `249b30c`.** All three checks passed. The live site still served the older bundle when checked minutes later, so the change is in the repository but not yet observed on the site; no deploy was run by hand. `Efficient grip` still has no size and cannot lead the strip until Sam names it.)

Updated: 2026-12-26 02:36 UTC (AG-0195 - **the landing page shows Sam's own tire photos as an example strip above the city list, rotating so the site looks kept current.** Seven folders, one card each, sizes only where a folder names one, no price, no stock, no brand text, and every photo re-encoded so no location metadata is served. Branch `feat/landing-example-tires`, not merged, not deployed. Frontend 391 tests across 40 suites passed; backend not run because it needs a database and no backend file changed. `Efficient grip` has no size, so its card cannot lead until Sam names it; Sam has not yet confirmed he may publish the photos.)

Updated: 2026-12-26 02:07 UTC (AG-0194 - **the example photos are now planned as browsable cards, like a classifieds search, without the words "not for sale".** Each card keeps a small "Example" tag and leads into the request by size. Documents only, on branch `docs/landing-tire-images`.)

Updated: 2026-12-26 02:03 UTC (AG-0193 - **the landing page draft now uses Sam's own tire photos as labelled examples, not a drawing.** None of the pictured sets are for sale. One of seven folders is shared; the next agent needs the other six and must strip photo metadata. Documents only, on branch `docs/landing-tire-images`.)

Updated: 2026-12-26 01:54 UTC (AG-0192 - **a draft for showing tires on the landing pages is in `docs/LANDING_TIRE_IMAGES_PLAN.md`, to be worked on.** A drawn sidewall everywhere; up to three shop photos only on an open city with live offers. Nothing is built or approved; documents only, on branch `docs/landing-tire-images`.)

Updated: 2026-12-26 02:30 UTC (AG-0191 - **demo Goodyear offers carry real photographs; image work is tracked in `docs/IMAGE_LOG.md`.** Branch `real-demo-tire-photos`, not merged, not deployed. Backend 679 passed, 14 deselected)

Updated: 2026-12-26 01:40 UTC (AG-0190 - **the first-shop plan was double-checked and corrected.** A fresh production database would have no city open to driver requests and nothing supported can open one; prices entered or confirmed in the shop's link expire on Sunday night, not after seven days; no driver's request is ever tied to a shop's link. Documents only, on branch `docs/first-shop-plan-corrections`.)

Updated: 2026-12-26 01:17 UTC (AG-0189 - **what keeps a shop from onboarding, and ten ways to close the first one, are written up in `docs/FIRST_SHOP_PLAN.md`.** The launch blockers are that the live site runs as staging with console email and `tires4today.ca` publishes a null MX, so `sam@tires4today.ca` cannot receive. Planning only, on branch `docs/first-shop-plan`; no product code, deploy, migration or hosted data changed.)

Updated: 2026-12-17, 11:55 EST (16:55 UTC 2026-12-17, AG-0188 - **the owner answers are recorded as a launch decision record and runbook.** Sam answered the section 11 inputs: DNS changes by Sam, a separate Supabase database on Railway, `.ca` or `.com` sending domain, local tax treatment, Sam as owner, $150–$200 monthly spend, zero active channels, Saturday business hours ending 13:45, three-bay shop capacity, delegated copy and a best-practice deployment. `docs/LAUNCH_DECISIONS.md` records the decisions, chosen defaults, campaign order and exact launch sequence. No production database, Railway service, DNS record, mailbox, deploy or migration was created; no secret was written)

Updated: 2026-12-17, 11:41 EST (16:41 UTC 2026-12-17, AG-0187 - **the campaign plan was already on `main`, so no duplicate push was made.** Sam asked to push the campaign plan and ask for the section 11 owner inputs. Verification found `main` and `origin/main` at `f65c831`, with the plan published in `02ae10b`; no document change was needed. The section 11 owner-input request was prepared. No email or Slack channel is connected, so no external message was sent. Documents only; no product code, deploy, migration or hosted-data write)

Updated: 2026-12-17, 11:38 EST (16:38 UTC 2026-12-17, AG-0186 - **the documentation slice is published on `main`.** `main` fast-forwarded from `5b38b30` to `02ae10b` and was pushed; `docs/INSTALL_GROWTH_PLAN.md` and `docs/P0_COMPLETION_PLAN.md` are in the repository. This corrects AG-0185's statement that nothing was pushed: it was written before the fast-forward. Documents only; no product code, deploy, migration or hosted-data write)

Updated: 2026-12-17, 11:37 EST (16:37 UTC 2026-12-17, AG-0185 - **the install-growth findings and the eight-workstream completion plan are in the repository.** Sam confirmed ownership of `tires4today.com` and `tires4today.ca` for one year and asked for the findings plus a completion plan covering production launch gates, channel reporting with cost per install, a tracked-link and QR kit, T-24 driver reminders, no-answer escalation and response time, capacity-aware routing, a weekly one-size prompt and a monthly shop value report. `docs/INSTALL_GROWTH_PLAN.md` records the audit, channel rules and delivery model, with `.ca` canonical and `.com` redirecting. `docs/P0_COMPLETION_PLAN.md` sets the sequence, build seams, acceptance tests and owner inputs. Documents only: no product code, schema, migration, deploy, hosted-data write or secret. No test suite ran; `git diff --check` and the log gate are the checks)

Updated: 2026-12-13, 14:05 EST (19:05 UTC 2026-12-13, AG-0184 - **Facebook seller intake now has a visible Facebook distinction and actionable contact details.** Sam asked to proceed with what logically follows the handoff. The prospect API derives `social_source` from Facebook/Instagram links, the call list shows a Facebook badge plus the stored address and email, and the tests were extended. `py_compile` passes; pytest and the frontend suite are unavailable here, so no test run is claimed. No database write, shop creation, migration or deploy was made. Data placement is still separate and not claimed)

Updated: 2026-12-13, 13:45 EST (18:45 UTC 2026-12-13, AG-0183 - **the Facebook prospect work is paused and handed off, not placed.** Sam asked for the repository and logs to be current before another agent continues. The working tree has three product edits for Facebook/Instagram prospect intake; `py_compile` passed, but pytest is unavailable and the frontend suite was not run. Read-only Supabase checks found 1,511 prospects, 347 shops and 10 social prospects, with zero Facebook import sources. No commit of the product edits, no deploy, no migration, no shop creation and no prospect insertion was performed. The 44-city scan and candidate counts are recorded in AG-0183; the next agent should not redo them)

Updated: 2026-12-13, 07:40 EST (12:40 UTC 2026-12-13, AG-0182 - **the documents match the repository and the host again.** Sam asked for the logs and repository to be updated; the baseline still named `main` at `11c2e3f` and a bundle from PR #53, the README and ROADMAP tables still called checkpoints 12 and 13 "Not started", and ROADMAP rows 8-11 still described approved checkpoints as pending. `main` is now `8da703b`, green at backend **676 passed / 14 deselected** and frontend **384 across 39 suites**, and the host still serves `main.ba7220bf.js` (963,104 bytes) because neither merge touched frontend source - all re-measured for this pass. `AGENT_PROGRESS.md` gained the narrative for AG-0159 to AG-0181. Documents only)

Updated: 2026-12-13, 07:10 EST (12:10 UTC 2026-12-13, AG-0181 - **PR #57 is merged and checkpoint 13's embed is on `main`.** Sam authorised merging it once reviewed; the review confirmed the match address is a fixed constant rather than a setting, the city slug is validated, output is escaped, and the runbook states that nothing in it was executed. It squash-merged as `ab11736`, and `main` is green there - backend **676 passed / 14 deselected**, frontend **384 across 39 suites**. The deployment half of checkpoint 13 is still undone and blocked on Sam's explicit approval; checkpoint 12 is still unapproved)

Updated: 2026-12-13, 06:35 EST (11:35 UTC 2026-12-13, AG-0180 - **PR #56 is merged and PR #57 targets `main`.** Sam authorised merging #56 once green; it was green on all three jobs, the review confirmed the demo seed is production-guarded and the prices match the roadmap, and it squash-merged as `fc6f6d5`. `main` is green there - backend **670 passed / 14 deselected**, frontend **384 across 39 suites** - the first `main` run carrying the checkpoint 12 suite. This branch was replayed onto `main` as `74d536f`, retargeted, and is green in run 49079112996. Nothing deployed; checkpoint 12 unapproved, checkpoint 13's deployment half blocked)

Updated: 2026-12-13, 06:15 EST (11:15 UTC 2026-12-13, AG-0179 - **both suites are green in CI.** Run 49078663239 passed all three jobs on the checkpoint 12 branch at `982c19a`, the first run carrying both the Toronto separation suite and the corrected empty-city example, and PR #56 records it. Run 49078837392 passed all three jobs on this branch at `e21ad7a` with backend **676 passed / 14 deselected** and frontend **384 across 39 suites**, which is where checkpoint 13's six embed tests first ran under `pytest`. PR #57 is open against the checkpoint 12 branch because this branch is stacked on it. Log only, nothing merged, no deploy, no checkpoint approved)

Updated: 2026-12-13, 05:55 EST (10:55 UTC 2026-12-13, AG-0178 - **checkpoint 13's embed half is built; its deployment half is blocked on Sam.** The `wordpress/tires4today-tire-match` plugin registers `[tires4today_tire_match]`, rendering the match page in a titled, lazy, referrer-limited frame with the production address fixed in code, escaped output and slug validation, plus a documented plain-iframe alternative. Six source tests pin those properties and pass when run directly; `docs/CHECKPOINT_13_DEPLOYMENT.md` is the runbook and states that nothing in it was executed. No deployment, production database, migration, WordPress activation or live embed test was performed, and none will be without explicit approval. This branch sits on the checkpoint 12 branch because the log continues from AG-0177. CP13 unapproved)

Updated: 2026-12-13, 05:30 EST (10:30 UTC 2026-12-13, AG-0177 - **CI's third stale city assumption in checkpoint 12 is fixed.** Run 49078485861 passed the log and frontend jobs and failed the backend on one test: the no-offers example, moved to Hamilton in AG-0176, now matches Hamilton's own demo partner and returned a Toyo offer. The example is now Burlington, which has no partner shop in the review seed, and the comment names all three seeded demo cities. The backend re-run on this commit can be fully green. PR #56 is open, nothing merged, no deploy, CP12 unapproved)

Updated: 2026-12-13, 05:10 EST (10:10 UTC 2026-12-13, AG-0176 - **CI's two findings in checkpoint 12 are fixed.** The new city-separation test used `buy_4`/`buy_2` where the offer endpoint takes `buy_4_tires`/`buy_2_tires`, and an older test used Toronto as its example of a city with no offers, which stopped being true when Toronto got its demo partner; that example is now Hamilton. Frontend and log passed run 49078090676; the backend re-run on this commit can be fully green. PR #56 is open, nothing merged, no deploy, CP12 unapproved)

Updated: 2026-12-13, 04:45 EST (09:45 UTC 2026-12-13, AG-0175 - **checkpoint 12 is built and waiting on approval.** Toronto Tire Centre and its four roadmap offers are seeded as demo data beside ABC Auto, each shop holding its own intake link, and the seed still refuses production. A new backend suite proves the cities never mix - offers and prices, idempotency, separate links, public results in both package sizes, cross-city routing refused both ways, and a Toronto lead saving and filtering by city - and a new frontend test pins `/toronto` as its own page. Frontend **384 across 39 suites** green and the build compiles; the backend suite and the staging seed have not run here. Toronto is not launched; CP12 is not approved)

Updated: 2026-12-13, 04:00 EST (09:00 UTC 2026-12-13, AG-0174 - **checkpoints 9, 10 and 11 are approved and the repository says so.** Sam authorised confirming them complete if they are good to go and add value; the audit's gaps are closed and the first fully green run of the audited code measured backend **664 passed / 14 deselected**, frontend **382 across 38 suites** and a clean log gate. `CHECKPOINTS.md`, the ROADMAP status lines and paragraph, `plan.md` and the audit document now record the approval with its date and two limits: CP11's phone pass was never performed in a browser, and `REFERRAL_PAYMENT_INSTRUCTIONS` is still unset. No code changed. Next: checkpoint 12)

Updated: 2026-12-13, 03:40 EST (08:40 UTC 2026-12-13, AG-0173 - **both pull requests are merged and the Find my tire button is live.** Sam said to retarget #55 to main and merge it after #54; #54 squash-merged as `c803756` and #55 as `077aa96`. #55 was replayed onto the squashed main keeping only its two button commits, so its diff stayed four files, and the branch was force-pushed with lease. Both pull requests and both main runs are green on all three jobs. The host moved `main.a6edfb35.js` -> `main.cfa91467.js` -> **`main.ba7220bf.js`** (963,104 bytes) carrying `Find my tire` and `how-it-works-find-tire`; `/api/health` 200 at `0020`, staging, console mail. Not observed: the button rendered in a browser. CP9, CP10 and CP11 remain unapproved)

Updated: 2026-12-13, 03:00 EST (08:00 UTC 2026-12-13, AG-0172 - **both pull requests are green and waiting on Sam.** PR #54's backend re-run came back success, so the checkpoint audit is green on all three jobs. PR #55, the Find my tire button, gets no pull-request CI because the test workflow only triggers on `main`; a full manual run of the same workflow on its branch, run 49077034128, passed frontend, backend and the log gate. Nothing merged, nothing deployed, no checkpoint approved. Next action: Sam's merge word on #54, then #55 retargets to `main` and follows)

Updated: 2026-12-13, 02:40 EST (07:40 UTC 2026-12-13, AG-0171 - **the first step of "How it works" now carries a Find my tire button.** Sam asked to place one in the box numbered 01 to help the flow of a user. The step that tells a driver to describe their vehicle was the only explanation in the four-step section with no action beside it, so it now ends with the site's primary button into `/tire-match`, carrying whatever city search the driver was already reading; steps 02-04 stay explanations rather than competing actions. Frontend **382 across 38 suites** green including three new cases and `CI=false yarn build` compiles. Branch `feat/how-it-works-find-tire`, stacked on the checkpoint audit branch, not merged, nothing deployed)

Updated: 2026-12-13, 02:25 EST (07:25 UTC 2026-12-13, AG-0170 - **the quote payload's allow-list needed the vehicle key.** CI on AG-0169 was green except one test: the exact-key guard on the public quote payload refused `vehicle`, which is the guard doing its job - a new public field cannot appear without a deliberate record. The key is now in the allow-list with its reason. Frontend and log passed that run; the backend re-run on this commit is the one that can be fully green. Nothing merged, nothing deployed, no checkpoint approved)

Updated: 2026-12-13, 02:10 EST (07:10 UTC 2026-12-13, AG-0169 - **CI's first backend run found four defects in AG-0168, and all four are fixed.** The `vehicle` field had landed in `serialize(quote)` where no lead exists, causing a NameError across roughly eighty tests plus two key errors in the new vehicle tests; it is now in `public_state` only. The new statement and location fixtures lacked the email the `ck_leads_reachable` constraint requires, the read-only route guard needed `/api/admin/installs/{install_id}/payment` declared, and the location tests assumed a named city and a non-zero planning count that the three-city review seed does not have. Frontend passed that run at 379 across 37 suites; the backend re-run is pending. Nothing merged, nothing deployed, no checkpoint approved)

Updated: 2026-12-13, 01:50 EST (06:50 UTC 2026-12-13, AG-0168 - **checkpoints 9 and 10 are audited with their gaps closed, and checkpoint 11's last two views are built.** Sam asked to double check 9 and 10 and finish 11. CP9's only gap was that a quote never named the vehicle the request stores; `public_state` now returns it and the quote page shows it. CP10's install row and fee defaults existed but the workflow did not, so the payment-status route, the Friday reconciliation view and the weekly statement generator are new; statements state that payment instructions are unconfigured rather than inventing them. CP11 gained `/admin/referrals` and `/admin/locations`, the latter keeping supplied planning estimates apart from imported prospects and active partners and displaying the 5-partner / 10-install gate as "awaiting Sam's approval" with no launch action. Frontend 379 across 37 suites green and `CI=false yarn build` compiles; backend tests did not run here, so the 28 new cases run first in CI. Nothing merged, nothing deployed, no checkpoint approved)

Updated: 2026-12-13, 01:20 EST (06:20 UTC 2026-12-13, AG-0167 - **#53 is merged and the host hides the review bar unless a reviewer asks.** Sam said "merge pr 53"; `fix/staging-review-bar` merged as `617724f` with CI green on backend, frontend and the log gate, and Railway's bundle moved `main.f1dbe030.js` -> `main.a6edfb35.js` (948,305 bytes) carrying `t4t.review-tools`, the storage key the new `?review=1` gate writes. `/api/health` 200 at `0020`, staging, console mail. Not observed: the bar rendered in a browser either way, so the audience rule rests on AG-0166's four tests and the bundle string. Next action: the AG-0160 live-shop-without-a-link bucketing is the nearest open defect; the SMTP app password is still missing)

Updated: 2026-12-13, 00:33 EST (05:33 UTC 2026-12-13, AG-0159 - **the documents agree with the repository again.** Sam asked that all logs and the repo be brought up to date. The header above named AG-0156 and the `Current baseline` named `main` at `18b90b5`; `main` is now `1ec0c21`, carrying AG-0157's record corrections and AG-0158's claims cleanup, and both now say so. The Railway section still named bundle `main.c3df639e.js`; the host serves `main.2bc4b228.js`, measured again for this pass, with `/api/health` 200 at `0020`, staging, console mail. Four Status Snapshot bullets in `AGENT_LOG.md` that asserted current facts - `Branch / HEAD`, `Test state`, `Migration head`, `Data state` - were days of measurements out of date and now read the measured state, with the old text kept as `(previous)`. `AGENT_PROGRESS.md` gained the narrative for AG-0144 to AG-0158. No code, no test re-run, no migration, no deploy)

Updated: 2026-12-13, 00:20 EST (05:20 UTC 2026-12-13, AG-0156 - **#48 is merged and the refined checklist is served.** CI green on all three jobs; `main` `e032878`; bundle `main.980b9a6e.js` -> `main.2bc4b228.js` (945,181 bytes) carrying `Ready to receive leads`, `Not ready yet`, `gates met`, `shop-readiness` and the new email sentence, with the old email sentence at zero. `/`, `/admin/shops`, a deep shop route and `/api/health` 200; `/api/admin/shops` 401. Health `0020`, staging, console mail. **Not observed**: the checklist rendered for a real shop - no admin token here. Next action: none outstanding on feature 5; Sam may overrule the email gate)

Updated: 2026-12-13, 00:30 EST (05:30 UTC 2026-12-13, AG-0155 - **three of the four readiness gates now defer to the backend.** Still four gates; a blank address is no address, the link gate accepts an `intake_url` even if the flag lags, and the price gate repeats the shop's own `not_showing_reason`. The email gate's reason now says a phone call still reaches the shop, because `routing.send_alert` does, but the gate still blocks - recorded as a judgement Sam can overrule. Frontend **362 across 34 suites**, build compiles. Branch `upgrade/readiness-reasons` from `main` `88cdca7`, not merged, nothing deployed. Not seen in a browser. Next action: Sam's merge word)

Updated: 2026-12-13, 00:25 EST (05:25 UTC 2026-12-13, AG-0154 - **#47 is merged and the readiness check is on the host.** CI green on all three jobs; `main` `e5f0892`; served bundle `main.d74ff49a.js` -> `main.980b9a6e.js` (944,947 bytes) carrying `Ready to receive leads`, `Not ready yet` and `No price a driver can see`, with `Prices not showing` still present. Health 200 at `0020`, staging, console mail. Not observed: the authenticated screens. Next action: the gate refinements)

Updated: 2026-12-13, 00:08 EST (05:08 UTC 2026-12-13, AG-0153 - **the shop readiness check is built on a proposal, not a definition.** Feature 5 had no acceptance criteria anywhere in the repository, so it is built on four gates the API already returns and the product already needs: intake link, install capacity above zero, at least one price a driver can see, and an email. `frontend/src/lib/shopReadiness.js` holds them; `/admin/shops`'s "Next step" now falls through to them when no blocker matches, and `/admin/shops/:shopId` shows the four as a Met/Missing checklist with reasons. Frontend **358 across 34 suites**, build compiles; backend untouched and not run. Branch `build/shop-readiness` from `main` `b914f6f`, not merged, nothing deployed. Not seen in a browser. **The gate set needs Sam's word** - if his definition differs, the gate list changes and the wiring stays. Next action: Sam's review, then the merge word)

Updated: 2026-12-13, 00:55 EST (05:55 UTC 2026-12-13, AG-0152 - **the shops table is live.** PR #46 merged as `ae91e3b`; Railway serves bundle `main.d74ff49a.js`, which carries the five buckets, `Drivers see` and the no-match state, and no longer carries `Load shops`. `/admin/shops` 200, `/api/admin/shops` 401 without a token, `/api/health` 200 at `0020`, staging, console mail. Not observed: the signed-in screen with real rows. Next action: feature 5, the readiness check)

Updated: 2026-12-13, 00:40 EST (05:40 UTC 2026-12-13, AG-0151 - **the shops list is a filterable table on a branch.** `/admin/shops` was 347 full cards, about 70,000px and unfilterable; it is now one line per shop with five blocker buckets that are also filters, search, city and status selects, sortable columns, a 50-row page and only the open row editable. All existing controls kept; the list self-loads; `?shop=` still opens that shop. Frontend **352 across 33 suites**, build compiles; backend unchanged and not run. Branch `build/shops-table` from `main` `d6faf83`, not merged, nothing deployed. Not seen in a browser. Next action: Sam's review, then feature 5)

Updated: 2026-12-12, 23:12 EST (03:12 UTC 2026-12-13, AG-0142 - **#31 is merged and the host is serving it.** Sam said **Merge PR #31 and verify the live health endpoint and bundle**; it merged as `ed423b9` and Railway redeployed on its own. `/api/health` answers 200 with `migration_revision` `0020`, environment staging and the console mailbox, so no schema or mail-transport change came with it. The served bundle moved from `main.21babce4.js` to **`main.c3df639e.js`** and carries `Email it to me again`, `We emailed this quote to` and `this page is your copy`, while the release gate's `Book and release` and `arrival reference` remain - the resend shipped and the gate did not regress. `POST /api/public/quotes/{token}/resend` answers an unknown token with the product's own 404 sentence, so the route is live. `main`'s run is green: backend **633 passed / 14 deselected**, frontend **331 across 32 suites**. Not observed: a real resend, which needs a live quote and would only reach the console log while the SMTP password is missing. Next action: Sam's definition of shop readiness, then feature 5. Still missing: an SMTP app password)

Updated: 2026-12-12, 23:02 EST (03:02 UTC 2026-12-13, AG-0141 - **PR #31 is rebased and green on every job, and not merged.** Run `49058935533` on `c794be7` measured backend **633 passed / 14 deselected**, frontend **331 across 32 suites** and a clean log gate - the first execution anywhere of the branch's six email tests and its resend route, which AG-0116 could not run when it was written. The branch sits on `main` `0279797`, so the release gate, features 3 and 4 and AG-0137's date guard are under it, and its four conflicts are resolved. Merging #31 deploys, so that waits on Sam. Feature 5 still needs Sam's definition of what makes a shop ready. Still missing: an SMTP app password)

Updated: 2026-12-12, 22:24 EST (03:24 UTC 2026-12-13, AG-0140 - **the rebase's two CI failures are fixed, and both were merge defects.** The run on `9abefb0` failed once per suite: `QuotePage.test.jsx` did not parse, because the hand-merge had sliced the first character off two lines, and the backend's public-intake route assertion did not list the resend route, because that assertion arrived on `main` after this branch forked. Both corrected; the JSX is now confirmed with `@babel/parser` rather than by eye. Backend was otherwise **632 passed / 14 deselected** and frontend **306 passed** with one suite failing to parse, so the six email tests had never run. Neither suite runs in this sandbox. The green run on the fix is still pending. Next action: read it, then Sam's merge word on #31. Still missing: an SMTP app password)

Updated: 2026-12-12, 22:06 EST (03:06 UTC 2026-12-13, AG-0139 - **PR #31 is rebased onto `main`, and CI is the measurement.** Sam asked for `feat/quote-email-resend` - §12e slice 2, the quote page saying what happened to the email and offering a resend - to be rebased and its backend suite made green. The branch forked at `8674e30`, before the release gate and AG-0137's date guard, so the rebase brought four conflicts: `quotes.py` kept the branch's `_deliver_link` composer because it builds the same message `send_link` built inline, `QuotePage.test.jsx` kept both sides' tests, and the two coordination documents took `main`'s side. The branch's own log entry reused id AG-0116, already the release-gate entry, so it was dropped and AG-0139 is the slice's record. The new date guard caught the resend suite's one pinned appointment, which is now computed. **Neither suite ran here** - no PostgreSQL, no backend requirements, no `yarn` - so `py_compile`, a direct guard run and the log gate are the local measurements, and the branch's CI run decides the rest. The branch was force-pushed with lease because a rebase rewrites it; `main` was never force-pushed, and nothing was merged, deployed or migrated. Next action: read that CI result, then Sam's merge word on #31. Still missing: an SMTP app password)

Updated: 2026-12-12, 21:48 EST (02:48 UTC 2026-12-13, AG-0138 - **the date guard is merged and `main` is green with it.** PR #38 merged as `7d881ce`; that run was the first time the guard tests ran under pytest instead of a direct `python3` import, and they passed. **`main` at `7d881ce` is green: backend 620 passed / 14 deselected (the 618 of AG-0136 plus the two guard tests), frontend 325 across 32 suites, log gate clean, all three jobs success.** Test-only, so the deployed bundle is unchanged and nothing was deployed or migrated. **Blocker for the roadmap: feature 5, the shop readiness check, has no written acceptance criteria in the repository** - `docs/ADMIN_DESK_UI_PLAN.md` names it and `ROADMAP.md` lists it among the five approved features, but neither defines what it measures, what it shows, or when a shop counts as ready. Building it without that would invent the product definition, which the non-negotiables forbid. PR #31 (`feat/quote-email-resend`) is still conflicting with `main`. Next action: Sam's definition of the shop readiness check, then build feature 5. Still missing: an SMTP app password.

Updated: 2026-12-12, 21:44 EST (02:44 UTC 2026-12-13, AG-0137 - **a date literal in the tests must now say why it is safe to pin.** `main` was green but nothing stopped the next test hardcoding an appointment the way seven did before AG-0134. New `backend/tests/test_no_unmarked_fixed_dates.py` scans every `test_*.py` and fails on any quoted ISO-8601 date-time without a `# fixed date: <why>` marker on the same line. A blanket ban was rejected after inspection: the suite pins dates legitimately in three ways - the past appointment `test_a_past_appointment_is_refused` needs, the pure-function clock inputs in the checkpoint 9 and 10 tests, and the offer validity windows in `test_offers.py` - so the rule asks for a stated reason instead of forbidding the value. The one legitimately pinned literal gained its marker. Both guard tests pass when executed directly under `python3` and the scan reports 0 unmarked offenders; **pytest and the backend suite cannot run in this sandbox**, so the branch is unverified under CI until its run reports. On branch `build/no-expiring-dates-guard`, unmerged. No product code, no deploy, no migration. Next action: merge this PR when green, then feature 5, the shop readiness check, which has no written acceptance criteria anywhere in the repository and needs Sam's definition of ready. Still missing: an SMTP app password.

Updated: 2026-12-12, 21:39 EST (02:39 UTC 2026-12-13, AG-0136 - **both test fixes are merged and `main` is green.** PR #37 (`fix/stale-test-appointments`) merged as `43591c9`, which turned the two permanently-red `test_checkpoint8_quote_booking` tests green; its run then left exactly one failure, the `test_checkpoint9_shop_reply` mixed-zone date comparison. PR #36 (`fix/shop-reply-date-zone`) was merged up to `main`, its log entry renumbered `AG-0134` to `AG-0135` to clear the id collision, and pushed; its run `48911881673` passed all three jobs at 01:18 UTC, inside the 01:00-05:00 UTC window the old assertion failed in, which is the end-to-end proof AG-0135 could not obtain on its own. It then merged as `ea1e993`. **`main`'s run `49057375127` at 02:38 UTC, in the same evening window, is green: backend 618 passed / 14 deselected, frontend 325 across 32 suites, log gate clean, all three jobs success.** Both merges were test-only, so the deployed bundle is unchanged and nothing was deployed or migrated. Still open: no lint rule stops a future test hardcoding a date, which is the durable fix for this class of failure. Next action: feature 5, the shop readiness check, the last of the five in the Admin Desk Relay Patch. Still missing: an SMTP app password.

Updated: 2026-12-11, 08:14 EST (01:14 UTC 2026-12-12, AG-0134 - **the appointment stamps are computed, so the two permanently-red tests stop expiring.** `main` at `fe3bdc5` was red on two `test_checkpoint8_quote_booking` tests because the shared helper defaulted to `appointment="2026-12-11T09:30:00"`, a date that has now passed, and one test asserted that exact stamp. Branch `fix/stale-test-appointments` replaces every hardcoded `2026-12-11` appointment stamp with a value computed from the current time by a new helper, `backend/tests/appointments.py` (`at()` returns a UTC datetime two days ahead at 09:30; `iso()` its naive ISO string), and gives `test_checkpoint8_quote_booking.py` one `APPOINTMENT` constant shared by the helper default and the payload assertion. The same substitution covers the four other files AG-0133 named as rot waiting for its date - availability, quote_notify, quote_link and metrics - including a `datetime(2026, 12, 11, 14, 30)` literal in quote_notify. Product code was not touched: refusing a past appointment is correct. **No test was run locally** - this sandbox has no PostgreSQL server and no backend requirements installed - so the branch is unverified here and the CI backend job is the measurement; the expected result is 618 passed / 14 deselected, and that is an expectation, not an observation. No merge, no deploy, no migration. Known: `fix/shop-reply-date-zone` (PR #36) already uses the id `AG-0134` in its unmerged log and will need to renumber when it rebases. Next action: read the CI result on this branch, merge if the backend job is green, then the shop-reply zone comparison. Still missing: an SMTP app password.

Updated: 2026-12-11, 07:30 EST (12:30 UTC, AG-0135 - **the shop reply date assertion reads one clock now, on a branch.** Sam asked for the Toronto-versus-UTC comparison to be fixed. It was the whole of that test's failure: `appointment_at` is stored Toronto-aware by `shop_reply.resolve_window`, `shop_confirmed_at` is stamped in UTC by `routing._now()`, and taking each `.date()` in its own zone compared a Toronto date against a UTC date, so through the Toronto evening the UTC date had already rolled to the local tomorrow, both sides were equal, and `>` was false. Both sides now pass through a `_shop_clock` helper that reads them in the shop's zone and treats a naive value as UTC; the assertion still requires the appointment to fall on a later day than the confirmation. **The PR's own CI run cannot prove the fix**: it ran at 12:08 UTC, the Toronto morning, where the old assertion passed too - it came back 2 failed, 616 passed, with the shop reply test green and only AG-0133's pre-existing hardcoded-date pair red. The discriminator is a direct evaluation of the real `resolve_window`: at `2026-12-11T03:53Z` it produces an appointment of `2026-12-11T09:00-05:00` against a confirmation dated `2026-12-10` on the shop's clock, so the old comparison gives `2026-12-11 > 2026-12-11` -> False, which is the exact assertion text in the CI failure, and the new one gives `2026-12-11 > 2026-12-10` -> True; at 12:00Z both give True. So it holds where it used to fail and is unchanged where it used to pass. **No CI run has exercised it in the broken hours**; one between 01:00 and 05:00 UTC would confirm it end to end. Test-only, no product code, and the checkpoint 8 hardcoded `2026-12-11T09:30` dates are deliberately untouched - they are the pair still failing in CI and will redden `main` from 09:30 UTC today. PR #36 sits on `fix/shop-reply-date-zone`, unmerged; merging needs Sam's word. Next action: Sam's word on #36, then those checkpoint 8 dates, then feature 5, the readiness check. Still missing: an SMTP app password.

Updated: 2026-12-11, 07:20 EST (12:20 UTC, AG-0133 - **the zone diagnosis held, and a worse failure was waiting behind it.** AG-0132's own push made `main`'s suite run at 12:00 UTC, an hour the three previous runs had not covered, and it came back **2 failed, 616 passed, 14 deselected**. **AG-0132's diagnosis is therefore observed and not just read**: `test_checkpoint9_shop_reply`'s date test, red on every run from 03:37 to 04:14 UTC, **passed** in the Toronto morning, which is exactly what the UTC-versus-Toronto comparison predicted. But two different tests failed instead, and they are the worse problem: `test_checkpoint8_quote_booking.py`'s `test_an_accepted_quote_unlocks_the_booking` fails with "That appointment is in the past" and `test_the_booking_carries_the_appointment_and_the_price` fails on its event list, both because the helper `ask_and_confirm` defaults `appointment="2026-12-11T09:30:00"` and one of them asserts the booking carries that exact stamp. The date has arrived, the product correctly refuses to book a past appointment, and **these two do not heal with the hour - they are permanently red from 2026-12-11 09:30 UTC on**, where the shop-reply failure was only ever hourly. Searching for the pattern rather than fixing only what CI shouted about, the hardcoded `2026-12-1x` stamp appears **7 times across 5 test files** - the two booking tests, `test_checkpoint8_availability.py`, `test_checkpoint8_quote_notify.py`, `test_checkpoint8_quote_link.py` and `test_checkpoint12_metrics.py` - so the rest are the same rot waiting for its date. This sharpens AG-0132, which said the recent runs had all failed on one test: there are **two distinct pre-existing failure modes**, one hourly and one now permanent. Neither is fixed here, because both are code changes and this slice was asked to update the repository and logs. A permanently red `main` is what teaches the next agent to ignore CI, so it is the most actionable thing in the log. Next action: compute the appointment rather than hardcoding it, and compare both sides of the shop-reply assertion in one zone; then feature 5, the readiness check. Still missing: an SMTP app password.

Updated: 2026-12-11, 07:05 EST (12:05 UTC, AG-0132 - **the clone is already in sync, and the test `main` keeps failing on is wrong, not the product.** Nothing needed updating in the repository itself: `main` at `20972d1` equals `origin/main`, the tree is clean, and there is nothing to pull. The host still serves AG-0131's build - `/api/health` 200, page references `main.21babce4.js`, `/admin/missed-demand` 200 - so nothing has been deployed over it. Two pull requests are open and neither is from this line of work: #31 (`feat/quote-email-resend`) and #30 (`review/ag-0116`, marked measurement-only and not for merge); both were left alone. `main`'s three most recent push runs all failed on the same single test, and this slice traced it rather than re-recording it: `shop_reply.resolve_window` returns a **Toronto-aware** instant (tomorrow 09:00, `America/Toronto`), `routing._now()` stamps `shop_confirmed_at` in **UTC**, and the assertion compares `appointment_at.date()` against `shop_confirmed_at.date()` - a Toronto date against a UTC date. Between 20:00 and midnight in Toronto the UTC date has already rolled to the local tomorrow, so both sides are equal and `>` fails, which is precisely when the failures appear. **The product is right; the test is wrong**, and this corrects the wording of AG-0130 and AG-0131, which called it a defect without naming the zone mismatch. It is recorded, **not fixed** - fixing it is a code change and this slice was asked to update the repository and logs. Until then `main` goes red for part of every day, masking real regressions in that window. Next action: compare both sides in one zone, then feature 5, the readiness check. Still missing: an SMTP app password, so mail remains console-only.

Updated: 2026-12-10, 23:15 EST (04:15 UTC 2026-12-11, AG-0131 - **feature 4 is merged and live, and the bundle proves it.** Sam said **Merge PR #35 and deploy it to Railway**, so `build/missed-demand` merged as `1d2e86a` and Railway rebuilt. The served bundle moved `main.1fc0c338.js` -> **`main.21babce4.js`** (923,977 bytes) and carries the new screen's own copy - "Missed demand" twice, "No tracking, no estimates, and no driver contact on this screen.", "City (blank = all)" - while feature 2's pipeline copy and feature 3's "All shops" are still there, so the shipped build is this slice on top of the last one. A **502** window on `/api/health` and the page at check 3 of 9, then 200s from check 4, is Railway's container swap at a time matching the merge; that is circumstantial and the entry does not claim more. Afterwards `/api/health` is 200 at `0020`, `staging`, console mail; `/`, `/admin/shops`, `/admin/pipeline`, `/admin/missed-demand` and a deep link under it are 200; `/api/admin/missed-demand`, `/api/admin/shops`, `/api/admin/pipeline` and `/api/admin/leads` are 401, so the new admin route exists and is gated; and `GET /` still answers `no-cache, must-revalidate`, so AG-0118's cache fix holds. **Not observed**: no authenticated payload was read - no admin token in this session, and minting one is a write nobody asked for - so the counts, the gap list and the one-sentence summary rest on the tests and the bundle strings, not a host response; no deployment id or commit sha was read from Railway either. The merge carried no migration, so the host stays at `0020`. The merged tree's own run is **1 failed, 617 passed, 14 deselected** - the single failure is the pre-existing `test_checkpoint9_shop_reply` date assertion, and the passed count rose from `main`'s 601 to 617 because feature 4's sixteen tests now run there, so the merge introduced no new failure. `main` is therefore still red at this hour of the day, on a real defect in that test that is recorded and not fixed. Next action: feature 5, the shop readiness check, the last of the five. Still missing: an SMTP app password, so mail remains console-only.

Updated: 2026-12-10, 22:55 EST (03:55 UTC 2026-12-11, AG-0130 - **feature 4's backend tests have now run against a database, and three of them were wrong.** AG-0129 left the 16 new tests unexecuted because this sandbox has no PostgreSQL and no way to install one; CI's backend job runs the suite on a PostgreSQL 16 service after migrations to `0020` and the seed, so its first run was the real one, and it came back **4 failed, 614 passed, 14 deselected**. **Three of those failures were in the tests, not the product**: three tests asserted a size is covered by calling `row_for()`, which needs a city row, but the report deliberately omits a city whose every size is covered - an empty gap list is not worth a row. They now read the gaps through a `gap_sizes()` helper that returns an empty list, which is exactly what a covered size looks like, and `backend/missed_demand.py` was not touched, because the omission is the intended behaviour. The fourth failure is neither mine nor new - `test_checkpoint9_shop_reply`'s appointment date assertion compares UTC dates and fails at this hour of the day, and `main`'s own run failed on that same test with 1 failed, 601 passed. After the correction the re-run is **1 failed, 617 passed, 14 deselected** - only that pre-existing assertion, with the three corrected tests green - and frontend CI passed unchanged at 325 across 32 suites. `SKIP_AGENT_LOG=1` was used on `d35212e` because the pre-commit guard refuses changed build files without a log entry and an entry written before the re-run could not have stated its result; that is now recorded in AG-0130. Nothing merged, nothing deployed, no migration, hosted Supabase untouched - merging PR #35 is what deploys and it waits on Sam's word. Next action: Sam's merge word, then feature 5, the shop readiness check. Still missing: an SMTP app password.

Updated: 2026-12-10, 22:50 EST (03:50 UTC 2026-12-11, AG-0129 - **feature 4, the missed-demand signal, sits on a branch, not deployed.** The desk could say what one shop was missing and where drivers were waiting for a shop to exist, but not where drivers asked for a size nobody in their city sells. `backend/missed_demand.py` counts that from `leads`: per city and size, drivers who asked in the window, requests that ended without an install, and requests still open - with a size served only by an active, this-week-confirmed, non-demo price behind a shop that passes the visibility gate. The two figures are never added together. `GET /api/admin/missed-demand` is read-only, bounded to 1-365 days, and carries no contact detail; `/admin/missed-demand` renders it, linked after "Shops to call". **Frontend 325 across 32 suites pass and the production build compiles; the backend's 16 new tests were not run** - this sandbox has no PostgreSQL and no way to install one, so they are `py_compile`-checked only, and that is the risk this slice leaves. No schema change, no migration, hosted Supabase untouched. Next action: run that suite where a database exists, then Sam's merge word; then feature 5. Still missing: an SMTP app password.

Updated: 2026-12-11, 00:40 EST (05:40 UTC, AG-0128 - **the test fix is merged and deployed, and the bundle is honestly unchanged.** Sam said **Merge PR #34 and deploy it to Railway**; `fix/shop-page-tests` merged as `ca58ae7` and Railway rebuilt. A test-only change ships no browser bytes, so the served bundle stayed `main.1fc0c338.js` throughout and proves nothing either way - the verification here is weaker than AG-0126's, and the entry says so. What the host showed: a **502** window on `/` and `/api/health` at check 3 of 9, then 200s, which is Railway's container swap at a time matching the merge. Afterwards health is 200 at `0020`, `staging`, console mail; `/`, `/admin/shops` and `/admin/shops/<uuid>` are 200; `/api/admin/shops/<uuid>` and `/api/admin/pipeline` are 401; the bundle still carries "All shops", so the page from AG-0126 is still served. No deployment id or commit sha was read from Railway - this session has no Railway access. The merge carried no migration. **Tests not run** in this slice; the ones it carries were run in AG-0127 (8 backend, 13 frontend, at `0020`), and `main` now agrees with them, so those false failures cannot mislead the next session. Next action: feature 4, the missed-demand signal, then 5. Still missing: an SMTP app password.

Updated: 2026-12-11, 00:10 EST (05:10 UTC, AG-0127 - **the shop page tests ran, and two of them were wrong.** Sam asked for them to be run in an environment with a database and yarn, so one was built here: local PostgreSQL 18.7 on 5432, `pip install -r requirements.txt`, and `corepack yarn@1.22.22 install --frozen-lockfile` (`yarn` itself is still not on PATH; the corepack form is the working one, as `README.md` records). Migrations ran to **`0020`** and `python seed.py` added the 45-city directory - local only, the hosted Supabase project was not touched. **The first run failed 2 of 8, and both failures were in the tests themselves**: one asserted `asks_sent == 3` while building two asked leads, the other omitted the `NOT NULL` `statement_week_start` on an install. Both corrected; no product code changed. After the fix: `tests/test_checkpoint11_shop_page.py` **8 passed in 0.92s**, and `AdminShopPage AdminShopsPage` **2 suites, 13 tests passed**. Feature 2's tests, unrun since AG-0122, also ran: **7 passed** and **2 suites, 6 tests passed**, so that risk is closed too. The full suites were not run, so the 20 pre-existing backend failures are neither confirmed nor cleared. The fixes sit on `fix/shop-page-tests`, **not merged**, which is test-only and leaves the deployed build unchanged. Next action: Sam's word on merging the test fix; then feature 4, then 5. Still missing: an SMTP app password.

Updated: 2026-12-10, 23:45 EST (04:45 UTC 2026-12-11, AG-0126 - **the shop page is merged and live.** Sam said **Merge PR #33 and deploy it to Railway**; `build/shop-page` merged as `477d3b6` and Railway rebuilt. The served bundle moved `main.31798156.js` -> **`main.1fc0c338.js`** and carries "All shops" and "Nothing has happened with this shop yet", so the page is the shipped build; feature 2's pipeline copy is still there. `/api/admin/shops/<uuid>` answers **401** where AG-0125 measured **404**, so the endpoint exists and is gated, and `/admin/shops/<uuid>` answers **200**, so the SPA route resolves. `/api/health` is 200 at `0020`, `staging`, console mail; the merge carried no migration. **Not observed**: no authenticated shop payload was read - no admin token here, and minting one is a write nobody asked for - so the counts, open requests, prices and trail rest on the tests and the bundle strings. **Tests not run** in this slice, and feature 3's suites have never been executed in this clone (no `DATABASE_URL`, no backend dependencies, no `yarn`); that risk is now on `main`. Next action: feature 4, the missed-demand signal, then 5. Still missing: an SMTP app password.

Updated: 2026-12-10, 23:05 EST (04:05 UTC 2026-12-11, AG-0124 - **one page per shop sits on a branch, not deployed.** Feature 3 of the approved Admin Desk Relay Patch, on `build/shop-page` from `main` `5a0a3f4`. The supply list says what a shop has live; it never said what a shop has done, so a shop's record had to be rebuilt from memory a lead at a time. `GET /api/admin/shops/{shop_id}` returns the list's own row plus `history` - six counts, the open requests the shop holds, the last ten prices it stood behind and its activity trail - and `/admin/shops/:shopId` renders it, linked from every card on the Shops screen. Each count is defined beside the query that makes it in `backend/shop_history.py`: an ask is a lead **currently** assigned with an ask timestamp, so a lead that moves shop leaves the count; a price stays with the shop that stood behind it; an expired price is sent and not accepted; a no-show never merges into an install; and the trail follows the lead, so one request never splits between two shops. Read-only: capacity and status keep their one control on the list, and an open request links to the lead's own panel because a lead is edited in one place. **Tests not run** - no `DATABASE_URL`, no backend dependencies, no `yarn` in this clone, so only `py_compile` and esbuild parsing were checked; the commit says so. Nothing merged, nothing deployed, no migration, hosted Supabase untouched. Next action: Sam's merge word, then the live checks against `t4.up.railway.app`; then features 4 and 5. Still missing: an SMTP app password.

Updated: 2026-12-10, 22:50 EST (03:50 UTC 2026-12-11, AG-0123 - **the pipeline board is merged and live.** Sam said **Merge PR #32 and deploy it to Railway**; `build/desk-pipeline` merged as `d59e301` and Railway rebuilt. The served bundle moved `main.2a204f89.js` -> **`main.31798156.js`** and carries "Every request in the stage it stands in" and `pipeline-card`, so the board is the shipped build. `/api/admin/pipeline` answers **401** without a token (present and gated) and `/admin/pipeline` answers **200** (the SPA route is served); one 502 window during the swap, then `/api/health` 200 at `0020`, `staging`, console mail. The merge carried no migration. **Not observed**: no authenticated board payload was read - no admin token in this session - and the branch's tests were never executed (no `DATABASE_URL`, no backend dependencies, no `yarn`); only compilation and JSX parsing were checked. Next action: feature 3 of the patch, one page per shop, then 4 and 5. Still missing: an SMTP app password.

Updated: 2026-12-10, 22:05 EST (03:05 UTC 2026-12-11, AG-0122 - **the desk has a pipeline board on a branch.** Feature 2 of the approved Admin Desk Relay Patch: `backend/pipeline.py` buckets every request by its own `status` - New, Matched, Quoted, Booked, Came in, Lost, Needs a look - oldest first, with a measured age per card, a count per column and the age of the oldest card in it. `GET /api/admin/pipeline` is read-only and returns no contact detail, so the board can sit on a second screen; a card links to the lead's own panel, because a lead is still edited in one place. `AdminPipelinePage.jsx` renders seven horizontally scrolling columns; the nav gains "Pipeline" after "Today". `docs/ADMIN_DESK_UI_PLAN.md` plans the rest: an offers table replacing the 18,750px card list, a Today priority strip, a two-pane requests screen, shop grouping, three shop-hub moves and a prospects call list. Branch `build/desk-pipeline` from `main` `d994589`; **not merged, not deployed**, no migration. **Tests not run**: no `DATABASE_URL`, no backend dependencies and no `yarn` in this clone, so only `py_compile` and the log contract ran. Next action: run the backend pipeline tests and the two frontend suites where dependencies exist, then merge on Sam's word; then feature 3, one page per shop. Still missing: an SMTP app password.

Updated: 2026-12-10, 21:35 EST (02:35 UTC 2026-12-11, AG-0121 - **the shop-name rule is live.** Sam answered the deploy question with **Merge and deploy now**; `fix/shop-name-rule` merged as `d994589` and Railway rebuilt the image. Evidence on the host: the served bundle moved `main.6bb391ae.js` -> `main.2a204f89.js` and carries "are sent as soon as we book your visit" and "The address and phone for", while the superseded "once your visit is booked" counts 0 - so the live build is the name-visible, street-withheld rule. `/` and the bundle keep their cache headers from AG-0118, and `/api/health` is 200 at `0020` with the console mailbox. **A method correction worth carrying forward**: a health check cannot prove a deploy landed, because the old container keeps answering 200 until the swap; only the served bundle name changing does, and that took about 60 seconds. Not observed: no host quote payload (needs a live token), and mail is still console-only, so no driver email has ever been delivered. Tests not run in this slice (docs only); the merged tree ran backend 20 failed / 581 passed and frontend 311 across 29 suites in AG-0120. Next action: feature 2, the desk pipeline view, then 3, 4 and 5. Still missing: an SMTP app password.

Updated: 2026-12-10, 21:05 EST (02:05 UTC 2026-12-11, AG-0120 - **the release gate now protects the street, not the shop's name.** Sam delegated the open question from AG-0116/AG-0119 with "proceed with which you think is best for the projects progress". Both options put to him were wrong: the shop's name was already public on every offer card (`serialize_public_offer` returns `shop_name`, seen live in AG-0119 as the two demo Hamilton shops), so hiding it on the quote protected nothing a driver had not already been shown, and the middle rule - show the name only when the driver picked the offer - cannot be computed, because `quotes._offer()` returns "the driver's pick, else the shop's cheapest agreed set", leaving `quote.offer_id` set either way. So the shop is named from the start on both the quote page and the quote email, while the street, postal code, phone, counter contact and arrival reference stay behind `lead.released_at` and stay absent from the payload - `public_state` returns `{"name": ...}` before the release and the full shop object after it. `QuotePage.jsx` gates the address, phone, contact, reference and the accepted-panel copy on `released`, and names the shop when saying when the rest arrives. Five tests that asserted the old name-hiding were rewritten to the rule that now holds (the name is there, the street is not), and one frontend test is new. Backend **20 failed, 581 passed** - byte-for-byte the same 20 pre-existing failures as AG-0118 and AG-0119, so no regression; frontend **311 across 29 suites**; the build compiles. Branch `fix/shop-name-rule` from `main` `6b9141e`. Next action: feature 2, the desk pipeline view, then 3, 4 and 5. Still missing: an SMTP app password, so no driver email has ever actually been delivered.

Updated: 2026-12-10, 21:15 EST (02:15 UTC 2026-12-11, AG-0119 - **the cache fix is live.** Sam said **Merge and deploy now**; `fix/site-cache-headers` merged as `e07519e` and Railway redeployed. Verified: `/` and deep links answer 200 with `cache-control: no-cache, must-revalidate`, the bundle answers `public, max-age=31536000, immutable`, a stale bundle name still 404s, and `/api/health` is 200 at `0020`. A stale page now costs one reload after the fix and nothing after that. Also observed: `/` answered 502 once during the restart - Railway's window, the second reason a link sometimes needs two tries, and not fixable in this code. **Correction to AG-0118**: the ETag does not answer 304; a conditional request returns 200, so the page re-downloads 828 bytes. The fix's behaviour is unaffected, the earlier explanation was wrong. Tests not run in this slice (docs only); merged tree ran backend 20 failed / 581 passed. **The most important open question**: `offers.serialize_public_offer` returns `shop_name` - live today as the two demo Hamilton shops - which undermines the release gate for drivers arriving from an offer card; decide before features 2-5. Next action: that decision, then feature 2, the desk pipeline view. Still missing: an SMTP app password.

Updated: 2026-12-10, 20:55 EST (01:55 UTC 2026-12-11, AG-0118 - **the site needing two loads is diagnosed and fixed on a branch, not deployed.** The host served the page HTML with no `Cache-Control`, while every deploy deletes the previous bundle (`main.32e0fdbb.js` and `main.0f2dd6b0.js` both 404 today), so a browser reusing an old page asks for a script that no longer exists and the app cannot start until the page is fetched again. A 24-request burst over two minutes came back 24 x 200, so the server is not the fault. `server.py` static serving is now `mount_site`, with `no-cache, must-revalidate` on the page and `immutable` on the hashed bundle; a stale bundle name stays a 404. Backend **20 failed, 581 passed** (same 20 pre-existing failures, five new tests), frontend untouched and not run. Branch `fix/site-cache-headers` from `main` `f8d7e09` is **unmerged and undeployed** - deploying needs Sam's word under roadmap rule 18. `ROADMAP.md` now records the approved Admin Desk Relay Patch in its change log. Next action: Sam approves the deploy; then verify both headers on the host. Still missing: an SMTP app password.

Updated: 2026-12-10, 20:25 EST (01:25 UTC 2026-12-11, AG-0117 - **the release gate is merged and live at `0020`.** Sam answered "apply the patch" with **Merge into main**, after being told that merging redeploys the host and runs the migration on the hosted database. `build/admin-desk-release-gate` merged as `4ec5120` into `8674e30`; the branch is kept. `/api/health` -> 200 with `migration_revision: "0020"`, `environment: "staging"`, console mailbox; the host was `0019` before, so the additive migration demonstrably ran. The bundle is now `main.6bb391ae.js` and contains `Book and release`, `arrival reference`, `once your visit is booked` and `A shop has confirmed these tires`, with `call the shop directly` and `Book the visit` at zero - the shipped build is the gate. **Not observed**: no quote was released on the host (needs an admin token this session lacks), so the gate rests on the eight backend tests, the frontend tests and that bundle; and mail is still console-only, so no directions email has left. Tests not re-run in this slice; the merged tree ran backend 20 failed / 576 passed and frontend 310 across 29 suites in AG-0116. **Features 2-5 of the patch are still unbuilt.** Next action: feature 2, the desk pipeline view; plus Sam's decision on `offers.serialize_public_offer`'s `shop_name` and an SMTP app password.

Updated: 2026-12-10, 18:45 EST (23:45 UTC, AG-0116 - **the quote stops naming the shop until the desk books the visit.** Slice 1 of the approved Admin Desk Relay Patch lives on `build/admin-desk-release-gate`, branched from `main` `8674e30`; it is **not merged and not deployed**, and the hosted Supabase project was read-only. `quotes.public_state` returned the shop's name, street, postal code and phone before any booking, and the quote email named the shop and told the driver to call it - both are closed. `shop` is now null unless the lead is released, so the details are absent from the payload rather than hidden, and the payload gains `released`, `released_at`, `arrival_reference` and `area` (first three postal characters, null rather than a guess). `book()` is the release: it stamps `released_at`, mints a unique `T4T-` reference, emails the driver where to go and the shop a heads-up with no driver contact, and records both; a mail failure never reverses a booking. Migration `0020_the_release_gate.py` adds two nullable columns and a unique index, additively, with a rollback that drops exactly those; the local database is at `0020`, the host is still at `0019`. Backend **20 failed, 576 passed** - the same 20 pre-existing failures as before the slice, so no regression; frontend **310 across 29 suites**, build compiles. **Features 2-5 of the plan (pipeline view, one page per shop, missed-demand signal, readiness check) are not built.** Open question for Sam: `offers.serialize_public_offer` still returns `shop_name`, so a driver arriving on a specific offer card knows the shop before a quote exists. Still missing: an SMTP app password. Next action: build feature 2 on this branch, and decide on `serialize_public_offer`.

Updated: 2026-12-10, 14:40 EST (19:40 UTC, AG-0115 - **#29 is merged and the card is live on the host.**
`main` is `66bf05e`; Railway redeployed, and the host answered 502 during the restart before returning 200
with `0019`, `environment: "staging"`, console mailbox. The served bundle moved `main.0f2dd6b0.js` ->
`main.32e0fdbb.js` and carries "Your shop details", "There is no email on file" and "Check or change", so
the card is the shipped build. `GET /api/shop/<token>` carries `profile` with `has_email` false. The save
path was walked through `POST /profile`: an email flipped `has_email` true and the step 0 -> 1, clearing it
flipped it back, and the step was restored to 0 by SQL so the row is exactly as AG-0114 created it.
**Not observed**: `/api/admin/nudges/due` needs an admin token this session lacks, so the reason flip is
asserted by `nudges._reachable` and its three tests, not seen on the host. Tests not run locally (no
`DATABASE_URL`, no `node_modules`); CI was green on `e3d7a9f` before the merge. Next action: an SMTP app
password in `/admin/settings`, then **Send a test**.

Updated: 2026-12-10, 14:30 EST (19:30 UTC, AG-0114 - **the fifth shop is on the host, and the host is one
merge behind it.** The Supabase connector was connected, so `test-shop-hamilton` was written into the hosted
project with SQL matching `TEST_SHOP` field for field - non-demo, onboarding, address, phone, capacity 4,
`nudge_opt_in`, blank email, a 32-character url-safe link minted at creation - under
`on conflict (slug) do nothing`, so a re-run adds nothing and rotates nothing. The token was never printed;
copy the link from Admin -> Shops. Verified on the host: `/api/shop/<token>` **200**, `/shop/<token>` **200**,
`/api/health` `0019`, `environment: "staging"`, `email` console-only. **The walk is still not possible**: the
payload has no `profile` key, so the host serves `main` and the card from **#29** is not deployed. Also
corrects AG-0113 - the host reports `staging`, so the seed's production guard was never the blocker, the
missing `DATABASE_URL` was. Tests not run this commit (documents only; no `DATABASE_URL`, no `node_modules`).
Next action: done in AG-0115 - #29 merged as `66bf05e`.

Updated: 2026-12-10, 15:05 EST (20:05 UTC, AG-0113, superseded by AG-0114 on the host - **a shop that can actually be walked.** Every router
and every reminder skips a demo shop, so the four demo partners can never prove the hub works.
`seed.py --with-test-shop` creates one non-demo staging shop, `test-shop-hamilton` - onboarding, with an
address, a phone, a sets-a-day figure and a link minted at creation - and never prints its token. Its email
is blank on purpose: filling that line in on its own page is the first thing the hub is for. Backend
**573 passed / 14 by-design**, frontend **306 across 29 suites**. PR **#27 merged** (`d30216d`); the hub PR
is now **#29** into `main`, with this as its third commit. Run against the hosted database by AG-0114.

Updated: 2026-12-10, 14:35 EST (19:35 UTC, AG-0112 - **the hub card was walked in a browser and corrected.**
Three defects the tests could not see: the "Check or change" control wrapped under its own text, the closed
card repeated the visibility sentence already printed above it instead of naming the line to fix, and the
"Saved" confirmation vanished because saving reloads the view and unloads the card - the message now goes to
the page's notice, which stays. A blank phone number no longer opens the form, because a missing phone hides
nothing; the field is still editable under "Check or change". Branch `feature/shop-hub`, stacked on the
still-unmerged #27. Backend **570 passed / 14 by-design**, frontend **306 across 29 suites**, build compiles.

Updated: 2026-12-10, 13:58 EST (18:58 UTC, AG-0111 - **the shop's details now live on the page the shop
already opens.** `GET /api/shop/<token>` carries `profile`, and `ShopPage.jsx` renders a "Your shop details"
card directly above the price sections: closed to one line when nothing is missing, open with the specific
sentence when a line is what hides every price, posting only the fields that changed to the same endpoint
the wizard already uses. `docs/SHOP_HUB.md` makes the principle binding - no email may carry the only copy
of anything; the hub is the base and a notification only points at it. Backend **570 passed / 14 by-design**,
frontend **305 across 29 suites**, build compiles. Two PRs open and stacked: **#27** (`can_deliver` honesty,
one line) and this slice on top of it.

Updated: 2026-12-10, 12:55 EST (17:55 UTC, AG-0105 - **PR #23 and #22 are merged and on `main`.** `main`
is `cf7d1ac`: the access portal now commits its writes (a link, its email row and any desk session survive
the request that made them), and the public site carries the two entry points - a "Shops and desk staff"
band under Locations, the same two links in the footer of every page, and `?mode=` deep links into
`/access`. The host answers `/api/health` `0018` (neither PR carried a migration) and
`POST /api/access/admin` mints instead of failing. Migration `0019` (RLS on the five tables `0012`
predates) is on `chore/rls-guard-0019`, PR **#24**, waiting)

Updated: 2026-12-10, 13:25 EST (18:25 UTC, AG-0109 - **the nudge run is armed and green, and the live
link row is proved.** Sam said yes, so `ADMIN_BASE_URL` (`https://t4.up.railway.app`) and
`SCHEDULER_TOKEN` are repository secrets; the "Daily nudges" scheduler account was re-keyed once rather
than duplicated, and run `48613181309` succeeded in 10s where `48572163327` had failed at "Check the run is
armed". `select count(*) from access_links` on the Supabase project returns **1** with one
`email_messages` row, which is the live proof AG-0107 could not make. The hosted project still reports
`rowsecurity = false` on the same five tables and `/api/health` still reports `0018` with
`email: {"transport": "console", "delivers": false}`. On `feat/email-provider-presets` (stacked on
`chore/rls-guard-0019`, PR #24): a provider picker and a `providers` endpoint for the mailbox,
`email` readiness on `/api/health`, and `docs/EMAIL_SETUP.md`. Backend **565 passed / 14 by-design**,
frontend **301 across 29 suites**, build compiles. Still missing: an SMTP credential, and an address on
all four demo shops)

Updated: 2026-12-10, 14:05 EST (19:05 UTC, AG-0110 - **#24 and #26 are merged and deployed.** `main` is
`8e4f91f`; `/api/health` on the host reports `0019` and `"email": {"transport": "console", "delivers":
false}`; `pg_tables` on Supabase reads `rowsecurity = true` for `access_links`, `admin_sessions`,
`email_messages`, `email_settings` and `shop_nudges` (only `alembic_version` is open, as designed). The
four demo shops carry addresses, `email_settings` row 1 points `public_app_url` at the live host, and
`can_deliver()` no longer claims delivery for a host with no password. Backend **568 passed / 14
by-design**, frontend **301 across 29 suites**, build compiles. The one missing piece for mail is a Google
app password)

Updated (previous, AG-0104): 2026-12-10, 12:52 EST (17:52 UTC, AG-0104 - the RLS gap closed. Six tables in `public` had
`rowsecurity = false`: `access_links`, `admin_sessions`, `email_messages`, `email_settings`, `shop_nudges`
and `alembic_version`. The first five are application data, and two of them hold hashes of live
sign-in links and live desk sessions, readable with the anon key - the exact defect `0012` closed and
`0015` to `0018` reopened by adding tables after it. Migration **`0019`** turns RLS on for those five,
creates no policies (same reasoning as `0012`: table owner bypasses, anon gets nothing), and
`backend/tests/test_rls_guard.py` now reads `pg_tables` and fails the suite if any table but
`alembic_version` is open, so `0020` cannot repeat it quietly. Local database at `0019`; host still `0018`
until PR **#24** merges. Backend 536 passed / 42 failed - the same 42 local-data failures as before,
plus the two new passes)

Updated (previous, AG-0102): 2026-12-10, 12:35 EST (AG-0102 - the access portal was writing nothing. `db.get_session` closes
without committing and `/api/access/*` never called `session.commit()`, so every minted link, its email
row and any admin session were rolled back when the request closed: on the host `POST
/api/access/admin` answered "check the log" while `access_links` stayed at 0 rows, and a token-authenticated
`GET /api/admin/me` left `admin_users.last_seen_at` null. Fixed in three places plus a regression test that
runs the route on its own session and reads the row back on another connection. Separately, the first owner
account now exists on the host (Sam, atireok@gmail.com, role `owner`, created directly in Supabase), so
`/api/access/state` answers `accounts: 1, desk_open: true`, that account's token is the way into `/admin`,
and the shared `ADMIN_TOKEN` bootstrap window is closed unless `ADMIN_ALLOW_SHARED_TOKEN` is set. Two PRs are
open and neither is merged: **#22** (AG-0101, entry links on the landing page and footer, frontend 299 tests
across 29 suites) and **#23** (AG-0102, this fix, backend `access_portal` 12 passed, full suite 534/42 the
same 42 that fail on an untouched tree here). `main` has not moved: `3d77eee`. Still missing for a real
sign-in on the host: SMTP (`can_email: false`, transport `console`) and an email on any of the 4 shops)

Updated (previous, AG-0099): 2026-12-09, 15:35 EST (AG-0099 - PR triage on Sam's "merge only those pr that are in scope". One PR
was open, #4, and it was closed rather than merged: 135 commits behind, the old offers shape, and its
premise already true on `main`, so merging it would move backwards. **No PR and no branch but `main` is
open.** `ROADMAP.md` gained §12e, the next three slices in order: make one hosted shop reachable (set an
email, configure the mailbox, walk ask -> reply -> receipt), give the quote page its "we emailed you" and
resend, then a paste-a-list intake for shops. No code changed, nothing deployed)

Updated (previous, AG-0097): 2026-12-09, 14:40 EST (AG-0097 - PR #21 **merged** as `2f18a5d` and deployed: the host serves
`main.71a56baf.js` with the new change-price copy, so the self-publish band there is 20% with a $25 floor
and a $300 ceiling (AG-0096). `/api/health` reports `0018`. Main is at this commit. Still blocking a hosted
walkthrough: no shop on the host has an email address, and the desk key is not in this session)

Updated (previous): 2026-12-09, 14:50 EST (AG-0096 - Sam: "if the 30 % doesn't make sense set logical parameters".
It did not: one percentage polices a $99 pair by a rounding and lets a $1,200 set promise $360 unread. The
self-publish band is now 20% with a $25 floor and a $300 ceiling (`intake.inside_publish_band`), with the
sentences that describe it aligned. Backend 561 passed / 14 by-design, frontend 293 across 28 suites,
build compiles. On `build/price-band`, PR #21, no migration; **awaiting Sam's word to merge**)

Updated (previous): 2026-12-09, 14:05 EST (AG-0095 - PR #20 **merged** as `4054c34` on Sam's "Yes, merge #20" and
deployed: the host serves `main.17c60a78.js`, which carries the honest copy, and `/api/health` reports
`0018`. Main is at this commit. AG-0094 before it walked the onboarded shop's prices page - confirm, small
change, big jump, pause, add a size - and fixed the two sentences it found. Still blocking a hosted
walkthrough: no shop on the host has an email address, and the desk key is not in this session)

Updated (previous): 2026-12-09, 14:20 EST (AG-0094 - the onboarded shop's prices page walked in a browser: confirm,
small change, big jump, pause, add a size, all behaving. Two false sentences fixed on that page - the
"showing to drivers" line no longer claims showing when nothing is confirmed this week, and the
change-price helper now says a small change publishes itself while a big jump is checked. Front-end copy
only, no migration. Backend 559 passed / 14 by-design, frontend 293 across 28 suites, build compiles.
Still blocking a hosted walkthrough: no shop on the host has an email address, and the desk key is not in
this session)

Updated (previous): 2026-12-09, 14:10 EST (AG-0092 - the shop's own journey walked end to end in one test and in a
browser, which found three silences: a shop's **first price never went live** (`has_live_price` read a
stale `shop.offers`), a finished shop kept its "you haven't finished setting up" banner (the beats never
wrote step 5), and an opening price carried no tire type so a driver filtering by type never matched it.
All three fixed with tests. Backend 559 passed / 14 by-design, frontend 291 across 28 suites, build
compiles. The host is at `0018` and still cannot email any shop - none of its four has an address)

Updated (previous): 2026-12-09, 19:30 EST (AG-0090 - the relay walked end to end in one test, and the
mailbox made a screen: `email_settings`, migration `0018`, three owner-only routes and `/admin/settings`.
Hosted project re-measured read-only at `0017`, and **none of its four shops has an email address**, so
no ask can be emailed there yet)

Updated (previous): 2026-12-09, 18:40 EST (AG-0089 - Slice A of `RELAY_AUTOMATION_PLAN.md`. The recheck now has
its own row at the top of Today and a "gone" answer now carries real alternatives; no migration, no route
added, nothing deployed. On `build/slice-a`, awaiting review)

Updated (previous): 2026-12-09, 12:50 EST (AG-0088 - PR #16 merged as `ca1e8c9` on Sam's "Merge it now". The access
portal is **deployed**: the host reports `migration_revision: "0017"`, `/access` serves 200, and
`/api/access/state` answers `can_email: false, transport: console, accounts: 0, desk_open: false`. One
sentence corrected so an unissued token is told apart from a spent one. The portal cannot actually email
until SMTP is set, and there are still no owner accounts - `ADMIN_TOKEN` is the only key)

## Latest state (2026-12-10, AG-0102) - the portal answers, and the answer was the only thing it made

Three things came out of finishing the first owner account, and only the first was the plan.

- **The sign-in portal wrote nothing.** `POST /api/access/admin` and `/shop` answered 200 with the
  "preview: check the log" sentence, `POST /api/access/verify` answered 200 and set a cookie, and none of
  it survived the request: `access_links` was still empty on the host and `admin_users.last_seen_at` was
  still null. `db.get_session` closes the session without committing, and `access_api` never committed -
  every other router does. Three commits and one test later, a link outlives the request that minted it,
  which is the whole premise of an emailed link.
- **The band on the landing page points at that portal.** `feature/home-signin-links` (PR **#22**) adds
  "Shops and desk staff" under Locations with two pills, a footer nav item on every page, and
  `?mode=shop|desk` so `/access` opens on the side the visitor already chose. The desk tab says plainly
  when a deployment has no desk account instead of offering a door that cannot open.
- **The first owner exists on the host.** Sam (`atireok@gmail.com`, role `owner`) created directly in
  Supabase, verified against `/api/admin/me` on the live host. That closes the bootstrap window: the
  shared `ADMIN_TOKEN` no longer signs anyone in there unless `ADMIN_ALLOW_SHARED_TOKEN` is set.

**Measured.** Local PostgreSQL 18.7 at `0018` with `python -m seed`: `test_access_portal.py` 12 passed;
full backend 534 passed / 42 failed, and the same 42 fail on the unmodified tree in this environment
(local-data assumptions in older suites), so the change adds one pass and no failures. Frontend 299 passed
across 29 suites; `craco build` compiles. Hosted project read directly: 1 admin account, 0 access links,
6 tables with RLS still off (`access_links`, `admin_sessions`, `email_settings`, `email_messages`,
`shop_nudges`, `alembic_version`) because `0012` predates them.

**Still blocking a real sign-in.** `can_email: false` with transport `console`, so a link lands in the
server log rather than an inbox, and all four shops have a null email so `/api/access/shop` has nowhere to
send. Set SMTP in `/admin/settings` and give one shop an address, then walk
`/access?mode=shop` -> link -> signed in.

## Latest state (2026-12-09, AG-0090) - the relay has one test, and the mailbox has a screen

Two things were true before this slice and are not now.

- **The relay was tested in parts, never in one piece.** Every hop had a suite of its own, so "the wiring
  is sound" was an inference. `backend/tests/test_relay_end_to_end.py` now walks a request from the public
  route through the desk, the ask, the shop's own reply token, the automatic quote, the driver's
  acceptance, the booking taken from the shop's window, the visit recorded as `came`, and reads the
  install and the referral fee back off the shop's receipt. Three scenarios, no stubs in the middle.
- **The mailbox could only be changed by editing a host variable.** `email_settings` (migration `0018`,
  one row) plus `email_settings.py` resolve a saved value first and the environment second, and
  `notifications` reads through it for the transport, From, Reply-To, desk address and public app URL.
  `GET/PUT /api/admin/settings/email` and `POST /api/admin/settings/email/test` are owner-only, the
  password is write-only, and the test-send goes through `emails.send` as the `settings_test` kind so it
  is recorded beside the real messages. `/admin/settings` is the screen, owner-only, with each field
  showing where its value came from.

**Measured.** Backend `556 passed, 14 deselected` with the exact CI deselect list; frontend `288 passed
across 28 suites`; `yarn build` compiles. Hosted project read directly the same day: `0017`, 4 shops,
40 offers, 1 lead, 0 quotes, 0 emails, 0 admin accounts, 0 installs.

**The one live blocker this exposed.** All four hosted shops have no email address, so
`routing.send_alert` refuses every ask with a clear sentence and a phone-call alternative. The settings
screen counts the gap out loud ("0 of 4 shops have an address"); filling it in is a `PATCH
/api/admin/shops/{id}` edit, not a code change.

**Not done, on purpose.** `0018` is not on the host and the branch is not merged - merging applies the
migration through Railway's start command. `RELAY_WIRING_AUDIT.md` is the hop-by-hop record.

## Latest state (2026-12-09, AG-0089) - the warmest signal has a row, and "gone" has an answer

Two promises the build made in writing and did not keep, closed on `build/slice-a`.

- **The recheck row.** `quotes.request_recheck` stamps `lead.recheck_requested_at`, emails the desk, and
  until now the request lived nowhere an operator looks: the queue selected `status == "new"` with no
  shop assigned, and a recheck lead is already quoted. `relay._recheck()` now selects it while the
  request is unanswered (no newer confirmation, no newer sent quote, no acceptance), returns the set, the
  shop, the price and the minutes the driver has waited, and the queue puts it first - `counts["recheck"]`,
  a `recheck` list, `next_action` ahead of the chase list, and the desk headline above receipts.
- **The gone answer.** The shop was told "the driver gets the closest alternatives" and the driver was
  told "we'll send the closest alternatives", and no code produced any, while the chase list kept ringing
  a shop that had answered. `relay._gone()` now attaches up to three real alternatives from
  `routing.candidates` (exact matches first, the shop that said no excluded), `_awaiting_shop` skips those
  leads so nothing is chased twice, and both sentences were rewritten: the shop reads "We stop asking
  about this one. No reply needed." and the driver reads "we'll come back with the closest alternatives we
  can confirm". When nothing else in the city is priced, the row says that and the work is a call.
- **Screens.** `AdminDeskPage` gained "Asked for a fresh check" and "The shop said gone" sections, two
  count tiles, and one link per row that opens the lead to act; the gone row lists the alternatives with
  prices and the reason each is a near miss.

**Measured locally.** PostgreSQL 18.7 at `0017`, backend `539 passed, 14 deselected` with the exact CI
deselect list (17 new tests), frontend `282 passed across 27 suites`, `yarn build` compiles. No route was
added, so `tests/test_checkpoint2_no_writes.py` is untouched.

**Not done, on purpose.** Nothing is merged, so the host is unchanged; the driver's quote page still shows
no alternatives of its own - the promise is kept through one operator action on the desk, which is what
the copy now says.

## Latest state (2026-12-09, AG-0088) - the portal is live, and the build's last blocker is a mailbox

Merged and measured, not assumed. `ca1e8c9` deployed through Railway's own start command, so
`0017_access_links` applied itself and the seed re-ran without touching anything the migration owns.
`GET https://t4.up.railway.app/api/health` → `ok`, `database: connected`, `0017`, `staging`. `/access`
serves 200. `GET /api/access/state` → `{"can_email": false, "transport": "console", "accounts": 0,
"desk_open": false}`: the portal is honest about its own state on the live host, which is the property it
was built for.

What that means in practice: **the desk's way in exists but cannot deliver a message yet.** Setting
`SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` and `EMAIL_REPLY_TO` on Railway turns the same code
from honest refusal into working sign-in - there is no second build. Then the first owner account, because
`accounts: 0` keeps `ADMIN_TOKEN` as the only key to every admin screen.

Corrected in this slice: `POST /api/access/verify` with a token we never issued used to say "already been
used", which is false and sends a person looking for who used it. It now says "not valid" and keeps
"already been used" for a genuinely spent link. One test pins both.

## Latest state (2026-12-09, AG-0086) - the way in is an email, not a password

The desk had one key for everybody: `ADMIN_TOKEN`. That is enough to keep strangers out and useless for
anything else - it cannot say which person confirmed an ask, it has to be reissued when a phone is lost,
and a shop that loses its link has to telephone. `build/access-portal` adds the other door and leaves the
old one working.

- **Desk.** `POST /api/access/admin` with an address the account is on file with emails a one-use link
  that dies after 20 minutes. Opening it (`POST /api/access/verify`) spends the link and returns a
  12-hour session token, which `adminauth.authenticate` accepts on every `/api/admin` route beside the
  account's own token. Revoking an account ends every session for it. The account token is never in an
  email.
- **Shop.** `POST /api/access/shop` re-sends the link the shop already has. No new credential: the copy
  already taped to the counter keeps working.
- **Honesty.** The answer is byte-for-byte identical whether the address is an owner's, a shop's, or
  nobody's. The only variation is a fact about the deployment: with SMTP the page says a link is coming,
  on staging it says the mail goes to the log, and in production without SMTP it says nothing could be
  sent. `GET /api/access/state` reports the same in three fields.
- **Shape.** Migration `0017` (`access_links`, `admin_sessions`), `backend/access.py` (the rules),
  `backend/access_api.py` (four routes), two email kinds, `frontend/src/pages/AccessPage.jsx` at
  `/access`, `lib/accessApi.js`, and a "Email me a sign-in link instead" link under `AdminGate`'s token
  form.

**Measured locally.** PostgreSQL 18.7 with migration `0017` applied; backend `521 passed, 14 deselected`
with the exact CI deselect list; `tests/test_access_portal.py` 10 tests; `tests/test_checkpoint2_no_writes.py`
6 passed with the three new public writes added to both allow-lists deliberately. Frontend `279 passed
across 27 suites`; `yarn build` compiles.

**Not done, on purpose.** Nothing was merged, so the hosted database remains at `0016` and the Railway
host does not have the portal. The portal cannot actually email until SMTP exists; that is the same
blocker as every other email in the build, and the page states it instead of hiding it.

## Latest state (2026-12-09, AG-0085) - the relay, the desk and earned automation are on one map

`RELAY_AUTOMATION_PLAN.md` is the document that was missing: the four existing plans each own a piece, and
none of them said how an operator's manual step becomes a rule, or what evidence permits it. It records
the three loops and the one number each must move, the full signal inventory with its consumers, the
consolidated gap list (G1-G19, P0/P1/P2), a four-rung ladder (manual, drafted, auto-ask, auto-relay) whose
gates are counted from `lead_events` and `shop_offers` rather than felt, demotion rules including the
shop's own off switch, and a six-slice sequence. Nothing in it is built and no code changed.

Two discrepancies were found while auditing and are written into it as G2 and G3: `recheck_requested_at`
is never read by `desk.py` or `relay.py`, so the "warmest thing in the funnel" has no row on Today even
though `OPERATOR_DESK.md` says it is sorted first; and the shop's "gone" choice tells the shop the driver
"gets the closest alternatives" when no route, page or email produces them.

**Decisions still needed from Sam, unchanged by this slice:** SMTP credentials and `EMAIL_REPLY_TO`,
the first owner account, the gate numbers in §5.2, whether rung 3 should ever auto-quote without a
person, and the provincial tax table.

## Latest state (2026-12-09, AG-0084) - the reconciliation is merged, deployed and verified

PR #15 merged as `1fa4ad7` on Sam's explicit authorisation, after being told that a merge to `main` deploys
the Railway staging host and re-runs the seed against the shared Supabase database. Measured after the
deploy: `/api/health` returns `ok`, database connected, `migration_revision: "0016"`, `environment:
"staging"`; `/api/public/locations` returns Hamilton and Toronto `live` and Ottawa `onboarding`; the
database holds 45 cities (2 `live`, 1 `onboarding`, 42 `planned`) with per-group counts identical to
`seed_data.py`. The seed re-run rewrote `sort_order` and nothing else. CI is green on `1fa4ad7` (backend,
frontend, log). AG-0082 and AG-0083 were stamped five hours ahead UTC; AG-0084 corrects the clock without
editing them. **The build itself has not moved: still no real shop, no SMTP, no `EMAIL_REPLY_TO`, and zero
admin accounts in the hosted database.**

## Latest state (2026-12-09, AG-0082) - the documents agree with the database again

Read-only measurement of the Supabase project and the live host produced five disagreements with the
repository's own documents, and all five were resolved in the direction the product needs, not by
softening the text:

- **Directory.** The hosted database held 45 cities; `seed_data.py` defined 28. The 17 extra markets
  (Cornwall, Halton Hills, Brantford, Caledon, Newmarket, Sarnia, St. Thomas, Woodstock, Chatham, Simcoe,
  Orillia, Lindsay, Belleville, Ajax, Thunder Bay, North Bay, Sault Ste. Marie) arrived with the Overture
  shop import of 2026-11-18, which placed 1,500 prospects in 44 of the 45 cities. They are now in the
  seed, all `planned` and unlisted, so a fresh environment reproduces production and every prospect has a
  city a deploy would create. The driver-facing launch set is unchanged: Hamilton and Toronto `live`,
  Ottawa `onboarding`, 42 `planned`, none indexable. Six assertions that pin directory counts were moved
  with it (45 cities, 46 after adding one, 44 planned, the corridor's seven).
- **Planning numbers.** 348 is the brief's planning total and stays 348; `prospects` holds 1,500 rows from
  the import. The documents now say both, and say they are not supposed to agree.
- **Checkpoint status.** `README.md` and `ROADMAP.md` section 4 still said Checkpoints 8 to 14 were "not
  started" while the code, the log and `CHECKPOINTS.md` carried 8 (built), 9 (built and merged) and 10 and
  11 (partly built). The tables now match the code. No approval was invented: 9, 10 and 11 remain
  unapproved and are marked as such.
- **Migration state.** `ROADMAP.md` section 12 and several older notes said `0012`; the host and the
  database both measure `0016`. Corrected, with the measurement date.
- **Deployment.** "Not deployed" and "the host returns a 404" were wrong. `main` deploys itself to
  `https://t4.up.railway.app` as staging, reading the Supabase project, at `0016`; production traffic is
  still not approved, indexing is off and every offer is demo.

One finding is a decision, not a document error: **the hosted database has zero admin accounts**, so the
bootstrap `ADMIN_TOKEN` is the only key to `/api/admin/*`. The desk needs one named owner created with the
documented command before anyone can work it as themselves.

 - the plan's last three slices built and merged as PR #14, `main` at `fc965d5`: the nudge scheduler with
`shop_nudges` and migration `0016`, the operator's half of the shop list, and the driver's pair-to-set line.
Two of five proposed nudge triggers were deliberately not built because they are no longer in sync with what
the product already emails. Backend 511 passed / 14 by-design, frontend 274 across 26 suites, build compiles.
See `AGENT_LOG.md` AG-0078 to AG-0081)

## Latest state (2026-12-09, AG-0078 and AG-0079) - the plan's unbuilt tail is built and merged

Sam asked for the logs to be read for unbuilt work and for it to be completed and merged only where it is
still in line with what the product is. Three slices passed that test, were built on `build/shop-nudges`, and merged as PR #14 - `main` is `fc965d5`, all three CI jobs green on the PR before the merge:

- **The nudge scheduler.** `backend/nudges.py` with `shop_nudges` (migration `0016`), three triggers
  (`first_price_missing`, `request_waiting`, `dormant`), one nudge per shop per 24 hours, opt-in checked at
  send time, every decision written down with its outcome. `GET /api/admin/nudges/due`,
  `POST /api/admin/nudges/run`, `GET /api/admin/nudges/recent`,
  `POST /api/admin/shops/{id}/nudge-stop`, and `.github/workflows/shop-nudges.yml` daily at 13:00 UTC, dry
  unless sent deliberately. 20 tests.
- **The operator's half.** `_shop_row` now carries `went_live_at`, `self_published_7d` and a `demand` block
  counted from `leads.tire_size_normalized`; `AdminShopsPage` shows it as one line, only when it exists.
- **The driver's pair line.** `fourForLine` matches a pair against a set of four at the same shop, brand,
  condition and size, and the pair card says what four costs and what two pairs would - only when the same
  tires exist both ways and only inside the driver's budget.

Two proposed triggers were not built: `onboarded` duplicates `emails.shop_welcome`, and `weekly_confirm`
belongs inside the weekly receipt rather than beside it. `shop_nudges` carries `held` as sent for the quiet
rule, because a deployment without SMTP holds everything. **`0016` reached the hosted database through the deploy, not by hand.**
`backend/railway.json` runs `alembic upgrade head && python seed.py` at start, so merging PR #14 applied it;
`GET /api/health` now reports `migration_revision: "0016"` and the nudge routes answer `401`. No deployment or
migration was run by hand. The lesson for the next slice: a merge to `main` is a migration.

## Latest state (2026-12-09, AG-0077) - `main` carries the whole shop loop

Three slices merged in stack order on Sam's instruction: #11 (`1e5ea79`, the first ten minutes - migration
`0014`, four beats, the first price publishing itself), #12 (`b710a94`, the email wire - `emails.py`, one
record per message in `email_messages`, migration `0015`, the desk digest, the went-live email) and #13
(`b03a08e`, after the call - the shop checks the details the desk wrote down, and the link is emailed while
it is still on the phone). `main` is `b03a08e`; `SHOP_AFTER_THE_CALL.md` describes the flow from the dial to
a shop that has gone quiet, and names the two emails still missing.

Measured on merged `main`, not assumed: backend 491 passed / 14 by-design failures, frontend 269 of 269
across 26 suites, production build compiles. `GET https://t4.up.railway.app/api/health` returns `ok`, the
database connected and `migration_revision: "0015"`; the two new admin routes answer `401` rather than
`404`, so the host carries the merged code. **Railway builds `main`; no deployment was triggered by hand,
and no migration was run by this session - the hosted database reporting `0015` supersedes the older
`0010`/`0013` notes in this file.** That someone applied `0014` and `0015` to the host is worth confirming.
Sending still needs SMTP (D2) and an `EMAIL_REPLY_TO` mailbox; until then production-shaped deployments
record messages as `held` in full rather than dropping them.

## Current baseline
- Current state (2026-12-28, AG-0251): `main` at `dcce3e1`, clean and level with `origin/main`, carrying the two merges above. No product code changed in this documentation commit. The branch heads `vehicle-casl-segments-onboarding` (`e8a9b74`) and `blind-relay` (`b9731c8`) still exist on the remote, already merged by squash, so they are history rather than work in progress - deleting them is a tidy-up, not a recovery. `docs/SHOP_VALUE_MAP.md` is the new document to read before anything a shop sees, pays or is asked to trust
- Test state (2026-12-28, AG-0251): re-run on `main` at `dcce3e1` rather than inherited - backend **758 passed, 14 deselected** in 48.39s against PostgreSQL 18 migrated to `0025`, and frontend **45 suites / 435 tests, all passing**. CI was green on both pull requests before their merges (run `52352834896` for #107, run `52355041843` for #108, backend, frontend and log jobs each). The 14 deselected are the documented by-design ones in `.github/workflows/tests.yml`; use its exact node ids, because a shortened id such as `test_04` also matches `test_04b` and silently changes the count
- Environment (2026-12-28, AG-0251): PostgreSQL 18 local cluster at `18/main`, role `postgres`/`postgres`, database `tires_test`; `DATABASE_URL="postgresql://postgres:postgres@localhost/tires_test" APP_ENV=staging NOTIFY_TRANSPORT=console`, then `python3 -m alembic upgrade head` and `python3 seed.py --review-cities-only --with-demo-offers` from `backend/`. Frontend needs `npm install --legacy-peer-deps --no-package-lock` because the repository has no `package-lock.json`, and runs with `CI=true npx craco test --watchAll=false`
- Current state (2026-12-17, AG-0186): `main` at `02ae10b`, carrying the install-growth findings, the P0 completion plan, the README index, the AG-0185 entry and the AG-0186 correction. The later AG-0186 log commit sits above it. No product code changed
- Current state (2026-12-17, AG-0185): `main` at `5b38b30` plus this documentation branch; `docs/INSTALL_GROWTH_PLAN.md`, `docs/P0_COMPLETION_PLAN.md` and the README document index are the only changes. No code, schema, migration, deploy or hosted-data write
- Current state (2026-12-13, AG-0184): the Facebook seller distinction is built on `main` above `4931943`, with the product and test changes in this entry's commit. No hosted data was written
- Current state (2026-12-13, AG-0183): `main` at `bfa2fcd` plus the handoff commit for this entry; the working tree also carries the three uncommitted Facebook-intake edits described in AG-0183. No product change was committed by AG-0182; this handoff entry is the record the next agent should read first
- Repository remote: https://github.com/sbnem68/tires
- Current state (previous, 2026-12-13 AG-0182): `main` at `8da703b`, carrying the squash merges of PR #54 (`c803756`, the checkpoint
  9/10/11 audit), #55 (`077aa96`, the Find my tire button), #56 (`fc6f6d5`, the checkpoint 12 Toronto multi-city test) and #57
  (`ab11736`, the checkpoint 13 WordPress embed), plus AG-0181's log commit. No pull request is open for merge; the only open
  one is **#30**, a draft marked measurement-only. Fifty-eight branch heads exist on the remote, most kept for history
- Test state (2026-12-13, AG-0182): the `Tests` run on `main` at `ab11736` completed successfully on all three jobs, with
  backend **676 passed / 14 deselected** and frontend **384 passed across 39 suites**; the log gate was clean. The 14
  deselected are the documented by-design ones, and 676 is the audited baseline's 664 plus the six checkpoint 12 cases and
  the six checkpoint 13 source tests. The AG-0181 log commit on top was green as well (run 49080045815). No suite runs in
  this sandbox - there is no `pytest` and no `sqlalchemy` - so CI is the only place the backend suite executes. The failures
  that made `main` red for part of every day are gone: appointments are computed rather than pinned (AG-0134), the shop
  reply date is read on one clock (AG-0135), and a date literal in a test now has to state why it is safe to pin (AG-0137)
- Deploy state (2026-12-13, AG-0182): the host at `t4.up.railway.app` serves bundle **`main.ba7220bf.js`** (963,104 bytes),
  unchanged since AG-0173 verified it - the two merges after it changed only backend tests, a WordPress plugin, documents and
  the log, so the frontend build hash could not move. It still carries `Find my tire` and `how-it-works-find-tire`, and
  `GET /api/health` answers 200 with revision `0020`, environment staging, and mail transport console with `delivers` false,
  so no mail leaves that host and the quote page says so rather than pretending
- Database (measured 2026-12-13, AG-0157, read directly from the hosted project): `alembic_version` is **`0020`**, matching
  the repository head `0020_the_release_gate.py`; 23 tables in `public`, 22 of them with row level security, 0 policies;
  **347 shops**, **1,511 prospects**, 45 cities, 1 lead, 0 quotes and 0 installs. The five-shop figure earlier snapshots
  carried predates the data population AG-0150 documents, and the `0012` / 18-table figures are older still
- Current branch (previous, 2026-12-10, AG-0113): `main` at `d30216d` (#27 merged) - #24 (RLS `0019` plus the guard test) and #26
  (the provider picker, `email` on `/api/health`, `docs/EMAIL_SETUP.md`) are merged and deployed. Two PRs are
  open and stacked: **#27** `fix/host-is-not-delivery` (one line - `can_deliver()` required a password, so
  the probe stops claiming delivery the page denies) and `feature/shop-hub` on top of it, which is this
  slice and carries AG-0111, AG-0112 and AG-0113 (the second commit is the browser-found corrections and
  the third is the walkthrough shop, each kept as its own entry because the log is append only). The stack
  existed only because log ids must stay sequential: #27 wrote AG-0110, so those entries are AG-0111 onward
- Test state (previous, AG-0113): backend **573 passed / 14 by-design failed** (the documented 9 in
  `test_checkpoint0`, 4 in `test_checkpoint1` and the staging architecture test, because the local seed is
  the three-city preview plus demo offers), frontend **306 passed across 29 suites**, `CI=true yarn build`
  compiles. Delete any local `walk-%`, `qa-%` or `test-shop-hamilton` row before the backend run or the non-demo shop
  test fails with the rest. Reseed with `python seed.py --review-cities-only --with-demo-offers` if the local database has been
  emptied The frontend
  commands that work are in `frontend/UI_SYSTEM.md`: `CI=true npx craco test --watchAll=false` and
  `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`
- Deploy state (previous, AG-0113): the host serves `main.71a56baf.js`, `GET /api/health` reports `0018` with the database
  connected, and the deployed code carries the 20% / $25 / $300 self-publish band (AG-0096, AG-0097)
- Live blocker (previous, AG-0113): **no shop on the host has an email address**, so `routing.send_alert`
  refuses every ask, and the desk key is not in this session, so the hosted shop loop cannot be walked
- Current branch (previous): `main` at `1fa4ad7` (the PR #15 merge, carrying AG-0082 and AG-0083), level with
  `origin/main` and clean, carrying AG-0073 to AG-0084. The `reconcile/state-20261209` branch is deleted; PR
  #4 remains the only open one, still a draft and still superseded. The only open PR is #4, which AG-0081 assessed as superseded (108 commits behind, four conflicts, an older public offers route shape) and did not merge. The four build branches remain on the remote for history, and no work is stacked on an unmerged base.
- Current main HEAD (previous, superseded by the line above): `028e53b` (AG-0081) on `62a2d92` (the AG-0080 correction commit), on `fc965d5` (the PR #14 merge), on `8927dd0` (AG-0077 docs) and `b03a08e` (the PR #13 merge). Before it `b710a94` (PR #12) and `1e5ea79` (PR #11), all three landed 2026-12-09; before them `af256b4` was the PR #10 merge. Before it: the AG-0063 commit (on top of AG-0062's `03185c4`, AG-0061's `8f90507` and
  AG-0060's documentation verification on top of AG-0059's `29a6d8f`;
  before it AG-0057's listing clarity, AG-0056's RLS migration `0012`, AG-0055's sign-in hardening,
  AG-0054's one sign-in for the six admin screens, AG-0049's documentation sync, AG-0048's named admin
  accounts, AG-0047's shop onboarding route, AG-0046's came / did not come, AG-0045's promise line and
  AG-0044's notice line; earlier, AG-0037's shop one-tap reply, AG-0036's log correction, AG-0035's
  operator Today screen, AG-0034's weekly receipt run, AG-0033's shop receipt and driver freshness line,
  AG-0032's handoff and `848fc12`, the four-price listing and the operator queue, and AG-0019's picture
  strip. Earlier still: `56a3f67` (the photograph backend), `2df3721` (the staging scenario city and two
  quote-page corrections, plus a recorded walkthrough of the driver journey), `2fee545` (the driver
  notification), `f4e616f` (the driver's quote page), `8eda7a8` (quote and booking), `f9d1d0c` (the
  workspace-snapshot rule in `AGENTS.md`), `88e0093` (Checkpoint 8, operator screen), `d05c884`
  (availability conversation), `1a24584` (product model), `ba44dc5` (prospect status + sign shop),
  `960fdc2` (admin shop-onboarding page), `1fa8217` (prospect intake), `6c3d98e` and `118a585`
  (Checkpoint 7 close-out), `e5b1b64` (log rules). Recovery merge: `db315c0` (PR #7, squash).
- Latest verified checkpoint: Checkpoints 0, 1, 3, 4, 5 and 6 approved by Sam on 2026-12-08 ("i approve all logical changes"). Checkpoint 2 remains approved for development only. Checkpoint 7 is approved 2026-12-08, conditional on the flow staying logical and high-converting for the driver and on keeping shop onboarding in view ("approved as long as it is logical and high converting to the user(driver)... onboarding of the shops is where the revenue and reason for the flow comes"). No tags were created.
- Latest recovery action: PR #7 merged. History-only merge commit `065ed1a` (`-s ours`) accepted by Sam. Backup branch `backup/main-before-rebaseline-20261208` (`d49df04`) and recovery branch `recovery/rebaseline-main-from-checkpoint-2` (`065ed1a`) both kept.
- Latest push (2026-12-09): `main` at https://github.com/sbnem68/tires, `68073a6` (AG-0068 - the interface
  pass, merged from `polish/ui-30` as PR #8), verified 0 ahead / 0 behind `origin/main`. **This push is
  deployed**: both Railway services rebuilt, the host is serving bundle `main.fa8982fa.js`, and the wizard
  was walked on the live host afterwards. Every slice from AG-0054 to AG-0066 was pushed with its own `AGENT_LOG.md` entry and its own commit, and the `Tests` workflow from AG-0063 is green on each of the last three pushes (backend, frontend and log jobs).
- Latest slice (2026-12-09, AG-0068): the public interfaces, rebuilt as one system. `index.css` now carries
  the tokens and primitives (ink/slate/hairline surfaces, one CTA, one price style with tabular figures, a
  skeleton, reduced motion); home states the promise beside a receipt of what the all-in price includes;
  the wizard became a 12-column workspace with a summary rail that keeps every answered question visible
  and editable; the offer deck became one offer per row with the all-in price opposite the title, per-tire
  maths in a disclosure, and one desk note under the deck instead of five; the request step leads with the
  contact method and shows a receipt naming the frozen offer. 243 of 243 frontend tests pass, the build
  compiles, and the deploy was verified against the live bundle. The interface rules a next agent must
  follow are written down in `frontend/UI_SYSTEM.md` - read it before designing anything new
- Latest slice (2026-12-09, AG-0072): documentation only. `ONBOARDING_SHOPS.md` plans the shop's first ten
  minutes as a sale: two questions about their own numbers, then the live desk card rendered from their own
  first price, then the weekly ritual and the reminder switch, then a real request preview and their own
  arithmetic. Built on Ziglar (ask, serve, smallest yes) and Hormozi's value equation, with the honest risk
  reversal already in the code - $45 a set / $22.50 a pair, owed only when a driver installs
  (`visits.record(came=True)`). Explicit rails against looking like a job board, and against invented
  numbers, fake scarcity or testimonials. Build items: `Shop.onboarding_step`, `avg_set_cents`,
  `wanted_sets_week`, and a preview mode that reuses `offers.serialize_public_offer` so the card cannot drift
  from the real one. The deck offer page is settled as the wizard's offer deck (no separate route), used on
  three surfaces. Log checker: 72 entries
- Latest slice (2026-12-09, AG-0069 to AG-0071): documentation only, nothing deployed and no product code
  touched. `PROPOSAL_SHOP_NUDGES.md` plans the shop nudge scheduler: an on/off reminder switch
  (`shops.nudge_opt_in`, default on), one deep link per email to `#shop-needing` plus a one-tap
  "confirm all four", and the two gates that currently stop a shop's update reaching a driver (a changed
  price goes to draft, and an `onboarding` shop cannot show prices at all). Section 10 takes the seven
  decisions, including a +/-30% self-publish band, automatic activation on the first live price, cutting
  the Wednesday reminder for a `request_waiting` trigger, and adding `EMAIL_REPLY_TO` because `EMAIL_FROM`
  is `no-reply@tires4today.ca` while the receipt asks shops to reply. Blocked on SMTP (D2). The deck-offer
  page item is recorded as outstanding, not shipped. Log checker: 71 entries
- Latest slices (2026-12-09, AG-0064 to AG-0066): A9 answered by Sam and then measured - the live host reads
  Supabase, and that project is at `0012` with RLS on for 17 of 18 tables, zero policies, and the anon key
  refused with `42501` on `leads`, `shops`, `quotes`, `installs` and `admin_users`. Then
  `.github/workflows/uptime.yml` probes the host every fifteen minutes (health with its migration revision,
  the frontend root, public config and locations), retrying three times fifteen seconds apart so the 502 a
  redeploy produces does not read as an outage - its first live run caught exactly that. Before them,
  AG-0063: measurement and guardrails. `backend/metrics.py` plus
  `GET /api/admin/metrics` count a cohort of requests through eight stages (requests, asked, responded,
  confirmed, quoted, accepted, booked, came), each rate against the stage immediately before it, `null`
  where a denominator is empty, demo rows excluded by default, and rows that skip a step reported in
  `quality` rather than smoothed. The desk shows it on Today (`ConversionPanel`), not as a seventh nav
  item. Both public POSTs now share a separate 20-per-10-minutes throttle per connection, per form, so a
  script cannot fill the desk and one form cannot block the other. `.github/workflows/tests.yml` runs the
  backend suite against a Postgres service, the frontend suite, the build and the log gate; the 14
  by-design failures are named and deselected, so a new failure is always red. `requirements.txt` lost the
  unused Google/Gemini stack, which was unresolvable (`ResolutionImpossible`: `google-api-core 2.33` wants
  `grpcio-status >= 1.75`, the pin was `1.71.2`) and made the documented install step fail for everyone.
  Measured: backend 436 passed / 14 by-design failures (436 passed with those 14 deselected), frontend 243
  of 243 across 23 suites, build compiles
- Earlier slice (2026-12-09, AG-0060): verification, not new product. Both suites were re-run from an empty
  database (`alembic upgrade head`, three-city seed with demo offers): backend 422 passed / 14 by-design
  failures, frontend 239 of 239 across 22 suites, production build compiles - the same numbers AG-0057
  recorded, reproduced rather than inherited. A live server confirmed the sign-in contract from AG-0054 and
  AG-0055: scheduler 200 on `/api/admin/receipts/due` and 403 on `/api/admin/desk`, owner `/api/admin/me`
  returns a name and `can_manage_accounts`, no token 401, last-owner self-demotion 409, `role: wizard` 400,
  and nine wrong tokens give eight 401s then 429 with `Retry-After`. 17 of the 18 tables in `public` have RLS
  on with `alembic_version` off, as AG-0056 wrote it. This file and the log's Status Snapshot were both
  describing AG-0047 / AG-0049 while `main` was `29a6d8f`; both now describe the real state, and AG-0022's
  missing `Files changed` line was restored so the log gate passes again. No code, migration or deploy
- Previous slice (2026-12-09, AG-0057): two tires or four, said once. The count is the fact and the shop's
  word for it only sits beside it: a 2 / 4 tire chip on every offer card, "all-in for 4 tires" on the price
  line, the count in the heading, in the request summary, on the receipt, in the driver's confirmation and
  in both lines of the shop's message; the per-tire figure moved into a disclosure that calls itself a
  guide for comparing. Migration `0012` (AG-0056) turns RLS on for the 17 application tables with no
  policies, default deny, proved locally including the downgrade; Supabase is still at `0010`. No deploy
- Previous slice (2026-12-09, AG-0054 / AG-0055): one sign-in for the six admin screens, verified against
  `GET /api/admin/me` before a screen renders, held in `sessionStorage` only, with a Sign out, an email that
  must match the token's own, Accounts owner-only in nav and API, failed sign-ins counted per caller (8 in
  five minutes -> 429 with `Retry-After`), a role change that does not reissue the token, and a `scheduler`
  account creatable from the Accounts screen
- Earlier slice (2026-12-09, AG-0047): the shop onboarding route. Signing a prospect now sets
  `install_capacity_per_day` (default 4) - the gate the public results apply, which `convert` used to
  leave NULL, making a signed shop with published prices invisible to every driver. `PATCH
  /api/admin/shops/{id}` sets capacity, status and the receipt email; `GET /api/admin/shops` returns each
  shop's `intake_url`, `showing` and `not_showing_reason`. New `/admin/shops` page (fifth nav item) hands
  out and rotates each shop's link, shows "0 of 2 published prices showing to drivers" beside the reason,
  and is reachable from a signed row on `/admin/prospects`. `offers.shop_visibility_reason` is the one
  sentence for the two shop-level gates. No migration. 8 backend tests, 4 frontend tests. Nothing
  deployed.
- Previous slice (2026-12-09, AG-0046): came, or did not come. A booked lead now ends in one of two
  recorded outcomes instead of looking identical either way. On an open lead, `backend/visits.py` backs
  `GET`/`POST /api/admin/leads/{id}/visit`: `came: true` creates the `installs` row at the shop's own fee
  for the package and completes the lead; `came: false` closes the lead as lost with a reason and writes
  `driver_no_show`. It refuses before a booking and refuses a second recording. The shop's receipt gains
  a `visits` block - recorded / came / did_not_come / show_rate_pct, null rather than 0% when nothing
  has been recorded - and says "1 booked driver did not come" in the summary and "Of 2 booked drivers we
  checked up on, 1 came and 1 did not (50% came)" in the email. The operator screen (`LeadQuotePanel`)
  shows "After the visit" with two buttons and an optional note. No migration. 10 backend tests, 2
  frontend tests. Nothing deployed.
- Previous slice (2026-12-09, AG-0045): who answers, and how fast. Under "Ask about this offer" and again
  above the email field, the site now says "Sam answers these personally, usually within the hour,
  9am-6pm." - one sentence from `lib/desk.js`, with the name coming from `REACT_APP_DESK_NAME` /
  `OPERATOR_NAME` and the backend confirmation carrying the same line. No new step, no new required
  field, no chat surface, nothing about stock. 2 backend tests, 3 frontend tests. Nothing deployed.
- Previous slice (2026-12-09, AG-0044): how much notice a shop needs, said out loud and enforced nowhere.
  The driver's intake confirmation and the quote page both print "Most shops need about a day's notice,
  so the earliest this can usually be fitted is Thursday, December 10." Both read it from
  `routing.notice_line()`, so the two screens cannot drift, and the weekday roll means a Friday request
  reads Monday rather than a Saturday night. One constant, no column, no field on the shop's intake
  link, no rule that refuses anything: a test confirms a shop can still name a time two hours out and be
  recorded. 6 backend tests, 2 frontend tests. Nothing deployed. Suite rebuilt from an empty database
  this session (`alembic upgrade head`, `seed.py --review-cities-only --with-demo-offers`), which
  reproduces the documented 357/14 baseline at the parent commit, then 363 pass / 14 by design
- Previous slice (2026-12-09, AG-0043): the yes can carry a time. When a shop taps "Yes, still
  available" the reply page offers four optional chips - today morning, today afternoon, tomorrow
  morning, tomorrow afternoon - and the one it taps resolves to a real date at that moment, so the
  driver reads "Thu 10 Dec, morning" instead of a word that goes stale. Windows already past are not
  offered; a clock is never a required field; a time on "gone" is refused. The driver's quote and its
  email show the window, because `appointment_at` was already plumbed through. No migration. 4 backend
  tests, 3 frontend tests. Nothing deployed.
- Previous slice (2026-12-09, AG-0042): "all-in" means the same thing on both screens. The ask email and
  the one-tap reply page now say what the listed price covers, in words taken from the shop's own
  inclusion flags ("The price covers the tires, mounting, balancing, taking the old tires away and
  taxes - nothing added at the counter"), and name anything missing rather than glossing it. No new
  field, no schema change, and no exclusions editor by decision: `ck_shop_offers_all_in` already makes
  an exclusion impossible on an active listing. 2 backend tests, 1 frontend test. Nothing deployed.
- Previous slice (2026-12-09, AG-0041): the shop sees the car. The ask email and the one-tap reply page
  now carry the vehicle as the driver gave it (`2018 Honda Civic LX`), and a hand-typed tire size is
  marked "(the driver typed this in - worth a glance)". A lead with no vehicle says "not given" in the
  email and renders no row at all. No migration, no new field on the shop's form, no driver identity
  exposed; 2 backend tests and 2 frontend tests added. Nothing deployed.
- Previous slice (2026-12-09, AG-0039): the driver can ask for a fresh check. A quote more than 24
  hours old now offers one tap - "Is this still the price?" with its age in hours - which stamps
  `leads.recheck_requested_at`, writes one `recheck_requested` event and emails the desk the set, the
  price, the shop and the dashboard link. A second tap returns the same state; a price checked this
  morning, an accepted quote and the 6-hour cooldown all show why instead of a button. Migration `0009`
  (local only); 7 backend tests, 3 frontend tests. Nothing deployed; Supabase still at `0004`.
- Previous slice (2026-12-09, AG-0038): the yes becomes a quote in the same minute. A recorded
  confirmation now draws the quote from itself and emails it, from both the desk route and the shop's
  one-tap reply, so no operator sits between a warm answer and the driver's inbox. The quote and its
  email itemise what "all in" covers from the shop's own flags and print who checked the price and
  when, which is the claim a listing site cannot make. Idempotent against a double tap; a lead with no
  email gets a draft plus a visible skip instead of a "sent" quote nobody received. 10 new backend
  tests, 3 new frontend tests. Nothing deployed; Supabase still at `0004`.
- Previous slice (2026-12-09, AG-0037): the shop's answer in one tap. The ask email now ends with three
  links - Yes, Change, Gone - each a token-gated page at `/r/{token}` that shows the set, the price and
  the timing and nothing about the driver. Opening the link answers nothing (mail scanners open links
  before the shop does); the tap on the page records it, through the same `routing.record_answer` the
  operator uses, with the event actor `shop`. A confirmation needs a real price - the listed one when
  there is an offer, typed in when the offer has gone - and a different set needs a sentence. Repeating
  an answer writes nothing; changing one is refused. Migration `0008` adds the token; 13 backend tests,
  10 frontend tests. Nothing deployed; Supabase still at `0004`.
- Latest build action (2026-12-09): the staging scenario city. `backend/scenario_open_city.py` opens one
  city as live-but-not-indexable with two `is_demo` shops carrying eight offers at two sizes, records who
  approved it, refuses to run in production, and is idempotent; 12 tests. The results screen no longer
  says how many shops are behind the offers - Sam's correction is that the driver picks an offer, not a
  shop - and each card now reads "<shop> gave us this price". Two corrections came out of walking the
  journey: the shop's number is formatted, and the quote row says "Time the shop offered" rather than
  "Appointment you asked for". The walkthrough itself ran in the sandbox browser end to end against a
  local `hamilton` database: hero, size, preferences, four offers from two shops, ask, contact, request
  sent, then assign, phone ask, confirmation, 72-hour quote, and the quote accepted at `/q/{token}`.
  Before it, the driver notification - `POST /api/admin/quotes/{quote_id}/send`
  emails the quote link to the address the lead already gave, in the city's own timezone, built from
  the shop's confirmation; the link is a credential, so it is shown to the operator and never logged or
  recorded; a failed delivery is reported with the link still on screen. 11 backend tests, 3 frontend
  tests. Email only - SMTP is unset here, so the console transport logs and nothing reaches a real
  driver. Before it, the fifth slice - the driver's own quote at `/q/{token}`:
  a read-only public view whose payload is an allow-list (no contact detail, no pipeline field), and the
  driver acceptance, the one approved public write, `POST /api/public/quotes/{token}/accept`. It is
  idempotent, refuses an expired or superseded quote, records the event as the driver's, and books
  nothing. 9 backend tests and 7 frontend tests. Before it, the fourth slice - `backend/quotes.py` with the quote
  drawn from a recorded confirmation, its 72-hour expiry, the acceptance, and a booking refused without
  an accepted, unexpired quote; four admin routes; 22 backend tests; `LeadQuotePanel` under the
  availability panel with 10 tests. Lead status now runs `new` -> `matched` -> `quoted` -> `booked`.
  Before that, on 2026-12-08, Checkpoint 8 in three slices on `main` - prospect intake from Sam's
  348-shop list with the onboarding order, call recording and prospect-to-shop conversion (`1fa8217`,
  `960fdc2`, `ba44dc5`); the availability conversation in `backend/routing.py` with a signed shop able
  to hold agreed offers before launch (`d05c884`); and the operator panel on `/admin/leads` (`88e0093`).
  Earlier the same day: the product model recorded as binding and the driver copy moved from
  "confirmed offers" to "available offers" (`1a24584`).
- Latest test status (local, 2026-12-09 after AG-0048): frontend 219 of 219 across 19 suites; backend
  396 pass and 14 by-design failures on the three-city seed plus demo offers (9 full-28-city directory
  tests in `test_checkpoint0` including the staging architecture-endpoint test, and 5 in
  `test_checkpoint1` including `test_no_public_write_endpoints_exist`). The earlier note of "4 in
  `test_checkpoint1`" was an undercount; 5 is the true number on this seed, verified by stashing the
  work and re-running. Production build compiles. Never "fix" a by-design failure by changing the test
  or the seed - but a test whose assertion no longer matches the product does get corrected, and two
  `test_scenario_open_city` tests were, because they assert "two shops, two brands each" while the
  south demo shop has listed a used set since AG-0026. `scripts/agent_log_check.py` reports one
  pre-existing problem, AG-0022 missing its `Files changed` field; it is left uncorrected because the
  log is append-only.
- Latest migration head: `0015_email_messages` locally (AG-0075; one row per message, partial
  unique dedupe index, working downgrade). Before it `0014_shop_first_ten_minutes` (AG-0074; adds the three shop
  columns the first ten minutes remember, with a working downgrade). Before it `0013_shop_goes_live`,
  and before that `0012_rls_public_tables` locally - row level security on the 17 application
  tables in `public`, no policies, so the anon key sees nothing; `alembic_version` is left out on
  purpose. Proved locally (owner sees three cities where a granted stranger sees none; downgrade turns
  all 17 off again). Applying it to a hosted database is a command with that database's credentials.
  Before it, `0011_scheduler_role` locally (widens the `admin_users` role check so a
  `scheduler` account can exist; applied to the local test database only; never run against a hosted
  database). Before it, `0010_admin_users`. The hosted database is at `0015` as of
  2026-12-09 16:40 UTC, measured through `GET /api/health` (`migration_revision`), which supersedes the
  earlier `0010` reading in AG-0052 - `0005`-`0015` are applied there. Earlier notes in this file and the log that said `0004` were stale. The migration does not carry a token from the
  old world into the new one - the shared `ADMIN_TOKEN` keeps working until the first owner account
  exists, so the first owner is created with it and the env var can then be removed. Before it,
  `0009_lead_recheck_requested` and `0008_lead_ask_reply_token` locally (one nullable, unique column on `leads`;
  never run against a hosted database). Before it `0007_shop_receipt_sent_at` locally (single head, applied to the local test
  database; Supabase is still at `0004` and has not been migrated). AG-0034 adds one nullable timestamp
  so the weekly receipt run is idempotent without a job table. AG-0030 adds `shops.offer_slot_limit` (default 4, even and at least 2)
  so a shop's listing is a commercial term rather than a constant in code. AG-0029 makes a lead reachable by email alone, gives each
  shop a rotatable intake token, and stamps every offer with `confirmed_at`, `price_week_start` and
  `confirmed_via` so a price that nobody confirmed this week stops being shown. Before it, `0004_offer_photos` (single head, applied locally to the `tires` test database and
  to the walkthrough's `hamilton` database). Never run it against a hosted database.
- Seed mode in use: local `python seed.py --review-cities-only --with-demo-offers` (Ottawa, Toronto, Hamilton plus the `is_demo` partner ABC Auto and four offers).
- Known product gaps: the quote link is emailed only, so a driver who gave just a mobile number has it
  read out rather than texted - SMS needs a provider and its own approval; the install and commission
  part of the cycle (`installs`, referral fee) is still unbuilt and belongs to a later checkpoint; real shops hold
  no agreed offers locally, so the first real availability conversation needs one signed shop's prices
  imported; budget tiers start at "Under $400"; the city badge reads "Not open for requests yet" while
  demo prices are shown, because Ottawa is `onboarding` in the seed.
- Known blockers: no Railway access (credential request declined, dashboard logged out, preview domain returns Railway 404); **GitHub access is resolved** (GitHub CLI authenticated in the Perplexity cloud sandbox; `main` pushed 2026-12-08, see `AGENT_LOG.md` AG-0001) — pushes from a sandbox without `gh` still need Sam's token; Wheel-Size widget shows "Domain Not Authorized" and its selection events are undocumented, so widget selection is not captured; no real partner data; the admin page now has named accounts (AG-0048), but there is no rate limit or lockout on them, and no way to change a role without reissuing a token.
- Local staging scenario (local only): `backend/scenario_open_city.py --city hamilton --demo` opens a
  city on a throwaway database with two chooseable demo shops built from Sam's master list, eight offers
  across two sizes (each now carrying three drawn pictures), indexing off and an honest staging approval
  label. It refuses in production and was used to walk the whole driver journey in the sandbox browser,
  from the hero to an accepted quote and back through the operator's picture uploader.
- Offer photographs (AG-0018 and AG-0019, done): a shop sends 3 to 11 pictures of the set, the operator
  loads them on `/admin/offers`, and the driver sees them on every offer card and on `/q/{token}` with a
  full-screen view. The staging scenario draws three per demo offer so a walkthrough shows galleries.
  Nothing has been tested with a real photograph yet, which is the next honest check.
- The shop's receipt (AG-0033 and AG-0046, local only): `backend/receipt.py` counts what the listing
  produced from `lead_events` and `installs` - requests sent, answered, the answer rate, outcomes,
  quotes, booked, installs, referral owed and paid - and, since AG-0046, whether the drivers we booked
  actually came (`visits`: recorded, came, did_not_come, show_rate_pct, counted from `install_recorded`
  and `driver_no_show`). It says zero honestly, and it says "unknown" rather than 0% when nobody has
  recorded an outcome yet. `GET /api/admin/shops/{id}/receipt` reads
  it, `POST /api/admin/shops/{id}/receipt/send` emails it (the only new write route, named in the
  no-writes allow-list), a shop with no email gets a 409, and the shop's own page carries the same two
  numbers in `week`. No driver name, phone, email or "went elsewhere" is in it. `OPERATOR_DESK.md` has
  the section; 11 backend tests. The driver side of the same slice: `freshnessLine` puts "Confirmed by
  the shop today / yesterday / N days ago" on every card, above ask copy that says a person rings the
  set in and that details go to us, not the shop. 3 frontend tests.
- The operator's Today screen (AG-0035, local only): `/admin/desk` renders `GET /api/admin/desk` -
  calls to make now, requests one message away with their recommended shop and price, requests with no
  price behind them, shops whose prices are fading, and the receipts owed - with the day's headline
  naming whatever expires first. Only two actions: copy the exact ask (the words the shop would
  receive) and send the receipts that are owed. A lead is still changed only on `/admin/leads`.
  `AdminNav` links the four admin screens. 6 page tests, 7 backend tests.
- The Monday run (AG-0034, local only): `GET /api/admin/receipts/due` lists the shops owed a receipt
  with their two numbers and the sentence they would receive, plus every skip with its reason (no email,
  paused, demo, already sent); `POST /api/admin/receipts/run` is a dry run unless `?confirm=true`, and
  then sends each due shop once and stamps `shops.receipt_sent_at` only on success, so a failed send
  leaves the shop due. Demo shops and non-`active` shops are never emailed. 9 new backend tests; the
  runbook section is in `OPERATOR_DESK.md`. Since AG-0051 it also has a clock:
  `.github/workflows/monday-receipts.yml` calls the same two routes at 13:00 UTC on Mondays as a
  `scheduler` account (7 new backend tests), inert until `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` are set
  and, in production, still dependent on SMTP being configured.
- Operator desk (AG-0030, local only): `OPERATOR_DESK.md` is the runbook. `GET /api/admin/relay/queue`
  returns the chase list, the waiting requests with their three best shops and a turn count, and the
  shops to nudge, in one read-only response; the shop's page shows how much of its listing is used and
  offers more slots instead of a dead add button. Nothing was deployed and the Supabase project was not
  migrated.
- Approved next action: the alternatives a "gone" answer deserves - two or three ranked sets within
  minutes instead of silence, with one tap to ask about the closest. The one-tap reply was built in AG-0037 and the auto-quote in AG-0038. The conversion
  item still unbuilt is the demand signal on the shop page
  ("11 drivers in Hamilton wanted 205/55R16 and you had no price"). Beyond those: either
  put one real phone photograph of a real set through the operator screen
  before trusting the strip with one, or the remaining detail of Checkpoint 9's quote card, at Sam's
  choice. The install/referral-fee part still needs Sam's approval to start; SMS needs a provider and its
  own approval. Separately, the live preview
  needs `DATABASE_URL` set in the Railway environment before any driver can get past the first screen,
  and the Supabase project is still at migration `0002` with no connection string in this sandbox.
- Prohibited next actions: deploying, running migrations against Railway, modifying Railway settings,
  touching `asb1.up.railway.app` (unrelated application), force-push, reset, rebase, tagging an approved
  checkpoint, and beginning Checkpoint 9's wider scope without Sam's approval of Checkpoint 8.

## Local environment
- Local repository location: `~/work/tires` in the sandbox that built AG-0001 to AG-0013. The sandbox
  that built AG-0014 and AG-0015 had no such directory and cloned fresh to `/tmp/tires` (remote
  `https://github.com/sbnem68/tires`). Check which one exists before cloning again. Earlier sessions
  used `/app`; that path is historical.
- Backend run command: `cd backend && DATABASE_URL="postgresql+psycopg://t4t:t4tlocal@127.0.0.1:5432/tires" APP_ENV=staging ADMIN_TOKEN=test-token python3 -m uvicorn server:app --host 127.0.0.1 --port 8001`. Use `python3`; there is no `/tmp/venv` here. A stale API process serves 404 for newly added routes, so restart it after pulling.
- Frontend run command: `cd frontend && PORT=3000 BROWSER=none yarn start` (proxies `/api` to 127.0.0.1:8001)
- Python in the AG-0014 and AG-0015 sandbox: 3.14 with `/tmp/venv`. `requirements.txt` does not resolve there (a
  `google-api-core` 2.33.0 / `grpcio-status` conflict), so the backend was installed by hand:
  `fastapi==0.110.1 uvicorn==0.25.0 sqlalchemy>=2.0.43 alembic==1.20.1 psycopg==3.3.9 pydantic==2.14.3
  pytest==9.2.0 python-dotenv python-multipart httpx email-validator requests`. SQLAlchemy 2.0.36 fails
  on 3.14; 2.1.x works. `ADMIN_TOKEN=test-token` must be in the environment: `AGENTS.md` documents it
  and the admin tests depend on it
- Seed in that sandbox: `APP_ENV=staging` is required or `--with-demo-offers` refuses to run
- Frontend in that sandbox: Node 20 with `yarn` 1.22.22 installed globally; `node_modules` was not
  committed, so every fresh clone needs `yarn install --frozen-lockfile`
- Test commands: `cd backend && DATABASE_URL=postgresql://t4t:t4tlocal@127.0.0.1:5432/tires APP_ENV=staging ADMIN_TOKEN=test-token /tmp/venv/bin/python -m pytest -n 0 -q`; `cd frontend && CI=true yarn test --watchAll=false`; browser: `tests/e2e/checkpoint2_browser.py`, `tests/e2e/checkpoint3_browser.py`, `tests/e2e/checkpoint4_browser.py` (set `T4T_BASE_URL`, `PLAYWRIGHT_CHROME_EXECUTABLE_PATH`)
- Production build command: `cd frontend && CI=true yarn build`
- Local Postgres status: system cluster 18/main on port 5432; role `t4t` (password `t4tlocal`); databases `tires` and `full28`. Background services may not survive a machine sleep; restart uvicorn and the dev server if a request fails.
- Seed status: `tires` has the three review cities plus the four demo offers; `full28` has the full 28-city seed without demo offers.

## Railway

Measured 2026-12-09 by AG-0062 with plain HTTP, because the notes in this section had drifted badly
(they said "no service" and a 404 on a different hostname).

**Re-measured 2026-12-13 by AG-0142, AG-0143, AG-0157, AG-0159, AG-0167 and AG-0182, so the figures in the bullets
below are historical:** `GET /api/health` -> 200 with `migration_revision` `0020`, `environment` staging and mail transport
console with `delivers` false; `GET /` -> 200 serving bundle `main.ba7220bf.js` (963,104 bytes, the PR #55 button build,
unchanged through the #56 and #57 merges because neither touched frontend source); the page is served
`no-cache, must-revalidate` with an ETag and the hashed bundle `immutable`. The hosted database is at `0020` with 23 public
tables, 22 of them with row level security and 0 policies - the `0012` and 17-of-18 figures below predate six migrations.


- Live host: `https://t4.up.railway.app` (note: `t4`, not `t4t`, which is the hostname older notes name
  and which is not the service this repository deploys)
- `GET /api/health` -> 200 `{"status":"ok","database":"connected","migration_revision":"0012","environment":"staging"}`
  so the host is at the same migration head as `main` and the local test database
- `GET /` -> 200, the built frontend; `/api/public/config` -> `{"environment":"staging","preview_enabled":true,"site_indexing_enabled":false}`
- `GET /api/public/locations` -> three cities; `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16`
  -> five offers, every one `Demo Hamilton Tire North` / `South` (demo data, `is_demo = true`)
- `GET /api/admin/me` without a token -> 401, so the admin gate is live on the host too
- Which database backs it: **answered by Sam (2026-12-09) - the Supabase project**. Measured read-only in
  AG-0064: that database is at `0012`, RLS is on for 17 of 18 public tables (`alembic_version` off by
  design), there are zero policies so it is default deny, every table is owned by `postgres` (which
  bypasses RLS, which is why the app works), and the project's anon key is refused with `42501` on
  `leads`, `shops`, `quotes`, `installs` and `admin_users`. A9 is closed
- Railway project ownership, service name, backup retention and whether the deployment is the one Sam
  intends to keep: still unknown from this sandbox, and changing any Railway setting is prohibited
- Deployment authorisation: still not approved by Sam for production traffic. The staging host is
  reachable and is being treated here as staging, not as a launch

## Handoff
- What the next agent must do first: read `AGENTS.md`, the `AGENT_LOG.md` Status Snapshot (the newest block names the real HEAD, test counts and next action), then this file's Current baseline, then `docs/SHOP_VALUE_MAP.md` before touching anything a shop sees, pays or is trusted with. Run `git fetch origin` and `git log --oneline -10`; HEAD at handoff (2026-12-28, AG-0251) is `dcce3e1` and the tree is clean. `ROADMAP.md` section 1a still binds every driver-facing screen. The instruction outstanding from the newest entries is not code: the five leaks in `docs/SHOP_VALUE_MAP.md` section 4 are commercial decisions for Sam, and the free `source=shop_link` path is the one that costs money, because a shop can publish that link and never pay for a visit it generated
- What the next agent should know before touching prices: the self-publish band is 20% with a $25 floor
  and a $300 ceiling (`intake.inside_publish_band`, AG-0096). A change outside it still lands as `draft`,
  so the shop's live price comes off the site until an operator approves - that trade-off is a recorded
  open product question (AG-0094), not a defect, and changing it needs a schema change and Sam's word
- What the next agent must not do: deploy, run migrations on Railway, change Railway settings, touch `asb1.up.railway.app`, start Checkpoint 8, tag anything approved, put a secret in chat or in the repository.
- Supabase (connected 2026-12-09, and confirmed by Sam as the database the live host reads; the numbers
  below are the AG-0064 measurement and have not been re-measured since - AG-0090 read the hosted project
  at `0017`, and the Railway host now reports `0018`): project
  `sbnem68's Project` (`yhvnhzkwbvbfpozofjnw`, us-east-1, ACTIVE_HEALTHY). Measured read-only on
  2026-12-09 (AG-0064): `alembic_version` = `0012`, 18 public tables, `rowsecurity` on for 17
  (`alembic_version` off by design), `pg_policies` = 0, all tables owned by `postgres`
  (`rolbypassrls = true`), and the anon key refused with `42501 permission denied` on `leads`, `shops`,
  `quotes`, `installs` and `admin_users` through PostgREST. Migration `0012` is therefore applied where
  it matters; the earlier note that this project sat at `0010` with every table open was stale and is
  corrected here. The one assumption to keep in mind: the app works with RLS on because it connects as
  the table owner - pointing `DATABASE_URL` at a non-owner role would make queries return zero rows
  instead of failing loudly
- Current approval status: Checkpoints 0, 1 and 3-8 approved on 2026-12-08 (Checkpoint 1 from
  2026-11-24); Checkpoint 2 approved for development only. Deployment not approved.
- Outstanding Sam decisions: review the CP8 quote/booking slice and approve a driver-facing quote page
  if that is the next step; approve Checkpoint 8 and the shop onboarding path (and set `NOTIFY_TRANSPORT`, `SMTP_*`, `OPERATOR_ALERT_EMAIL` and `PUBLIC_APP_URL` when CP7 goes live); choose and enter the live `DATABASE_URL`; decide whether to add budget tiers below $400; authorize the Wheel-Size domains for the preview and production hosts; supply or approve real partner and offer data; decide which Railway project and service own `t4t.up.railway.app`; database choice (Railway Postgres or Supabase, and which pooler port); approve migrations and seed mode for preview; whether to delete the unused Railway Postgres.
