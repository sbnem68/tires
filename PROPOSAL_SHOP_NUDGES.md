# Proposal: the shop nudge scheduler, and whether the upsell is a real edge

Written 2026-12-09 in answer to Sam's ask: *"a scheduler that emails each location when it is onboarded,
so the 4 slots are quick to update, making it second nature for them to keep offers current and exposure
maxed. Take conversion to upsells beyond the 2 pairs / 2 sets into this. Plan it, make it top intuitive,
and tell me whether any of this is already upgradeable or even a good edge."*

Nothing here is built. This is a plan and an honest verdict, not a deploy. The first ten minutes the shop
spends with us are planned separately, in `ONBOARDING_SHOPS.md`; this document is what keeps the promise
alive after week one.

Revision two, after Sam's steer: the switch is on/off and reminders are infrequent by construction, the
link from every email lands on a page that can finish the job in one tap, the update a shop makes must
reach drivers without waiting for us (section 3.3), and conversion is chased through value the shop can
see rather than a bigger bill (section 6.3).

Revision three: section 10 is no longer a list of questions. Sam delegated the judgement, so the seven
open decisions are taken there, each with the reason it was chosen, and the weekly Wednesday reminder was
cut in favour of a trigger that fires only when a driver is actually waiting. What is left is a credential
(SMTP) and an approval to start.

## 1. The verdict first

**The nudge is the edge. The upsell is not, yet — and one of them is blocked.**

Four findings, in order of how much they matter:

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
4. **A price the shop changes from the email does not reach a driver without us.** Two gates stand
   between "shop updated an offer" and "a driver sees it", and neither is a bug:
   `intake.confirm_offer` sends any price *change* to `status=draft` with the message "sent for
   publishing" (`intake.py:329-342`), so it waits for an operator; and `public_offers_query` refuses every
   offer from a shop whose `status != "active"` (`offers.py:365`), while `prospects.convert` creates the
   shop as `onboarding`. So the loop in the sentence "email them a link, they update the four offers,
   the offers appear to drivers" has two steps that stop and wait for a person. An email nudge that ends
   in a queue is a worse experience than no email, because it costs the shop a tap and shows them
   nothing. These two gates, not the emails, are the real work.

On upsell, decided rather than deferred: **the conversion this build should chase is value the shop can
see, not a bigger bill.** Every email opens with the two numbers the shop's own page already computes —
how many of its prices are showing to drivers, and how many requests it received last week
(`receipt.week_numbers`). That is what makes keeping four prices current feel worth a minute: not a
discount, not a slot price, not a "most shops upgrade" line. The 4-slot limit is a *product*
constraint before it is a revenue lever: four prices is what a driver needs to see a real choice and
what a shop can keep true in a minute a week (`intake.SLOTS_PER_PACKAGE`). Selling more slots before
there is traffic sells listing space that does not convert, and every extra slot is one more price that
can go stale and quietly hurt the thing the scheduler exists to protect. The upsell that *is* honest is narrower: fill the two empty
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

## 3. One switch, one link, and the loop it has to complete

Sam's ask, said back: make it second nature, let a shop turn the reminders on or off, keep them
infrequent, and put a link in the email that lands on something they can actually change — with the
change showing to drivers.

That is three pieces of product and one honest constraint.

### 3.1 The switch

One boolean on the shop: `nudge_opt_in`, default `true` for new shops, because a shop that has just
agreed to list four prices has already said yes to being told when one is about to lapse.

- Shown on the shop page as a plain switch: **"Remind me when a price needs a tap"**, with the sentence
  under it: *"At most once a week, and only when something is actually about to stop showing."*
- Every automated email carries the same footer link, one tap, no login: **"Remind me less often"** →
  `/shop/{token}/quiet` → confirmation page **"Reminders are off. Your weekly numbers still arrive"**,
  with a **"Turn them back on"** button. Reversible in the same number of taps.
- What the switch does not do: it never stops the Monday numbers email, because that email is the report
  of requests we sent them and answering "how did my listing do" is not marketing. It only stops the
  reminders.
- Why a switch and not a cadence picker (weekly / fortnightly / monthly): a frequency menu is a settings
  screen, and settings screens are the opposite of second nature. The system enforces infrequency — hard
  ceiling of one nudge per shop per 7 days, and only when a database condition is true. The shop's only
  decision is yes or no.

### 3.2 The link, and what it lands on

One canonical deep link in every email: `/shop/{token}#shop-needing`. That anchor already exists in
`ShopPage.jsx` (`aria-labelledby="shop-needing"`), and the page already lists needing-a-tap offers first,
above "Showing now". So the link does not need a new page; it needs the page to open at the right place.

Two additions make the landing page finish the job in one tap:

- **"These are still right — confirm all four."** One button, one route
  (`POST /api/shop/{token}/offers/confirm-all`), which confirms every active, unconfirmed offer the shop
  owns and skips drafts and paused ones, reporting how many it confirmed. The weekly action becomes: open,
  tap once, done. Prices that genuinely changed are still edited one at a time, below the button.
- **Each email row links to its own card.** `#offer-{id}` anchors beside each of the four offers, so a
  shop with one changed price goes straight to it and is not walked through the other three.

Also needed for the link to be worth clicking: the same URL must be what the receipt and the operator
screen use. Today `admin_api._intake_url` builds it in one place; the nudge, the receipt and the operator
should call one helper in `intake.py`, so a token rotation is a single change and no email in anyone's
inbox is quietly dead.

### 3.3 The two gates, or the link leads nowhere

Verified in the code, not assumed:

1. **Publishing.** `intake.confirm_offer` turns any changed price into a draft and answers "sent for
   publishing". Correct for a first listing; wrong for a shop that tapped "edit" in an email because the
   price moved. Decided (section 10): a change inside a ±30% band of the price the shop last confirmed
   publishes immediately, stamped `confirmed_via="intake"`, because the shop is standing behind its own
   number and a normal repricing is not a market event. Anything outside the band holds for review, and
   the shop is told so in the page, in one sentence, not a spinner. The band is a percentage with a floor
   and a ceiling - `PRICE_SELF_PUBLISH_BAND = 0.20`, `PRICE_SELF_PUBLISH_FLOOR_CENTS = 2500`,
   `PRICE_SELF_PUBLISH_CEILING_CENTS = 30000` - visible in the code, and the operator keeps unpublish.
2. **Activation.** A shop stays `onboarding` after conversion, and `onboarding` cannot show prices to
   anyone. So even a perfect four-price shop is invisible. Decided (section 10): the shop flips to `active` when
   it has at least one fresh confirmed price, `install_capacity_per_day > 0`, and an address — the three
   facts that make a listing real. The operator screen shows "went live at 14:02" rather than requiring
   the flip by hand. The onboarding email therefore also asks for installs per day, because that number is
   one of the three facts the flip waits on.

Without 3.3, sections 4.1 to 4.5 are notification theatre. With it, they are the loop Sam described.

## 4. The scheduler, designed around one action per email

Five emails were proposed, each carrying exactly one thing to do and one link. Never two asks in one
message, and never more than one of them in a shop's week.

**Revision four, after the build (AG-0078): three were built, two were not.** `4.1 onboarded` is already
`emails.shop_welcome` (AG-0076) - sending a second email at the same moment to say the same thing would make
the shop's inbox worse, which is the opposite of the point. `4.3 weekly_confirm` is a line inside the weekly
receipt rather than a second message on the same Monday, and it belongs in `receipt.py` where the receipt is
composed. The built set is `first_price_missing`, `request_waiting` and `dormant`, in `backend/nudges.py`
with `shop_nudges` (migration `0016`). The two sections below are kept as written so the reasoning can be
read, not as work still owed.

### 4.1 `onboarded` — the minute the shop says yes

Sent when the shop is created from a prospect (or when the operator first issues its link, whichever is
first), once.

- Subject: `Your Tires4Today link — 4 prices, about a minute a week`
- Body, in this order: what the listing is (2 pair prices and 2 sets of four); the link; the three things
  the page does (confirm, change, pause); what happens if a price is not confirmed for a week (it stops
  showing to drivers — said plainly, because it is the reason to come back); one question the operator
  actually needs answered: *"how many installs a day can you take?"* (`install_capacity_per_day`, already
  a column, already gates visibility in `offers.py:131`).
- Two numbers, taken from `receipt.week_numbers` and the page's own summary, never invented: how many of
  its four prices are showing, and how many requests the city has seen. A brand-new shop's honest number
  is "0 of 4 showing", which is the most persuasive sentence in the whole system.
- No price, no logo, no pictures, no "welcome to the family". It is an operating instruction with a link.

### 4.2 `first_price_missing` — 48 hours later, only if the shop still has nothing

- Subject: `One price is enough to start`
- One sentence, the link, and the honest consequence: a shop with no prices cannot appear in results.
- Suppressed forever once the shop has one offer, or if it has visited its page and been sent the
  onboarding mail less than 48 hours ago.

### 4.3 `weekly_confirm` — Monday, beside the receipt rather than instead of it

Today the receipt is the only weekly touch, and it is a *report*. Split the two jobs:

- The receipt stays as it is (numbers, one ask line) and finally includes the link.
- On the same Monday run, a shop whose prices are unconfirmed gets one line at the top of the same email:
  *"4 prices need a tap this week"* with a link straight to the confirm list
  (`/shop/{token}#shop-needing`, the anchor that already exists). One email, two jobs, still one action.
- This is the part that makes it "second nature": the shop never has to remember a schedule, it only has
  to answer the thing that arrives with the numbers it already wants to read.

### 4.4 `request_waiting` — only when a person is actually waiting

Sent the morning after a shop fails to answer a request while its price for that size has fallen out of the
window. One sentence: a driver is waiting on you, your price is no longer showing, here is the link. Not
weekly, not on a calendar - it fires only when the database holds an unanswered request against a shop
whose price lapsed, which is the one case where a second email in a week is justified by a person rather
than by a schedule. The Wednesday version in revision one was cut in section 10 for exactly that reason.

### 4.5 `dormant` — 21 days with no page visit and no confirmed price

One email, then silence until they act. The page visit is already recorded (`intake_last_seen_at`), so
this needs no tracking pixel and no open rate.

Deliberately absent: every email that exists to "stay top of mind". Each of the five above has a trigger
in the database, and a shop that has done its week receives nothing.

### 4.6 Suppression rules (the part that keeps it from becoming spam)

1. One nudge per shop per 24 hours, of any kind.
2. One `weekday`-class email (4.3, 4.4) per shop per week.
3. Nothing is sent to a shop whose `nudge_opt_in` is false — that is the switch in 3.1, and it is
   checked at send time, not at scheduling time, so a shop that turned reminders off five minutes ago
   gets nothing. The Monday numbers email is exempt because it is not a reminder.
4. Nothing is sent to a shop whose `status` is not `onboarding` or `active`, or that `is_demo`.
5. Nothing is sent to a shop with no `email`.
6. A shop that has acted since the trigger was evaluated gets the email skipped, with the reason recorded
   — the same "who is due, and who is not, and why" shape as `receipts_due`.
7. A reply containing "stop" is honoured by hand until there is a real unsubscribe path; the log records
   it, and the `shop_nudges` table carries a `suppressed` row so the next agent can see why nothing went.

## 5. How it is built (small, and in the grain of the receipt run)

- **`backend/nudges.py`** — pure functions, no HTTP: `nudges_due(session, now)` returning `due` and
  `skipped` with a reason each, `nudge_text(session, shop, kind)` building subject and body, and
  `run_nudges(session, confirm)` sending and stamping. It reads `intake.slot_capacity`, `offers.state`
  and `receipt.week_numbers`; it never recomputes those rules.
- **Three small product changes that make the link worth clicking** (sections 3.3 and 3.2), each
  smaller than the nudge module itself: `POST /api/shop/{token}/offers/confirm-all`;
  `POST /api/shop/{token}/quiet` plus `GET /shop/{token}/quiet` for the one-tap off link and its
  "turn them back on"; and `PRICE_SELF_PUBLISH_BAND` inside `intake.confirm_offer` so a shop's own
  repricing publishes instead of queueing.
- **`shops.nudge_opt_in`**: one boolean, default true, on the same migration. Not a cadence enum — see
  3.1 for why.
- **The activation rule** for a shop's first live price, kept in `offers.py` beside `shop_visibility_reason`
  so the operator screen and the conversion both read the same rule. The operator screen gains one line
  saying when a shop went live, and one list of anything self-published in the last seven days, so a bad
  number cannot sit unnoticed.
- **`EMAIL_REPLY_TO`** in `notifications.py`, set on every outbound message. `EMAIL_FROM` defaults to
  `no-reply@tires4today.ca` while the receipt asks shops to reply, so today a shop that replies is writing
  to nobody. One setting, one header.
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
  first offer, Monday merges into the receipt and does not double-send, `request_waiting` is skipped when
  the shop answered or no driver is waiting, a shop with `nudge_opt_in` false gets nothing, demo and
  non-active shops are never mailed, a failed send leaves the shop due, and the link in the body is the
  current token after a rotation.

Effort: **S–M.** One session for P0 (SMTP plus the receipt link), half a session for P0.5 (the three
small changes and a test each), one to two for P1, in the same pattern as the Monday run.

## 6. The upsell, narrowly defined

Two conversions, and only these two until there is traffic to justify more.

### 6.1 Pair buyer → set of four (driver side)

Already half-built: when no pair is posted, `OffersResults` offers sets of four from the same shops. What
is missing is the case where *both* exist. Add, next to a pair result, one honest line built from the same
shop's own set price when it has one: *"this shop's set of four works out to $X a tire"*. No urgency, no
invented saving, no "most drivers". If the shop has no set listed, the line does not appear.

### 6.2 Empty slots filled with real demand (shop side)

`shop.top_sizes` exists and is currently only a seed value. The empty-slot nudge fills it with something
true: the three sizes drivers in that city actually asked for in the last 30 days and the shop does not
list, counted from `lead.tire_size_normalized`. One line, one link, three pre-filled size fields.

This is the upside worth having: it raises the shop's exposure without raising its slot count, and it
cannot make a price stale that was not already being kept.

### 6.3 More than four prices — not yet, and if sold, sold honestly

The current limit is enforced in `intake._check_capacity` with a "reply to this email and we will add
more" escape hatch. **Decided for this build: nothing is sold.** Sam asked for best judgement on converting shops by value
they can see, and the value that converts a shop here is its own four prices showing to drivers plus the
requests they bring. Charging for a fifth slot before that loop has been observed once would be selling
the absence of a product. Concierge stays, free, and the log records every request for more so the price
question is answered by evidence later. For reference, the three options that were on the table:

1. **Keep it concierge** (this build): the shop replies, the operator raises `offer_slot_limit`
   in the admin screen, and the receipt line changes automatically (`_slots_line` already handles any
   limit). Zero new code, honest, and it tells you what shops will actually pay for before you price it.
2. **Sell it** later, as a per-slot monthly price, only to shops with `install_capacity_per_day` high
   enough to absorb more work and an answer rate above 70%. Requiring those two facts is what stops the
   upsell turning into a shop that cannot deliver.
3. **Never** as an automatic upgrade. A shop that wakes up with a bigger bill is a shop that cancels.

The guardrails matter more than the price: no slot upsell to a shop with capacity 4 or less, none to a
shop that has missed two requests, and none before the shop has confirmed a price at least twice.

## 7. Is it a good edge? The honest answer

**Yes for freshness, and it is closer to table stakes than to clever.** The product's whole claim is a
price a shop stood behind this week. A shop that forgets is not a slow shop, it is a shop that does not
exist on the site — and today nothing in the build notices. An onboarding email plus a Monday line inside
the receipt it already receives is the cheapest possible protection of the only asset this marketplace
has.

**No for email volume.** Nothing here is a drip campaign. Five triggers, each with a database condition,
and a shop that behaves gets one email a week. The weekday reminder was cut entirely: the second weekly
email now requires a driver actually waiting, not a calendar arriving.

**Weak as a paid upsell today.** Selling slots into a market with five demo offers and one city is
selling shelf space in a shop nobody walks past. The pair→set line and the empty-slot nudge are worth
building now because they use data already present. The paid tier is worth pricing only after there are
real shops with real request volume, and the numbers to prove which slots earned their keep.

**And the prerequisite is external.** SMTP credentials (D2) are the difference between this being a
system and being a table of rows that says `skipped`. That should be fixed before P1 is built, not after.

## 8. Sequence

| Phase | What | Effort | Needs |
|---|---|---|---|
| P0 | SMTP armed and proven end to end; the shop link added to the receipt email; `intake_url` moved to `intake.py` | S | SMTP credentials in Railway |
| P0.5 | **Close the loop**: `confirm-all`, `quiet` link, `PRICE_SELF_PUBLISH_BAND`, activation on first live price, `EMAIL_REPLY_TO` | S–M | decided in section 10 |
| P1 | `nudges.py`, `shops.nudge_opt_in`, `shop_nudges` table, two scheduler routes, daily workflow, `onboarded` + `first_price_missing` + `weekly_confirm` | M | P0, P0.5 |
| P2 | `request_waiting` + `dormant`; empty-slot nudge with real demand counts; `#offer-{id}` anchors | S–M | P1 |
| P2.5 | `ONBOARDING_SHOPS.md`: the four beats, the live desk-card preview, `onboarding_step` | S–M | P0.5 |
| P3 | Driver-side pair → set-of-four line, only where the shop has both prices | S | none |
| P4 | Paid extra slots — explicitly not this build; revisit only with evidence | M | traffic, Sam's call |

## 9. How success is measured without tracking anyone

No pixels, no open rates, no link shorteners — none of that is allowed here. Everything is counted from
rows the product already writes:

- shops with at least two confirmed prices, week over week;
- share of live offers confirmed inside the window (the freshness number `receipts_due` already knows);
- median days from onboarding to first published price;
- nudge sends per confirmed price, per kind (the `shop_nudges` table makes this a query);
- **per-send outcome**: did the shop confirm or change a price within 48 hours of a given send? That is
  a join between `shop_nudges.sent_at` and `shop_offers.confirmed_at`, computed from our own rows. It is
  the only conversion number that matters here, and it needs no pixel, no open rate and no cookie;
- requests per shop per week, after the nudge versus before.

If the last number does not move, the emails are getting read and the supply is not improving, which is a
different product problem than the one this plan solves.

## 10. Decisions taken

Sam delegated these on 2026-12-09: "do what you think is best for the plan". They are decisions, written
here so the next agent implements rather than re-litigates. Each is reversible, and each is recorded with
the reason it was chosen, because a decision without a reason gets quietly undone.

1. **The publish band is in.** A shop's own price change publishes immediately when it is within ±30% of
   the price that shop last confirmed, stamped `confirmed_via="intake"`, and holds for review outside the
   band. Reason: without it the email's link ends in a queue and the whole feature is a slower way of
   doing nothing. A ±30% band covers a normal repricing, a supplier increase and a seasonal markdown,
   while catching a typo or a decimal point in the wrong place. The operator keeps unpublish, and the
   dashboard shows anything self-published in the last seven days so a bad number cannot sit unnoticed.
2. **Activation is automatic, once.** A shop flips from `onboarding` to `active` when it has one fresh
   confirmed price, `install_capacity_per_day > 0`, and an address - the three facts that make a listing
   real. Reason: a manual gate means a shop that did everything right is still invisible, and the first
   week is precisely when a new shop decides whether this was worth signing. The flip is recorded on the
   offer and shown on the operator screen as "went live", never silently.
3. **No Wednesday nag. There is a `request_waiting` trigger instead.** The second weekly email is sent
   only when a real driver is waiting on a shop's answer and that shop's price has fallen out of the
   window. Reason: the honest justification for a second email is a person waiting, not a calendar. It is
   rare by construction, it cannot feel like nagging, and it protects a request already in flight rather
   than a general "please refresh".
4. **One sender, one reply address.** Automated mail goes out as `Tires4Today`, not as Sam. But the
   default `EMAIL_FROM` is `no-reply@tires4today.ca` while the receipt tells shops to reply - so the build
   must add `EMAIL_REPLY_TO` and set the header on every outbound message. Reason: a reply that bounces is
   a shop that tried to act and was ignored. The one-tap links stay the primary route; replies are the
   fallback that must not be broken.
5. **STOP is honoured by the same link, not by a person reading mail.** Every email carries the one-tap
   "remind me less often" link, so the reliable opt-out already exists and is instant. A reply containing
   STOP is honoured by hand and logged in `shop_nudges` with `outcome="suppressed"` until there is inbound
   parsing. Reason: a route that depends on someone noticing a word in an inbox is not a route.
6. **Demo shops are excluded, in code and in a test.** `is_demo` shops and demo-city shops never receive a
   nudge, and the test asserts it, so the demo city cannot mail anyone by accident.
7. **Nothing is sold.** Concierge extra slots remain free and every request for more is logged.

What is still needed from Sam is not a decision but a credential: SMTP settings in Railway (roadmap D2),
and confirmation of the reply-to mailbox. Nothing sends until both exist.

## 11. What this document does not do

It does not add a checkpoint, a route, a migration or an email. The onboarding itself - the ten minutes that
make the first four prices happen - is `ONBOARDING_SHOPS.md`, and it depends on P0.5 here, because teaching a
weekly ritual that ends in an operator queue would be worse than not teaching it. `AGENTS.md` requires Sam's approval before
Checkpoint 7 onward work, and this is a proposal inside that rule. Section 10 settles the product
questions, so what remains is one credential (SMTP) and one approval to start at P0. The single change
worth making regardless of anything else is P0's second item: putting the shop's link into the receipt that
already tells them to open it.
