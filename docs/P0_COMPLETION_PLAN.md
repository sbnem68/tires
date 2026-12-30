# P0 Completion Plan: Launch, Measurement, Fulfillment and Retention

**Status:** planning document, not approved for implementation or deployment.
**Baseline:** repository `sbnem68/tires` at `5b38b30`, audited 17 December 2026.
**Companion:** [`docs/INSTALL_GROWTH_PLAN.md`](./INSTALL_GROWTH_PLAN.md) records the demand findings, unit economics, channel rules and source links.

This plan turns the eight workstreams Sam named into an ordered build and launch programme. It is written for the real constraint: a modest onboarding, often one price per shop, one or two live shops per city, and a $45 referral fee that cannot fund expensive acquisition.

Nothing here authorises a deploy, a migration against a hosted database, a tag, a force-push, or a secret in the repository. Checkpoint 7 onward still needs Sam's explicit approval, and every slice still needs its own claim and log entry under `AGENTS.md`.

---

## 1. The order, and why

The eight workstreams are not eight independent features. They form four gates. Building them out of order creates either demand nobody can fulfil or spend nobody can measure.

| Wave | Workstreams | Gate it closes | Why this order |
|---|---|---|---|
| **0. Inputs** | Owner decisions and access, in parallel with Wave 1 | Removes the external blockers | DNS, database, SMTP, tax, admin addresses and spend figures are Sam's to supply; engineering cannot close them alone |
| **1. Launch** | 1. Production launch gates | Nothing public can run before this | A campaign that sends drivers to a staging host, a console mailbox or an unverified tax display is worse than no campaign |
| **2. Measurement** | 2. Channel reporting with cost per install; 3. Tracked-link kit and QR | Spend can be judged before it scales | The lead already stores attribution; the report and the links make that data usable |
| **3. Fulfillment** | 4. T-24 driver reminder; 5. No-answer escalation and response time; 6. Capacity-aware routing | Demand can be fulfilled reliably | More demand against a silent or overloaded shop produces no-shows, refunds and churn |
| **4. Supply and retention** | 7. Weekly one-size prompt; 8. Monthly shop value report | Match rate and retention improve | These depend on counted demand and at least one full month of real installs |

**Hard sequencing rules**

1. Do not run a public campaign before Wave 1 passes its production checks.
2. Do not add paid channel spend before Wave 2 can show cost per install by channel and city.
3. Do not increase demand in a city until Wave 3 has a measured response time and a capacity cap.
4. Do not sell the monthly value report as a retention feature until a real shop has completed one month and the numbers reconcile to its weekly receipts.

Waves 2 and 3 can overlap in build, but not in launch order. Channel reporting is read-only and low risk; the reminder and escalation touch live driver and shop messaging, so they need more manual proof.

---

## 2. Workstream 1: Production launch gates

**Outcome:** a production origin that serves the real application, on a database separate from staging, with real email, named admin accounts and verified tax settings. No public campaign before this passes.

**State when this plan was written (superseded - the host named here has since been retired):** `t4.up.railway.app` served `main` against the Supabase staging project. `docs/CHECKPOINT_13_DEPLOYMENT.md` records the runbook and states that none of it was executed. Mail transport on staging is `console`, so nothing leaves the host. There is no production domain, no separate production database, no verified tax setting and no production lead.

### 2.1 Domain: `.ca` canonical, `.com` redirects

Sam owns both `tires4today.com` and `tires4today.ca`, paid for one year. That resolves the purchase question, not the DNS question.

**Decision:** `https://tires4today.ca` is the canonical origin. The WordPress plugin hardcodes `https://tires4today.ca/tire-match`, and changing that constant would break the deployed embed. `tires4today.com` must 301 to the same path on `.ca`.

**Build and configuration**

- Point the apex and `www` records for `tires4today.ca` at the production service, and let the host issue TLS.
- Configure `tires4today.com` and `www.tires4today.com` as permanent redirects to the matching path on `tires4today.ca`. Prefer the registrar or DNS provider's forwarding feature; if it cannot preserve paths, add a small host-based 301 in the application and test it.
- Set `PUBLIC_APP_URL=https://tires4today.ca` and `CORS_ORIGINS=https://tires4today.ca` in production. Every email link and quote link is built from `PUBLIC_APP_URL`; a staging URL here would send drivers to the wrong host.
- Keep `SITE_INDEXING_ENABLED=false` until launch is approved.

**Acceptance**

- `https://tires4today.ca/api/health` returns 200, `environment: "production"`, the expected migration revision and a connected database.
- `https://tires4today.com/tire-match?city=ottawa` returns a 301 to `https://tires4today.ca/tire-match?city=ottawa`; the same is true for a deep path and for `www`.
- The certificate is valid on both names, and `http` upgrades to `https`.
- No page contains a staging review bar, an admin link or an analytics script.
- A quote email sent from production contains a `tires4today.ca` link, not `t4.up.railway.app` and not `localhost`.

**Owner input:** registrar and DNS access for both domains. This is the one launch item that cannot be completed by code alone.

### 2.2 Separate production database

**Decision:** use a new Supabase project for production, separate from the staging project, to match the operational model already in use. A Railway PostgreSQL service is an acceptable substitute; the non-negotiable is a distinct database and distinct credentials.

**Build and configuration**

- Create the production project in a Canadian region if available. Record the connection string outside the repository.
- Set `DATABASE_URL` only in the production service's environment. Never reuse the staging connection string, and never commit either value.
- Let the existing start command run `alembic upgrade head` against the empty production database. Run `python seed.py` for market and city metadata only; do not pass `--with-demo-offers`.
- Take a backup before the first production migration and record where it is stored.
- Confirm row-level security and table count match the staging schema, without copying staging rows.

**Acceptance**

- `alembic_version` equals the repository head.
- The database contains no shops, no offers, no leads and no demo rows after the first boot, unless a real shop has deliberately been onboarded.
- `GET /api/public/offers?city=ottawa&need=buy_4_tires&size=205/55R16` returns no demo brand.
- A read-only count proves the production project and the staging project are different databases.
- A restore of the backup into a scratch database succeeds before launch.

**Owner input:** permission to create the production project, and a secure place to hold its connection string. The value must not appear in this repository, a commit, a chat message or a log.

### 2.3 SMTP with a real reply-to

**Current state:** `backend/email_settings.py` supports database-first configuration and a `console` transport. Production defaults to `none`, which records a message and sends nothing. `can_deliver()` requires a host and a password, so a half-configured mailbox is reported honestly.

**Build and configuration**

- Choose a transactional provider (Resend, Postmark, SendGrid, Mailgun, SES or equivalent) and verify `tires4today.ca` for sending, including SPF, DKIM and DMARC.
- Set `NOTIFY_TRANSPORT=smtp`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_USE_TLS`, `EMAIL_FROM` and `EMAIL_REPLY_TO` in production. Prefer configuring through `/admin/settings` after the first owner account exists; use environment variables only to bootstrap.
- Use a real monitored reply-to mailbox. A `no-reply@` sender is fine; a `no-reply@` reply-to is not, because drivers and shops will reply.
- Send a test from `/admin/settings`, then send a real production lead alert and a real shop ask.
- Keep `OPERATOR_ALERT_EMAIL` pointed at a mailbox Sam reads, not at an address that only exists in code.

**Acceptance**

- `/api/health` reports a transport that can deliver, not `console` or `none`.
- The test message arrives, and the settings page records `last_tested_at` and `last_test_ok`.
- A production lead creates exactly one operator alert, and the lead is still saved if delivery fails.
- A shop ask reaches a real shop address, and a reply to it reaches the monitored mailbox.
- No credential appears in `AGENT_LOG.md`, `WORKSPACE_STATE.md`, a screenshot or a commit.

**Owner input:** SMTP credentials, the sending domain's DNS access for verification, and the reply-to mailbox.

### 2.4 Admin accounts

**Current state:** `ADMIN_TOKEN` gates the admin API, and `backend/adminauth.py` can create named owner, operator and scheduler accounts. The shared token is meant only to bootstrap the first account.

**Build and configuration**

- Set a fresh `ADMIN_TOKEN` in production, then create Sam's owner account with `python -m adminauth --name "Sam" --role owner` from `backend/`. The token is shown once; store it in a password manager, not in the repository.
- Create a separate scheduler account for the receipt, nudge and reminder workflows. The admin API refuses that role on every route except the scheduler endpoints.
- Set `ADMIN_EMAILS` to the owner addresses that may sign in. Do not use a shared personal address for every role.
- After the first owner account works, decide whether to disable the shared token. If it stays enabled, record why.
- Test sign-in, role refusal and revocation. A revoked account must fail on its next request.

**Acceptance**

- The owner can sign in and reach `/admin/desk`, `/admin/shops` and `/admin/settings`.
- An operator cannot reach owner-only account or settings routes.
- A scheduler token is refused on a business route and accepted on the receipt, nudge and reminder routes.
- Revoking an account invalidates its token immediately.
- The shared token is either disabled or explicitly documented as a deliberate fallback.

**Owner input:** the owner name and email address, and a decision on whether the shared token stays enabled.

### 2.5 Tax verification

**Current state:** `ProvinceConfig.tax_components` and `tax_components_verified` exist, with the comment that the values are placeholders until Sam verifies them. The architecture review page reads the flag; no admin route writes it. That is the one code gap inside this gate.

**Build**

- Add an owner-only action that records verification, for example `POST /api/admin/tax/verify`, with the province code, the confirmed component names and rates, and an explicit confirmation flag. It writes `tax_components_verified`, `tax_config_verified_at` and the acting account, and records an audit event.
- Add the control to `/admin/settings`, showing the current components and requiring a deliberate confirmation rather than a silent toggle.
- Do not display a tax breakdown publicly until the flag is true. If the product only shows an all-in price, keep it that way; verification is about the claim, not about adding a new breakdown.
- Verify Ontario HST at 13% and any Quebec configuration separately. Do not copy one province's rate into another.

**Acceptance**

- An unverified province never shows a tax breakdown or a verified label.
- An owner can verify a province, and the timestamp and actor are recorded.
- A non-owner cannot verify tax.
- The public quote remains an all-in number and does not claim a tax treatment the configuration does not support.
- A test proves the flag cannot be set by a plain shop or lead update.

**Owner input:** confirmation of the tax components and rates for each province where the product will operate. This is a legal and accounting confirmation, not an engineering guess.

### 2.6 Launch gate checklist

- [ ] `.ca` serves production; `.com` 301s to the matching path.
- [ ] Production database is separate, migrated, seeded without demo data and backed up.
- [ ] SMTP delivers; reply-to is monitored; a real lead alert and shop ask arrive.
- [ ] Owner, operator and scheduler accounts exist; roles and revocation are tested.
- [ ] Tax components are verified by Sam and recorded with an audit trail.
- [ ] `SITE_INDEXING_ENABLED` is still false until Sam approves launch.
- [ ] No secret is in the repository, the log or the workspace state.
- [ ] The full production path is walked once with a real request before any campaign.

**Rollback:** redeploy the previous image. If a migration is the problem, restore the pre-migration backup or run `alembic downgrade` to the previous revision after taking a fresh backup. A stateless service can roll back; a database cannot be un-written without a backup.

---

## 3. Workstream 2: Channel reporting with cost per install

**Outcome:** a report that answers, for a city and period, which channel produced requests, quotes, bookings and installs, what that channel cost, and what one install cost. It must reconcile to the existing funnel, not invent a second truth.

**Current state:** `Lead` stores `attr_source`, `attr_campaign`, `utm_source`, `utm_medium`, `utm_campaign`, `attr_shop`, `referrer_url` and `landing_url`. `frontend/src/lib/attribution.js` captures them. `backend/metrics.py` builds a funnel but has no source or campaign grouping, and no cost data exists anywhere.

### 3.1 Definitions, fixed before code

Write these into the module docstring so the report and the funnel cannot drift:

- **Channel** is a normalized first-touch source. Precedence: explicit `utm_source`, then `attr_source`, then a recognized referrer host, then `direct`. `shop` links are `shop_organic` only when no stronger source exists. Unknown values are `other`, never dropped.
- **Campaign** is `utm_campaign` or `attr_campaign`, trimmed and lowercased. Blank is `(none)`.
- **Request** is a lead in the cohort. **Install** is an `Install` row joined through `lead_id`. Counts are distinct leads, matching the funnel's per-driver rule.
- **Cost** is manually entered per city, channel and calendar month. Cost per install is `cost_cents / installs`; when installs are zero the value is `null`, not zero and not infinity.
- **Demo** rows are excluded unless explicitly requested, exactly as the funnel does.

### 3.2 Data model

Add one table in a new migration, for example `channel_costs`:

| Column | Purpose |
|---|---|
| `id` | UUID primary key |
| `city_id` | Foreign key to `cities`; cost is city-specific |
| `channel` | Normalized channel key |
| `campaign` | Optional campaign; blank means all campaigns for that channel |
| `period_start`, `period_end` | Calendar month boundaries, inclusive start and exclusive end |
| `amount_cents` | Integer, non-negative |
| `note` | What the spend was, in one line |
| `created_by` | Admin account or operator label |
| timestamps | Created and updated |

Add a unique constraint on `(city_id, channel, campaign, period_start, period_end)` so a second entry corrects the first rather than double-counting it. No existing table changes.

### 3.3 Backend

- Add `backend/channels.py` with `normalize_channel`, `normalize_campaign`, `report(session, days, city_id, include_demo)` and `cost_per_install`.
- Reuse the stage definitions and event names from `metrics.py`. Do not re-implement the funnel with different event lists; a test must prove the totals agree.
- Add `GET /api/admin/channels` with `days`, `city` and `include_demo`, returning totals, per-channel rows and per-campaign rows. Keep it read-only and first-party.
- Add `PUT /api/admin/channel-costs` for an owner to create or replace a monthly cost row, and `GET /api/admin/channel-costs` for the form. Validate the month, the channel and the non-negative amount. Audit the write.
- If cost allocation across campaigns is ambiguous, keep campaign cost optional and report only channel-level cost per install. Do not invent a split.

### 3.4 Frontend

- Add `/admin/channels` with a period selector, city filter, channel table and campaign drilldown. Columns: channel, requests, answered, quoted, booked, installs, spend, cost per install, request-to-install rate.
- Add a small cost-entry form for the selected month and city. Show the last saved value and who saved it.
- Link the page from the desk's conversion panel so the operator can move from "the funnel is leaking" to "which channel is leaking".
- State the null case in words: "No installs yet, so cost per install is not meaningful" rather than `$0.00`.

### 3.5 Acceptance tests

- A fixture with known leads across `kijiji`, `facebook`, `web`, `shop_organic`, `direct` and a blank source produces the expected per-channel counts, and the sum of channel requests equals the funnel's request count for the same window.
- An install is credited to the lead's original channel, not the last touch.
- A blank or unrecognized source lands in `direct` or `other`, never disappears.
- Demo leads and demo installs are excluded by default.
- A city filter changes both the funnel and the channel report consistently.
- Cost per install is `null` with zero installs, and exact with a known cost and install count.
- A duplicate cost row for the same city, channel, campaign and month replaces rather than doubles.
- An operator cannot write a cost row unless the role is allowed; an unauthenticated request gets 401.
- No response includes a driver's name, email or phone.

### 3.6 Owner input and risk

Sam must supply the monthly spend by channel and city. The report is only as honest as that entry. Manual entry is deliberate: no ad-account integration, no pixel and no third-party analytics, consistent with the product's first-party measurement rule.

The main risk is attribution ambiguity when a driver sees a Kijiji ad and later arrives through the shop's page. The plan keeps first touch as the credit, states that rule in the report, and does not pretend to multi-touch attribution at this volume.

---

## 4. Workstream 3: Tracked-link kit per city, channel and shop, with QR codes

**Outcome:** every channel gets a correct, unique link that survives from click to lead, and every shop and city gets a printable QR code that points at the same measured destination. No hand-built URLs, no third-party shortener and no secret token in a public code.

**Current state:** `attribution.js` reads `city`, `source`, `campaign`, `shop`, `package`, `price` and the three `utm_*` parameters. `TireMatchPage.jsx` already submits the selected shop slug and attribution. There is no link builder, no QR generation and no kit.

### 4.1 One server-side link builder

Add `backend/links.py` with a single function, for example `build_tracked_url(city_slug, channel, campaign, shop_slug=None)`. It:

- Uses `PUBLIC_APP_URL` as the origin; refuses to build a link on a staging host when `APP_ENV=production`.
- Uses `/tire-match?city=<slug>` as the destination, because that is the page the WordPress embed and the public site both use.
- Sets `source` and `campaign` to the normalized values, and also sets `utm_source`, `utm_medium=referral` and `utm_campaign` so both the lead's explicit fields and standard analytics conventions agree.
- Sets `shop=<shop.slug>` only for a shop-specific link. A shop slug is public; an intake token, quote token or reply token is never placed in a marketing link or a QR code.
- Percent-encodes every value and rejects an unknown city or shop rather than emitting a broken link.

The builder is the only place a tracked URL is composed. The admin UI and the QR endpoint both call it, so a change cannot make the printed code and the copied link disagree.

### 4.2 Link kit

Add `GET /api/admin/links?city=&shop=` returning a kit:

| Link | Destination | Use |
|---|---|---|
| `web` | City match page, `source=web` | The shop's website, email signature and Google Business profile |
| `kijiji` | City match page, `source=kijiji`, campaign per ad | The paid Kijiji automotive-services ad |
| `facebook` | City match page, `source=facebook`, campaign per post | The Facebook Page and allowed local-group posts |
| `shop` | City match page with `shop=<slug>`, `source=shop_organic` | A shop-specific counter link, if the shop wants its own credit |
| `qr` | The same URL as a downloadable SVG or PNG | Counter card, window decal, invoice insert |

Add `/admin/links` with a city selector, a shop selector, copy buttons, a campaign naming field and a download control for each QR. Provide a "copy all" table for a city so the operator can paste the kit into a launch checklist.

Campaign naming convention, fixed in the page: `ca-<city>-<channel>-<yyyymm>-<variant>`, for example `ca-hamilton-kijiji-202612-main`. The convention is what makes the campaign report readable later.

### 4.3 QR generation

Generate the QR server-side from the link builder's output, not from an arbitrary URL supplied by a browser. Add a small, well-maintained QR library that can emit SVG without an image stack; return `image/svg+xml` with a filename that names the city and channel.

- The endpoint accepts a city, channel, campaign and optional shop, not a free-form URL. That prevents the endpoint from becoming an open redirect or a QR generator for arbitrary content.
- The QR encodes the exact tracked URL; a test decodes or compares the payload.
- The SVG has a quiet zone, a dark foreground on a light background and a caption the operator can read.
- No token, password or private link is ever encoded.

### 4.4 Acceptance tests

- A generated link has the canonical `.ca` origin in production, the right city path, and the expected `source`, `campaign` and `utm_*` values.
- A shop link includes the public slug; a non-existent shop is refused.
- A link never includes `intake_token`, `quote_token`, `reply_token` or an admin token.
- The QR payload equals the link returned in the same kit response.
- Scanning a printed sample resolves to the correct city page with the correct attribution, tested in a browser.
- A lead submitted after arriving through each link stores the expected source and campaign.
- The same city and channel with different campaigns produce distinct links, so the campaign report can separate them.
- An unauthenticated request to the kit or QR endpoint gets 401.

### 4.5 Owner input and risk

Sam or the operator supplies the campaign names and which channels are active per city. No credentials are needed.

The main risk is a printed QR outliving a campaign. The kit should include the campaign month in the filename and a "generated on" date, and the operator should reprint only when the destination or campaign changes. A QR that points to a retired campaign still lands on a working city page, so the failure is a measurement gap, not a broken driver experience.

---

## 5. Workstream 4: T-24-hour driver appointment reminder with confirm or reschedule

**Outcome:** every booked driver gets one reminder about 24 hours before the appointment, with a way to confirm or ask for another time, and the operator gets a list of unconfirmed appointments to call. No-shows should fall without adding SMS or a new calendar system.

**Current state:** `Quote.appointment_at` stores the appointment. `backend/emails.py` sends through one recorded path with a `dedupe_key`, and `notifications.py` owns delivery. There is no reminder module, no reminder workflow and no driver-facing confirm or reschedule action.

### 5.1 Reminder rules

- A reminder is due when a quote is accepted or booked, has an appointment in the next 23 to 25 hours, and has not already received this reminder.
- Send exactly once per appointment. Use a dedupe key such as `appointment:{quote_id}:t24`; the existing unique index on `(kind, dedupe_key)` makes a second run a no-op.
- Skip cancelled, completed, lost or past appointments. Skip a quote with no email. Record why it was skipped rather than silently dropping it.
- Use the city's local timezone for the wording and the appointment time; Ontario and Quebec are both Eastern, but the code should not assume it.
- No SMS in this slice. Email plus an operator call list is the supported path.

### 5.2 Email and actions

Add a new email kind, for example `appointment_reminder`, with:

- The shop name, address, appointment date and time, and the tire size or vehicle.
- A clear "I'm coming" action and a "I need another time" action.
- A link to the existing quote page, `/q/{token}`, so the driver sees the same quote and appointment the reminder refers to.
- A reply-to and a phone number for a driver who would rather talk.

Add a token-scoped public action on the quote page, for example `POST /api/public/quotes/{token}/appointment-reply`, with `action: "confirm"` or `action: "reschedule"` and an optional note. It must:

- Accept only a valid, unexpired quote token, and only for an appointment that has not passed.
- Record a `LeadEvent` (`driver_confirmed_appointment` or `driver_requested_reschedule`) and notify the operator on a reschedule request.
- Not silently move the appointment. A reschedule is a request for a person to act, because the product has no live shop calendar.
- Be idempotent: a second confirm records nothing new and returns the current state.
- Not expose the driver's email, phone or full address in the response.

### 5.3 Scheduler and operator list

- Add `backend/reminders.py` with `due(session, now)`, `run(session, confirm=False, now=None)` and `text(session, appointment)`.
- Add `GET /api/admin/appointments?window=48h&confirmed=false` and `POST /api/admin/reminders/run`, restricted to the scheduler role for the run and an operator for the list.
- Add `.github/workflows/appointment-reminders.yml`, modelled on `shop-nudges.yml`, running hourly with a narrow scheduler token. The endpoint is idempotent, so an overlapping or repeated run sends nothing twice.
- Add a "Tomorrow's appointments" panel to `/admin/desk` showing time, shop, driver contact, confirmed state and a "call" action. Do not put the driver's full contact details in a public URL.

### 5.4 Acceptance tests

- A booked appointment 24 hours away produces one reminder; a second run produces none.
- An appointment 48 hours away is not sent yet; one 12 hours away is not sent late.
- A cancelled, completed or past appointment produces no reminder.
- Confirm records one event and is idempotent; reschedule records one request and alerts the operator.
- The reminder link opens the correct quote and shows the correct appointment.
- A token from another quote cannot confirm this appointment.
- The scheduler token can run reminders but cannot read the admin desk or write a cost row.
- The public-route guard is updated deliberately to name the new token-scoped appointment route, with a test proving it is the only new public write and that it cannot read another quote.
- The email text uses the city's local time and does not claim a time the database does not hold.
- A driver with no email is skipped and counted, not treated as sent.

### 5.5 Owner input and risk

Sam must confirm the reminder wording, the reply-to mailbox and whether the operator phone number is published in the email. No new credential beyond the SMTP setup is needed.

The main risk is a reminder that arrives after the driver has already changed plans, which is worse than no reminder. The 23-to-25-hour window, the skip rules and the operator list are the guard. The second risk is a reschedule request that nobody answers; the operator alert and the desk panel are part of the acceptance, not an optional extra.

---

## 6. Workstream 5: No-answer escalation and per-shop response time

**Outcome:** a silent shop no longer leaves a driver waiting indefinitely. The desk sees how long each shop takes to answer, a chase happens at the existing 90-minute threshold, and a second escalation releases the request to another shop without asking the same shop twice.

**Current state:** `relay.py` sets `CHASE_AFTER_MINUTES = 90` and exposes a chase list. `routing.record_answer` accepts `no_answer` and records `shop_did_not_answer`, but that outcome does not release the lead or move it to another shop. `receipt.py` counts asked and answered, but there is no per-shop response-time report. `AdminDeskPage` has an "Ask the next shop" link for an unavailable answer, not for silence.

### 6.1 Define the clock

- **First response** is the first `shop_availability_confirmed`, `shop_alternative_offered`, `shop_availability_gone` or `shop_did_not_answer` event after `shop_alert_sent`.
- **Response minutes** is that event's timestamp minus `shop_alert_sent_at`. Use the event timestamp, not the lead's updated time.
- **Chase** is the existing 90-minute mark. Do not change the constant without a product decision.
- **Escalation** is a second threshold, proposed at 4 business hours after the ask. Business hours are 08:00 to 18:00 in the city's local timezone, Monday to Saturday. If the threshold falls outside those hours, it becomes the next business morning. The exact threshold is a Sam decision; the code must read it from one constant, not scatter it.
- A shop that has already answered is never escalated. A shop that is closed is not punished for an overnight ask; the business-hours rule is what prevents that.

### 6.2 Backend

- Add `backend/shop_response.py` with `first_response(session, lead)`, `response_minutes(session, lead)`, `shop_summary(session, shop, days)` and `city_summary(session, city, days)`.
- Add an escalation function in `routing.py` or a new `escalation.py` that:
  - Verifies the lead is still open, assigned, asked and unanswered.
  - Records `shop_did_not_answer` if it is not already recorded, with the elapsed minutes and the reason.
  - Clears the assignment in a way that preserves the history, or marks the lead ready for reassignment without pretending the shop answered.
  - Returns the next eligible shop from `routing.candidates`, excluding the shop that just went silent.
  - Never asks the same shop twice for the same lead unless an operator explicitly overrides with a recorded reason.
- Add `GET /api/admin/shop-response?days=&city=` returning per-shop asked, answered, median and p90 response minutes, chase count, escalation count and no-answer rate. Compute from events, not a new mutable counter.
- Add `POST /api/admin/leads/{id}/escalate` for the operator action. It must be idempotent and must refuse a lead that has already been answered.
- Keep `record_answer(no_answer)` as the record of an attempt. Escalation is a separate, deliberate action so a single unanswered call does not automatically reassign a request.

### 6.3 Desk

- On a lead whose shop is silent past the chase threshold, show the elapsed time, the chase state and an "Escalate to next shop" action.
- Show the next eligible shop and its price before the operator confirms, using the existing candidates panel.
- After escalation, show the new shop and the history: "ABC Auto did not answer after 4h 12m; asked Toronto Tire Centre."
- Add a per-shop response column to the shops list and a response summary on the shop page. A shop with no asks shows "no data", not 0%.
- Do not auto-send a second ask without the operator seeing it in this slice. Automation can follow once the manual path is proven.

### 6.4 Acceptance tests

- A lead asked 91 minutes ago appears on the chase list; one asked 89 minutes ago does not.
- A no-answer at 4 business hours is eligible for escalation; one at 2 hours is not.
- An escalation records the no-answer, preserves the first shop in the event history, assigns a different eligible shop and never double-asks the first.
- An answered lead cannot be escalated.
- A lead with no alternative shop produces a clear "no other shop" message, not a silent no-op.
- Response minutes are computed from the first answer event and are null when there is no answer.
- A shop's median and p90 are correct for a known event fixture, and a shop with no asks reports no data.
- The business-hours rule puts an overnight threshold at the next business morning.
- An operator cannot escalate a lead in another city or a closed lead.
- The read-only route guard and the write-route guard are updated for the new routes.

### 6.5 Owner input and risk

Sam must confirm the escalation threshold and whether Saturday counts as a business day. The 90-minute chase is existing behaviour; the 4-hour escalation is a proposal, not a silent policy change.

The main risk is reassigning too eagerly and burning the only shop in a city. The manual confirmation, the business-hours rule and the "never double-ask" test are the guard. The second risk is measuring response time from the wrong event; the tests use explicit event timestamps and a known clock.

---

## 7. Workstream 6: Capacity-aware routing

**Outcome:** a shop's `install_capacity_per_day` becomes a real constraint, not only a visibility flag. One shop is not booked beyond its capacity, and routing prefers a shop with room when several are eligible.

**Current state:** `routing.candidates` ranks by the shop the driver arrived from, then the selected offer, then price. Capacity gates whether a shop is visible, but nothing prevents two bookings on the same day for a shop with capacity 1. `routing.booking_blocked_reason` checks assignment, confirmation and lead status, not capacity.

### 7.1 Define capacity

- Capacity is the maximum number of **booked installs** for one local calendar day at one shop. A null capacity means no cap is configured; do not treat null as zero.
- The day is the city's local day. Use `zoneinfo` with the city's province timezone, not the server's UTC date.
- Count distinct booked leads with an appointment on that day. A cancelled or lost booking does not consume capacity. A completed install still consumed its day.
- Do not count open requests as installs. They are demand, not a booking. A soft load signal can use open assigned requests, but the hard cap is bookings.

### 7.2 Hard cap at booking

- Add `backend/capacity.py` with `day_load(session, shop, day)`, `remaining(session, shop, day)` and `blocked_reason(session, shop, appointment)`.
- Call the capacity check in the booking path before a quote is accepted or an appointment is confirmed. Return a clear 409: "ABC Auto is already booked for two installs on 18 December. Choose another time or another shop."
- Keep `routing.booking_blocked_reason` for the existing checks; add the capacity check as a separate function so the error message can name the day and the limit.
- Never let the UI alone enforce the cap. The API is the gate.

### 7.3 Soft signal in routing

- Add a load term to `routing.candidates` ranking. Preserve the driver's linked shop and selected offer priorities, then prefer a shop with remaining capacity over one at or over its cap, then price.
- If the only eligible shop is at capacity, still show it with a clear "at capacity for that day" note rather than hiding it and pretending no shop exists. The operator can choose a different appointment day.
- If capacity data is missing, treat the shop as uncapped for ranking but show "capacity not set" in the desk, so the operator knows the guard is not active.
- Do not silently route a driver away from the shop whose link they arrived through. The link relationship is a promise; capacity is a reason to change the appointment, not to erase the attribution.

### 7.4 Acceptance tests

- A shop with capacity 1 accepts one booking on a day and refuses the second with a 409 that names the limit.
- The same shop accepts a second booking on a different day.
- A null capacity does not block.
- A cancelled booking frees the slot; a completed booking does not.
- The day boundary uses the city's local timezone, including a late-evening booking.
- Routing prefers an under-capacity shop over an at-capacity shop when both match, but still ranks the linked shop first when the driver arrived from that shop.
- A shop at capacity is shown with a note, not hidden as if it did not exist.
- The booking API refuses even when the UI is bypassed.
- Demo shops and demo bookings are excluded from load.

### 7.5 Owner input and risk

Sam must confirm each shop's `install_capacity_per_day`. A missing value is honest but leaves the guard off; the desk must say so.

The main risk is a capacity number that is lower than the shop's real ability, which would turn away demand. The soft note and the operator override for a different day are the release valves. The second risk is counting the wrong day across a timezone boundary; the local-day test is mandatory.

---

## 8. Workstream 7: Weekly "one size to add" prompt from counted missed demand

**Outcome:** each shop gets one specific, counted reason to add one tire size, with the offer form pre-filled for that size. This is how match rate grows when a shop gives only one price: the product asks for the next most valuable size, not for a full catalogue.

**Current state:** `backend/missed_demand.py` reports city-level sizes where drivers asked and no live price answers, with asked, lost, open and installs counts. `backend/nudges.py` has `request_waiting`, `first_price_missing` and `dormant`; there is no size-gap prompt and no shop-level gap calculation.

### 8.1 The calculation

- For each active, reachable shop, find sizes that drivers in its city asked for in the last 30 days, where the shop has no live offer for that size and no other shop's live price answered the request.
- Count distinct drivers, not rows. Exclude demo leads. Exclude a size the shop already prices, even if the price is stale; a stale price is a confirmation problem, not a missing size.
- Rank by a simple, stated score: open requests first, then lost requests, then total asks. Do not invent a revenue estimate the data cannot support.
- Pick exactly one size per shop per week. If there is no gap, send nothing. An empty week is a valid result, not a reason to invent a prompt.
- Use the same gap definition as `missed_demand.report` so the weekly email and the admin missed-demand page cannot disagree.

### 8.2 The prompt

- Add a new email kind, for example `size_gap`, with the city, the size, the number of drivers who asked, how many are still open, and one sentence about what happens if the shop adds it.
- Link to the shop's own page with the size pre-filled, for example `/shop/{token}?add_size=205%2F55R16`. The page must open the offer form with that size selected and must not publish anything until the shop submits a real price.
- Keep the existing one-tap reply and quiet/stop rules. A shop that has asked not to be emailed gets nothing.
- Send once per shop per week, with a dedupe key such as `size_gap:{shop_id}:{iso_week}`. A second run in the same week sends nothing.
- Do not send a size the shop cannot plausibly stock. If the shop's `top_sizes` or `sells_used_tires` makes the gap obviously irrelevant, skip it and record why; a bad prompt costs more trust than a missed week.

### 8.3 Scheduling and reporting

- Add `backend/size_gaps.py` for the shop-level calculation and `backend/nudges.py` or a sibling module for the email text, following the existing nudge structure.
- Add `GET /api/admin/size-gaps?city=&shop=` for the desk to preview what would be sent, and `POST /api/admin/size-gaps/run` for a scheduler or operator run with `confirm=false` by default.
- Add a weekly workflow, or extend the existing nudge workflow with a weekly guard. A separate workflow is clearer and keeps the daily nudge from becoming a weekly one by accident.
- Add a "size gap" section to the missed-demand page showing the shop, the size, the count and whether a prompt was sent.

### 8.4 Acceptance tests

- A size with five distinct non-demo drivers and no live price produces a gap; a size with a live price does not.
- The count in the email equals the count in the report for the same window.
- A shop already pricing the size gets no prompt for it, even if the price is stale.
- Each shop gets at most one size per week, and the highest-ranked gap wins.
- A shop with no gap gets no email, and the run reports zero rather than sending a generic prompt.
- A shop that opted out gets nothing and the skip is recorded.
- The pre-filled link opens the offer form with the size selected and does not publish a price.
- Demo leads and demo shops are excluded.
- A second run in the same ISO week sends nothing.
- The email's numbers are read from the database at send time, not from a cached report.

### 8.5 Measurement

Track four numbers before and after this workstream:

- match rate: requests with an exact or acceptable offer divided by requests with a size;
- sizes added per shop per month;
- requests answered by a newly added size;
- installs from a newly added size.

If the prompt does not move match rate after four weeks, the copy or the gap definition is wrong. Do not add more prompts to compensate.

### 8.6 Owner input and risk

Sam must approve the wording and the weekly send day. The shop's `top_sizes` and used-tire flag are already stored; no new credential is needed.

The main risk is asking a shop to stock a size it cannot get, which damages trust. The top-size and used-tire filter, the one-size limit and the shop's own reply path are the guard. The second risk is counting a size the shop already prices under a different label; normalization must use the same size normalizer as offers.

---

## 9. Workstream 8: Monthly shop value report

**Outcome:** once a month, each shop receives a short report that says what the product sent it, what it earned, what it owes, and the one thing to do next, using the shop's own average set value rather than an industry average. This is the retention argument, not a second receipt.

**Current state:** `backend/receipt.py` produces a weekly receipt with asked, answered, quotes, booked, installs, visits, no-shows and referral fees. There is no monthly report, no shop-value calculation and no monthly send. `Shop.avg_set_cents` stores the shop's own average set value and is used in intake to estimate monthly work.

### 9.1 The calculation

- Period: the previous calendar month in the city's local timezone, with inclusive start and exclusive end. State the dates on the report.
- Counts: requests routed, answered, answer rate, quotes written, quotes accepted, bookings, installs, came, did not come, show rate. Reuse the receipt's event definitions so the monthly and weekly numbers reconcile.
- Money:
  - **Recorded install value:** sum of `Install.install_value_cents` for the period, which is what the product actually recorded.
  - **Shop's own estimate:** a four-tire set counts as one set and a pair counts as half a set, because `avg_set_cents` is the shop's average for four. Multiply that set-equivalent count by `Shop.avg_set_cents`. If the shop has no `avg_set_cents`, omit the estimate and say why; never substitute an industry average.
  - **Fees:** owed and paid referral fees, with the same payment-status logic as the weekly statement.
- Label the estimate as an estimate in the same sentence as the number: "At your average set value of $X, these N installs represent about $Y of tire revenue. This is your number, not ours." Do not present it as settled revenue.
- Top missed size: the highest-count gap from the same shop-level calculation as Workstream 7, or omit the section when there is no gap.

### 9.2 The report

Add `backend/shop_value.py` with `monthly_report(session, shop, month, now)` and `report_text(report, shop)`. The report should fit one screen and one email:

1. The month and the shop name.
2. What the product sent: requests, answered, answer rate.
3. What happened: quotes, bookings, installs, show rate.
4. What it was worth: recorded install value, the shop's own estimate, fees owed and paid.
5. The one next action: add the top missed size, confirm stale prices, or answer faster. Only one.
6. A line that says the fee applies only to recorded installs, so a quiet month is not a bill.

Add `GET /api/admin/shops/{id}/value-report?month=YYYY-MM` for an operator preview and `POST /api/admin/value-reports/run` with `confirm=false` for a dry run and `confirm=true` to send. Use a dedupe key such as `shop_value:{shop_id}:{YYYY-MM}` so a month is sent once.

### 9.3 Scheduling

Add `.github/workflows/monthly-shop-reports.yml`, modelled on `monday-receipts.yml`, running on the first business day of the month at 13:00 UTC. The endpoint is idempotent; a retry sends nothing twice. If the first day is a weekend, the workflow can run on the first weekday, or the endpoint can select the previous month and the operator can trigger it manually. Pick one and document it.

### 9.4 Frontend

- Add a "Value report" panel to `/admin/shops/:shopId` with a month selector, the same numbers and a preview of the email text.
- Add a "Send monthly reports" control on the admin reports or shops page, with a preview count before the confirm. Do not send on a single press.
- Show the estimate label and the missing-average case exactly as the email does, so the preview cannot promise more than the send.

### 9.5 Acceptance tests

- A fixture with known requests, quotes, installs and fees produces the expected monthly counts, and the counts reconcile to the sum of the weekly receipts in the same month.
- A pair install counts as half a set and a four-tire install counts as one set in the shop estimate; the test uses both package types and a known average.
- A shop with no `avg_set_cents` gets no estimate and a clear sentence, not a zero.
- A shop with no installs gets a report that says zero installs and still shows the requests and the next action.
- Demo shops and demo installs are excluded.
- A second run for the same shop and month sends nothing.
- A shop that opted out gets nothing.
- The email contains the month dates, the shop's own average value where present, and the fee caveat.
- The admin preview and the email use the same numbers and the same estimate label.
- The scheduler token can run the report but cannot read a driver's contact details.

### 9.6 Owner input and risk

Sam must confirm the send day, the fee caveat wording and whether the report goes to the shop's billing email or its counter contact. The shop's `avg_set_cents` comes from the shop's own intake; if it is missing, the report must say so rather than guess.

The main risk is a report that overstates revenue and creates a dispute. The recorded install value and the shop's own estimate are shown separately, the estimate is labelled, and the fee line is exact. The second risk is a report that arrives before the month's installs are reconciled; the run should follow the weekly reconciliation, not precede it.

---

## 10. Cross-cutting build rules

### 10.1 One definition per number

Every report must read the same event names and the same size normalizer as the module that owns them. If the channel report, the receipt and the monthly report disagree, the bug is in the second definition, not in the data. Add a reconciliation test for each new report.

### 10.2 No new public surface without a reason

The only new public write in this plan is the appointment confirm/reschedule action, which is token-scoped and bounded. Everything else is admin-only or scheduler-only. Do not add a public cost endpoint, a public link builder or a public QR generator that accepts arbitrary URLs.

### 10.3 No secrets, no hosted writes without approval

Every credential stays in the host's environment or the password manager. No connection string, SMTP password, admin token or scheduler token goes into a document, a commit, a chat message or a screenshot. No migration runs against a hosted database without Sam's explicit approval.

### 10.4 Test and review standard

- Backend: pytest cases for each acceptance bullet, including permission, idempotency, demo exclusion and timezone boundaries.
- Frontend: a test for each new panel's loading, error, empty and permission states, not only the happy path.
- Manual: one browser walk per workstream before it is called done, recorded in the log with what was observed and what was not.
- CI is the only place the full backend suite runs in this environment; no local green suite is claimed without the command and the count.

### 10.5 Route guards

Every new admin route must be declared in the read-only or write-route guard that already pins the admin surface, and every new public route must be declared in the public-intake guard. A route that appears without a declaration should fail the suite, not slip through because the guard only knew the old list. Add the test in the same slice as the route.

### 10.6 Rollout and rollback

Build each workstream behind tests and merge it only when CI is green. Deploy only with Sam's approval. Each feature should be independently revertible: a new table can be dropped after a backup, a new email kind can be disabled by transport, and a new admin page can be hidden without changing the driver flow.

---

## 11. Owner inputs and approvals

| Input | Why it is needed | Who can supply it |
|---|---|---|
| Registrar and DNS access for `tires4today.ca` and `tires4today.com` | Canonical host, TLS, `.com` redirect | Sam |
| Production database decision and secure connection string | Separate production data | Sam |
| SMTP provider, credentials, sending-domain DNS and reply-to mailbox | Real driver and shop email | Sam |
| Tax component confirmation for each province | Legal and accounting accuracy | Sam |
| Owner name and email, operator accounts, shared-token decision | Named admin access | Sam |
| Monthly channel spend by city and channel | Cost per install | Sam or the operator |
| Campaign names and active channels per city | Tracked-link kit | Sam or the operator |
| Escalation threshold and Saturday business hours | No-answer policy | Sam |
| Each shop's `install_capacity_per_day` | Capacity guard | Sam or the shop |
| Reminder and monthly report wording, send days and fee caveat | Customer-facing commitments | Sam |
| Explicit approval to deploy, migrate or enable indexing | Checkpoint 7 onward gate | Sam |

Sam answered these inputs on 2026-12-17. The confirmed decisions, the defaults chosen where Sam delegated the choice, and the exact launch sequence are in [`LAUNCH_DECISIONS.md`](./LAUNCH_DECISIONS.md). The answers do not create a production database, a Railway service or a mailbox; those remain access and provisioning work. The tax treatment still needs an accountant's confirmation before any public tax breakdown or verified label.

No item in this table is an engineering guess. Each one either changes a legal claim, a customer promise or a credential, and each one belongs to Sam.

---

## 12. Definition of done for the programme

The programme is done when all of the following are true, not when the code merges:

- [ ] A driver can reach the production `.ca` site from a Kijiji ad, a Facebook Page post and a shop's own page, and the lead records the correct source and campaign.
- [ ] The channel report shows requests, quotes, bookings and installs by channel and city, with a real cost per install for each channel that has spend.
- [ ] Every city and shop has a tracked link and a QR code that resolves to the right page and records the right attribution.
- [ ] A booked driver gets exactly one T-24 reminder and can confirm or request another time; the operator sees who has not confirmed.
- [ ] A silent shop is chased at 90 minutes, escalated on a stated threshold, and never asked twice for the same request.
- [ ] A shop cannot be booked beyond its daily capacity, and routing prefers a shop with room without erasing a shop-link attribution.
- [ ] Each active shop gets at most one counted size-gap prompt per week, and the prompt links to a pre-filled offer form.
- [ ] Each shop gets one monthly report that reconciles to its weekly receipts and uses its own average set value, labelled as an estimate.
- [ ] Every number in every report has one definition, one test and one owner.
- [ ] No secret is in the repository, and no hosted migration or deploy happened without Sam's approval.

Until then, the honest status is: the software is close, the launch is not done, and the demand plan should not outrun the fulfilment loop.
