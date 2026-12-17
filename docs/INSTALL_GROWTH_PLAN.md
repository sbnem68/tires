# Tires4Today: 1–4 Installs per Location per Month

**A build-and-delivery plan for Facebook Marketplace, Kijiji, and the web page**
Prepared 17 December 2026 from the `sbnem68/tires` repository at commit `5b38b30`.

---

## The short answer

**About 90% of the software is built. About 70% of what a paying location needs is actually in place.** The driver flow, shop onboarding, routing, quoting, booking, installs, referral fees, receipts, nudges and admin desk all exist in code. What does not exist is a production launch, a demand engine, or the reporting that tells you which channel produced an install.

The plan below is deliberately built around the constraint in the question: **modest onboarding success**. It assumes a shop gives you one real price, not four, and may go quiet for a week. It assumes one or two live shops per city, not a dense marketplace. It assumes no paid-media budget that the $45 referral fee cannot support. Every route and every build item is chosen to work under those conditions.

Two conclusions frame everything:

1. **Facebook Marketplace cannot be used as a service listing.** Meta's commerce policy prohibits promoting services on Marketplace, and its services policy names automotive services explicitly. The Facebook route has to be a Page, local groups, physical tire/rim item listings, and paid ads through Ads Manager — not a "tire installation" Marketplace post.
2. **The unit economics forbid expensive acquisition.** At $45 per set and $22.50 per pair, one to four set installs a month is $45–$180 of platform revenue per location. Kijiji's paid listing is defensible; a meaningful Facebook ad budget is not. The plan is organic-first, with one paid classified line and a hard cost-per-install ceiling.

One launch dependency is already resolved: **Sam owns `tires4today.com` and `tires4today.ca`, paid for one year.** Because the WordPress plugin hardcodes `https://tires4today.ca/tire-match`, `.ca` is the canonical origin and `.com` should 301 to the same path on `.ca`. What remains is registrar and DNS access, not the purchase.

---

## 1. Where the build actually stands

### 1.1 Completion, by area

| Area | Weight | Built | What is missing |
|---|---:|---:|---|
| Driver intake, tire size, preferences, offer matching | 20% | 95% | Final end-to-end proof; production data |
| Shop onboarding, price entry, activation, nudges | 15% | 90% | Real-shop proof; size-gap prompt |
| Lead routing, availability, quote, booking | 20% | 90% | Response clock and reassignment; driver appointment reminder |
| Install recording, referral fees, reconciliation, receipts | 10% | 90% | Monthly value report |
| Operator desk, funnel metrics, admin screens | 10% | 80% | Channel-level reporting; capacity-aware routing |
| Production launch (domain, database, email, tax) | 15% | 25% | Everything in `docs/CHECKPOINT_13_DEPLOYMENT.md` |
| Demand acquisition and attribution reporting | 7% | 15% | Channel operations, tracked-link kit, cost per install |
| Retention and fulfillment instrumentation | 3% | 50% | First-install watchdog, review capture, shop scorecard |
| **Weighted total** | **100%** | **~74%** | |

Read that as two different numbers:

- **Software scope: ~90% built.** Checkpoints 0–11 are approved, apart from Checkpoint 2's updated report, which is still awaiting sign-off. Checkpoint 12 (Toronto multi-city) is built and awaiting approval. Checkpoint 13 (WordPress embed and deployment) is built, with deployment deliberately blocked. Checkpoint 14 (final end-to-end test) has not started, per `README.md` and `CHECKPOINTS.md`.
- **Revenue-ready: ~70%.** The Railway host `t4.up.railway.app` serves `main` on the Supabase project as staging, not production. There is no production domain, no separate production database, no production SMTP, no verified tax setting, no signed shop and no production lead flow, according to `README.md` and `docs/CHECKPOINT_13_DEPLOYMENT.md`.

For this plan, the difference matters. You can run a controlled pilot on staging with a real shop and a console email transport, but you cannot run a public location campaign until the launch gates in section 6 are closed.

### 1.2 What is genuinely strong

The product model is coherent and already enforced in code: the driver finds the tires first, the request is the gate, and availability is confirmed with the shop after the ask. Routing assigns **one shop per request**. The referral fee exists only when a visit is recorded as an install: $45 per set, $22.50 per pair. A price stops showing after seven days unless the shop confirms it again. None of that is marketing copy; it is behavior in the routing, offer and visit modules.

That is the retention story, and it is already true. The build does not need a new value proposition. It needs distribution and a tighter fulfillment loop.

### 1.3 What is not built, and matters commercially

- **No production deployment.** No custom domain, no production database, no TLS, no live WordPress embed, no production lead test.
- **No production email.** SMTP is not armed; in production the notification transport fails closed, which would make a working lead flow look broken.
- **No shop has signed.** The system has demo shops and a prospect pipeline, not a live partner.
- **No channel reporting.** Leads capture `source`, `campaign`, `shop`, UTM values and referrer, but the funnel in `metrics.py` does not group by channel and there is no cost side. You can see that a lead came from Kijiji; you cannot see that Kijiji produced two installs for $40.
- **No driver appointment reminder.** Quotes, bookings and "where to go" messages exist. A day-before reminder does not. No-shows are recorded, but not prevented.
- **Capacity is a visibility gate, not a load balancer.** `install_capacity_per_day` must be greater than zero for a shop to show, but routing does not cap how many requests one shop receives in a day.

---

## 2. The economics that constrain the plan

Use the shop's own numbers, not an assumed average. `Shop.avg_set_cents` exists precisely so the arithmetic can be the shop's, not yours.

| Item | Per set | Per pair |
|---|---:|---:|
| Tires4Today referral fee | $45.00 | $22.50 |
| Shop revenue at the shop's own average set value | Their `avg_set_cents` | Their pair value |
| Platform revenue at 1–4 installs/month | $45–$180 | $22.50–$90 |

The shop can win several hundred to over a thousand dollars of revenue from a single install. Tires4Today wins $45. That asymmetry is the retention argument — and the acquisition constraint. A location that costs $150 in ads to produce two installs loses money at the platform level even though the shop is delighted.

**Guardrails for every channel:**

- **Cash cost per install must stay below $20, and ideally below $15.** That is one-third of the set fee.
- **No Facebook Ads Manager spend until organic produces at least one install in that location.** If tested later, cap spend at a level where a $45 fee still clears the test.
- **One paid Kijiji listing per service per Kijiji market**, renewed every 31 days. It must produce at least one install every two months to justify itself.
- **Operator time is the real cost.** At 8–12 minutes per real inquiry and an 8–15% inquiry-to-install rate, an install can absorb 1–2.5 hours of manual work. At $20/hour that is $20–$50, which can exceed the fee. Delivery has to be templated, self-serve and batched, or the model does not work at this volume.

Label every projection in this document as a planning assumption. Never repeat one to a shop as a promise. The onboarding documents are explicit that the product does not guarantee calls, installs or revenue, and that rule should govern the marketing too.

---

## 3. The demand model: what 1–4 installs actually requires

Work backwards from installs, not forwards from impressions. A "real inquiry" here means a conversation that includes a city, a vehicle or tire size, and a way to contact the driver — not a click, a view or an "is this available?" with no vehicle.

### 3.1 Funnel assumptions

| Stage | Planning assumption |
|---|---:|
| Real inquiry → completed request | 65–75% |
| Request → shop confirms the set and price | 45–65% |
| Confirmation → quote sent | 90–95% |
| Quote → driver accepts | 45–55% |
| Accepted → install recorded | 80–85% |
| **Inquiry → install** | **8–15%** |

At that range:

| Target installs/month | Real inquiries needed/month | Per week |
|---:|---:|---:|
| 1 | 7–13 | 2–3 |
| 2 | 13–25 | 3–6 |
| 4 | 27–50 | 7–12 |

That is a modest, achievable demand target for three channels in one city — but only if the shop has a price for the size being asked about. Size coverage, not traffic, is the usual failure point.

### 3.2 Channel roles and split

Do not ask every channel to do the same job.

| Channel | Job | Share of inquiries at 2 installs/month | Why |
|---|---|---:|---|
| Kijiji | Capture existing local intent | ~45% (6–11) | People search Kijiji for tire deals and tire changes with a vehicle already in mind |
| Facebook | Reach and familiarity | ~30% (4–8) | Page, groups and physical inventory listings build trust; not a service marketplace |
| Web page | Convert owned and shop-owned traffic | ~25% (3–6) | Highest trust, lowest cost, slowest to grow; the shop embed is the fast part |

At four installs, keep the same shape and roughly double the inquiry counts. At one install, run all three but at minimum cadence; do not add a fourth channel.

### 3.3 The supply-side condition

A location cannot be marketed until it has:

- one shop with `status=active` (which requires at least one fresh confirmed price, capacity greater than zero, and an address),
- at least one price that matches a size drivers in that city actually ask for,
- a named person at the counter who will answer a request,
- a confirmed payment and receipt path.

Marketing a city with no live shop wastes the only scarce asset: driver trust. The city-page states already distinguish planned, onboarding, live and paused; use them. Planned cities stay noindexed and unmarketed.

---

## 4. The route to market, per location

### 4.1 Kijiji: the primary intent channel

**What is allowed and what it costs.** Kijiji charges posting fees per listing in fee-based categories, charged for each 31-day listing period; Automotive Services has no free listings for a private seller, and business sellers must pay applicable fees across limited categories. Its paid-category policy allows each ad to contain only one item, though multiple related services may be offered in one ad when they are appropriate to the category. Duplicate ads — the same item or service in more than one category, or in more than one city — are prohibited, and posting as a private seller when you are a business is prohibited. ([Kijiji listing-fee overview](https://community.kijiji.ca/t/category-pricing-overview-listing-fees/141), [Kijiji posting policies](https://community.kijiji.ca/t/posting-policies/191), [Kijiji paid-category policies](https://help.kijiji.ca/policies/additional-policies-for-paid-categories))

**Operational consequence:** one ad per service per Kijiji market, not one ad per neighborhood or per city page. Do not clone the same ad into another city or category. If Tires4Today serves two cities inside one Kijiji market, the ad has to speak to the market and the landing page resolves the city.

**The per-location Kijiji route:**

1. **Post in Cars & Vehicles → Automotive Services** as a business, with the real business name, service area, hours and phone. Pay the 31-day fee; do not post as private.
2. **Lead with the outcome and the real price.** The ad's price anchor must be an actual all-in price from a live offer, not a teaser. If the lowest live set is $X installed, say $X installed, with mounting, balancing, disposal and tax included only if that is true.
3. **Use three proof elements:** a real photo of the shop or the tire set, the shop's city and address, and a plain sentence about what happens after the driver messages ("tell us your vehicle and tire size; we'll confirm the set and the all-in price").
4. **Send every serious reply to the tracked request link**, not into a long chat. The link carries `utm_source=kijiji`, `utm_medium=classified`, `utm_campaign=<city-slug>`, and the city parameter. Attribution is captured on the lead by design.
5. **Answer within 15 minutes during business hours.** If you cannot, use a saved reply that asks for year/make/model, tire size, 2 or 4, and preferred day, and sets the expectation for the next step.
6. **Refresh, do not duplicate.** Edit the ad when price or availability changes. Renew or repost only in a way that complies with the 31-day and duplicate rules. Do not create a second ad in another category to get more reach.
7. **Review at 31 days.** Count real inquiries, requests and installs from the `kijiji` source. If the ad produced zero installs in two consecutive 31-day periods, change the offer or kill the ad; do not keep paying for reach.

**What to put in the ad (per location):**

- Title: city + outcome + real price, e.g. "All-in tire install in Hamilton — [size/price]".
- First line: the all-in price and exactly what it includes.
- Second: the shop name, address and hours.
- Third: one sentence on how the request works and the earliest realistic fitting time (the build already computes "about a day's notice").
- Photos: two real photos, no stock imagery.
- A tracked link and a phone number.
- No countdown, no "today only", no invented scarcity.

### 4.2 Facebook: reach, proof and physical inventory — not a service listing

**The constraint is hard.** Meta's Commerce Policies state that Marketplace is intended for consumer-to-consumer sales, and that commerce content may not promote the buying, selling or trading of services except on WhatsApp Business or through Appointments in Facebook or Instagram. Meta's services policy lists automotive services, including maintenance, as not allowed. Its help page says offering services is only allowed on Jobs on Marketplace. ([Meta Commerce Policies](https://business.facebook.com/policies_center/commerce/), [Meta services policy](https://www.secure.facebook.com/policies_center/commerce/services), [Facebook help: what can't be listed](https://business.facebook.com/help/130910837313345))

**So the Facebook route for a location is four things, in this order:**

1. **A Facebook Page for the shop or the local Tires4Today presence.** Services, hours, service area, real photos, a working message button and a link to the city page. This is the trust surface a driver checks before they believe a classified ad.
2. **Local buy-and-sell and community groups where the admins allow business posts.** Post value, not a listing: a real all-in price for a real size, a photo, and a link. Read each group's rules; many prohibit repeated business posts. Two to three posts a week across the groups that allow it is the ceiling; more reads as spam and risks the account.
3. **Marketplace item listings only for physical goods the shop actually has** — a set of tires, rims, or a specific pair — with the real price, real photos and local pickup. This is allowed as an item listing if the seller and category are eligible. Do not disguise a service as an item: no "tire installation" listing, no "mobile tire service" listing. If a listing is really an ad for labor, it is a policy violation waiting to be removed.
4. **Paid ads through Ads Manager only if organic proves demand.** Ads may promote services under the advertising standards, but at a $45 fee the math is unforgiving. If you test, test one city, one offer, a fixed 14-day budget, and measure installs — not clicks. Stop if cost per install exceeds $20.

**Cadence per location:**

- Page: three posts a week — one real offer, one shop/team photo, one useful answer (e.g., "what an all-in tire price includes").
- Groups: two to three posts a week where allowed, each with a different real offer or size.
- Marketplace item listings: only when there is real physical inventory to sell; refresh when it changes.
- Messages: answer within 15 minutes during business hours; move to the tracked request link as soon as the vehicle and size are known.

**What not to do:** do not run a "service" Marketplace listing, do not use a personal profile to pretend to be a private seller, do not automate posts across groups, and do not buy or rent accounts. A restriction on the account removes the channel entirely.

### 4.3 The web page: city page plus the shop's own page

There are two web surfaces, and they do different jobs.

**A. The Tires4Today city page (owned demand).**

The build already has city-aware pages with per-page SEO, a planned/onboarding/live/paused state and a noindex rule for planned cities. The page becomes a marketing asset only when the city is live and the page shows real offers.

- Title and description should name the city and the outcome: tire installation, all-in price, the shop name if there is one.
- The first screen should show a real live offer or a clear "tell us your size" path, not a generic brand message.
- Keep the planned-city noindex rule. Do not index a city with no live shop; it creates a bad first impression and competes with the page once it is real.
- Add one genuinely useful local section: what an all-in install includes, the earliest realistic fitting time, and how the request works. No invented demand counts; if you cite demand, use the counted missed-demand data the admin already produces.
- Put the tracked city link everywhere: Kijiji ad, Facebook Page button, group posts, shop handouts, email signatures.

**B. The shop's own web page (the fastest web win).**

Checkpoint 13 already built a WordPress plugin with a `[tires4today_tire_match]` shortcode that embeds the match page, optionally pinned to a city. That is the lowest-friction way to put Tires4Today in front of traffic a shop already has.

- Give the shop a tracked link with `shop=<token>` and `utm_source=shopweb`, plus the shortcode and a one-line install instruction.
- Ask for three placements: the tire/service page, the "contact us" page, and the email signature or invoice footer.
- Add a QR code at the counter and on the receipt for drivers who are already in the shop.
- Measure by leads and installs attributed to that shop link, not by sessions. The product deliberately has no analytics or cookies; attribution comes from the lead itself, held for 30 days in first-party storage.

**Why this matters under modest onboarding:** the shop may never maintain four prices or post on social media, but it will usually accept a snippet for its own site and a QR code at the counter. That is free, high-intent distribution that does not depend on the shop's marketing discipline.

### 4.4 The per-location channel calendar

| Cadence | Kijiji | Facebook | Web |
|---|---|---|---|
| Daily | Answer messages within 15 min; log every real inquiry | Answer Page and group messages; log | Monitor request submissions |
| Weekly | Check ad rank/views; adjust title or first line if inquiries are low | 3 Page posts, 2–3 group posts where allowed, 1 real inventory listing if available | 1 local content improvement or offer refresh; check shop embed still live |
| Every 31 days | Renew/reprice the ad; review source-to-install count | Review group rules and Page reach; refresh photos | Refresh city page offers and FAQ |
| Quarterly | Keep, change or kill the ad based on installs | Keep, change or kill paid test; refresh creative | Review local search titles and page speed |

---

## 5. How to deliver for them

Delivery is a operating loop, not a software feature. The build gives you the desk, the routing, the quote, the booking, the receipt and the nudges. The plan wraps a service level around them.

### 5.1 The promise to a shop

Keep it to five sentences a counter person can repeat:

1. We bring you a driver who already knows the size and has asked for a price.
2. You see the request and answer with one tap: still available, a different set, or gone.
3. We quote the driver from your answer; you never negotiate at the counter.
4. You pay $45 when a set is installed, $22.50 for a pair, and nothing if nobody shows.
5. You get a receipt with the numbers every week, and a price you stand behind stops showing after seven days unless you confirm it.

No volume promise. No "guaranteed leads." The pay-on-install term is the risk reversal, and it is already true in the code.

### 5.2 Service levels per location

| Step | Target | Owner | Build support |
|---|---|---|---|
| First reply to a driver inquiry | 15 min, 9am–7pm Mon–Sat; auto-acknowledge outside | Channel operator | Request form; confirmation email |
| Request created | Within 30 min of a real inquiry | Operator | `POST /api/public/leads` |
| Shop asked | Immediately, self-serve link first | Operator | Routing assignment + shop alert |
| Chase if no answer | Call at 90 minutes | Operator | Relay chase list already uses a 90-minute threshold |
| Quote sent | Within 2 hours of shop confirmation | Operator | Quote + driver email |
| Booking confirmed | Same day | Operator | Booking gate and release message |
| Driver reminder | 24 hours before appointment | System (to build) | Not built today |
| Install recorded | Within 24 hours of visit | Operator | Visit outcome |
| Receipt and reconciliation | Friday | System/operator | Weekly receipt and payment status |
| No-show follow-up | Within 24 hours | Operator | No-show event already recorded |

### 5.3 The weekly rhythm

- **Monday (30 min per location):** review last week's inquiries, requests, quotes, installs and no-shows by channel. Refresh the Kijiji first line if inquiries are low. Choose the week's one size to add, based on counted missed demand.
- **Tuesday–Thursday (daily 20–30 min):** work the desk queue in expiry order. Answer drivers, ask shops, chase at 90 minutes, quote, book. Batch by city, not by channel.
- **Friday (30 min per location):** record outcomes, send receipts, reconcile referral fees, and note one thing that blocked an install (no price for size, shop slow, driver no-show, price too high).
- **Month end (45 min per location):** produce the shop value report and decide keep/change/kill for each channel.

### 5.4 Staffing and batching

Under modest onboarding, the work is exception handling, not volume. One operator can carry roughly **6–10 locations** at one to four installs each once the P0 build items in section 6 exist; before them, assume 3–5. The limiting factors are shop phone calls and quote follow-up, not lead volume.

Protect margin with four rules:

- **Self-serve first.** Send the shop its reply link; call only after the 90-minute chase threshold.
- **One template per situation.** Inquiry reply, shop ask, chase, quote, reminder, no-show. No bespoke writing.
- **Batch by city.** One block per city per day beats context-switching across three cities.
- **Never handle a request the driver can complete themselves.** The request form, quote page and shop reply page are the cheap paths; the operator is the exception path.

### 5.5 Retention mechanics

A shop stays when it can see money it would not otherwise have made, and when the work is small. Build the relationship around that:

- **First install inside 30 days is the retention gate.** If a shop has no install in its first 30 days, the account is at risk regardless of how many requests it received. The operator should intervene in week three, not month two.
- **Show activity even when there is no install.** "Four drivers asked for your size this month; two went with another shop; here is the one size that would have won three of them" is more useful than silence. The missed-demand data already exists.
- **Use the shop's own numbers.** The monthly report should say "at your average set value of $X, these two installs represent $2X of revenue" — using `avg_set_cents`, not an industry average.
- **Make the weekly tap trivial.** Confirm-all exists. The shop that does nothing should lose visibility, not the relationship; the "your prices stopped showing" nudge exists for exactly that.
- **Do not oversell the pilot.** A shop that was promised volume and got one install churns. A shop that was promised a fair test and saw its first install in three weeks stays.

---

## 6. What to place in the build

Prioritized by what moves installs or retention under modest onboarding. P0 is required before a paid location campaign. P1 is the first retention layer. P2 is growth once a location proves the loop.

### P0 — before the first public location

| # | Build item | Why it matters now | Where it goes |
|---|---|---|---|
| 1 | **Production launch gates:** custom domain, separate production database, SMTP with reply-to, admin accounts, tax verification | Nothing public can run without these; production email fails closed today | Follow `docs/CHECKPOINT_13_DEPLOYMENT.md`; no new product code |
| 2 | **Channel reporting:** leads, requests, quotes, bookings and installs grouped by `utm_source` / `attr_source` and campaign, with a cost entry per channel and cost per install | You cannot keep or kill a channel without this; the lead already stores the fields, the report does not exist | Extend `metrics.py`; new admin route and `/admin/channels` page; cost table or CSV |
| 3 | **Tracked-link kit per city × channel × shop**, with QR generation | Every channel plan depends on clean attribution; no third-party analytics are allowed, so the link is the measurement | Admin endpoint that builds city URLs with existing params; frontend QR helper |
| 4 | **Driver appointment reminder at T-24h**, with confirm/reschedule reply and an operator call list for unconfirmed | No-shows directly reduce installs; the build records no-shows but does nothing to prevent them | `emails.py` new kind + scheduled job patterned on receipts/nudges; no SMS |
| 5 | **Shop response clock and no-answer escalation:** surface the 90-minute chase, extend the existing "ask the next shop" action to a no-answer, and record per-shop response time | With one or two shops, a silent shop kills the request; the next-shop flow exists for "gone" but not for silence | `relay.py` computes chase; `AdminDeskPage` has the next-shop action; add the no-answer path and response metrics |
| 6 | **Capacity-aware routing:** cap same-day assignments at `install_capacity_per_day`, and rotate fairly among eligible shops | Capacity currently only gates visibility; it does not stop overloading the only shop in town | `routing.candidates` rank + a same-day load query |
| 7 | **Size-gap prompt:** weekly "one size to add" per shop, built from counted missed demand, with the offer form pre-filled | Under one-price onboarding, coverage is the bottleneck; this grows match rate without asking for four prices | Reuse `missed_demand`; new nudge kind and pre-filled shop offer link |
| 8 | **"What happens next" copy in the driver confirmation** with the expected response time and the earliest realistic fitting date | The operator model has a gap between request and quote; saying so reduces drop-off | `notifications.py` copy; no schema change |

### P1 — first retention layer

| # | Build item | Why it matters |
|---|---|---|
| 9 | **Monthly shop value report:** requests routed, response rate, installs, shop revenue at the shop's own average set value, fees owed/paid, top missed sizes | The weekly receipt is a transaction record; the monthly report is the retention argument |
| 10 | **Post-install review request** with the shop's own Google/Facebook review link, sent only after an install is recorded | Real reviews are the one social proof the product is allowed to use, and they feed the Facebook Page route |
| 11 | **First-install watchdog:** flag a shop with zero routed requests in 21 days or zero installs in 45 days | Retention fails quietly; this makes it visible in time to act |
| 12 | **Private shop scorecard:** response time, confirm rate, installs, no-shows, price freshness | Gives the operator a coaching conversation and the shop a reason to answer quickly |

### P2 — growth once the loop is proven

| # | Build item | Why it matters |
|---|---|---|
| 13 | **Channel content kit exporter:** Kijiji ad copy, three Facebook posts, and a one-page offer sheet generated from live offers | Keeps every channel's price accurate without hand-writing copy; prevents stale-price claims |
| 14 | **Response-rate tiebreaker in routing** after enough data exists | Rewards shops that answer, without sacrificing fit or price |
| 15 | **Local landing-page experiments** with campaign variants per channel | Only worth doing after one channel shows a repeatable install |

### What not to build yet

- No automated posting to Kijiji or Facebook. It violates platform norms, risks account restriction, and the volume does not justify it.
- No paid-media management, bid automation or attribution pixels. The product's no-cookie rule is a feature.
- No new marketplace categories, subscriptions or shop-facing analytics beyond the value report. At one to four installs, simplicity is the retention strategy.
- No SMS until email and operator calls are exhausted. SMS is a cost and a compliance surface; the build deliberately parked it.

---

## 7. The first 90 days, location by location

### Days 0–14: close the launch gates and sign the first location

- Complete the production deployment runbook: domain, production database, SMTP, admin accounts, tax verification.
- Choose **one** city with a real prospect who has a counter person and a price. Do not launch three.
- Sign one or two shops. Ask for one real price, capacity, address and a named counter contact. One price is enough to activate; four is not required.
- Set up the tracked links, the Kijiji ad draft, the Facebook Page and the shop embed.
- Test the full path with a real request: intake → shop ask → confirmation → quote → acceptance → booking → install → receipt. Fix what breaks before spending a dollar.

### Days 15–30: seed the three channels

- Publish the Kijiji automotive-services ad in the correct Kijiji market, paid, with a real price and a tracked link.
- Publish the Facebook Page and start two to three group posts a week where allowed.
- Put the WordPress shortcode or tracked link on the shop's tire page, contact page and email signature; place a QR code at the counter.
- Record a baseline: inquiries, requests, quotes, installs, no-shows by channel. Expect one install or zero in the first month; the goal is a working loop, not a number.

### Days 31–60: tighten fulfillment

- Operate the 15-minute reply and 90-minute chase standard every business day.
- Add one size per shop per week from counted missed demand; watch the match rate rise.
- Turn on the T-24-hour reminder once built; measure no-shows before and after.
- Kill any channel that has produced zero real inquiries after 30 days, or zero installs after 60 days, unless the inquiry volume is clearly rising.
- Produce the first monthly shop value report.

### Days 61–90: prove or stop

A location is ready to scale to a second city only if all four are true:

1. At least one install in each of the last two months.
2. Cost per install below $20 across all channels.
3. Shop response time under 90 minutes on most requests.
4. At least one size with a live price that matches actual demand.

If a location fails, do not add marketing. Fix supply coverage, response speed or price accuracy first. Adding traffic to a broken fulfillment loop only produces more no-shows and a worse shop relationship.

### Seasonal note

Mid-December is the tail of the winter-tire peak, not the start. Use the next six weeks to build the loop, capture reviews and prove fulfillment, then be ready for the spring changeover in March and April, which is the second natural demand window in Ontario. Do not judge the channel plan on a January only.

---

## 8. Risks and how to hold them

| Risk | Why it matters | Control |
|---|---|---|
| Facebook account restriction | Service listings on Marketplace violate Meta policy; automotive services are explicitly listed | No service listings; Page, groups, physical goods and Ads Manager only; no automation |
| Kijiji duplicate-ad removal | One service, one ad per market; duplicates across cities or categories are prohibited | One paid ad per service per Kijiji market; edit and renew, never clone |
| Paid acquisition exceeds fee | $45 per set cannot absorb a real ad budget | Organic first; $20 cost-per-install ceiling; one 31-day Kijiji ad; no FB ads until organic proves |
| Shop gives one price and disappears | Modest onboarding is the base case | One price activates; size-gap weekly prompt; confirm-all; nudge when prices lapse |
| No-show or slow shop kills the install | The driver has already chosen; a silent shop loses them | 90-minute chase, reassignment, T-24h reminder, response scorecard |
| Wrong price or stale price | The all-in promise is the product; a wrong number destroys trust | Seven-day freshness rule; operator review band; tax verification gate |
| Marketing a city with no supply | Wastes driver trust and creates a bad first impression | Launch only active cities; planned cities stay noindexed |
| Operator cost per install | Manual work can exceed the $45 fee | Self-serve shop reply, templates, batching, 6–10 locations per operator after P0 |

---

## 9. Per-location asset checklist

Everything below should exist before a location's first public post.

**Supply**

- [ ] Shop signed, `status=active`, address and postal code complete
- [ ] `install_capacity_per_day` set and real
- [ ] At least one fresh confirmed price, with the exact size and package
- [ ] Named counter contact and a phone number that answers
- [ ] Referral fee terms confirmed: $45 set / $22.50 pair
- [ ] Tax components verified for the all-in price

**Demand assets**

- [ ] Tracked city link with `utm_source`, `utm_medium`, `utm_campaign`
- [ ] Kijiji ad copy with real price, real photos, service area and hours
- [ ] Facebook Page with services, hours, photos and a working message button
- [ ] Three Facebook posts drafted: offer, shop/team, useful answer
- [ ] WordPress shortcode or tracked link placed on the shop's site
- [ ] QR code for the counter and receipt
- [ ] One-page offer sheet for the counter

**Fulfillment**

- [ ] Request form tested end to end on a phone
- [ ] Shop reply link tested by the shop's own counter person
- [ ] Quote email and quote page tested
- [ ] Booking confirmation with address and phone tested
- [ ] Install recording and receipt tested
- [ ] No-show path tested
- [ ] Escalation contact for a shop that does not answer

**Measurement**

- [ ] Channel cost entered for the month
- [ ] Baseline inquiries, requests, quotes, installs and no-shows by channel
- [ ] Weekly review day on the calendar
- [ ] Monthly value report scheduled

---

## 10. What success looks like at this volume

At one to four installs per location per month, success is not a growth curve. It is a repeatable loop:

- A driver inquires on Kijiji, Facebook or the shop's own page.
- The request is created with the size and city, and routed to one shop.
- The shop confirms within 90 minutes, using its own link.
- The driver gets a quote the same day and accepts it.
- The driver arrives, the install is recorded, and the shop pays $45.
- The shop sees the install in its weekly receipt and the revenue in its monthly report.
- The next size to add is chosen from counted demand, not a guess.

If that loop runs twice in a month in one city, the location is working. If it runs four times, it is a candidate for a second shop. If it runs zero times for two months, the problem is supply coverage or response speed, not marketing spend.

The build is close enough to run this loop today. The work between here and revenue is launch discipline, channel operations, and the eight P0 items above — not another feature.

---

### Sources

- Meta, Commerce Policies: https://business.facebook.com/policies_center/commerce/
- Meta, Services policy: https://www.secure.facebook.com/policies_center/commerce/services
- Facebook Help, things that can't be listed for sale on Marketplace: https://business.facebook.com/help/130910837313345
- Kijiji, category pricing and listing fees: https://community.kijiji.ca/t/category-pricing-overview-listing-fees/141
- Kijiji, posting policies: https://community.kijiji.ca/t/posting-policies/191
- Kijiji, additional policies for paid categories: https://help.kijiji.ca/policies/additional-policies-for-paid-categories

Repository references: `README.md`, `CHECKPOINTS.md`, `ONBOARDING_BUILD_PLAN.md`, `ONBOARDING_SHOPS.md`, `plan.md`, `docs/CHECKPOINT_13_DEPLOYMENT.md`, `backend/routing.py`, `backend/metrics.py`, `backend/relay.py`, `backend/offers.py`, `backend/missed_demand.py`, `backend/notifications.py`, `frontend/src/lib/attribution.js`, `wordpress/tires4today-tire-match/`.
