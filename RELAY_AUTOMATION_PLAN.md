# The relay, the desk and earned automation

The single map of who sees what, which loop each screen closes, and which manual step has earned the
right to become automatic. Written 2026-12-09 in answer to Sam's ask: "check the full plan for the admin dashboards and the
interaction with drivers and shops, and make the plan that keeps the build intuitive and extremely
valuable to a shop while letting manual work become automation that stays accurate and timely, driven by
actionable feedback in both directions."

This document does not restate the plans beside it; it puts them in one order and settles the question
none of them answers on its own: **how a person's work turns into a rule, and what evidence permits
that.** Read with:

| Document | What it owns |
|---|---|
| `OPERATOR_DESK.md` | The day: queue order, the Today screen, the receipt, the Monday run |
| `PROPOSAL_SHOP_RELAY.md` | Five shop-facing features judged against the code (A-E) |
| `PROPOSAL_SHOP_NUDGES.md` | The nudge scheduler, its triggers, and whether the upsell is a real edge |
| `ONBOARDING_SHOPS.md` | The first ten minutes a shop spends with us |
| `SHOP_AFTER_THE_CALL.md` | Yes on the phone to a shop that stays, week by week |
| `ONBOARDING_BUILD_PLAN.md` | What "usable" meant, slice by slice, all of it built |
| `ROADMAP.md` §1a, §12 | The binding product model, and the honest gap list by actor |

Nothing here changes the product model: no stock is held, no booking is taken, no payment is processed,
no driver detail reaches a shop, and a shop never publishes itself outside the measured band.
Everything below is design for capability that model already permits.

## 1. Three loops, one number each

Every screen in this build belongs to exactly one loop. A screen that belongs to none of them is a
dashboard nobody opens.

| Loop | Who moves it | The one number | Where it is read today |
|---|---|---|---|
| Demand | Driver: request in, price out, install recorded | request → install, and the minutes to first answer | `GET /api/admin/metrics` (eight-stage cohort), `GET /api/admin/desk` |
| Supply | Shop: keep four prices true, answer every ask | answer rate, freshness, installs won | `GET /api/admin/shops/{id}/receipt`, `GET /api/shop/{token}` (`week`) |
| Desk | Operator: chase, ask, record, publish | minutes per request, and how many steps were a tap | `GET /api/admin/relay/queue`, `GET /api/admin/desk` |

The design rule that follows, and that the desk already obeys: **the headline is the thing that expires
first, never the thing that is easiest to count** (`backend/desk.py:34-42`). A second rule applies to
every new screen: it must either shorten one of these loops or make one of these numbers trustworthy. A
screen that only displays is a cost, because it has to stay true every week.

## 2. What actually exists (measured on `main` at `d8844ca`)

Not remembered, read from the code.

### 2.1 The driver — no account, four screens, one link back

| Surface | Route | What it captures |
|---|---|---|
| City landing, wizard, deck | `/:citySlug`, `/tire-match` | vehicle, size + `tire_size_source`, need, budget, urgency, contact method, consent, full attribution block |
| The request | `POST /api/public/leads` | the lead row, idempotency key, throttle (20 per connection per 10 min) |
| The quote page | `/q/:token` | `quote_accepted`, `recheck_requested` (24-hour age, 6-hour cooldown) |
| Interest in an unopened city | `POST /api/public/interest` | city-level demand counts |

The driver is told who confirmed a price and when, sees the five "all in" inclusions part by part, and
can ask for a fresh check in one tap. What the driver cannot do: correct or withdraw a request, ask for
a text rather than an email, or tell us the install happened (D5, D3 in `ROADMAP.md` §12a).

### 2.2 The shop — one link, seven answers, no account

| Surface | Route | What it captures |
|---|---|---|
| The page | `GET /api/shop/{token}` | the whole page in one read: live/needs-a-tap counts, a visibility reason, capacity, `week` (its own two numbers), offers |
| Weekly ritual | `POST .../offers/{id}/confirm`, `.../confirm-all`, `.../pause` | `confirmed_via`, `confirmed_at`, pause reason |
| Change or add | `POST .../offers`, `.../offers/{id}` | publishes inside the self-publish band - 20%, at least $25, at most $300 (`intake.inside_publish_band`) - else held for review (`intake.py`) |
| The ask | `/r/:token` | `confirmed` / `alternative` / `unavailable`, a note, and one of four windows (today/tomorrow, morning/afternoon) |
| First ten minutes | `/shop/{token}/start`, `POST .../profile`, `.../numbers`, `.../step`, `.../quiet` | the four beats, the details the desk wrote down, the reminder switch |
| Monday receipt | email, `receipt.py` | requests sent, answered, rate, outcomes, quotes, bookings, installs, fee owed |

The shop's page already answers "am I visible, and if not why" with the same sentence the operator sees
(`offers.shop_visibility_reason`, one wording, two screens). That is the pattern to keep: **one rule,
two audiences, never a second paraphrase.**

### 2.3 The desk — six screens, about fifty routes

| Screen | Question it answers | Reads | Writes |
|---|---|---|---|
| `/admin/desk` | What expires first this morning? | `GET /api/admin/desk` (queue + receipts + funnel + email panel) | copy the ask, send receipts |
| `/admin/leads` | What happened on this request, and what next? | lead, events, availability, quote, visit | assign, ask, availability, quote, send, accept, booking, visit |
| `/admin/offers` | What is showing, and what needs publishing? | offers, freshness, photos | publish, pause, confirm, import, photos |
| `/admin/shops` | Which shops are visible, fresh and worth a call? | shops with went-live, self-published, demand | patch, listing cap, rotate link, welcome email, receipt |
| `/admin/prospects` | Who do we call next in this city? | prospects in demand order | patch, convert |
| `/admin/accounts` | Who can get in, and as what? | accounts with `last_seen_at` | create, role change, revoke |

Only one screen writes a lead (`/admin/leads`), by design, so the desk can never become a quieter second
way to change a request (`OPERATOR_DESK.md`, "Two actions live on the screen, and only two").

### 2.4 What already runs without a person

| Runs | Trigger | Gate |
|---|---|---|
| Quote drawn and emailed from an answer | shop tap or operator entry | `quotes.auto_quote_after_answer`; skips loudly with a reason |
| Monday receipts | `monday-receipts.yml`, 13:00 UTC Mondays | dry run without `confirm`; stamped after a successful send |
| Shop nudges | `shop-nudges.yml`, daily 13:00 UTC | three triggers only: `first_price_missing`, `request_waiting`, `dormant`; opt-out switch on the shop page |
| Price publishes inside the band | shop edit | ±30% of the previous price, else review |
| Uptime and health | `uptime.yml`, every 15 min | three retries, red on failure |
| Test suite | `tests.yml` on every push | 511 pass / 14 by design |

That is five automations, and each one is bounded by a rule and leaves a row behind. This is the
precedent the ladder in §5 is built on: automation in this build is **a bounded rule with an audit
trail**, never a background process with good intentions.

### 2.5 Two places where the runbook and the code disagree

Found while auditing, both small, both worth fixing before anything in §5 is attempted.

> **Both closed in Slice A (AG-0089, branch `build/slice-a`).** What follows is the state as found, kept
> because the finding is the reason the slice exists. The recheck now has its own row at the top of
> `Today` (`relay._recheck`, ordered ahead of the chase list in `next_action`), and a "gone" answer now
> produces the alternatives from `routing.candidates` on the desk row with the shop that said no filtered
> out (`relay._gone`), takes the lead off the chase list, and both copy lines were rewritten to promise
> only what one operator action keeps.

- **A recheck has no row on the desk.** `OPERATOR_DESK.md` says a recheck is "the warmest thing in the
  funnel short of an acceptance - so call the shop before anything else in the queue", and that the lead
  "carries `recheck_requested_at`... sorted on by the desk". It does not. `recheck_requested_at` is
  written (`quotes.py:519`) and read only to render the quote page and the lead panel
  (`quotes.py:461`, `leads.py:391`). `relay._waiting` selects `status == "new"` with no shop assigned, so a
  recheck lead - already quoted - cannot appear in either list, and neither `desk.py` nor `relay.py`
  mentions the field. The email still goes out (`notifications.send_operator_recheck`), so the signal
  arrives and then has nowhere to live.
- **"Gone" promises alternatives the build does not send.** The shop's own page says under the third
  choice: "We stop asking, and the driver gets the closest alternatives" (`shop_reply.py:57`), and the
  driver's confirmation email repeats it (`notifications.py:122`). No route, page or email produces those
  alternatives: `routing.candidates` can compute close-but-not-exact sets for the operator's call
  (`routing.py:116`, `:214`), and nothing hands them to the driver. A promise in copy with no code behind
  it is the one failure this build cannot afford, because the whole premium is "every price you see was
  confirmed this week".

Both are recorded as `N1` and `N2` in §4 and sequenced in §8 as slices A and D.

## 3. Every signal, and whether anything consumes it

The asymmetry to fix: this build captures more than it uses. A captured signal with no consumer is a
cost that looks like progress. This is the complete inventory.

| Signal | Written where | Consumed by today | Verdict |
|---|---|---|---|
| `offer.confirmed_at`, `confirmed_via` | `shop_offers` | freshness, receipt, self-published list | used |
| `offer` pause + reason | `shop_offers` | freshness, desk | used |
| Ask outcome (3 values) + note | `lead_events` (`shop_availability_*`) | lead panel, receipt, quote | **partly** - no reason taxonomy (§7.1) |
| Ask window chosen | `shop_confirmation` JSONB | quote date, booking | used |
| `recheck_requested_at` | `leads` | email to operator, quote page | **unused by the queue** (N1) |
| `quote_accepted` | `lead_events`, `quotes` | funnel, booking | used |
| Install recorded, `came` | `installs`, `lead_events` | receipt, fee, funnel | used |
| `lost_reason` | `leads` | no-show note only | **thin** - one reason, one path (§7.1) |
| Lead notes (free text, both sides) | `leads.notes`, event notes | read by a person | **unstructured** |
| Email `held` / `failed` + error | `email_messages` | EmailPanel on the desk | **no triage or alert** (§8 F) |
| Nudge sent, opened, stopped | `shop_nudges` | `nudges/recent` | used |
| Demand by size in a city | computed `admin_api._demand` | operator only | **not shown to the shop** (§7.2) |
| Interest by city | `interest_registrations` | prospects ordering | used |
| Prospect call outcome | `prospects` | demand order | used |
| Funnel stage rates | `metrics.py` | desk | used |

Three rules follow, and they should be enforced in review rather than in a table:

1. **No new signal without a named consumer.** If the row will only ever be read by a person scrolling,
   it is a note, and it goes in the event's `notes`.
2. **Every consumer has a screen or an email.** A signal that only reaches `lead_events` teaches nothing.
3. **A signal that could demote an automation must be wired to it** (see §5.4). Otherwise automation
   gets more confident the less it is checked.

## 4. The gap list, consolidated and ranked

Everything outstanding from `ROADMAP.md` §12, the two proposals, `OPERATOR_DESK.md`'s "still missing",
plus the four the audit found. Deduplicated, and ranked by what it unblocks rather than by effort.

**P0 — the loop cannot close without these**

| # | Gap | Why now | Effort | Blocked on |
|---|---|---|---|---|
| G1 | SMTP and a real `EMAIL_REPLY_TO` | every email-dependent thing below, including all automation in §5, is `held` until this exists (D2) | S | **Sam: credentials** |
| G2 | N1, the recheck row on the desk | the warmest signal in the funnel currently lands in an inbox and nowhere else | S | **done, AG-0089** |
| G3 | N2, alternatives for a "gone" answer | copy already promises it; the promise has no code | M | **done, AG-0089** |
| G4 | First owner account in the hosted database | 0 accounts; `ADMIN_TOKEN` is the only key to `/api/admin/*` | S | **Sam: name, email** |
| G5 | One real shop, `is_demo = false`, three published prices | every offer a driver sees is invented (D1) | L | **commercial** |

**P1 — makes the shop's side worth opening**

| # | Gap | Why | Effort |
|---|---|---|---|
| G6 | Ask inbox on the shop's page: requests waiting on it, beside its prices | an ask that only arrives by email is invisible to the shop that missed the email (new, §7.3) | S |
| G7 | Shop history: last four weeks of requests, answers, installs, receipts | the link is the only credential, so its page is the only place history can live (S2) | M |
| G8 | Demand on the shop's page, reusing `_demand` | the best reason to add a fifth price is that eleven drivers in its city asked for a size it does not list (§7.2) | S |
| G9 | Bulk paste/CSV intake behind the same token | a shop with thirty sizes re-types thirty forms (S1) | M |
| G10 | Out-the-door flags on the shop's side: see and set what "all in" covers | the shop confirms a price without seeing the list it is confirming (C) | M |
| G11 | Shop 360 page on admin: listing, receipt, link, automation rung, one place | today the operator assembles this from four screens (new) | S |

**P2 — makes the operator's day answerable**

| # | Gap | Why | Effort |
|---|---|---|---|
| G12 | Activity view: who signed in, published, sent, changed a role (A4) | names are stamped on events and surface on one lead only | M |
| G13 | Lead inbox paging past 200 and a filtered CSV (A3) | "who did we quote last month" is a SQL question | S |
| G14 | Scheduler and workflow visibility on Today (A7) | whether Monday is armed is currently invisible | S |
| G15 | Error sink and a stalled-ask alarm (A2 second half) | a 500 storm passes the health probe; nothing pages | S-M |
| G16 | Driver erasure and request correction (A6, D5) | a deletion request is currently a migration | M |
| G17 | `last_seen_at` shown on Accounts (A5) | the column exists; no screen shows it | S |
| G18 | Restore rehearsal with a date (A8) | nobody knows what a bad import costs | M |
| G19 | Lead-time buffer per shop (D) | an answer without a notice window is not an appointment | S |

**Deliberately not scheduled**: SMS (D3 — A2P registration and cost before value), a driver photo
upload (vehicle fields deliver the same check), a deposit or card on file (E — breaks §1a), more than
four slots as a revenue lever (sells listing space that does not convert), and any second place to
write a lead.

## 5. Earned automation: the ladder

The core proposal. Today the operator sends every ask by hand, and `OPERATOR_DESK.md` is right that this
is correct for the first shops: it is how we learn what shops say and which of them answer at all. But
"correct for the first shops" is not a policy, and without one the manual work either never automates or
automates on a hunch. So: **a shop climbs a ladder, one rung at a time, and the evidence for each rung is
counted from rows the product already writes.**

### 5.1 The four rungs

| Rung | Name | Who acts | What the operator sees |
|---|---|---|---|
| 0 | Manual | operator sends, records, quotes | the request in the queue, as today |
| 1 | Drafted | the ask is composed with its three links, operator taps send | one click per request, and the wording is never retyped |
| 2 | Auto-ask | the system sends the ask to this shop when a matching fresh price exists; operator is told it went and chases only if the clock runs out | "sent, awaiting" with a countdown; the chase list keeps working |
| 3 | Auto-relay | auto-ask and auto-quote, and the shop's chosen window is offered to the driver without an operator in the path | an exception list: only what needs a person |

Rung 1 is already possible and is the default the desk is built for. Rung 2 is where the operator's time
comes back. Rung 3 is the ambition, and it is the only rung that could produce a wrong price, so it needs
the hardest gate.

### 5.2 The gates, in measured numbers

A rung is earned per shop, per city, and never re-earned automatically after a demotion. The numbers
below are proposals for Sam to set; they are written as defaults so the build has something to test
against, not as facts.

| To reach | Evidence required (all of it, from `lead_events` + `shop_offers` + `installs`) |
|---|---|
| 1 Drafted | `status = active`, a verified email, at least one fresh published price |
| 2 Auto-ask | 8 asks in the last 30 days, answer rate ≥ 80%, no ask older than 4h unanswered in 14 days, price fresh at send time, zero price disputes, shop never paused itself |
| 3 Auto-relay | 12 asks, answer rate ≥ 85%, ≥ 60% of answers usable with no operator edit, zero disputes, two consecutive receipts sent and not disputed, and the shop has been on rung 2 for 14 days |

"Answer rate" is the existing receipt number (`receipt.shop_receipt` → `answer_rate`, built from
`ANSWER_EVENTS ∩ ASK_EVENTS` so an answer to someone else's request cannot flatter it), not a new
definition; `receipt.week_numbers` already gives the same pair as asked/answered for the shop's page.

"Usable with no operator edit" is a new count and the only new field this design needs: the availability
screen records whether the operator changed anything before the quote went out. Without it the third gate
cannot be measured, and a gate that cannot be measured is a mood.

### 5.3 Where the state lives

One integer and two columns, on the row that already owns the relationship: `shops.automation_level`,
`shops.automation_changed_at`, `shops.automation_reason`. Not a table, not a per-city matrix until a shop
works in two cities. The evidence is derived on read from events, exactly as the receipt is, so there is
no second set of counters to keep true and no migration to backfill. The operator's shop row shows the
rung, the numbers that earned it, and the one thing standing between it and the next rung - the same shape
as the receipt's "one ask" rule.

### 5.4 Demotion, and the shop's own switch

Automation falls immediately, with an event recorded, on any of: an ask unanswered past 6 hours; a price
dispute; a driver quote later found wrong; a `recheck_requested` on an automated quote; or the shop
tapping its own switch. The shop's page carries **"let Tires4Today send requests for me"** - on by default
only at rung 2 and above, off the moment the shop touches it, and never turned back on by the system. A
shop that is going away for a week can therefore stop the noise without a phone call, which is also
`SHOP_AFTER_THE_CALL.md` §9's "switching off, without a conversation".

Two rails on the ladder itself:

- **Automation never invents a price.** At rung 2 and 3 the ask still carries the shop's own last
  confirmed price; if it is stale by send time, nothing is sent and the desk is told why. This is the rule
  the self-publish band already keeps in the other direction.
- **Automation never accepts for the driver and never books.** A tap from the shop produces a quote and
  nothing more; the driver still accepts, and a person still records the install.

### 5.5 What this changes for each actor

For the operator: the queue stops being "every request" and becomes "requests no shop can answer, plus
the shops that have not earned rung 2 yet". The desk's arithmetic already counts `calls_now` versus
`one_email` (`desk.py:43-44`); rung 2 makes the second number do the work and shrinks the first.

For the shop: the promise becomes reciprocal and legible. It keeps four prices true, so it gets asked
first among equals (`relay._rank`'s turn count, `relay.py:63-101`), and once it answers reliably the
requests arrive without anyone dialling it. The receipt explains the rung in one sentence, because a
shop that can see why it is being asked more often is a shop that keeps answering.

For the driver: the same product, faster. The measured value of the ladder is time-to-first-answer, which
is the funnel's `requests → asked` gap in `metrics.py`. If rung 2 does not move that number, it is not
worth its risk and should be withdrawn - that is the test, stated before the build rather than after.

## 6. The screens, and the question each answers

The admin surface should stay at seven screens plus one. Any addition must replace a question, not add
one.

| Screen | Question | State |
|---|---|---|
| Today `/admin/desk` | what expires first? | built, with the recheck row and the gone alternatives (G2, G3 - AG-0089) |
| Request `/admin/leads` | what happened, what next? | built, needs paging and export (G13) |
| Shops `/admin/shops` | who is visible, fresh, worth a call? | built, needs the 360 page and the rung (G11) |
| Offers `/admin/offers` | what is showing, what needs publishing? | built |
| Prospects `/admin/prospects` | who do we call next? | built |
| Accounts `/admin/accounts` | who can get in? | built, needs `last_seen_at` (G17) |
| Activity (new) | who did what, and when? | missing (G12) |
| Metrics (in Today today) | is the funnel moving? | built; move to its own view only when it outgrows the panel |

Two layout rules worth keeping explicit, because they are what makes the desk feel intuitive rather than
thorough:

- **One read, one screen.** `GET /api/admin/desk` is a single response and Today renders it; no screen
  assembles its picture from five calls, because a slow screen is a screen the operator stops opening on
  a busy morning.
- **The ask is copied, never paraphrased.** "Copy the ask" puts the exact words on the clipboard
  (`relay.shop_ask_text`), so the email, the text and the phone call cannot drift apart. This is also why
  the automation must reuse that same text generator rather than a scheduler's own wording.

## 7. The three feedback mechanisms worth building

Feedback is only useful if it changes a decision. These three each do, and each reuses a rule that
already exists.

### 7.1 An answer becomes a reason code

The shop already chooses one of three outcomes and may leave a note. The note is where the useful
information goes to die, because it is prose. Add a closed list behind the same tap - `has_it`,
`other_brand`, `other_size`, `no_stock`, `price_moved`, `closed_that_day` - recorded as
`lead_events.payload.reason`, and give the operator's availability screen the identical list so a phone
call produces the same data as a tap. Then the desk can answer three questions it currently cannot:

- which shops say "no stock" rather than "price moved" (a supply problem, not a relationship problem);
- which sizes are structurally unserved in a city (feeds demand, §7.2, and the prospect call script);
- which shops answer "gone" so often that their listing is fiction (a renewal conversation, early).

This is additive and needs no migration: `LeadEvent.payload` is JSONB and `routing.OUTCOMES` already
names four outcomes. The work is the list, the two screens, and a test that the shop's tap and the
operator's entry write the same event shape.

### 7.2 Demand reaches the shop as a number, not a pitch

`admin_api._demand` already computes the sentence - *"11 drivers asked for 205/55R16 in the last 30 days
and you have no price for it"* - and it is only visible to the operator. Put it on the shop's own page
and in the Monday receipt as the receipt's single ask, because it is the one upsell that is a fact rather
than a lever (`PROPOSAL_SHOP_NUDGES.md` §6.3: chase conversion through value the shop can see). A shop
that fills its empty slots with sizes drivers actually asked for is a shop whose four prices convert,
which is the whole renewal argument.

### 7.3 The shop sees what is waiting on it

Today the only place an ask exists is an email and the lead panel. If a shop owner is under a lift, the
page it opens at the counter should open with *"2 requests are waiting on you"* and the same three taps.
The data is one query away (leads assigned to this shop, unconfirmed, not closed) and reuses
`shop_reply.record`, so the taps and the email write the same events. This is the cheapest change in the
document and probably the highest-yield: it converts a channel the shop must remember into a screen it
already opens.

## 8. The sequence

Six slices, in the order that makes each one useful. Effort is S (a session), M (a day or two), L (a week).

**Slice A — the promise and the warmest signal (G2, G3).** Add the recheck section to
`relay.queue`/`desk.today` and order it first, as `OPERATOR_DESK.md` already promises; build the
alternatives answer for a "gone" (`routing.candidates` already ranks close sets, and the driver's quote
page is the natural place to show them). Two defects in the current build closed, both with tests, no new
concepts. Accept when: a recheck appears at the top of Today within one refresh, and a "gone" produces
either alternatives or an honest sentence saying we are still looking.

**Slice A: done (AG-0089, `build/slice-a`).** What shipped, so Slice B can build on it rather than
around it: `relay._recheck()` (a request is open until a newer confirmation, a newer sent quote or an
acceptance answers it; the row carries the lead, set, shop, price and minutes waited), `relay._gone()`
(the alternatives come from `routing.candidates`, capped at `GONE_ALTERNATIVES = 3`, with the shop that
said no excluded, and the row says plainly when nothing else is priced), `_awaiting_shop` taking a
`skip` set so a lead whose shop answered leaves the chase list, `recheck`/`gone` counts and lists on
`/api/admin/desk`, recheck first in `next_action` and in the headline, and two new sections on
`AdminDeskPage`. The driver's quote page still shows no alternatives: the slice makes the promise true
through one operator action on the desk, not by adding a page. Showing them to the driver directly is
Slice D's business, and the copy now says "the closest alternatives we can confirm" so nothing overclaims
in the meantime.

**Slice B — the shop's page earns its visits (G6, G8).** The ask inbox, then the demand number. Both read
from rows that exist; `_demand` moves into a shared module so the operator screen and the shop page
cannot drift. Accept when: a shop's page shows its waiting requests with working taps, and the same
sentence appears on the operator's shop row.

**Slice C — the 360 page and the rung (G11, §5.3).** The per-shop page the operator currently assembles
by hand: listing, receipt, link, last four weeks, the automation rung with the numbers behind it, and one
action. The rung is displayed read-only first - no behaviour change, just the measurement - so the gates
in §5.2 can be checked against real shops before any of them sends anything.

**Slice D — history, reasons and the desk's arithmetic (G7, §7.1, G13).** Four weeks of history on the
shop page, the reason code list on both screens, paging and a CSV on the lead inbox. This is the slice
that makes "what did this do for me" answerable in one place rather than three.

**Slice E — the ladder acts (G1, then §5.2-5.4).** Blocked by SMTP; do not start before G1. Rung 2 for
shops that have earned it, then rung 3 gate-by-gate, with the demotion path built before the promotion
path - a system that can only promote is not safe to switch on. Accept when: a shop at rung 2 receives an
ask with no operator in the path, the chase list still catches a silence at 6 hours, and a dispute drops
it back to rung 1 with the reason written down.

**Slice F — the desk notices its own failures (G15, G14).** An error sink, a stalled-ask alarm that fires
when something automated has been silent too long, and a line on Today saying whether the schedulers
actually ran and when. Cheap, and the prerequisite for leaving slice E unattended.

**Slice 0 — the way in, built first (AG-0086).** Not in the original six, and added ahead of all of them
because every slice below ends with a sentence someone has to read - and until now the only people who
could read it were the people holding a token. `/access` takes an address, emails a one-use link, and the
link becomes a 12-hour session named after the person; a shop asks the same page for the link it already
has. This is not decoration: the ladder in §5 gates on *which named operator* confirmed an ask, and a desk
with one shared token cannot answer that at all. It also makes decision 1 below visible rather than
theoretical - a deployment with no SMTP now says so on the page a person reaches when they are locked out,
instead of accepting a request and silently dropping it.

Order rationale: A closes two existing promises before adding any; B and C are the shop's half and make
the supply loop visible to the person who supplies; D makes the numbers defensible; E is the only slice
that changes who acts, so it goes after the measurement exists; F makes E safe to leave alone. Slice 0 came
first only because it needed no credential and unblocked the measurement of who did what.

## 9. Decisions needed

Recorded rather than assumed, since each changes what gets built.

1. **SMTP credentials and `EMAIL_REPLY_TO` mailbox** (blocks G1, E, and every email in §5). Since AG-0086
   this is also the switch that makes the access portal real: the link route, the tables and the page exist
   and pass their tests, but on a deployment without SMTP the email is recorded `held` and the page says
   so. Setting the two variables turns the same code from honest refusal into working sign-in - no further
   build needed.
2. **The first owner account** - name, email, role (blocks G4; the command is in `OPERATOR_DESK.md`).
3. **Approve, change or reject the gate numbers in §5.2.** They are defaults, not findings.
4. **Whether rung 3 should ever auto-quote without a person** - the honest answer may be "rung 2 is the
   ceiling until there are twenty shops", which is a legitimate outcome of this document.
5. **Whether a driver-side post-install feedback tap is wanted.** It would be first-party and stored as
   an event, never a rating widget or a third party; it is not scheduled above because the receipt
   already carries the shop's outcome and a bad rating with no remedy is worse than silence.
6. **Tax table per province** (D7), because "all in" is the one number this product rests on.

## 10. Rails

Unchanged, and repeated here because every slice above touches them:

- no stock held, no booking taken, no payment processed, no driver detail to a shop;
- a shop never publishes itself outside the measured band, and never at all in the operator's absence
  beyond ±30% of its own last price;
- automation never invents a price, never accepts for the driver, and never sends without a fresh one;
- one screen writes a lead, and one wording serves two audiences;
- no analytics, cookies, pixels or third-party scripts, in any environment;
- every automated action leaves a row naming what it did and why, so a person can always answer "why did
  this shop get that email".

## 11. What this document changes elsewhere

- `ROADMAP.md` §12d gains a pointer: the ordering above supersedes the previous six-step list where the
  two disagree, and nothing in §12 is contradicted - it is grouped.
- `OPERATOR_DESK.md`'s "still missing" list is now scheduled: the alternatives page is G3/slice A, the
  per-shop page is G11/slice C, the demand on the shop's page is G8, and the Monday scheduler has since
  been built (`monday-receipts.yml`, AG-0051).
- `PROPOSAL_SHOP_RELAY.md` items B and C: B is built (the shop sees the car), C's shop-facing half is G10.
  Item A's "structured propose a time" is half built - four windows exist on the reply page, a custom time
  does not.
- `PROPOSAL_SHOP_NUDGES.md`: unchanged and now measurable - the nudge's effect is the freshness number in
  the same receipt the ladder's gates read.
