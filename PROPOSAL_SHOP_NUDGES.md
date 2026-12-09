# Proposal: the shop nudge scheduler, and whether the upsell is a real edge

Written 2026-12-09 in answer to Sam's ask: *"a scheduler that emails each location when it is onboarded,
so the 4 slots are quick to update, making it second nature for them to keep offers current and exposure
maxed. Take conversion to upsells beyond the 2 pairs / 2 sets into this. Plan it, make it top intuitive,
and tell me whether any of this is already upgradeable or even a good edge."*

Nothing here is built. This is a plan and an honest verdict, not a deploy.

## 1. The verdict first

**The nudge is the edge. The upsell is not, yet — and one of them is blocked.**

Three findings, in order of how much they matter:

1. **A signed shop can currently be invisible and nobody tells it.** Onboarding creates the shop with
   `status=onboarding` and issues a link, but no email is sent at that moment (`prospects.convert` writes
   the row; only the operator screen shows the link). Offers only appear to drivers when the operator
   publishes them *and* the price was confirmed inside `FRESHNESS_WINDOW_DAYS = 7` (`offers.py:270`). So the
   first week of a new shop's life can pass with zero prices on the site and zero contact. That is the
   leak this scheduler closes, and it is worth more than every polish item left on the list.
2. **The weekly receipt already says "open your own link" and never includes the link.** `receipt_text`
   (`receipt.py:247`) prints that sentence; the intake URL lives in `admin_api._intake_url` and is never
   put in the email. A shop that wants to act has to go find last week's email. That is a one-line fix
   with a bigger effect than any new email.
3. **SMTP is still unset in production**, so `notifications.transport_name()` returns `none` and every
   message is recorded as skipped (roadmap D2). Until that is armed, no scheduler — this one included —
   sends anything. It is the gate on the whole idea, not a detail.

On upsell: the current 4-slot limit is a *product* constraint before it is a revenue lever. It exists
because four prices is what a driver needs to see a real choice and what a shop can keep true in a
minute a week (`intake.py:SLOTS_PER_PACKAGE`). Selling more slots before there is traffic sells listing
space that does not convert, and every extra slot is another price that can go stale and quietly hurt
the thing the scheduler exists to protect. The upsell that *is* honest is narrower: fill the two empty
slots with sizes drivers in this city are actually asking for, and convert a pair buyer to a set of four.
Both can be built from data already in the database.

## 2. What already exists (and is therefore upgradeable, not new work)

| Piece | Where | Reusable as-is? |
|---|---|---|
| Shop link, no login, rotatable | `intake.issue_token`, `/shop/{token}`, `ShopPage.jsx` | Yes — every nudge links to it |
| One-tap confirm / change / pause per price | `intake.confirm_offer`, `shop_api.py` (4 routes) | Yes |
| Slot accounting: 2 pairs + 2 sets, "full" and an upsell sentence | `intake.slot_capacity` | Yes — the nudge quotes it instead of restating the rule |
| Freshness window and what makes a price private | `offers.py` (`FRESHNESS_WINDOW_DAYS`, `state`) | Yes — the nudge is *about* this rule |
| Weekly receipt email with real numbers | `receipt.receipt_text`, `run_receipts` | Yes, with the link added |
| Idempotent send + "who is due and why not" | `receipt.receipts_due`, `shops.receipt_sent_at` | Yes — copy this pattern exactly |
| A clock that runs without a person | `.github/workflows/monday-receipts.yml` | Yes — clone it for one more cron |
| A credential that can only do this one job | `scheduler` role, `admin_api.SCHEDULER_PATHS` | Yes — add two paths |
| Real demand per city and size | `lead.tire_size_normalized` (indexed), `shop.top_sizes` | Yes — the empty-slot nudge counts these |
| Ask email with three one-tap answers | `routing.shop_alert_text`, `shop_reply.py` | Yes, unrelated but it proves the pattern |

What does **not** exist: any onboarding email, any reminder about prices, any per-shop send history, any
notion of a paid extra slot, and any delivery/bounce handling.

## 3. The scheduler, designed around one action per email

Four emails, each carrying exactly one thing to do and one link. Never two asks in one message.

### 3.1 `onboarded` — the minute the shop says yes

Sent when the shop is created from a prospect (or when the operator first issues its link, whichever is
first), once.

- Subject: `Your Tires4Today link — 4 prices, about a minute a week`
- Body, in this order: what the listing is (2 pair prices and 2 sets of four); the link; the three things
  the page does (confirm, change, pause); what happens if a price is not confirmed for a week (it stops
  showing to drivers — said plainly, because it is the reason to come back); one question the operator
  actually needs answered: *"how many installs a day can you take?"* (`install_capacity_per_day`, already
  a column, already gates visibility in `offers.py:131`).
- No price, no logo, no pictures, no "welcome to the family". It is an operating instruction with a link.

### 3.2 `first_price_missing` — 48 hours later, only if the shop still has nothing

- Subject: `One price is enough to start`
- One sentence, the link, and the honest consequence: a shop with no prices cannot appear in results.
- Suppressed forever once the shop has one offer, or if it has visited its page and been sent the
  onboarding mail less than 48 hours ago.

### 3.3 `weekly_confirm` — Monday, beside the receipt rather than instead of it

Today the receipt is the only weekly touch, and it is a *report*. Split the two jobs:

- The receipt stays as it is (numbers, one ask line) and finally includes the link.
- On the same Monday run, a shop whose prices are unconfirmed gets one line at the top of the same email:
  *"4 prices need a tap this week"* with a link straight to the confirm list
  (`/shop/{token}#needs-confirmation`). One email, two jobs, still one action.
- This is the part that makes it "second nature": the shop never has to remember a schedule, it only has
  to answer the thing that arrives with the numbers it already wants to read.

### 3.4 `stale_reminder` — Wednesday, only if it matters

Sent Wednesday 09:00 local to a shop that (a) still has unconfirmed prices that will fall out of the
window before the weekend, and (b) received at least one request in the last seven days. This is the only
"nag", and it earns its place because a driver was sent to that shop and would arrive to a price that is
no longer listed.

### 3.5 `dormant` — 21 days with no page visit and no confirmed price

One email, then silence until they act. The page visit is already recorded (`intake_last_seen_at`), so
this needs no tracking pixel and no open rate.

Deliberately absent: every email that exists to "stay top of mind". Each of the five above has a trigger
in the database, and a shop that has done its week receives nothing.

### 3.6 Suppression rules (the part that keeps it from becoming spam)

1. One nudge per shop per 24 hours, of any kind.
2. One `weekday`-class email (3.3, 3.4) per shop per week.
3. Nothing is sent to a shop whose `status` is not `onboarding` or `active`, or that `is_demo`.
4. Nothing is sent to a shop with no `email`.
5. A shop that has acted since the trigger was evaluated gets the email skipped, with the reason recorded
   — the same "who is due, and who is not, and why" shape as `receipts_due`.
6. A reply containing "stop" is honoured by hand until there is a real unsubscribe path; the log records
   it, and the `shop_nudges` table carries a `suppressed` row so the next agent can see why nothing went.

## 4. How it is built (small, and in the grain of the receipt run)

- **`backend/nudges.py`** — pure functions, no HTTP: `nudges_due(session, now)` returning `due` and
  `skipped` with a reason each, `nudge_text(session, shop, kind)` building subject and body, and
  `run_nudges(session, confirm)` sending and stamping. It reads `intake.slot_capacity`, `offers.state`
  and `receipt.week_numbers`; it never recomputes those rules.
- **`shop_nudges` table** (migration `0013`): `id`, `shop_id`, `kind`, `sent_at`, `outcome`,
  `reason`, `payload jsonb`. A table rather than one more column on `shops`, because the interesting
  questions are "which email actually got the price updated" and "why did this shop get nothing for three
  weeks". One stamp per kind per period is the idempotency guard, exactly like `receipt_sent_at`.
- **Two scheduler routes**: `GET /api/admin/nudges/due` (read-only preview) and
  `POST /api/admin/nudges/run?confirm=` added to `SCHEDULER_PATHS`. Same role, same idempotency, same
  dry-run default.
- **`.github/workflows/shop-nudges.yml`**: daily at 13:00 UTC, `concurrency: shop-nudges`, preview on
  manual dispatch, sends on schedule. It holds no logic beyond "call the endpoint and print who is due".
- **`intake.intake_url(shop)`**: move the URL helper out of `admin_api` so the nudge module, the receipt
  and the operator screen all build the same link. Rotation then means one thing in one place.
- **Tests**, in the shape the repo already uses: a `test_checkpoint9_nudges.py` beside
  `test_checkpoint9_receipt_scheduler.py` — onboarding fires once, missing-price fires once and dies on
  first offer, Monday merges into the receipt and does not double-send, Wednesday is skipped when the shop
  acted, demo and non-active shops are never mailed, a failed send leaves the shop due, and the link in
  the body is the current token after a rotation.

Effort: **S–M.** Roughly one session for P0, one to two for P1, in the same pattern as the Monday run.

## 5. The upsell, narrowly defined

Two conversions, and only these two until there is traffic to justify more.

### 5.1 Pair buyer → set of four (driver side)

Already half-built: when no pair is posted, `OffersResults` offers sets of four from the same shops. What
is missing is the case where *both* exist. Add, next to a pair result, one honest line built from the same
shop's own set price when it has one: *"this shop's set of four works out to $X a tire"*. No urgency, no
invented saving, no "most drivers". If the shop has no set listed, the line does not appear.

### 5.2 Empty slots filled with real demand (shop side)

`shop.top_sizes` exists and is currently only a seed value. The empty-slot nudge fills it with something
true: the three sizes drivers in that city actually asked for in the last 30 days and the shop does not
list, counted from `lead.tire_size_normalized`. One line, one link, three pre-filled size fields.

This is the upside worth having: it raises the shop's exposure without raising its slot count, and it
cannot make a price stale that was not already being kept.

### 5.3 More than four prices — not yet, and if sold, sold honestly

The current limit is enforced in `intake._check_capacity` with a "reply to this email and we will add
more" escape hatch. Three options, in order of preference:

1. **Keep it concierge** (recommended for now): the shop replies, the operator raises `offer_slot_limit`
   in the admin screen, and the receipt line changes automatically (`_slots_line` already handles any
   limit). Zero new code, honest, and it tells you what shops will actually pay for before you price it.
2. **Sell it** later, as a per-slot monthly price, only to shops with `install_capacity_per_day` high
   enough to absorb more work and an answer rate above 70%. Requiring those two facts is what stops the
   upsell turning into a shop that cannot deliver.
3. **Never** as an automatic upgrade. A shop that wakes up with a bigger bill is a shop that cancels.

The guardrails matter more than the price: no slot upsell to a shop with capacity 4 or less, none to a
shop that has missed two requests, and none before the shop has confirmed a price at least twice.

## 6. Is it a good edge? The honest answer

**Yes for freshness, and it is closer to table stakes than to clever.** The product's whole claim is a
price a shop stood behind this week. A shop that forgets is not a slow shop, it is a shop that does not
exist on the site — and today nothing in the build notices. An onboarding email plus a Monday line inside
the receipt it already receives is the cheapest possible protection of the only asset this marketplace
has.

**No for email volume.** Nothing here is a drip campaign. Five triggers, each with a database condition,
and a shop that behaves gets one email a week.

**Weak as a paid upsell today.** Selling slots into a market with five demo offers and one city is
selling shelf space in a shop nobody walks past. The pair→set line and the empty-slot nudge are worth
building now because they use data already present. The paid tier is worth pricing only after there are
real shops with real request volume, and the numbers to prove which slots earned their keep.

**And the prerequisite is external.** SMTP credentials (D2) are the difference between this being a
system and being a table of rows that says `skipped`. That should be fixed before P1 is built, not after.

## 7. Sequence

| Phase | What | Effort | Needs |
|---|---|---|---|
| P0 | SMTP armed and proven end to end; the shop link added to the receipt email; `intake_url` moved to `intake.py` | S | SMTP credentials in Railway |
| P1 | `nudges.py`, `shop_nudges` table, two scheduler routes, daily workflow, `onboarded` + `first_price_missing` + `weekly_confirm` | M | P0 |
| P2 | `stale_reminder` + `dormant`; empty-slot nudge with real demand counts | S–M | P1 |
| P3 | Driver-side pair → set-of-four line, only where the shop has both prices | S | none |
| P4 | Paid extra slots, if the evidence says shops want them | M | traffic, pricing decision |

## 8. How success is measured without tracking anyone

No pixels, no open rates, no link shorteners — none of that is allowed here. Everything is counted from
rows the product already writes:

- shops with at least two confirmed prices, week over week;
- share of live offers confirmed inside the window (the freshness number `receipts_due` already knows);
- median days from onboarding to first published price;
- nudge sends per confirmed price, per kind (the `shop_nudges` table makes this a query);
- requests per shop per week, after the nudge versus before.

If the last number does not move, the emails are getting read and the supply is not improving, which is a
different product problem than the one this plan solves.

## 9. Decisions needed from Sam

1. **Extra slots:** concierge for now (recommended), or price them?
2. **Cadence:** Monday-only (receipt + confirm line), or add the Wednesday reminder for shops that had
   requests? Wednesday is the one email that could feel like nagging.
3. **Who the mail is from:** `Sam, Tires4Today` as today, or a plain `Tires4Today` address for the
   automated ones?
4. **STOP handling:** honour by hand until there is an unsubscribe route, or build the route in P1?
5. **Demo shops:** confirm they stay excluded from every nudge, so the demo city cannot mail anyone.

## 10. What this document does not do

It does not add a checkpoint, a route, a migration or an email. `AGENTS.md` requires Sam's approval before
Checkpoint 7 onward work, and this is a proposal inside that rule. The one thing that should happen
regardless of the decision is P0's second item — putting the shop's link in the receipt that already tells
them to open it.
