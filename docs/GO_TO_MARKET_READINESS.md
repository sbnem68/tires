# Go-to-market readiness: where Tires4Today actually is, and what is left

**When measured:** 2026-12-31, 00:35–00:45 UTC (2026-12-30, 19:35–19:45 ET), by a read-only session.
**Subject:** `sbnem68/tires` at `main` `112b3b4` (the squash of PR #172), plus the public host at
`https://tires4today.ca` and `https://tires4today.com` measured over plain HTTP.
**What this document is for:** one place that answers "how far from go-to-market are we, in one number,
with the evidence behind it, and what closes the rest". It does not re-argue any decision recorded in
`LAUNCH_DECISIONS.md`, `P0_COMPLETION_PLAN.md` or `INSTALL_GROWTH_PLAN.md`; it measures the distance to
the milestone those documents define and sequences the remaining work.

Scope of this session: reading, HTTP measurement of public endpoints, and this document. No code changed,
no test suite run, no deployment, no hosted database touched, no email sent, and no driver or shop
contacted. Every number below is either a measured response or a count quoted from the agent log with its
entry id.

---

## 1. The verdict

**Go-to-market readiness: 60 / 100 (±5). Software completeness: about 90 / 100.**

Those are different numbers and the gap between them is the whole story. The marketplace software is
genuinely near done: the driver path from a city page to a booked install, the shop path from a link to a
live price and a weekly receipt, the blind relay, the referral fee, the admin desk and the operator
runbooks all exist and are held by roughly 1,480 automated tests. What is not done is the layer a
marketing plan stands on: a production-grade host configuration, a way to prove which channel produced
which install and what it cost, tracked links and QR codes, a driver appointment reminder, and a single
real shop that has been signed, priced, booked and paid on the real domain.

Two facts change the picture from the last written assessment on 17 December 2025
(`INSTALL_GROWTH_PLAN.md` self-scored about 74% built and about 70% revenue-ready):

1. **The site is live.** `https://tires4today.ca` answers `200` on `/api/health`, reports
   `migration_revision: "0032"` (the repository head), `database: "connected"`, and
   `email: {"transport":"resend","configured":true,"delivers":true}`. Real prices are being served:
   Hamilton and Toronto each return four offers with real brands, photographs and confirmations stamped
   the same day. The old staging host `t4.up.railway.app` now returns `404`. So the deployment work that
   every document describes as "not done" is partly done, and the documents are stale about it.
2. **The host is not configured as the launch runbook requires.** It reports `environment: "staging"`,
   its canonical URL and `site_url` are `https://tires4today.com`, `.com` does not redirect to `.ca`
   (both serve the app `200` with identical content), and the recorded decision is that `.ca` is canonical
   because the shipped WordPress plugin hardcodes `https://tires4today.ca/tire-match`. Indexing is
   correctly off (`noindex, nofollow` and `Disallow: /`). So the live host is a working preview, not the
   production origin the launch gate describes.

**The honest one-line status:** the machine is built and running in preview; the storefront is not yet
legally or operationally open, and the instrument panel marketing needs to spend money responsibly has
not been installed.

---

## 2. What was measured, and what it means

All requests below were made on 2026-12-31 between 00:35 and 00:45 UTC, unauthenticated, over HTTPS.
No credentials were used and no write was attempted.

| Measurement | Result | What it establishes |
|---|---|---|
| `GET https://tires4today.ca/api/health` | `200` `{"status":"ok","database":"connected","migration_revision":"0032","environment":"staging","email":{"transport":"resend","configured":true,"delivers":true}}` | A current build of this repository is deployed and its database is at the repository's migration head. Real transactional email is configured and reports it can deliver |
| `GET https://t4.up.railway.app/api/health` | `404` | The staging host named throughout `WORKSPACE_STATE.md` is gone; any document still pointing at it is stale |
| `GET /api/public/config` | `{"environment":"staging","preview_enabled":true,"site_indexing_enabled":false,"site_url":"https://tires4today.com"}` | The public host calls itself staging, and builds links on `.com` |
| `GET /api/public/locations` | Hamilton `live`, Toronto `live`, Ottawa `onboarding`; all `indexable: false` | Three cities are seeded; nothing is indexable, which is correct before launch |
| `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16` | 4 offers from `Verified Partner A · Hamilton` and `Verified Partner B · Hamilton`, brands Kumho/Michelin/Toyo, `condition` new and used, prices `16300`–`24700` cents all-in, `valid_until 2027-04-29`, `confirmed_at` 2026-12-30 | The offer engine serves real-looking, freshly confirmed, blind-labelled prices with photographs. Whether these are demo rows or a real pilot partner cannot be established from a public endpoint |
| Same query, Toronto | 4 offers, two blind-labelled partners | Toronto's multi-city path is live on the host |
| Same query, Ottawa | 0 offers | An `onboarding` city with no supply, as seeded |
| `GET /api/admin/me` without a token | `401` | The admin gate is closed on the public host |
| `GET https://tires4today.com/tire-match?city=hamilton` | `200`, no redirect, identical `<title>` and the same canonical tag | `.com` serves a duplicate of `.ca` instead of 301-ing to it. This fails the `.com` acceptance check in `LAUNCH_DECISIONS.md` §2.3 |
| `<link rel="canonical">` on both hosts | `https://tires4today.com/` | The canonical points at `.com`, the opposite of the recorded decision, and the opposite of what the shipped WordPress embed expects |
| `GET /robots.txt` | `User-agent: *` / `Disallow: /` | Search engines are blocked site-wide, which is correct pre-launch and must be reversed deliberately at launch |

One thing this session could not establish, and no document should assert without checking: **whether the
partner prices on the live host belong to a signed shop or to demo rows.** `environment: "staging"` means
demo data is permitted there, and the public API hides shop identity behind blind labels by design, so the
two are indistinguishable from outside. The agent log's own next action at AG-0321 says the hosted
onboarding run "still has to prove a shop live and bookable", which suggests no real partner has completed
it. Treat "a real shop is live" as unproven until an admin session shows a non-demo shop with a delivered
welcome and a confirmed price.

---

## 3. The scorecard

Weights are this session's judgement, chosen for one question: *how ready is the project to begin
marketing planning and start earning?* They therefore weight measurement and demand assets more heavily
than a pure software-completeness score would. A different weighting moves the total by a few points, not
by tens; the individual scores are the substantive claim, and each is defended below.

| # | Dimension | Weight | Score | Weighted | Why that score |
|---|---|---:|---:|---:|---|
| A | Core marketplace product: driver → request → quote → book → install → fee | 25 | 90% | 22.5 | Every stage exists, is merged and is held by tests. Missing: SMS, driver self-service change/cancel (D5), a bot check on the two public forms, and the final end-to-end checkpoint (14) has not started |
| B | Shop supply engine: prospect → signing call → first price → live → retained | 15 | 80% | 12.0 | Prospect pipeline, outreach with suppression, lander and aliases, four onboarding beats, self-publish band, activation, nudges and weekly receipt all exist. Missing: bulk price entry (30 sizes = 30 forms), private-link lifecycle (#20), inbound STOP ingestion, alias policy, shop-facing history |
| C | Fulfilment reliability: relay, chasing, capacity, reminders | 10 | 70% | 7.0 | Blind relay, release, chase and alternative queues, truncation honesty and a real same-day capacity gate in routing are in. Missing: a T-24 driver reminder, automated response-time escalation, and the paging remainder of #17 |
| D | Production infrastructure and release configuration | 15 | 45% | 6.8 | A live domain with valid TLS, current schema and delivering email is real progress. But it reports `staging`, canonicalises to `.com` against the recorded decision, does not redirect `.com`, has no proven separate production database, no confirmed owner account, no restore rehearsal and no error sink or pager |
| E | Measurement and attribution: channel reporting, cost per install, tracked links, QR | 15 | 45% | 6.8 | Leads already store source, campaign, shop, UTM and referrer, and the eight-stage funnel is built and defensible. But `channels.py`, `links.py`, channel cost capture, cost-per-install and the QR kit do not exist, so spend cannot be judged to the standard the launch decision sets |
| F | Demand generation assets and channels | 10 | 20% | 2.0 | A channel plan, budget, naming convention and stop rules are written. Nothing is executed: zero active channels, no Facebook Page, no Kijiji ad, no tracked links, no QR handout, indexing off |
| G | Legal, consent, tax and privacy | 5 | 45% | 2.3 | Privacy and Terms pages exist; outreach suppression and unsubscribe exist. Missing: the owner-only tax verification action and an accountant's confirmation, a STOP/alias counsel answer, a data-deletion route (A6), a photo signage moderation policy, and a documented CASL basis for prospect outreach |
| H | Operations and commercial readiness: staffing, SLA, first partner, billing | 5 | 40% | 2.0 | The desk exists with runbooks for hours, response targets, escalation and onboarding. Unproven: no signed partner, no named operator accounts, no confirmed monitored mailbox, no reconciled install and no collected fee |
| | **Total** | **100** | | **60.3** | **≈ 60 / 100 go-to-market readiness** |

### 3.1 Why not higher, given the live site

Because a live preview is not a launch. The launch gate in `LAUNCH_DECISIONS.md` §10 is explicit, and
three of its checks are measurably false right now: production environment, `.com` 301, and a proven
production database separation. Marketing spend before those pass sends drivers to a host that calls
itself staging, may serve demo prices, and whose canonical URL contradicts the embed that will carry much
of the early traffic. The cost of that mistake is the only scarce asset the plan names: trust.

### 3.2 Why not lower, given the gaps

Because the hard, differentiated work is done and tested. The blind relay that releases a shop's identity
only after the driver's ask, the seven-day price freshness rule, the one-shop-per-request routing, the
capacity gate under a shop-row lock, the referral fee that attaches only to a recorded install, the
transactional outbox that survives a provider timeout - these are the parts that usually sink a
marketplace, and they are built with mutation-tested evidence (AG-0314, AG-0315, AG-0319, AG-0320,
AG-0321). The remaining work is configuration, one integration layer, and commercial execution.

---

## 4. What is genuinely strong

Stated so a reader does not mistake a low total for a weak product.

- **The product model is enforced in code, not in copy.** The driver finds tires first, the request is the
  gate, and availability is confirmed with the shop after the ask (`ROADMAP.md` §1a; `offers.py`,
  `routing.py`, `quotes.py`). No screen promises locked stock.
- **The relay is symmetric and blind.** A shop sees what it needs to price and no more until release; the
  driver sees a neutral partner label rather than a shop's identity before the ask. This is a genuine
  trust differentiator against marketplaces that sell the lead and vanish.
- **Money attaches only to a completed install.** `$45` per set and `$22.50` per pair, recorded on "came",
  with weekly receipts and a statement. That is the honest promise and it is what a shop will test first.
- **Freshness is a real rule.** Prices stop showing after seven days unless the shop re-confirms
  (`valid_until` and `confirmed_at` are visible in the public payload measured today). Stale inventory is
  the failure mode that kills tire marketplaces.
- **Concurrency is taken seriously.** A last free bay cannot be double-booked, and a last rack slot cannot
  be double-priced, both proven under two-session races with the lock removed to show the test fails
  (AG-0314, AG-0315).
- **Delivery is now durable.** Booking release, the shop welcome and the decline note move through a
  transactional outbox with retries, a terminal desk-visible failure and a five-minute scheduled drain
  (PRs #170–#173). A provider bad minute no longer loses a driver's directions.
- **The agent record is unusually good.** 321 entries, a claims board, a snapshot history and a validator
  that enforces the contract. This is why the assessment above can be evidence-based at all.

---

## 5. What is missing, by gate

Grouped by what must be true before each next step is safe. Effort is S (a session), M (a few days),
L (a week or more). Owner is who can actually clear it.

### Gate 1 — Make the live host a launch host

Marketing spend and indexing stay blocked until this passes.

| # | Gap | Evidence | Why it blocks marketing | Owner | Effort |
|---|---|---|---|---|---|
| 1.1 | Canonical host contradicts the recorded decision: live canonical and `site_url` are `.com`, `.com` does not 301 to `.ca`, and the shipped WordPress plugin hardcodes `https://tires4today.ca/tire-match` | measured canonical tag, `site_url`, `wordpress/tires4today-tire-match/readme.txt` line 53 | Every share, ad and embed would split authority across two hosts; the plugin's traffic would land on a non-canonical origin. Fix the config or amend the decision, then make the other host a path-preserving 301 | Eng + Sam | S |
| 1.2 | The public host reports `environment: "staging"` | measured `/api/health` and `/api/public/config` | A staging host permits demo data to be served publicly and fails closed differently from production. Either run the production configuration or record in writing why staging is the pilot host and what it guarantees | Sam + Eng | S |
| 1.3 | No proven separate production database, no paid plan decision, no restore rehearsal | `LAUNCH_DECISIONS.md` §3, §12; `ROADMAP.md` A8 | A free Supabase project can pause, and a paused database cannot take a lead. A restore has never been tested, so the cost of a bad migration is unknown | Sam | M |
| 1.4 | Owner account and shared-token retirement unconfirmed on the host | `LAUNCH_DECISIONS.md` §5; `AGENTS.md` admin section | The desk needs a named owner before operators exist, and a live shared token is a permanent skeleton key | Sam + operator | S |
| 1.5 | The owner-only tax verification action does not exist, and no accountant has confirmed the treatment | `P0_COMPLETION_PLAN.md` §2.5; no `tax/verify` route in `admin_api.py` | The all-in price is the one number the whole product rests on. Until tax is confirmed, "all-in" is an unverified claim | Eng then Sam's accountant | S + external |
| 1.6 | No error sink or pager; uptime checks only prove the process answers | `ROADMAP.md` A2 | A 500 storm passes an uptime probe. Once a paid channel points at the site, a silent break costs real money | Eng | S–M |
| 1.7 | Whether the live partner prices are demo or real is unproven | measured blind labels; AG-0321 next action | If demo, then nothing on the site is a business yet. If real, the launch narrative changes. Either way it must be known before spend | Sam | S |

### Gate 2 — Prove the loop with one real shop, on the real domain

Nothing here is new code; it is the walk the plan has been waiting on.

| # | Gap | Evidence | Why it matters | Owner | Effort |
|---|---|---|---|---|---|
| 2.1 | No signed shop has completed link → price → live → ask → reply → quote → book → install → fee → receipt with real mail | `INSTALL_GROWTH_PLAN.md` §1.3; AG-0321 next action | This is the only proof that the business works where it will run. Every later claim inherits what this finds | Sam + operator | M |
| 2.2 | Real deliverability unproven end to end even though the transport is configured | measured `delivers: true`; `LAUNCH_AUDIT_RESPONSE.md` §5 | `delivers: true` is a configuration fact, not a delivery. The welcome, the ask, the quote, the release and the receipt each need one real arrival | Operator | S |
| 2.3 | No real install reconciled, no fee collected | `LAUNCH_AUDIT_RESPONSE.md` §5 | The completion path has only ever run on synthetic records, which is exactly where the audit found the one-click future visit | Operator | S |
| 2.4 | Shop onboarding at scale is 30 forms for 30 sizes | `ROADMAP.md` S1 | A real shop with a full catalogue will not type thirty forms at four prices. This is the item that decides whether onboarding survives contact with a shop | Eng | M |

### Gate 3 — Measurement that makes spend judgeable

`LAUNCH_DECISIONS.md` §7.2 forbids paid spend before attribution is proven and cost per install exists.
None of the three modules this needs is in the repository.

| # | Gap | Evidence | Why it blocks marketing | Owner | Effort |
|---|---|---|---|---|---|
| 3.1 | No channel report and no cost capture | no `channels.py`, no `channel_costs`, no `/api/admin/channels` | "Kijiji produced two installs for $40" is unanswerable. Without it, a channel cannot be renewed or cut on evidence | Eng | M |
| 3.2 | No single tracked-link builder and no QR kit | no `links.py`; no QR generation anywhere | Hand-built URLs drift, and a printed code and a copied link can disagree. Every channel needs one correct link | Eng | M |
| 3.3 | No first-touch channel definition written into code | `attribution.js` captures; `metrics.py` does not group by source | Two reports with two definitions is how a funnel stops being trusted | Eng | S |
| 3.4 | Campaign naming and stop rules exist only in prose | `LAUNCH_DECISIONS.md` §7.5–7.6 | The convention is good; nothing enforces or generates it yet | Eng | S |

### Gate 4 — Fulfilment reliability

More demand against a shop that goes quiet produces no-shows and churn, so this precedes demand.

| # | Gap | Evidence | Why it matters | Owner | Effort |
|---|---|---|---|---|---|
| 4.1 | No T-24 driver reminder and no confirm/reschedule | no `reminders.py`; no reminder workflow | A no-show is a lost install, a wasted bay and a shop that stops believing the leads are real. At one to four installs a month, one no-show is a large share of the month | Eng | M |
| 4.2 | Response-time escalation is manual and unmeasured | `P0_COMPLETION_PLAN.md` §5; `relay.py` chase queues | The 90-minute chase exists as a queue, not a clock. A shop that never answers is the retention risk the plan names | Eng | M |
| 4.3 | Capacity is a real booking gate but not a full routing preference with operator override | `routing.py` counts `booked_today` against capacity | The hard cap exists; the soft preference, the local-day timezone proof and the override need to be complete so a shop is never silently overloaded | Eng | S–M |
| 4.4 | Desk lists cannot be paged past the first hundred, and one list still filters after trimming | `DESK_LIST_PAGING_PLAN.md` | At pilot volume this is tolerable; it stops being tolerable the month a queue hides a waiting driver | Eng | M |
| 4.5 | Outbox phases 3–4 open; inbound STOP does not exist | `TRANSACTIONAL_OUTBOX_PLAN.md`; `SHOP_EXPERIENCE_STATUS_LOG.md` | Sending is durable now; receiving is absent. A shop that replies STOP has no automated path | Eng + counsel | M |
| 4.6 | No driver self-service change or cancel (D5), no SMS (D3), no bot check (D4 remainder) | `ROADMAP.md` §12a | A driver who cannot cancel is a no-show with extra steps. SMS is how roadside buyers actually read | Eng + external | M–L |

### Gate 5 — Demand assets, which can start now

This is the half of marketing planning that does not need the site to be perfect. It needs no code and
can run in parallel with Gates 1–4; only spend and publication wait.

- Choose the first market by supply, not by preference: the first city with a signed active shop and at
  least one fresh price (`LAUNCH_DECISIONS.md` §7.3). Today that looks like Hamilton or Toronto, and it
  cannot be confirmed until Gate 2.
- Build the owned surfaces: a Facebook Page with real hours, service area and photographs; a Google
  Business Profile; a list of local groups whose rules permit useful posts; a counter handout and QR
  (QR waits on 3.2).
- Write the assets once: one Kijiji ad with a real all-in price and a plain sentence about what happens
  after the message; ten local posts; a one-page shop handout; the tracked-link table per channel.
- Lock the measurement plan before spend: first-touch channel, campaign name `t4t-{city}-{channel}-{yyyymm}`,
  cost per install = spend ÷ attributed installs, hard stop at `$20` per install, `$150–$200` monthly cap
  with `$50–$100` held in reserve.

### Gate 6 — Legal, consent and trust

Cheap to close, expensive to skip; the outreach and photo questions are the ones a shop will notice.

| # | Gap | Why it matters | Owner |
|---|---|---|---|
| 6.1 | No documented CASL basis for prospect outreach | The footer and suppression list exist, but consent basis and records are the legal question, not the mail-merge one | Sam + counsel |
| 6.2 | STOP, alias and verified-address policy unset | Suppression accepts an operator-recorded request; it cannot interpret a reply or link aliases | Counsel |
| 6.3 | No data-deletion route (A6) | A deletion request is currently a migration. That is a PIPEDA exposure with real drivers' phone numbers | Eng + counsel |
| 6.4 | Photo signage moderation policy open | Photos are the main trust signal on a card, and an unmoderated photo can show a competitor's signage or a branded bay | Sam |
| 6.5 | Tax treatment unconfirmed | See 1.5 | Sam's accountant |
| 6.6 | Privacy and Terms text unreviewed against actual data flows | The pages exist; whether they describe this product's collection truthfully is a separate question | Counsel |

---

## 6. The critical path, sequenced

Written as the order that makes each step useful. Dependencies are real; the parallel tracks are marked.

**Days 0–3 — Decide and unblock (Sam, with engineering on call).**
1. Resolve the canonical host (§1.1) and the staging-versus-production question (§1.2) in writing.
2. Confirm whether the live partner prices are a real shop or demo (§1.7); if demo, schedule the real
   onboarding walk.
3. Name the first market and the first shop to sign. Nothing else in marketing can be sequenced without it.
4. Start the tax confirmation with the accountant and the CASL/STOP counsel question; both have external
   lead time and neither blocks code.

**Days 1–7 — Prove the loop (operator + engineering).**
5. Sign one shop: email, capacity, average set value, one real price. Walk it on the real domain with real
   mail: welcome arrives, price goes live, a test ask reaches the shop, a reply produces a quote, a booking
   is accepted, an install is recorded, a fee is owed, a receipt is read (§2.1–2.3).
6. Fix whatever that walk finds. This is the highest-information week in the project's history; expect it
   to find two or three things no test did.

**Days 3–14 — Install the instrument panel (engineering).**
7. Tracked-link builder, link kit and QR (§3.2); channel report, cost capture and cost per install
   (§3.1); one written channel definition (§3.3).
8. In parallel: T-24 reminder with confirm/reschedule (§4.1) and the response clock (§4.2). These are the
   two changes that most directly protect revenue at pilot volume.

**Days 7–21 — Make the host launch-grade (engineering + Sam).**
9. Production configuration, separate database with a paid plan, backup and a restore rehearsal
   (§1.3–1.4), owner account, shared-token retirement, error sink and pager (§1.6).
10. Tax verification action once the accountant answers (§1.5).

**Days 14–30 — Open one market, carefully.**
11. Publish the city page and the Facebook Page, put the QR on the shop's counter, run one Kijiji ad with
    a tracked link, and record spend and installs from day one (§5).
12. Hold paid social at zero until organic produces an install in that location, per the standing rule.
13. Only then consider a second market, and only after two consecutive weeks at the response target.

**What "100" means.** The programme is complete when a driver can arrive from a Kijiji ad, a Facebook Page
post or a shop's own page, and reach a confirmed install on `tires4today.ca`, with the source, the shop
and the result recorded at every step, no secret outside the host, a channel report that reconciles, a
shop that cannot be overbooked, and a real fee collected. That is `LAUNCH_DECISIONS.md` §13 and
`P0_COMPLETION_PLAN.md` §12, and this document does not add a criterion to them.

**Realistic timing.** With the four Day 0–3 decisions made promptly, a first real paying install is a
three-to-four-week proposition and a defensible two-city pilot with measurement is six to eight weeks. If
the canonical, staging and first-shop decisions slip, everything downstream slips with them; those three
are the schedule, not the code.

---

## 7. The economics that constrain the plan

Repeated here because they decide what marketing is even permitted, and they are easy to forget when a
channel looks cheap.

- **$45 per set, $22.50 per pair**, charged only on a recorded install. One to four installs per location
  per month is `$45–$180` of platform revenue (`INSTALL_GROWTH_PLAN.md` §2).
- **Cash cost per install must stay under `$20`, ideally under `$15`.** That is the one-third-of-fee rule
  the plan sets, and it is why paid social is gated behind an organic install.
- **Operator time is the real cost.** Eight to twelve minutes per real inquiry at an 8–15%
  inquiry-to-install rate means an install can absorb one to two and a half hours of manual work, which at
  `$20/hour` can exceed the fee. Delivery has to stay templated and self-serve.
- **Supply depth is the binding constraint, not demand.** With two partners and four offers per city, most
  drivers will ask for a size nobody prices. That is why the size-gap prompt (Workstream 7) matters more
  than more ad spend, and why the match rate should be measured before a second channel is opened.

**Strategic consequence:** the first ninety days should optimise for match rate and shop retention in one
or two cities, not for driver volume. Ten to twenty live shops that each price their top sizes is worth
more than a thousand clicks into a catalogue that cannot answer them.

---

## 8. Unknowns that need a human, not an agent

Stated plainly so no one reads this as a release clearance.

1. Whether the live partner offers are a signed shop or demo rows (§1.7).
2. Whether staging on the public domain is a deliberate pilot decision or an unfinished deployment.
3. Which host is canonical: `.ca` per the record and the plugin, or `.com` per the live config.
4. Whether a separate production database exists and on what plan.
5. Whether `sam@tires4today.ca` is a real monitored mailbox, and whether the owner account exists.
6. What the accountant says about tax, and what counsel says about CASL, STOP and deletion.
7. Which shop is first, which city is first, and who is on the desk when the first lead arrives.
8. Whether the 14 CI-deselected backend failures are acceptable to carry into launch. They are suppressed,
   not fixed, and the log is careful to say so; a session that treats them as environmental is wrong.

---

## 9. What this session did not do

- Did not run any test suite; the last green evidence stands as recorded (backend 942 passed with the 14
  CI-deselected known failures, frontend 533–538 across 51–52 suites, CI green on PR #173).
- Did not change code, schema, seed or configuration.
- Did not deploy, migrate a hosted database, send email, or contact a driver or shop.
- Did not open, merge or close a pull request, and did not approve anything.
- Did not verify any claim about the hosted database's contents, because that needs an authenticated admin
  session this session did not hold.

The next session should start with §1.7 and §8.1, because whether a real shop is live changes what the
next ten days are for.
