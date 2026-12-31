# The shop value map

Read this before any change a shop will see, pay, or be asked to trust. It is the one place that
states what this product sells a shop, where that value is created in the code, where it leaks, and
what would add to it next — so an agent can add value anywhere in the journey without rebuilding
what exists or quietly giving value away.

Read order: `ROADMAP.md` section 1a (the binding product model), then this file, then the newest
`AGENT_LOG.md` entry (what is true right now). Where this file and the log disagree, the log wins for
current state; correct this file in the same commit.

This file is a ledger, not a plan of record. Add dated notes at the bottom when the economics or the
leaks change. Change a claim only after checking the code it names.

## 1. The economics, as the code charges them

| Who | Pays | Where it is enforced |
|---|---|---|
| Shop | $0 listing, $0 monthly. $35 per completed set install, $20 per pair install | `backend/models.py` `referral_fee_set_cents` / `referral_fee_pair_cents` (3500 / 2000); charged only when an install is recorded in `backend/visits.py` |
| Shop, founding offer | First 2 completed installs at $0, then its own rate | `Shop.founding_partner` (off by default), `visits.founding_free_installs_left`, the per-install `installs.founding_free_install` marker, migration `0023_founding_offer_terms.py` |
| Driver | The shop's all-in price, paid at the shop. Nothing to Tires4Today | `backend/quotes.py`; the quote is the gate, not a checkout |
| Tires4Today | The per-install referral fee, owed by the shop after a driver actually installs | `backend/receipt.py`, `backend/referrals.py` |

Two rules follow, and both have already been broken once by a patch that promised copy the billing
did not charge:

1. Quote a price only where the code charges that number. If a screen says "first two installs free",
   the waiver must exist in `visits.py` and be countable per shop.
2. Never enroll a shop in a discount by default. `founding_partner` is off until an operator turns it
   on, and a demo or already-$0 install never spends a free one.

## 2. What the shop is actually buying: the relay

A shop does not buy a list of drivers to call, and a driver does not buy a shop's phone number. Both
buy a confirmed, price-agreed visit. The double-blind relay is that mechanism, and it is the product's
main defence against disintermediation in either direction — a driver who learns the shop before
booking can call it directly, and a shop that learns the driver can take the job off-platform.

How it is wired:

- Blind by default. `offers.serialize_public_offer(..., blind=True)` and `serialize_city_offer(...)`
  put `partner_area_label(...)` — "Verified Partner · {FSA or city}" — in `shop_name`, set
  `shop_slug: None` and `shop_identity_hidden: True`. `partner_area_label` lives in `backend/offers.py`.
- Release at booking. `backend/quotes.py` gates the shop object on `lead.released_at`: before it, the
  driver sees the area label and a release line; after it, the shop's name, street address, postal
  code, phone and counter contact, alongside the Arrival Code. `notifications.driver_quote_text(identity_hidden=...)`
  carries the same split into email.
- Nothing about the driver reaches the shop before release. No name, phone or email on a shop-side
  message; `shop_reply.public_state` returns the label with `identity_hidden: True` pre-release and the
  full shop details post-release.

`blind=False` call sites are deliberate and few: the unlisted public shop flyer
(`public_api.public_city_shop`, served `noindex, nofollow`), the shop flyer in `seo.py`, the admin's
internal `selected_offer_snapshot` in `leads.py`, and the admin channel kit's per-shop kits. Adding a
new one is a product decision for Sam, not an implementation detail, because each one is a place the
relay stops protecting someone.

## 3. The shop journey, surface by surface

Columns: what exists, the value it creates for the shop, and where an agent can add value without
subtracting any. "Leak" means value already escaping today, recorded rather than silently patched.

| Surface | What exists (check it before changing it) | Value to the shop | Where value can be added / leaks |
|---|---|---|---|
| Prospect list and outreach | `backend/prospects.py`, `frontend/src/pages/AdminProspectsPage.jsx`, `PROPOSAL_SHOP_NUDGES.md` | A first conversation that arrives with evidence, not a cold pitch | Pitch must identify the sender and carry an unsubscribe footer, and a same-day resend must dedupe — both fixed in PR #107; keep them. Signing now opens the call-details panel first, so counter contact, onboarding email and install capacity travel with the new shop rather than being skipped by a shortcut; the operator can send the link and knows who to call for weekly price checks |
| Shop's own link and flyer | `/:citySlug/shops/:shopSlug` → `PublicShopPage.jsx`, `public_api.public_city_shop`, `intake.py` `source=shop_link` | A page the shop can hand to its own customers, and attribution that credits them | Leak: `source=shop_link` is client-controlled and makes the visit `shop_organic`, which bills $0 (`leads.py`, `visits.py`). A shop can publish that link anywhere and never pay. This is an open pricing decision, not a bug to patch silently |
| Onboarding and first price | `/shop/:token/start` → `ShopStartPage.jsx`, `/shop/:token` → `ShopPage.jsx`, `backend/shop_api.py`, `backend/intake.py` | A live, priced offer in minutes, with photos, on a token link | A price change outside the self-publish band lands as `draft`, which takes the shop off the site until an operator approves — a recorded trade-off, not a defect. Readiness gates (email or phone) decide whether the shop can be reached at all |
| Driver sees the offer | `OffersResults.jsx`, `CityOfferWall.jsx`, `backend/offers.py`, `backend/public_api.py` | Qualified demand at a price the shop set, with no listing fee | Two shops in one FSA used to render identical labels; since AG-0261 distinct shops sharing a label take neutral slot letters in price order (`differentiate_public_offers`), so a driver can tell them apart without learning either name. Leak: photos are re-encoded with metadata stripped (`backend/photos.py`), but the image content itself can still show signage or a branded bay |
| Shop reply | `/r/:token` → `ShopReplyPage.jsx`, `backend/shop_reply.py` | One tap to confirm, reprice or say gone, from any device | Reply windows and the "gone" answer feed `relay.py`; a shop that answers is not chased again. Keep the reply free of driver identity before release |
| Quote, acceptance, booking release | `/q/:token` → `QuotePage.jsx`, `backend/quotes.py` | The chokepoint: a driver who has accepted a price, and the moment the shop's identity is earned | Any new surface that shows a shop name, address or phone before `released_at` destroys the relay's value. Test both states — pre-release and post-release — not just one |
| Rack Drop and audience campaigns | `backend/audience.py`, `backend/nudges.py` | A reason to come back to the desk, and a match the shop can act on | Closed 2026-12-29 (AG-0268): multi-match Rack Drop emails now include a direct blind availability link for each listed offer plus the blind city+size browse link. Copy keeps saying shop name & address arrive with the Arrival Code |
| Arrival and install | `backend/notifications.py`, `backend/checkin.py`, `backend/visits.py` | A verified referral the shop can recognise at the counter, and the event the fee attaches to | The arrival reference is the shop's proof; check-ins now stop sweeping visits older than `CHECKIN_MAX_AGE_DAYS` (14) |
| Post-visit check-in | `backend/checkin.py`, migration `0025_post_visit_checkin.py` | Price integrity and an early warning when a driver says the install did not match the quote | A discrepancy alert with no desk address used to vanish silently; it now logs a warning. Any new alert needs a destination or an explicit record |
| Fee, receipt, reconciliation | `backend/visits.py`, `backend/receipt.py`, `backend/referrals.py`, `/admin/referrals` | The shop sees exactly what it owes and why, on a rhythm | The founding waiver is counted per install; never let a second free install be inferred from a $0 fee alone |
| Nudges and reminders | `backend/nudges.py`, `PROPOSAL_SHOP_NUDGES.md` | Keeps a shop's prices fresh without a phone call | Blocked in staging: the mail transport is `console`, so nothing leaves the building. The plan's reminder ladder is partly built; check the log before building more |
| Operator desk and metrics | `/admin/desk`, `/admin/pipeline`, `backend/desk.py`, `backend/metrics.py` | Someone whose job is to keep the shop's requests moving | Conversion is measured per stage; a shop that stalls shows up here first. Anything that improves the desk's next action compounds the shop's result |

## 4. Leaks recorded, not fixed

These were known and deliberate, because each needed Sam's commercial decision rather than a patch.
One has since closed, because it turned out to be a technical gap rather than a commercial one; the
rest stand as written:

1. `source=shop_link` bills $0 through client-controlled attribution (`leads.py`, `visits.py`). A shop
   can share that link anywhere.
2. Shop photos can reveal signage or a branded bay even after metadata stripping.
3. Two shops in one FSA produce the same blind label. **Closed 2026-12-28 (AG-0261).** Distinct shops
   that render the same label now take a neutral slot letter (`Verified Partner A · ...`) in price
   order, via `differentiate_public_offers` in `backend/offers.py`. It reveals no name, street address
   or full postal code, and a single shop in an area keeps its plain label untouched.
4. Rack Drop's call to action locks only the first of up to four matches. **Closed 2026-12-29 (AG-0268).** Multi-offer Rack Drop emails now attach a direct blind availability link to every listed match alongside the blind city+size comparison link.
5. Staging email is `transport: "console"` with `delivers: false`, so no
   shop-facing onboarding mail is proven to arrive from that host. The code already supports SMTP,
   Resend, Postmark and an owner-only test send (`POST /api/admin/settings/email/test`); what remains
   is configuring a real transport on staging and verifying one real delivery.

## 5. How to add value without reducing it

- Keep the relay symmetric: blind before `released_at`, full detail after it, in both directions.
- Attach money only to a completed install, and only at the rate the shop's own record holds.
- Quote no number, testimonial, statistic or scarcity claim the code or the seed cannot support.
- Make a promise in copy only after the billing path that keeps it exists.
- Prefer a change that shortens a shop's path to a live, priced offer, or a driver's path to a
  confirmed visit. Those two are the only levers that grow the business.
- Ask the conversion micro-check in `docs/SHOP_CONVERSION_AUDIT.md` section 8 before finishing any
  shop-facing change: a working link wherever we ask a shop to act, the action on the screen that
  explains the problem, a guessed outside URL that still reaches the lander, symmetry between the
  self-serve and called doors, and a public result proving any "live now" promise.
- Add analytics, tracking, cookies or session recording nowhere.
- Drivers never sign in, and no driver contact detail is collected earlier than the approved flow.

## 6. Plans that already cover an idea — read before building

| Document | What it already decides |
|---|---|
| `ROADMAP.md` §1a | The binding product model: the driver finds tires first, the request is the gate, availability is confirmed with the shop after the ask |
| `PROPOSAL_SHOP_RELAY.md` | The relay's design and why both sides stay blind until booking |
| `PROPOSAL_SHOP_NUDGES.md` | The nudge ladder, the reminder switch, the self-publish band, `EMAIL_REPLY_TO` |
| `ONBOARDING_SHOPS.md` | The shop's first ten minutes as a sale, with the honest risk reversal |
| `SHOP_AFTER_THE_CALL.md` | What the shop receives after the call, and the 24-hour welcome reminder |
| `RELAY_AUTOMATION_PLAN.md` | Which manual steps become measured automation, and in what order |
| `docs/FIRST_SHOP_PLAN.md` | What blocks the first shop from onboarding, and ten ways to close it |
| `docs/INSTALL_GROWTH_PLAN.md` | Growth from completed installs |
| `docs/P0_COMPLETION_PLAN.md` | The remaining P0 list before a launch |
| `docs/SUPPLY_LOGIC_REVIEW.md` | Where the supply-side rules disagreed, measured against the code |
| `docs/LAUNCH_DECISIONS.md` | Decisions a launch needs from Sam |
| `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` | Shop-scoped rotating referral codes, a client's tap access with no login, code-window versus price-freshness as two separate clocks, attribution from tap to recorded install, and the five decisions (billing fork, CASL sender, reward cap, marketing scope, ledger retention) that are Sam's |
| `docs/DEMAND_LOG.md` | Every demand and marketing method considered, with its cost model, status and refusals; the place a new lead-generation method is registered before it is built |

Status per document is whatever the newest `AGENT_LOG.md` entry says; this table says what each one
covers so an agent reads the right one instead of re-deriving it.

## 7. Notes

- 2026-12-28 (AG-0261) — the driver-side results page no longer cuts the offer list to two backups:
  every offer for the size is browsable, ordered so a card from another area or another shop comes
  before a duplicate area, with one honest reason on each backup card (lower price, well-known brand,
  different area, another local partner). The same change closed leak 3 above: two shops in one FSA
  used to be indistinguishable before booking. The demo seed gained a three-shop Ottawa scenario
  (`--with-multi-shop-demo`) so that path is exercised, and its slot limits now match the slots its
  prices occupy.
- 2026-12-28 (AG-0251) — PR #107 made the CASL mailing address mandatory, guarded Rack Drop on shop
  status, gave the prospect pitch its identification and unsubscribe footer, stopped a same-day
  resend double-send, and removed an invented dollar figure from the pitch. PR #108 shipped the
  double-blind relay end to end, closed four leaks (the admin channel kit no longer anonymises a
  shop's own kit, the quote email no longer duplicates its label, a check-in discrepancy alert now
  logs instead of vanishing, and check-ins no longer sweep stale visits), and added the post-visit
  check-in. Both are on `main`. The economics above were re-read against the code at that point:
  $35/$20 defaults, the founding offer billed per install, and the shop-link leak still open.
