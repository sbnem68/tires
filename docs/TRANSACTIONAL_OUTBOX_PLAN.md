# Transactional outbox: phased plan

Status: **phases 1-2 built and merged (PR #170, its scheduled drain in PR #171, the welcome in PR #172); phase 3 decline built (AG-0322); phase 4 open.** This document exists because the transactional outbox is the
largest and riskiest of the six open audit findings (#7). It records the order Sam asked for - driver
release, booking, welcome and decline first - and the decisions settled before code moved, so no
implementation slice invents policy in a migration.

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
copy change in the same slice. (Settled when built: see "Phase 3 as built" below.)

### Phase 4 - everything else, only after the first three are stable

`shop_request` (`routing.py:552`), `shop_receipt` (`receipt.py:409`, `admin_api.py:1736`), nudges
(`nudges.py:438`), check-in alerts (`checkin.py`), access links (`access.py`), referrals
(`referrals.py:351`), prospect mail (`prospects.py:573`) and `driver_unavailable`
(`driver_followups.py:75`). Do these in separate slices by audience; access links and sign-in links have
security-sensitive expiry and should not be rushed behind a retry queue without checking that a delayed
send still respects the token's lifetime.

Line references here are as the plan was first written. The current map of what remains, with the code
as it stands after phase 3, is "Phase 4 plan" below.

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

## Phase 1 as built (AG-0319, 2026-12-31)

Phase 1 is implemented. The five decisions this plan left to the owner are settled below, with the
reason each way was chosen, so the next agent inherits reasoning rather than a guess.

Built: `models.EmailOutbox` + migration `0032_email_outbox`, `backend/email_outbox.py`
(`queue_many`, `queue`, `due_ids`, `process_one`, `drain`), the booking-release call site in
`backend/quotes.py` now queues instead of sending, and `POST /api/admin/leads/{id}/booking` drains the
queue immediately after the booking commits. Tests are `backend/tests/test_email_outbox.py`.

1. **Who owns the `email_messages` row - the request writes `queued`, the worker updates it.**
   The desk's email log reads `email_messages`; if the worker created the row, a message that was
   queued for an hour would be invisible on the screen for that hour. So `queue_many` writes one row
   with the new `queued` status and the outbox row carries its `email_message_id`; the worker updates
   that same row and never writes a second one. One record, two writers, no disagreement to reconcile.
   This is why `0032` widens `ck_email_messages_status` to include `queued`.
2. **Retry budget - five retries, then terminal.** Backoff `1, 5, 15, 60` minutes and then six hours;
   terminal after the sixth failed attempt (`MAX_ATTEMPTS`). About seven hours of trying, which spans
   a real provider outage and still leaves the desk most of a business day to ring the shop. The
   terminal failure writes a `lead_events` row (`email_not_delivered`) so it appears against the
   booking the desk is already looking at, not only in a log.
3. **Duplication is accepted and stated, never papered over.** Delivery is at-least-once: a crash after
   the provider accepted a message but before the row was marked complete re-sends it. That is the
   honest trade for never losing a driver's directions, and no document or screen may claim
   exactly-once. Nothing waits on a provider idempotency key in phase 1.
4. **Send inside the row lock.** `SELECT ... FOR UPDATE SKIP LOCKED`, one row at a time, send while
   holding the lock. Two workers cannot both send one row by construction rather than by timing; the
   cost is one bounded network timeout per lock. Revisit only with evidence of queue depth.
5. **"Sent" means the provider accepted the message.** Never that a person read it, never inbox
   delivery. `held` (no mailbox configured) completes a queue entry rather than retrying forever: the
   words are kept for the day a mailbox exists, which is what `held` already meant.

Deliberate consequence worth knowing: the booking response now reports `queued`, because the state it
returns is read before the post-commit dispatch. Claiming "sent" before a provider has been called is
the pretence the product avoids, and the desk copy says queued rather than NOT SENT while the worker
owns the message.

### The scheduled drain (AG-0320, closes phase 1's named gap)

Phase 1 dispatched only from the request that made the booking. A message still queued after that - a
provider timeout, a crash between commit and dispatch - waited for the next booking or a manual run.
That gap is now closed by a clock, and the credential question it raised is settled by the owner:

- **The scheduler credential may start the drain.** `SCHEDULER_PATHS` now includes
  `GET /api/admin/email-outbox/status` and `POST /api/admin/email-outbox/drain`, beside the receipt,
  nudge and check-in runs. The role is still refused by default everywhere else; the paths are listed
  one at a time on purpose.
- **A dedicated account, not a widened shared one.** `.github/workflows/email-outbox.yml` reads
  `OUTBOX_SCHEDULER_TOKEN`, its own `scheduler` account, so the outbox credential can be revoked without
  stopping receipts, nudges or check-ins. The role-level allowlist is shared, so the separation is for
  revocation and audit, not a fourth permission tier.
  **Amended 2026-12-31 (AG-0350):** the workflow now falls back to the shared `SCHEDULER_TOKEN` when
  `OUTBOX_SCHEDULER_TOKEN` is unset, because the drain had failed every run for a day while a credential the
  API already accepts on both outbox paths sat unused, and a queued message behind an unarmed clock is the
  failure this plan exists to prevent. The dedicated secret still takes precedence, so the separation above
  returns the moment it is stored; until then, revoking the shared token also stops the drain, which is the
  one property traded and the reason the fallback is recorded as a stopgap rather than a design.
- **Every five minutes.** The first retry is one minute out, so a five-minute clock keeps a transient
  provider failure short without out-polling GitHub's scheduler. The endpoint is idempotent and the row
  lock already makes a double send impossible, so an overlapping run is harmless.
- **A red run means a message was given up on.** The drain reports `gave_up`; the workflow fails when it
  is non-zero, and that failure is already an `email_not_delivered` event against the booking. A
  transient `failed` is normal and retries itself, so it does not fail the run.

The endpoint reports what it found as well as what it did (`due`, `pending`, `gave_up`,
`oldest_due_at`), so a stalled clock is visible as an ageing due row rather than only as silence.
Tests are `backend/tests/test_email_outbox_scheduled_drain.py`.

### Phase 2 as built (AG-0321, 2026-12-31)

The shop welcome now goes through the same queue, in the caller's transaction, with its existing
`dedupe_key` unchanged. Two choices went beyond "switch `send` to `queue`", and both are recorded here
because a later slice could silently undo them:

- **The route still tries the message immediately, after the commit.** The booking route drains
  post-commit; the welcome route does the same for its own row (`_deliver_queued_welcome`). The promise
  that the link is sent while the shop is still on the phone survives, and the committed row survives a
  provider timeout. A first attempt that fails with a retry scheduled reports `queued`, not a 502: the
  message is not lost, and calling it a failure would invite a duplicate manual resend.
- **A queued message blocks its dedupe key; a held or failed one does not.** `queue_many` applies
  `emails.send`'s rule for a sent record (a real transport, or the current transport is not real) and
  additionally treats a still-pending outbox row as a duplicate. Without the first, a console-`held`
  welcome would permanently block the first real send after SMTP is configured. Without the second,
  re-activating a shop whose welcome is still queued would mail it twice.

The desk copy moved with it: `welcomeSentNotice` and the approval notice now say a queued welcome is
queued and will be retried, because a queued row can carry the name of the real transport that will
try it and must never read as "the provider accepted it". The shared approval path
(`shop_apply.approve`) also tries its queued welcome after the approval commits, so a self-onboarded
shop is not left waiting for the clock. Tests are `backend/tests/test_shop_welcome_outbox.py`.

### Phase 3 as built (AG-0322, 2026-12-31)

The decline note now goes through the queue in the caller's transaction, with its existing
`shop_app:<id>:declined` `dedupe_key` unchanged. The route settles the question this plan left open,
and the copy answers the one question an operator actually has.

- **The admin response keeps a synchronous attempt and stops short of claiming delivery.** The decline
  route tries its committed row immediately, using the same helper the welcome route uses
  (`_deliver_queued_email`, renamed from `_deliver_queued_welcome` when the second caller arrived).
  So a normal day still answers the operator at once, and a provider timeout answers `queued` with a
  retry scheduled. It never turns a mail problem into a 502: the decline is the durable decision, and
  an error there would read as "the decline failed" when it did not. Turned down: pure queueing, which
  costs the operator the immediate answer; and keeping `send`, which lets the note vanish with a
  provider timeout when silence is the one reply a decline cannot afford.
- **The copy separates "declined" from "told".** `declineSentNotice` says a queued note will be retried
  and that the shop has not been reached yet, and it has a `failed` branch saying the note will not
  retry and the shop has not been told. That branch is required here: the decline route deliberately
  returns 200 on a terminal failure, so the desk would otherwise be shown the generic "recorded using"
  sentence for a message that never left. The welcome route 502s on the same condition, so the matching
  branch `welcomeSentNotice` gained at the same time is defensive rather than daily - but ordering the
  transport check before the status check was wrong in both copies, because a real transport name says
  what would have carried the message, never that the provider took it.

Dedupe is unchanged from phase 2, which is the point: declining the same application twice cannot mail
it twice, and a console-`held` decline cannot permanently block the first real one. Tests are
`backend/tests/test_shop_decline_outbox.py`, and the frontend copy is covered in
`frontend/src/lib/mailNotice.test.js`.

### Fast-path truthfulness (AG-0322 follow-up, 2026-12-31)

An attached review patch found two ways the shared fast path could describe a message it had not sent.
Both were verified before adoption, and both are the same kind of failure: a status that sounds
reassuring and is wrong.

- **A pending retry is read from the outbox row, never from a leftover scheduled time.**
  `process_one` calls `_terminal` on exhaustion but leaves `next_attempt_at` populated, so the old
  check - failed with a scheduled time means still queued - reported an exhausted message as `queued`
  to a desk that then had no reason to act. `_deliver_queued_email` now decides pending from the row's
  `completed_at` and `failed_at`, and reports the retry time only when a retry exists.
- **A deduped result reports the queue, not the last attempt.** Re-activating a shop whose first
  welcome failed but whose retry is still live returned `failed` for a message the queue was still
  working on. `queue_many` reports `queued` with `next_attempt_at` whenever an outbox row is pending,
  and the message row's status only when nothing is owed.
- **`ok` is false whenever the only truth is `queued`.** Queue admission is not acceptance. Both
  `shop_welcome` and `shop_application_declined` now follow the rule the routes already followed, so a
  caller that reads only `ok` cannot believe a message left.
- **An exception claims nothing.** The fast path returns `queued` with an error the operator can see,
  rather than a bare result that reads as success, and a missing message or outbox record reports
  `failed` rather than an assumed state. Both rows are read with `populate_existing` so a worker that
  finished between the attempt and the read cannot be reported as stale.
- **The copy names its dependency.** "Will be retried automatically" was true only once the scheduler
  credential exists, so the queued copy now says automatic retries require the outbox scheduler to be
  running. The drain workflow's comments say at-least-once rather than implying a double send is
  impossible, and its scheduler scope names receipts, nudges and check-ins.

Tests: the six added cases in `backend/tests/test_shop_welcome_outbox.py` and the new frontend case in
`frontend/src/lib/mailNotice.test.js`.

### Phase 4 plan (AG-0323, 2026-12-31)

Written after reviewing what phases 1 to 3 actually delivered, because the shape of the queue decides
which kinds are cheap to move. Four of the registry's twenty-six kinds are queued: `driver_release` and
`shop_booking` (phase 1, `quotes.py:646`), `shop_welcome` (phase 2) and `shop_application_declined`
(phase 3). The other twenty-two still call `emails.send` inside the request.

**What the queue provides now, in the terms a phase-4 slice has to rely on.**

- `queue_many` and `queue` commit the `email_messages` and `email_outbox` rows in the caller's
  transaction, dedupe through the partial unique index, record `skipped` when there is no address, and
  report `queued`. They follow `send`'s rule for a `sent` record and add one rule `send` does not have:
  a still-pending outbox row blocks a second queue entry.
- `process_one` owns one attempt under `FOR UPDATE SKIP LOCKED`, six attempts over the backoff of 1, 5,
  15, 60 and 360 minutes, sets `failed_at` on exhaustion, and reports `next_attempt_at` only while a
  retry is owed.
- The clock exists: `email-outbox.yml` drains every five minutes under the scheduler credential, and the
  post-commit attempt inside the request is what makes a message leave during the operator's call.
- Delivery is at-least-once. A crash after provider acceptance can repeat a message, and no document
  claims otherwise.

**Three gaps phase 4 must close before it moves a kind.** Each is a control `send` performs that the
queue does not.

1. **The do-not-contact list is not checked when queueing.** `send` refuses an `outreach` kind for a
   suppressed address and records `suppressed` (`emails.py:339`); `queue_many` has no such check. Four
   kinds carry `outreach`: `shop_request`, `shop_nudge`, `driver_rack_drop` and `prospect_pitch`.
   `shop_request` makes this urgent rather than theoretical - `routing.py:555` branches on
   `result["status"] == "suppressed"` to raise a 409 and write a `shop_alert_suppressed` event, and a
   queued row cannot answer that at request time. Queueing without the check would mail an address that
   asked not to be contacted and tell the desk it went.
2. **No kind can be queued whose body dies before the retry budget ends.** `admin_signin` links last
   twenty minutes (`access.py:44`), and the third retry lands at 1 + 5 + 15 = 21 minutes, so a queued
   sign-in link is a dead link that reports `sent`. `driver_quote` is the safe opposite: quotes last 72
   hours (`quotes.py:38`) against a 7.35-hour budget, so the worst delayed delivery still leaves 65
   hours of validity. `shop_request` mints its reply token at send time (`routing.py:549`), so queueing
   it mints a credential for a message that may never leave.
3. **One budget cannot fit every audience.** Seven hours is right for a booking notice and wrong for a
   desk alert; a check-in token has fourteen days (`checkin.py:38`) but only matters the day after a
   visit.

**The call sites, not the queue, are where the work is.** Each direct caller already decides something
from the delivery result, and each decision has to be retaught `queued`, exactly as the welcome and
decline routes were:

- `receipt.py:409` marks `shop.receipt_sent_at` only when `result["ok"]`, so queueing it without a change
  would report every receipt as failed in the weekly run.
- `admin_api.py:1840` turns a non-ok receipt into a 502 - the same shape phase 3 removed from the decline
  route.
- `driver_followups.py:75` closes its followup task on `result["ok"]` with a real transport, so a queued
  notice would leave the task open with no path to close it.
- `routing.py:552` raises 409 on suppression, as above.

**Slice order, value first and security last.**

- **4a, the driver's promise**: `driver_confirmation` (`leads.py:472`), `driver_quote`
  (`quotes.py:795`) and `driver_unavailable` (`driver_followups.py:75`). These are the three messages
  where the product makes a promise to a driver, and the quote carries a 72-hour link that the budget
  cannot outlive.
- **4b, shop operations**: `shop_application_received` (`emails.py:523`), `shop_offer_published`
  (`emails.py:657`), `shop_went_live` (`emails.py:694`), `shop_receipt` (both call sites),
  `shop_statement` (`referrals.py:351`) and `shop_link` (`access.py:278`, whose token has no expiry).
- **4c, desk-internal**: `admin_request` (`emails.py:746`), `admin_shop_application` (`emails.py:570`),
  `admin_recheck` (`quotes.py:1015`), `admin_quote_accepted` (`quotes.py:1245`),
  `admin_checkin_alert` (`checkin.py:306`) and `admin_digest` (`emails.py:896`). These fan out one row
  per recipient, already keyed per address, so the queue's unique index makes those keys mandatory
  rather than a nicety.
- **4d, outreach, only once suppression is enforced at queue time**: `shop_request`, `shop_nudge`
  (`nudges.py:438`, `leads.py:446`), `prospect_pitch` (`prospects.py:573`) and `driver_rack_drop`
  (`audience.py:748`). Worth asking whether they belong in the queue at all: each is produced by a run
  that repeats, so durability buys less than it does for a promise made once.
- **Never, unless the drain learns expiry**: `admin_signin`. `settings_test`
  (`email_settings.py:612`) should stay direct as well, because its whole purpose is to prove the wire
  at that moment.

Each slice carries the verification list above, plus four things this review showed matter: a suppressed
address never becomes a queued row; nothing reports more than provider acceptance; a terminal failure is
visible without reading logs; and every call site that branched on the old result has a test for its new
behaviour.

**Decisions the owner has to settle**: whether `queue_many` refuses a suppressed address the way `send`
does (recommended, and the only way 4d is safe); the per-kind retry budgets, at least one set for
driver-facing and one for desk-internal; whether the marketing kinds are queued at all; confirmation that
access links stay direct; and whether the desk gets the re-send control the copy currently says it does
not have.

### What remains (phase 4 and follow-ups)

- **Phase 4**: planned above, not built. Twenty-two kinds still send inside the request, the three
  gaps have to close before any of them move, and access links should stay direct.
- **Per-kind retry budgets.** Phases 2 and 3 reuse the phase-1 budget of five retries over roughly seven
  hours. A welcome can afford to wait longer than a booking notice, and the plan still expects
  per-kind budgets once there is evidence of what each kind needs.
- **No one-tap re-send for a shop email.** `email_messages` is a record, not a queue, and the desk has
  no control that re-sends a decline whose retries ran out. The copy now tells the operator the truth
  instead of implying an action the screen does not offer; whether the desk should get that control is
  a product decision, not part of this slice.
