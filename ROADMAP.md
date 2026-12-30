# Tires4Today — Canonical Build Roadmap

> **This file is the single source of truth for project scope, checkpoint order, approval gates, and approved scope changes.**
> **Every agent must read this file before starting work and update it whenever a scope change is approved.**

Repository: https://github.com/sbnem68/tires

> **Current operations note:** The historical `t4.up.railway.app` host mentioned in older
> entries below was retired. Do not use it for workflows or testing; use the currently approved
> application origin. Historical observations below are not current deployment instructions.

Tires4Today matches drivers who need tires with local partner shops and presents one all-in installed price. The intended flow runs from city-aware discovery and tire intake through real offers, lead handling, shop-confirmed quotes and bookings, completed installs, and referral reconciliation.

## 1a. Product model — binding, decided by Sam 2026-12-08

This governs every copy, screen and backend action from here on. Read it before changing the driver
flow.

1. **The driver finds the tires first.** Two or four, with descriptions, sizes, brands, condition and
   one all-in installed price. Discovery is the product. The shop is not the thing being sold; an
   available offer is.
2. **It should feel like a marketplace post, not a shop checkout.** The driver has found an available
   offer and can take it if they act. They must never feel they are buying from a shop, or filling in a
   shop's form.
3. **The request is the gate.** Nothing is promised at the point of display: no inventory, no booking,
   no appointment. Asking for more information is what opens the conversation, and it is where the
   backend begins working.
4. **Availability is confirmed after the ask, not before.** A shop may already be out of that set, or
   that size, by the time the driver asks. So the honest sequence is: driver asks, we check with the
   shop, and the driver gets either that offer confirmed or the closest alternatives. Copy must never
   imply the price and stock are locked until someone has checked.
5. **The backend exists to turn questions into visits.** The conversation is not support: it is
   operator work that ends in a confirmed visit and an install. Every lead has to be able to move from
   asked, to availability checked, to confirmed, to booked, to installed, with the shop recorded for
   the referral that pays us.
6. **Revenue comes from the shop, so shop onboarding is the supply side of the same flow.** A city with
   drivers waiting and no signed shops is the top of the call list; a signed shop with no agreed offers
   cannot receive a lead.

Practical consequences already applied: offers read as "available", not "confirmed", until someone has
checked; the driver confirmation says we are checking options and will come back with confirmed all-in
options.

## 2. How Every Agent Must Use This File

Before coding, every agent must:

1. Read `ROADMAP.md`, `CHECKPOINTS.md`, `AGENT_PROGRESS.md`, `README.md`, and recent commits.
2. Identify the current approved checkpoint and its exact remaining work.
3. Audit completed work and provide evidence before changing anything.
4. Never repeat or rebuild completed work.
5. Never begin a later checkpoint without Sam's explicit approval.
6. Never add features outside the current checkpoint.
7. Record every approved scope change, upgrade, or essential deviation in the Change Log.
8. Update `AGENT_PROGRESS.md` after every meaningful task.
9. Commit and push frequently.
10. Before a session ends or approaches a usage limit, commit all work and push a timestamped backup branch.

## 3. Build Method

- Build in approved checkpoints; do not build the entire system at once.
- Complete one checkpoint, test it, provide a preview or screenshots, and wait for Sam's approval before proceeding.
- At the end of every checkpoint, report:
  1. What was built.
  2. What was tested.
  3. Screenshots or a live preview link.
  4. Test results.
  5. Known limitations.
  6. The next checkpoint plan.

## 4. Current Status Table

| Checkpoint | Scope | Status |
|---|---|---|
| 0 | Project setup and architecture | Approved with conditions; deployment remains on hold |
| 1 | City-aware landing pages | Approved |
| 2 | Tire Match Wizard — Steps 1 and 2 | Approved for development only; merged to main by the recovery merge; still no launch or deployment authorization |
| 3 | Wheel-Size widget and manual tire-size entry | Approved 2026-12-08; live widget blocked on Wheel-Size domain authorization |
| 4 | Preferences and lead intent | Approved 2026-12-08 |
| 5 | Shop and offer database | Approved 2026-12-08; demo partner and demo offers only |
| 6 | Offer matching and display | Approved 2026-12-08; display only until Checkpoint 7 |
| 7 | Lead capture and operator alert | Approved 2026-12-08, conditional on driver conversion and shop onboarding framing |
| 8 | Lead routing and shop workflow | Approved 2026-12-08; built and merged |
| 9 | Quote card and booking | Approved 2026-12-13; built and merged: the quote card behind a token, 72-hour expiry, acceptance, booking and the visit outcome, with the vehicle named on the quote after the audit |
| 10 | Install and referral reconciliation | Approved 2026-12-13; built and merged: an install and the shop's referral term are recorded on "came", the receipt reports owed and paid, and the audit added the payment-status route, the Friday reconciliation view and the weekly statement generator |
| 11 | Admin dashboard polish | Approved 2026-12-13; built and merged: the operator's Today, the funnel, accounts, the shop screen and the shop's first ten minutes, plus the referrals and locations views and the expansion gate the audit added |
| 12 | Toronto multi-city test | Built and merged (PR #56): Toronto Tire Centre and its four demo offers, a separate intake link per city, and a suite proving the cities never mix; awaiting Sam's approval, and the staging seed and browser walk are outstanding |
| 13 | WordPress embed and deployment | Embed built and merged (PR #57); deployment - production host, custom domain, separate production database, live WordPress test, production lead flow - blocked on Sam's explicit approval. A Railway staging host serves `main`, production traffic not approved |
| 14 | Final end-to-end test | Not started |

**Current checkpoint:** Checkpoints 3, 4, 5, 6 and 7 are approved on 2026-12-08, and Checkpoint 8 on the same day (its own table row above records the review). Checkpoint 7 was approved with a condition: "approved as long as it is logical and high converting to the user(driver) towards discovery of the data the project intuitively puts in front of the user. also keep into consideration onboarding of the shops is where the revenue and reason for the flow comes". Checkpoint 2 remains approved for development only. Checkpoints 9, 10 and 11 are approved on 2026-12-13, after an audit that closed their gaps and a green CI run; their contents are measured in section 12 and in `AGENT_LOG.md`. Checkpoint 12 is built and merged (PR #56) and awaits Sam's approval, with its staging seed and browser walk still outstanding. Checkpoint 13's embed half is built and merged (PR #57); its deployment half is blocked on Sam's explicit approval and `docs/CHECKPOINT_13_DEPLOYMENT.md` is the runbook for it. What is actually on `main` is measured in section 12 and in `AGENT_LOG.md`, which wins for "what is happening right now". No production launch is authorized.

## 5. Global Build Rules

1. Complete one checkpoint at a time.
2. Do not begin the next checkpoint until Sam approves the current one.
3. Provide a live preview or screenshots after every checkpoint.
4. Provide test results after every checkpoint.
5. Do not add features outside the current checkpoint.
6. Do not use fake inventory.
7. Do not display inactive or expired offers.
8. Do not promise appointments before shop confirmation.
9. Do not claim shop organic leads as Tires4Today referrals.
10. Keep the admin dashboard mobile-friendly.
11. Keep the public intake form under two minutes.
12. Make every city launchable without rebuilding the app.
13. Make every shop launchable without rebuilding the app.
14. Preserve all attribution data.
15. Build for production, not for a demo.
16. Never store, request, repeat, or commit secrets, API keys, tokens, passwords, or database URLs.
17. Use versioned migrations. Never overwrite or delete prior migration history.
18. Do not deploy to Railway or Vercel without explicit approval.

## 6. Checkpoints 0 Through 14

Every checkpoint below has a defined goal, deliverables, exclusions, tests, approval gate, and status. The current status is governed by Section 4; do not infer approval from code being present or tests passing.

### Checkpoint 0 — Project Setup and Architecture

**Goal:** Establish the foundation without building user-facing features.

**Deliverables**

1. Create the project repository.
2. Choose and document the stack: Next.js or React, Tailwind CSS, PostgreSQL, and a Railway or Vercel deployment plan.
3. Create database schema for shops, shop offers, leads, quotes, and installs.
4. Create an environment-variable template.
5. Create a basic project README.
6. Create a staging environment.
7. Confirm the project runs locally and deploys successfully, subject to the deployment hold below.

**Do not build:** Intake form, offers, admin dashboard, or notifications.

**Test criteria**

- Project runs locally.
- Database connects successfully.
- Database migrations run successfully.
- Project deploys to Railway or Vercel and the staging URL loads without errors when deployment is explicitly approved.
- Environment variables are documented without exposing their values.

**Approval gate:** Sam approves architecture, stack, database schema, and deployment setup.

**Current status:** Approved with conditions. Railway/Vercel deployment remains outstanding and on hold until explicitly approved.

### Checkpoint 1 — City-Aware Landing Pages

**Goal:** Build the public Tire Match landing page and city routing.

**Deliverables**

1. Tires4Today landing page.
2. City-aware routes: `/ottawa`, `/toronto`, and `/hamilton`.
3. Hero, How It Works, FAQ, and footer sections.
4. Capture URL parameters: `city`, `source`, `campaign`, `shop`, `package`, `price`, `utm_source`, `utm_medium`, and `utm_campaign`.
5. Preserve attribution parameters in browser storage and navigation.
6. Mobile-first layout and page-level SEO controls.

Ottawa live-state copy:

- Heading: **Winter Tires Installed in Ottawa**
- Supporting line: **Real All-In Prices. Same-Week Booking.**
- Primary action: **Find My Tire Match**
- Trust line: **No cost to request a quote. All-in pricing includes tires, mounting, balancing, disposal, and taxes.**

**Do not build:** Later wizard steps, wheel-size widget, offers, lead capture, admin tools, notifications, quotes, bookings, or reconciliation.

**Test criteria**

- `/ottawa`, `/toronto`, and `/hamilton` load correctly.
- City name changes dynamically.
- URL parameters are captured and preserved.
- Page works on mobile and loads without console errors.
- No fake prices or fake shop names are displayed.

**Approval gate:** Sam approves city pages, layout, copy, and URL parameter capture.

**Current status:** Approved.

### Checkpoint 2 — Tire Match Wizard, Steps 1 and 2

**Goal:** Build the first two steps of the intake wizard.

**Deliverables**

1. Step 1: city and location.
2. Step 2: need selection.
3. Progress indicator and back navigation.
4. Save partial progress in browser storage.
5. Mobile-first wizard.

**Step 1 fields:** City dropdown, optional postal code, and travel radius.

**Step 2 options:** Buy 2 tires; Buy 4 tires; winter tire changeover; tire repair or inspection; and “I'm not sure — help me choose.”

**Routing logic**

- Buy 2 and Buy 4 continue toward vehicle and tire-size selection.
- Winter changeover asks whether new tires are also needed.
- Repair asks for a short issue description.
- “I'm not sure” continues through the eventual intake and marks the lead as guidance needed; do not build those later steps in this checkpoint.

**Do not build:** Vehicle/tire-size entry, preferences, matching, offers, contact capture, lead creation, notifications, or later wizard screens.

**Test criteria**

- City can be selected manually and is preselected when URL contains `city=ottawa`.
- Forward/back navigation preserves selections.
- Each need type resolves to the correct next-step intent.
- Wizard works on mobile.
- Answers persist after refresh without being sent to the server.

**Approval gate:** Sam approves Steps 1 and 2.

**Current status:** Approved for development only, then carried into `main` by the 2026-12-08 recovery merge (`db315c0`). Closeout code was tested at `b721fe4`; evidence and documented development limitations are at `c05f0c7`. No approval tag, deployment or public launch exists.

**Strict city precedence (required fix, see Change Log):** (1) valid listed URL city, (2) saved wizard progress, (3) nothing selected. The city chosen elsewhere on the site or on an earlier visit is never used. A URL city is applied once per browser session. A URL city that replaces a different saved city returns the driver to Step 1 and keeps all other answers. The original attribution record is never overwritten.

**No analytics (required fix, see Change Log):** the application loads no analytics, tracking, session recording or third-party scripts.

### Checkpoint 3 — Wheel-Size Widget and Manual Tire-Size Entry

**Goal:** Build the vehicle and tire-size step.

**Deliverables**

1. Step 3 for vehicle and tire size.
2. Embed the Wheel-Size.com widget.
3. Style the widget to match Tires4Today.
4. Always offer manual tire-size entry.
5. Capture make, model, year, optional trim, tire size, tire type, and optional current tire condition.
6. Apply loose tire-size validation and ensure the widget works on mobile.

**Widget integration**

```html
<h3>
  <a title="Wheel fitment and tire size guide and knowledge base" href="https://www.wheel-size.com">
    Wheel-Size.com
  </a>
</h3>
<div id="ws-widget-1e474a"></div>
<script src="//services.wheel-size.com/code/ws-widget.js"></script>
<script>
  var widget = WheelSizeWidgets.create('#ws-widget-1e474a', {
    uuid: '1e474a81e41347ceb320b2556ee93ba9',
    type: 'finder-v2',
    width: '100%'
  });
</script>
```

Tire types: Winter, All-season, Summer, Performance, Unknown. Conditions: New, Good, Worn, Damaged, Unknown.

**Do not build:** Preference/urgency steps, offers, lead capture, notifications, or later workflow.

**Test criteria**

- Widget loads and is usable on mobile.
- Manual entry works for `205/55R16` and `225/65R17`.
- Driver can proceed without using the widget.
- Widget and manual selections save correctly.
- No console errors.

**Approval gate:** Sam approves the Wheel-Size widget integration and manual entry.

**Current status:** Merged to `main` and verified locally (2026-12-09): manual entry, the exact embed, validation, and the handoff to Step 4. **Attribution, changed 2026-12-09 (AG-0050) at Sam's request:** the credit to Wheel-Size stays, but it is no longer a headline. The `<h3>` wrapper was replaced by a 14px credit line directly beneath the widget ("Size data by Wheel-Size.com"); the anchor text, `href` and `title` are unchanged. This is as far as the free tier allows: the terms make a visible link mandatory (section 3.1 - beside the widget, 14px minimum, standard anchor, no `nofollow`) and treat hiding or de-emphasising it as a violation (section 3.2). Removing the link outright requires the Professional plan ($399/year), where attribution is "Not Required"; that is a purchase decision, not a code change. The live widget and app-side selection capture remain blocked; the [vendor terms](https://services.wheel-size.com/terms-of-usage/) list the event system as Professional, limit free use to public sites, and restrict storage and copying of vendor data. Confirm the approved widget's entitlement, review environment and permission to persist a confirmed selection before integrating. An alternate lookup/manual-entry flow requires Sam's agreement and is not counted as a pass.

### Checkpoint 4 — Preferences and Lead Intent

**Goal:** Build the preference and urgency steps.

**Deliverables**

1. Step 4: preferences.
2. Capture priority, budget, and urgency.
3. Add validation and persist selections.

**Options**

- Priority: Lowest price, Known brand, Quality used option, Fastest appointment, Best value.
- Budget: Under $400, $400–$600, $600–$800, $800–$1,000, Over $1,000, Not sure.
- Urgency: Today, Tomorrow, This week, Next week, Flexible.

**Do not build:** Offer matching/display, contact capture, lead submission, operator workflows, or later steps.

**Test criteria**

- Driver can select priority, budget, and urgency.
- Selections persist when navigating backward.
- Form works on mobile.

**Approval gate:** Sam approves the preferences step.

**Current status:** Approved 2026-12-08. Built on `main` (2026-12-09). Step 4 captures priority, budget and urgency, requires all three, persists them in browser storage only, and hands off to Step 5.

### Checkpoint 5 — Shop and Offer Database

**Goal:** Build the backend that stores shops and real offers.

**Deliverables**

1. Shop and offer data models.
2. ABC Auto as a test shop and four test offers, clearly marked as demo data in staging.
3. Admin interfaces to add, edit, pause, and reactivate shops.
4. Admin interfaces to add, edit, activate, deactivate, and expire offers.
5. Enforce that only active, valid offers are eligible for display.

**ABC Auto test data**

- Shop: ABC Auto; city: Ottawa; status: Active for staging tests only (`is_demo=true`); used tires: yes; capacity: six cars per day; top sizes: 205/55R16, 215/60R16, 225/65R17. Never treat this test status as a real production partner.
- Two Toyo tires installed: $260 all-in.
- Two Bridgestone tires installed: $340 all-in.
- Four Sumitomo tires installed: $390 all-in.
- Four Goodyear tires installed: $570 all-in.
- Every price includes tires, mounting, balancing, disposal, and taxes.

**Do not build:** Treat demo data as a real partner or production inventory; build public matching, lead routing, quotes, bookings, or reconciliation.

**Test criteria**

- ABC Auto and its four offers are visible in the appropriate staging/admin panels.
- Offers can be edited, deactivated, and expired.
- Deactivated and expired offers are not publicly displayed.
- Admin can add a shop and an offer.

**Approval gate:** Sam approves the shop and offer database.

**Current status:** Approved 2026-12-08. The offer pipeline, publish and pause rules, admin API (bearer token, fail closed) and admin page exist; `python seed.py --with-demo-offers` adds ABC Auto and its four offers as `is_demo`, staging only. Real admin sign-in is still pending, so the admin page is token-gated rather than account-based.

### Checkpoint 6 — Offer Matching and Display

**Goal:** Build the offer-matching engine and public offer cards.

**Deliverables**

1. Match on city, tire size, package, tire type, budget, urgency, service area, install capacity, and shop status.
2. Build offer cards that show all-in price and installation city.
3. Show only active, valid offers.
4. Prioritize a shop-specific offer when a driver arrives through a shop-specific link.
5. Show a no-match state and a Request This Offer action.

**Offer card content**

```text
Set of 4 — Goodyear
205/55R16
$570 all-in
Includes: 4 tires, mounting, balancing, disposal, and taxes
ABC Auto — Ottawa
Same-day or next-day appointment available
[Request This Offer]
```

**No-match copy**

> No exact match for [Tire Size] right now.
>
> We can still check nearby sizes and partner-shop inventory. Submit your request and we'll text you available options.

**Do not build:** Fake inventory, inactive/expired offers, lead creation or operator workflow (Checkpoint 7 onward), or unconfirmed appointment promises.

**Test criteria**

- Driver selecting 205/55R16 and four winter tires sees the Goodyear offer.
- Driver selecting two tires sees Toyo and Bridgestone offers.
- An unavailable size shows the no-match state.
- `shop=abc-auto` prioritizes ABC Auto; a general Ottawa ad shows available Ottawa offers.
- No inactive, expired, or fake offers appear.

**Approval gate:** Sam approves offer matching and public offer display.

**Current status:** Approved 2026-12-08. Step 5 shows cards from the public matcher with exact size, package, city, tire type, condition and budget cap; no-match state included. The Request This Offer action is deliberately absent until Checkpoint 7 can create a lead.

### Checkpoint 7 — Lead Capture and Operator Alert

**Goal:** Build the final intake step and lead creation.

**Deliverables**

1. Step 6: contact and submit.
2. Create lead records and store attribution.
3. Send driver confirmation and operator alert.
4. Create an admin lead view.

**Contact fields:** Required first name and mobile phone; optional email; preferred contact method (Text or Call); required consent checkbox (“I agree to be contacted about my tire request.”); optional notes.

**Attribution fields:** City, source, campaign, shop, package, price, UTM source/medium/campaign, referrer URL, landing URL, tire size, vehicle details, and selected offer.

**Driver confirmation**

> Thanks, [First Name]. Your Tire Match request has been received.
>
> We're checking available options for: [Vehicle], [Tire Size], [City].
>
> We'll text you shortly with available all-in installed options.

**Operator alert fields:** Lead name and phone, city, vehicle, tire size, need, budget, urgency, source, selected offer, and dashboard link. Example values in templates must remain sample copy, never customer data.

**Do not build:** Shop routing/confirmation, quotes, appointment booking, install reconciliation, or referral payments.

**Test criteria**

- Complete lead submission works and phone validation is applied.
- Consent is required.
- Lead appears in admin and all attribution fields are saved.
- Driver confirmation and operator alert are sent through the approved email-first setup.
- Refreshing after submit does not create a duplicate lead.

**Approval gate:** Sam approves lead capture and operator alerts.

**Current status:** Approved 2026-12-08, conditional on the flow staying logical and high-converting for
the driver and on keeping shop onboarding, the revenue reason for the flow, in view. Step 6 collects first name, mobile
phone, optional email, preferred contact method, required consent and optional notes, then creates one
lead with full attribution. The driver sees the approved confirmation copy; the operator gets an alert
email with the dashboard deep link. Email transport is chosen by environment so nothing sends by
accident (`smtp`, `console`, `none`). The admin lead inbox at `/admin/leads` is read-only and token-gated.
A stable idempotency key per page load means a retry, double tap or refresh returns the same lead
instead of creating a second one. The coming-soon "Register interest" form is also real: it records a
city, one contact detail, consent and attribution in `interest_registrations`, never a lead, never a
shop contact, and it de-duplicates so repeated taps cannot inflate demand. `GET /api/admin/interest`
returns `demand_by_city`, which is the shop-onboarding signal: it ranks the cities where drivers are
waiting, so shop calls are aimed where demand already exists. No routing, quotes, bookings or installs
were built.

### Checkpoint 8 — Lead Routing and Shop Workflow

**Goal:** Build the operator workflow for routing leads to shops.

**Deliverables**

1. Routing logic and operator shop assignment.
2. Shop alert and shop confirmation recording.
3. Quote creation and acceptance tracking.
4. Appointment booking after shop confirmation.
5. Lead status tracking: New, Matched, Quoted, Booked, Completed, Lost, Needs Operator Review.

**Routing priority:** (1) shop-specific link, (2) driver-selected offer, (3) best available shop match, (4) operator review.

**Shop alert content:** Shop name, package type, brand tier, tire size, budget, urgency; ask the shop to confirm availability, all-in installed price, and best appointment time; sign as Sam from Tires4Today.

**Do not build:** Bookings before shop confirmation, install/referral reconciliation, or payment processing.

**Test criteria**

- Operator can assign ABC Auto, send an alert, and record confirmation.
- Operator can create a quote, mark it accepted, and book an appointment.
- Lead status updates correctly.
- Booking is impossible until shop confirmation is recorded.

**Approval gate:** Sam approved on 2026-12-08 (one word: "approved"), after the Checkpoint 7 close-out
and the shop master list were reviewed.

**Current status:** Started 2026-12-08. First slice (prospect intake) is built: `backend/prospects.py`
previews and imports a real shop list into `prospects` with per-row reasons, duplicate detection by
business name or phone per city, and call-stage mapping, then reports the onboarding order -
prospects beside the drivers waiting in each city, so a city with demand and no shops sorts first.
`POST /api/admin/prospects/import` previews by default and saves only with `confirm=true`;
`GET /api/admin/prospects` is read-only. The `/admin/prospects` page runs the same import in the
browser: file picker, preview report, confirm, the onboarding order (drivers waiting with no shops
first), and the call list with dialable phone numbers. A call is recorded from the list itself (not called,
called, interested, declined) and a shop that says yes is marked signed, which creates the partner
record as `onboarding` - never active, never public, no driver contacted. Routing, shop alerts, quotes, booking and lead status
transitions are not built yet. The product model in section 1a is now recorded as binding and the
driver copy follows it: offers read as "available offers", the results step says they are posted
offers rather than locked stock that we confirm with the shop when asked, the card action is "Ask
about this offer" with a line saying the ask lets us check it and reply with it or the closest
alternatives, and the driver confirmation message adds the alternatives sentence. Routing, shop
alerts, quotes, booking and lead status transitions are still not built. Second slice (the
availability conversation) is built in `backend/routing.py`: the operator sees which agreed offers can
answer a request - exact matches first, then near misses with the difference spelled out - and chooses
a shop, or lets the cheapest match be chosen; the ask is a private message to the shop naming the set,
size, budget and timing and asking for availability, the all-in price and an appointment time, with no
driver name, phone or email in it; a phone call counts as asked; and the answer is recorded as still
available (price required), a different set (what changed required), gone, or no answer. Nothing is
bookable until a confirmation is recorded, and `booking_blocked` states why when it is not. A shop
that has signed may agree offers before it launches, because agreeing a price and being visible to
drivers are two separate gates. Quotes, booking and lead status transitions beyond `matched` are still
not built.

Third slice (the operator screen) is built: opening a lead at `/admin/leads?lead=<id>` shows the
availability panel - the offers that can answer it (exact matches first, near misses with the
difference written out, and whether the shop has an email), a button per shop to choose it, "Send
request to shop" or "Mark asked by phone", and four answer buttons with price, appointment and note
fields. The header never says booked: it either says availability confirmed with the time, or states
what is blocking the booking. Recording is disabled until the shop has been asked, and the panel lists
the conversation so the operator can see what already happened.

Fourth and fifth slices (the quote, then the driver's page): `backend/quotes.py` prices a quote from
a recorded confirmation - an operator override allowed and written to the event trail - gives it 72
hours, supersedes any earlier live quote, and refuses a request with no tire size or no pair/set. The
booking is refused without a confirmation, again without an accepted quote, again on an expired quote,
and again for a past appointment. The operator runs both from `LeadQuotePanel` on `/admin/leads`. The
driver's side is `/q/{token}`: the set, the all-in price, the shop and its address, the appointment and
the hours left, and one "Accept this quote". The token is the only credential, the public payload is an
allow-list that carries no contact detail and no pipeline field, and the page is `noindex`.
`POST /api/public/quotes/{token}/accept` is the single approved exception to a read-only public API: it
moves one `sent` quote to `accepted`, is idempotent, refuses an expired or superseded quote, and books
nothing. Following section 1a, the page never implies a hold, a booking or a checkout: the shop
confirmed the set and the price, nothing has been paid, and the driver pays the shop in person. The
notification that carries the link is email-only and goes to the address the driver already gave: the
message is built from the shop's confirmation, renders times in the city's own zone, quotes the link but
never logs or stores it in the event trail, and treats a failed delivery as a reason to read the link out
rather than a reason to claim it was sent. SMS remains unbuilt.

**Offer photographs (started 2026-12-09).** Sam's call: images are the largest conversion lever, so a shop
is asked for 3 to 11 pictures of the actual set and the driver sees them while deciding. `backend/photos.py`
holds the rules - a file is decoded before it is stored (a renamed executable is refused), re-encoded so no
EXIF or GPS survives, capped at a 1600px long edge, bounded to 11 per offer with no duplicates and
positions always 1..n, and fewer than 3 is reported as "needs more" rather than refused. The bytes live in
the row (`offer_photos`, migration `0004`) because the app has no durable volume where it is deployed; the
public route serves them with an immutable cache header and a digest ETag, and a picture stops being
reachable the moment its offer does. The public offer payload and the quote payload both carry the strip,
so the driver sees the shop's own pictures of the exact set before the ask and again before accepting.

**The driver's half of the pictures (2026-12-09).** The strip is a strip, not decoration: `OfferPhotos`
shows the shop's pictures in the shop's order under the brand line on every offer card and again on
`/q/{token}`, says how many there are ("3 pictures from the shop. Tap one to look closer."), and opens one
full-screen with arrow keys, Escape and a counter, portalled to the body so a card's own layout cannot
trap it. A shop that has sent no pictures gets no strip at all rather than a placeholder that would read as
a broken image, and nothing in the block claims stock, a hold or a booking - the pictures are what the shop
sent, and availability is still confirmed after the ask. On the operator's side, the offers screen carries
an uploader: count against the 3 to 11 the shops are asked for, an explicit prompt below three, a caption
field, reordering by arrow so position 1 is the picture a driver sees first, and removal. The staging
scenario draws three pictures per demo offer with Pillow and puts them through the same decode-and-re-encode
as a real upload, so a walkthrough now shows galleries instead of empty cards.

**Two gates, not one.** Checkpoint 8 made the difference explicit: `offers.evaluate_offer` asks
whether a signed partner may hold an agreed price, while `for_public=True` - used by the public
results and by `why_not_public` - asks whether a driver may see it. An `onboarding` shop with agreed
offers is routable and unaskable-by-nobody-public: it can be asked about a driver's request and can
never appear in results until it is `active`, its city is live and its offers pass the public query.

### Checkpoint 9 — Quote Card and Booking

**Goal:** Build the customer quote and booking flow.

**Deliverables**

1. Quote generator and 72-hour expiry.
2. Customer quote-acceptance flow and appointment booking.
3. Counter contact name and booking trail.

**Quote content:** Shop and address, vehicle, tire size, package, brand, condition, all-in price, included tires/services/taxes, confirmed appointment day/time, counter contact, expiration date/time, and an acceptance instruction.

Example closing copy: “Quote valid until [Date and Time]. Reply YES to lock it in, or tell me a different day.”

**Do not build:** Install completion, referral-fee reconciliation, weekly statements, or payment tracking.

**Test criteria**

- Quote generates correctly and includes all-in pricing.
- Quote expires after 72 hours; expired quotes cannot be accepted.
- Customer can accept, appointment is saved, counter contact is stored, and booking trail is retained.

**Approval gate:** Sam approves the quote and booking flow.

**Current status:** Approved 2026-12-13; built and merged, and green in CI.

### Checkpoint 10 — Install and Referral Reconciliation

**Goal:** Build the completed-install and payment workflow.

**Deliverables**

1. Install record and referral-fee calculation.
2. Payment-status tracking: Pending, Paid, Disputed.
3. Friday reconciliation view and weekly statement generator.
4. Operator actions to mark installs complete and referral fees paid.

**Default referral fees:** $45 per completed set of four; $22.50 per completed pair.

**Weekly statement:** Identify the shop and week, list referred installs completed during that week, show the referral fee, and provide the approved payment instructions and a short closing.

**Do not build:** Count inquiries, quotes, tentative appointments, demo installs, or shop-organic leads as referral installs.

**Test criteria**

- Operator can mark an install complete.
- Referral fee, payment status, statement, and reconciliation totals are correct.
- Only Tires4Today-referred installs appear; shop-organic leads are excluded.

**Approval gate:** Sam approves install and reconciliation workflow.

**Current status:** Approved 2026-12-13; built and merged, and green in CI.

### Checkpoint 11 — Admin Dashboard Polish

**Goal:** Make the operator dashboard production-ready.

**Deliverables**

1. Dashboard home and lead pipeline.
2. Shop, offer, quote, booking, and reconciliation panels.
3. Filters, search, and mobile-friendly layout.
4. Location management and expansion-readiness view per the Location Directory Addendum.

**Dashboard views:** New, matched, quoted, booked, completed, lost, and review-needed leads; active and paused shops; active and expired offers; pending payments; paid referrals.

**Do not build:** Public customer-data access or automatic city launches.

**Test criteria**

- Dashboard loads and is usable on a phone.
- Operator can quickly find a lead and filter by city, status, and shop.
- Weekly totals are visible.
- Customer data is not exposed publicly.

**Approval gate:** Sam approves the admin dashboard.

**Current status:** Approved 2026-12-13; built and merged, and green in CI.

### Checkpoint 12 — Toronto Multi-City Test

**Goal:** Prove the system works for a second city without rebuilding.

**Deliverables**

1. Add a hypothetical Toronto test shop and four test offers in staging.
2. Create `/toronto` city page and a Toronto-specific intake link.
3. Test the full lead flow for Toronto and keep Ottawa and Toronto records separate.

**Toronto test data:** Toronto Tire Centre; two Sailun tires installed $240 all-in; two Michelin tires $360 all-in; four Laufenn tires $420 all-in; four Continental tires $620 all-in. Keep all hypothetical data clearly marked as staging/demo.

**Do not build:** Production launch, WordPress integration, or unapproved real partner/inventory claims.

**Test criteria**

- `/toronto` loads correctly.
- Toronto drivers see only eligible Toronto offers; Ottawa drivers see Ottawa offers.
- Toronto leads do not route to ABC Auto, and Ottawa leads do not route to Toronto shops.
- City attribution is saved and admin can filter by city.

**Approval gate:** Sam approves multi-city functionality.

**Current status:** Built; awaiting Sam's approval. Toronto Tire Centre and its four offers are seeded as demo data, both demo shops hold separate intake links, and the multi-city separation is covered by `backend/tests/test_checkpoint12_toronto.py`. The staging seed has not been run against a hosted database.

### Checkpoint 13 — WordPress Embed and Deployment

**Goal:** Make the approved system deployable and embeddable.

**Deliverables**

1. Production deployment to the approved host and custom domain.
2. Production database.
3. WordPress iframe and shortcode options.
4. Test embed on a WordPress page and test the production lead flow.

Example iframe:

```html
<iframe
  src="https://tires4today.ca/tire-match?city=ottawa"
  width="100%"
  height="900"
  style="border:0; border-radius:12px;"
  loading="lazy"
></iframe>
```

Example shortcode: `[tires4today_tire_match city="ottawa"]`

**Do not build:** Any deployment or production data migration without explicit approval. Staging data must never enter public production results.

**Test criteria**

- Approved production site and custom domain load.
- Production database is ready and separate from staging.
- Lead submission and operator alert work in production.
- WordPress iframe and shortcode work.
- No staging data appears in production.

**Approval gate:** Sam approves production deployment and WordPress integration.

**Current status:** The embed half is built - a WordPress plugin providing `[tires4today_tire_match]` with the production address fixed in code, a plain-iframe alternative, and six source tests pinning the shortcode name, escaping, slug validation and frame attributes. The deployment half - production host, custom domain, separate production database, live WordPress test and production lead flow - has not been run and remains on hold until Sam's explicit approval. The runbook is `docs/CHECKPOINT_13_DEPLOYMENT.md`.

### Checkpoint 14 — Final End-to-End Test

**Goal:** Test the complete business flow from ad click to paid referral.

**Deliverables**

- Run and record the full business-flow test below.
- Confirm the flow needs no manual database edits and meets every final acceptance criterion.

**Test scenario**

1. Driver clicks the Ottawa Kijiji ad.
2. Driver lands on `/ottawa`.
3. Driver selects Ottawa.
4. Driver selects Buy 4 tires.
5. Driver uses the Wheel-Size widget or manually enters 205/55R16.
6. Driver selects winter tires.
7. Driver selects a budget under $600.
8. Driver selects This week.
9. Driver sees the ABC Auto Goodyear offer at $570 all-in.
10. Driver requests the offer.
11. Driver enters name and phone.
12. Lead is created.
13. Operator receives an alert.
14. Operator routes the lead to ABC Auto.
15. ABC Auto confirms $570 all-in and Saturday at 10:00 AM.
16. Operator sends the quote.
17. Driver accepts.
18. Appointment is booked.
19. Install is marked complete.
20. Referral fee is calculated.
21. Weekly statement is generated.
22. Payment is marked paid.

**Do not build:** New features during final acceptance; fix only in-scope defects through the approved change process.

**Test criteria**

- Full flow works without manual database edits.
- No fake data is displayed.
- No appointment is promised before shop confirmation.
- Shop-organic leads are not counted as Tires4Today referrals.
- Attribution is preserved.
- Quote expires after 72 hours and referral fee is correct.
- Admin is usable on a phone.
- Ottawa and Toronto are separated.
- WordPress embed and approved production deployment work.

**Approval gate:** Sam approves the system for live use.

**Current status:** Not started.

## 7. Location Directory Addendum

### Purpose

Keep these concepts separate:

1. **City:** driver's selected location and shop's physical location.
2. **Market group:** prospecting/reporting group containing one or more cities.
3. **Toronto subarea:** North York, Scarborough, or Etobicoke.
4. **Prospect:** shop we may call.
5. **Active partner:** onboarded shop approved to receive referrals.
6. **Live offer:** published, current offer belonging to an active partner.

**A prospect count must never become a public partner count.**

### A. Seed the Location Directory

| Tier | Priority | Market group | Cities / subareas | Province | Planning prospects |
|---|---:|---|---|---|---:|
| 1 | 1 | Ottawa | Ottawa, Cornwall | Ontario | 21 |
| 1 | 2 | Gatineau | Gatineau | Quebec | 4 |
| 2 | 3 | Burlington corridor | Burlington, Hamilton, Oakville, Milton, Halton Hills, Brantford, Caledon | Ontario | 47 |
| 2 | 4 | Toronto | Toronto; subareas: North York, Scarborough, Etobicoke | Ontario | 57 |
| 2 | 5 | Mississauga–Brampton | Mississauga, Brampton | Ontario | 30 |
| 2 | 6 | York Region | Vaughan, Markham, Richmond Hill, Newmarket | Ontario | 34 |
| 3 | 7 | Waterloo–Wellington | Kitchener, Waterloo, Cambridge, Guelph | Ontario | 42 |
| 3 | 8 | London | London, Sarnia, St. Thomas, Woodstock | Ontario | 13 |
| 3 | 9 | Niagara | St. Catharines, Niagara Falls, Welland | Ontario | 25 |
| 3 | 10 | Windsor | Windsor, Chatham, Simcoe | Ontario | 16 |
| 4 | 11 | Barrie–Peterborough planning group | Barrie, Peterborough, Orillia, Lindsay | Ontario | 18 |
| 4 | 12 | Kingston | Kingston, Belleville | Ontario | 4 |
| 4 | 13 | Durham | Oshawa, Whitby, Pickering, Ajax | Ontario | 32 |
| 4 | 14 | Sudbury | Sudbury, Thunder Bay, North Bay, Sault Ste. Marie | Ontario | 5 |

Expected totals: **14 market groups, 45 cities, 3 Toronto subareas, and 348 planning prospects.**

The brief named 28 cities. The other 17 markets in the table above arrived with the Overture shop
import of 2026-11-18, which placed 1,500 prospects in 44 of the 45 cities. They were created in the
hosted database first and are now carried in `backend/seed_data.py`, so a fresh environment reproduces
production. Every one of them is `planned` and unlisted: the driver-facing launch set is unchanged, and
the only thing that moved is which group a prospect belongs to. Planning counts still total 348 because
they describe the brief, not the import - `prospects` holds 1,500 rows and the two numbers are not
supposed to agree.

These are supplied planning counts, not verified business listings. Do not create 348 fictional shop or prospect records from them.

### B. Database Structure

`market_groups`:

- `id`, `name`, `slug`, `tier`, `priority_order`, `planning_prospect_count`, `count_source`, nullable `count_verified_at`, `notes`.

`cities`:

- `id`, `market_group_id`, `name`, `slug`, `province_code`, `country_code`, `timezone`, `default_locale`, `supported_locales`, `launch_status`, `public_listing_enabled`, `launched_at`, `created_at`, `updated_at`.
- Launch statuses: `planned`, `onboarding`, `live`, `paused`.

`location_subareas`:

- `id`, `city_id`, `name`, `slug`, `aliases`.
- North York, Scarborough, and Etobicoke belong to Toronto; they are not additional launch cities.

Document these foreign keys: `shops.city_id`, `prospects.city_id`, `leads.requested_city_id`, and `offers.shop_id`. An offer's installation city is derived from its shop.

Keep distinct: driver location, requested search city, selected shop location, and original landing-page city. Changing the search city must not erase original attribution.

### C. Initial Launch State

- Seed all cities as `planned`; Ottawa may be `onboarding` for an explicitly approved initial pilot.
- Do not mark Ottawa live just because ABC Auto exists as demo data.
- ABC Auto is hypothetical/testing until Sam approves real operating details.
- Demo shops, offers, leads, and installs must be labelled in staging, excluded from production public results, and excluded from real business metrics.
- Public launch requires Sam's approval and real active partners with publishable offers.
- Existing checkpoints may list cities for review; listing or being `onboarding` does not mean the city is live or has inventory.

### D. Public Location Selector

- Let users search for their city.
- Show live cities under **Available locations**.
- Show planned cities separately under **Coming soon — register interest**.
- For an unlaunched location, show:

  > We're not taking tire-match requests in this location yet. You can register interest, or choose an available location you're willing to visit.

- Interest registration is optional; explain its purpose; keep it separate from active quote requests; do not promise availability, notify a shop, or count it toward bookings or installs.
- Do not publish 28 near-identical live landing pages.
- Keep planned pages private or `noindex`; publish substantive city pages only after launch approval.

### E. Local Search and Routing

- Market groups are for prospecting and reporting, not proof of proximity.
- Barrie and Peterborough must not be treated as adjacent.
- A Burlington driver must not automatically receive every Hamilton, Oakville, and Milton offer.
- Toronto drivers may select North York, Scarborough, or Etobicoke.
- Version 1 supports explicit city selection and opt-in nearby cities.
- Display the installation city on every offer.
- Claim distance filtering only when coordinates and distance calculations are implemented. Otherwise label travel distance as a preference for operator review.
- Never silently reroute a shop-specific request.

### F. Expansion Gate

- Open a new city only when the previous city has at least **5 active partner shops** and at least **10 completed referred installs per week**.
- “Deals” means completed installs, not inquiries, quotes, or tentative appointments.
- Measure the most recent completed calendar week and display the measurement period.
- Do not launch automatically. Show: **“Expansion threshold met — awaiting Sam's approval.”**
- Gatineau and Kingston each have only four planning prospects. Do not silently lower the five-shop rule.
- Flag this conflict and let Sam choose: expand prospect research; approve a documented exception; or approve a defined combined-market measurement.
- Store overrides with `approved_by`, `approved_at`, `reason`, and `measurement_scope`.
- This rule controls expansion, not the first pilot. An explicitly approved initial pilot may have fewer shops.

### G. Admin Location View

Show market group, tier, priority, city, launch status, group-level planning prospect count, imported prospect count, contacted prospect count, active partner count, publishable offer count, completed installs in the last full week, expansion readiness, and launch approval status.

Keep planning counts visually distinct from actual counts.

### H. Gatineau Configuration

- Support Quebec as a separate province configuration.
- Prepare French and English content.
- Use province-specific tax and disclosure settings.
- Review privacy and consent wording separately.
- Do not copy Ontario assumptions into Gatineau.
- Do not claim Quebec launch readiness until Sam approves.

### I. Checkpoint Integration

- **Checkpoint 0:** Add market groups, cities, subareas, and foreign keys. Show proposed seed data and relationships; stop for approval.
- **Checkpoint 1:** Demonstrate live, planned, onboarding, and paused states. Verify planned locations do not imply availability; stop for approval.
- **Checkpoint 5:** Show prospects versus partners versus demo shops. Verify group counts are not duplicated across cities; stop for approval.
- **Checkpoint 6:** Test city selection, Toronto subareas, and opt-in alternatives. Verify grouping alone does not qualify a shop as nearby; stop for approval.
- **Checkpoint 12:** Demonstrate Ottawa and Toronto in staging. Verify all 45 cities and 3 subareas exist without fictional live partners or offers; stop for approval.
- **Final release:** Confirm production has only Sam-approved live locations, real approved partners, and publishable offers; stop for explicit release approval.

### J. Required Tests

1. Seed contains exactly 14 market groups and 45 cities.
2. Toronto has exactly the three supplied subareas.
3. Planning counts total 348 without duplication.
4. Rerunning seeds creates no duplicate cities or groups.
5. Group prospect totals are not treated as partner totals.
6. Planned cities do not show live inventory.
7. Changing search city preserves original campaign attribution.
8. Toronto subarea selection does not create a new city.
9. Barrie does not automatically match Peterborough shops.
10. Gatineau uses Quebec configuration.
11. Gatineau and Kingston flag the five-shop gate conflict.
12. Demo installs never satisfy expansion thresholds.
13. Expansion readiness does not automatically launch a city.
14. A new city can be configured without modifying core code.

## 8. Change Log and Scope Control

Any agent who discovers a necessary scope change, upgrade, or deviation must:

1. Stop before implementing it if it is outside the current approved checkpoint.
2. Describe the proposed change, why it is necessary, and its impact.
3. Obtain Sam's explicit approval.
4. Record the approved change in this section before or alongside implementation.
5. Reference the change in the relevant checkpoint and in `AGENT_PROGRESS.md`.

Do not silently expand scope. Do not mark a change approved without Sam's confirmation.

### 2026-12-28 — Every posted price is browsable, and the FSA label leak closes (AG-0261, AG-0262)

- Checkpoint: scope continuation of the shop-facing offer browsing and relay work; not a new checkpoint
- Type: two patches from Sam, reviewed and repaired before merge
- Proposed by: Sam, who supplied both patches and asked that each be checked against the project's scope
  and value, and that every log be updated on completion
- Reason: the results page cut the offer list to two backups, so a driver with five posted prices saw
  three — demand the shops had already priced, suppressed by the display. Separately, two shops in one
  FSA rendered the same blind label, so a driver could not tell them apart before booking; that was
  recorded at AG-0251 as leak 3 of `docs/SHOP_VALUE_MAP.md` section 4 and left for Sam as a commercial
  decision, when it was in fact a technical gap
- Impact: PR #117 merged as `405f87c` and PR #118 as `fa2f47a`. Neither carries a migration, so both
  deploys had nothing to upgrade and the hosted schema stayed at `0026`. Leak 3 is now closed in
  `docs/SHOP_VALUE_MAP.md` sections 3 and 4 by `differentiate_public_offers` in `backend/offers.py`,
  which gives distinct shops sharing a label a neutral slot letter in price order without revealing a
  name, street address or full postal code; four commercial decisions remain. Four defects were repaired
  in review before #117 merged: a seeded `confirmed_via="seed"` that `ck_shop_offers_confirmed_via`
  rejects, a slot limit that would have told a demo shop "4 of 3 sets", a duplicated label format
  string, and a "Different area" pill that fired when two shops shared an area. Backend 781 passed with
  14 deselected and frontend 451 across 45 suites at `fa2f47a`
- Status: merged on `main`. Do not re-open leak 3 or re-fix the same-FSA collision: it is closed in code,
  covered on both sides by tests, and `docs/SHOP_VALUE_MAP.md` records the closure. The remaining four
  decisions in that section are Sam's, not a later agent's to patch

### 2026-12-28 — The vehicle and CASL audience ships, and the relay goes double-blind (AG-0247 to AG-0250)

- Checkpoint: scope continuation of the shop onboarding, relay and audience work; not a new checkpoint
- Type: two patches from Sam, reviewed and repaired, then merged on his explicit instruction
- Proposed by: Sam, who supplied both patches and asked that each be made sound before it shipped; the
  merges were his words, "Merge PR #107 into main" and "Merge PR #108 into main"
- Reason: the vehicle-capture and CASL patch carried four send-blocking defects, including a CASL mailing
  address that was optional although the law requires one; the blind relay patch is what actually keeps a
  driver from bypassing the shop and a shop from bypassing the platform, so its wiring had to be right
  before it shipped rather than after
- Impact: PR #107 merged as `b6b7d3c` with migration `0024_vehicle_casl_segments`; PR #108 merged as
  `dcce3e1` with migration `0025_post_visit_checkin`. Both deploys run `alembic upgrade head`, so the
  hosted schema moved with the merges. Backend 758 passed with 14 deselected and frontend 435 across 45
  suites on `dcce3e1`, measured after both landed. The shop economics, the relay's deliberate
  `blind=False` exceptions and the leaks left as commercial decisions for Sam are written up in
  `docs/SHOP_VALUE_MAP.md`, which `AGENTS.md` now points at
- Status: merged on `main`; the open decisions in `docs/SHOP_VALUE_MAP.md` section 4 are Sam's, not a
  later agent's to patch. AG-0261 closed one of them (two shops sharing an FSA label) because it
  needed a code fix rather than a pricing call, leaving four

### 2026-12-09 — The warmest signal gets a row, and "gone" gets an answer (AG-0089)

- Checkpoint: 9 (the desk) and the relay plan, Slice A of `RELAY_AUTOMATION_PLAN.md`
- Type: Scope continuation of AG-0085's plan; the two defects are G2 and G3 in that plan's defect table
- Proposed by: Sam, in the working thread: "check the full plan for the admin dashboards and interaction
  with the users (drivers) and the shops ... make sure login is seamless", with the standing authority
  "if you discover pieces that can be added to elevate it, application is approved", then "Start slice A:
  put the recheck row on the desk and an honest gone answer"
- Reason: two promises the build made to itself in writing and did not keep. `OPERATOR_DESK.md` says a
  recheck "is the warmest thing in the funnel short of an acceptance - so call the shop before anything
  else in the queue"; `recheck_requested_at` was read only by the quote page and the lead panel, and the
  queue could not select it, so the email arrived and the request had nowhere to live. In the other
  direction, the shop's reply page told the shop "the driver gets the closest alternatives" and the
  driver's confirmation email said "we'll send the closest alternatives" - and nothing produced them
  while the chase list kept ringing a shop that had already said no.
- Impact: no migration, no route shape change, no seed change. `relay._recheck()` selects leads whose
  request has not been answered by a newer confirmation, a newer sent quote or an acceptance, and returns
  the reference, set, shop, price and minutes waited; `relay._gone()` turns a recorded "unavailable"
  answer into a desk row carrying up to three real alternatives from `routing.candidates` with the shop
  that said no filtered out, and `_awaiting_shop` now skips those leads so nobody chases a shop that has
  answered. `queue()` gains `recheck` and `gone` counts and lists, and a recheck now outranks the chase
  list in `next_action`; `desk.today()` carries both, counts them, and gives them the headline ahead of
  receipts. Frontend: a "Asked for a fresh check" section and a "The shop said gone" section on
  `AdminDeskPage`, with the alternatives, their prices and one link to act on each, plus two count tiles.
  The two copy lines were corrected to what one operator can actually keep: the shop is told "We stop
  asking about this one. No reply needed.", and the driver is told we will "come back with the closest
  alternatives we can confirm".
- Verified: backend 539 passed / 14 by-design failures locally against PostgreSQL 18 with the CI
  deselects (17 new tests in `tests/test_checkpoint9_desk_recheck.py` and
  `tests/test_checkpoint9_desk_gone.py`); frontend 282 passed across 27 suites; production build compiles.
  The no-writes contract is unchanged - no route was added.
- Status: on `build/slice-a`, awaiting PR review and merge. Merging deploys, as always.

### 2026-12-09 — The way in is an email, not a password (AG-0086)

- Checkpoint: 12 (who works the desk), continuation of AG-0048/AG-0054/AG-0055
- Type: Scope continuation, approved in the request itself
- Proposed by: Sam, in the working thread: "make sure login is seamless for admin / shops from adding an
  access portal and page that allows for fast access without password use. receiving an email link to
  enter is probably best", with the standing authority "if you discover pieces that can be added to
  elevate it, application is approved"
- Approved by: Sam, in the same message. No migration was run against Supabase and nothing was deployed
  by hand; the migration reaches the hosted database only when this branch is merged, because
  `backend/railway.json` runs `alembic upgrade head` on deploy
- Reason: the desk had exactly one key. `ADMIN_TOKEN` is one secret for everybody, it dies when anybody's
  device is lost, every `lead_event` it writes says "operator", and the shop side has no sign-in at all -
  a shop that loses its link has to phone. The product's own plans already lean on "who confirmed this",
  which a shared secret cannot answer.
- Impact: migration `0017` adds `access_links` (one-time asks, 20 minutes, token stored as SHA-256) and
  `admin_sessions` (a 12-hour session per device, revocable, cascading from `admin_users`). `backend/access.py`
  holds the four rules, `backend/access_api.py` the four public routes (`GET /state`, `POST /admin`,
  `POST /shop`, `POST /verify`), `adminauth.authenticate` now resolves a session token as well as an
  account token, and revoking an account ends its sessions in the same breath. Two new email kinds
  (`admin_signin`, `shop_link`). Frontend: `/access` (`AccessPage`), `lib/accessApi.js`, and a link from
  `AdminGate` for anyone who has no token. Answers are identical for known and unknown addresses; a
  shop is re-sent the link it already has rather than being issued a new credential; the page states when
  the deployment has no mail server instead of inviting someone to wait for a message that cannot arrive.
- Verified: backend 521 passed / 14 by-design failures locally against PostgreSQL 18 with the CI
  deselects; the no-writes contract extended deliberately (`/api/access/*` on both allow-lists, with a
  comment); frontend 279 passed across 27 suites; production build compiles.
- Status: **Deployed** (AG-0088). PR #16 merged as `ca1e8c9`; Railway applied `0017` and the host reports it
  on `/api/health`. Not merged by hand and no migration run by hand. The portal is only usable once SMTP is
  configured, and the page says so on the live host.


### 2026-12-09 — The driver can ask for a fresh check in one tap

- Checkpoint: 8 (the quote), continuation of AG-0038
- Type: Scope continuation
- Proposed by: Sam, in the working thread: "if sam checked 2 days ago and the person may be interested
  how can they request a live check because that would enhance the notion that they are interested in
  that specific"
- Approved by: Sam, in the same message; nothing deployed, no migration against Supabase
- Reason: a quote holds for 72 hours, but the number behind it was only true on the day the shop said
  it. The driver who opens it on day two is the warmest person in the funnel and the least likely to
  telephone. Without a tap, the choice was a silent expiry or a call most people do not make, and the
  interest was lost without ever being recorded.
- Impact: `leads.recheck_requested_at` (migration `0009`, nullable timestamp);
  `quotes.recheck_state()` decides whether the request is offered - more than 24 hours since the check,
  quote not accepted, no request in the last 6 hours - and says why not when it is not;
  `quotes.request_recheck()` stamps the lead, writes one `recheck_requested` event with actor `driver`,
  and alerts the desk with the set, the price, the shop and the dashboard link.
  `POST /api/public/quotes/{token}/recheck` is the fifth approved public write. `QuotePage` shows "Is
  this still the price?" with the age in hours and one button, and afterwards says we are checking. The
  desk sees `recheck` on the lead's quote state and `recheck_requested_at` on the lead list.
- Copy rule unchanged: the request asks us to confirm. It does not hold stock, book a visit or move a
  price - the shop still answers, and the answer still comes back as a fresh quote.

### 2026-12-09 — The yes can carry a time

- Checkpoint: 9 (shop side), the third item `PROPOSAL_SHOP_RELAY.md` recommended
- Type: Scope continuation
- Proposed by: the proposal's concierge idea, reframed as a structured time on the shop's answer
- Approved by: Sam, in the working thread ("ok"), under the standing instruction to use judgement and
  keep friction low for every party (nothing deployed, no migration)
- Reason: a yes with no time leaves the driver with a price and no idea when to turn up, which is the
  phone call the flow exists to remove. Asking a person at a counter to type a date into a phone is
  friction, so the page offers four chips and requires none.
- Impact: `shop_reply.WINDOWS`, `offered_windows()` (past windows are not offered), `resolve_window()`
  (a chip becomes a real date at the moment it is tapped) and `window_label()`; `record` accepts an
  optional `window`, refuses one that has passed and refuses one attached to anything but a yes;
  `routing.record_answer` keeps `window` and `window_label` on the confirmation, so `quotes.create`
  copies `appointment_at` exactly as it already did and the driver's email and `QuotePage` print the
  date. `public_state` exposes the offered windows and the saved label.
- Copy rule unchanged and re-tested: a window is what the shop said it could do, not a booking and not
  a hold. The page says so, and the driver is still told they pay the shop in person.
- Status: Implemented and tested locally (backend 357 pass / 14 by-design failures, 4 new tests;
  frontend 203 pass across 17 suites, 3 new tests; production build compiles). Not deployed; Supabase
  remains at `0004`.

### 2026-12-09 — "All-in" means the same thing on both screens

- Checkpoint: 9 (shop side), the second item `PROPOSAL_SHOP_RELAY.md` recommended
- Type: Scope continuation
- Proposed by: the proposal's ranking of the shop's objections, put to Sam in this thread
- Approved by: Sam, in the working thread: "use best judgement that is logical ... friction reduction
  ... for ALL PARTIES ... lets not make this harder than it needs to be" (nothing deployed, no migration)
- Reason: "out the door" is where a listed price and a counter price drift apart. The driver's quote
  itemised its inclusions; the shop's ask did not, so a shop could confirm one number and mean another.
- Impact: `routing.all_in_text()` derives one sentence from the shop's own five inclusion flags and
  feeds it into `shop_alert_text`; `shop_reply.public_state` exposes it as `offer.all_in`, and
  `ShopReplyPage` shows it under the price. A row missing a flag is named rather than glossed over.
- Decided against, and why: no exclusions editor - `ck_shop_offers_all_in` already makes an exclusion
  impossible on an active listing, and loosening it would allow a non-all-in price; no deposit or
  card-on-file - it would contradict `ROADMAP.md` section 1a and every "nothing has been charged"
  screen. Recording whether the driver came remains the honest substitute and is still pending.
- Copy rule unchanged and re-tested: this describes the listed price, holds no stock, books nothing.
  No new public writes, no migration.
- Status: Implemented and tested locally (backend 353 pass / 14 by-design failures, 2 new tests;
  frontend 200 pass across 17 suites, 1 new test; production build compiles). Not deployed; Supabase
  remains at `0004`.

### 2026-12-09 — The shop sees the car before it answers

- Checkpoint: 9 (shop side), the first item `PROPOSAL_SHOP_RELAY.md` recommended
- Type: Scope continuation
- Proposed by: the proposal's ranking of the shops' objections, put to Sam in this thread
- Approved by: Sam, in the working thread: "use best judgement that is logical and keeps conversion and
  ease of use and friction reduction into consideration for ALL PARTIES ... lets not make this harder
  than it needs to be" (nothing deployed, no migration)
- Reason: "let me check and call you back" is most often the shop not knowing what the car is. The
  driver already gave the vehicle at intake, and until now only the driver's own page used it. One line
  in the ask removes the most common follow-up question, so a yes needs no second conversation.
- Impact: `routing.vehicle_line()` and `routing.size_note()` feed two new lines in `shop_alert_text`
  (vehicle, and the tire size marked "the driver typed this in - worth a glance" when the size came
  from the driver rather than a lookup). `shop_reply.public_state` exposes `request.vehicle` and
  `request.tire_size_source`; `ShopReplyPage` renders a Vehicle row and the typed-size note. A lead
  with no vehicle says "not given" in the email and renders no row at all.
- Copy rule unchanged and re-tested: the note asks nothing of the shop, adds no field to its reply, and
  still implies no stock, no confirmation and no booking. No new public writes, no migration.
- Status: Implemented and tested locally (backend 351 pass / 14 by-design failures, 2 new tests;
  frontend 199 pass across 17 suites, 2 new tests; production build compiles). Not deployed; Supabase
  remains at `0004`.

### 2026-12-09 — The yes becomes a quote in the same minute

- Checkpoint: 8 (the quote) and 9 (the shop side), the action AG-0037's snapshot named as next
- Type: Scope continuation
- Proposed by: Sam, in the working thread: "you can do what you think is WAY more convertible for my
  clients", after the ranked gaps were put in front of him
- Approved by: Sam, in the same message; nothing deployed, no migration
- Reason: the one-tap reply closed the shop's side of the relay and left the other half open. A shop
  taps yes, and the price then sits in the desk until an operator opens the lead, draws the quote and
  sends it. Every minute of that gap is heat lost on an answer that was already warm, and the operator
  is on the happy path instead of only on the exceptions. The confirmation already carries the price,
  the set, the inclusions and the time; the quote can be drawn and emailed from it at once.
- Impact: `quotes.auto_quote_after_answer()` draws and sends on a recorded confirmation, from both the
  admin availability route and the shop-reply route. It never raises (the answer outranks the quote),
  reuses a live quote instead of duplicating one, is idempotent against a double tap, and leaves a
  draft plus a `quote_auto_unsent` event when the lead has no email. The public quote payload and the
  quote email gain `inclusions` (the five shop flags, a false one shown as not included) and `checked`
  (confirmed-at, shop or desk, and the shop's own words). `QuotePage` renders both; `ShopReplyPage`
  tells the shop its price reached the driver. No new public writes.
- Copy rule unchanged and re-tested: this is a price the shop confirmed for 72 hours, not stock held,
  not a booking, not a payment.

### 2026-12-09 — The shop can answer the ask in one tap

- Checkpoint: 9 (shop side), the action the log named as next
- Type: Scope continuation
- Proposed by: Sam, in the working thread: the one-tap reply in the ask email (Yes / Change / Gone)
- Approved by: Sam (it was recorded as the approved next action in the `AGENT_LOG.md` Status Snapshot
  and in `WORKSPACE_STATE.md`; nothing deployed)
- Reason: the ask email already carried everything a shop needs to decide - the set, the price, the
  size, the timing - and no way to answer it. The cheapest reply was "reply to this email and I will
  pass it to the driver", which costs a transcription and waits until the shop next finds a keyboard.
  A shop that answers in one tap at the counter answers while the driver is still deciding, and the
  answer rate is the whole business.
- Impact: `backend/shop_reply.py` (new); `leads.ask_reply_token` (migration `0008`, nullable and
  unique, minted only when the ask is actually sent); `routing.shop_alert_text` gains the three links
  and keeps the reply-or-call fallback when no public URL is configured; `routing.record_answer` takes
  an `actor` so the audit trail says the shop answered, not the operator. Two public routes:
  `GET /api/public/shop-reply/{token}` (read-only, because mail scanners open links before the shop
  does) and `POST /api/public/shop-reply/{token}/answer` (the approved public write, named in
  `tests/test_checkpoint2_no_writes.py`). `frontend/src/pages/ShopReplyPage.jsx` at `/r/{token}`.
  No change to the ranking, the quote, the receipt, the driver's pages or the product model: a "yes"
  records what the shop said at the price already listed, and still books nothing and messages nobody.
- Status: Implemented and tested locally (backend 332 pass / 14 by-design failures, 13 new tests;
  frontend 191 pass across 17 suites, 10 new tests; production build compiles). Not deployed;
  Supabase remains at `0004` and was not migrated.

### 2026-12-09 — A shop's listing is four prices, and the operator gets one queue

- Checkpoint: 9 (shop side), before the quote card is closed out
- Type: Scope addition
- Proposed by: Sam, in the working thread: "what should be available to them for updating offers
  (4 maximum, 2 [pairs] / 4 [sets]) ... or is it better that a manual (me) review and relay. if so,
  lets logically set up a route of in que"
- Approved by: Sam (requested directly in the thread; nothing deployed)
- Approved at: 2026-12-09 (thread request, sandbox clock 05:30 UTC)
- Reason: at three shops in one city the operator can hold the week in his head; at three hundred he
  cannot, and the thing that breaks first is not the site but the shop's reason to pay. Four prices
  is small enough to keep current weekly and large enough for a driver to see a real choice, so it
  becomes the listing, with more as a paid addition rather than a hidden limit.
- Impact: `shops.offer_slot_limit` (migration `0006`, default 4, check: even and at least 2);
  `backend/intake.py` grows `slot_capacity` and refuses a write over the cap with shop-facing copy;
  `backend/relay.py` (new) builds the operator queue and the fairness rotation; three admin routes
  (`GET /relay/queue`, `GET /leads/{id}/ask-message`, `PATCH /shops/{id}/listing`); the shop page
  shows slots used and offers more instead of a dead add button. The public API and the product model
  in section 1a are unchanged: nothing here implies stock, a booking or a checkout.
- Status: Implemented (16 new backend tests, 2 new frontend tests; no deploy)

### 2026-12-09 — The shop gets a receipt, and the driver can see the price is this week's

- Checkpoint: 9 (shop side), the two conversion gaps found when reviewing AG-0030 to AG-0032
- Type: Scope addition
- Proposed by: Sam, in the working thread: "logically, is this on the right track to convert both users
  (drivers) and shops ... if any changes would enhance that i don't see" and "lets make this project
  fantastic and sees all angles"
- Approved by: Sam (requested directly in the thread; nothing deployed)
- Approved at: 2026-12-09 (thread request, sandbox clock 06:05 UTC)
- Reason: two things were true at once. The weekly confirmation was enforced in the query and then
  invisible to the driver, so the one thing no competitor does was hidden exactly where the driver
  decides. And a shop did unpaid work - four prices kept true, a reply to every request - with no
  evidence of what it produced, which is what makes a renewal conversation hard and a price rise
  impossible. The receipt is the cheapest possible answer to "what did this do for me", and it is
  counted, never estimated.
- Impact: `backend/receipt.py` (new) reads `lead_events` and `installs` into a period receipt with a
  one-sentence summary and a single ask; `GET /api/admin/shops/{id}/receipt` and
  `POST /api/admin/shops/{id}/receipt/send` (the only new write route, so it is named in
  `tests/test_checkpoint2_no_writes.py`); `shop_view` carries a `week` block so the shop sees its own
  two numbers without waiting for an email; `frontend/src/lib/offers.js` gains `freshnessLine` and the
  offer card states when a shop last stood behind the price, above the ask copy that now says a person
  rings the set in. No driver detail enters the receipt, and no copy implies stock, a booking or a
  checkout.
- Verified: backend 303 pass / 14 by-design failures; frontend 175 pass across 15 suites; production
  build compiles.
- Status: Implemented locally. Not deployed; Supabase remains at `0004`.

### 2026-12-09 — The receipt becomes a Monday routine rather than a favour

- Checkpoint: 9 (shop side), the first admin-backend piece after the receipt itself
- Type: Scope addition
- Proposed by: Sam, in the working thread: "what would be best next logical to work on. the admin
  backend", after AG-0033 built the receipt and left sending it as a manual, single-shop action
- Approved by: Sam (asked directly in the thread; nothing deployed)
- Approved at: 2026-12-09 (thread request, sandbox clock 06:45 UTC)
- Reason: a receipt that exists only when someone remembers is a favour, and the shop has no way to
  tell the difference. The run is what makes the weekly promise a rhythm: it names who is owed one,
  says why anyone is not, sends them in one pass, and cannot send the same week twice. It is also the
  precondition for ever putting the run on a scheduler, which is the only way 300 shops stay honest.
- Impact: migration `0007` adds `shops.receipt_sent_at` (stamped only after a successful send, so a
  failed delivery leaves the shop due); `backend/receipt.py` grows `receipts_due` and `run_receipts`
  with a dry run by default; `GET /api/admin/receipts/due` and `POST /api/admin/receipts/run` (named
  in `tests/test_checkpoint2_no_writes.py`). Demo shops and any shop that is not `active` are never
  sent. No driver detail is added and no price, lead or quote is touched.
- Verified: backend 312 pass / 14 by-design failures; receipts suite 20 of 20; frontend 175 pass;
  production build compiles.
- Status: Implemented locally. Not deployed; Supabase remains at `0004`.

### 2026-12-09 — The open pull requests are triaged, and the roadmap is re-aimed (AG-0099)

- Checkpoint: 7 onward. Sam's instruction: "merge only those pr that are in scope of the project and
  effectively moves us forward towards completion"
- Type: Triage, no product code
- Outcome: one PR was open (#4) and it was **closed, not merged**. It is 135 commits behind and diverged
  by 3; it carries the older `{"shop": {...}}` public-offers shape where `main` returns a flat
  `shop_name`, and an older wizard step `main` has rebuilt; its premise (a Hamilton driver seeing no
  offers) is already false, because `seed.py` ships demo shops behind `is_demo` and the host returns five
  offers from `Demo Hamilton Tire South` and `Demo Hamilton Tire North`; and its only unique asset is
  twelve shops whose prices are invented, because the source sheet has no inventory. The branch is kept
  for the dataset, the PR is closed with that reasoning in its comment
- Impact: no PR is open, no branch other than `main` is on the remote. `ROADMAP.md` §11 states the merge
  rule (one explicit word per PR, because merging deploys and Railway migrates on deploy); §12's
  measurement is refreshed to `0018` and the deployed bundle; §12b records that the shop loop is now
  walked end to end; §12d is marked up with what has landed; and a new §12e names the next three slices
  in order with the one open product question beside them
- Measured: nothing was run beyond `gh pr view`, `gh api .../compare`, read-only `curl` against the host
  and `python3 scripts/agent_log_check.py`. Suite counts are AG-0097's: backend 561 / 14 by-design
  deselected, frontend 293 / 28 suites, both green in CI
- Status: docs pushed to `main`; no code, nothing deployed

### 2026-12-09 — The self-publish band becomes a shape, not a percentage (AG-0096)

- Checkpoint: 7 onward. Sam's instruction: "if the 30 % doesn't make sense set logical parameters"
- Type: Correction to a parameter and its copy
- Proposed by: Sam, after AG-0094 reported that a change outside the band takes a shop's live price off
  the site while it is reviewed
- Reason: one percentage is the wrong shape at both ends of a price list. 30% of a $1,200 set is a $360
  swing that published itself unread, while 30% of a $99 pair is $30 - the cheap listing was policed by a
  number small enough to be a rounding, and the expensive one by a number large enough to be a mistake
- Impact: `intake.inside_publish_band(previous, new_cents)` with three constants -
  `PRICE_SELF_PUBLISH_BAND = 0.20`, `PRICE_SELF_PUBLISH_FLOOR_CENTS = 2500`,
  `PRICE_SELF_PUBLISH_CEILING_CENTS = 30000`. A change publishes when it is at most $25 (a rounding,
  whatever the percentage) or at most both 20% and $300 (the largest swing that is still the same set of
  tires). Both directions are covered, because a dropped decimal and an extra zero are both promises a
  shop cannot keep. The held-change sentence now says "big change" rather than "big jump", since a large
  cut is not a jump; the two frontend lines that promised review were aligned to "Most changes go up
  straight away. One big enough to look like a misplaced decimal waits for a person to check it first."
  No migration, no route changed shape
- Measured: backend 561 passed / 14 by-design deselected (two new tests: the band's numbers and shape,
  and a cheap pair moving 20% publishing while a $2,400 set moving the same 20% waits); frontend 293
  across 28 suites; build compiles
- Status: Implemented on `build/price-band`; **awaiting Sam's word to merge.** Merging deploys
  front-end and back-end code but no migration

### 2026-12-09 — The shop's journey is walked end to end, and three silences closed (AG-0092)

- Checkpoint: 7 onward. Read-only against the hosted project; nothing deployed, nothing migrated there
- Type: Verification plus three corrections
- Proposed by: Sam, in the working thread: "continue to testing the shops experience fully from login and
  use as if it has been onboarded"
- Reason: the shop side had a suite per endpoint and no test of the order a shop meets them in, which is
  where the seams are. Walking it found three things 559 tests did not
- Impact: `backend/tests/test_shop_journey_end_to_end.py` (new, three tests: the first ten minutes, the
  weekly tap and the reminder switch, and the ask answered plus the receipt); `offers.has_live_price` now
  queries the database instead of reading `shop.offers`, so a shop's **first price actually goes live** -
  before this, the one request that had just inserted the price saw an empty collection and the shop stayed
  onboarding with the price invisible; the four beats now record step 5, so a finished shop stops being
  told it has not finished; beat two asks for a tire type, so an opening price is no longer stored as
  `unknown` and unmatched by a driver filtering by type. One stale assertion in
  `test_checkpoint11_shop_onboarding.py` corrected to the documented auto-activation behaviour. No
  migration, no route changed shape, nothing deployed
- Measured: backend 559 passed / 14 by-design deselected; frontend 291 across 28 suites; build compiles;
  and the four beats plus the prices page walked in a browser against a local build
- Status: Implemented and verified locally on `fix/shop-journey-silences`; **awaiting Sam's word to
  merge.** Nothing deployed, and nothing here has been exercised on the host yet

### 2026-12-09 — The relay is walked end to end, and the mailbox becomes a screen (AG-0090)

- Checkpoint: 7 onward. Read-only against the hosted project; nothing deployed, nothing migrated there
- Type: Verification plus one feature (email settings)
- Proposed by: Sam, in the working thread: "work through use of the admin from login all the way to test
  all features that allow for the use case medium relay to the shop and back to user... for any email
  setups create the setup / settings input"
- Approved by: Sam, same thread. The slice stops short of merging, because merging applies `0018` to the
  hosted database through Railway's start command
- Reason: every hop of the relay was tested somewhere, and no test walked all of them in one go, so "the
  wiring is sound" was an inference from parts. And the mailbox that all of it depends on could only be
  changed by editing a host variable - a desk that could say "the ask did not send" and do nothing about it
- Impact: `backend/tests/test_relay_end_to_end.py` (new, three scenarios walking request → desk → ask →
  shop answer → auto quote → driver accept → booking → visit → install → receipt); `email_settings` model,
  migration `0018`, `backend/email_settings.py`, `notifications.py` reading through it, three owner-only
  routes (`GET/PUT /api/admin/settings/email`, `POST /api/admin/settings/email/test`), the `settings_test`
  email kind, and `/admin/settings` on the frontend behind the owner gate. `RELAY_WIRING_AUDIT.md` records
  the audit hop by hop. No public route changed shape
- Measured: backend 556 passed / 14 by-design deselected; frontend 288 across 28 suites; build compiles.
  Hosted project read directly: `0017`, 4 shops (all demo, **none with an email address**), 40 offers,
  1 lead, 0 quotes, 0 emails, 0 admin accounts, 0 installs
- Status: Implemented locally, unmerged, undeployed. The single blocking item for a live ask is a shop
  email address; the desk's own mailbox is now editable in the product

### 2026-12-09 — The admin section becomes an operator's day, not a set of tables

- Checkpoint: 9 (shop side), the admin surface Sam asked to round out
- Type: Scope addition
- Proposed by: Sam, in the working thread: "cover all angles in the admin section that logically fits
  the build to a T", with the reason stated plainly - a shop buys pre-qualified, ready-to-buy
  appointments, not software
- Approved by: Sam (asked directly in the thread; nothing deployed)
- Approved at: 2026-12-09 (thread request, sandbox clock 07:10 UTC)
- Reason: the queue, the receipts and the freshness report were routes with no screen, so the day
  needed curl. That is the difference between a build that works and a build that runs. The desk is
  also the place where the pitch to a shop becomes visible in the product itself: each waiting request
  is shown as a driver with a size, a budget and a day, beside the shop's price for it.
- Impact: `backend/desk.py` (new, composition only - the queue keeps its ordering, the receipt keeps
  its numbers) and `GET /api/admin/desk`; `frontend/src/pages/AdminDeskPage.jsx` at `/admin/desk` with
  `src/lib/deskApi.js`, `src/components/admin/AdminNav.jsx` added to the four admin screens, and the
  route in `App.js`. Two actions only: copy the exact ask, and send the receipts that are owed. A lead
  is still changed only on its own panel. Read-only endpoint; no public surface changes.
- Verified: backend 319 pass / 14 by-design failures; frontend 181 pass across 16 suites; production
  build compiles.
- Status: Implemented locally. Not deployed; Supabase remains at `0004`.

### 2026-11-24 — Checkpoint 3 development authorized

- Checkpoint: 3, Vehicle and tire size.
- Approved by: Sam, in the development handoff: “Start Checkpoint 3 with the approved handoff prompt on a separate branch.”
- Baseline: `c05f0c7`, including the Checkpoint 2 closeout and documented preview limitations.
- Scope: Original Checkpoint 3 only. No tag, merge, deployment, public launch or Checkpoint 4.
- Open decision: confirm Wheel-Size permissions and entitlement or approve a revised lookup approach. The manual branch is not a change to the widget acceptance requirement.

Use this template for future entries:

```markdown
### YYYY-MM-DD — Short title

- Checkpoint: [number and name]
- Type: Scope addition / Essential upgrade / Correction / Deferral
- Proposed by: [agent or person]
- Approved by: Sam
- Approved at: YYYY-MM-DD HH:MM TZ
- Reason: [why the change is necessary]
- Impact: [files, schema, tests, timeline, or dependencies affected]
- Status: Approved / Implemented / Deferred
```

### 2026-11-24 — Canonical roadmap established

- Checkpoint: All
- Type: Documentation and process upgrade
- Proposed by: Sam
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: Ensure every agent has one authoritative roadmap, understands checkpoint order, and does not repeat completed work.
- Impact: Adds `ROADMAP.md` as the canonical build plan and change log. Agents must read and update it.
- Status: Implemented

### 2026-11-24 — Location directory and launch controls added

- Checkpoint: 0, 1, 5, 6, 12, and final release
- Type: Scope addition
- Proposed by: Sam
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: Prepare for the full expansion footprint without making every location publicly active, and prevent prospect counts from becoming public partner counts.
- Impact: Adds market groups, cities, subareas, launch statuses, expansion gates, Quebec configuration, and related tests.
- Status: Approved; implementation follows checkpoint integration rules.

### 2026-11-24 — Wizard city precedence: URL city wins over saved progress

- Checkpoint: 2 — Tire Match Wizard, Steps 1 and 2
- Type: Correction
- Proposed by: Agent (audit finding: saved progress overrode the URL city)
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: The brief requires the city to be preselected from the URL. Precedence is now: a valid listed URL city; otherwise saved progress; otherwise no city selected. Original attribution and the original landing city are never overwritten; the selected city is stored separately.
- Superseded in part by "Strict city precedence" below: detail (2) was rejected by Sam.
- Impact: `frontend/src/lib/tireMatchWizard.js`, `TireMatchPage.jsx`, `CitySelector.jsx`, tests 3b-3e. Two implementation details to confirm: (1) a URL city is applied once per browser session so a later manual change survives refresh; (2) when there is no URL city and no saved progress, the city the driver last chose on the site (for example by visiting `/toronto`) is used before falling back to "nothing selected".
- Status: Implemented

### 2026-11-24 — Driver-facing wording contains no development language

- Checkpoint: 2 — Tire Match Wizard, Steps 1 and 2
- Type: Correction
- Proposed by: Agent (audit finding)
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: Drivers saw text such as "outside Checkpoint 2". The approved wording is "Next: vehicle and tire size (coming soon)."
- Impact: `outcomeCopy` in `frontend/src/lib/tireMatchWizard.js`, the privacy note in `TireMatchPage.jsx`, one wording test.
- Status: Implemented

### 2026-11-24 — Local preview database in the Emergent workspace

- Checkpoint: 2 — Tire Match Wizard, Steps 1 and 2
- Type: Essential upgrade (preview environment only)
- Proposed by: Agent
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: The Replit development database cannot be reached from the Emergent workspace. A local PostgreSQL holds the preview data. The Replit database is untouched and unverified.
- Impact: No repository schema or seed change. Existing migrations `0001` and `0002` and `python seed.py --review-cities-only` were run against the local database only. Thirteen Checkpoint 0/1 backend tests that assert the full 28-city directory fail against this three-city seed and were left unchanged.
- Status: Implemented

### 2026-11-24 — Analytics, session recording and platform script removed

- Checkpoint: 2 — Tire Match Wizard, Steps 1 and 2 (required fix before Checkpoint 3)
- Type: Correction
- Proposed by: Agent (finding in the Checkpoint 2 report)
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: The page template inherited from the original workspace loaded a PostHog snippet (page views, click autocapture, session recording, requests to `ap.emergent.sh`) and `emergent-main.js`. The application must not send third-party analytics or session recording. It must not be replaced by another provider, and no tracking, cookies, fingerprinting, session recording or event capture may be added.
- Impact: `frontend/public/index.html`; guard test `frontend/src/lib/noAnalytics.test.js`; browser test 19. The preview host's own beacon and the development server's overlay are outside the application and absent from the production bundle.
- Status: Implemented

### 2026-11-24 — Strict city precedence

- Checkpoint: 2 — Tire Match Wizard, Steps 1 and 2 (required fix before Checkpoint 3)
- Type: Correction
- Proposed by: Sam
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: With no URL city and no saved wizard progress, no city may be selected by default. The wizard must not use the city chosen elsewhere on the site or infer one from a previous visit. Order: URL city, saved wizard progress, none. Confirmed: a URL city is applied once per browser session; a URL city that replaces a different saved city returns the driver to Step 1, shows the changed city, keeps other answers, and never overwrites the original attribution.
- Impact: `frontend/src/lib/tireMatchWizard.js`, `TireMatchPage.jsx` (no longer follows the site-wide selected city), `CitySelector.jsx` (restored to its Checkpoint 1 behaviour), unit tests 3c, 3c-strict, 3d, 3e, browser tests 3c-3e and A3.
- Status: Implemented

### 2026-11-24 — Preview seed versus full directory: test expectations documented

- Checkpoint: 0, 1, 2 and final release
- Type: Documentation
- Proposed by: Sam
- Approved by: Sam
- Approved at: 2026-11-24
- Reason: The preview seed intentionally holds only Ottawa, Toronto and Hamilton, so 13 Checkpoint 0/1 tests that assert the full directory fail by design. The seed and tests must not be changed merely to make them pass, and the three-city preview is not production-ready.
- Impact: README section "Location seeds and what the tests expect". Before public launch: restore the full location seed, or split the suites into full-directory integrity tests and three-city preview tests.
- Status: Documented; the launch-time action is open.

### 2026-12-09 — Checkpoint 8 fourth slice: the quote and the booking

- Checkpoint: 8
- Type: Feature build, backend and frontend
- Authorized by: Sam, continuing the slice named as next action in AG-0011 to AG-0013
- Action: New `backend/quotes.py`. A quote is drawn from a recorded confirmation, priced from the
  shop's answer (an override is allowed and written to the event trail), carries a 72-hour expiry,
  supersedes any earlier live quote, and refuses a request with no tire size or one that is not a
  pair or a set
- Action: `/api/admin/quotes/{id}/accept` records the driver's acceptance, and
  `/api/admin/leads/{id}/booking` books the visit. The booking is refused without a confirmation,
  without an accepted quote, on an expired quote, and for an appointment in the past. Lead status now
  runs `new` -> `matched` -> `quoted` -> `booked`
- Action: `LeadQuotePanel` under the availability panel shows the quote in play with its hours left,
  the replacement form pre-filled from the confirmation, the acceptance, and the booking
- Verified: backend 203 pass with the same 14 by-design failures; frontend 102 of 102 across 10 suites;
  production build compiles
- Known gaps: no driver-facing quote page and no driver-initiated acceptance - the acceptance is
  recorded by the operator, and a public `/q/{public_token}` route needs Sam's approval; no driver
  notification when a quote is sent; nothing after the booking (install, commission)
- Status: On `main`; nothing deployed.

### 2026-12-08 — Checkpoint 8 third slice: the operator screen

- Checkpoint: 8
- Type: Feature build, frontend
- Authorized by: Sam, continuing the slice named as next action in AG-0010
- Action: New `LeadAvailabilityPanel` inside the lead detail on `/admin/leads`, backed by four new
  client calls for the availability routes
- Action: The panel states the product rule on screen - nothing is promised until a shop answers - and
  shows either "Booking blocked: <reason>" or "Availability confirmed <time>". It never offers to book
- Action: Offers are listed cheapest first with exact matches labelled and near misses carrying the
  exact difference, so an operator who hears "gone" already has the alternative on screen
- Action: Recording is disabled until the shop has been asked (email or phone), because an answer
  without an ask would be invented
- Verified: frontend 92 of 92 across 9 suites (10 new panel tests, plus the leads page wired to the new
  calls); production build compiles; backend unchanged at 181 pass / 14 by design
- Known gaps: no booking yet - the gate is open after a confirmation, but there is nothing behind it
  until the quotes and booking slice. Real shops still have no agreed offers locally, so the first
  real conversation needs one signed shop's prices imported
- Status: On `main`; nothing deployed.

### 2026-12-08 — Checkpoint 8 second slice: the availability conversation

- Checkpoint: 8
- Type: Feature build, backend
- Authorized by: Sam, continuing Checkpoint 8 under the product model in section 1a
- Action: `backend/routing.py` ranks what can answer a request (linked shop, then the offer the driver
  asked about, then cheapest), records the choice with a reason, sends the shop one private message,
  lets a phone call count as asked, and records the answer with the booking gate attached
- Action: A signed shop may now hold agreed offers before launch. `evaluate_offer` gained
  `for_public`; the public query is unchanged, so an `onboarding` shop's offers can be asked about but
  can never appear in results
- Action: New token-gated admin routes - `GET/POST /api/admin/leads/{id}/availability`,
  `POST .../assign`, `POST .../ask` - added to the documented no-writes allowlist
- Action: The shop message never carries the driver's name, phone or email; it names the set, size,
  budget and timing, asks for availability, all-in price and appointment time, and signs as Sam
- Verified: backend 181 passed with the same 14 by-design failures, including 35 new availability
  tests; production build unaffected
- Known gaps: no operator screen for any of this yet - the routes are built and tested, the page is the
  next slice. Quotes, booking and status transitions past `matched` remain unbuilt
- Status: On `main`; nothing deployed.

### 2026-12-08 — Product model recorded as binding

- Checkpoint: 7 and 8 (copy only, no new checkpoint)
- Type: Product model, copy correction
- Requested by: Sam, in his own words: drivers find the tires first, then where to get them, which is
  where the revenue is; the flow must be gated; a driver asks to set up more information and the
  backend then connects, because availability at a location may take time to check and may be gone;
  it should feel like a marketplace post, not buying from a shop
- Action: Added `ROADMAP.md` section 1a, six binding rules covering discovery first, the marketplace
  feel, the request as the gate, availability confirmed after the ask, the backend's job of turning
  questions into visits, and shop onboarding as the supply side
- Action: Driver copy no longer says "confirmed". Results read "available offers", the count is
  "available", loading and empty states use "available", and a new line under the count says these are
  posted offers, not locked stock, that we confirm with the shop when asked and follow with the
  closest alternatives
- Action: The offer card action is "Ask about this offer"/"Ask about these options", with a line
  explaining that asking lets us check the set with the shop and reply with it or the alternatives
- Action: `driver_confirmation_text` adds "If the one you picked has just gone, we'll send the closest
  alternatives."
- Action: `AGENTS.md` non-negotiables now point at section 1a, so a future agent cannot claim the
  copy rules as a preference
- Verified: frontend 82 of 82 across 8 suites, including a new test that the offer list carries the
  availability note and nothing in a card claims locked stock; backend 146 passed with the same 14
  by-design failures; production build compiles
- Impact: No behaviour change to the gate itself - the request action already creates a lead and the
  operator already confirms. What changed is that nothing told the driver the stock was real before
  anyone checked.
- Status: On `main`; nothing deployed.

### 2026-12-08 — Main rebaseline and roadmap correction

- Type: Recovery and roadmap correction
- Requested by: Sam
- Authorization: Audit and recovery planning only
- Finding: Main did not contain the approved Checkpoint 2 baseline.
- Finding: Checkpoint 3 was partially implemented and merged early.
- Finding: Checkpoint 4 was skipped.
- Finding: Offers CSV and results work was implemented before Checkpoints 5 and 6 were approved.
- Action: Create recovery/rebaseline-main-from-checkpoint-2 from the approved Checkpoint 2 branch.
- Action: Preserve current main as a backup branch.
- Action: Cherry-pick only valid Checkpoint 5 and 6 work.
- Action: Resolve duplicate Alembic migration heads.
- Action: Restore Checkpoint 2 privacy and city-precedence fixes.
- Action: Complete Checkpoint 3 to the approved scope.
- Impact: No deployment, public launch, or production release.
- Current checkpoint: 2 recovery, then 3 completion.
- Status: Awaiting Sam's approval before implementation.

### 2026-12-09 — Checkpoints 4, 5 and 6 completed on main

- Checkpoint: 4, 5, 6
- Type: Feature completion and documentation correction
- Requested by: Sam ("logically complete everything")
- Authorization: Local build, test and documentation only. No deployment, no Railway changes, no database migrations against any hosted environment, no approval tags.
- Action: Step 3 now offers a working manual-entry and embed handoff instead of a dead end.
- Action: Added Step 4 (priority, budget cap, urgency) with a required, validated, browser-only draft, then a handoff to Step 5.
- Action: Wired the existing offer components into Step 5 with the public matcher, exact-size matching, package, city, condition, tire type and a hard budget cap.
- Action: Added `seed.py --with-demo-offers` creating the clearly labelled ABC Auto demo partner and four offers. Demo rows are hidden whenever `APP_ENV=production` and the seed refuses to run outside staging or development.
- Action: Added a `tire_type` filter to the public and admin offer queries so a winter request cannot match an all-season offer.
- Verified: backend 72 passed with 13 documented by-design failures on the three-city seed; frontend 50/50; production build compiles; Checkpoint 2 suite 54/54; Checkpoint 3 manual checks pass; Checkpoint 4 browser run passes at mobile and desktop.
- Known gaps: no live Wheel-Size widget (domain not authorised, selection capture undefined); admin page is token-gated rather than account-based; demo partner data only; the Request This Offer action stays absent until Checkpoint 7.
- Impact: Every wizard step from vehicle to offer now works end to end against the local stack. Nothing is deployed and nothing is tagged.
- Status: Awaiting Sam's approval.

### 2026-12-08 — Driver-facing polish after approval

- Checkpoint: 3, 4, 5, 6 (presentation only, no new checkpoint)
- Type: Copy, layout and results presentation
- Approved by: Sam, with the instruction that the flow must convert drivers and stay logical, efficient and intuitive
- Action: The offer card now leads with the price as a single large figure, adds the per-tire figure and a plain "nothing added at the counter" line, and no longer repeats the price in the heading.
- Action: Results state how many confirmed offers exist and enforce lowest-price-first ordering rather than trusting input order.
- Action: A budget cap that would hide every offer now says how many offers sit above the cap and how much the cheapest costs, with one tap to show them. A driver is never left at a dead end for saying "Under $400".
- Action: Results offer "Change tire size" as well as "Change my preferences", and an empty result can be fixed from inside the results step.
- Action: Step 4 groups budget and timing answers in two columns on a phone, cutting the step from a long scroll to roughly two screens.
- Action: Progress shows the step name and, from 640px up, the full six-step track (City, Need, Size, Preferences, Prices, Request).
- Action: "Exit intake" became "Back to Ottawa" (or "Back"), and step 1 explains that only shops that install in the chosen city are shown.
- Verified: frontend 53 of 53; backend 72 pass, 13 by-design failures; production build compiles; Checkpoint 2 browser suite 54 of 54; Checkpoint 3 and 4 browser runs pass at mobile and desktop.
- Known gaps: the funnel still ends without a request action, because lead capture is Checkpoint 7. Budget tiers start at "Under $400", so a driver with a tighter budget cannot express it.
- Status: Presentation changes are live on `main` locally; nothing is deployed.

### 2026-12-09 — Email-first requests and the shop's own weekly price link

- Checkpoint: unnumbered slice inside Checkpoint 9's shop-onboarding area, requested directly by Sam in
  the working thread rather than through a checkpoint gate.
- Type: Scope addition (shop-side intake and a one-week freshness rule) plus Correction (driver contact
  at step 6).
- Proposed by: Sam, in the working thread: email should be the route that removes friction at step 6,
  name and phone optional, channel chosen by how fast the driver wants an answer; and the backend should
  take shop-submitted offers with location, stay provably current for the week, and scale to 300+ shops.
- Reason: a request that requires a phone number and a first name loses drivers who would otherwise
  convert, and 300 shops cannot be kept current by an operator retyping prices. The product model in
  section 1a already says availability is confirmed with the shop after the ask; this slice is how that
  confirmation is collected and how a stale price stops being shown.
- Impact: migration `0005` (nullable lead name/phone plus `ck_leads_reachable`, shop intake token, offer
  `confirmed_at` / `price_week_start` / `confirmed_via`, a public-freshness index and a size GIN index);
  `backend/intake.py` and `backend/shop_api.py` (new); the public offer query now requires a
  confirmation inside the window; three admin routes for issuing links, listing shops with their
  confirmation counts, and reading a per-city freshness report; `frontend/src/pages/ShopPage.jsx` at
  `/shop/{token}`; the contact step reordered to email first. No change to the relay's ranking, quotes,
  photographs, or the operator publish gate: a shop still cannot publish itself.
- Status: Implemented and tested locally (backend 276 pass / 14 by-design failures, frontend 168 pass,
  production build compiles). Not deployed; Supabase remains at `0004`.

### 2026-12-09 — The desk signs in once, the database closes, and the tire count is said plainly (AG-0044 to AG-0060)

- Checkpoint: unnumbered slices inside Checkpoint 9's operator area, requested directly by Sam in the
  working thread rather than through a checkpoint gate.
- Type: Scope addition (named admin accounts, a scheduler credential, RLS) plus Correction (listing
  vocabulary, the six token boxes, the log gate).
- Proposed by: Sam, in the working thread: the driver's screens should say how many tires and what the
  per-tire figure means; the desk should be one sign-in with a name on the work rather than one secret
  pasted into six screens; and the database should stop being readable by an anonymous key.
- Reason: a shared token pasted six times a day is lost on every refresh and cannot be attributed to a
  person, and an anon key that can read a driver's phone number is the largest single exposure in the
  build. The product model in section 1a is untouched: the driver still finds the tires first, the
  request is still the gate, and nothing was written that implies stock, a booking or a shop checkout.
- Impact: migration `0010` (named accounts, hashed tokens, roles, revoke), `0011` (the `scheduler` role),
  `0012` (RLS on the 17 application tables in `public`, default deny, `alembic_version` deliberately
  outside it); `backend/adminauth.py`, `backend/throttle.py`, `backend/admin_api.py` (`/api/admin/me`,
  owner-only account routes, the scheduler path allowlist, per-caller failed-attempt counting);
  `frontend/src/components/admin/AdminGate.jsx`, `src/lib/adminSession.js` and `src/lib/adminApi.js`
  (one gate in `sessionStorage`, never `localStorage`, a cookie or the markup); six admin pages lose
  their own token boxes; the tire count and the per-tire disclosure across the offer card, request
  summary, receipt and shop messages.
- Status: Implemented and tested locally (backend 422 pass / 14 by-design failures, frontend 239 across
  22 suites, production build compiles), and re-verified from an empty database at AG-0060. Not
  deployed. Supabase is at `0010` with RLS off, so `0012` is proved but unapplied until that project's
  database URL is supplied; SMTP is console-only and SMS remains blocked outside code.

### 2026-12-10 — The Admin Desk Relay Patch, and the release gate (AG-0116 to AG-0118)

- Checkpoint: 9 and 11 — the quote, booking and operator desk area. Requested directly by Sam in the
  working thread rather than through a checkpoint gate.
- Type: Scope addition, approved by Sam: "looks good lets build it. make sure its in line with what
  currently is in the repo, and if not, make sure you wire it as enhancements where see fit. i do not want
  to add things that are unnecessary ... i approve the build of the patches to start".
- Reason: the desk is where the product's promise is either kept or broken, and three things in it did not
  serve it. The quote named the shop, its street and its phone before anything was booked, so a driver
  could arrive at a shop that was not expecting them - the exact opposite of the model in section 1a. The
  desk had no single view of where each lead stood, so chasing was a memory exercise. And a shop's history
  was spread across a lead at a time rather than being readable as one shop.
- Impact: five features were approved - the release gate, a pipeline view, one page per shop, a
  missed-demand signal, and a shop readiness check - wired where they fit the existing architecture, with
  no deposits, no text messages, no tracking, email as the only channel, demo data kept labelled and out of
  real figures, and the database change additive only.
- Status: **feature 1, the release gate, is built, merged and deployed** (AG-0116 to AG-0117): migration
  `0020` (`leads.released_at`, `leads.arrival_reference`), `quotes.public_state` gates the shop on the
  release, `quotes.book()` releases the driver with an arrival reference and sends both messages, and the
  driver's page and the desk panel follow. Host verified at `0020` with the new bundle. AG-0118 adds a
  serving-layer cache fix, deployed in AG-0119. **Feature 2, the desk pipeline view, is built, merged and deployed** (AG-0122 to
  AG-0123): `backend/pipeline.py` and `GET /api/admin/pipeline` bucket every request by its own status,
  oldest first, and `AdminPipelinePage.jsx` renders the board at `/admin/pipeline`; the live bundle
  `main.31798156.js` carries it. **Feature 3, one page per shop, is built, merged and deployed** (AG-0124 to
  AG-0126): `backend/shop_history.py` defines each of the page's counts beside the query that
  makes it, `GET /api/admin/shops/{shop_id}` returns a shop's row with its history, and
  `AdminShopPage.jsx` renders it at `/admin/shops/:shopId`, linked from every card on the Shops screen. It
  is read-only - capacity and status keep their single control on the list, and a lead is still edited only
  on its own panel. `docs/ADMIN_DESK_UI_PLAN.md` plans the rest of the admin and shop-facing interface work.
  The live route `/api/admin/shops/<uuid>` answers 401 and `/admin/shops/<uuid>` 200 on the host, and the
  merged bundle carries the page. **Feature 4, the missed-demand signal, is built on a branch and not
  merged** (AG-0129): `backend/missed_demand.py` counts, per city and tire size, the drivers who asked
  for a size no shop there can show a live price for, beside - never added to - the requests that ended
  without an install; `GET /api/admin/missed-demand` is read-only and contact-free, and
  `AdminMissedDemandPage.jsx` renders it at `/admin/missed-demand`. The frontend suite is green; the
  backend tests have not run against a database. **Feature 5 is not built.**

## 9. Agent Session Protocol

**At the start of every session**

1. Read `ROADMAP.md`, `CHECKPOINTS.md`, `AGENT_PROGRESS.md`, `README.md`, and recent commits.
2. Confirm the current approved checkpoint.
3. Audit completed versus remaining work.
4. State the exact remaining scope before coding.

**At the end of every meaningful task**

1. Update `AGENT_PROGRESS.md`.
2. Run relevant tests.
3. Commit with a clear message.
4. Push to the working branch.

**Before ending a session or approaching a usage limit**

1. Commit all work.
2. Push the working branch.
3. Create and push a timestamped backup branch.
4. Record the backup branch name in `AGENT_PROGRESS.md`.

## 10. Definition of Done

A checkpoint is complete only when:

1. All scoped deliverables are implemented.
2. All required tests pass.
3. No out-of-scope features were added.
4. No secrets or customer data are exposed.
5. A working preview or screenshots are provided.
6. Known limitations and deviations are documented.
7. `AGENT_PROGRESS.md` and `ROADMAP.md` reflect the current state.
8. Sam explicitly approves the checkpoint.

## 11. Approval Gates

No agent may begin the next checkpoint without Sam's explicit approval of the current checkpoint.

**Current gate (2026-12-09):** Checkpoints 0, 1 and 3-8 are approved; Checkpoint 2 is approved for
development only, and Checkpoint 7 is approved with its conditions (the driver flow stays logical and
high-converting, and shop onboarding stays in view). No checkpoint beyond 8 has been proposed. Merging a
PR is what deploys, so every merge needs Sam's explicit word for that PR - "merge all" is not a standing
authorisation, and Railway runs `alembic upgrade head` on deploy, so a PR carrying a migration changes the
hosted database too.

## 12. Where the build actually stands, and what it still cannot do (2026-12-09)

Measured, not remembered, on 2026-12-09 at 16:50Z. `https://t4.up.railway.app` is live and reports
`environment: staging`, `migration_revision: 0016` and `database: connected` on `/api/health`;
`/api/public/config` returns `site_indexing_enabled: false`; `/api/public/locations` returns the three
listed cities (Hamilton and Toronto `live`, Ottawa `onboarding`); Hamilton returns `buy_4_tires` offers at
205/55R16, every one `Demo Hamilton Tire *`; `/api/admin/me` answers 401 without a token. The Supabase
project behind it measures the same day: migration `0016`, 14 market groups, **45 cities** (2 `live`,
1 `onboarding`, 42 `planned`, none indexable), **1,500 prospects** from the Overture import (all
`not_contacted`, across 44 cities), 4 shops and 40 offers all `is_demo`, 120 demo photographs, one real
lead (never actioned), and **zero** admin accounts, emails, quotes, installs and nudges.

Re-measured later the same day by AG-0090, after the access portal merged: the host reports `0017`, and
the project behind it measures `0017`, 4 shops and 40 offers (all demo), 1 lead, and zero quotes, emails,
installs and admin accounts. One further fact that measurement had not stated: **none of the four shops has
an email address**, so `routing.send_alert` refuses every ask with "add an email address before asking" -
the relay cannot reach a shop on the hosted data at all today.

Measured again by AG-0093 and AG-0097 after PRs #19, #20 and #21 deployed: the host reports `0018` with
`database: connected`, and serves bundle `main.71a56baf.js`, carrying the auto-activating first price, the
honest copy on the prices page and the 20% / $25 / $300 self-publish band. The four shops are still demo,
still have no email address, and there are still no quotes, installs or admin accounts - no branch has
carried a migration since `0018`.

Two consequences follow, and they are the reason this section exists. Anything that says `0012`, `0010`,
"28 cities", "nothing is deployed" or "the host returns a 404" is stale and must be re-measured rather
than repeated. And with no admin account in the hosted database, the bootstrap `ADMIN_TOKEN` is the only
key to `/api/admin/*`: the first owner has to be created deliberately, with the documented command, or
the desk stays closed to named people.

This section is the honest to-do list, split by who is blocked. Effort is S (a session), M (a day or
two), L (a week or more). Nothing here is a contradiction of the product model in section 1a.

### 12a. The driver (the person the product exists for)

| # | Shortcoming | Evidence | What "available" means | Effort |
|---|---|---|---|---|
| D1 | Every offer is demo data. There is no signed shop, so the five results a Hamilton driver sees are invented. | live `/api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16` returns `Demo Hamilton Tire South/North`; `seed.py` `is_demo` | one real partner with three published prices, `is_demo = false`, and a receipt cycle it has agreed to | L, commercial more than technical |
| D2 | The quote link reaches the driver only by email. If SMTP is unset, production records the message as skipped and the driver has no way back to the price. **PARTLY DONE AG-0090**: the transport, From, Reply-To, desk address and public app URL are now editable at `/admin/settings` by an owner, with a test-send that goes through the real wire, so configuring a mailbox no longer needs a redeploy. Still absent: an actual configured mailbox on the host. **The resend half is done (AG-0142)**: the quote page says what happened to the email, masks the address, and offers a token-scoped resend, merged and live - and it says it could not email while the transport is the console, which is the honest sentence rather than a missing one. | `email_settings.py`, `notifications.py`, `public_api.py` `/quotes/{token}` | SMTP configured and a delivery confirmed end to end, plus a resend | S |
| D3 | No text message, on a product used at the roadside by people who are not watching email. | `SMS_*` commented out in `backend/.env.example`; Twilio A2P registration not started | Canadian A2P registration, Twilio credentials, a `sms` transport beside `smtp` | L, external |
| D4 | ~~Public write routes have no abuse control.~~ **DONE AG-0063**: both public POSTs now share `throttle.public_writes`, 20 submissions per connection per 10 minutes, counted per form so one cannot block the other, answered as 429 with `Retry-After`. A bot check (Turnstile or similar) is still absent and is the remaining half. | `throttle.py`, `public_api.py` | remaining: a cheap bot check on the two forms | S |
| D5 | A driver cannot correct or withdraw a request (wrong phone, changed mind); there is no route and no UI for it. | no `DELETE`/`PATCH` on a lead in `admin_api.py`; quote page offers accept and recheck only | a "change or cancel this request" action on the quote page, token-scoped, recorded as an event | M |
| D6 | Twenty-five of twenty-eight cities are not live, and the site is `noindex` site-wide by default, so no driver can arrive from search. | `config` above; `site_indexing_enabled: false`; `frontend/public/index.html:25` | per-city launch checklist and one city opened with indexing on, plus a `sitemap.xml` and `robots.txt` | M |
| D7 | Tax is an unverified placeholder, so "all-in" may be wrong in the one number the whole product rests on. | `test_tax_components_are_unverified_placeholders` (a by-design failure); `CHECKPOINTS.md` item 4 before Checkpoint 13 | Sam's verified tax table per province, then the test flips from by-design failure to assertion | S once the rates are supplied |
| D8 | Wheel-Size sizes cannot be captured automatically until the domain is authorised, so a driver types a size that a widget could read off their car. | `ROADMAP.md` Checkpoint 3 note; widget shows "Domain Not Authorized" | domain authorisation, then capture the widget selection into the size field | M, external |

### 12b. The shop (the supply side, also a person, not an admin)

The shop side is the one that has now been walked end to end, in tests and in a browser: link -> the four
first-ten-minutes beats -> first price going live -> the weekly tap -> a small change publishing itself and
a big one waiting -> pause -> adding a size, plus the ask answered and the receipt read. AG-0092 closed the
three silences that walk found; AG-0094 closed two false sentences on the prices page; AG-0096 retuned the
self-publish band. What remains below is capability, not wiring.

| # | Shortcoming | Evidence | What "available" means | Effort |
|---|---|---|---|---|
| S1 | A shop can add, confirm and pause one price at a time, and nothing else; a shop with thirty sizes re-types thirty forms every week. | `shop_api.py` has exactly four routes: `GET /{token}`, `POST /{token}/offers`, `.../confirm`, `.../pause` | a paste-a-list or CSV intake behind the same token, validated by the same rules | M |
| S2 | The link is the only credential, so there is no history: a shop cannot see its last receipt, its asking rate, or how many drivers it actually won. | receipt is emailed only (`receipt.py`); no shop-facing read of history | a token-scoped "your last four weeks" block on the same page | M |
| S3 | A rotated link silently kills the one in the shop's inbox, with no way for the shop to tell why its page stopped working. | `admin_api.py` `/shops/{id}/intake-link` rotates | rotation shows the new link and says the old one stops working, which the operator already sees | S |
| S4 | A shop with no email address cannot be asked anything, and every shop on the hosted project is in that state. The refusal is clear and a phone call still works, but nothing prompts the operator to fill the address in. | `routing.send_alert` 409; hosted `shops` all have `email = null`; `email_settings.serialize` counts them | the address collected during onboarding, and the missing ones listed where the ask is made | S |

### 12c. The admin (operator and owner)

| # | Shortcoming | Evidence | What "available" means | Effort |
|---|---|---|---|---|
| A1 | ~~No test CI.~~ **DONE AG-0063**: `.github/workflows/tests.yml` runs the backend suite against a Postgres service, the frontend suite, the production build and the log gate on every push and pull request. It does not deploy and needs no secret. The 14 by-design failures are named and deselected rather than skipped wholesale. | `.github/workflows/tests.yml` | remaining: nothing; keep it green | S |
| A2 | ~~Nothing watches the service.~~ **PARTLY DONE AG-0065**: `.github/workflows/uptime.yml` probes `/api/health` (status, database, migration revision), the frontend root, `/api/public/config` and `/api/public/locations` every 15 minutes and turns red - which emails the repository's watchers - on any failure or non-200. Still absent: an error sink (a 500 storm passes this check), and GitHub's scheduler is not a pager. The Monday run already fails loudly by design. | `.github/workflows/uptime.yml` | remaining: a log drain or error sink, and a real pager if this ever carries money | S-M |
| A3 | The lead inbox cannot be read past the newest 200, and there is no export, so "who did we quote last month" is a SQL question. | `admin_api.py:330-341` (`limit` 200 max, no offset); no export route | cursor paging and a CSV of a filtered range | S |
| A4 | There is no screen that answers "who did what". Names are stamped on events, but the only place they surface is one lead's availability panel. | `LeadAvailabilityPanel.jsx:268` is the only events renderer | an owner-only activity view: signed in, changed a role, published, sent a receipt | M |
| A5 | ~~Accounts can be revoked but a person's session is only re-checked on the next page load.~~ **PARTLY DONE AG-0086**: a session now carries its own expiry and `revoked_at`, is re-checked on every admin request rather than only on render, and dies with the account (a revocation ends every session for it). Still absent: no screen lists who is signed in and from where. | `adminauth._session_user`, `revoke_sessions`; no `last_seen` screen | remaining: show `last_seen_at` on the Accounts list | S |
| A6 | A driver's personal data cannot be deleted through the product. There is no lead-delete route, so a deletion request is a migration. | no `DELETE /leads/{id}` in `admin_api.py` | an owner-only erase that nulls contact fields and records the erasure, with a test | M |
| A7 | Whether the Monday run is armed is invisible. It needs `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` as GitHub secrets, and the screen that creates the account cannot tell you whether the workflow has them. | `.github/workflows/monday-receipts.yml`; `admin_api.py` account creation | a "last scheduler sign-in" and "last run" line on Today, from `last_seen_at` | S |
| A8 | Point-in-time restore has never been exercised, so nobody knows how long a lost receipt or a bad bulk import would cost. | no backup section in `README.md` or `OPERATOR_DESK.md` | a documented restore rehearsal with a date in `OPERATOR_DESK.md` | M |
| A9 | ~~Which database the host reads, and whether its tables are open.~~ **RESOLVED AG-0064**: Sam confirmed `t4.up.railway.app` reads Supabase, and the project was measured directly - `0012`, RLS on for 17 of 18 tables, zero policies, anon refused with `42501` on `leads`, `shops`, `quotes`, `installs` and `admin_users`. The earlier note that it sat at `0010` with everything open was stale. | measured, see AG-0064 | nothing; keep the connection on the owner role, because RLS default-deny plus a non-owner role would return zero rows silently | - |

### 12c-bis. Conversion measurement (delivered, AG-0063)

The gap list above is about capabilities. This is about knowing whether any of them work. Before
AG-0063 there was no way to answer "of the drivers who asked last month, how many were fitted?" without
reading rows by hand, which meant every claim about the business was an opinion.

`GET /api/admin/metrics?days=30&city=&include_demo=false` now returns a cohort - leads requested inside
the window, followed to wherever they ended up - through eight stages:

    requests -> asked -> responded -> confirmed -> quoted -> accepted -> booked -> came

The three rules that make the rates defensible:

- **Per lead, counted once.** Four quotes on one lead is one quoted lead.
- **Adjacent-stage denominators.** Each rate divides by the stage immediately before it, which the
  pipeline enforces upstream (no quote without a confirmation, no booking without an acceptance).
- **`null`, not `0`, when nothing was asked.** The screen shows an em dash.

Demo rows are excluded unless asked for by name, the window applies to the request date rather than the
event date, and rows that skip a step are reported in `quality` instead of being smoothed into a
percentage. The desk shows it on Today rather than as a seventh navigation item. First-party only: a
`SELECT` against the app's own tables, no cookie, pixel or third party.

What it still cannot tell you, and why each is a later item: a driver who phones the shop directly never
appears (D3, no call tracking), a repeat customer looks like a new one (no customer id), and the
`came` stage depends on the shop telling us (D5/D8 support for the shop's own record).

### 12d. Suggested order

> The ordering below is grouped by actor. The sequenced version - which of these to build first, and in
> what order so each slice makes the next one useful - is `RELAY_AUTOMATION_PLAN.md` §8. Where the two
> disagree on order, that document wins; nothing here is contradicted.

1. ~~**A9**~~ - resolved in AG-0064.
2. **D2** (email that actually sends, and the resend on the quote page). The mailbox is now a screen
   (`/admin/settings`, AG-0090) so this is configuration plus one small frontend piece. A1 and the uptime
   half of A2 landed in AG-0063 and AG-0065.
3. ~~**D4**~~ - done in AG-0063, minus the bot check.
4. **D1**, because it is the only item that turns a demo into a business.
5. **A3 + A7**, the two small things that make the operator's day answerable.
6. Then **D6/D7** for launch, and **S1** once a real shop asks for it.

### 12e. Where the build actually is now, and the next three slices (2026-12-09, AG-0099)

Everything below was measured, not remembered. `main` was at `939da50` when this was written, and the
AG-0099 commit is the next one; the last deploy is `2f18a5d`
(PR #21); the host is at `0018`; backend **561 passed / 14 by-design deselected**; frontend **293 across
28 suites**; no branch is open on the remote and no PR is open (PR #4 was closed in AG-0099 as
superseded - see its comment for why it could not have merged).

**What the last seven entries settled.** The shop's own loop is verified end to end, in tests and in a
browser: the first price goes live and activates the shop (AG-0092), the four beats stop nagging, the
opening price carries a tire type, the prices page no longer claims showing when nothing is (AG-0094), and
a change publishes itself only when it is small in both percentage and dollars (AG-0096).

**What it did not settle.** Every one of those walks ran against a local database and a local build. The
one hop that has never run on the deployed host is the relay to a shop - and it cannot, because no shop
there has an email address and the desk key is not in the session that does the walking.

**The next three slices, in order of what they unblock:**

1. **S4 + D2, together: make one hosted shop reachable.** Set one shop's `email` (`PATCH
   /api/admin/shops/{id}` accepts it), configure the mailbox at `/admin/settings` (AG-0090 already built
   the screen and the test-send), then walk ask -> shop reply -> receipt on the approved application origin. This is
   the cheapest slice on the list and it is the only one that tests whether the whole product works where
   it will actually run. Blocked on Sam only in two ways: SMTP credentials, and the desk key (or the
   willingness to be the person who clicks). Effort S. Everything else should wait behind it, because
   every later claim inherits whatever this walk finds.
2. **D2's remainder: the quote page tells the driver we emailed them, and offers a resend.** Today a
   driver whose mail is delayed or filtered has no way back to the price, and the operator has no lever.
   The transport already exists; this is a sentence, a token-scoped resend and a test. Effort S.
3. **S1: a shop can paste a list instead of typing thirty forms.** This is the item that decides whether
   the model survives contact with a real shop: the weekly ritual is cheap, but onboarding a shop with
   thirty sizes is thirty forms at four prices. It is behind the hosted walk because the paste path must
   be validated by the same rules the walk proves. Effort M.

Then, in the order the dependencies allow: **D1** (a real partner - commercial, and the only item that
turns this from a demo into a business), **A3 + A7** (operator paging and scheduler visibility), **D5**
(a driver can change or cancel - M), and only then **D6/D7** for a real launch with verified tax.

**One open product question, recorded so it is not lost:** a price change outside the band lands as
`draft`, which takes the shop's *live* price off the site until an operator approves - one misplaced digit
costs a shop its visibility for a day. The obvious fix (keep the old price live while the new one waits)
needs a pending-price column and therefore a migration, so it is deliberately not done. It is a decision,
not a defect: AG-0094 raised it and it is still unanswered.

**Status against these three (2026-12-10, AG-0116; updated 2026-12-13, AG-0142):** slice 2 was rebased onto
`main` after the release gate, merged as `ed423b9` and is **live on the host** - the served bundle carries
its copy and `POST /api/public/quotes/<token>/resend` answers. It is no longer a branch waiting on a merge.
`GET /api/public/quotes/<token>` now carries an `email` block (masked address, whether a message actually
left, when) and `POST /api/public/quotes/<token>/resend` sends the identical link again, rate limited per
quote. "Emailed" is true only for a message that left by SMTP, so the page never claims a delivery the
console transport only logged. Slice 1 is still blocked on the SMTP app password and remains first in order;
slice 3 is unchanged.

## Recovery implementation note (2026-12-09)

The 2026-12-08 recovery plan is implemented and merged to `main`. Checkpoint 3: manual entry, the exact Wheel-Size embed and the handoff to Step 4 are in; the widget shows "Domain Not Authorized" until the preview and production domains are authorised with Wheel-Size, and automatic capture of the widget selection is not built (event names undocumented). Checkpoints 4, 5 and 6 were completed on `main` on 2026-12-09 and are wired end to end; see the change-log entry above. Not approved: Checkpoints 2, 3, 4, 5 and 6 all need Sam's sign-off. No production launch is authorised. A Railway staging host (`t4.up.railway.app`, not `t4t`) serves `main` and is measured at `0016`; it is staging, not a launch, and every offer on it is demo data.
