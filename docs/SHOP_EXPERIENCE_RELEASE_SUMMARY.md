# Release review summary: shop experience change set

For the release reviewer, from `docs/SHOP_EXPERIENCE_STATUS_LOG.md`. Read that log for per-finding detail and `docs/SHOP_EXPERIENCE_REVIEW_PATCH.md` for acceptance criteria on what remains open.

## What this release is

One change set responding to a twenty-finding shop-experience audit, at commit `0c40561` on base `0b3010a`. It is a conversion-focused release: it removes silence and false claims at the moments a shop decides whether the product is working. It is not a completion of the audit.

## Coverage, stated plainly

- 14 of 20 findings are improved but partial.
- 6 of 20 are untouched: transactional outbox, expired rack slot, explicit new/used condition, photo retry, outreach suppression, private-link lifecycle.
- None of the 20 is fully closed. Do not announce this release as resolving the audit.
- The follow-on "costs the most shops" list is largely addressed at the desk-facing layer: decline email, second-location loss, never-activated nudge, photo ask, capacity exclusion, real application count, shared freshness sentence. Pending-application reminders are desk-facing only, and acquisition source, bounce ingestion and the email-only channel remain open.

## Four changes that need explicit sign-off

1. **Booking contract change.** Booking a shop at full, zero or unknown capacity now requires `override_capacity`, `shop_confirmed_capacity` and a nonempty `note` together, and records the override on the lead. Existing admin clients that book without them will receive 409 in exactly those cases. Positive-capacity shops with room are unaffected. Client note: `docs/CAPACITY_CONTRACT_CHANGE_NOTE.md`. This is the only change requiring coordinated deployment.
2. **Closed-market silence.** A shop activated while its market is closed receives no activation email. This is deliberate: the alternative send claims visibility the public gate denies. It is the one remaining "hears nothing" case, and product may want to revisit it by changing the visibility filter, not the copy.
3. **Deduplication behaviour.** A second location of the same business now creates a second application. Per-business application counts will rise. Intended, but the desk should expect it.
4. **Stricter capacity gate.** Zero and unknown capacity no longer silently allow a booking on the theory that an operator booking implies shop confirmation. Expect more 409s at the desk until operators learn the override flow.

## Verification status

- Backend: 901 passed, 14 failed on the dataset the project's CI uses (`seed.py --review-cities-only --with-demo-offers`). Those 14 are exactly the node IDs `.github/workflows/tests.yml` deselects as known failures. They are not caused by this change set, and they are not proven healthy either; do not treat the suite as fully green. A fully seeded directory is the wrong fixture here and produces 90 failures, so it cannot be used to confirm them.
- Frontend: 531 passed across 51 suites.
- Concurrency: `tests/test_concurrent_booking_last_slot.py` proves two real PostgreSQL sessions racing for a one-bay day produce exactly one booking. It was validated by mutation: removing the shop row lock makes it fail with both bookings succeeding. Previously the suite only exercised the lock serially.
- Not verified anywhere: real email delivery, provider bounces, production migration rehearsal.

## Release conditions

1. Run migration `0029_price_not_showing_nudge` before the nudge code deploys.
2. Deploy the admin client change with, or before, the backend; do not let old clients book blindly through 409s.
3. Stage a walk through both entry doors, including a full-capacity booking, a closed market, a second location and a declined application.
4. Keep the six open findings on the release risk list; several are customer-visible promises the code does not yet keep.

## Recommendation

Approve for staged release with the four sign-offs above. Withhold any statement that the shop-experience audit is closed.
