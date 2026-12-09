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
- [x] CP3 BUILT & VERIFIED, awaiting approval — Wheel-Size embed + manual tire size entry (live widget blocked: Wheel-Size shows "Domain Not Authorized"; selection capture not built)
- [x] CP4 BUILT & VERIFIED, awaiting approval — Preferences (priority, budget cap, urgency), browser-only draft, hands off to Step 5
- [x] CP5 BUILT & VERIFIED, awaiting approval — Offer pipeline, publish/pause rules, admin API + page (token-gated, not account sign-in), `--with-demo-offers` ABC Auto demo partner + 4 offers, production guard
- [x] CP6 BUILT & VERIFIED, awaiting approval — Offer matching & display (exact size, package, city, condition, tire type, budget cap, no-match state); display only until CP7
- [ ] CP7 Lead capture, attribution, driver confirmation + operator alert (email), admin lead view, idempotency
- [ ] CP8 Lead routing & shop workflow (statuses; no booking before shop confirmation)
- [ ] CP9 Quote card, 72h expiry, acceptance, booking trail
- [ ] CP10 Installs, referral fees ($45 / $22.50), Friday reconciliation, weekly statement
- [ ] CP11 Admin dashboard polish (filters, search, mobile) + location management view + expansion gate
- [ ] CP12 Toronto multi-city test
- [ ] CP13 Production deployment + WordPress iframe/shortcode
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

## Open decisions for Sam
- Approve the updated Checkpoint 2 report (then CP3 may start; not before).
- Before public launch: restore the full location seed or split full-directory and three-city test suites.
- Minor: template meta description still reads "A product of emergent.sh"; fonts load from Google Fonts.
- Which checkpoint builds the real interest-registration form (CP1 collects no customer data)
- Do NOT deploy to Railway/Vercel until told. Separate production DB before CP13. Tax verification admin task before CP13.
- Expansion gate text when built: "Below expansion threshold — prospect research required." (Gatineau, Kingston)
