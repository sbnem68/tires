# The demand and marketing register

**What this file is for.** One place where every demand and lead-generation method this project has
considered is written down: what it is, who owns it, what it costs, what would prove it worked, and
whether it is running, planned, refused or waiting on a decision. Demand work is logged here rather than
remembered, for the same reason every other slice is logged in `AGENT_LOG.md`: so no agent re-argues a
settled question and no method is quietly promoted as if it had been proven.

**How to use it.**

- Read this before proposing or starting any demand, marketing, outreach or acquisition work.
- Add a row when a method is first proposed, and update its status in place; the register is a living
  table, unlike `AGENT_LOG.md`, which is append-only.
- A method marked `refused` says why. Do not re-propose it without new evidence and a named decision.
- **Nothing in this file is a result.** Every status below is `planned`, `waiting` or `refused`. No
  campaign has been executed from this register, and a method only moves to `live` when there is a
  recorded install or enrolment behind it, with the date and the count.

**Guardrails that bind every row here** (`docs/INSTALL_GROWTH_PLAN.md` section 2,
`docs/SHOP_VALUE_MAP.md` section 5, `AGENTS.md` Non-negotiables):

- Cash cost per install under **$20**, ideally under **$15**. The fee is the shop's own recorded term
  (model defaults: $35 per set, $20 per pair).
- **No paid ads** in a location until organic has produced at least one install there.
- **No analytics, tracking, cookies or session recording, ever.** Measurement comes from attribution
  fields already stored on a lead, and from recorded installs — not from pixels.
- **No marketing email without express opt-in.** Transactional consent never authorises marketing, and a
  third party's customer list is not our consent. See `backend/audience.py` guarantee 1.
- No number, testimonial or statistic in any creative that the code or the seed cannot support.

**Status legend**

| Status | Means |
|---|---|
| `live` | Running, with a recorded result (date and count named) |
| `planned` | Specified and buildable; not started |
| `building` | In progress in a named slice |
| `waiting` | Blocked on a decision, a credential or an outside party |
| `refused` | Considered and rejected, with the reason recorded |

**The gate column says what has to be true before a method can start at all.** It exists because a flat
list of `planned` rows reads as though every method were equally available, and they are not: four need
nothing but time, one needs a signed shop, and several need a shop that is already live and has fresh
coverage in a driver's size. **Sequencing follows from it.** Once a shop is live, D-010 and D-013 are the
cheapest methods in this register — no media, and an audience already standing in the building — so they
run before a paid Kijiji listing (D-001), not after it.

**The gates as measured on 2026-12-31 (AG-0342), read-only from the hosted database.** No real shop is
active: 339 are `onboarding`, four of those hold a link and none has posted a price, six are `inactive`,
and the four `active` shops are demo. All 36 live prices and all three recorded installs belong to demo
shops. Six requests exist and none carries a source or a campaign. So today every gate that names a live
shop or a recorded install is closed, and the rows gated on "Nothing" (D-002 to D-004) still fall under
`docs/INSTALL_GROWTH_PLAN.md` section 3.3, which forbids marketing a city that has no live shop. The first
real shop with one fresh price opens most of this register at once; nothing else in it does. **Re-measured 2026-12-31 09:25 UTC (AG-0344), read-only, and every count agrees:** 0 real shops `active`
against 339 real `onboarding`, 0 active offers on a real shop against 36 on the four demo shops, 0 installs
at a real shop, 0 of 45 cities indexable, 6 requests of which every one carries a size and a contact and
**none holds marketing consent**, 0 interest registrations and 0 lost. The last three counts are what the
new rows D-019 and D-021 rest on. This
paragraph is a reading, not a rule: measure again before relying on it.

---

## The register

| ID | Method | Channel | Owner | Cost model | Status | Gate | Proves itself by |
|---|---|---|---|---|---|---|---|
| D-001 | Kijiji classified line, one per service per market, renewed every 31 days | Kijiji | Agent drafts, owner approves | Paid listing; must produce an install every two months | `planned` | A live shop in that market, plus spend approval | Installs with `source=kijiji` |
| D-002 | Facebook Page and local group posts, physical tire/rim item listings | Facebook | Owner | Organic time only | `planned` | Nothing | Installs with `source=facebook` |
| D-003 | Google Business Profile | Google | Owner | Free | `planned` | Nothing | Installs with `source=google` |
| D-004 | Tracked link on the website and in email we control | Web | Agent | Free | `planned` | Nothing | Installs with `source=web` |
| D-005 | Printed counter handout and QR card carrying a tracked link | QR | Agent drafts, owner approves | Print only | `planned` | A print budget | Installs with `source=qr` |
| D-006 | Facebook Marketplace as a *service* listing | Facebook | — | — | `refused` | — | — |
| D-007 | Any paid social spend in a location with no organic install yet | Facebook | — | — | `refused` | — | — |
| D-008 | Email to a shop's customer list that the shop hands over | Email | — | — | `refused` | — | — |
| D-009 | Analytics, pixels, cookies or session recording as a measurement route | — | — | — | `refused` | — | — |
| D-010 | **Counter enrolment:** the shop hands a static loyalty card at the moment of sale, and the client enrols on their own phone | Counter | Agent builds, shop runs | The card; no media, no counter admin | `planned` | A live shop willing to hand a card | **Installs attributable to an enrolled member**, not enrolments — an enrolment of an existing customer is worth $0 until that member returns or refers |
| D-011 | **Member-to-friend referral:** a member's rotating code brings a new driver | Referral | Agent builds, member shares | The friend's discount, funded from our fee on that install, capped at 40% of the fee actually recorded | `planned` | A live shop, plus the programme built (L1–L5) | Installs with `attr_source=loyalty` plus a referring member, counted against fee given up |
| D-012 | **Shop-sent customer invitation:** the shop invites its own list in its own voice, using our card and copy | Email / counter | Shop sends, we supply the kit | Zero media | `waiting` on D2 (CASL) | Counsel sign-off on D2 | Enrolments arriving with the shop's campaign tag |
| D-013 | **Counter-staff incentive:** the shop pays, or we fund from the fee, a small spiff to the person who actually hands the card | Counter | Shop decides | Small per-enrolment amount, shop's call | `planned` | A live shop that agrees to it | Enrolments per person per week, against the same shop with no spiff |
| D-014 | **Post-install review capture:** ask a driver for a review at the moment the install is recorded, before they leave | Web / SMS-free | Agent builds | Zero media | `planned` | A completed install | Reviews produced per 100 recorded installs |
| D-015 | **Seasonal changeover reminder:** tell opted-in members when their size is in stock ahead of the spring and winter changeover | Email | Agent builds | Zero media | `planned` | Opted-in members exist (so D-010 live), plus a season boundary | Installs from members who received a reminder, against members who did not |
| D-016 | **Pass-on after an install:** any driver who transacted — not only one a shop carded — can hand the shop they bought from to someone else, from the confirmation screen | Web | Agent builds | The friend's discount, same cap and funding as D-011 | `planned` | A recorded install | Installs with `attr_source=loyalty` where the referring member came from an install rather than a card |
| D-017 | **Exact-match tire-size domains**, one per size per city, e.g. `2055516usedtires.com` | Search | — | Registration plus content per domain | `refused` | — | — |
| D-018 | **Size-by-city pages on the domain already owned**, at `/hamilton/tires/205-55r16`, capturing the same size-and-place searches without buying a domain. The page is built and switched off | Search | Built; agent adds the count | Zero media; build time only | `waiting` | A live shop with fresh coverage in that size, that city marked indexable, and site indexing on | Installs and requests carrying the size page as their arrival, which the channel report cannot yet count |
| D-019 | **Open-city notice:** the driver who asked to be told when tire match opens in their city is told, once, when it does | Email | Agent builds, owner approves the send | Zero media; one email per registration, and the confirmation copy already makes exactly this promise | `planned` | An interest registration exists (**0 today**, measured 2026-12-31) and the city it names opens with a real shop | Installs from drivers who were told, against registrations told |
| D-020 | **Vehicle-first pages:** a page keyed to the vehicle a driver searches with, resolving to the size it fits and then to that size's page | Search | Agent builds | Zero media; build time plus a fitment answer we are allowed to publish | `waiting` on a sourced fitment answer | A publishable fitment for that vehicle, and a live shop with a fresh price in the size it resolves to | Requests whose arrival is that page, counted in the channel report's arrival view; a new route is named there when it ships, and until then it counts as "other" rather than being guessed at |
| D-021 | **Adjacent-counter cards:** a card with a partner-tagged tracked link, at a business that sees worn tires but does not sell tires — independent garage, oil-change, car wash, detailer | Counter | Agent drafts, owner approves | Print only; no media and no payment to the partner by default | `planned` | A partner willing to hold cards, and a live shop able to serve the request | Installs carrying the partner source, against cards placed |
| D-022 | **Paid search:** search or social ads bought against size-and-city queries, as the dynamic-keyword blueprint proposed | Search | — | Paid media; refused on arithmetic, not on budget | `refused` | — | — |
| D-023 | **Classified account farm:** the same set posted as many size-matched listings across many accounts, which is how the previous business did it | Kijiji, Facebook | — | Free to post, and forfeits the channel when caught | `refused` | — | — |

---

## The entries

### D-001 — Kijiji classified line

- **What it is:** one paid classified listing per service per Kijiji market, renewed every 31 days,
  landing on the city page with `source=kijiji` and a month-stamped campaign
  (`backend/links.py`, `tracked_link`).
- **Cost model:** the listing fee, with a rule that it must produce at least one install every two
  months to justify itself (`docs/INSTALL_GROWTH_PLAN.md` section 2).
- **Status:** `planned`. Not purchased, not posted.
- **Why it is in the register:** it is the only paid channel the unit economics currently permit, and it
  is the first one to judge once a shop is live.

### D-002 — Facebook Page and local group posts

- **What it is:** a Page, posts in local groups, and physical tire/rim item listings. Deliberately *not*
  a service listing on Marketplace.
- **Status:** `planned`. Owner-led.
- **Refused relative:** D-006.

### D-003 — Google Business Profile

- **What it is:** the free business profile, pointing at the city page with `source=google`.
- **Status:** `planned`, owner-led.

### D-004 — Tracked web link

- **What it is:** the tracked link on a site or in mail we already control, `source=web`.
- **Status:** `planned`. The mechanism exists (`backend/links.py`); nothing is published.

### D-005 — Printed counter handout and QR card

- **What it is:** the printable handout in `docs/ROUTE_PAST_80.md` item F-a, carrying a tracked link
  and a QR (`links.py` composes both from the same values).
- **Status:** `planned`; drafts belong in `docs/marketing/` once written.
- **Relationship to this programme:** D-010 is the loyalty version of the same counter moment. They
  should share a design so a shop is not handed two competing cards.

### D-006 — Facebook Marketplace as a service listing

- **Refused.** Meta's commerce policy prohibits promoting services on Marketplace, and its services
  policy names automotive services explicitly (`docs/INSTALL_GROWTH_PLAN.md`). The Facebook route is a
  Page, local groups, physical item listings and Ads Manager — never a "tire installation" post.

### D-007 — Paid social spend in a location with no organic install

- **Refused**, as a standing rule rather than a one-off judgement: no Facebook Ads spend until organic
  has produced at least one install in that location. At a $35–$45 fee, an ad budget that costs more
  than the fee to produce one install loses money at the platform level even when the shop is delighted.

### D-008 — Emailing a shop's customer list that the shop hands over

- **Refused.** Under CASL the consent that matters is the recipient's, given to the sender; a shop's
  list is the shop's business relationship, not our consent to mail those people. It would also make us
  the sender of unsolicited commercial mail from the domain the whole business sends from, which risks
  deliverability on every other message including the transactional ones a booking depends on.
- **The permitted alternative** is D-012: the shop sends in its own voice, we supply the card and the
  copy, and consent is captured from the client at the tap. Recorded as decision D2 in
  `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` section 6.

### D-009 — Tracking, pixels, cookies or session recording

- **Refused** at the level of the repository's non-negotiables, not case by case. Measurement comes from
  the attribution already stored on a lead and from recorded installs. Any proposal that needs a pixel to
  prove itself has to prove itself another way.

### D-010 — Counter enrolment

- **What it is:** the shop hands a **static** loyalty card at the moment of sale; the card carries a
  shop-scoped enrolment link and a QR. The client taps and enrols on their own phone, becoming a member
  with a permanent wallet link. Nothing is created at the counter and the shop does no screen work —
  corrected in revision 2 of the plan, because per-customer minting asked unpaid staff to do admin while
  a customer waited, which is the likeliest reason a programme like this enrols nobody.
- **Why it is a demand method and not just a feature:** it is the only route in this register that
  reaches a person who has already bought tires, at the moment they are standing in a tire shop, without
  paying for the introduction.
- **Cost model:** the printed card. No media spend, no operator minutes per enrolment.
- **Proves itself by:** **installs attributable to an enrolled member** — not enrolments. An enrolment of
  an existing customer is worth $0 on its own, so counting enrolments would let this row look healthy
  while producing nothing. The honest count is members who returned or referred, against cards handed.
- **Status:** `planned`. Nothing built, nothing printed.

### D-011 — Member-to-friend referral

- **What it is:** each member's rotating code resolves to that shop's live fresh offer, so a friend who
  taps it lands on the referring shop with a price the shop is currently standing behind. Attribution
  ends at a recorded install, never at a click.
- **Cost model:** the friend's discount, funded from our fee on that same install by reducing the fee by
  the discount, capped at 40% of the fee **actually recorded** on the install. On a default $35 set that
  is at most $14, leaving at least $21; on a $20 pair at most $8. It is therefore 40% of the revenue
  dollar, just under the $15 ideal in `INSTALL_GROWTH_PLAN.md` section 2 — **not** a cost that "approaches
  zero", which an earlier version of this row claimed and was wrong.
- **Two corrections worth keeping:** the reward is sized from `Install.referral_fee_cents`, never the
  shop's list rate, because a founding-partner free install records a $0 fee and the list rate would pay
  40% of $35 on revenue of nothing. And the member's own return is billed at $0 (decision D1), so there is
  no revenue on that visit to fund a member bounty from — which is why the member is rewarded in
  recognition and in whatever a shop chooses to fund itself, and why there is no cash-equivalent credit
  anywhere in this programme. See the plan's sections 3.6 and 6.
- **Proves itself by:** installs carrying `attr_source=loyalty` and a referring member, counted against
  fee given up.
- **Status:** `planned`. The attribution half (L4) can be built with no money; the money path (L5) waits
  on the decoupling in `backend/leads.py` described in the plan's section 3.5.

### D-012 — Shop-sent customer invitation

- **What it is:** the shop invites its own customers in its own voice — its email system, its counter
  conversation, its social page — using a card, a QR and one paragraph of copy we supply. Consent is
  captured from the client at the tap, with explicit text and a timestamp.
- **Why this shape:** it delivers the onboarding benefit Sam described ("we can reach your current
  clients with rewards") without us becoming the sender of mail those people never asked us for. See
  D-008 for what was refused and why.
- **Cost model:** zero media. Our cost is the kit and the page.
- **Proves itself by:** enrolments whose arrival carries the shop's campaign tag.
- **Status:** `waiting` on decision D2 (CASL) and counsel sign-off, which is already an open item at
  `docs/ROUTE_PAST_80.md` G3. No shop-facing copy may promise this until D2 is answered — the promise
  rule in `docs/SHOP_VALUE_MAP.md` section 5 applies.

### D-013 — Counter-staff incentive

- **What it is:** a small payment to the person at the counter who actually hands the card. It exists
  because that person decides whether D-010 works at all, and in the current design they are unpaid for it
  and unmeasured.
- **Why it is in the register:** the demand review's sharpest objection to the programme was not the
  customer's behaviour but the staff member's — "you want my guy doing your admin while a customer
  waits". Removing the admin answers half of it; a spiff answers the other half, and it is the shop's
  call because it is the shop's staff and the shop's margin.
- **Cost model:** a small amount per enrolment, set by the shop. We do not pay it by default.
- **Proves itself by:** enrolments per person per week against the same shop with no spiff in place.
- **Status:** `planned`. Not offered to anyone.

### D-014 — Post-install review capture

- **What it is:** ask the driver for a review at the moment the install is recorded, while they are still
  on site and pleased.
- **Why it is in the register:** the register had no social-proof method at all, and every other channel
  here is weakened by a shop having no reviews to show a stranger. This is the cheapest source of it and
  it attaches to a record we already have.
- **Cost model:** zero media.
- **Proves itself by:** reviews produced per 100 recorded installs.
- **Status:** `planned`. Needs the install to exist first.

### D-015 — Seasonal changeover reminder

- **What it is:** tell opted-in members when their size is in stock ahead of the spring and winter
  changeover — the two moments in this market when tire demand genuinely spikes.
- **Why it is in the register:** it is the only legally mailable audience this project can ever have, and
  it is also the answer to the programme's weakest assumption. A loyalty design that depends on a customer
  remembering to share months later has no trigger; a seasonal reminder is a trigger, and it is a real
  reason for the member to open the wallet at all.
- **Cost model:** zero media, and no consent cost because the opt-in is captured from the person giving it.
- **Proves itself by:** installs from members who received a reminder, against members who did not.
- **Status:** `planned`, and gated behind D-010 being live, because there is no audience until there are
  members.

### D-016 — Pass-on after an install

- **What it is:** every driver who transacted has one named action on their confirmation — send a friend
  the shop they bought from, at the price they paid there. It reaches the customer at the moment they are
  most pleased and most identifiable, and the tie is the contact already on the lead. Sam's shape,
  2026-12-31; designed in `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` sections 3.10 (the route) and 3.11
  (how the tie resolves — by query against the contact already stored, sharing one normaliser with
  erasure, so no shop owner and no new identifier is involved).
- **Why it matters more than the counter card:** it needs no shop to change how its staff behave. Every
  other route in this register that reaches an existing customer depends on a shop or its staff doing
  something; this one depends on software we control, which is the difference between an adoption risk and
  a build.
- **Wording:** "send a friend $14 off", or "pass on your price" where the figure cannot be shown honestly.
  Never "generate loyalty", never "refer" — the feature's name decides whether anyone touches it.
- **Cost model:** same as D-011 — the friend's discount funded from our fee on that install, capped at 40%
  of the fee actually recorded. No media.
- **Proves itself by:** installs carrying `attr_source=loyalty` where the referring member was minted by an
  install rather than a handed card, so the two loops are separable in the data.
- **Status:** `planned`. Designed, not built. Its honest limit is that a request is not a purchase: the
  pass-on is offered only after a recorded install, because telling a friend "the shop you bought from"
  when nothing was bought would be an invented fact.

### D-017 — Exact-match tire-size domains

- **What was proposed:** buying size-and-city domains — `2055516usedtires.com`, `2255516usedtires.ca`,
  and so on per market — on the reasoning that someone searching that size would find the site.
- **Refused, and the evidence is not close.** A keyword in a domain is at most a weak relevance hint; what
  ranks a page is the content and its links. A study that registered thousands of new keyword domains and
  checked them 16 to 29 months later found **4.7% of new exact-match domains ranked in the top ten for
  anything, against 5.7% of other new domains** — no advantage at all, and only 2.5% ranked for their own
  keyword. Its author's conclusion is that the bottleneck is building an actual website, not the name
  ([Ovisy study](https://ovisy.hr/blog/do-exact-match-domains-still-work)). Google's own guidance is that
  keywords in a domain "alone have hardly any effect" on ranking.
- **The risk is not just wasted money.** Registering many near-identical sites to capture one query is
  described in Google's spam policies as doorway abuse, which is a penalty risk against the domain the
  whole business runs on. Buying hundreds of size-city domains to point at thin pages is the textbook
  shape of that.
- **The cheaper answer that does the same job:** put the size in the **URL path** on the domain already
  owned — `/hamilton/tires/205-55r16`, which the site already serves (D-018) — which costs nothing, needs no new site, and keeps every link,
  every page and every signal on one property. That is a content and SEO slice, not a purchase.
- **What would reopen it:** evidence that a specific size-city page on the existing domain ranks on page
  two for a query with real volume. Then a single domain might be worth buying for that one term, and it
  would be a decision with data behind it rather than a portfolio bought on hope.
- **Status:** `refused`. Not registered, no money spent.

### D-018 — Size-by-city pages on the existing domain

- **What it is:** a landing page per tire size per city on the domain already owned —
  `/hamilton/tires/205-55r16`, city first, which is the shape the code serves — showing the prices on offer
  in that size this week, with no shop named until a visit is booked. It captures exactly the search D-017
  was trying to buy, and it captures it where the inventory and the freshness clock already live.
- **Why it beats the domain portfolio:** it costs nothing per page, it keeps every link and signal on one
  property instead of splitting them across hundreds of thin sites, and it cannot be read as doorway abuse
  because each page is a real answer to a real question with live stock behind it. The measurement that
  refused D-017 also showed that putting the keyword in the URL path costs nothing.
- **The one rule it must obey:** a page may only show a shop for a size it actually has a sellable offer in,
  through the same gate the public site uses (`offers.sellable_gates`). A size page that lists shops which
  cannot serve that size is worse than no page, because it burns the only thing this channel trades on.
- **Cost model:** zero media. Build and content time only.
- **Proves itself by:** installs and requests whose arrival is that page, counted against pages published.
- **Status:** `waiting`, corrected from `planned` on 2026-12-31 (AG-0342), because the page is built and
  switched off rather than unbuilt. **What exists:** the route (`frontend/src/App.js:103`,
  `frontend/src/pages/CityPage.jsx:15-19`), the slug in both directions (`backend/seo.py:38-56`), its own
  title, description and canonical address with no shop named (`seo.py:335-351`), and a sitemap entry for
  each size on a city's sellable offers in an indexable live city (`seo.py:148`), read through
  `city_offers_query` and so through `sellable_gates` (`backend/offers.py:740`) — the one rule above is
  already obeyed. **What it waits on,** measured the same day: no real shop has a price, no city is marked
  indexable (0 of 45), and the live site reports site indexing off. **The proof this row names now exists:**
  as of 2026-12-31 (AG-0346) `channels.report` carries a second view that counts requests and installs by the
  page the driver landed on, read from the `landing_url` already stored and naming a size page as its city
  and size (`backend/channels.py:21-58`, `backend/channels.py:100-131`). A request with no recorded arrival
  is counted as "not recorded" rather than dropped, and no new collection, cookie or pixel was added. What
  the row still waits on is a real shop holding a price and an indexable city, not the measurement.

### D-019 — Open-city notice

- **What it is:** the interest registration already collects an email or a phone and a city, and its confirmation
  already tells the driver "We will let you know when tire match opens in {city}. That is the only thing we will send
  you" (`backend/interest.py:148-157`). This row is the message that keeps that sentence: one notice per
  registration, sent when that city has a shop with a live price.
- **Why it is in the register:** it is the only demand in the project a driver asked for in writing. It costs nothing
  and needs no audience to be bought — and the promise it keeps is already published, so what exists today is a
  promise with no sender. `InterestRegistration` is read only to list it (`admin_api.py:1034`), count it
  (`shop_apply.py:179`), weigh a city with it (`prospects.py:256`) and erase it (`privacy.py:74`), and by nothing
  that sends.
- **What the permission actually is:** the copy authorises one message about the city opening and nothing else. It
  is not marketing consent, which is a separate field with its own text (`Lead.marketing_opt_in`,
  `notifications.MARKETING_CONSENT_TEXT`), and none of the six existing requests holds it. So the notice may say the
  city is open, and may carry a price only while `offers.is_fresh` makes that price true; anything beyond that would
  spend consent the driver did not give.
- **Cost model:** zero media, one email per registration, and it is transactional in the driver's own terms, so no
  CASL opt-in is being assumed.
- **Proves itself by:** installs from drivers who were told, against registrations told. A notice that produces no
  install still proves the promise was kept, and that is worth counting separately rather than folding in.
- **Status:** `planned`, gated twice. There are **0 interest registrations** today, measured read-only on the hosted
  database, so there is nobody to tell yet; and no real shop holds a price, so no city can open. It is not `waiting`,
  because the build is small and the promise is already live.

### D-020 — Vehicle-first pages

- **What it is:** a driver searching knows the car, not the size. A page keyed to the vehicle — make and model,
  resolving to the size it fits and then to that size's page — answers the question actually asked, on the domain
  already owned, next to the inventory that answers it.
- **Why it is not D-018:** D-018 serves `/{city}/tires/{size}` (`frontend/src/App.js:103`, `backend/seo.py:335-351`)
  and captures the driver who already knows their size. This row captures the driver who does not, and it is the only
  search entry here keyed to something a driver can look up rather than something they must already know. The help
  that exists in the funnel, `frontend/src/components/site/TireSizeLookup.jsx`, is a third-party iframe shown after
  arrival: it cannot be indexed, and it does nothing for a search that starts with a vehicle.
- **Why it is `waiting` and not `planned`:** naming a size for a vehicle is a claim about that vehicle, and this
  repository does not publish a claim it cannot source. No fitment table exists in the tree and a licensed dataset is
  a purchase, so the gate is a fitment answer we are allowed to publish — and the cheapest probe is one page for one
  vehicle whose size the manufacturer itself publishes, before any data is bought.
- **Cost model:** zero media, build time plus that sourced answer. No domains are bought; D-017 already settled that
  the name is not the asset.
- **Proves itself by:** requests whose arrival is that page. That count does not exist yet — `channels.report` groups
  by source, campaign and origin only (`backend/channels.py:28`), the same gap D-018 records, so one report change
  unlocks both rows.
- **Status:** `waiting` on a sourced fitment answer, and on a live shop with a fresh price in the size it resolves to.

### D-021 — Adjacent-counter cards

- **What it is:** a printed card carrying a tracked link, placed at a business that sees worn tires but does not sell
  tires: an independent garage, an oil-change bay, a car wash, a detailer. The driver is told their tires are done by
  someone with no set to sell them, which is the one moment that conversation is honest and the one moment a
  marketplace is welcome in it.
- **The inclusion rule, which is the whole idea:** if the business sells tires it is a competitor, not a partner. So
  used-car dealers are out, because they buy sets rather than refer them, and collision shops are out, because the
  insurer decides. What is left is a counter that has to say no to a customer it likes.
- **Why it is not D-005:** D-005 is a handout at a tire shop's own counter, where the shop already has the driver and
  the sale. This reaches a counter that has neither, and it is the only route here that arrives through a business
  with nothing to gain from the referral.
- **The lesson it must carry from D-013:** an unpaid person has no reason to hand anything. D-013 exists because the
  person at a counter decides whether the programme works and is unpaid for it; here there is even less supervision,
  so the first test measures whether an unpaid partner hands a card at all, before anything is printed at volume.
- **Cost model:** print only, and no payment to the partner by default. Paying a third party per install adds a cost
  against the $20 ceiling and a party to police before the free version has been measured once; that is a later
  decision with data behind it, not a starting assumption.
- **What it needs that does not exist:** the channel. `backend/links.py:12-19` holds five keys — kijiji, facebook,
  google, web, qr — and a partner counter tracked as `qr` cannot be told apart from a shop's own counter, so this row
  needs its own key and its own source on the lead. That is one line and one label, and it is the difference between
  this row proving itself and looking like it did.
- **Proves itself by:** installs carrying the partner source, against cards placed.
- **Status:** `planned`, gated on a partner willing to hold cards and a live shop able to serve the request.

### D-022 — Paid search

- **What it was:** buying clicks on size-and-city queries, as the brainstorm's dynamic-keyword blueprint proposed, with
  the ads pointed at the size pages that already exist.
- **Refused on arithmetic before it was refused on policy.** At the brainstorm's own figures, $2-3 a click and 15-20
  clicks per appointment, one appointment costs $35-60. The funnel in `docs/INSTALL_GROWTH_PLAN.md` section 3.1 turns
  8-15% of inquiries into installs, so an install costs $250-750; even if a quarter of appointments installed it would be
  $140-240. The fee is $35 a set (`backend/models.py:228-229`) against a standing ceiling of $20 a set, ideally $15. That
  is 7 to 21 times the fee. It is not a budget question and not a targeting question; no setting closes a gap that size.
- **It is also gated regardless.** D-007 forbids paid ads in a location until organic has produced an install there, so
  even a channel that pencilled out could not run first in a new city.
- **What would reopen it:** a recorded cost per install under $20 from an organic channel, which would make the paid
  version worth comparing, or a fee high enough per set to fund $150 or more of acquisition. The second is a pricing
  decision by the owner rather than a campaign setting, and it is listed as an open decision in
  `docs/DEMAND_SCALE_PLAN.md` section 8.
- **Status:** `refused`. No spend, no account, no campaign.

### D-023 — Classified account farm

- **What it was:** the method that built the previous business. Thirty classified accounts carrying 35 size-matched
  listings a day, plus 35 Marketplace posts, refreshed daily, meetings booked the same afternoon.
- **Why it is refused now, on grounds other than taste:** Kijiji's rules prohibit duplicate ads and prohibit a business
  posting as a private seller; Meta requires a business presence and prohibits the multi-account workaround. The
  consequence is not a warning, it is the loss of the channel and the accounts, which is precisely how the previous
  business lost its distribution. A method whose failure mode is losing the channel cannot be the foundation of a
  marketplace that is trying to hold shops' inventory.
- **What actually made it work, and is kept:** breadth of sizes, freshness, a same-day window and an exact price. None
  of those need an account farm. Breadth on a property we own is D-018 and D-020, and the freshness clock is already
  built into the offers (`backend/offers.py:292`). The compliant single-ad version is D-001.
- **Status:** `refused`. No account created, nothing posted.

---

## Change log

| Date | Change | By |
|---|---|---|
| 2026-12-31 | Register created. D-001 to D-009 recorded from `docs/INSTALL_GROWTH_PLAN.md`, `docs/ROUTE_PAST_80.md` and `backend/links.py`; D-010 to D-012 added with the loyalty and referral programme plan. No method has been executed | AG-0335 |
| 2026-12-31 | **Gate column added** to the whole register, with a note that sequencing follows from it — once a shop is live, D-010 and D-013 run before paid D-001. D-010's proof corrected from enrolments to installs attributable to members, and its card corrected to static. D-011's cost model corrected: it is 40% of the revenue dollar, not a cost approaching zero, and it is sized from the recorded fee rather than the list rate. D-013 (counter-staff incentive), D-014 (post-install review capture) and D-015 (seasonal changeover reminder) added. Still no result recorded anywhere in this file | AG-0336 |
| 2026-12-31 | **D-016 added** (pass-on after an install, Sam's shape): the only route here that needs no shop or staff to act, so it does not carry the adoption risk every other existing-customer route does. **D-017 refused** (exact-match size domains) on measured evidence rather than preference: new keyword domains ranked in the top ten 4.7% of the time against 5.7% for other new domains, so the name buys nothing, and a portfolio of near-identical sites is the shape Google's spam policies call doorway abuse. **D-018 added** as the cheaper answer that captures the same searches — size-by-city pages in the URL path on the domain already owned. No money spent, no domain registered | AG-0337 |
| 2026-12-31 | **D-016's tie is now specified as cross-reference:** a contact resolves by query to the most recent install and therefore to the shop a driver last bought from, using the same normaliser erasure uses, with the match basis stored and a shared-inbox tie taking the most recent record only. The shop-owner conversation is no longer an L0 prerequisite, because the duration is reported rather than predicted. No method executed, no money spent | AG-0338 |
| 2026-12-31 | **D-018 corrected from `planned` to `waiting`:** the size-by-city page, its metadata and its sitemap entry already exist at `/{city}/tires/{size}` behind `sellable_gates`, so the row described as unbuilt something that is built and switched off; it lacks a real shop, an indexable city and a report that counts requests by arrival page. **The gates were measured** against the hosted database, read-only: no real shop is active and every live price and install belongs to a demo shop, so no method gated on a live shop or an install can start yet. No method executed, no money spent | AG-0342 |
| 2026-12-31 | **D-019, D-020 and D-021 added** after the gates were re-measured read-only: an open-city notice that keeps a promise the confirmation copy already makes and nothing sends; vehicle-first pages, held `waiting` on a sourced fitment answer because naming a size for a vehicle is a claim; and adjacent-counter cards at businesses that see worn tires and do not sell them, which need their own channel key because `qr` cannot tell a partner counter from a shop's own. No method executed, no money spent | AG-0344 |
| 2026-12-31 | **D-022 and D-023 refused, and `docs/DEMAND_SCALE_PLAN.md` written** to answer how demand is created for shops' inventory and how a shop actually delivers on it. Paid search is refused on the brainstorm's own numbers: $35-60 an appointment against an 8-15% inquiry-to-install rate is $140-750 an install, against a $35 fee and a $20 ceiling, so it is 7 to 21 times the fee rather than a tuning problem; it is gated by D-007 anyway. The account farm is refused because its failure mode is losing the channel, and the breadth it bought is now bought by size-and-city pages. The plan keeps pay-on-install and the built founding-partner waiver of two free installs as the entire risk reversal, and adds no subscription, deposit or ad co-op. No method executed, no money spent | AG-0345 |
| 2026-12-31 | **The arrival-page count exists, and the reports stop counting installs at a demo shop.** `channels.report` gains a second view over the same window, city filter and demo rule, grouping requests and installs by the page the driver landed on, from the `landing_url` already stored, with size pages named as city and size and one rolled-up line for all of them; a request with no recorded arrival counts as "not recorded" and is never dropped. The channel report and the fees-owed total now leave out any install at a demo shop whatever the install's own flag says, and say how many were left out, without editing the two stored rows. D-018's proof is now built and D-020's gate row says how a new route is counted. No method executed, no money spent | AG-0346 |
