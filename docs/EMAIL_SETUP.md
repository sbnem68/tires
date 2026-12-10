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
| Transport | `NOTIFY_TRANSPORT` | `auto` (choose like before), `smtp`, `console`, `none` |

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

## What the three transports mean

| Transport | What happens | When it is right |
|---|---|---|
| `smtp` | A real message leaves through the configured host | Live |
| `console` | The message is written to the server log and recorded, not delivered | A developer's machine, and today's staging host |
| `none` | The message is recorded and skipped | A deployment that must not send at all |
| `auto` | `smtp` if a host is configured, otherwise `console` in development and `none` in production | A deployment that has not been configured yet |

`can_deliver()` answers the only question that matters — would a message sent right now actually reach
an inbox — and it is the same answer the settings screen shows at the top and the health check reports.
It requires **a host and a password**, not a host: `transport: auto` with a host saved already answers
`smtp`, so a host alone used to say "delivering" about a connection with nothing to authenticate with,
while the screen correctly said "nothing can leave yet". Both now say the same thing.

## Who hears from it

- **Shops** are written to at the address on their own shop record, which an owner sets on the shop in
  `/admin/shops` (or `PATCH /api/admin/shops/{id}` with `{"email": "..."}`). A shop with no address
  cannot be written to at all, and the settings screen counts them: "Shops that can be written to: 4 of
  6", with the names of those that are missing.
- **Drivers** are written to at the address they gave on the request. Nothing is stored before they ask.
- **The desk** is written to at every named account's address plus the desk address, which is the
  fallback when no account has one.

## When it is not working

| Symptom | Look at |
|---|---|
| "Messages are recorded but nothing leaves the server" | Transport is `console`/`none`, or `smtp` with no host |
| "Saved, but nothing can leave yet" | Host saved, no password on file |
| The test fails with `535` or `534` | Wrong password, or an app password was needed and the login password was used |
| The test fails with a timeout | Wrong port (587 vs 465) or a host firewall blocking outbound SMTP |
| Messages deliver but links 404 | `public_app_url` points at localhost or at an old host |
| A shop never receives anything | That shop's `email` is null; see "Who hears from it" |

## Related

- `backend/email_settings.py` — the module, the provider presets, the validation rules.
- `backend/notifications.py` — the transport itself, and `can_deliver`.
- `backend/emails.py` — the words, the kinds, and the `email_messages` record.
- `/admin/settings` — the screen (owner only).
- `.github/workflows/shop-nudges.yml` — the daily run, which sends through the same mailbox and needs the
  repository secrets `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` to be armed.
