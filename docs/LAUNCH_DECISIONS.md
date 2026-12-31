# Tires4Today launch decisions

**Status:** owner inputs recorded 2026-12-17. This is the decision record and launch runbook. It is
not evidence that a hosted change was made.

**Authority:** Sam supplied the owner inputs and directed that the launch be executed with best
practice. That authorises the sequence below in principle. It does not put a secret in this
repository, and it does not make a hosted change that this session has no access to perform.

**What is still missing before execution:** Railway access, a separate production Supabase project,
SMTP credentials, the DNS values Railway issues, and a confirmed monitored mailbox for
`sam@tires4today.ca`. Those are access and provisioning gaps, not product decisions.

The commercial plan is in [`INSTALL_GROWTH_PLAN.md`](./INSTALL_GROWTH_PLAN.md). The build sequence is
in [`P0_COMPLETION_PLAN.md`](./P0_COMPLETION_PLAN.md). This document records the choices that were
previously listed as owner inputs in section 11 of that plan.

---

## 1. Decision register

| Area | Decision | Status |
|---|---|---|
| Canonical domain | `https://tires4today.com` for now, moving to `https://tires4today.ca` later (Sam, 2026-12-30; replaces `.ca`-only). Website: the `.com`/`.ca` buttons on the admin Settings page. Email: the From address. WordPress: `T4T_DOMAIN`. Redirect stays off until `CANONICAL_PUBLIC_APP_URL` is set (`auto` follows the website setting). Sections below that name `.ca` describe the later state. | Confirmed by Sam |
| Production database | A separate Supabase project, connected to a separate Railway production service. Staging and production never share a database. | Confirmed by Sam; project not created |
| SMTP | Resend transactional SMTP on the `.ca` sending domain, with `no-reply@tires4today.ca` as From and `sam@tires4today.ca` as Reply-To and operator alert address. | Provider chosen; account and API key outstanding |
| Tax | Province-level standard rates: Ontario HST 13%; Quebec GST 5% plus QST 9.975% if Quebec is launched. No public tax breakdown or verified label until an accountant confirms the treatment. | Direction confirmed; legal verification outstanding |
| Owner identity | Sam is the owner. `sam@tires4today.ca` is the owner address and the first owner account. | Address chosen; mailbox must be created and monitored |
| Admin access | Keep the existing shared token only for bootstrap. Create the named owner account, then disable the shared token. Operators get named `operator` accounts. | Confirmed; exact account names outstanding |
| Monthly acquisition budget | $150–$200 total to start. No spend before attribution is proven. | Confirmed by Sam |
| Active channels | Zero today. Start organic, then one paid Kijiji Automotive Services listing in the first live market. No Facebook Marketplace service listing. | Direction chosen from the plan |
| Operating hours | Monday–Friday 08:00–17:00 ET; Saturday 09:00–13:45 ET; Sunday closed. Saturday counts as a business day. No meetings or onboarding calls after 13:45 on Saturday. | Confirmed by Sam |
| Shop capacity | Default `install_capacity_per_day = 3` for a shop with three bays and roughly one bay free every third hour. Per-shop override allowed; same-day bookings are capped. | Calculated from Sam's description |
| Deployment | Follow the sequence in section 10. Production indexing stays off until the launch checks pass. | Authorised in principle; blocked on access |

---

## 2. Domain and DNS

### 2.1 Canonical host

`https://tires4today.ca` is the only public origin. The WordPress plugin already hardcodes
`https://tires4today.ca/tire-match`, so changing the canonical host would break the embed. The `.com`
domain exists to catch type-in and legacy traffic, not to serve a second copy of the site.

### 2.2 Records to create

Railway issues the exact target for the custom domain. Do not guess an IP address or copy a target
from another project.

1. In Railway, add `tires4today.ca` as a custom domain on the production service.
2. At the DNS host, create the record Railway shows for the apex. Use the provider's CNAME
   flattening, ALIAS or ANAME feature if it has one. A plain CNAME at an apex is not valid DNS.
3. Add `www.tires4today.ca` as a custom domain, or create a redirect from `www` to the apex. Pick one
   and keep it consistent.
4. In Railway, add `tires4today.com` and `www.tires4today.com` only as redirects, or handle the
   redirect at the DNS or CDN layer. Every path and query string must survive:
   `https://tires4today.com/tire-match?city=hamilton` goes to
   `https://tires4today.ca/tire-match?city=hamilton` with a 301.
5. Wait for TLS certificates before testing. A certificate warning is a failed gate, not a cosmetic
   issue.

### 2.3 Acceptance checks

- `https://tires4today.ca/api/health` returns 200 and reports `environment: "production"`.
- `https://tires4today.com/tire-match` returns a 301 to the same path on `.ca`.
- `http://` redirects to `https://` on both domains.
- `www` resolves to one canonical form, not a duplicate page.
- No page served from production contains `t4.up.railway.app` or `localhost` in a driver-facing link.
- Indexing stays off until the launch checklist passes. `SITE_INDEXING_ENABLED=false` is the default
  for this stage.

### 2.4 DNS ownership

Sam makes the DNS changes. The operator supplies the exact record values from Railway and confirms
when each record is live. No registrar password or DNS API token is needed in this repository or in
chat.

---

## 3. Production database

### 3.1 Decision

Use a new Supabase project for production. Do not reuse the staging project
`yhvnhzkwbvbfpozofjnw`. The production project gets its own database, its own credentials and its own
backup policy. Railway connects to it through `DATABASE_URL`.

The current Supabase organisation is on the free plan. A free project can be paused for inactivity,
which is not acceptable for a production lead flow. Before creating the production project, choose
one of these:

- upgrade the organisation to a paid plan that does not pause production, or
- accept the free-plan pause risk explicitly and document who will wake the project.

The recommended choice is the paid plan. The product cannot take a driver request while its database
is asleep.

### 3.2 What must never happen

- The staging connection string must never be used in production.
- The production connection string must never appear in a file, commit, chat message, screenshot or
  log.
- The production database must not be seeded with demo offers. `seed.py` creates market and city
  metadata only; demo offers require the explicit staging flag and must stay out of production.
- No migration runs against the production database until the deployment runbook is approved and the
  database has a fresh backup.

### 3.3 Acceptance checks

- `/api/health` reports the expected migration revision.
- The production database contains no `is_demo` shops, offers, leads, quotes or installs.
- A read-only count of market and city rows matches the seed the repository expects.
- The application can write one test lead and read it back, then the test lead is removed through the
  product's own admin path. This is a controlled launch check, not a public test.

---

## 4. Email and deliverability

### 4.1 Provider

Use Resend transactional SMTP. It is a transactional provider, has a straightforward SMTP endpoint,
and keeps the sending identity separate from a personal mailbox. The repository already documents
Resend in [`EMAIL_SETUP.md`](./EMAIL_SETUP.md).

| Setting | Value |
|---|---|
| SMTP host | `smtp.resend.com` |
| SMTP port | `587` |
| STARTTLS | on |
| SMTP username | `resend` |
| From | `Tires4Today <no-reply@tires4today.ca>` |
| Reply-To | `sam@tires4today.ca` |
| Operator alert | `sam@tires4today.ca` |
| Public app URL | `https://tires4today.ca` |

The API key or SMTP password is a secret. It goes into the host's environment or the password
manager, never into this document, a commit, chat or a screenshot.

### 4.2 DNS for mail

Resend supplies the SPF and DKIM records after the domain is added. Create exactly those records on
`tires4today.ca`. Do not create a second SPF record; merge the included sender into the existing one
if a record already exists.

Add a DMARC record in monitoring mode first:

```
v=DMARC1; p=none; rua=mailto:dmarc@tires4today.ca
```

Move to `p=quarantine` only after the reports show legitimate mail passing. Do not jump to
`p=reject` on the first day.

### 4.3 Mailbox

`sam@tires4today.ca` must be a real, monitored mailbox before the first lead. A placeholder address
is worse than no address because it silently loses driver replies and operator alerts. The owner
address is also the first admin allowlist entry.

### 4.4 Acceptance checks

- A test message sent from `/admin/settings` arrives at a real inbox.
- The message's From is on `tires4today.ca`, and Reply-To is `sam@tires4today.ca`.
- A reply to the test message reaches the monitored mailbox.
- A real lead alert reaches the operator address.
- A real shop ask reaches the shop's chosen address.
- The message log records the same status the transport returned. A green tick with a failed
  transport is not a pass.

---

## 5. Admin accounts and access

### 5.1 Owner account

Create the first owner account for Sam with `sam@tires4today.ca`. The role is `owner`. The owner can
add and revoke accounts and can perform the tax verification action when it exists.

The shared `ADMIN_TOKEN` is a bootstrap mechanism. Keep it only until the named owner account exists,
then remove it from the deployment or set `ADMIN_ALLOW_SHARED_TOKEN=false`. A shared token that stays
enabled is a permanent skeleton key.

### 5.2 Operator accounts

Operators get named accounts, not a shared login. Each account is `operator` unless there is a
specific reason to grant owner. The account name is what appears on quotes, bookings and recorded
visits, so a lead event can say who acted.

The exact operator names and email addresses are still outstanding. They can be added after the owner
account exists. Do not invent them.

### 5.3 Acceptance checks

- The owner can sign in and reach `/admin/accounts`.
- The shared token stops working after the owner account exists, unless a documented bootstrap reason
  says otherwise.
- An operator cannot create or revoke accounts.
- A quote, booking and recorded visit each carry the acting account's name.
- No admin token or password appears in the repository or the browser's client bundle.

---

## 6. Tax configuration

### 6.1 Decision

Use the province configuration that already exists in the product:

| Province | Components | Rate |
|---|---|---|
| Ontario | HST | 13% |
| Quebec, if launched | GST plus QST | 5% plus 9.975% |

These are the standard provincial rates. They are not a legal opinion. The product must not display a
tax breakdown or a "verified" label until an accountant or bookkeeper confirms the treatment for the
business.

The public quote remains an all-in number. If the product does not show a separate tax line today,
keep it that way. Verification is about the accuracy of a claim, not about adding a new claim.

### 6.2 What is still needed

The `tax_components_verified` flag has no admin writer today. That is the one code gap inside the
launch gate. The build is a small owner-only action that records the province, the confirmed
components and rates, the acting account and the time. Until that exists, the flag stays false.

### 6.3 Acceptance checks

- An unverified province never shows a tax breakdown or a verified label.
- A non-owner cannot verify tax.
- The public quote remains all-in and does not claim a tax treatment the configuration does not
  support.
- The province configuration matches the rates above, and the disclosure note no longer says the
  settings are pending once they are actually confirmed.

---

## 7. Acquisition budget and channel order

### 7.1 Starting position

There are zero active channels today. That is an advantage: the first dollar can be spent only after
the tracking and fulfilment loop work. The plan is organic first, one paid classified line second, and
paid social only after an organic install proves the location.

### 7.2 Budget

| Line | Monthly cap | Rule |
|---|---:|---|
| Kijiji Automotive Services | actual invoice, capped at $100 | One ad per service per Kijiji market. Never clone an ad into another city or category. |
| Facebook Ads Manager | $0 until an organic install | After that, one city, one offer, a fixed 14-day test, stop at a $20 cost per install. |
| Facebook Page, local groups, physical tire and rim listings | $0 | Organic only. No service listing on Marketplace. |
| Web page, shop embed, QR codes | $0 media | Production site and shop handout. |
| Reserve | $50–$100 | Release only for a second Kijiji market or a proven Facebook test. |

The total is $150–$200. Do not spend the reserve just because it exists. A channel that cannot show a
cost per install does not get renewed.

### 7.3 First market

The first market is the first city with a signed, active shop and at least one fresh price a driver
can see. Hamilton is the default candidate because it is the owner's base, but supply decides. Do not
market a planned city with no live shop. A campaign that sends drivers to an empty city burns the
only scarce asset: trust.

### 7.4 Channel order

1. **Web page and shop embed.** Publish the city page only when the city is live. Put the tracked city
   link in the shop's own page and on the counter handout. This is the owned surface every other
   channel points to.
2. **Facebook Page and local groups.** Publish the Page with services, hours, service area, real
   photos and a working message button. Post useful local content two or three times a week where
   group rules allow. Do not post a service listing on Marketplace.
3. **Kijiji Automotive Services.** One paid ad in the first market, with a real all-in price, a real
   photo, the shop's city and a plain sentence about what happens after the driver messages. Send
   every serious reply to the tracked request link.
4. **Facebook Ads Manager.** Only after organic produces at least one install in that location. One
   city, one offer, 14 days, a hard stop at $20 cost per install.
5. **Second market.** Only after the first market produces at least one install and the response-time
   target is met for two consecutive weeks.

### 7.5 Campaign naming

Use one convention everywhere:

```
t4t-{city-slug}-{channel}-{yyyymm}
```

Examples:

- `t4t-hamilton-kijiji-202612`
- `t4t-hamilton-facebook-202612`
- `t4t-hamilton-web-202612`
- `t4t-hamilton-shop-202612`

The source is the channel (`kijiji`, `facebook`, `web`, `shop`, `qr`). The campaign is the city, channel
and month. The shop is recorded separately by the existing shop attribution field. Do not put a
driver's name, phone or email in a campaign name.

### 7.6 Cost per install

Cost per install is channel spend divided by recorded installs attributed to that channel in the same
period. A lead, quote or booking is not an install. If a channel has spend and zero installs, the cost
per install is "no installs yet", not zero. The report must say which definition it used.

---

## 8. Operating hours, response and escalation

### 8.1 Hours

| Day | Hours | Notes |
|---|---|---|
| Monday–Friday | 08:00–17:00 ET | Normal desk and shop calling window. |
| Saturday | 09:00–13:45 ET | Counts as a business day. No meetings or onboarding calls after 13:45. |
| Sunday | Closed | Messages are queued for Monday 09:00. |

The 13:45 Saturday cutoff is deliberate. Shops close early or slow down on weekends, and by 15:00 or
16:00 the day is effectively over. A meeting booked at 14:30 on Saturday is a meeting nobody can
properly serve.

### 8.2 Response targets

- Weekday first response to a driver or shop: within 90 minutes during business hours.
- Saturday first response: within 45 minutes during business hours.
- A message that arrives after 13:45 on Saturday is answered at 09:00 on the next business day.
- A message that arrives after 17:00 on a weekday is answered at 09:00 the next business day.

### 8.3 No-answer escalation

1. The first shop ask goes out immediately.
2. If the shop has not answered after 90 minutes on a weekday, the operator chases by phone.
3. If there is still no answer after 3 business hours on a weekday, escalate to the shop's second
   contact or the owner.
4. On Saturday, the chase happens after 45 minutes and the escalation happens after 90 minutes or at
   13:45, whichever comes first.
5. If no shop can confirm before the quote window closes, the operator tells the driver plainly and
   offers the next available option. Never leave the driver waiting on a shop that has gone quiet.

### 8.4 Measurement

Record, per shop and per week:

- requests asked;
- requests answered;
- median time to first answer;
- percentage answered within the target;
- no-answer count;
- escalations.

The monthly shop report uses these numbers. A shop that is slow is a retention risk even when its
prices are good.

---

## 9. Shop capacity

### 9.1 Default

A shop with three bays and roughly one bay available every third hour can safely take **3 installs per
day**. That is the default for a new shop:

```
install_capacity_per_day = 3
```

The arithmetic is deliberately conservative. Three bays do not mean three installs every hour; the
shop still has to run its own business. A shop that proves it can take more can be raised after two
weeks of measured performance. A shop that is slower should be lowered, not argued with.

### 9.2 Routing rule

Capacity is a same-day cap, not just a visibility flag. Once a shop has reached its daily capacity,
routing must prefer another eligible shop with room. If no other shop has room, the request waits or
the operator is told plainly. It must not silently overload the only shop in town.

### 9.3 Acceptance checks

- A shop at its daily cap receives no additional same-day assignment.
- A shop with room is preferred over a full shop when both can serve the request.
- A shop's own link still attributes the lead to that shop even when routing has to use another shop.
- The capacity number is visible to the operator and can be corrected without a code change.

---

## 10. Production launch sequence

This is the order. Do not skip a step because a later step looks more interesting.

### Step 0 — access and approval

- Railway account or project access for the production service.
- Permission to create the separate production Supabase project and choose its plan.
- Resend account and API key.
- DNS changes by Sam, using the values Railway and Resend issue.
- Confirmation that `sam@tires4today.ca` is a monitored mailbox.
- A fresh backup of any database before a migration.

### Step 1 — production database

Create the separate Supabase project. Record the connection string in the host's secret store, never
in this repository. Confirm the project is awake and has the expected PostgreSQL version.

### Step 2 — production service

Create a Railway service from this repository with the repository root as its root directory,
built by the existing `Dockerfile`. Do not set the root directory to `backend`:
`backend/railway.json` is a Nixpacks config with no frontend build and no `startCommand`, so a
backend-root service serves no site and never migrates. Set:

| Variable | Value |
|---|---|
| `DATABASE_URL` | the production connection string, stored as a secret |
| `APP_ENV` | `production` |
| `SITE_INDEXING_ENABLED` | `false` |
| `CORS_ORIGINS` | `https://tires4today.ca` |
| `ADMIN_TOKEN` | a fresh bootstrap secret |
| `ADMIN_EMAILS` | `sam@tires4today.ca` |
| `NOTIFY_TRANSPORT` | `smtp` |
| `SMTP_HOST` | `smtp.resend.com` |
| `SMTP_PORT` | `587` |
| `SMTP_USER` | `resend` |
| `SMTP_PASSWORD` | the Resend API key, stored as a secret |
| `SMTP_USE_TLS` | `true` |
| `EMAIL_FROM` | `Tires4Today <no-reply@tires4today.ca>` |
| `EMAIL_REPLY_TO` | `sam@tires4today.ca` |
| `OPERATOR_ALERT_EMAIL` | `sam@tires4today.ca` |
| `PUBLIC_APP_URL` | `https://tires4today.ca` |

The image's start command (`Dockerfile` CMD) runs the migration and the seed before the API and the
site start. That first boot is a hosted migration. It needs the explicit go-ahead for this runbook,
and it needs a fresh database with no production data to lose.

### Step 3 — domain and TLS

Add the custom domains in Railway. Create the DNS records Sam controls. Wait for certificates. Confirm
the health endpoint reports production and the expected migration revision.

### Step 4 — email

Add the sending domain in Resend. Create the SPF and DKIM records. Send a test through
`/admin/settings`. Confirm the message arrives, the reply reaches `sam@tires4today.ca`, and the
message log records the real transport result.

### Step 5 — admin

Create the owner account for Sam. Confirm the owner can reach `/admin/accounts`. Disable the shared
token. Add operator accounts only when the names are known.

### Step 6 — tax

Confirm the province configuration. Keep `tax_components_verified` false until an accountant confirms
the treatment. If the product shows no tax breakdown, launch can proceed with an all-in price and no
tax claim. If a breakdown is desired, build the owner-only verification action first.

### Step 7 — launch checks

- [ ] `/api/health` returns 200, `environment: "production"` and the expected migration revision.
- [ ] The `.com` redirect preserves path and query.
- [ ] TLS is valid on the apex and `www`.
- [ ] No demo data is visible.
- [ ] A controlled lead records the right source, campaign and shop.
- [ ] The operator alert arrives.
- [ ] A shop ask arrives at a real shop address.
- [ ] A quote email contains a `tires4today.ca` link.
- [ ] The owner account works and the shared token is disabled.
- [ ] Indexing is still off.
- [ ] No secret is in the repository or the client bundle.

### Step 8 — first campaign

Only after Step 7 passes. Publish the city page and Facebook Page. Publish one paid Kijiji ad in the
first live market. Keep Facebook Ads at zero until an organic install. Record actual spend and actual
installs by channel from day one.

---

## 11. Customer-facing copy

These are the default words. They can be changed, but the meaning must not drift: the shop confirms
availability, the price is all-in, and the fee applies only to a completed install.

### 11.1 T-24-hour reminder

**Send:** 24 hours before the appointment, at 10:00 local. If the appointment is before 10:00, send
at 16:00 two days before so the driver has a full day to respond.

**Subject:** Your tire installation is tomorrow at {time}

**Body:**

> Your appointment with {shop} is {date} at {time}.
>
> Reply YES to confirm.
>
> If that time no longer works, reply RESCHEDULE and we will help you find another time.
>
> {shop} is at {address}. Your quoted all-in price is {price}.
>
> — Tires4Today

Do not say the appointment is booked, reserved or guaranteed beyond what the shop has confirmed. The
shop confirmed availability and a time; that is the promise.

### 11.2 Monthly shop value report

**Send:** the first business day of the month, at 09:00 local.

**Subject:** {Month} at {shop}: {installs} installs from Tires4Today

**Body:**

> Here is what Tires4Today sent you in {Month}.
>
> Requests: {requests}
> Quotes: {quotes}
> Bookings: {bookings}
> Installs recorded: {installs}
>
> At your average set value of ${average_set_value}, those installs represent about
> ${estimated_revenue} in tire revenue. This is an estimate based on your own average, not a
> guarantee.
>
> Referral fees: ${owed} owed, ${paid} paid.
>
> No listing fee and no monthly charge. The referral fee applies only when a driver actually turns up
> and gets tires put on.
>
> Reply to this email if anything looks wrong.

If the shop has no `avg_set_cents`, omit the estimate and say plainly that the shop has not supplied
an average set value. Never substitute an industry average. Never show a zero as if it were a
measured result when the input is missing.

### 11.3 Fee caveat

Use this sentence wherever the fee is explained:

> No listing fee and no monthly charge. The referral fee applies only when a driver actually turns up
> and gets tires put on.

For a driver-facing page, keep the all-in price as the promise. Do not add a separate tax or fee line
that the shop did not confirm.

---

## 12. Remaining blockers

| Blocker | Why it stops execution | Who can clear it |
|---|---|---|
| No Railway access in this session | The production service cannot be created or inspected | Sam or the Railway account owner |
| No production Supabase project | Staging must not be reused | Sam or the Supabase organisation owner |
| Supabase organisation is on the free plan | A paused database breaks the lead flow | Sam |
| No Resend account or API key | Production email fails closed | Sam |
| No DNS values yet | Railway and Resend issue them only after the services exist | Sam, after the services exist |
| `sam@tires4today.ca` mailbox not confirmed | Replies and alerts would be lost | Sam |
| Tax treatment not accountant-confirmed | A tax breakdown or verified label would be an unverified claim | Sam or the bookkeeper |
| First live shop and city not chosen | Marketing before supply wastes driver trust | Sam and the operator |

The code gap inside the launch gate is the owner-only tax verification action. Everything else in
this document is configuration, access or a customer-facing decision.

---

## 13. What "best practice" means here

- One canonical domain. One production database. One sending domain. No shared staging credentials.
- No secret in a file, a commit, a chat message or a screenshot.
- No public campaign before the fulfilment loop is tested with a real request.
- No paid channel without attribution and a cost-per-install number.
- No tax claim without a human confirmation.
- No marketing of a city without a live shop.
- No capacity promise the shop has not agreed to.
- No automation that posts to Kijiji or Facebook; both platforms restrict it and the volume does not
  justify the risk.
- Every launch claim has a test, a count and an owner.

The launch is complete when a driver can go from a Kijiji ad, a Facebook Page post or a shop's own
page to a confirmed install on `tires4today.ca`, and every step records the source, the shop and the
result without a secret leaving the host.
