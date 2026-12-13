# Tires4Today Tire Match Intake System — Plan

Source of truth: the user's build brief (Checkpoints 0–14) + Addendum A–J.
Rule: one checkpoint at a time; STOP for approval after each; nothing outside the current checkpoint.

## Decisions (from user)
- Database: PostgreSQL (DATABASE_URL secret provided; SQLAlchemy 2 + Alembic + psycopg 3)
- Hosting: Railway (backend + Postgres) / Vercel (frontend). User connects own accounts.
- Notifications (CP7): real email; keep SMS pluggable for later.
- Drivers never sign in. Admin sign-in required when admin UI arrives (CP5). Admin email: sbnem68@gmail.com
- ABC Auto / Toronto Tire Centre are demo shops (is_demo), staging only.
- Assumption to confirm: Gatineau default locale fr-CA with en-CA supported.

## Status
- [x] CP0 Project setup & architecture — APPROVED with conditions (tag checkpoint-0-approved)
- [x] CP1 APPROVED (branch checkpoint-1-city-landing, merged to main) — City-aware landing page (/ottawa, /toronto, /hamilton; URL param capture; planned/onboarding/live/paused states; planned = noindex, no availability implied)
- [x] CP2 CONDITIONALLY APPROVED; both required fixes done and retested; awaiting Sam's approval of the updated report — Tire Match wizard steps 1–2 (branch `checkpoint-2-wizard-steps-1-2-continuation`). Do NOT start CP3 until approved.
- [x] CP3 APPROVED 2026-12-08 — Wheel-Size embed + manual tire size entry (live widget blocked: Wheel-Size shows "Domain Not Authorized"; selection capture not built)
- [x] CP4 APPROVED 2026-12-08 — Preferences (priority, budget cap, urgency), browser-only draft, hands off to Step 5
- [x] CP5 APPROVED 2026-12-08 — Offer pipeline, publish/pause rules, admin API + page (token-gated, not account sign-in), `--with-demo-offers` ABC Auto demo partner + 4 offers, production guard
- [x] CP6 APPROVED 2026-12-08 — Offer matching & display (exact size, package, city, condition, tire type, budget cap, no-match state); display only until CP7
- [x] CP8 APPROVED 2026-12-08 — Lead routing and shop workflow. Built: prospect import from Sam's shop master list with the onboarding order, call recording, prospect-to-shop conversion, the availability conversation (`backend/routing.py`), the operator panel on `/admin/leads`, and the quote with its 72-hour expiry plus the booking behind an accepted quote (`backend/quotes.py`, `LeadQuotePanel`). A booking is impossible before a recorded shop confirmation and again before the driver accepts the quote. The driver's own page at `/q/{token}` is built too, with the driver acceptance as the one approved public write, and the link is emailed to the driver by the operator (email only, the link never logged). The install and referral-fee cycle that followed it was built and approved under CP9 and CP10.
- [x] CP7 APPROVED 2026-12-08 (conditional on driver conversion and shop onboarding framing) — Lead capture (step 6), attribution, driver confirmation + operator alert (email), read-only admin lead inbox, idempotency, real coming-soon interest registration with demand-by-city for shop onboarding
- [x] CP9 APPROVED 2026-12-13 — Quote card, 72h expiry, acceptance, booking trail (audit closed the missing vehicle in the quote)
- [x] CP10 APPROVED 2026-12-13 — Installs, referral fees ($45 / $22.50), Friday reconciliation, weekly statement (payment route, statement generator and reconciliation view added in the audit)
- [x] CP11 APPROVED 2026-12-13 — Admin dashboard polish (filters, search, mobile) + location management view + expansion gate (referrals and locations views added in the audit)
- [~] CP12 BUILT, awaiting approval — Toronto multi-city test: Toronto Tire Centre and four demo offers, separate intake links per city, city separation covered by backend tests and a Toronto city-page test
- [~] CP13 IN PROGRESS, DEPLOYMENT BLOCKED — WordPress embed built (`wordpress/tires4today-tire-match`, the `[tires4today_tire_match]` shortcode with the production address fixed in code and a plain-iframe alternative) with six source tests, and `docs/CHECKPOINT_13_DEPLOYMENT.md` as the runbook. Not done and not permitted without Sam's approval: production deployment, custom domain, separate production database, live WordPress embed test, production lead flow
- [ ] CP14 Final end-to-end test

## CP0 delivered
- 15 tables via Alembic migration 0001 (upgrade + downgrade verified)
- Idempotent seed: 14 groups / 28 cities / 3 subareas / 348 planning count (metadata only, no prospect rows)
- /api/health, staging-only /api/system/architecture, internal review page
- 21 pytest tests passing (backend/tests/test_checkpoint0.py)
- README, .env.example files, railway.json, vercel.json

## CP0 known limitations
- Not deployed to Railway/Vercel yet (needs user's accounts); staging = preview URL + user's PostgreSQL.
- DATABASE_URL is currently shared by preview and live slots; a separate production DB is needed before CP13.
- index.html has a global noindex meta; must become per-page at CP1 launch approval.

## CP1 delivered
- Migration 0002 (tax_components_verified, cities.seo_indexable, lead_events.notes, Ottawa onboarding, 3 review cities listed)
- Public read-only API, pages /, /ottawa, /toronto, /hamilton, /tire-match notice, not-found
- Staging review bar (state preview + attribution inspector), attribution lib, per-page SEO
- 36 pytest tests; testing agent iteration_2 all passed
- GitHub: sbnem68/tires — main = approved work only; checkpoint branches for review. Push with GITHUB_TOKEN env (never store in remote URL).

## CP2 delivered — awaiting approval
- Step 1: public-API city selection, optional postal code and travel radius.
- Step 2: five need choices, with conditional winter-tire and repair follow-ups.
- Six-step progress indicator, back navigation, and browser-only progress restoration.
- The selected city stays separate from the original attribution record and its 30-day lock.
- No contact fields, lead creation, or server writes. No migration was needed.
- Strict city precedence: valid listed URL city > saved wizard progress > none (site-wide city never used).
- Analytics removed: no PostHog, session recording or platform script in the page template.
- Driver wording is neutral ("Next: vehicle and tire size (coming soon).").
- 29 frontend unit tests, 7 backend CP2 tests, 54 real-browser checks on the preview and 40 on the production bundle pass; build compiles.
- Canonical plan is ROADMAP.md; progress and test log are in AGENT_PROGRESS.md.

## CP7 delivered — approved 2026-12-08
- Step 6 asks for first name, mobile phone, optional email, preferred contact method (text/call),
  required consent ("I agree to be contacted about my tire request.") and optional notes.
- Each offer card has a "Request this offer" action; the list and the no-match state have
  "Request these options", which sends the request with no specific offer attached.
- `POST /api/public/leads` validates and returns 201 (or 200 for a repeated key), accepts `buy_2`/`buy_4`
  aliases, normalises NANP phone numbers, stores city/vehicle/size/need/preferences/location,
  attribution, the selected-offer snapshot and the consent text and timestamp.
- Idempotency: one key per page load, unique in the database, with IntegrityError race handling.
  A failed send keeps the driver's answers and retries with the same key, so no duplicate lead.
- Notifications: email first, transport chosen by environment (smtp | console | none, fail closed in
  production). A failed email never loses the lead; the outcome is recorded as a lead event.
- Admin lead inbox `GET /api/admin/leads` and `/api/admin/leads/{id}` behind `ADMIN_TOKEN`, plus the
  `/admin/leads` page with status/city filters and the `?lead=` deep link used by the operator alert.
- Privacy: contact details are never written to browser storage, and a sent request clears the saved
  wizard progress.
- Coming-soon interest is a real form: `POST /api/public/interest` (201/200 repeat/422, live city
  refused), storing city, one contact detail, consent and attribution, never a lead and never a shop
  contact. `GET /api/admin/interest` returns registrations plus `demand_by_city`, the shop-onboarding
  signal that ranks cities by waiting drivers.
- Tests: 42 backend CP7 tests (27 lead, 15 interest); frontend 70 of 70; production build compiles.
- Not built, by design: routing, shop alerts, quotes, booking, installs.

## Open decisions for Sam
- Approve the updated Checkpoint 2 report (then CP3 may start; not before).
- Before public launch: restore the full location seed or split full-directory and three-city test suites.
- Minor: template meta description still reads "A product of emergent.sh"; fonts load from Google Fonts.
- ~~Which checkpoint builds the real interest-registration form~~ — answered: built in CP7 (2026-12-08).
- Do NOT deploy to Railway/Vercel until told. Separate production DB before CP13. Tax verification admin task before CP13.
- Expansion gate text when built: "Below expansion threshold — prospect research required." (Gatineau, Kingston)
