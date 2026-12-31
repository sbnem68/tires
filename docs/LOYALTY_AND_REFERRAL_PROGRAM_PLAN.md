# The loyalty and referral programme: what it has to attach to, how it is built, and what it earns

**Asked for by Sam, 2026-12-31:** a loyalty programme where any referral code generates offers specific
to the shop that referral came from, so a shop can be onboarded on the benefit of us reaching its
current clients with rewards; where the client gets tap access and never has to remember a login or an
emailed code; where codes stay current to the week or two so nothing shown is stale; and where the
referral ties to the client actually walking into the shop, so a customer who bought before the
loyalty existed is still recognised and sees the loyalty "in all fathoms as it happens".

**What this document is.** Discovery, mapping and the build plan. It is the answer to "what exists, what
is missing, what exactly gets built, in what order, and what it is worth" — with every claim about the
current build traced to a file and a function. It changes no code, adds no migration, deploys nothing
and mails nobody. The demand methods this programme introduces are registered in
[`DEMAND_LOG.md`](DEMAND_LOG.md), because demand work in this repository is logged rather than assumed.

**Read with:** `AGENTS.md` (protocol, craft duty, conversion affinity), `docs/SHOP_VALUE_MAP.md`
(economics, the leak list, section 5's "how to add value without reducing it"), and
`docs/INSTALL_GROWTH_PLAN.md` section 2 (the cost-per-install guardrails this programme has to respect).

---

## 1. What was asked, separated into the six things that actually have to work

The request reads as one feature. It is six, and they fail for different reasons, so they are named
separately here and each gets its own answer later in this document.

| # | The requirement, in Sam's words | The engineering question underneath it |
|---|---|---|
| R1 | "any referral codes to generate offers specific to the shop that referral came from" | A code must resolve to exactly one shop, and that shop's live prices, without breaking the one-shop-per-request routing rule |
| R2 | "onboard with the benefit to the shop of allowing us to reach out to their current clients with rewards" | Who is the legal sender to a shop's existing customer, and whose consent covers it |
| R3 | "easy tap access so they don't have to remember login information from email" | A credential that survives a wallet, a counter and a lost inbox, with no password and no login |
| R4 | "codes generated are current to the week or 2 so as to not be stale... clients see up to date items" | Two clocks, not one: how long a *code* is usable, and how long a *price* is true |
| R5 | "the referral should tie to when the client ultimately goes into the shop" | Attribution that survives tap → request → quote → booking → counter → install, ending at the only event that is money |
| R6 | "a client who had bought from before they implemented the loyalty yet see the loyalty in all fathoms as it happens" | Honest recognition of a customer whose history we do not hold, and a live view a non-technical person trusts |

---

## 2. What already exists, and what it is called

This is the part that decides the whole design. Roughly eighty per cent of the machinery already exists
under other names; the programme is mostly assembly and one genuinely new identity concept. Building a
parallel loyalty stack would duplicate the truth and is refused in section 8.

### 2.1 The pieces this programme must attach to

| Need | Already in the repository | Where |
|---|---|---|
| A shop's live, priced offer with a freshness clock | `ShopOffer`, `is_fresh`, `freshness_cutoff`, `FRESHNESS_WINDOW_DAYS = 7`, `freshness_payload` returning `confirmed_this_week` / `needs_reconfirmation` | `backend/offers.py:292`, `:308`, `:317`, `:345` |
| Week anchoring for a rolling window | `week_start` (the Monday of the price week, UTC) and `week_end` (last second of the coming Sunday) | `backend/offers.py:295`, `:303` |
| A shop pinned to an arriving driver | `source=shop_link` + `shop=<slug>` sets `shop_link_shop_id`, and `lead_origin = "shop_organic"` | `backend/leads.py:304-317` |
| Money that attaches only to a completed visit | `Install` is created by `visits.py` on `came`, fee read from the shop's own recorded term, and **fee is zero when `lead_origin == "shop_organic"`** | `backend/visits.py:185-191`, `backend/models.py:868` |
| The counter reference that ties a person to a booking | `Lead.arrival_reference`, minted at release with `released_at` | `backend/models.py:517-523` |
| Tap access with no password | The token-is-the-credential model: shop intake link is **permanent on purpose**, admin links are one-time and 20 minutes | `backend/access.py:1-24`, `LINK_TTL`, `MAX_SHOPS_PER_EMAIL` |
| A shop-side counter surface | The shop's own token page and its routes (`/{token}`, `/{token}/requests/{id}/answer`, offers and confirm) | `backend/shop_api.py:51-237` |
| Server-rendered one-tap pages a phone can open cold | post-visit check-in GET renders read-only, POST records once, idempotently | `backend/checkin.py:1-20`, `backend/public_api.py:584-641` |
| An append-only event ledger per record | `LeadEvent`, written by every routing and visit step | `backend/models.py:538`, `backend/routing.py` |
| Transactional mail that cannot be lost | `EmailOutbox` with dedupe keys, retries and a terminal failure the desk reads | `backend/models.py:552`, `backend/email_outbox.py` |
| Marketing consent that is separate from transactional consent | `EmailSubscription.opted_in`, `email_subscriptions`, `audience_campaign_sends` cooldown, RFC 8058 unsubscribe | `backend/audience.py:1-15`, `backend/models.py:992` |
| Fee arithmetic per shop | `referral_fee_set_cents` (default **3500**), `referral_fee_pair_cents` (default **2000**) | `backend/models.py:227-228` |
| Erasing a driver's personal data | owner-only erase that keeps money records and removes contact fields | `backend/privacy.py`, G1 in `docs/ROUTE_PAST_80.md` |

Two facts in that table deserve to be said out loud, because they change the plan:

1. **The billing fork already exists in code.** `visits.py` already writes a **zero** referral fee when
   `lead_origin` is `shop_organic`, and a real fee otherwise. So "is a returning customer a referral?"
   is not a question this plan has to invent an answer for in the schema — it is a question of which
   `lead_origin` a loyalty arrival is stamped with. That makes the commercial decision cheap to apply
   and cheap to reverse, which is exactly what an open decision should be.
2. **The freshness clock is already seven days and already shop-confirmed.** `FRESHNESS_WINDOW_DAYS = 7`
   with `confirm()` extending validity to the end of the price week. Sam's "current to the week or two"
   is therefore not a new requirement; it is this clock, read honestly. A parallel code-expiry system
   would be a second source of truth about the same thing, which section 8 refuses.

### 2.2 What genuinely does not exist

**There is no client.** The repository knows drivers (a `Lead`, reachable, consenting, one request) and
shops (a `Shop`, with a token). It has no concept of a person who belongs to a shop and comes back. That
is the one new identity the programme needs, and everything else in this plan is wiring around it.

Two things follow, and both are constraints rather than preferences:

- **The client is not a user account.** Drivers never sign in (`AGENTS.md`, Non-negotiables). So the
  client's credential has to be a token in the same family as the shop's permanent link, not a login.
- **A client's loyalty record is personal data.** It must fall inside the erase that already exists,
  keeping money records and removing contact fields, or the Privacy page becomes false the day this
  ships. That integration is a build item, not a footnote (L6).

---

## 3. The design

### 3.1 Four new tables, and why each one is necessary

| Table | One row is | Why it cannot be folded into an existing table |
|---|---|---|
| `loyalty_members` | one person's membership at one shop, holding the permanent tap `token`, the contact detail when we have it, and the shop's attestation that this person was already a customer | `Lead` is a request, not a person: it is created per ask, and the same customer returning three times is three leads. `EmailSubscription` is a marketing profile with no shop and no consent to a shop relationship |
| `loyalty_codes` | one short human-readable code, scoped to a shop, optionally owned by a member, valid inside one anchored window | A code outlives neither a lead nor an offer: it must be resolvable *before* a request exists. Putting it on `ShopOffer` would tie a shareable code to one price, which is exactly the staleness Sam named |
| `loyalty_referrals` | the link between a code use and the `Lead` it produced, plus the member credited | `Lead.attr_source` is a string for reporting; money and credit need a foreign key that cannot be typo'd. Keeping it out of `leads` also means no schema change to the most load-bearing table in the system |
| `loyalty_events` | one append-only fact: enrolled, code issued, code used, requested, quoted, booked, arrived, installed, reward earned, reward redeemed, reward expired | The wallet's "in all fathoms as it happens" view is a *render of the ledger*, not a stored summary. A mutable `balance` column would let the screen and the history disagree, and the repository's rule is that a money record is never rewritten (`referrals.py:1-20`) |

Rewards are ledger rows with an amount and a status, never a balance column. A member's balance is the
sum of their ledger, so the number on the screen is always traceable to the events behind it — the
`logic` half of the craft duty in `AGENTS.md` step 5.

### 3.2 The tap flow, end to end

The counter is the entry point, not an email. That single choice answers R2, R3 and R6 at once, and it
is why the programme does not need a purchased list.

```
   SHOP COUNTER (shop's existing token page)                CLIENT PHONE                    SHOP COUNTER
   ─────────────────────────────────────────                ────────────                    ────────────
   "Give a loyalty card"  ──creates──▶ loyalty_members ──QR──▶  /loyalty/<token>
        │                                   │                    wallet: live offer,
        │                                   │                    live status, live history
        │                                   └──"already a customer" tick ──▶ attested,
        │                                                                   with shop + time
        └──prints the card, with the member's own share code
```

1. **Enrolment happens in front of the person.** The shop, already holding its own token page
   (`shop_api.py`), taps "give a loyalty card". That creates a `loyalty_members` row with a random
   token, and shows a QR and a short code the shop prints or hands over. Because a human at the counter
   did it, the membership is attested rather than inferred — and the optional "already a customer" tick
   is the shop's statement, recorded with the shop's identity and the time, not our guess (R6).
2. **The client taps and is in.** `/loyalty/<token>` renders the wallet: the shop, the shop's
   *currently fresh* price for the client's size, this week's share code, their referrals and where each
   one stands, and their rewards. No login, no emailed code, no password, nothing to remember — the
   card in the wallet or the photo of it is the credential (R3). This is the same trust model
   `access.py:1-24` already documents for a shop's permanent link, and the same reasoning applies: a
   card taped in a wallet is a copy, so the link must be permanent and it must not be a bearer of
   anything but that person's own view.
3. **The share code is the shop's offer, for this week.** A member's code resolves at tap time to the
   shop's live, fresh offer. Nothing about a price is baked into a code, so a code can never show a
   price the shop has stopped standing behind (R4). A friend who taps it lands on that shop's page with
   the shop already identified, exactly like `source=shop_link` — so the one-shop-per-request rule is
   not broken, it is satisfied by the code.
4. **The friend asks.** The request is created with the loyalty attribution attached (R5), and the
   existing pipeline takes over unchanged: routing, quote, booking, release, `arrival_reference`, and
   finally `visits.py` recording `came`, which is the only moment money exists.
5. **Everyone sees the truth immediately.** Each of those steps appends a `loyalty_events` row, and the
   wallet re-renders from it. The member sees "Maya requested a price · Tue", "booked for Thursday",
   "visited · installed". No promise is made before the shop has confirmed, consistent with
   `ROADMAP.md` section 1a.

### 3.3 The two clocks (R4, answered precisely)

Sam's "current to the week or two" needs two separate guarantees, and conflating them is how loyalty
programmes end up advertising dead prices.

| Clock | Question it answers | Where it comes from |
|---|---|---|
| **Code window** | may this code still be used? | `loyalty_codes.valid_from` / `valid_until`, anchored on `week_start()` and bounded at **14 days** — one price week by default, two at most |
| **Price truth** | is the price this code resolves to still real? | the existing `offers.is_fresh()` gate, seven days, shop-confirmed, already enforced by the public offer query |

A tap must pass **both**. A code inside its window that resolves to a shop whose price has lapsed shows
the honest `needs_reconfirmation` state the system already has vocabulary for, and offers the shop's
next fresh price — it never shows the lapsed one. That is the whole of R4, and it is enforced in one
place: the resolver. Nothing else in the programme is allowed to decide whether a price is current.

### 3.4 Attribution that survives to the counter (R5)

```
loyalty_codes.code
   └─ tap ─▶ loyalty_referrals(code_id, shop_id, member_id)      [created at the tap, before any request]
        └─ Lead(attr_source="loyalty", shop_link_shop_id=<shop>)  [one request, existing table]
             └─ Quote ─▶ booking ─▶ released_at + arrival_reference   [existing relay, unchanged]
                  └─ visits.py records "came" ─▶ Install           [the only money event]
                       └─ loyalty_events: installed  ─▶ member credited, reward issued
```

Two rules keep this honest, and they are the same two the repository already lives by:

- **Nothing is credited at the tap, the request, the quote or the booking.** A member is credited when
  `visits.py` records the visit, because `referrals.py` and `visits.py` both hold the rule that only an
  install is money. A referral programme that pays on clicks is a programme that pays for clicks.
- **The arrival reference is the bridge a shop already uses.** The person at the counter says a short
  code that ties to a booking (`models.py:517-523`); the loyalty referral rides on that same lead, so
  the walk-in is the same event the shop is already being asked to confirm. No new counter ritual is
  invented for staff to forget.

### 3.5 The billing fork, stated as the open decision it is

The programme creates two economically different arrivals, and only Sam can price them.

| Arrival | Who it is | `lead_origin` today's code would give | Fee today |
|---|---|---|---|
| A member's **own** return purchase | the shop's existing customer, retained | `shop_organic` when arriving shop-scoped | **$0** (`visits.py:185-191`) |
| A member's **friend**, first purchase | genuinely new demand we created | `tires4today` | the shop's own recorded fee (defaults: **$35** set / **$20** pair, `models.py:227-228`) |

**Recommendation:** keep it exactly as the code already behaves — **$0 on the member's own repeat, the
shop's fee on a friend's first purchase.** The reasoning is that a shop will not pay a referral fee on
a customer it already had, and asking it to is the fastest way to lose the onboarding conversation this
programme exists to win; whereas a friend brought in is demand that did not exist, which is precisely
what the fee is for. This also matches the shape of the open `source=shop_link` question in
`docs/SHOP_VALUE_MAP.md` section 4 item 1, and should be decided with it rather than separately.

The build order protects this decision: L1–L3 ship with **no money path at all**, and L4–L5 land with
the conservative `$0` default. So the programme cannot send a wrong invoice while the question is open.
A wrong bill costs a shop relationship that took a phone call to earn; a delayed fee costs nothing.

### 3.6 What "reaching their current clients" is allowed to mean (R2)

This is the requirement with a legal edge, and it is where the plan deliberately refuses the obvious
build. `docs/ROUTE_PAST_80.md` G3 already lists CASL consent as an owner-and-counsel item, and
`audience.py` guarantee 1 holds the line that transactional consent never authorises marketing.

| Route | How it works | Verdict |
|---|---|---|
| We email the shop's client list that the shop hands us | fastest to "reach their clients" | **Refused.** Under CASL the consent that matters is the recipient's, given to the sender. A shop's list is the shop's relationship, not our consent to mail those people, and we would be the sender of unsolicited commercial mail. This is also a deliverability risk to the domain the whole business sends from |
| The shop sends the invitation itself, in its own voice, with our card and copy | we supply a printable card, a QR and one paragraph of copy; the shop's own system or counter does the sending | **Recommended.** Zero consent risk to us, and the shop's customers hear from the shop they already trust |
| The client taps the card and opts in on the page | the tap is the client's own act; the page carries explicit consent text, recorded with a timestamp, the way `leads.consent_given` / `consent_text` / `consent_at` already work | **Recommended, and this is the default path.** It is the only place we collect consent, and we collect it from the person giving it |
| We mail a member commercially later | only with explicit opt-in on the `email_subscriptions` record, unsubscribe honoured | **Allowed only inside the existing audience rules**, never implied by membership |

So the onboarding benefit Sam described is real and sellable — "we will turn your customer list into a
channel" — but it is delivered as *the shop reaches its own people, we make it easy and we measure it*,
not as *we mail your list*. That sentence is the one that has to be in the shop-facing copy, because a
shop that believes we will email its list and then finds we will not has been misled at the moment of
signing, and `SHOP_VALUE_MAP.md` section 5 forbids making a promise before the path that keeps it exists.

---

## 4. Why this is a demand engine and not a features list

Demand is the weakest area in the readiness report — 20% now, 45% with code and writing alone — and the
reason is not that the channels are unbuilt. It is that **every existing channel costs money or operator
time to reach a stranger.** `docs/INSTALL_GROWTH_PLAN.md` section 2 sets the guardrails: cash cost per
install under $20 and ideally under $15, no Facebook spend until organic produces an install in that
location, and operator time as the real cost at 8–12 minutes per inquiry. At a $35–$45 fee, that
arithmetic leaves almost no room to buy a customer.

A shop's own customer base is the one audience in this market that costs nothing to reach and arrives
with intent already proven. That is the strategic point of the programme:

1. **It manufactures supply and demand in the same act.** A shop that says yes brings a list of people
   who have already bought tires from it. No other onboarding lever in this repository does that — the
   current shop pitch is a listing and a receipt.
2. **It is the only channel whose cost per install can be near zero.** The reward is paid from the fee
   on a *new* customer, not from media spend, so it survives the guardrail that kills paid acquisition.
3. **It compounds.** Every friend who installs becomes a member with their own code. The channel is a
   loop, not a line, which is what "increase demand" has to mean at this stage.

### 4.1 The reward arithmetic, and the cap it forces

Rewards are real money and the guardrail is a hard number, so the sizing is arithmetic rather than
judgement. The shop's fee is the shop's own recorded term; the defaults in the model are $35 set and
$20 pair (`models.py:227-228`).

| Package | Shop's fee (default) | Reward if it were $10 friend + $10 member | Net to us | Verdict |
|---|---:|---:|---:|---|
| Set of four | $35.00 | $20.00 | $15.00 | At the ceiling — a 57% reward is not a programme, it is a discount we pay for |
| Pair | $20.00 | $20.00 | $0.00 | Impossible. The pair fee cannot fund a $20 reward at all |

**Proposed rule:** total reward ≤ **40% of the shop's recorded fee**, split evenly between the friend
and the member, floored at $5 and capped at $14 on a default set. That gives $7 + $7 on a default set
($14 of $35, 40%) and $4 + $4 on a default pair, and it scales automatically for a shop that has
negotiated a different fee, because it reads `referral_fee_set_cents` rather than a constant. A shop
that wants a bigger reward can fund the difference itself — which is a good conversation to have with a
shop that says its customers are price-driven, and costs us nothing.

This is a **decision for Sam**, not a default this plan can take: the 40% figure is a proposal with its
arithmetic shown, and the alternative — a flat $10 — is only defensible on sets where the fee is $45.

---

## 5. Build plan

Seven slices, ordered so that every one of them is useful on its own and none of them can send a wrong
invoice. Each names what proves it done, in the repository's style: a count, a record, or an observed
behaviour, never "implemented".

| ID | Slice | Done when | Notes |
|---|---|---|---|
| **L1** | Schema: `loyalty_members`, `loyalty_codes`, `loyalty_referrals`, `loyalty_events`; migration; RLS consistent with the newer tables | Migration applies, downgrades and re-applies locally; a member, a code and a ledger row round-trip in tests; no existing table altered | Follows `0019_rls_for_the_newer_tables` and the `0032` conventions |
| **L2** | Counter enrolment: "give a loyalty card" on the shop's token page, member token minted, "already a customer" attestation recorded with shop and time, printable card | A card is created from the shop page and its QR opens the wallet page; the attestation appears with its author and timestamp | Reuses `shop_api.py` auth (the shop token); no new credential |
| **L3** | Client wallet at `/loyalty/<token>`: live fresh offer, `needs_reconfirmation` state when the price has lapsed, this week's share code, ledger history, rewards | A wallet renders a fresh price; with `confirmed_at` aged past seven days it renders the reconfirmation state and never the lapsed price; the page is readable on a phone with one tap | Server-rendered like `checkin`, to survive a cold open. **No money path yet** |
| **L4** | Redemption: tapping a code creates `loyalty_referrals` and a `Lead` with `attr_source="loyalty"` and the shop pinned; resolver enforces both clocks | A tap inside its window on a fresh price produces one lead pinned to the right shop; a tap outside the window is refused; a lapsed price is refused; a second tap cannot double-create | Reuses the `shop_link` pinning path so one-shop-per-request is untouched |
| **L5** | The money hook: `visits.py` records `came` → ledger credit and reward, at the conservative `$0` default until Decision 1 is answered | A recorded install appends the credit event exactly once, and a no-show appends nothing; the reward respects the 40% cap; the fee behaviour is unchanged from today | The strictest tests in the programme belong here |
| **L6** | Governance: desk view of members, live referrals and outstanding reward liability; owner erase reaches loyalty members keeping money rows; no member contact detail in any shop-facing payload | The desk can answer "how much reward do we owe" and "who is this referral"; erase removes contact fields and keeps the ledger; a payload test proves no contact detail crosses to a shop | `privacy.py` integration is the non-negotiable one |
| **L7** | The demand kit: printable counter card with QR, a one-page shop explanation of the programme in the shop's words, the member's share message, and the tracked `source=loyalty` convention | Files exist in `docs/marketing/`, a shop can run the programme from the page alone, and every arrival is attributable to `loyalty` in the channel report | This is the slice that turns the build into demand |

**Why this order.** L1–L3 give a shop something real to hand out with no money at risk, which means the
first shop conversation can happen before the billing question is answered. L4–L5 are the attribution and
the money, in that order, because attribution without money is harmless and money without attribution is
a bill nobody can justify. L6 makes it governable before it is promoted — a programme with no
outstanding-liability view is a programme that discovers its costs at the end of the month. L7 is the
demand kit, and it comes last because a card that points at an unfinished page is worse than no card.

---

## 6. Decisions this plan cannot take

| # | Decision | Why it needs Sam | Proposed answer |
|---|---|---|---|
| D1 | Is a member's own return purchase billed at $0 or at the shop's fee? | It prices a shop relationship; the code supports either through `lead_origin` | **$0 on the member's own, the fee on a friend's first purchase**, decided together with the open `source=shop_link` question |
| D2 | May we email a shop's client list at all? | CASL consent, and it is already an owner-and-counsel item at `ROUTE_PAST_80.md` G3 | **No.** The shop sends in its own voice; consent is captured at the client's tap |
| D3 | The reward cap and who funds it | It is money out, and the guardrail is a hard number | **40% of the shop's fee, split evenly, floored at $5**; a shop may fund a larger reward itself |
| D4 | Do members become a marketing audience | Consent scope, and `audience.py` guarantee 1 forbids inference | **Only by explicit opt-in on the membership page**, never implied by enrolling |
| D5 | Retention of the member ledger after an erase | Privacy page truth versus money records | **Keep the money events and the anonymised ledger, remove contact fields**, matching G1's existing rule |

---

## 7. What this adds to the demand record

Every method this programme introduces is registered in [`DEMAND_LOG.md`](DEMAND_LOG.md) with its
status, its cost model and what would prove it worked. In summary, three new methods:

1. **Counter enrolment (D-010)** — the shop hands a card at the moment of sale. Cost per enrolment: the
   card. Proven by enrolments per shop per week.
2. **Member-to-friend referral (D-011)** — a member's code brings a person who did not exist in our
   funnel. Cost per install: the reward, capped. Proven by installs with `attr_source=loyalty` and a
   referring member.
3. **Shop-sent customer invitation (D-012)** — the shop invites its own list in its own voice, using our
   card and copy. Cost per install: zero media. Proven by enrolments whose arrival carries the shop's
   campaign tag.

None of these has been executed. Nothing in `DEMAND_LOG.md` claims a result; the register exists so the
next agent can see what was decided, what was refused and why, instead of re-arguing it.

---

## 8. Answers I turned down, and why

The craft duty in `AGENTS.md` step 5 asks for the cheaper or more obvious answer and the reason it lost.
These are the five that were genuinely tempting.

1. **A generic coupon-code table with no shop scope.** Cheaper, and it would ship in a day. It fails
   R1 outright — a code that does not know its shop cannot produce that shop's offer — and gives no
   attribution, so the demand it creates is unmeasurable. Rejected.
2. **Emails to the shop's client list.** The fastest reading of "reach out to their current clients".
   Refused for the CASL and deliverability reasons in 3.6; it also makes us the sender of unsolicited
   mail from the domain the entire business depends on. Rejected loudly rather than absorbed.
3. **Reusing `access_links` as the client credential.** Superficially perfect: tap access already
   exists. But those links are *spent on first open* and die in 20 minutes by design (`access.py`), and
   a wallet card has to survive a year in a wallet. Mixing the two would either break the one-time
   guarantee or strand the card. A separate permanent token, on the same model as the shop's permanent
   link, is the correct reuse of the *idea* without corrupting the mechanism.
4. **A new expiry clock for codes.** Obvious, and wrong: it would be a second source of truth about
   price freshness, and the two would eventually disagree on a screen a customer is looking at. The code
   window bounds permission; `offers.is_fresh` bounds truth. One clock decides each question.
5. **Baking the price into the code.** This is what makes most coupon systems go stale, and it is
   precisely the failure Sam named. The code resolves live, so it cannot advertise a price the shop has
   stopped standing behind.

---

## 9. Risks, and the ones that could sink it

| Risk | Why it matters | Mitigation in this plan |
|---|---|---|
| **A shop believes we will email its list** | It is the headline benefit; if it is not true we have misled a shop at signing, which `SHOP_VALUE_MAP.md` section 5 forbids | The shop-facing copy says the shop reaches its own customers, and D2 is answered before any shop-facing text is written |
| **Reward cost outruns the fee** | A pair install cannot fund a $20 reward at all (section 4.1) | The 40% cap reads the shop's own fee; pairs get a pair-sized reward |
| **Counter staff do not enrol anyone** | The whole channel depends on a human handing over a card | L2 puts the action on the page the shop already uses, in one tap; L7 supplies a printed card so it is not a screen ritual |
| **A member's card is forwarded or shared** | Anyone holding the token sees that member's view | The token shows only that member's own view, names no one else, and carries no payment ability — the same boundary `access.py` documents for shop links. Reward redemption, when it is built, needs a second factor at the counter |
| **Personal data outside the erase** | The Privacy page becomes false | L6 is a build gate, not a follow-up |

## 10. One next action

**Take D1 and D2 to Sam, then build L1.** The schema is the only slice that nothing else can proceed
without, and it carries no money and no email, so it is safe to build while the commercial questions are
being answered.
