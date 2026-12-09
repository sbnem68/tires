# Checkpoints

One checkpoint is built at a time. Work on the next checkpoint starts only after Sam approves the current one.

> For the canonical build plan, checkpoint order, approval gates, and approved scope changes, read [ROADMAP.md](./ROADMAP.md) before starting any work.

| # | Scope | Status | Approved |
|---|---|---|---|
| 0 | Project setup and architecture | Approved with conditions | 2026-11-24 |
| 1 | City-aware landing page | Approved | 2026-11-24 |
| 2 | Tire Match wizard: city and need steps | Approved for development only | 2026-11-24 |
| 3 | Wheel-Size widget and manual tire-size entry | Approved; live widget blocked pending entitlement and permission | 2026-12-08 |
| 4 | Preferences and lead intent | Approved | 2026-12-08 |
| 5 | Shop and offer database, admin | Approved; demo data only | 2026-12-08 |
| 6 | Offer matching and display | Approved | 2026-12-08 |
| 7 | Lead capture and operator alert | Approved, conditional on driver conversion and shop onboarding | 2026-12-08 |
| 8 | Lead routing and shop workflow | Built: prospects, availability conversation, operator screen, quote card, quote link and booking. Approval still pending | 2026-12-08 |
| 9 | Quote card and booking | Built and merged, awaiting approval: the quote drawn from a confirmation with its 72-hour expiry, the driver's token page at `/q/{token}`, acceptance, the booking gate, and the visit outcome | — |
| 10 | Install and referral reconciliation | Partly built, unapproved: an install and the shop's referral term are recorded when a driver is marked as arrived, and the weekly receipt reports owed and paid; bulk reconciliation is not built | — |
| 11 | Admin dashboard polish | Partly built, unapproved: the operator's Today, the conversion funnel, the accounts screen, the shop screen, the shop's first ten minutes, email records and the nudge scheduler | — |
| 12 | Toronto multi-city test | Not started | — |
| 13 | WordPress embed and deployment | Not started | — |
| 14 | Final end-to-end test | Not started | — |

---

## Checkpoint 0 — Project setup and architecture

- **Status:** Approved with conditions
- **Approved date:** 2026-11-24
- **Git tag:** `checkpoint-0-approved`

**Scope.** Stack, repository, database schema, migrations, location seed, environment templates, README.

**Deliverables**
- React + Tailwind frontend, FastAPI backend, PostgreSQL with Alembic migrations.
- Migration `0001`: 15 tables — shops, shop_offers, leads, quotes, installs, market_groups, cities,
  location_subareas, prospects, expansion_overrides, interest_registrations, province_configs,
  shop_service_cities, lead_additional_cities, lead_events.
- Idempotent seed: 14 market groups, 45 cities, 3 Toronto subareas, planning counts totalling 348
  (group-level metadata only; no prospect rows). The directory was 28 cities until the Overture shop
  import of 2026-11-18 placed prospects in 17 further Ontario markets; those cities are now in the seed,
  all `planned` and unlisted, so the code and the hosted database agree.
- `/api/health`, staging-only `/api/system/architecture`, internal review page.
- 21 automated tests.

**Conditions from approval (all applied in Checkpoint 1)**
- Tax components are unverified placeholders: `tax_components_verified = false`; no public tax breakdown.
- Gatineau defaults to French with English available; no public Gatineau pages until launch approval.
- Gatineau and Kingston stay flagged as below the five-partner threshold. Threshold not lowered, no
  combined-market rule, no expansion override.
- `lead_events` records timestamp, actor, event type and optional notes.
- Ottawa is `onboarding`, not live. ABC Auto remains a demo shop (not created yet).

**Known limitations**
- Not deployed to Railway or Vercel (on hold by instruction).
- Staging and preview share one database. A separate production database is mandatory before Checkpoint 13.

---

## Checkpoint 1 — City-aware landing page

- **Status:** Approved
- **Approved date:** 2026-11-24
- **Branch:** `checkpoint-1-city-landing` (merged to `main`)
- **Git tag:** `checkpoint-1-approved`

**Scope.** Homepage, `/ottawa`, `/toronto`, `/hamilton`, city selector, hero, How It Works, FAQ, footer,
URL parameter capture and preservation, mobile-first layout, per-page SEO controls. No wizard, widget,
offers, lead capture, admin, notifications, quotes, bookings or reconciliation.

**Deliverables**
- Migration `0002`: `province_configs.tax_components_verified`, `cities.seo_indexable`, `lead_events.notes`;
  Ottawa set to `onboarding`; Ottawa, Toronto and Hamilton publicly listed (the other 25 cities stay unlisted).
- Public read-only API: `/api/public/config`, `/api/public/locations`, `/api/public/locations/{slug}`.
- Pages: `/`, `/ottawa`, `/toronto`, `/hamilton`, `/tire-match` (notice only), not-found page for unlisted cities.
- Four city states: live (approved hero copy + CTA), planned and onboarding ("Coming soon — register interest"),
  paused. Staging-only review bar previews each state without changing the database.
- Searchable city selector grouped into "Available locations" and "Coming soon — register interest".
  Toronto subareas are searchable and resolve to Toronto.
- Attribution capture for all 11 parameters, preserved across navigation and city changes.
- Per-page robots and canonical tags. Everything is `noindex` today.
- 15 new automated tests (36 total).

**Known limitations**
- No city is live, so the approved hero copy is visible only through the staging preview
  (`?preview_state=live`). Customers would currently see "Coming soon" on all three cities.
- "Register interest" explained its purpose but collected nothing at this checkpoint, which could collect
  no customer data. The real form was built in Checkpoint 7 (see "Coming-soon interest" there).
- Attribution is stored in the browser only; it is submitted with the lead at Checkpoint 7.
- Robots tags are set in the browser. Server-rendered tags or prerendering should be decided before launch.
- No privacy or terms pages yet (no reviewed wording exists).

**Decisions recorded at approval**
- The 30-day lock on original attribution is approved. Later touches never overwrite the original.
- "Same-Week Booking" stays visible only in the live state.
- The real Register Interest form is built in Checkpoint 7 (minimum data, explicit consent, never a lead,
  never notifies a shop, never counts toward bookings, installs or expansion thresholds).
- Draft copy (homepage hero, coming-soon heading, paused message, How It Works, FAQ, "What we'll ask you",
  `/tire-match` notice) approved as drafted.
- No Privacy or Terms links until Sam supplies or approves reviewed wording.

**Next checkpoint.** Checkpoint 2 — Tire Match wizard, steps 1 and 2 (city/location and need selection),
only after Checkpoint 1 is approved.

---

## Checkpoint 2 — Tire Match wizard: city and need steps

- **Status:** Approved by Sam on 2026-11-24 for the work completed, subject to follow-up requirements
  (Sam's decision: "Checkpoint 2 is APPROVED, subject to the follow-up requirements below… Do not tag it as
  production-ready. Do not deploy it. Do not launch it publicly."). The final closeout is documented at
  `c05f0c7`; Sam subsequently authorized Checkpoint 3 on a separate branch. Not tagged, not merged to `main`,
  not deployed, not production-ready.
- **Approved date:** 2026-11-24 (no approval tag; a tag needs Sam's instruction)
- **Tested revision:** `b721fe4` (closeout follow-up); earlier closeout at `ce3bfb0e3e6bc2bdbb9b6bfe5b2339466f1d1b88`
- **Branch:** `checkpoint-2-wizard-steps-1-2-continuation`
- **Scope.** Wizard steps 1 and 2 only: city/location and need selection. The progress indicator shows
  steps 1 and 2 of 6. Answers are stored in the browser; the wizard makes no server writes.

**Deliverables**
- Step 1 "Which city are you in?": city dropdown from the public locations API (Ottawa, Toronto, Hamilton),
  optional postal code, optional travel radius (10 km, 25 km, 50 km, Flexible).
- Step 2 "What do you need today?": Buy 2 tires, Buy 4 tires, Winter tire changeover, Tire repair or
  inspection, I'm not sure — help me choose. Winter changeover asks whether new tires are also needed.
  Repair/inspection requires a short issue description. Each choice resolves to its next-step intent;
  no later screen is built.
- Strict city precedence: a valid listed URL city; otherwise saved wizard progress; otherwise nothing
  selected. The city chosen elsewhere on the site is never used. A URL city is applied once per browser
  session; if it replaces a different saved city the wizard returns to Step 1 and keeps other answers.
- No analytics: the PostHog snippet, session recording and `emergent-main.js` were removed from the page template.
- Back navigation, mobile-first layout, progress saved in the browser and restored after refresh.
- The original 30-day attribution record is never changed by the wizard; the selected city is stored separately.
- Driver-facing wording only ("Next: vehicle and tire size (coming soon).").

**Verification (2026-11-24, after both required fixes)**
- Frontend unit tests: 29 of 29. Backend Checkpoint 2 tests: 7 of 7. Production build compiles.
- Real-browser suite on the preview, mobile 390x844 and desktop 1440x900: 54 of 54 (the 18 required tests,
  precedence tests 3a–3e, analytics test 19, attribution tests A1–A3). Results in
  `test_reports/checkpoint2_browser.json`.
- Same suite against the production bundle served on its own: 40 of 40, with no injected scripts
  (`test_reports/checkpoint2_production_bundle.json`).
- No request to PostHog, `ap.emergent.sh` or `assets.emergent.sh`; no third-party write; no wizard input
  in any request.
- Screenshots: `screenshots/checkpoint-2-step-*.jpg`.
- No migration added or changed. Local preview database only: `0001`, `0002`, three-city seed.

**Closeout verification at `ce3bfb0` (2026-11-24)**
- Frontend unit tests: 30 of 30. Backend: 30 passed, 13 failed (the same 13 full-directory tests);
  Checkpoint 2 backend tests 7 of 7.
- Real-browser suite, 390x844 and 1440x900: 54 of 54 on the preview and 54 of 54 on the production build.
- Follow-up 1 done: the development-preview session recorder is switched off in `frontend/craco.config.js`
  (`ce3bfb0`). On the preview: no `recorder.js`, no `window.rrweb`.
- Network check with attribution parameters and typed input: no wizard input and no secret in any request.
- Report: `test_reports/cp2_review_evidence/closeout_ce3bfb0/CHECKPOINT2_CLOSEOUT_REPORT.md`. Earlier report:
  `test_reports/cp2_review_evidence/CHECKPOINT2_VERIFICATION_REPORT.md`.
- Preview: https://wizard-cp2-review--8ktg0g80.preview.emergentagent.com/tire-match (workspace preview; not
  permanent).

**Closeout follow-up at `b721fe4` (2026-11-24)**
- Tested revision: `b721fe4`. Change: dev-server `Referrer-Policy: no-referrer` and one guard test. No
  application code, seed or production setting changed; the production build file is identical.
- Frontend unit tests: 31 of 31. Browser suite on the preview, both viewports: 54 of 54.
- Referer check with synthetic values, before and after: requests carrying attribution in Referer went from
  17–18 to 0 across application, overlay and preview-host traffic; attribution still saves and survives
  navigation; recorder off; no wizard input sent; preview and overlay health checks return 200.
  Independent confirmation by the testing agent: `test_reports/iteration_4.json`.
- Backend baseline: the same 13 tests fail with identical errors at `checkpoint-1-approved` on the same
  three-city database, and passed on the full seed at the Checkpoint 0 and 1 reviews
  (`test_reports/iteration_1.json`, `iteration_2.json`). Backend at `b721fe4`: 30 passed, 13 failed.
- Evidence: `test_reports/cp2_review_evidence/closeout_referrer/`; report sections 6–8 of
  `test_reports/cp2_review_evidence/closeout_ce3bfb0/CHECKPOINT2_CLOSEOUT_REPORT.md`.
- Sam authorized Checkpoint 3 after this closeout. The authorization is for development only.

**Known limitations**
- The approved Checkpoint 2 revision stops before vehicle/tire-size entry; that work is tracked separately below.
- No contact information is collected; no lead or request is created; no wizard data is sent to the server.
- In a development preview only: the development server's error overlay (kept on at Sam's instruction,
  recorder off) posts a same-origin status message containing the page path, and the preview host adds a
  Cloudflare beacon, a challenge exchange with an encoded body, and `cf_clearance` / `__cf_bm` cookies. Since
  `b721fe4` the dev server sends `Referrer-Policy: no-referrer`, and no request from the page, the overlay or
  the preview host carries attribution values in a Referer header. The Cloudflare items themselves are
  outside repository control. None of this is in the production bundle.
- On the three-city seed, `test_architecture_endpoint_is_hidden_in_production` stops at its directory-count
  line, so its hidden-in-production assertions are not exercised automatically. They were checked directly
  once at `b721fe4` (staging 200 with no database address; production 404).
- Browser "network" evidence is a rendering of the headless test browser's request log, not a DevTools panel.
- `.emergent/` holds Emergent workspace settings committed automatically by the workspace (for example
  `ca726a1`); they are not application files.
- Fonts are loaded from Google Fonts (font files only).
- Fourteen Checkpoint 0/1 backend tests assert the full 45-city directory and fail against the approved
  three-city preview seed. This is expected; they were not changed and the full seed was not run. The
  three-city preview is not production-ready: before public launch restore the full seed or split the
  suites into full-directory integrity tests and three-city preview tests (see README).
- With the three-city seed there are no Toronto subareas, so subarea search finds nothing in this preview.
- The Replit development database is untouched and unverified.
- Not deployed to Railway or Vercel.

## Checkpoint 3 — Vehicle and tire size

- **Branch:** `checkpoint-3-vehicle-tire-size`, based on `c05f0c7`.
- **Implemented:** Eligible need paths enter Step 3. Drivers can manually enter and save an editable tire size and optional vehicle details locally. Repair and changeover without new tires keep their approved paths. Nothing is submitted.
- **Verification:** 33 frontend tests passed and the frontend production bundle compiled. Manual browser acceptance passed at 390×844 and 1440×900 using the local bundle and read-only three-city API response snapshots. This is frontend evidence, not a rerun of the live backend suite.
- **Blocked:** Live Wheel-Size integration and automatic selection capture are not implemented or counted as verified. Confirm vendor entitlement, permitted preview usage and fitment data storage rights, or obtain approval for a revised lookup flow.
- **Held:** Checkpoint 4, tag, merge, deployment and launch.

## Checkpoint 4 — Preferences and lead intent

- **Status:** Approved 2026-12-08 ("i approve all logical changes").
- **Implemented:** Step 4 asks for priority, budget cap and urgency, all three required before the
  driver continues. Answers are kept in browser storage only, alongside the rest of the draft, and
  hand off to the offer step. Nothing is submitted and nothing is promised.
- **Verification:** Frontend unit tests for the step, its validation and its persistence; production
  build compiles.

## Checkpoint 5 — Shop and offer database, admin

- **Status:** Approved 2026-12-08; demo data only.
- **Implemented:** Offer table and publish/pause rules, CSV import as intake into drafts, a token-gated
  admin API (`/api/admin/offers`) and page (`/admin/offers`), and the `--with-demo-offers` seed that
  creates the `is_demo` ABC Auto partner with four offers. Imported rows are never public until
  published, and demo data is hidden outside staging.
- **Held:** Real partner data. Sign-in is a bearer token, not an account.

## Checkpoint 6 — Offer matching and display

- **Status:** Approved 2026-12-08.
- **Implemented:** `GET /api/public/offers` matches on city, package for the need, exact tire size,
  condition, tire type and a budget cap, and returns one all-in installed price per offer. Step 5
  renders the cards lowest price first, with an "Included" list, a per-tire figure and a no-match state
  that can lift the budget cap on request. Read-only: showing offers creates no lead and sends nothing.
- **Verification:** Backend matcher tests and frontend step-5 tests; build compiles.
- **Follow-on:** The "Request this offer" action was deliberately left to Checkpoint 7.

## Checkpoint 7 — Lead capture and operator alert

- **Status:** Approved 2026-12-08, conditional on the driver flow staying logical and high-converting
  and on keeping shop onboarding, the revenue reason for the flow, in view. Built after Sam's
  authorisation on 2026-12-08 ("use the most logical. i am testing the build as a driver on
  t4.up.railway.app, so it should make sense").
- **Condition recorded:** "approved as long as it is logical and high converting to the user(driver)
  towards discovery of the data the project intuitively puts in front of the user. also keep into
  consideration onboarding of the shops is where the revenue and reason for the flow comes".
- **Step 6:** First name and mobile phone required, email optional, preferred contact method (text or
  call), required consent checkbox ("I agree to be contacted about my tire request.") and optional
  notes. Field problems appear only after the driver touches a field; server problems always show.
- **Entry points:** Every offer card has "Request this offer", which freezes that offer into the lead.
  The results list and the no-match state have "Request these options", which sends the request with no
  specific offer attached.
- **API:** `POST /api/public/leads` returns 201 for a new lead, 200 for a repeated idempotency key, and
  422 with a `problems` list for anything the driver can fix. It stores city, vehicle, tire size, need,
  preferences, postal code and radius, attribution (city, source, campaign, shop, package, price, UTM
  source/medium/campaign, referrer and landing URL), the selected-offer snapshot, and the consent text
  with its timestamp.
- **Idempotency:** One key per page load, unique in the database, with IntegrityError race handling. A
  failed send keeps the driver's answers and retries with the same key, so a retry, double tap or
  refresh cannot create a second lead.
- **Notifications:** Email first, SMS kept pluggable. Transport is chosen by environment: `smtp`,
  `console` (staging and development) or `none` (fail closed in production). The driver confirmation
  uses the approved copy and is sent only when an email address was given; the operator alert carries
  name and phone, city, vehicle, size, need, budget, urgency, source, selected offer, notes and the
  dashboard deep link. A delivery failure is recorded as a lead event and never loses the lead.
- **Admin:** `GET /api/admin/leads` (status, city, limit) and `GET /api/admin/leads/{lead_id}` behind
  the existing `ADMIN_TOKEN`, read-only, plus a `/admin/leads` page with filters and the `?lead=`
  deep link the operator alert uses. The token is held in page memory and never stored.
- **Privacy:** Contact details are never written to browser storage. A sent request clears the saved
  wizard progress, so a reload starts a new request rather than resending the old one. No analytics,
  cookies or session recording were added.
- **Not built, by design:** Shop routing, shop alerts, quotes, appointment booking, install
  reconciliation and referral payments.
- **Coming-soon interest:** The "Register interest" dialog is a real form, because a driver in a city we
  have not opened yet otherwise reaches a dead end and leaves. First name optional, email required,
  mobile optional, explicit consent ("I agree to be contacted when Tires4Today opens in my city.").
  It stores a city, the one contact detail, the locale and attribution, and nothing else. It never
  creates a lead, never contacts a shop, never reserves anything and never counts toward bookings,
  installs or expansion thresholds.
- **Interest API:** `POST /api/public/interest` returns 201, 200 for a repeat from the same email or
  phone in the same city (so a second tap cannot inflate demand), and 422 with a `problems` list. A live
  city is refused with a pointer to start a request instead. `GET /api/admin/interest` returns the
  registrations and `demand_by_city`, which is the shop-onboarding signal: it shows where drivers are
  waiting, so calls are aimed at the cities that already have demand.
- **Verification:** 27 backend lead tests plus 15 interest tests (42 Checkpoint 7 tests); full backend
  suite 113 passed with the same 14 by-design directory failures as before (three-city seed); frontend
  70 of 70 across 7 suites; production build compiles. The no-writes test was amended to allow exactly
  two public write routes, the lead and the interest route.
- **Held:** Tag, merge to `main`, deployment.

---

## Checkpoint 8 — Lead routing and shop workflow

- **Status:** Built (all five deliverables); awaiting Sam's review, nothing deployed
- **Approved date:** 2026-12-08
- **Governing model:** `ROADMAP.md` section 1a — the driver finds the tires first, the request is the
  gate, and availability is confirmed with the shop after the ask. Read it before changing this area.

**Scope.** Routing and operator assignment; shop alert and confirmation recording; quote creation and
acceptance; booking after confirmation; lead status tracking.

**Built**
- Prospect intake from Sam's 348-shop master list: preview, per-row reasons, duplicate detection by
  name or phone per city, call-stage mapping, the onboarding order (cities with drivers waiting and no
  shops first), call recording, and prospect-to-shop conversion into an `onboarding` shop.
- `backend/routing.py`: ranks what can answer a request (linked shop, then the offer the driver picked,
  then cheapest agreed price), records the assignment and its reason, sends one private message to the
  shop that carries no driver details, accepts a phone call as "asked", and records the answer as still
  available (price required), a different set (what changed required), gone, or no answer.
- A signed shop may hold agreed offers before it launches. Agreeing a price and being visible to
  drivers are two separate gates: `offers.evaluate_offer` versus its `for_public` mode.
- Booking gate: `routing.booking_blocked_reason` returns why a booking cannot happen, and
  `availability_state.can_book` is false until a confirmation is recorded.
- `/admin/leads?lead=<id>` availability panel: offers to ask about, the ask (email or phone), the four
  answers with price, appointment and note, the conversation trail, and either "Booking blocked:
  reason" or "Availability confirmed time".
- `backend/quotes.py`: the quote drawn from a recorded confirmation, priced from the shop's answer (an
  operator override is allowed and written to the event trail), carrying a 72-hour expiry, superseding
  any earlier live quote, and refusing when the request has no tire size or is not a pair/set.
- Acceptance and booking: `/api/admin/quotes/{id}/accept` records that the driver said yes, and
  `/api/admin/leads/{id}/booking` sets the lead to `booked`. The booking is refused without a
  confirmation, again without an accepted quote, again on an expired quote, and again for a past
  appointment. Lead status now runs `new` -> `matched` -> `quoted` -> `booked`.
- `LeadQuotePanel` under the availability panel: the quote in play with its hours left, the
  replacement form pre-filled from the confirmation, the acceptance, and the booking with the
  appointment pre-filled. A booked lead offers no further quote or booking.
- The driver's own page at `/q/{token}`: the set, the all-in price, the shop and its address, the
  appointment and the hours left, with one explicit "Accept this quote". The token is the only
  credential and it grants exactly one quote; the public payload is an allow-list, so no contact
  detail and no pipeline field can reach the page. `POST /api/public/quotes/{token}/accept` is the one
  public write in the flow: it moves a `sent` quote to `accepted`, is idempotent, refuses an expired or
  superseded quote, records the event with actor `driver`, and books nothing. Copy is governed by
  section 1a: the shop confirmed the set and the price, nothing is paid, and the driver pays the shop
  in person. No hold, no booking and no checkout is ever implied.
- The notification that carries the link: `POST /api/admin/quotes/{quote_id}/send` emails the driver at
  the address they already gave - no new contact detail is collected for it - with the set, the price,
  the appointment and the link, in the city's own timezone. Email only; SMS stays parked. The link is a
  credential, so it is returned to the operator and never logged or written to the event trail, and a
  failed delivery is shown as a failure with the link still on screen to read out. The send is recorded
  with its channel, transport and outcome, and it neither accepts the quote nor messages the shop.

**Not built**
- No SMS: a driver who gave only a mobile number gets the link read out rather than a text.
- Nothing after the booking (install, commission, referral fee).
- Any publishing or driver contact from this checkpoint's actions: a confirmation opens the gate, it
  does not message anyone.

**Verification (local, after the fifth slice, 2026-12-09)**
- Backend 212 passed, 14 by-design failures unchanged by name and count (the same set as before this
  checkpoint's slices). New: 35 availability tests, 22 quote/booking tests, 9 driver-link tests, 11
  notification tests.
- Frontend 112 of 112 across 11 suites (13 quote panel tests and 7 driver-page tests among them);
  production build compiles.

**Held:** tag, deployment, migrations against any hosted database.
