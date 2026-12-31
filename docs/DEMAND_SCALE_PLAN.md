# Demand and fulfilment plan: sell the size, make the shop's only job a yes

Written 2026-12-31 from the owner's description of his own past method, the brainstorm that followed
it, and `sbnem68/tires` at `80022cf`. Every claim about the product is traced to a file and line;
every claim about money is arithmetic shown in section 2, not an estimate.

**How to read this.** Section 1 is what the old method proved and what did not transfer. Section 2 is
the one calculation that eliminates most of the brainstorm. Section 3 is the pivot that makes the rest
work. Section 4 is what has to happen for every shop, and what each step costs in operator minutes.
Section 5 is the offer. Section 6 is what to build and what not to. Section 7 is the first 50 days with
kill criteria. Section 8 lists what is still the owner's decision. Section 9 exists so that a
reviewing agent stays inside the scope and does not spend credits rebuilding an understanding of the
whole project.

---

## 1. What the old method proved, and what transferred

The owner sold his own stock: 35 size-matched listings a day across 30 classified accounts, 35
Marketplace posts, 2 to 4 meetings booked into a 3 to 6 pm window, cash and carry from a storage
locker. That worked, and it is worth being precise about why, because only part of it transfers.

Four things made it work, and four still apply:

1. **Breadth of sizes.** Inventory varied, so listings covered many sizes. A driver searches a size,
   never a seller.
2. **Freshness.** The rack was listed every morning, so what was shown was true that day.
3. **A same-day window.** The driver who needs tires needs them today.
4. **The exact price.** Not "from", not "call us".

The fifth thing, the account farm, is the part that does not transfer and never was the advantage. Thirty
accounts were how breadth was achieved before size-level pages existed. It is a workaround, it is now
the fastest way to lose the channel permanently, and it is registered as refused (D-023).

The economics changed too, and this is the constraint the whole plan is built around. The owner used to
keep the full spread on a set he owned. He now keeps the shop's recorded referral fee: $35 a set and $20
a pair by default (`backend/models.py:228-229`). That is a different business. Not fewer larger sales,
but many small ones, where every operator minute spent per shop decides whether it scales at all.

---

## 2. The calculation that decides everything

| Route | What it costs | Cost per install | Verdict against a $35 fee |
|---|---|---|---|
| Paid search, per the brainstorm's own figures | $2-3 a click, 15-20 clicks an appointment, so $35-60 an appointment | At the funnel's 8-15% inquiry-to-install (`docs/INSTALL_GROWTH_PLAN.md` 3.1) that is $250-750. Even if a quarter of appointments converted, $140-240 | Out by 7 to 21 times the fee. Not a tuning problem |
| Paid classified line | A listing fee per 31 days | Must produce at least one install every two months to justify itself (D-001) | Defensible, and the only paid route the register allows |
| Organic surfaces: web, business profile, groups, QR, counter | Time, and print for the QR | Unmeasured until a source records an install | The only routes that can clear $35 |
| A size-and-city page | Build time, already spent | Zero marginal per shop | The asset everything else depends on |

The standing guardrail is under $20 a set and ideally under $15. Paid search at $140-240 an install is
not close to the line; it is a different order of magnitude. So the plain answer to whether outreach can
be bought up to meaningful revenue is no, not at this fee. Either the fee rises to where acquisition is
affordable, or acquisition has to be an asset that costs nothing per install because many shops share
it.

This plan is the second path, and it is the only one available today.

---

## 3. Sell the size, not the shop

A driver types "205/55R16 tires Hamilton". They do not type the name of a shop they have never heard
of. So the unit of demand is a size in a city, and every shop with a live price in that size belongs on
the same answer.

That is not a marketing preference, it is how the build already works. `/{city}/tires/{size}` exists
and serves the live prices for that size across shops, behind `sellable_gates`
(`backend/seo.py:335-351`, `backend/offers.py:740`), and a request then routes to one shop
(`backend/routing.py`). One page answers the search. Every shop with a fresh price in that size is in
it.

This is the whole answer to scale. One page, one hour of work, twenty shops served. Per-shop marketing
cannot work at $35, because every shop would need its own audience and its own spend. Per-size
marketing does work, because the audience is the size and the shops share it.

What a shop is buying, therefore, is not marketing. It is a slot in an answer that already exists, and
its only jobs are a fresh price and a yes.

### The number to run the business on

Not impressions, and not eyeballs. Coverage: of the sizes drivers actually asked for in a city in the
last 30 days, how many have a live price. The code already counts it. `backend/missed_demand.py`
separates sizes that were unpriced from requests that were lost, and deliberately refuses to merge them
into one figure, so that the number can be acted on rather than admired.

Coverage is also the recruiting sentence. "Eleven people in Hamilton asked for 225/65R17 this month and
no shop here has a price for it" is a sentence a shop owner answers. "We can get you more customers" is
not.

It is also the only metric this product can honestly hold, because there is no analytics and no consent
to track anyone. Reach is unmeasurable here by design. Coverage and recorded installs are measurable
today.

---

## 4. The loop that has to run for every shop

| Step | Who | What exists now | Service level | What breaks it | Operator minutes |
|---|---|---|---|---|---|
| 1. Capture four offers | Operator, on the Monday call already being made | Intake offer endpoints | Same day | "I'll send photos later" | 8-12 once |
| 2. Enter the counter price | Operator | `backend/intake.py` offer create with the publish band | Same day | A price outside the band becomes a draft and leaves the site | Included above |
| 3. Page live | System | Shop page, size page, sitemap | Immediate | No address, no capacity, no fresh price | 0 |
| 4. Weekly confirm | Shop, one tap | Confirm-all (`backend/shop_api.py:212`) and the prices-stopped-showing nudge | Within 7 days or the price stops showing (`backend/offers.py:292`) | The shop ignores it | 1 chase |
| 5. Driver request | Driver | Public intake, size and contact captured | Immediate | Driver cannot find a size | 0 |
| 6. Shop says yes or no | Shop | Self-serve reply link and the chase list | 15 minutes in hours, chased at 90 | Silence | 5-10 |
| 7. Quote and booking | Operator and system | Quotes, booking gate | Within 2 hours | Unanswered quote | 5 |
| 8. Reminder at 24 hours | System | Not built (P0 item 4) | 24 hours before | No-show, which is a lost $35 | 0 today |
| 9. Install recorded | Operator | Visit outcome, founding waiver, receipt | Within 24 hours | An unrecorded visit means no fee and no learning | 3 |
| 10. Receipt and fee | System | Weekly receipt and reconciliation | Friday | Nothing | 0 |

Now the budget that table has to live inside. The growth plan is blunt about it: at 8 to 12 minutes per
real inquiry and an 8-15% inquiry-to-install rate, a single install can absorb 1 to 2.5 hours of manual
work, which at $20 an hour is $20-50, more than the $35 fee (`docs/INSTALL_GROWTH_PLAN.md` section 2).
And one operator can carry 6 to 10 locations once the P0 items exist, and fewer before that (same
document, section 5.4).

So the table above is not a description of a scalable business. It is a map of where the minutes go.
Every row has to be either removed or turned into the shop's own single tap before the twentieth shop
signs.

### The one rule that makes capture work

The operator takes the photos and enters the four offers, during the Monday call already being made to
verify stock.

Not the shop. The reason is already written down in this repository, learned from a different
experiment: revision 2 of the loyalty plan replaced a per-customer card with a static one because
per-customer minting "asked unpaid staff to do admin while a customer waited, which is the likeliest
reason a programme like this enrols nobody" (D-010). A shop manager asked to photograph four sets, price
them and upload them will do it once, enthusiastically, and then never again. The Monday call already
happens. That call is the capture.

The listing itself is four prices, two pairs and two sets, and that number is a column rather than a
constant (`backend/models.py:226`, `offer_slot_limit`), so a shop that wants more is a paid addition
rather than a code change.

---

## 5. The offer and the price

Three decisions, and the code has already made two of them.

**Keep pay-on-install.** The fee is written only when a visit is recorded as an install, at that shop's
own recorded term (`backend/visits.py:184-211`). A shop pays nothing for a request, a quote, a booking
or a no-show. That is a stronger risk reversal than any deposit, because the shop's cost is tied to the
only event that both sides agree happened.

**Use the waiver already built instead of inventing a pilot.** A shop flagged `founding_partner` has its
first two completed fee-bearing installs waived to $0, and the install row records the waiver, so it is
auditable rather than inferred from a zero (`FOUNDING_FREE_INSTALLS = 2` at `backend/models.py:29`,
`backend/visits.py:130-149`). "Your first two installs are free" therefore needs no discount code, no
refund promise and no new billing state. The flag is off unless an operator turns it on
(`backend/models.py:232`), by design, so granting it stays a deliberate act and should be limited to the
first few shops.

**Do not add a subscription, a per-appointment fee or an ad co-op.** Each of those bills the shop before
a result or regardless of one, which is the exact objection every shop owner already has about marketing
agencies. Each adds a billing state the code cannot reconcile against an install. And an ad co-op
collects money for spend the guardrails forbid. The brainstorm's $379 a month, $29 per showed buyer and
$99 four-pack are all answers to a question this product has already answered better.

**The fee itself is still the owner's to settle.** The code and all 349 shop rows carry $35 a set and $20
a pair; `docs/INSTALL_GROWTH_PLAN.md` section 2 and `docs/GO_TO_MARKET_READINESS.md` still say $45 and
$22.50. That discrepancy is already recorded as an open owner decision. It matters most here, because
the fee is the acquisition budget: at $35 no paid channel clears its own cost, and at $45 the arithmetic
moves without changing the conclusion in section 2. Settle it before quoting a shop.

### The five sentences for a shop

Adapted from the promise in `docs/INSTALL_GROWTH_PLAN.md` section 5.1, using the code's fee rather than
the planning figure, because a promise has to match the bill:

1. We put your four best sets and pairs in front of drivers already searching for that exact size in
   Hamilton.
2. You see the request and answer with one tap: still available, a different set, or gone.
3. We quote the driver from your answer, so you never negotiate at the counter.
4. You pay $35 when a set is installed, $20 for a pair, and nothing at all if nobody shows.
5. Your price stops showing after seven days unless you confirm it again, so nothing on the site is a
   price you no longer stand behind.

No volume promise and no guarantee of leads. The pay-on-install term is the risk reversal, and it is
already true in the code.

---

## 6. Build this, not that

### Build, in this order

1. **Landing-page attribution in the channel report.** Built 2026-12-31 (AG-0346): `channels.report`
   now carries a second view counting requests and installs by the page the driver landed on, from the
   arrival address already stored, so the kill criteria in section 7 can be applied. It is what unlocks
   D-018 and D-020. What it does not do is name a route that does not exist yet: a page that ships later
   is counted as "other" until it is named there.
2. **The driver reminder at 24 hours** (P0 item 4). Built 2026-12-31 (AG-0347): `reminders.py` sends
   one email per appointment at 10:00 desk-local the day before, on Saturday for a Monday appointment and
   at 16:00 two days before for an appointment before 10:00; the two one-tap answers record the driver's
   reply and never move the appointment, and the desk reads tomorrow's list with its skips named. A
   no-show is a lost $35, and the build used to record no-shows without preventing any.
3. **The shop response clock and the 90-minute chase** (P0 item 5), extended to silence rather than only
   to a "gone". With one or two shops in a city, a silent shop kills the request outright. Built
   2026-12-31 (AG-0348): `backend/shop_clock.py` counts desk minutes only - Monday to Friday 08:00 to
   17:00, Saturday 09:00 to 13:45, Sunday closed, Eastern - so the chase mark is 90 minutes on a
   weekday and 45 on a Saturday, and the move-on mark is 3 desk hours or the Saturday close, whichever
   comes first. A shop that never answered is recorded as such before the request moves on and cannot
   be asked again for that request without a written reason; the desk says plainly when no other shop
   holds a live price; and each shop's own page counts how it answers, saying "no data" rather than 0%
   for a shop nobody has asked.
4. **The weekly size-gap prompt** built from the counted missed demand (P0 item 7), because it is both a
   retention tool and the recruiting sentence from section 3.
5. **D-019's open-city notice**, which is a promise the copy already makes and that no code sends.
6. **D-021's partner channel key**, one line in `backend/links.py`, so a partner counter can be told
   apart from a shop's own counter.

### Do not build

- Subscriptions, per-appointment billing or ad co-ops. They bill before a result and add states the code
  cannot reconcile.
- A bulk email or text to the drivers already in the database. None of the six existing requests holds
  marketing consent, and a shop's customer list is not our consent (D-008, D-012).
- Multi-account posting automation, or any posting that presents a business as a private seller. That is
  how the previous version of this business lost the channel (D-023).
- Pixels, analytics, cookies or session recording, in any environment. Reach stays unmeasurable on
  purpose. Coverage does not.
- Automated posting to Kijiji or Facebook. The growth plan already rules that out for platform-norm and
  account-risk reasons.

### The switch that has to be on first

None of this produces anything until a real shop holds a fresh price and its city is indexable with site
indexing on. Measured today: 0 real shops active, 0 live prices on any real shop, and 0 of 45 cities
indexable. So everything in section 7 is inert until the first shop is genuinely live. The first shop is
the deliverable, and the marketing comes after it.

---

## 7. The first 50 days

### Phase 1, days 1 to 14: three shops, captured by hand

- Take the three Hamilton shops already verified by phone that still hold a link; four do.
- On the Monday call, photograph four sets or pairs each, note the exact installed price and the size,
  and enter all of it directly.
- Confirm the page shows a real price, and confirm the one-tap confirm works from the shop's own phone
  rather than from the operator's.
- Target: 12 offers across three shops, at least 8 distinct sizes, each at the shop's exact counter
  price.
- Kill criterion: fewer than 8 offers live at day 14 means the problem is capture, and no marketing
  should start until it is fixed.

### Phase 2, days 10 to 30: coverage before distribution

- Run the missed-demand reading for Hamilton, and list the top ten sizes that were asked for with no
  live price.
- Ask each of the three shops for the two or three of those sizes it can actually supply. This is the
  size-gap conversation, and it is the one a shop answers because it names a count.
- Target: six of the top ten asked sizes covered.
- Kill criterion: if coverage stalls because these shops cannot supply the sizes drivers ask for, then
  the marketplace is in the wrong city or the wrong shops, and that is worth knowing before spending a
  month on distribution.

### Phase 3, days 20 to 45: organic surfaces, one at a time, each with its own source

In this order, and no faster:

1. The tracked web link.
2. The Google Business Profile.
3. One compliant classified ad per service per market.
4. The Facebook page, and the groups that actually allow business posts.
5. The printed QR at the counters already being visited.

Each carries its own source, because the only measurement this product has is the lead's own
attribution: `backend/links.py` composes the tracked link and the QR from the same values, across exactly
five channels (`backend/links.py:12-19`).

The rule: one source has to produce an install before the next one is added, and a channel that produces
nothing in 31 days, twice running, is killed rather than renewed (D-001).

Target: one install with a source attached. The count today is zero requests carrying any source at all,
so the first sourced install is a real milestone rather than a rounding error.

### Phase 4, from day 30: the two loops that need no shop discipline

- D-019, the open-city notice, sent when a city with registrations opens. It costs nothing, the consent
  is in the driver's own words, and the promise is already published.
- D-016, pass-on after an install, which reaches a driver at the moment they are most pleased and needs
  no staff member to act.

### What the numbers will look like, honestly

At 1 to 4 installs a shop a month and $35 a set, three shops is $105 to $420 a month. That is a pilot,
not a business. Meaningful revenue at this fee requires either many more shops at near-zero operator
cost each, or a higher fee.

The plan above exists to test which of those is achievable before committing to either. The two numbers
that decide it are coverage (section 3) and operator minutes per shop per week (section 4).

If both improve, the path to twenty shops in one city is mechanical: the same capture on the same Monday
call, the same confirm nudge, the same size pages, with the coverage metric naming which shop to sign
next because it names the size nobody has. If neither improves, the honest conclusion is that this is a
five-shop business at this fee, and the fee is the thing to change.

---

## 8. Still the owner's to decide

1. The fee: $35 and $20 in the code and in every shop row, $45 and $22.50 in the planning documents. One
   number, because it sets the acquisition budget.
2. Whether the first three pilot shops are flagged `founding_partner` and receive the two free installs.
   The flag is off by default and granting it is deliberate.
3. Whether Hamilton's first city is marked indexable once a real price exists, since 0 of 45 are today.
4. The two questions already open from AG-0342: two installs recorded at demo shops flagged as real, and
   which fee the planning documents should carry.

---

## 9. If this is handed to another agent

Read this document, `docs/DEMAND_LOG.md` and `WORKSPACE_STATE.md`, plus the specific files named in the
section being acted on. That is the reading list, and it is sufficient.

- **Do not reconstruct the project in order to understand it.** Do not re-read `ROADMAP.md`,
  `AGENT_PROGRESS.md` or the archived log parts "for context". Everything needed to act is named here or
  in the register, and a rebuild of understanding is the most expensive way to learn nothing new.
- **Do not re-derive the economics.** Section 2 is the argument. Verify only a number about to be acted
  on, with a single read, and cite the line.
- **Do not re-propose anything in section 6's do-not-build list**, or any method the register marks
  `refused`. The register records why each was refused, and a proposal that ignores it has to bring new
  evidence rather than a new opinion.
- **Do not add channels outside the register.** If a method is genuinely missing, add a row with its cost
  model, its gate and its proof, and say what it displaces.
- **Do not measure more than the question needs.** One aggregate query for the specific gate being
  checked, never a survey of the database, and no contact detail in any query or note.
- **If a claim here is wrong, correct this document and name the line that disproves it.** Do not work
  around it quietly.
- **Stay inside the claimed scope** in `AGENT_LOG.md`, and push one slice with its log entry.
