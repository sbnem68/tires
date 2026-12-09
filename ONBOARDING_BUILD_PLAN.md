# The build plan: from a signed shop to features it can actually use

Written 2026-12-09 in answer to Sam's ask: *"make sure the onboarding all the way to usable features is
finished planned, and let's start the build."*

Two plans already exist and neither is replaced here:

- `ONBOARDING_SHOPS.md` — the shop's first ten minutes, as a sale (beats 1-4, the desk card, the close).
- `PROPOSAL_SHOP_NUDGES.md` — what keeps the promise after week one (five triggers, one switch, one link),
  with its seven decisions taken in section 10.

This document is the seam between them and the code: what exists today, what the two plans assume that
does not exist yet, the gaps neither document names, the order the work has to happen in, and what
"usable" means as a test rather than a feeling.

## 1. What "usable" means

A shop is usable when all eight of these are true without an operator touching the database:

| # | The shop can... | Backed by | Status |
|---|---|---|---|
| 1 | Be signed from a prospect and get a link | `prospects.convert`, `POST /api/admin/prospects/{id}/convert`, `/admin/prospects` | built |
| 2 | Open the link and see only its own prices | `/shop/{token}`, `intake.shop_from_token` | built |
| 3 | Put a first price in | `POST /api/shop/{token}/offers` (lands as draft) | built, but needs an operator to publish |
| 4 | Be visible to drivers the moment it has one honest price | activation rule (§3.1) | built in AG-0073 |
| 5 | Change a price and have the change reach drivers | `PRICE_SELF_PUBLISH_BAND` with a floor and a ceiling (§3.2), retuned in AG-0096 | built in AG-0073 |
| 6 | Confirm all four prices in one tap | `POST /api/shop/{token}/offers/confirm-all` | built in AG-0073 |
| 7 | Turn reminders off and on | `shops.nudge_opt_in`, `/shop/{token}/quiet` | built in AG-0073 |
| 8 | Receive a request, answer it, be quoted, be paid per install, receive a receipt | `routing`, `shop_reply`, `quotes`, `visits`, `receipt` | built, unproven with a real shop |

The two plans describe the first ten minutes (1-6) and the loop after them (7-8). What was missing from
both is the transition at the centre: **nothing in the current build flips a shop from `onboarding` to
`active`, so items 3-8 are all gated behind an operator action nobody has been told to take.** That is
the first thing to build, and it is why this slice is the loop, not the wizard.

## 2. What is actually in the code today (measured, not assumed)

- `intake.confirm_offer` sends any price change to `status=draft` with "sent for publishing"
  (`intake.py:331-341`). Correct for a first listing, wrong for a shop tapping "edit" in an email.
- `offers.public_offers_query` refuses every offer from a shop whose `status != "active"`
  (`offers.py:365`) and `prospects.convert` creates the shop as `onboarding` (`prospects.py:351`).
  A shop can therefore hold four perfect prices and be invisible with no screen saying so.
- The shop's own page reports `summary.live` — the freshness state of its offers — but never says
  whether drivers can see them. A shop sees "4 live" while the public API returns nothing.
- `receipt.receipt_text` ends with "open your own link for this week's prices" and does not contain the
  link (`receipt.py:247`). The URL helper lives in `admin_api._intake_url` (`admin_api.py:639`).
- There is no `confirm-all` route, no quiet route, no `nudge_opt_in`, no `went_live_at`, no
  `PRICE_SELF_PUBLISH_BAND`, and no onboarding columns (`avg_set_cents`, `wanted_sets_week`,
  `onboarding_step`). `grep -rn "confirm-all" backend frontend/src` returns nothing.
- `notifications._send` sets `From`, `To` and `Subject` only; there is no `EMAIL_REPLY_TO`
  (`notifications.py:264-268`) while the receipt invites a reply.
- Test baseline on this sandbox, reproduced from an empty database on 2026-12-09: backend 436 passed /
  14 by-design failures; migration head `0012`.

## 3. The gaps neither plan names

### 3.1 Activation needs a record, and a demo exception

The nudge plan decides a shop flips to `active` when it has one fresh confirmed price,
`install_capacity_per_day > 0` and an address. Two things were left open:

- **When it happened.** An operator screen that says "went live" needs a timestamp, so
  `shops.went_live_at` is written at the flip and never rewritten.
- **Demo shops.** `is_demo` shops must not be flipped by a rule meant for real partners; a demo shop's
  status stays whatever the scenario script set. This is a test, not a comment.

A paused shop is not re-activated by this rule: only `onboarding` flips, and only on a fresh *active*
offer. Anything else is a state the operator changes deliberately.

### 3.2 The publish band has to say what it did

A price change inside ±30% of the shop's last confirmed price publishes immediately, stamped
`confirmed_via="intake"`. Outside the band it holds for review. Both outcomes need a sentence the shop
can act on, and the band needs to be one constant so the operator screen and the tests read the same
number. Edge cases the plan left implicit:

- A change on a **paused** offer never republishes it.
- The band is measured against the price the shop last stood behind, not the price in the body.
- The first price on a brand-new offer is not a "change" and keeps the operator gate (`add_offer` is
  unchanged). The band exists for re-pricing, not for opening a listing.

### 3.3 The shop page has to tell the truth about visibility

`shop_view` gains one block — `visibility: {showing, reason, went_live_at}` — built from the same
`offers.shop_visibility_reason` the operator screen uses, so the shop and the desk never say different
things. Without it, Beat 3 of the onboarding teaches a shop to confirm prices that no driver can see.

### 3.4 Beat 2's preview cannot be a second component

`ONBOARDING_SHOPS.md` §7 requires one card on three surfaces, driven by `serialize_public_offer`. The
preview is therefore a *mode of the shop view* — one offer, rendered by the public serializer, flagged
`is_preview` — not a new component with mock data. This is a constraint on the wizard slice, recorded
here so the wizard does not get built twice.

### 3.5 The receipt's link is a P0 item that needs no credential

Adding the link to the receipt is the single change worth making regardless of SMTP, because the receipt
already tells shops to open a link it never includes. It is in slice 1.

### 3.6 What Sam must supply, and when

- **SMTP (D2)** and a `EMAIL_REPLY_TO` mailbox — blocks every send, so it blocks slice 3 (nudges), not
  slices 1-2. Slice 1 sets the header so the day SMTP is armed every message is replyable.
- **Railway environment variables** — not touched from here; deployment stays out of scope.
- No product decision is outstanding. Section 10 of the nudge plan took them.

## 4. The slices, in order

Each slice is one branch, one push, one `AGENT_LOG.md` entry, green before the next. "Green" means the
backend suite at 14 by-design failures no worse than baseline, the frontend suite at 243 of 243 plus the
new tests, and the production build compiling.

### Slice 1 — the loop closes without a person (built in AG-0073, merged as PR #10, on `main`)

Backend: `PRICE_SELF_PUBLISH_BAND`, `intake.confirm_all`, `offers.maybe_activate`, `shops.went_live_at`
and `shops.nudge_opt_in` (migration `0013`), `POST /api/shop/{token}/offers/confirm-all`,
`POST /api/shop/{token}/quiet`, `intake.intake_url` with `admin_api` delegating to it, the link in
`receipt_text`, `EMAIL_REPLY_TO` on outbound mail, and a `visibility` block in `shop_view`.

Frontend: "These are still right — confirm all four." on `ShopPage`, the reminder switch, a
`/shop/:token/quiet` confirmation page, and the "not showing to drivers yet, because…" line.

Tests: `backend/tests/test_shop_onboarding_loop.py` (band publishes inside, holds outside, paused stays
paused, activation fires once and never on demo, confirm-all counts and skips drafts, quiet toggles,
receipt carries the current token, shop view tells the truth) and `ShopPage.test.jsx` additions.

### Slice 2 — the first ten minutes (built in AG-0074, merged as PR #11)

`Shop.avg_set_cents`, `wanted_sets_week`, `onboarding_step` (migration `0014`); the four beats as one
route `GET /shop/{token}/start` plus small writes; the desk-card preview from `serialize_public_offer`;
the arithmetic from the shop's own numbers; resume where they stopped.

### Slice 2, second half — after the call (built in AG-0076, merged as PR #13)

The shop's details, checked by the shop: `intake.save_profile` and `POST /api/shop/{token}/profile` on
beat 1, pre-filled from the call, sending only what the shop changed, with a missing capacity or address
fixing itself through `offers.maybe_activate`. Delivery of the link during the call:
`emails.shop_welcome` (`shop:{id}:welcome`, never rotating an existing token) and
`POST /api/admin/shops/{id}/welcome` behind an **Email it** button. The whole flow, call to quiet shop, is
written down in `SHOP_AFTER_THE_CALL.md`, including the two emails still missing.

### Slice 3 — the nudges (built in AG-0078; delivery layer merged earlier as AG-0075, PR #12)

`backend/nudges.py`, `shop_nudges` table (migration `0016`), `GET /api/admin/nudges/due`,
`POST /api/admin/nudges/run`, `shop-nudges.yml`, the suppression rules as tests. Its first two messages are
named in `SHOP_AFTER_THE_CALL.md` §11: a 24-hour reminder for a shop that never opened its welcome link,
and a shop-facing "your prices stopped showing" note carrying the one tap that fixes it. **Built**, with
three triggers rather than five: `onboarded` duplicates `emails.shop_welcome` (AG-0076) and `weekly_confirm`
belongs inside the weekly receipt, so both were dropped rather than sent twice. **Still blocked on SMTP for
sending**: `shop_nudges` records `held` and the module runs on the console transport.

### Slice 4 — the operator's half (built in AG-0078)

`/admin/shops` gains "went live at", anything self-published in the last seven days, and the demand
signal ("11 drivers in Hamilton wanted 205/55R16 and you had no price") counted from
`lead.tire_size_normalized`.

### Slice 5 — the driver's half (built in AG-0078)

The pair → set-of-four line where the same shop has both prices. Small, and last because it needs no
approval and no credential.

## 5. How each slice is judged

The five numbers in `ONBOARDING_SHOPS.md` §9, all from rows the product already writes: minutes from
first screen to first confirmed price, share of shops with four prices inside seven days, share reaching
the request preview, first-request answer rate, and whether a price is still live in week three.

A slice is not done because the tests pass. It is done when the fixture shop in the test can be walked
from `onboarding` to `active` to a recorded install with no operator write between steps 3 and 8 of §1.

## 6. Rails that do not move

The product model in `ROADMAP.md` 1a (the driver finds the tires first; availability is confirmed with
the shop after the ask), no invented numbers or social proof, no analytics or cookies, the public API
read-only except the named routes, demo data behind `is_demo`, and secrets only in environment variables.
`AGENTS.md` still governs: claim before building, one slice one push, log in the same commit.
