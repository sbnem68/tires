# Journey recovery follow-up: review handoff

This is a review patch, not a release. The base is the then-current `origin/main` at
`181e36612e0ee7db188b62cd7ee5e8cdaf4bd49a`. Do not treat tests or provider acceptance as
proof of production delivery. No hosted deployment, data migration, or live email was performed.

## What changes

- The desk-selected set is stored separately from the driver's original selection and used for the
  shop request and quote. Mismatched sizes fail closed rather than quoting a different set. The desk
  highlights confirmed leads without a quote for manual follow-up. A legacy repair action requires an
  operator to verify the actual set; it does not send a quote by itself.
- A shop's unavailable/retracted answer and a driver follow-up task commit together. The existing
  notification worker processes current tasks and retries; stale or non-email tasks require manual
  contact. The desk can record that contact with a note, even after reassignment. Provider acceptance
  is not proof of inbox delivery. Console transport is not treated as delivery.
- A shop can explicitly retract a previous yes from its portal. The desk must explicitly confirm
  contact with both parties and record a note before releasing a withdrawn booking for a new match.
  This does not automatically cancel external calendars, tell either party, or make a new booking.
  The old visit is hidden from the confirmed-visit list; the old quote must not release a later visit.
- Quote screens distinguish a failed latest attempt from an earlier provider-accepted send. Shop
  appointment times use the market zone; date-only referral values are not converted as instants.
  Early arrival/no-show records require an audited explicit override and explanation on the server.

## Migration and rollout gate

1. Obtain release and business-policy approval, including cancellation/rebooking, both-party
   notification, referral/billing and early no-show/arrival rules. Back up the database and verify a
   restore before applying the existing `0027` and the new `0028` in order. Coordinate a maintenance
   window, deploy compatible app and worker versions together, and verify database role/RLS access.
2. Migration `0028` backfills only unambiguous latest assigned-offer events for the currently assigned
   shop. Missing, conflicting, deleted or otherwise ambiguous history stays unassigned and requires
   human verification. Historical current unavailable leads generate **manual-only** follow-up tasks;
   there is no retrospective email blast. Check the desk queue immediately after migration.
3. Ensure the existing lead-notification worker is enabled and monitored. The new outbox is
   **at-least-once**, not exactly-once: provider acceptance followed by a worker crash before commit
   can produce a duplicate on retry. A provider-supported idempotency key or delivery ledger remains
   necessary to close that window. Monitor failures, task backlog and worker health. The worker holds
   database locks during delivery, so assess provider timeouts and contention before rollout.
4. Review pending follow-ups and unquoted confirmations (including legacy offers needing repair).
   Verify the shop's privacy boundaries, a two-offer same-shop journey, and booked withdrawal with
   both people before reassigning. For a size mismatch or an inactive/missing legacy set, resolve by
   an explicitly verified operational workflow; the patch does not invent a substitute offer.
5. In staging, verify real provider sends and failure/retry, duplicate-handling procedures, both
   Toronto and UTC browser settings, time-zone/DST transitions, booking/rebooking, and live shop
   portal behavior. Historical sends with identical event timestamps may have ambiguous ordering.
   Then obtain separate production release approval. A successful provider response is not a delivery
   receipt and a contact assertion is not proof that either person was actually contacted.

The desk follow-up and shop retraction lists are bounded; review pagination/backlog behavior before
high-volume use. Existing scheduled-policy questions and the earlier release approvals remain open.
