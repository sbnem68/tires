# Transactional outbox: phased plan

Status: **plan only, nothing built.** This document exists because the transactional outbox is the
largest and riskiest of the six open audit findings (#7). It records the order Sam asked for - driver
release, booking, welcome and decline first - and the decisions that must be settled before code moves,
so the first implementation slice does not invent policy in a migration.

Read with `docs/SHOP_EXPERIENCE_STATUS_LOG.md`, `AGENT_LOG.md` and the build-order document.

## The defect in one paragraph

`emails.send` composes a message, writes an `email_messages` row, and then calls
`notifications._send` **inside the caller's request transaction** (`backend/emails.py:286`). If the
provider times out, the request waits on the network; if the worker dies between provider acceptance and
database commit, the row can say `failed` while the driver received the mail, or say `sent` for a send
that never left. Nothing retries: the module's own docstring says the table "is a record, not a queue."
`emails.send_many_concurrent` widens the same window by sending two messages in parallel for a booking
release (`backend/quotes.py:645`). The audit's requirement is a committed queue row in the same
transaction as the business fact, a separate worker that drains it with bounded backoff, and a terminal
failure that reaches a person rather than disappearing.

## What already exists and should be copied, not reinvented

- `models.LeadNotificationJob` and migration `0027_lead_notification_jobs`: one row per lead, a partial
  index on `next_attempt_at WHERE completed_at IS NULL`, `attempts`, `last_error`.
- `backend/lead_notifications.py`: a worker that selects due rows `WITH FOR UPDATE SKIP LOCKED`, commits
  each job independently, retries with exponential backoff capped at six hours, and refuses to record a
  console send as delivered in production. Its docstring is explicit that delivery is at-least-once and
  that the provider-accept/DB-commit window can duplicate mail until the provider supports idempotency.
- `models.DriverFollowup` and migration `0028_journey_recovery_followup`: the same committed-outbox idea
  for a human task rather than mail.
- `email_messages.dedupe_key`: already prevents a second row for the same business event. The outbox
  should reuse that key as the queue's idempotency handle rather than create a parallel one.

## Phase order

Sam's order is the order below. Each phase is its own reviewable slice with its own migration only where
needed; do not combine phases in one PR.

### Phase 1 - driver release and booking (the pair that must not half-send)

Call sites: `backend/quotes.py` release path, where `send_many_concurrent` currently sends
`driver_release` and `shop_booking` after `session.flush()`.

Why first: a booking release is the moment a driver is told where to go. A lost driver message is a
driver standing in the wrong place; a lost shop message is a bay expecting nobody. The two are one
business event and must be queued together.

Shape:

1. Add `email_outbox` rows in the same transaction that writes `released_at` and the arrival reference -
   one row per recipient, carrying `kind`, `to_address`, `subject`, `body`, `dedupe_key`, `lead_id`,
   `shop_id`, `next_attempt_at`, `attempts`, `last_error`, `completed_at`, and a `payload` JSONB for
   headers. Bodies are composed before the queue insert, exactly as they are now, so the worker never
   needs request-scoped objects.
2. Keep the request path writing `email_messages` rows? **Decision required.** The safer first step is to
   let the worker own `email_messages` creation so one row means one attempt, and make the queue row the
   only pre-send record. If the desk's existing email log expects a row immediately after the request,
   keep a `queued` status on `email_messages` and update it from the worker; do not write two records
   that can disagree.
3. Replace `send_many_concurrent` at this call site with a single `queue_many(session, messages)` that
   inserts both rows before commit. The request returns "queued" outcomes; the desk sees the messages in
   the email log with a queued state rather than a transport result.
4. Worker: new `email_outbox_worker` modelled on `lead_notifications.process_one`, selecting due rows with
   `SKIP LOCKED`, claiming one row at a time, sending outside the row lock is **not** allowed in phase 1
   (keep the lock through the send, accept head-of-line blocking per row; a second worker can take other
   rows). Bounded backoff: 1 minute, 5, 15, 60, then every 6 hours, with a terminal state after a
   configured budget. Terminal failures write an operator-visible `lead_events` row and appear in the
   desk's pending list, not only in logs.
5. Tests: a queue row survives a provider exception and is retried; two workers cannot send the same row
   twice (row lock); a terminal failure creates the desk-visible event; a successful send marks the row
   complete and the `email_messages` row `sent`; the booking transaction rolls back and leaves no queue
   row.

### Phase 2 - shop welcome

Call site: `backend/emails.py:478` (`shop_welcome`), reached from activation/onboarding paths. The
welcome mail is the shop's first proof the product works, so it belongs in the durable path, but it is
not paired with a second recipient and can follow phase 1's worker unchanged. Add it by switching the
`emails.send` call to `queue`, with the existing `dedupe_key` unchanged. Test that a shop activated while
the transport is down still gets exactly one welcome when the transport returns, and that re-activation
does not send a second.

### Phase 3 - decline

Call site: `backend/emails.py:566` (`shop_application_declined`), called from
`backend/shop_apply.py:464`. A decline is currently composed and sent synchronously and its result is
returned in the API response. Queue it, but **decision required:** the admin response must stop claiming
the mail was delivered and say it was queued, or the route must keep a synchronous path for the operator
who wants immediate confirmation. The honest answer is queued plus a visible email-log state; record the
copy change in the same slice.

### Phase 4 - everything else, only after the first three are stable

`shop_request` (`routing.py:552`), `shop_receipt` (`receipt.py:409`, `admin_api.py:1736`), nudges
(`nudges.py:438`), check-in alerts (`checkin.py`), access links (`access.py`), referrals
(`referrals.py:351`), prospect mail (`prospects.py:573`) and `driver_unavailable`
(`driver_followups.py:75`). Do these in separate slices by audience; access links and sign-in links have
security-sensitive expiry and should not be rushed behind a retry queue without checking that a delayed
send still respects the token's lifetime.

## Decisions the owner must settle before phase 1 code

1. **Who owns the `email_messages` row** - worker only (one row per attempt) or request writes a queued
   row and the worker updates it. The second preserves the desk's current expectation but creates two
   writers; the first is cleaner and needs an email-log view change.
2. **Retry budget and terminal behaviour** - proposed: 5 attempts over roughly 7 hours, then terminal and
   desk-visible. A booking release that cannot be delivered must reach a person quickly; a welcome can
   wait longer. Per-kind budgets are likely right, but pick the default.
3. **Provider idempotency** - without a provider idempotency key, at-least-once means a crash after
   acceptance can duplicate a driver release. Decide whether phase 1 accepts that (and says so in the
   desk copy) or waits for a provider that supports a key. Do not claim exactly-once in any document.
4. **Send inside or outside the row lock** - phase 1 proposes inside, trading throughput for simplicity.
   Revisit only with evidence of queue depth.
5. **What "sent" means** - provider acceptance, not inbox delivery. Keep the existing wording discipline:
   no screen may claim delivery the product cannot prove.

## Verification the phases must carry

- A provider exception leaves the business fact committed and the queue row retryable.
- A process crash after provider acceptance is simulated and the duplicate risk is recorded, not hidden.
- Two workers racing one row produce one send.
- A terminal failure is visible to the desk without reading logs.
- Every phase runs the full backend suite on the CI seed (911 passed, 14 deselected at the time of
  writing) and the frontend suite (533) if any desk-facing copy changes.

## What this plan deliberately does not do

It does not change `emails.send` itself in phase 1. Rewriting the shared sender first would move every
email at once, which is the risk the phasing exists to avoid. The queue helper and worker are additive;
call sites move one audience at a time.
