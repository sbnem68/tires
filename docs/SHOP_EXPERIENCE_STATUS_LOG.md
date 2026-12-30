# Shop experience: status log for the next agent

Last updated: 2026-12-30. Base commit `0b3010a` (AG-0313). This file records what is implemented, what was deliberately left open, and which decisions a reviewer has already made, so the next change does not reopen settled ground or mistake a partial fix for a complete one.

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

Open, untouched: 7 transactional outbox, 14 expired rack slot, 15 explicit tire condition, 16 saved offer and photo retry, 19 outreach suppression, 20 private-link lifecycle.

## Verification performed

- Merged tree on the CI dataset (`seed.py --review-cities-only --with-demo-offers`): 901 backend tests passed, 14 failed. The 14 are exactly the node IDs `.github/workflows/tests.yml` deselects as known failures; they are not caused by this change set, but they are also not proven healthy. Do not describe them as environmental: they are tests the project's CI suppresses. Reproduced node-for-node on a fresh database.
- A fully seeded directory (`seed.py` with no flags) is the wrong dataset for this suite: it makes 90 tests fail, because most suites assert the three review cities. Use the CI seed. Some of the 14 known failures pass under a full seed while others begin failing, which is why a full seed cannot confirm them.
- Both patches' targeted suites together: 100 passed.
- Frontend: 531 tests passed across 51 suites.
- `git apply --check` against a pristine archive of `0b3010a`: clean.
- Migration `0029_price_not_showing_nudge` was applied to the test database. It must run before the nudge code deploys; its downgrade deletes `price_not_showing` rows before narrowing the constraint.

## Known risks for the next agent

- Booking is now a contract change. Any admin client that books a full, zero or unknown-capacity shop without the three override fields will receive 409. Coordinate deployment.
- A shop activated while its market is closed receives no email. This is the one remaining "hears nothing" case introduced by a fix rather than left by omission.
- Capacity bookkeeping is only tested serially. The shop-row lock is exercised by the suite but not by two real concurrent PostgreSQL sessions; that test is still owed before relying on the last-slot guarantee.
- Email delivery, bounces and provider behaviour are not exercised anywhere in this suite.
