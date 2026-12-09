# The relay, end to end: what is wired, what is tested, what is still missing

Written 2026-12-09 by Perplexity Computer (`/root`), logged as **AG-0090**. Scope of this session: read
the repository and the hosted Supabase project, trace the relay from a driver's request through the desk
to a shop and back to the driver, prove that wiring with one test that walks the whole path, and make the
email layer configurable from the admin screen instead of only from the host's environment.

Nothing here is deployed, tagged or migrated on the hosted database. The hosted project stays at
migration `0017` until Sam says otherwise (`AGENTS.md`: checkpoint 7 onward needs explicit approval; never
migrate a hosted database without it).

---

## 1. The path, in the order it happens

The product model in `ROADMAP.md` section 1a is the spine of this table: the driver finds the tires first,
the request is the gate, and availability is confirmed with the shop after the ask. Every row below is one
hop of that model, with the code that carries it and the tests that pin it.

| # | Hop | Route | Code | Test |
|---|---|---|---|---|
| 1 | Driver submits a request | `POST /api/public/leads` | `leads.validate` → `leads.create_lead`, `leads.notify` | `test_checkpoint7_leads.py`, `test_relay_end_to_end.py` |
| 2 | The desk sees it | `GET /api/admin/desk`, `GET /api/admin/relay/queue` | `desk.today`, `relay.queue` (`_waiting`, `_recheck`, `_awaiting_shop`, `_gone`, `_nudge`) | `test_checkpoint9_desk.py`, `test_checkpoint9_desk_recheck.py`, `test_checkpoint9_desk_gone.py` |
| 3 | Operator picks the shop | `POST /api/admin/leads/{id}/assign` | `routing.assign` → `routing.candidates` (ranked, size-aware), event `shop_assigned` | `test_checkpoint9_relay.py` |
| 4 | Operator asks the shop | `POST /api/admin/leads/{id}/ask` | `routing.send_alert` → `shop_reply.issue_token`, `shop_reply.links`, `emails.send("shop_request")` | `test_checkpoint9_relay.py`, `test_relay_end_to_end.py` |
| 5 | Shop answers on its own link | `GET/POST /api/public/shop-reply/{token}` | `shop_reply.public_state`, `shop_reply.record` → `routing.record_answer` | `test_checkpoint9_shop_reply.py`, `test_checkpoint8_availability.py` |
| 6 | A yes writes its own quote | (inside hop 5) | `quotes.auto_quote_after_answer` → `quotes.create` → `quotes.send_link` | `test_checkpoint10_auto_quote.py` |
| 7 | Driver opens the quote | `GET /api/public/quotes/{token}` | `quotes.serialize`, `quotes.checked` | `test_checkpoint8_quote_link.py` |
| 8 | Driver accepts, or asks for a recheck | `POST /api/public/quotes/{token}/accept`, `.../recheck` | `quotes.accept`, `quotes.request_recheck` | `test_checkpoint8_quote_booking.py`, `test_checkpoint10_recheck.py` |
| 9 | Desk books the visit | `POST /api/admin/leads/{id}/booking` | `quotes.book` (needs an accepted, unexpired quote and the shop's window) | `test_checkpoint8_quote_booking.py` |
| 10 | Desk records the visit | `POST /api/admin/leads/{id}/visit` | `visits.record` → creates the `installs` row with the shop's referral fee | `test_checkpoint10_visit.py` |
| 11 | Shop gets a receipt | `GET /api/admin/shops/{id}/receipt`, `POST .../receipt/send`, `POST /api/admin/receipts/run` | `receipt.shop_receipt`, `receipt.receipt_text`, `receipt.run_receipts` | `test_checkpoint9_receipt.py`, `test_checkpoint9_receipt_scheduler.py` |
| 12 | Every message is answerable | `GET /api/admin/emails` | `emails.send` → `email_messages` (status `sent`/`held`/`failed`/`skipped`) | `test_emails.py` |

### The one test that walks all twelve

`backend/tests/test_relay_end_to_end.py` (new this session) is a single scenario that never stubs the
relay: a request arrives through the public route, the operator assigns and asks, the shop answers
"confirmed" on its own token, the auto-quote email goes out, the driver accepts on the public quote page,
the desk books from the shop's window, the visit is recorded as `came`, and the shop's receipt is read
back with one install and `owed_cents` equal to the shop's configured referral fee (4000 here).

Two assertions were wrong when first written, and the correction is the useful part:

- The public request response has no id. It is keyed by `idempotency_key` (`{"lead": {"reference",
  "status"}, ...}`), so the test looks the lead up by the key a driver would resend.
- `receipt["installs"]` is a count, not a block; the money lives under `receipt["referral"]`.

Both are the kind of shape mismatch a hand-written UI would hit, which is why they are now pinned by test.

---

## 2. Failure modes found by reading, ranked by whether a driver feels them

**A shop with no email address stops the ask, and says so.** `routing.send_alert` refuses with 409:
"Add an email address for {shop} before asking. A call works too - record it as \"asked by phone\"." That
is the right shape - a phone call is a legitimate path and the lead can still progress - but it means the
live database cannot send a single ask today: **all four shops on the hosted project have no email
address** (measured 2026-12-09). The new settings screen counts this out loud ("0 of 4 shops have an
address") rather than letting the operator discover it at the ask.

**A send that fails does not lose the words.** `emails.send` records `skipped` (no address), `held` (no
transport) or `failed` (transport error) with the error string, and `send_alert` still writes the lead
event `shop_alert_failed` before raising 502. So "we asked and it bounced" is answerable later.

**A transport that is not configured is not a crash.** With no mailbox, `notifications._send` returns
`{"ok": false, "transport": "none"}` and the message is `held`, not `failed`. This is why the hosted
environment can run with SMTP unset and still look coherent in the emails panel.

**Nothing can be asked twice.** `emails.send` takes a `dedupe_key` per kind and returns the existing row
instead of sending again, and `routing.send_alert` refuses when `lead.shop_confirmed_at` is set. A desk
run that repeats is safe.

**The quote cannot be invented.** `quotes.create` needs the shop's recorded answer and `quotes.book` needs
an accepted, unexpired quote; the booking's `appointment_at` comes from the shop's own reply window. This
is the product model expressed as a precondition rather than a UI convention.

**A driver never sees another driver's data.** The quote and the shop reply are both token-addressed
(`quotes._token`, `shop_reply.issue_token`), and the public replies are GET-safe: a mail scanner fetching
the shop link cannot answer on the shop's behalf.

---

## 3. Email: from three environment variables to a screen an owner can use

Before this session, `notifications` read `SMTP_HOST` / `SMTP_USER` / `SMTP_PASSWORD` / `EMAIL_FROM` and
friends straight from the process environment. On the host that meant the answer to "the ask did not
send" was a Railway variable edit and a redeploy, and the desk could not even see what was configured.

What now exists:

- `email_settings` (migration `0018`, single row `id = 1`): transport, host, port, user, password,
  STARTTLS, From, Reply-To, desk address, public app URL, plus when it was last changed and last tested.
- `backend/email_settings.py` resolves **saved value first, environment second**, with a 15 second cache.
  `auto` preserves the previous behaviour exactly: SMTP when a host is configured, otherwise the console.
- A blank field hands that setting back to the environment; a blank password keeps the stored one unless
  the caller says `clear_password: true`. The password is never returned - the page is told only whether
  one is on file.
- `GET/PUT /api/admin/settings/email` and `POST /api/admin/settings/email/test`, owner-only, on the
  `test_checkpoint2_no_writes.py` allow-list with a comment saying why.
- The test button sends through `emails.send` with the new kind `settings_test` (audience `admin`), so the
  proof goes down the same wire as the real messages and is recorded beside them.
- `frontend/src/pages/AdminSettingsPage.jsx` at `/admin/settings`, linked from the admin nav as "Email",
  owner-only behind `<AdminGate role="owner">`. Each field shows the value in use and where it came from
  (saved here / from the deployment / automatic / not set), because "why is it sending from that address"
  is the question an operator actually asks.

Settings tests: `backend/tests/test_settings_email.py` (14) and `frontend/src/pages/AdminSettingsPage.test.jsx`
(6). The end-to-end test does not touch the settings table - it runs on the environment path, which is the
one the existing suites pin, and the settings suite covers the override path.

---

## 4. The hosted project, measured this session

Read-only queries against `yhvnhzkwbvbfpozofjnw` ("sbnem68's Project", us-east-1):

| Table | Rows |
|---|---|
| `alembic_version` | `0017` |
| `shops` | 4 (all `active`, all demo, **none with an email address**) |
| `shop_offers` | 40 |
| `leads` | 1 |
| `quotes` | 0 |
| `email_messages` | 0 |
| `admin_users` | 0 |
| `installs` | 0 |

What that means, stated plainly:

1. **The relay has never run on the hosted database.** One lead, no quotes, no installs, no emails. The
   evidence that the wiring works is the test suite, not production traffic.
2. **The desk on the host is still the shared-token desk.** Zero named accounts means the access portal
   (migration `0017`) has nobody to email a link to; the `ADMIN_TOKEN` path still resolves to an owner
   named "shared token".
3. **No shop can be emailed until addresses are added.** Four active shops, four missing addresses. That
   is a data task, not a code fix, and it is the single blocking item for a live ask.
4. **Nothing on the host can deliver mail.** The settings row does not exist there yet (migration `0018`
   is local only), and SMTP is unset, so messages would be `held`.

---

## 5. What this session changed

| File | Change |
|---|---|
| `backend/models.py` | `EmailSettings` model |
| `backend/alembic/versions/0018_email_settings.py` | new migration, no seed row |
| `backend/email_settings.py` | new module: resolution, validation, save, serialize, test-send |
| `backend/notifications.py` | transport, From, Reply-To, desk address and public app URL read through `email_settings` |
| `backend/emails.py` | `settings_test` kind |
| `backend/admin_api.py` | three owner-only routes |
| `backend/tests/test_settings_email.py` | new, 14 tests |
| `backend/tests/test_relay_end_to_end.py` | new, 3 tests, the whole path |
| `backend/tests/test_checkpoint2_no_writes.py` | the two new write routes added to the allow-list, with a reason |
| `frontend/src/lib/settingsApi.js` | new |
| `frontend/src/pages/AdminSettingsPage.jsx` | new |
| `frontend/src/pages/AdminSettingsPage.test.jsx` | new, 6 tests |
| `frontend/src/App.js`, `frontend/src/components/admin/AdminNav.jsx` | the route and the owner-only link |
| `frontend/src/components/admin/AdminNav.test.jsx` | the owner now sees seven screens, not six |

Suite state: backend **556 passed / 14 by-design deselected** (539 before, +14 settings, +3 end to end);
frontend **288 passed across 28 suites** (282 before, +6); `yarn build` compiles.

---

## 6. What is still open

- **Shop email addresses on the live database.** Four shops, none reachable. The settings screen now
  reports it; adding the addresses is an owner edit on `PATCH /api/admin/shops/{id}`.
- **`0018` is not on the host.** Merging a branch that carries it will apply it, because
  `backend/railway.json` runs `alembic upgrade head` as the start command. That is why this branch is not
  merged and not deployed.
- **Nobody is a named account on the host.** Until one exists the access portal has no recipient, and the
  owner-only settings screen can only be reached with the shared token - which is fine for the first
  sign-in, and is the path Sam is on today.
- **The `shop_request` link a shop receives is only as good as `public_app_url`.** If that setting is
  wrong, the shop gets a link that does not resolve, and the ask silently becomes a phone call. The
  settings screen shows where that value comes from for exactly this reason.
