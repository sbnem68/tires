# The mailbox: how email leaves this deployment

Every message the product sends — the ask to a shop, the quote to a driver, a sign-in link, the Monday
receipt, the daily nudge — leaves through one function, `notifications._send`, and that function asks
`email_settings` how to send. This page says where those settings live, how to change them, and how to
prove the change worked.

There is one reason this is a document and not a list of environment variables: email is the part of the
product that fails silently. A mailbox that is half-configured records every message in `email_messages`
and delivers none of them, and the screen that says "sent" is then wrong. So the state of the mailbox is
readable, testable, and stored in the database rather than in whoever last edited the host.

## Where the settings live

| | Path | Who | Changes when |
|---|---|---|---|
| The truth | one row in `email_settings` (id 1) | owner, from `/admin/settings` | an owner saves the form |
| The fallback | environment variables (`SMTP_HOST`, `EMAIL_FROM`, …) | whoever runs the host | a deploy or a restart |
| The record | `email_messages`, one row per composed message | written by the app | every send |

Resolution order is **database first, environment second**. An empty field on the form is stored as
NULL, which means "hand this back to the environment" rather than "set it to blank". That is deliberate:
an untouched deployment behaves exactly as it did before the table existed, and clearing a field can
never silently stop delivery.

The environment variable names are in `backend/email_settings.py` (`ENV_NAMES`), one map, so the form's
"from the deployment" badge and the fallback cannot drift apart.

## The two ways to configure it

**From the desk (preferred).** Sign in as an owner, open **Email and delivery**, choose a provider from
the picker, paste the password, save, then press **Send a test**. The change applies to the next message
with no redeploy, which is the point: the person who can see that a shop is not receiving mail is the
person who can fix it.

**From the environment (fallback).** Set the variables and restart the service. This is how a fresh
deployment boots before anyone has signed in, and it is the only way to configure a deployment whose
owner has no account yet. It is not the place to keep a mailbox that changes, because it needs a deploy.

Do not do both with different values and expect the environment to win: it does not. The row is read
first, and the form shows which fields it is answering from.

## The five values

| Form field | Environment | What it is |
|---|---|---|
| Server host | `SMTP_HOST` | The provider's SMTP hostname, e.g. `smtp.resend.com` |
| Port | `SMTP_PORT` | `587` for STARTTLS (the default), `465` for implicit TLS |
| Username | `SMTP_USER` | Provider-specific; sometimes a literal like `apikey`, sometimes a full address |
| Password | `SMTP_PASSWORD` | An app password or API key. Never the login password where an app password exists |
| Use STARTTLS | `SMTP_USE_TLS` | On unless the provider says otherwise |
| From address | `EMAIL_FROM` | What the recipient sees; must be a domain the provider has verified |
| Reply-To | `EMAIL_REPLY_TO` | Where a reply actually arrives. Blank means replies go nowhere |
| Desk address | `OPERATOR_ALERT_EMAIL` | Where alerts and the digest go, in addition to named accounts |
| Public app URL | `PUBLIC_APP_URL` | Every link in an email is built from this; it must be the live address |
| Transport | `NOTIFY_TRANSPORT` | `auto` (choose like before), `smtp`, `resend`, `postmark`, `console`, `none` |

## Choosing a provider

The picker on `/admin/settings` fills the host, port and STARTTLS from `PROVIDERS` in
`backend/email_settings.py`, and shows the provider's own note and a link to its instructions. The list
is data, not code paths: adding a provider is one dictionary in that tuple, and `custom` is always
present, so a provider nobody has heard of is still a first-class way to send.

| Provider | Host | Username | The thing that stops it working |
|---|---|---|---|
| Resend | `smtp.resend.com` | `resend` | From address on a domain not verified in Resend |
| Postmark | `smtp.postmarkapp.com` | the server token | From address that is not a confirmed signature |
| SendGrid | `smtp.sendgrid.net` | `apikey` | An API key without mail-send permission |
| Mailgun | `smtp.mailgun.org` | `postmaster@your-domain` | From address on a domain not in the account |
| Amazon SES | `email-smtp.<region>.amazonaws.com` | an SMTP username | The account is in the sandbox and only sends to verified addresses |
| Google Workspace / Gmail | `smtp.gmail.com` | the full address | No app password; a personal account needs 2-step verification |
| Microsoft 365 | `smtp.office365.com` | the full address | SMTP AUTH disabled by the tenant administrator |
| Another provider | whatever it publishes | whatever it calls the username | Nothing here — that is what `custom` is for |

Pick a transactional provider rather than a personal mailbox for the live deployment: a mailbox with a
daily sending cap will start refusing the asks on the day the product works.

## Proving it works

1. Save the mailbox.
2. Press **Send a test** with a real address you can open.
3. Read the sentence under the button, not the tick: it repeats what the transport said, including
   `535 authentication failed` or a connection refused.

A test goes through `emails.send`, is recorded in `email_messages` with the same status as any other
message, and updates `last_tested_at` / `last_test_ok` / `last_test_error` on the settings row. So the
desk can answer "did we ever prove this mailbox worked" without guessing.

## What the transports mean

| Transport | What happens | When it is right |
|---|---|---|
| `smtp` | A real message leaves through the configured host on port 587/465 | Live, **but only where outbound SMTP is allowed** — see the hosting gate below |
| `resend` | A real message leaves over HTTPS 443 via Resend's API | Live, and the only kind of transport that works on a host that blocks SMTP |
| `postmark` | A real message leaves over HTTPS 443 via Postmark's API | The same, for an account already on Postmark |
| `console` | The message is written to the server log and recorded, not delivered | A developer's machine |
| `none` | The message is recorded and skipped | A deployment that must not send at all |
| `auto` | `smtp` if a host is configured, otherwise `console` in development and `none` in production | A deployment that has not been configured yet |

For `resend` and `postmark` the password field holds the **API key / server token**, no username is
needed, and the From address must be on a domain verified with that provider. `email_settings.api_key()`
reads the saved password first, then `RESEND_API_KEY` / `POSTMARK_SERVER_TOKEN`, then `SMTP_PASSWORD` —
so a saved mailbox password shadows an environment key, and switching to an HTTPS transport with the
old SMTP password still in place will 401 rather than fall back.

`can_deliver()` answers the only question that matters — would a message sent right now actually reach
an inbox — and it is the same answer the settings screen shows at the top and the health check reports.
It requires **a host and a password**, not a host: `transport: auto` with a host saved already answers
`smtp`, so a host alone used to say "delivering" about a connection with nothing to authenticate with,
while the screen correctly said "nothing can leave yet". Both now say the same thing.

## The hosting gate: SMTP is refused at the network, not by us

Measured 2026-12-28 on the hosted deployment: every send fails with a bare `OSError`, and the cause is
not the mailbox. Railway states it plainly — *"SMTP is only available on the Pro plan and above. Free,
Trial, and Hobby plans must use transactional email services with HTTPS APIs. SMTP is disabled on these
plans to prevent spam and abuse,"* and, for Pro, *"After upgrading to Pro, redeploy the service that
needs to use SMTP for the changes to take effect"*
([Railway, outbound networking](https://docs.railway.com/networking/outbound-networking)).

What that looks like from inside the product, so nobody re-diagnoses it from scratch:

| Evidence | What it rules in, and out |
|---|---|
| The recorded error is the class name `OSError`, with no host, no password and no `535`/`534` | A socket-level failure before any SMTP conversation — a credential problem would be `SMTPAuthenticationError`, and a wrong password reads `535 authentication failed` |
| The same mailbox settings served fine on a host that permits SMTP | The address, app password and TLS choice are not the fault |
| `/api/health` reports `email: {transport: "smtp", configured: true, delivers: false}` | The app knows it has credentials and knows nothing has ever delivered on them |

So a deployment on such a plan has exactly two ways to send real mail, and neither is a settings tweak:
use an **HTTPS API transport** (`resend` or `postmark`, port 443, works on every plan and is Railway's
own recommendation), or **upgrade the plan** and redeploy before SMTP is permitted. Until one of those
happens, every message is composed, recorded in `email_messages`, and refused at the socket — and the
desk says so rather than pretending the driver was written to.

### How this gate was closed on the hosted deployment

Resolved 2026-12-28 the first of those two ways: transport `resend`, host `api.resend.com`, port 443,
From `Team@tires4today.com`, Reply-To and desk address `sam@tires4today.com`, and the password box
holding a Resend **sending-only** API key scoped to `tires4today.com`. Nothing about the hosting plan
changed and no redeploy was needed — the transport sends over HTTPS, so the network block is irrelevant.

The order matters, and doing it out of order is what makes this look like a credential bug:

1. Create the domain in Resend and add the DNS records it prints. Hostinger does not support Resend's
   one-click setup, so the records are added by hand: a `TXT` at `resend._domainkey` (the DKIM key), an
   `MX` at `send` pointing at `feedback-smtp.<region>.amazonses.com` with priority 10, a `TXT` at `send`
   holding `v=spf1 include:amazonses.com ~all`, and a `CNAME` at `rsend` for the return-path. Verification
   took about two minutes once the records resolved.
2. Create an API key **after** the domain reads verified, and scope it to that domain with sending
   permission only. A key made before verification, or a full-access key, is the wrong thing to put in a
   shared settings row.
3. Set Transport to **Resend HTTPS API (recommended, port 443)** on `/admin/settings`. The password field
   relabels to "API key / server token" — that relabel is the confirmation you are on the right transport.
4. Save, then press **Send a test**. Success reads "Accepted by the transport (resend) for <address>." and
   "Last test …: delivered". Failure modes are in the table below; a `401` there almost always means the
   box still holds the old SMTP password, because `api_key()` prefers the saved password over
   `RESEND_API_KEY` in the environment.

Two things to keep true. Open and click tracking must stay **off** in Resend, because this project forbids
analytics and tracking in every environment, and a tracked link would be exactly that. And the key in the
settings row is a live sending credential: it belongs in that row and nowhere else — not in a file, not in
a commit, not in a chat message, and not in a command whose error output could echo it.

## Who hears from it

- **Shops** are written to at the address on their own shop record, which an owner sets on the shop in
  `/admin/shops` (or `PATCH /api/admin/shops/{id}` with `{"email": "..."}`). A shop with no address
  cannot be written to at all, and the settings screen counts them: "Shops that can be written to: 4 of
  6", with the names of those that are missing.
- **Drivers** are written to at the address they gave on the request. Nothing is stored before they ask.
- **The desk** is written to at every named account's address plus the desk address, which is the
  fallback when no account has one.

## When it is not working

If a send has failed before, read [`AGENT_PLAYBOOK.md`](AGENT_PLAYBOOK.md) CASE-001 first: it carries the
stored-error-to-cause table and the evidence ladder, so you can tell which layer failed before changing
any value. The rows below are the quick version.

| Symptom | Look at |
|---|---|
| "Messages are recorded but nothing leaves the server" | Transport is `console`/`none`, or `smtp` with no host |
| "Saved, but nothing can leave yet" | Host saved, no password on file |
| The test fails with `535` or `534` | Wrong password, or an app password was needed and the login password was used |
| The test fails with a bare `OSError` and nothing else | The host is refusing outbound SMTP at the network, almost always a hosting plan that does not permit it. Switching to `resend` or `postmark` (HTTPS, port 443) is the fix; see the hosting gate above |
| The test fails with `resend HTTP 401` / `postmark HTTP 401` | The password box does not hold that provider's API key — it is probably still the old SMTP password |
| The test fails with `resend HTTP 403` naming a domain | The From address is not on a domain verified with that provider; add its DKIM/SPF records first |
| The test fails with a timeout | Wrong port (587 vs 465) or a host firewall blocking outbound SMTP |
| Messages deliver but links 404 | `public_app_url` points at localhost or at an old host |
| A shop never receives anything | That shop's `email` is null; see "Who hears from it" |

## Walking the whole loop while nothing can be sent

Email being down does not stop the product from being verifiable end to end. The relay was built with
manual fallbacks for exactly this, and a session on 2026-12-28 walked a complete request from data entry
to a recorded install with every send failing. Follow this path to reproduce it; it takes about five
minutes and touches everything a driver, a shop and the desk can do.

The personas: the desk signs in as an owner account (email + token at `/admin/desk`, or a magic link at
`/access?mode=desk`); the driver is any address you can read; the shop is a demo shop whose own email
address you control, because its order confirmation and its `/shop/<token>` link are the two surfaces
that prove the shop side works.

1. **Driver asks.** `https://tires4today.com/tire-match?city=hamilton`, six steps: city and vehicle, the
   tire size, preferences, contact, review. Country, postal code, radius, buy-2-or-4, priority, budget
   cap and urgency all get recorded on the lead. Expect the submit button to sit on "Sending…" for
   20-25 seconds while the confirmation email times out; that is the mail failure, not a slow form.
   Note the reference it issues.
2. **Desk opens the request.** `/admin/leads` shows every captured field, then the "Ask a shop" panel
   lists candidate offers and, for each one that does not match, says why ("Offer is 225/65R17, not
   205/55R16"). That wording is the matching engine's own explanation and is worth checking against the
   request whenever a price looks wrong.
3. **The ask.** Asking a shop composes the email, records it as failed, and leaves the ask open. Two
   ways to continue without delivery: mark it **asked by phone** (the honest record of a manual call),
   or open the shop's own `/shop/<token>` link, which needs no email and no password.
4. **Shop confirms.** The shop view lists waiting requests; choosing an appointment slot and
   **Still available** produces a quote immediately.
5. **Desk reads the quote.** The lead's quote panel shows the pair, the condition, the size, the all-in
   price and the 72-hour expiry, with a **Copy quote link** button. That button exists for this failure
   mode: paste the link to the driver by whatever channel works.
6. **Driver accepts.** The quote page has "Accept this quote"; accepting is what unlocks booking.
7. **Desk books and releases.** **Book and release** creates the arrival code and reports per-recipient
   delivery honestly — "Driver directions: NOT SENT (OSError) — relay shop address & Arrival Code
   directly", "Shop booking notice: NOT SENT (OSError) — confirm with shop counter directly". The
   booking still stands; the instructions in those sentences are the operator's next two phone calls.
8. **Close the visit.** **They came** records the install, the all-in price and the referral; the lead
   moves to Completed. **They did not come** is the other half and is worth walking too.

Every message composed along that path — the driver confirmation, each desk alert, the shop ask, the
quote link, the booking notice and the driver directions — is listed in the lead's own **Emails for this
lead** panel with its recipient, its status, `Transport said: OSError`, and the full body. That panel is
the inspection surface while delivery is broken: it is how you read what the product would have sent
without a working mailbox, and it is the first place to look when a driver says nothing arrived.

## Related

- `backend/email_settings.py` — the module, the provider presets, the validation rules.
- `backend/notifications.py` — the transport itself, and `can_deliver`.
- `backend/emails.py` — the words, the kinds, and the `email_messages` record.
- `/admin/settings` — the screen (owner only).
- `.github/workflows/shop-nudges.yml` — the daily run, which sends through the same mailbox and needs the
  repository secrets `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` to be armed.
