# Proposal: what of the shop-onboarding list is worth building

Written 2026-12-09 in answer to a list of five shop-facing features (A–E), a concierge booking idea,
and a pitch tactic. This document judges each one against the repository as it stands, says what is
already done, what is worth doing, and what should not be built. It requests one decision per item so
implementation can be scheduled or dropped rather than accumulated.

Nothing here is built. Nothing was deployed, and Supabase is still at migration `0004` while the local
database is at `0009`.

## How each item is judged

An item earns its place only if it does one of three things:

1. **Turns a shop's answer into an install.** The relay's job is a driver with tires and a shop with a
   lift. Anything that shortens the distance between those two is worth building.
2. **Removes a real objection a shop makes on the phone.** Not an objection we imagine; one that shows
   up in the call list at `/admin/prospects`.
3. **Costs less than it earns.** Including the maintenance cost of a screen, a table or a rule that has
   to stay true every week.

It is disqualified if it breaks the promise the product model makes in `ROADMAP.md` section 1a: no
stock is held, no booking is taken, no payment is processed, and no driver detail reaches a shop. It is
also disqualified if it adds a step to the happy path, which is the failure this build has spent the
last three slices removing.

## The five items, as they stand

| Item | State in the repo | Verdict |
|---|---|---|
| A. Zero-login action links | Built, except two pieces | Finish the two pieces |
| B. Vehicle and fitment on the lead | Half: driver side yes, shop side no | Build, small |
| C. Out-the-door transparency | Driver side built, shop side missing | Build, medium |
| D. Distributor lead-time buffer | Absent | Build, smallest useful version |
| E. Deposit / card on file | Absent, and absent for good reason | Do not build as described; build the honest half |

### A. Zero-login action links — mostly done

Shops never log in today. The intake link lets a shop confirm its own price; the ask email carries
three one-tap answers; the driver's quote link accepts; the fresh-check request is one tap. All of them
are token-gated, single-purpose, and audited (`backend/shop_reply.py`, `backend/quotes.py`,
commit `78cb57c`).

Two gaps against the description:

- **No SMS.** Every message goes out by email (`backend/notifications.py`). For a shop owner under a
  lift, SMS is the real channel, but it is not a code problem: it needs a number, a Twilio account,
  Canadian A2P registration, per-message cost, and a stop-handling policy. It is worth doing when
  there are enough shops that a missed email costs more than the number.
- **No structured "propose a time."** The "Change" answer records a sentence, not a slot. A shop that
  wants Thursday at 9 has to type it, and the operator re-keys it. That is worth fixing because it is
  the difference between an answer and an appointment.

### B. Vehicle and fitment on the lead — half built

The lead already stores year, make, model, trim, the size, and where the size came from
(`backend/models.py`). The shop's email and reply page show the size, the need, the budget and the
timing — and no vehicle at all (`backend/routing.py`, `backend/shop_reply.py`). A shop cannot check
fitment before saying yes, which is exactly the waste this item names.

The photo of a sidewall is not worth it yet. The only photo pipeline is shop-to-driver, capped and
stored in the row (`backend/models.py`, `OfferPhoto`); a driver-uploaded photo needs its own storage
and moderation path for a benefit the vehicle fields already deliver.

### C. Out-the-door transparency — driver side done, shop side absent

The five inclusion flags exist, are validated, and now render on the driver's quote and in the quote
email, with a missing item shown rather than hidden (`backend/quotes.py`, commit `2d21a6a`). What is
missing is the half the item is actually about:

- No shop-facing view of the checklist. The shop is asked to confirm a price without seeing the list
  it is confirming.
- No way for a shop to set the flags. They arrive from seed data; there is no checkbox on the intake
  link.
- No exclusion concept. TPMS, alignment and valves beyond mounting cannot be expressed in five
  booleans, and an active offer is forced by the database to include all five.

### D. Distributor lead-time buffer — absent

There is no lead-time field anywhere: a shop carries capacity and a slot count, not a notice window.
Nothing stops a driver asking for a time two hours out when the shop needs a day to get the rubber.

The smallest useful version is not a gate. A gate needs a rule about what happens to the request, and
it duplicates the step the relay already has (the shop answers the time). The smallest useful version
is honesty on both screens: a shop says how much notice it needs, the driver's request shows the
earliest realistic time, and the shop's email says when the driver wants it. That is one column, one
field on the intake link, and one line on two screens.

### E. Deposit, card on file, SMS verification — correct the framing first

The list treats a refundable hold as the anti-ghosting fix. That is the wrong instrument here, and the
correction matters before any code is written.

**What is actually broken is not the absence of a deposit. It is that nothing records what happened.**
Today a lead can be accepted, booked, completed or lost, but a driver who accepted and never showed up
looks identical to a driver who came and paid (`backend/models.py`, `backend/quotes.py`). A shop
therefore cannot tell a tire-kicker from a customer, and neither can the receipt at
`/admin/shops/{id}/receipt`. A deposit would paper over a measurement gap, at the price of the one
promise the whole flow rests on.

Three reasons not to add a hold now:

- It breaks the binding product model. Section 1a says nothing is paid online and the acceptance is
  not a checkout. A $25 hold is a payment by another name, and every screen that says "nothing has
  been charged" becomes false.
- It costs real money to build and to hold. A card processor, refund handling, disputes, tax
  treatment on a deposit in Ontario, and a support path for the shop that thinks it was charged. That
  is a quarter of engineering for a problem with a cheaper answer.
- It makes the driver's side worse, and the driver's side is the supply. The flow's advantage is that
  a request costs a driver nothing and thirty seconds. A card field costs both.

**What to build instead, for the same worry:**

- Record the outcome. A booked visit gets a result — came, or did not — recorded once, by the desk,
  from a call the shop already makes. One field, no payment.
- Show it where it changes behaviour. A repeat no-show is a fact about a phone number, not about a
  shop, and it belongs in the desk's own view, never in the shop's.
- Keep the soft commitment we already have: acceptance with a 72-hour clock, the shop's time, and the
  recheck tap added in `4195a52` if the driver hesitates.

If Sam still wants a hold after that, it is a deliberate amendment to section 1a — a decision to make
explicitly, in the roadmap, before a line of code.

## The concierge time-window idea — worth it, but not yet

Letting a driver pick two preferred windows is a good shape: it removes the re-keying that happens
after every "Change" answer. It is also the one item here that touches the product model's edge, since
"pick a time" reads to a driver like booking.

The cheaper route to the same benefit is the structured "propose a time" in item A: the shop names a
slot on its own answer, the driver accepts or asks again. That gives the concierge experience without a
second time vocabulary, and it needs no calendar sync.

## The pitch tactic — already available, no build

Walking in with live demand for the shop's own postal code is the strongest thing in the list, and the
data is already there: requests per city and size, the candidate ranking, and the ask history per shop.
The prospects screen already sorts the call list by demand. What it lacks is the one sentence a shop
owner reacts to — "eleven drivers in your area wanted this size last month and you had no price" — and
that is a report over existing events, not a feature.

## What I recommend, in order

1. **Vehicle and size source on the shop's email and reply page.** Hours, not days. Removes wrong-fitment
   orders, which is the objection that costs a shop money.
2. **The inclusion checklist on the shop's side, with exclusions text.** Makes C true for the party who
   has to honour it.
3. **A structured "propose a time" on the reply page.** Turns an answer into an appointment without a
   calendar.
4. **Minimum notice as honesty, not a gate.** One column, shown on both screens.
5. **Record came / did not come.** The real answer to E, and the number the receipt needs to be worth
   reading.

Deferred with reasons: SMS until shop volume justifies the number; driver photo upload; card-on-file
unless Sam amends section 1a; two-way calendar sync, which the relay does not need.

## Decisions requested

- Item A: SMS now, or keep email until there are enough shops to justify a number?
- Item B: approve the shop-side vehicle fields (small)?
- Item C: approve shop-side checklist and exclusions text (medium)?
- Item D: approve minimum notice as display-only, not a gate?
- Item E: approve recording came / did not come instead of a deposit, and leave section 1a unchanged?
- Supabase: apply migrations `0005`–`0009` to the hosted project, or keep it at `0004` until launch?
