# Shop experience: status log for the next agent

Last updated: 2026-12-30. Base commit `1dfdb2b` (merge of PR #165); the three findings below were closed after `6f6fae3`. This file records what is implemented, what was deliberately left open, and which decisions a reviewer has already made, so the next change does not reopen settled ground or mistake a partial fix for a complete one.

Read alongside `docs/SHOP_EXPERIENCE_REVIEW_PATCH.md`, which carries the safeguards review's acceptance criteria for the open items. This log supersedes that document's status table where the two disagree, because this log reflects the merged state of both audit responses.

## What landed

One change set covering the twenty-finding shop-experience audit plus the follow-on "findings that would cost the most shops" list:

- `backend/quotes.py`, `backend/routing.py` — per-local-midnight capacity day boundaries (DST), strict capacity gate at booking.
- `backend/shop_apply.py` — region- and branch-aware application matching and deduplication.
- `backend/emails.py` — decline email, publish email, one shared freshness sentence, live-claim suppression in closed markets.
- `backend/nudges.py`, `backend/models.py`, `backend/alembic/versions/0029_price_not_showing_nudge.py` — `price_not_showing` nudge for shops that posted a price and never went live; new nudge kind behind a widened check constraint.
- `backend/admin_api.py` — real application count, oldest-first paging, decline response reports the composed email.
- `backend/receipt.py`, `backend/referrals.py`, `backend/offers.py`, `backend/intake.py`, `backend/access.py` — truthful receipt copy, statement arrival references, visibility labels, founding-fee waivers, link-recovery dedupe, reminder selection.
- Tests: `backend/tests/test_conversion_gap_fixes.py` (18 new) plus additions to `test_ag0272_hardening_and_relay.py`, `test_checkpoint9_receipt.py`, `test_checkpoint8_quote_booking.py`, `test_shop_onboarding_loop.py`, `test_checkpoint11_release_gate.py`.
- Frontend copy and tests for exit, fee/waiver, live claims and quote panel.

## Decisions already made, do not silently reverse

1. **Capacity at booking is strict.** Zero and unknown capacity both refuse a booking unless the operator sends `override_capacity`, `shop_confirmed_capacity` and a nonempty `note`, which writes a `booking_capacity_override` lead event. An earlier draft allowed unknown capacity to book on the theory that an operator booking implies shop confirmation; that was rejected because it books drivers into visits the shop may not serve. If you change this, change the tests in `test_conversion_gap_fixes.py` and `test_ag0272_hardening_and_relay.py` together and record why.
2. **Receipt copy makes no ranking claim.** Answer speed is not a ranking input, so the receipt says replying promptly helps the desk get back to drivers sooner. Do not reintroduce "improves your ranking" or softer equivalents like "strong first choice".
3. **A closed market gets no activation email.** `emails.shop_went_live` returns `None` unless the city is public and at least one offer is publicly visible. A "saved and ready" variant was rejected as dead code, since closed-market offers are already filtered out of the public set. The accepted cost is silence in that case; if product wants a readiness note, change the visibility filter, not the copy.
4. **Deduplication treats a distinct address as a second location.** Same email, business and city with a different non-empty address creates a new application. A blank submitted address keeps the retry path, and a submitted address also matches a stored blank address. Per-business application counts will rise as a result; that is intended, not a bug.

## Gap register status

Resolved with tests: S1 declined application is told why; S2 digest surfaces waiting applications; S3 second location is no longer swallowed; S4 shop that posted a price and never activated is nudged; S5 both funnel emails share one freshness sentence; S10 receipt asks for missing photos and drops the ranking claim; S12 application count is the real queue and pages oldest-first.

Partial: S6 publishing notifies the shop and the digest names the oldest draft, but there is no rejection-with-reason path.

Deferred with rationale: S7 acquisition source (needs schema plus form capture); S8 bounce ingestion (provider integration); S9 email-only channel (product and consent decision); S11 excluding at-capacity shops (needs a shop-facing "full today" or it risks unfilled drivers); S13 branch identity on the shop record (schema change; S3's address matching is the prerequisite).

## Twenty audit findings

Partial: 1 sold stock, 2 zero/unknown capacity, 3 DST and last-slot racing, 4 premature live claim, 5 city and branch matching, 6 waiting-request reminder, 8 link recovery, 9 readiness follow-up, 10 founding fee, 11 statement references, 12 own-customer attribution, 13 shop exit, 17 long lists, 18 reminder and performance honesty.

Resolved after the merge: 14 expired rack slot, 15 explicit tire condition, 16 saved offer and photo retry (see the decision record below).

Open, untouched: 7 transactional outbox, 19 outreach suppression, 20 private-link lifecycle.

## Findings closed after the merge (14, 15)

**#15 explicit tire condition.** Creating an offer now requires the shop to say new or used. `intake.add_offer` refuses a body without a valid `condition` with a 422 and the sentence "Say whether these tires are new or used before saving the price." Editing a draft keeps the condition already on the row, because `values_from_body(body, existing=offer)` still falls back to the stored answer; the requirement applies to the moment a price is created, not to every edit. `ShopOffer.condition` keeps its `server_default="new"` for rows created by other paths (CSV import, migrations), and `offers.evaluate_offer` still rejects values outside new/used. The first-offer composer in `frontend/src/pages/ShopPage.jsx` starts with no condition selected, shows "(required)" beside the label, refuses to send the form until a pill is chosen, and says "Choose whether the tires are new or used." The implicit "new" default was the defect: it put a claim in front of drivers the shop never made.

**#14 expired rack slot.** An active offer past `valid_until` cannot show or be booked, so it no longer holds a listing slot. `intake._holds_slot` is now the single rule used by both `slot_capacity` and `_check_capacity`, and it excludes expired active offers. `intake._retire_expired_active` clears the active flag from every expired row for the shop, not just the exact size/package/condition being submitted, before the capacity count. That retirement has to happen first for two reasons: the shop should see the real number, and the partial unique index `uq_shop_offers_active_combo` is keyed on `status = 'active'` alone, so an expired active row would collide with a genuinely new price for the same combination.

Decision: **an expired draft keeps its slot.** A draft is unfinished work the shop can still complete; silently releasing it would throw away what they typed and could let another submission take the space they were editing. Only active rows are retired. `update_draft_offer` passes the offer being edited as `ignore`, so reopening or changing a draft does not count itself twice.

Concurrency: `_check_capacity` now takes `SELECT ... FOR UPDATE` on the shop row before retiring and counting, the same pattern `quotes.book()` uses for the last bay. Two prices submitted at the same moment at the slot limit cannot both pass a one-slot check. The lock is held until the request commits.

Tests: `backend/tests/test_offer_condition_and_expired_slots.py` (7 tests) covers refusal without a condition, explicit used accepted (and the used-tire flag still enabling), edit preserving the stored condition, an expired active price freeing a slot and being retired, `slot_capacity` not counting expired active but still counting expired drafts, a full non-expiring shop still refusing with 409, and two real PostgreSQL sessions racing for one free slot with exactly one winner. The concurrency test was mutation-checked: removing the `FOR UPDATE` makes it fail three runs out of three. Frontend: two ShopPage tests assert the unselected default and that submit is blocked with the explanation.

## Finding closed after the merge (16)

**#16 saved offer and photo retry.** A save that loses its response no longer creates a second price, and a photo that fails after the price is saved no longer looks like the whole submission failed.

- The composer now sends a `submission_key` with each save. `intake.add_offer` reads and validates it (64 characters maximum), returns the existing price with `already_saved: true` and "That price is already saved. Nothing was submitted twice." when the key is already on file, and stores it on the new row. If two identical submissions race, the `IntegrityError` handler re-queries the key and returns the winner's price rather than a 409. Migration `0030_offer_submission_key` adds a nullable `submission_key` column and a partial unique index `uq_shop_offers_submission_key` on `(shop_id, submission_key) WHERE submission_key IS NOT NULL`; CSV, admin and migrated rows leave it null.
- `photos.add` now returns the existing photo with `already_attached: true` when the identical sha256 is already on the offer, instead of a 409 "That picture is already on this offer." A retried upload after a dropped connection therefore succeeds and still produces exactly one photo. The twelfth-photo limit is unchanged.
- The frontend keeps one submission key per submission, resets it only after a successful save, and collects failed uploads as pending photos with the offer id already returned. The composer says "Price saved. N photo(s) ... still pending - retry ... below", shows each failed photo with its error and a per-photo retry button, and retries only that photo. A failed upload no longer reports the price as failed.
- Decision: **the composer owns the submission key, not the server.** A server-issued key would require a round trip before the save and could not survive the lost-response case it exists to fix. The key is regenerated after a successful save rather than reused, because the next price is a new submission.
- Decision: **a failed photo is held in memory until retry or refresh.** Persisting a draft upload queue would need a new store and a cleanup policy for abandoned photos; the price is already saved on the server, so a refresh loses only the retry convenience, not the submission. The copy says the photo is pending rather than saved.
- Decision: **a duplicate photo returns the existing photo rather than a conflict.** The caller's intent - have this picture on the offer - is already satisfied, and a retry cannot distinguish "already there" from "never arrived" without this answer.
- Bug found while testing: saving triggered the page's full loading state, which unmounted the composer and erased the "saved, photo pending" message and retry panel. `load` now takes a `quiet` flag and the add flow refreshes without the full-page skeleton, so the confirmation survives the refresh. This is a conversion fix, not only a test fix: the shop would otherwise never see the retry it was just told about.
- Tests: `backend/tests/test_offer_submission_retry.py` (3 tests) covers the same key returning the same offer, different keys creating two offers, and a retried photo returning the same photo id. `test_checkpoint8_offer_photos.py` updates the duplicate-picture test to assert the existing photo is returned once. Frontend adds a ShopPage test for a saved price with one failed photo and a per-photo retry that sends exactly one more request.

## Verification performed

- Merged tree on the CI dataset (`seed.py --review-cities-only --with-demo-offers`): 911 backend tests passed, 14 deselected known failures. The 14 are exactly the node IDs `.github/workflows/tests.yml` deselects as known failures; they are not caused by this change set, but they are also not proven healthy. Do not describe them as environmental: they are tests the project's CI suppresses. Reproduced node-for-node on a fresh database.
- A fully seeded directory (`seed.py` with no flags) is the wrong dataset for this suite: it makes 90 tests fail, because most suites assert the three review cities. Use the CI seed. Some of the 14 known failures pass under a full seed while others begin failing, which is why a full seed cannot confirm them.
- Both patches' targeted suites together: 100 passed.
- Frontend: 533 tests passed across 51 suites; ShopPage 38 passed; production build compiled.
- `git apply --check` against a pristine archive of `0b3010a`: clean.
- Migration `0029_price_not_showing_nudge` was applied to the test database. It must run before the nudge code deploys; its downgrade deletes `price_not_showing` rows before narrowing the constraint.
- Migration `0030_offer_submission_key` was applied to `tires_ci` and `tires_test`. It must run before the intake code deploys; without the column and partial unique index, saves carrying `submission_key` fail. Its downgrade drops the index and the column.

## Known risks for the next agent

- Booking is now a contract change. Any admin client that books a full, zero or unknown-capacity shop without the three override fields will receive 409. Coordinate deployment.
- A shop activated while its market is closed receives no email. This is the one remaining "hears nothing" case introduced by a fix rather than left by omission.
- Capacity bookkeeping now has real two-session concurrency coverage: `test_concurrent_booking_last_slot.py` for the booking bay and the slot-race test above for offers. Any future change that removes the `FOR UPDATE` on the shop row in `quotes.book()` or `intake._check_capacity` breaks those tests, by design.
- Email delivery, bounces and provider behaviour are not exercised anywhere in this suite. The phased transactional-outbox plan for finding #7 is `docs/TRANSACTIONAL_OUTBOX_PLAN.md`; it is a plan only, and its first phase moves driver release and the shop booking notice together.
- Photo upload retries now treat an identical sha256 as success and return the existing photo. Any client that relied on the old 409 to detect a duplicate must read `already_attached` instead. The twelfth-photo limit still refuses.
- The submission key is client-generated. A client that reuses one key for two genuinely different prices will receive the first price back with `already_saved: true`; the composer regenerates the key after each successful save for this reason.
