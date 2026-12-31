# The loyalty and referral programme: what it attaches to, how it is built, and what it earns

**Revision 4, 2026-12-31.** Revision 1 was audited by three independent reviews — an integration audit
against the code, a demand and conversion critique, and an agent-operability review. Revision 2 carried
their corrections. Revision 3 added Sam's own shape for the loop: anyone who transacts can pass the shop on
to someone else, not only a customer a shop handed a card to (section 3.10). **Revision 4 adds the
cross-reference logic that makes that tie work without asking anyone — a contact resolves by query to the
shop a driver last bought from, through one normaliser shared with erasure (section 3.11) — and removes the
shop-owner conversation from L0's prerequisites and its two-week framing, because the unit that matters is
cards handed over, not calendar time (section 4).** Where an earlier revision was wrong, this document says
so and cites the line that proves it, because a plan that quietly changes is a plan the next agent cannot
trust.

**Asked for by Sam, 2026-12-31:** a loyalty programme where any referral code generates offers specific
to the shop that referral came from, so a shop can be onboarded on the benefit of reaching its current
clients with rewards; tap access so a client never remembers a login or an emailed code; codes current
to the week or two so nothing shown is stale; and a referral that ties to the client actually walking
into the shop, so a customer who bought before the programme existed is still recognised and sees the
loyalty update as it happens.

**What this document is.** Discovery, mapping, decisions and the build plan. No code, no migration, no
deployment, no message. Demand methods this creates are registered in [`DEMAND_LOG.md`](DEMAND_LOG.md).

**Read with:** `AGENTS.md` (protocol, craft duty), `docs/SHOP_VALUE_MAP.md` (economics, section 5's
rules), `docs/INSTALL_GROWTH_PLAN.md` section 2 (the cost-per-install guardrails).

---

## 1. The six requirements, separated

| # | Sam's requirement | The engineering question underneath it |
|---|---|---|
| R1 | a code generates offers specific to the shop it came from | a code must resolve to exactly one shop and that shop's live prices, without breaking one-shop-per-request |
| R2 | onboard a shop on the benefit of reaching its current clients with rewards | who is the legal sender to a shop's customer, and whose consent covers it |
| R3 | tap access, no login or emailed code to remember | a credential that survives a wallet, a counter and a lost inbox |
| R4 | codes current to the week or two, so nothing is stale | two clocks: how long a *code* is usable, how long a *price* is true |
| R5 | the referral ties to the client walking into the shop | attribution that survives tap → request → quote → booking → counter → install |
| R6 | a pre-programme customer is recognised and sees the loyalty as it happens | honest recognition without a purchase history we do not hold, and a live view a non-technical person trusts |

---

## 2. What already exists, verified against the code

Most of this programme already exists under other names. Every row below was checked line by line in
review; the citations are the corrected ones.

| Need | What exists | Where |
|---|---|---|
| A shop's live price with a freshness clock | `FRESHNESS_WINDOW_DAYS = 7`, `week_start`, `week_end`, `freshness_cutoff`, `is_fresh`, `freshness_payload` | `backend/offers.py:292`, `:295`, `:303`, `:308`, `:317`, `:345` |
| The real public gate on an offer | `sellable_gates(now, fresh_since)` — status, validity, price, capacity and the same freshness rule | `backend/offers.py:432-449` |
| A shop pinned to an arriving driver | `source=shop_link` + `shop=<slug>` sets `shop_link_shop_id` **and** forces `lead_origin="shop_organic"` in the same branch | `backend/leads.py:304-317` |
| Money only on a completed visit | `Install` written by `visits.record`, fee from the shop's own term | `backend/visits.py:185-188`, `backend/models.py:882` |
| The zero-fee rule | two conditions, not one: `lead_origin == "shop_organic"` **and** the install is at the linked shop | `backend/visits.py:185-187` |
| Founding-partner waiver | fee forced to zero for the first free installs | `backend/visits.py:194-196` |
| The counter reference | `Lead.arrival_reference`, minted in `quotes.release_visit` | `backend/models.py:530`, `backend/quotes.py:607-609` |
| Tap access with no password | shop link permanent by design; admin links spent on first open, 20 minutes | `backend/access.py:20-24`, `:44`, `:299-304` |
| A shop's counter surface | token-resolved JSON routes behind `_shop(token)` and a write throttle | `backend/shop_api.py:20-24`, `:31-39` |
| A server-rendered one-tap phone page | `HTMLResponse`, `include_in_schema=False`, noindex, POST to the same path | `backend/public_api.py:584-638` |
| A printable QR, server-side | `links.qr_svg(url)` via `segno`, already a dependency | `backend/links.py:33-37` |
| Per-record append-only trail | `LeadEvent` | `backend/models.py:552` |
| Erase that keeps money records | owner-only, keeps `Install`, nulls contact | `backend/privacy.py:156-157`, `:176` |
| Fee arithmetic per shop | `referral_fee_set_cents` / `pair_cents`, model defaults $35 / $20 | `backend/models.py:228-229` |

### 2.1 Four claims from revision 1 that were wrong, and what is true

These are recorded because a build plan built on them would have produced a wrong system.

1. **"The billing fork already exists" was too simple.** The zero fee needs *two* conditions
   (`visits.py:185-187`): a `shop_organic` origin **and** an install at the linked shop. A `shop_organic`
   lead installed elsewhere is billed normally. The fork exists, but pinning and zero-billing are welded
   together in one branch in `leads.py:304-317`, so "pinned **and** billable" is currently unreachable.
   Section 3.5 names the two-line change that fixes it.
2. **"`source=shop_link` pins a shop" overstated it.** It records the shop on the lead (`leads.py:307`),
   but routing only *ranks* that shop first (`routing.py:256-259`) inside an operator action
   (`routing.assign`, `:301-397`), and `_active_offers` (`:125-147`) deliberately ignores freshness. So
   even today a linked shop is a preference, not a guarantee. Everything the wallet promises must
   therefore be checked before it is shown — section 3.3.
3. **`is_fresh` is not the right gate on its own.** It checks the seven-day window only — no status, no
   validity, no capacity, no demo flag (`offers.py:317-319`). The correct gate for anything shown to a
   customer is `sellable_gates` (`:432-449`), which embeds the same freshness rule at `:448`.
4. **Two citations were off.** The fee columns are `models.py:214-215`, not `:227-228`, and
   `arrival_reference` is minted in `quotes.release_visit:607-609`, not in `models.py`. (`:214-215` was
   right when revision 2 was written; L1 has since moved those columns to `:228-229`, as 2.2 explains.)

### 2.2 Line references re-based after L1 (AG-0342, 2026-12-31)

L1 added fourteen lines of closed sets to `backend/models.py` at line 46, above everything this document
cites in that file, so every `models.py` reference written before L1 pointed fourteen lines high: `:407`
opened on a blank line, not on the constraint it was cited for. Each was checked one by one against the
file at `053c75c` and moved, here and wherever it recurs below:

| What is cited | Before L1 | Now |
|---|---|---|
| Fee defaults, `referral_fee_set_cents` and `referral_fee_pair_cents` | `:214-215` | `:228-229` |
| A lead must be reachable, `ck_leads_reachable` | `:407` | `:421` |
| `idempotency_key`, unique | `:418` | `:432` |
| `requested_city_id` | `:425` | `:439` |
| `need_type` | `:433` | `:447` |
| `consent_given` | `:458` | `:472` |
| `arrival_reference` | `:516` | `:530` |
| `class LeadEvent` | `:538` | `:552` |
| `class Install` | `:868` | `:882` |

References to every other file are as revision 4 left them: L1 changed `models.py`, one migration and one
test module, and nothing else. A line number is a pointer that goes stale with the next insertion above it,
so when a number and the name beside it disagree, search for the name.

---

## 3. The design

### 3.1 Four tables

The one thing the repository has never had is a **client**: it knows a driver (one request) and a shop (a
token), not a person who belongs to a shop and comes back. Everything else is wiring around that.

| Table | One row is | Enforcing constraint |
|---|---|---|
| `loyalty_members` | one person's membership at one shop: a permanent tap `token`, optional email or phone, `is_demo`, `external_ref` | unique `token`; unique `(shop_id, external_ref)` where not null |
| `loyalty_codes` | one short shareable code for one member and one price week | unique `lower(code)`; unique `(member_id, window_start)` |
| `loyalty_referrals` | the link between a code use and, later, the lead it produced | unique `(code_id, tap_nonce)`; unique `lead_id` |
| `loyalty_events` | one append-only fact about a member or a reward | unique `(install_id, event_type)` where `install_id` is not null |

Three rules that came out of review and are not negotiable:

- **No free-text name.** Identity is the token plus an optional email or phone. A name with neither is
  personal data that `privacy._identifiers` (`privacy.py:35-55`) can never find, which would make the
  Privacy page's deletion promise false for exactly the people this feature creates. Enrolment refuses
  a name without a contact.
- **`is_demo` on all four tables**, defaulted from `shop.is_demo` at creation. Demo isolation is a
  Non-negotiable in `AGENTS.md`, and a card issued at a demo shop must never become a real liability
  figure.
- **Two columns bought now, not later:** `loyalty_members.external_ref` and `loyalty_referrals.source`
  in a closed set `('tap','pos','api','import')`. Without them a shop importing its punch-card list
  duplicates every member on a second run, and no row records provenance. Two nullable columns buy the
  option; an API layer with no partner is scaffolding that rots and is refused.

**The member token is stored hashed, and that is the one place this table departs from the row above.**
`loyalty_members.token_hash` holds a SHA-256 of the token, never the token itself, the way `access_links`
holds a link's hash and says why: a leaked copy of the table must not let anyone mint referral codes as a
member, because those codes spend our fee. The clear token exists only in the wallet URL the member keeps.
L1 was built this way rather than as a plain `token` column, and the reasoning is recorded here so the
next agent reads a decision instead of an inconsistency.

### 3.2 The counter card, and why the shop does no admin

Revision 1 had the shop tapping "give a loyalty card" per customer, minting a member row and printing it.
That was wrong twice: it contradicts the pre-printed card the demand register already describes, and it
asks unpaid counter staff to do screen work while a customer waits — the single most likely reason the
programme enrols nobody.

The corrected mechanism, which is also cheaper to build:

1. **One static card per shop, printed once.** It carries the shop's name, one sentence, and a QR of the
   shop's enrolment link. The shop hands it over; nothing is created at that moment.
2. **The client enrols themselves** by tapping. The page asks for nothing but an optional email or phone,
   and shows the shop's live prices immediately. No counter work, no per-customer printing.
3. **The share happens at the counter, while the customer is still standing there.** The enrolment
   confirmation offers a pre-written message, sent from the customer's own phone, to the friend they have
   in mind. This exists because the demand review's central finding was that the whole programme rested
   on a deferred human act — a customer remembering to share months later — that nothing caused. Capturing
   the share in the moment is the cheapest high-impact change in this document, and it needs no schema.
4. **The printed card carries only the permanent enrolment token**, never a share code. A share code
   lives one price week (section 3.4); a printed code would expire in a fortnight, and a future agent
   would "fix" that by extending the code window and collapse the two-clock design. `links.py:3-5`
   states as a rule that a QR never carries a shop, intake, quote or reply token; putting a member token
   in one deliberately extends that rule, and this is the sentence that does it.

### 3.3 The tap, and the honesty the routing requires

```
   static card ──tap──▶ /loyalty/enrol/<shop-token>   → self-enrol, live prices, share at the counter
   member wallet ──▶  /loyalty/<member-token>          → live prices, this week's code, referrals, status
   friend taps a code ──▶ /loyalty/c/<code>           → that shop, if it has a fresh offer for the size
                                                        (if not, say so and show who does)
```

**The promise is conditional and must be checked, not assumed.** Because routing only ranks the referred
shop (section 2.1 item 2), and because `sellable_gates` is the real gate, the resolver must ask whether
that shop has a sellable offer before the page promises anything. When it does not, the page says so
plainly and shows the shops that do. That is not a degraded path — it is the difference between a
programme that keeps its word and one that sends a friend to a shop that cannot serve them. Size
coverage is the documented failure point of this business (`INSTALL_GROWTH_PLAN.md` section 3.3), so this
case is common, not an edge.

The wallet shows **state, never another driver's identity**: "a friend requested a price · Tue", never a
name or contact. The member's token is shareable by design, so anything rendered on that page can cross
to whoever holds the card.

### 3.4 The two clocks, and the one place each is derived

| Clock | Question | Source | Rule |
|---|---|---|---|
| **Code window** | may this code still be used? | derived from `offers.week_start` in one function | at most **14 days**; never stored as an independently editable pair |
| **Price truth** | is the price still real? | `offers.sellable_gates` + `freshness_cutoff` | the same gate the public site uses |

A tap must pass both. **Never use `offers.week_end()` for the window** — it returns the end of the
*current* price week, so a card issued on a Sunday evening would expire within the hour. Use
`week_start(now) + 14 days`. The coupling gets a test: assert the window never exceeds twice
`FRESHNESS_WINDOW_DAYS`, so drift fails the build instead of silently showing every visitor a
`needs_reconfirmation` page.

Nothing outside the resolver may decide whether a price is current. That single rule is what stops this
becoming two disagreeing truths.

### 3.5 Attribution, and the exact change to `leads.py`

```
static card / wallet ─▶ loyalty_codes.code ─▶ tap ─▶ loyalty_referrals(status='tapped')
   └─ the friend's own request ─▶ Lead(attr_source="loyalty", referral in loyalty_referrals.lead_id)
        └─ routing ─▶ quote ─▶ released_at + arrival_reference ─▶ visits.record("came")
             └─ Install ─▶ loyalty_events: installed ─▶ discount applied or reward suppressed
```

**A tap does not create a lead, and must not try.** `Lead` requires a reachable contact
(`models.py:421`), `consent_given` (`:472`), a city (`:439`), a need type (`:447`) and a unique
idempotency key (`:432`). A person who tapped a card has given none of those, so the only way to satisfy
"a tap produces a lead" is to fabricate a consent record — in the consent field. The tap creates a
referral row and nothing else; the lead appears when the friend actually asks.

**The billing mechanism, stated exactly.** Today `leads.py:304-317` sets `shop_link_shop_id` only for
`source == "shop_link"`, and that same branch forces `shop_organic`. So pinning and zero-billing cannot
be separated as the file stands. The change is two lines in that branch:

- set `shop_link_shop_id` when the source is `shop_link` **or** a resolved loyalty code names a shop;
- derive `lead_origin = "shop_organic"` **only** when the source is `shop_link`.

That yields the two economically different arrivals D1 describes, through one expression instead of two
behaviours: a member's own return is pinned and billed at zero; a friend's first purchase is pinned and
billed the shop's fee. It is a small change to the most load-bearing file in the system, which is exactly
why it is named here by file and line rather than called "one function".

### 3.6 The reward: we fund the new customer, the shop funds its own thank-you

This is the decision revision 1 got wrong, and the correction is worth more than the code it saves.

Revision 1 proposed paying a cash-equivalent credit to both the member and the friend. Three problems:
a credit is a liability issued the moment it is earned with nothing bounding it; the member's own return
is billed $0 under D1, so there is no revenue on that visit to fund anything from; and a member bounty
invites fraud (self-referral, coupon-group sharing) with no cap.

**The design now:**

| Who | What they get | Who funds it | Why |
|---|---|---|---|
| **The friend** | a visible discount at the quote, on the referred install | **us**, by reducing our referral fee on that same install by the discount amount | the friend is the one deciding; a price they can see before booking is the only thing that keeps the booking in-platform instead of a phone call to a shop whose name the code just handed them. Reducing our fee needs no reimbursement flow and creates no liability: the discount is a smaller invoice, not a promise |
| **The member** | recognition, standing, and — only if the shop opts in — a thank-you discount the shop sets and honours in its own price | **the shop**, or nobody | we cannot fund a bounty on a $0-fee return visit, and a bounty we cannot fund is a liability we should not invent. A shop that wants to reward its own returning customer is spending its own margin on its own customer, which is its call |

**The arithmetic.** The discount is capped at 40% of the fee actually recorded on that install, so a
$35 set carries at most $14 and our net is at least $21; a $20 pair carries $8 and nets $12. Cost per
acquisition therefore stays under the $15 ideal in `INSTALL_GROWTH_PLAN.md` section 2 without a media
budget. **The number that sizes it is `Install.referral_fee_cents`, never the shop's list rate** — the
list rate pays 40% of $35 on an install that earned nothing, which is what happens at a founding partner
(`visits.py:194-196`) and on a zero-fee install. When that recorded fee is zero, the reward is suppressed
and the wallet says why, in words.

**Reward liability, after this design: zero.** A discount self-extinguishes at the quote. There is no
balance, no expiry job, no unclaimed credit on a business with no revenue — which removes an entire
class of the machinery revision 1 would have had to build and audit.

### 3.7 Two modules, split where `offers.py` already draws the line

`loyalty_rules.py` — no session, no SQLAlchemy. `code_window(now)`, `code_is_usable(window, now)`,
`discount_cents(fee_cents)`, `balance(events)`, `refusal_sentence(state)`. This is the two clocks and the
money arithmetic, testable with a list literal and no database.

`loyalty.py` — session-bound, one function per operation, shaped like `visits.py`: a guard that returns a
refusal, then a single-shot effect that re-checks it, raising `LoyaltyError(message, status_code)` in the
same idiom as `VisitError`. Each carries a "what this refuses to do" docstring block, which is this
repository's own mechanism for stating an invariant (`visits.py:1-19`, `access.py:1-24`).

**The signature rule that makes this attachable to any system:** no function in either module accepts a
token. They accept a resolved `Shop`, `LoyaltyMember` or `referral_id`. Token-to-shop resolution stays in
the route layer, exactly as `shop_api._shop()` does it. A point-of-sale integration then becomes a route
that resolves its own credential and calls the same function — a new adapter, not a rewrite. This costs
nothing today and is purely signature discipline, so it is stated where the next agent will read it.

### 3.8 Ledger discipline

Append-only, balance as a sum. The reason to state out loud is not only auditability but concurrency:
read-balance, add, write-balance is the classic lost-update race, and two agents or a worker and a
request will eventually hit it. An append with a unique key has no such race. Nobody may later "optimise"
this into a cached balance column on the member row.

- **`loyalty_events` holds member and reward facts only.** Requested, quoted, booked, arrived and
  installed are already `LeadEvent` facts (`models.py:552`); they are projected through
  `loyalty_referrals.lead_id` rather than copied, so the wallet and the desk's audit trail cannot
  disagree — the exact failure the ledger exists to prevent.
- **Causal foreign keys, not JSON:** `install_id`, `referral_id`, `code_id`, `lead_id`. Reconciliation
  must join a discount to the install that funded it.
- **Closed event set:** `enrolled`, `code_issued`, `code_used`, `referral_linked`, `referral_installed`,
  `discount_applied`, `reward_suppressed`, `reward_adjusted`, `code_expired`, `referral_abandoned`,
  `member_merged`, `member_erased`. A money ledger without a reversal type cannot be corrected by an
  agent that is forbidden to edit, so `reward_adjusted` with a mandatory reason is not optional.
- **Closed actor set:** the shop's name, `"member"`, `"operator"`, `"system"`. `LeadEvent.actor` is free
  text and already carries three different conventions; an open field here becomes `"agent"` within a
  month.

### 3.9 Reaching a shop's current clients, without becoming a spammer

| Route | Verdict |
|---|---|
| We email a customer list the shop hands us | **Refused.** Under CASL the consent that matters is the recipient's, given to the sender. It also risks the domain every booking email depends on |
| The shop sends in its own voice, with our card and copy | **Recommended.** Zero consent risk to us |
| The client taps and opts in on the page | **The default path.** The only place we collect consent, from the person giving it, recorded with a timestamp the way `leads.consent_given` already is |
| We mail a member commercially later | Only with explicit opt-in on `email_subscriptions`, unsubscribe honoured, never implied by membership |

So the onboarding benefit is real and sellable, but it is *the shop reaches its own people and we make it
easy and measurable*, not *we mail your list*. That sentence must be in the shop-facing copy, because a
shop that believes otherwise has been misled at the moment of signing — which
`SHOP_VALUE_MAP.md` section 5 forbids.

### 3.10 The route that needs no shop cooperation, and why it may be the primary loop

Sam's shape, 2026-12-31: a person looking for tires searches, lands anywhere — a marketplace, a city
page, this tool — and once they have used it there is a **pass-it-on** feature that lets them, later, hand
the shop they did business with to someone else. The friend is pointed back to that shop, or at least to
the last one. The tie between the two people is the contact detail already on the record.

This is a better loop than the counter card for a reason that has nothing to do with marketing: **it
depends only on software we control.** The counter card depends on paid staff remembering to hand it over,
which was the single sharpest objection to the whole programme. So this is not an alternative to the card
— it is the primary route, with the card as the offline complement for a customer who never comes through
the online journey.

**What it attaches to, exactly.** The pass-on is offered at the one moment a person is most pleased and
most identifiable: immediately after an install is recorded, or on the confirmation of a request. At that
point the lead already carries a contact and a consent flag (`models.py:421`, `:472`), which is the tie
Sam described — no new identifier, no cookie, nothing invented. The shop is the `Install.shop_id`. This
maps onto an operation the operability review already specified, an attestation that a named contact is a
prior customer of a named shop, and it needs no new concept beyond a column recording where the
attestation came from.

**Two honest limits, both of which shape the copy rather than the code:**

- **A request is not a purchase.** If the person only asked for a price and never had an install, no shop
  did business with them. Pointing a friend at "the last shop they asked" is a weaker promise and must be
  labelled as one — "the shop you asked" is true; "the shop you bought from" would be invented, which
  `AGENTS.md` forbids outright. The safe default is to offer the pass-on only after a recorded install,
  and to treat the asked-but-not-bought case as a separate, clearly worded variant if it is ever built.
- **The tie can be abused.** If the friend's contact equals the member's contact, that is one person
  referring themselves for a discount, so it is refused. The rule is cheap: compare the normalised contact
  the erase path already normalises (`privacy.py:35-55`) and refuse a match.

**Wording, because the feature name decides whether anyone uses it.** "Generate loyalty" is builder
language: it describes the mechanism, not the benefit, and no customer has ever wanted to generate
anything. The wording that converts names the friend's gain and the friend's action: **"Send a friend $14
off"**, with the actual figure computed from the fee on that install, or **"Pass on your price"** where the
figure cannot be shown honestly yet. Never "refer", never "earn rewards", and never a number the record
cannot support.

**Why this is worth the project contribution.** It converts the programme's biggest adoption risk — a shop
must care enough to hand a card — into a software feature. It also widens the population from customers a
shop remembered to card to every customer who transacted at all, which is the whole addressable base. The
cost is one operation, one column and one screen, and it reuses the same code, wallet and discount path as
the counter route, so it is an increment rather than a second programme.

### 3.11 How the tie is resolved: cross-reference, not a conversation

Sam's instruction, 2026-12-31: no need to talk to a shop owner, because **we already know which shop a
driver went to last**, and the logic should work it out by tying an email to a referral code and
cross-referencing the records we hold. This section is that logic, written as rules rather than intent,
because attribution that is described loosely becomes attribution that credits the wrong person.

**The join key is the contact already stored, and nothing new is collected.** A lead carries an email or a
phone (`models.py:421`), an install reaches its shop through its lead, and a member is identified by a token
plus the same optional contact. So "which shop did they go to last" is a query, not a question for a shop
owner: the most recent `Install` reachable through a lead carrying that contact, ordered by the install's
own timestamp. That is a fact the database already holds.

**One normaliser, deliberately.** Email is lowercased and trimmed, phone is reduced to digits, exactly as
`privacy._identifiers` already does it (`privacy.py:41-55`). This is not tidiness: if attribution matches
on a different normalisation than erasure does, then a deletion request can miss the very records
attribution can see, and the Privacy page becomes false while every test still passes. Sharing one
normaliser makes the two agree by construction, and it is the reason this rule is stated here rather than
left to whoever writes the query.

**The resolution rules, in order:**

1. **Resolve the requester first.** When a request arrives carrying a code, normalise the requester's
   contact and look for existing records. If one resolves, the driver is known, and their last install
   gives the shop they did business with.
2. **Refuse a self-referral.** If the requester's normalised contact equals the referring member's, the
   code is one person discounting their own purchase. Refused, in the same sentence a customer can read.
3. **Link, do not merge.** The referral records the code, the resulting lead, and **the basis of the
   match** — which contact matched which record. A tie that cannot show its basis cannot be audited, and a
   wrong credit cannot be corrected through `reward_adjusted` if nobody can see why it happened.
4. **One contact is not one person.** A shared household inbox or a typo can match several records. The
   rule is to take the most recent matching record for "the last shop", never to combine two people's
   histories, and never to disclose one record's contents through another's match. Given the reward design
   in section 3.6 this is contained: the discount goes to the friend's own purchase, and the member's side
   is recognition only, so a mis-tie costs a thank-you rather than money. That containment is a reason to
   keep the reward shape as it is.
5. **No purchase, no promise.** If the contact resolves to records but none carries a recorded install,
   there is no shop that did business with them, and the pass-on is not offered. Same rule as 3.10, applied
   to the resolved case.

**This is a join, not tracking, and the distinction is worth stating because it looks like tracking.** No
cookie, no pixel, no new field, no observation of behaviour — the same rows queried a second way, on data
the driver gave us to get a quote. `AGENTS.md` forbids analytics and session recording; it does not forbid
reading our own table by a key we already index. A future agent who mistakes one for the other will either
delete a legitimate feature or smuggle in a banned one.

**The failure it prevents, stated plainly:** without cross-reference, every referral depends on a person
re-entering an identity we already hold, so the pass-on route would fail to credit exactly the drivers it
exists for — the ones who have already transacted. And the privacy consequence is the mirror of it: joining
by contact widens what an erasure must reach, which is why L6 is a gate rather than a nicety, and why the
two must share one normaliser.

---

## 4. Why this is a demand engine, and the test before the build

Demand is the weakest area in the readiness report, and the reason is not unbuilt channels: every existing
channel costs money or operator time to reach a stranger. `INSTALL_GROWTH_PLAN.md` section 2 caps cash
cost per install at $20, ideally under $15, against a $35–$45 fee. A shop's own customer base is the one
audience that costs nothing to reach, arrives with intent proven, and comes attached to a shop that has
already said yes. That is the strategic case: **this programme manufactures supply and demand in the same
act.**

**But one assumption carries all of it, and it must be tested before a table is built.** The assumption is
that a customer who bought tires will pass a code to a friend who needs tires at that shop. On the
review's judgement — labelled as judgement, not measurement — the deferred version of that act yields
roughly one install per four hundred handovers, while the counter-captured version yields materially
more for the same cost, because it does not depend on anyone remembering anything.

**So the first slice is not a schema. It is a test with no tables at all (L0):** one shop, printed cards,
a static page per shop, and four counts — taps per handover, shares made at the counter, shares made
later, and requests produced. The split between counter and later is the whole finding. If the deferred
share is near zero, the programme's shape is confirmed as counter-first and L3's wallet is a fallback
rather than the product.

**It is counted in handovers, not in weeks, and that correction is Sam's.** Two weeks was calendar
thinking: what L0 needs is a sample size, and the unit that matters is cards handed over. A busy counter
reaches a hundred in days. The share is measured **at the moment of sale**, by asking the question while
the customer is still standing there, so the decisive number arrives in one transaction rather than at the
end of a fortnight. The deferred count then becomes passive — it only matters if the counter figure is
weak. L0 also records post-install share intent, because section 3.10's route depends on a different
moment, and one test should be able to say which of the two loops is primary.

**No conversation with the shop owner is required to start it, and that is Sam's correction too.** An
earlier revision had the owner establish whether staff would hand a card and how many customers come
through in a week. It is useful and it is no longer a prerequisite: the duration is simply however long a
hundred handovers take, which is a fact the test reports rather than one it needs in advance. And the
question it answered matters less now, because the primary loop (section 3.10) needs no staff to behave in
any particular way.

**The pitch, corrected to lead with the benefit that survives D2:** the counter card and the pay-on-install
fee — "your customer taps a card, your live price is in their phone, and if they send it to a friend who
buys here, that friend gets a discount that comes out of our fee, not your margin. Your staff hands over
one card." Customer lists are mentioned only if the shop raises it, and then as "you send it, in your
voice, we make the card." Revision 1 led with the customer list, which is the one thing D2 refuses.

---

## 5. Build plan

| ID | Slice | Done when | Note |
|---|---|---|---|
| **L0** | **Counter test, no tables.** Printed card, static page, and the counts in section 4 | **100 cards handed over** at one shop, with shares measured at the moment of sale and post-install share intent recorded; the counter-versus-later split written down and the two loops ranked | Counted in handovers, not weeks. No conversation with the shop owner is a prerequisite — the duration is reported, not predicted |
| **L1** | Schema: four tables, migration `0033` (`down_revision="0032"`), RLS enabled inline in the same migration as `0032` does at `:59` | Migration applies, downgrades and re-applies; `test_rls_guard.py:36-47` passes; every table carries `is_demo`; the unique constraints of 3.1 exist and are tested by attempting the duplicate | No money, no email. **Built: AG-0340, one test corrected in AG-0341, on `main` as `053c75c`.** The round trip this row asks for was run in AG-0342 on a local PostgreSQL 15: `0033` down to `0032` took 35 tables to 31, back up restored 35 with RLS on all four, and the schema and RLS-guard tests passed afterwards. The automatic deploy has applied `0033` to the hosted database |
| **L2** | Enrolment: `POST /{token}/loyalty/cards` behind `_shop` and the write throttle, plus the shop-facing screen | A shop prints a card from its own page; the printed QR opens the enrolment page; the enrolment page refuses a name with no contact | **Under-scoped in revision 1:** this is a JSON route plus a React screen governed by `frontend/UI_SYSTEM.md`, not a button that already exists |
| **L3** | Client wallet and enrolment page, server-rendered at `/loyalty/...` | A wallet shows live sellable prices; with the price aged past seven days it shows the honest reconfirmation state; it renders state only, never another driver's identity; it is readable one-tap on a phone | **Route placement matters:** register a prefix-less router before `mount_site` (`server.py:159-164`), or the catch-all at `:317-318` renders the React shell instead and the page silently 404s its own API |
| **L4** | Tap resolves a code to a referral and no lead | A tap inside its window on a sellable price creates one referral and zero `leads` rows; a second submit of the same page creates nothing new; a tap outside the window, or on a lapsed price, is refused with a sentence; a double-submit is a no-op via a one-time `tap_nonce` | The `checkin.record_checkin` pattern (`checkin.py:248-255`) is the model; `leads`' idempotency key cannot be used because a cold server-rendered form cannot invent one stably |
| **L4b** | **Pass-on after an install** (sections 3.10 and 3.11): the resolution that ties a contact to the shop a driver last bought from, the attestation, the column recording the match basis, and the screen offering it | After a recorded install the driver is offered exactly one named action; the last shop resolves from the most recent install through the shared normaliser; a contact identical to the member's own is refused as a self-referral; a contact matching several records takes the most recent and never combines them; a contact with no recorded install is offered nothing; the referral stores its match basis; no lead is created by the attestation itself | The only route that needs no shop cooperation, so it is worth building before any slice that depends on staff behaviour. It reuses L1–L4; it is an increment, not a second programme |
| **L5** | The money hook: `leads.py` decoupling, then the credit in `visits.record` after the install is added | A loyalty-attributed lead is pinned and billed; the discount never exceeds 40% of the recorded fee; a zero-fee or founding-free install produces `reward_suppressed` and no discount; a retried visit cannot double-credit | The hook goes inside `visits.record`'s `came` branch, which is what inherits the `with_for_update` lock (`admin_api.py:902`) and the single commit; a hook in the route or after the commit loses both |
| **L6** | Governance: desk view of members, referrals and discounts given; `privacy._find` extended to loyalty members | Erasing a member with no lead succeeds, contact fields clear, the ledger count is unchanged; the desk can answer what the programme cost against what it collected; erasure reaches every record the shared normaliser can see and attribution can reach, tested by erasing a contact that has both an install and a membership | `privacy._find` (`:69-78`) currently sees only leads, interest, subscriptions and raises at `:114-115` — a counter-only member is invisible, so the Privacy page would be false |
| **L7** | The demand kit: printed card artwork via `links.qr_svg`, the shop one-pager, the member share message | Files exist in `docs/marketing/`, a shop can run the programme from the page alone, arrivals are attributable | Reuses `links.qr_svg` (`links.py:33-37`, `segno` already a dependency) rather than adding a QR service that would leak the token |

**Order rationale.** L0 removes the assumption risk before any irreversible cost. L1–L3 give a shop
something real to hand out with no money at risk. L4 is attribution without money, harmless on its own.
L4b sits beside it because it is the same referral with a different minting path, and because it is the one
route that needs no shop to change how its staff behave. L5 is the money, last, behind a conservative rule
that suppresses rather than guesses. L6 makes it governable before it is promoted. L7 is the kit, and it
comes last because a card pointing at an unfinished page is worse than no card.

---

## 6. Decisions, settled 2026-12-31

Sam delegated these ("you decide and make sure to build the best on market"). Each keeps its reasoning,
because a decision without its reason is a rule the next agent relitigates.

| # | Decision | Settled as | Reversing it costs |
|---|---|---|---|
| D1 | Is a member's own return billed at $0 or the fee? | **$0 on the member's own return; the shop's fee on a friend's first purchase** | the two-line change in `leads.py:304-317`, plus a conversation with any onboarded shop |
| D2 | May we email a shop's client list? | **No.** The shop sends in its own voice; consent is captured at the client's tap | counsel, not code |
| D3 | What the reward is and who funds it | **We fund the friend's discount by reducing our fee on that install, capped at 40% of the fee actually recorded; the member gets recognition and any thank-you the shop chooses to fund itself.** No cash-equivalent credit, so no reward liability exists | one function in `loyalty_rules` plus the settlement shape |
| D4 | Do members become a marketing audience? | **Only by explicit opt-in on the membership page** | a consent-scope change needing counsel |
| D5 | Retention after an erase | **Keep the anonymised ledger and the discount record; remove contact fields** | a privacy review |

**Deliberately not built:** a partner API, API keys, rate-limit tiers and docs. Three nullable columns and
the no-token signature rule buy the option; an API with no partner is scaffolding that rots.

---

## 7. What this adds to the demand record

Three methods registered in [`DEMAND_LOG.md`](DEMAND_LOG.md) — counter enrolment (D-010), member-to-friend
referral (D-011), shop-sent invitation (D-012) — plus three the reviews surfaced: a counter-staff
incentive, post-install review capture, and a seasonal changeover reminder to opted-in members, which is
both the market's real demand spike and the answer to the deferred-share problem. None has been executed;
the register carries no result, only decisions.

---

## 8. Answers turned down, and why

1. **A generic coupon table.** Fails R1 — a code that does not know its shop cannot produce that shop's
   offer — and gives no attribution.
2. **Emailing the shop's list.** The fastest reading of R2, refused in 3.9 for consent and deliverability.
3. **Reusing `access_links` as the client credential.** Those are spent on first open and die in 20
   minutes by design; a wallet card must survive a year. Reusing the idea without corrupting the
   mechanism is the point.
4. **A new expiry clock for codes.** A second source of truth on price freshness. The window bounds
   permission, `sellable_gates` bounds truth.
5. **Baking the price into the code.** The staleness Sam named.
6. **A cash-equivalent reward credit.** Revision 1 had it; it is a liability with nothing bounding it, it
   cannot be funded on a $0-fee return visit, and a member bounty invites fraud. Replaced in 3.6.
7. **Caching a balance on the member row.** The one optimisation that would silently break the ledger's
   concurrency safety. Named here so a future agent recognises it as a trap rather than an improvement.

---

## 9. Risks

| Risk | Why it matters | Mitigation |
|---|---|---|
| **Nobody hands the card** | The channel depends on unpaid staff | one static card, no counter admin, and L0 measures whether a human will hand it at all |
| **The member never shares** | The programme's central assumption | share captured at the counter in the customer's own words; seasonal reminder to opted-in members |
| **The friend phones the shop instead** | A real install we never see | the friend's benefit only exists in-platform, at the quote |
| **A size the shop does not cover** | The promise breaks on the most common case | the resolver checks `sellable_gates` before promising, and says so honestly |
| **A copied counter page mints members** | The shop token is the whole credential | bounded (an install and a shop confirmation must still happen); reuse the existing write throttle; enrolment writes a ledger event so a burst is visible |
| **A forwarded member card** | Anyone holding the token sees that member's view | the view holds only that member's own state, no other driver's identity, and no payment ability |
| **A driver passes on a shop they never bought from** | The friend is told "the shop you bought from" when nothing was bought, which is an invented fact | the pass-on is offered only after a recorded install; the asked-but-not-bought case is a separately worded variant, and the copy says "asked", never "bought" |
| **A shared household inbox ties the wrong person** | One contact can match several records, so a discount could be credited to the wrong household member | the most recent record wins, histories are never combined, the match basis is stored, and the money lands on the friend's own purchase rather than in a balance — so a mis-tie costs a thank-you, not cash |
| **Self-referral through the pass-on route** | One person takes the discount on their own purchase | refuse when the friend's normalised contact equals the member's, using the same normalisation the erase path already applies |
| **Personal data outside the erase** | The Privacy page goes false | L6 is a gate, and the no-name rule removes the un-findable case |

## 10. Next action

**Run L0.** It needs no code, no table and no decision, and it is the only slice that can tell us whether
the rest is worth building — and now also which of the two loops is primary: the counter card, which needs
a shop's staff to act, or the pass-on after an install, which needs only software (section 3.10). One test
answers both, because it observes both moments.

**L1 is built and on the host (AG-0340, AG-0342). L2 is the next build slice.**

**L0 cannot start today, and that is measured rather than assumed.** On 2026-12-31 (AG-0342) the hosted
database held no active real shop: 339 real shops are `onboarding`, four of them hold a link and none has
posted a price, and every live price belongs to a demo shop. Until one real shop is live there is no
counter to hand a card over at, so L0's first prerequisite is the first shop, not the print run.
