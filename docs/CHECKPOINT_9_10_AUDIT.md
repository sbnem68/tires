# Checkpoint 9 and 10 audit, and Checkpoint 11 close-out

Audited 2026-12-13 against `ROADMAP.md` sections "Checkpoint 9 — Quote Card and Booking",
"Checkpoint 10 — Install and Referral Reconciliation" and "Checkpoint 11 — Admin Dashboard Polish",
plus the Location Directory Addendum rules quoted in §7.F/§7.G. This document records what was
checked, what was found, what was fixed in the same change, and what is deliberately left open. It is
a reading of the code in this repository, not a browser test of the hosted app: no admin token or
database was available in this environment, so backend tests were not executed locally and run first in
CI.

## Checkpoint 9 — Quote Card and Booking

**Verdict: complete in code, with one content gap now fixed.**

Verified present:

- 72-hour expiry is one constant, `QUOTE_TTL_HOURS = 72` in `backend/quotes.py`, and `expire_stale`
  moves a sent quote past its window to `expired`; the public payload reports `expired` and refuses
  acceptance from the link.
- Acceptance is the single public write, moves only `sent` to `accepted`, records the driver as the
  actor, and never books, notifies or changes lead status.
- The request stays the gate: before the desk's booking the public payload carries the shop's name and
  a postal area but no street, phone, postal code or counter person.
- After release, the booking trail is present: arrival reference, appointment, counter contact, and the
  "checked with the shop" lines.
- Price, set, brand, condition, size, inclusions, expiry countdown and recheck lines all appear in
  `public_state`.

**Gap found and fixed:** the quote content omitted the vehicle even though the request stores
`vehicle_year`, `vehicle_make` and `vehicle_model` on the lead. A quote that does not name the car is
ambiguous for a driver comparing two shops. `public_state` now returns a `vehicle` label built from the
driver's own description (no plate, no VIN, no lookup), and the quote page renders a "Vehicle" row only
when one was given. Tests: two new cases in `backend/tests/test_checkpoint8_quote_link.py` (label
composed; absent when empty) plus one assertion in `frontend/src/pages/QuotePage.test.jsx`.

## Checkpoint 10 — Install and Referral Reconciliation

**Verdict: all four deliverables now present in code.**

1. **Install record and fee calculation** — already existed. `Install` records lead, quote, shop,
   package, size, install value, the fee recorded at install time, completion and the statement week.
   Defaults are $45.00 per set of four and $22.50 per pair (`Shop.referral_fee_set_cents = 4500`,
   `referral_fee_pair_cents = 2250`), and the install stores its own fee so a later term change cannot
   rewrite money already owed.
2. **Payment-status tracking** — the column existed with `pending`/`paid`/`disputed`; the workflow did
   not. Added the operator write `POST /api/admin/installs/{install_id}/payment`, which is idempotent,
   sets or clears `paid_at`, and writes a `lead_events` row of type `referral_payment` with the actor
   and the from/to status.
3. **Friday reconciliation view and weekly statement generator** — the reconciliation view is
   `/admin/referrals` with owed/pending/disputed/paid totals and status, city and week filters. The
   statement generator is new: `GET /api/admin/referrals/statement?shop_id=&week=` returns one shop's
   week, the referred installs completed in it, the fee for each, totals, and the closing. A row action
   on the referrals table renders it. Two rules are enforced in code: demo installs are excluded by
   name, and payment instructions come from configuration
   (`REFERRAL_PAYMENT_INSTRUCTIONS`); when unset the statement says so instead of inventing bank
   details.
4. **Operator actions** — marking an install complete already existed in the visit flow; marking a fee
   paid, paid-to-disputed and disputed-to-paid is the new route and the buttons on `/admin/referrals`.

Reconciliation totals treat disputed money as still owed and paid separately, so a dispute cannot make
the amount owed look smaller than it is.

## Checkpoint 11 — Admin Dashboard Polish

**Verdict: deliverables 1–4 present; the dashboard is not declared approved.**

Already present before this change: Today desk, lead pipeline with new/matched/quoted/booked/completed/
lost/review-needed views, leads search and city/status/shop filters, shops, offers, prospects, missed
demand, accounts, settings.

Added in this change:

- **Reconciliation panels** (`/admin/referrals`): totals, filters, per-install status actions and the
  weekly statement panel. This also closes CP11's "pending payments" and "paid referrals" views.
- **Location management and expansion readiness** (`/admin/locations`): every market group with its
  supplied planning estimate clearly labelled as an estimate, and every city with imported prospects,
  contacted prospects, active non-demo partners, publishable offers, completed non-demo installs in the
  last full week, launch status and approval, and a gate reading. The gate is five active partners and
  ten completed referred installs in the most recent full Monday–Sunday week. Meeting it produces
  exactly "Expansion threshold met — awaiting Sam's approval."; nothing on the screen can launch a
  city, and the endpoint is read-only.

Deliberate limits recorded so a later agent does not "fix" them:

- A planning prospect count is never summed into partners, prospects or offers. It is displayed with
  its source and verification date, separately.
- Demo shops, offers and installs are excluded from every business number on the location view.
- An `expansion_overrides` row is shown as an exception with who approved it, never as a silent bypass.

## What was not verified here

- **Backend tests did not run in this environment** (no `sqlalchemy`, no `DATABASE_URL`). The new tests
  are written and compile, and CI runs them first; their results are the evidence, not this document.
- **Frontend tests did run locally**: full suite 37 suites / 379 tests passing, and `CI=false yarn
  build` (the same command CI uses) succeeds. `CI=true yarn build` fails on a pre-existing
  `react-hooks/exhaustive-deps` warning in `frontend/src/pages/AdminShopPage.jsx` that this change does
  not touch; CI sets `CI=false` for the build, so it is not a regression, but it will fail any local
  `CI=true` build until that line is fixed.
- **No browser pass** of `/admin/referrals` or `/admin/locations`: no admin token and no hosted admin
  session here. Layout on a phone is therefore unmeasured and rests on the shared classes the other
  admin tables use.

## Open items for Sam

1. **CP9 and CP10 approval.** Both are now complete in code but neither is approved. CP9's gap is
   closed and CP10's statement generator exists; approval is Sam's call, not an agent's.
2. **Payment instructions.** Set `REFERRAL_PAYMENT_INSTRUCTIONS` (and optionally
   `REFERRAL_STATEMENT_CLOSING`) before any statement is sent. Until then every statement states that
   instructions are missing, which is honest but not sendable.
3. **CP11 phone check.** The dashboard needs one real pass on a phone before its approval gate, since
   this audit could not open a browser.

## Approval, 2026-12-13

Sam confirmed checkpoints 9, 10 and 11 as complete, on condition that they add value to the project.
The approval rests on this audit plus the first fully green CI run of the audited code, run
`49077391469` on `main` at `077aa96`: backend **664 passed / 14 deselected**, frontend **382 across 38
suites**, log gate clean. Recorded in `AGENT_LOG.md` as AG-0174.

Two limits are part of the record, not hidden by the approval:

- The CP11 phone pass was never performed in a browser, here or in the audit. Its mobile layout rests
  on the same responsive classes the other admin tables use, not on a visual check.
- `REFERRAL_PAYMENT_INSTRUCTIONS` is still unset, so a weekly statement will say payment instructions
  are not configured rather than invent them. The workflow is complete; the payment details are a
  business input only Sam can supply.
