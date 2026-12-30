# Shop conversion audit: the two doors to "ready for installs"

**When:** 2026-12-28. **Scope:** every path a shop can take to become live for installs, walked in
code and pinned with end-to-end tests. Nothing was deployed, no migration was run, and no production
database was touched.

Two doors lead to the same place, and they are not symmetric:

- **Door 1, self-serve.** A shop that has never heard of us finds the site from an outside link, lands
  on the shop lander, asks to join, and the desk approves it.
- **Door 2, operator-called.** Sam calls a shop, the shop says yes, and the desk sends the link while
  the person is still on the phone.

"Ready for installs" is not a status somebody sets. It is three facts the code checks in
`offers.maybe_activate` (`backend/offers.py`): one fresh, confirmed price; an install capacity above
zero; and an address. When all three are true for an `onboarding` shop, it flips itself to `active`,
writes `went_live_at` once, and sends exactly one "you are live" email. The public results query
(`offers.public_offers_query`) applies the same gates, so "active" and "a driver can see it" cannot
drift apart.

## 1. Door 1: found us from an outside link

| Step | Where it happens | What the shop sees |
|---|---|---|
| 1. Lands on the shop lander | `/for-shops` (`frontend/src/pages/ForShopsPage.jsx`) | One page, jump link to the form, one form |
| 2. Sends the request | `POST /api/public/shop-apply` (`backend/public_api.py`, `backend/shop_apply.py`) | Confirmation with a short reference, and real local demand or an honest empty snapshot |
| 3. Hears back | `emails.shop_application_received` | "We received your request", what happens next, the plain fee deal |
| 4. The desk is told | `emails.admin_shop_application_alert` | Desk email naming the shop, the location, contact and installs/day, with a link to `/admin/prospects` |
| 5. Desk reviews | `GET /api/admin/shop-applications`; `frontend/src/pages/AdminProspectsPage.jsx` | The pending request in the queue the alert points at |
| 6. One-click approval | `POST /api/admin/shop-applications/{id}/approve` | A real `Shop` in `onboarding`, a minted private link, and `emails.shop_welcome` sent automatically |
| 7. Four beats | `GET /api/shop/{token}/start` | The details from the application pre-filled, so the shop corrects rather than retypes |
| 8. First price | `POST /api/shop/{token}/offers` | "That is your first price, and it is showing to drivers now" |
| 9. Live | `offers.maybe_activate` + `emails.shop_went_live` | One unprompted email saying it is live |
| 10. Ready for installs | `GET /api/public/offers`; `GET /api/admin/shops` | A driver can be shown the price, and the desk row says `showing` with no reason to explain a blank |

Applications are accepted for any geography. A city we have not opened yet still saves cleanly and can
be approved into a `planned` city; in that case the start page withholds the driver link
(`driver_link` is empty) rather than handing out a funnel URL that cannot work yet.

## 2. Door 2: signed by the operator after a call

| Step | Where it happens | What the shop sees |
|---|---|---|
| 1. The yes | `POST /api/admin/prospects/{id}/convert` (`backend/prospects.py`) | A shop in `onboarding`, carrying the prospect's address and phone, capacity from the call (default 4) |
| 2. The link goes out | `POST /api/admin/shops/{id}/welcome`, or the send action on `frontend/src/pages/AdminShopsPage.jsx`, or the desk's "Send link" on `AdminDeskPage.jsx` | `emails.shop_welcome`: the start link, the bookmark, five minutes, the fee, "only when a driver turns up" |
| 3-6. The same last stretch | start beats, first price, activation, public visibility | Identical to Door 1 from step 7 onward |

The welcome mail is deliberately sent as its own action, so it can go out during the call rather than
depending on somebody remembering later. Re-sending never rotates the link; rotating it is a separate,
explicit request.

## 3. What already works, verified

- Any-geography applications, with honest local demand and no invented counts
  (`backend/shop_apply.py`, exercised by `tests/test_shop_onboarding_self_and_photos.py`).
- Approval creates the shop, mints the link and sends the welcome mail in one call, and is refused if
  the application was already approved (`shop_apply.approve`).
- The conversion carries the counter facts forward: address and phone from the prospect, capacity from
  the call (`prospects.convert`), so the shop's four beats are corrections, not a blank form.
- Activation is self-service and bounded: only `onboarding` flips, demo shops never flip, and the
  live email is deduped per shop (`offers.maybe_activate`).
- The follow-up reminders exist and are disciplined: `first_price_missing`, `request_waiting` and
  `dormant`, one per shop per 24 hours, nothing when the switch is off, every decision logged in
  `shop_nudges` (`backend/nudges.py`). The two reminders the proposal suggested but the build leaves
  out are left out on purpose and explained at the top of that module.
- Money is only attached to a completed install, at the rate on the shop's own record
  (`docs/SHOP_VALUE_MAP.md` section 1).

## 4. Gaps found, with advice

Severity is about a shop that is otherwise ready being lost, not about tidiness.

| # | Severity | Where | What happens today | Why it costs a shop | Advice |
|---|---|---|---|---|---|
| G1 | High | `prospects.convert` and `POST /api/admin/prospects/{id}/convert` (`backend/prospects.py`, `backend/admin_api.py`) | Converting a prospect creates the shop but does **not** mint the link or send the welcome. The operator must then send it as a second action. | If the send is missed, the shop has no link. The `first_price_missing` reminder still fires later, but with no token the sentence falls back to "your page" with no URL (`nudges.nudge_text`), so the reminder cannot be acted on. The only recovery is a person noticing. | Mint the intake token inside `convert` (cheap and idempotent), so every later surface can always produce a working link. Then make the convert success panel offer "Send the link now" as the next step, since that is the one moment the shop is still on the phone. **Closed in AG-0269:** `prospects.convert` mints the token, the convert response returns `intake_url` and `start_url`, the prospects page shows a send-now banner, and `backend/tests/test_convert_mints_intake_token.py` holds the reminder and welcome reusing the same link. |
| G2 | Medium | `frontend/src/App.js` routes | Only `/for-shops` exists. A plausible outside link such as `/partners`, `/join`, `/apply`, `/onboarding` or `/shops` falls through to `/:citySlug` and renders the city page for a city named "partners", not the shop lander. | An ad, a flyer or a partner's link with a guessed path sends an interested shop to a page about a city that does not exist. The visitor most likely to convert is the one who typed the URL wrong. | Add explicit redirects to `/for-shops` for the short list of shop-intent aliases, above the dynamic city route, and one "Are you a shop?" link on the not-found page. Keep the lander canonical so search results do not split. **Closed in AG-0277:** `/shops`, `/partners`, `/list-your-shop` (AG-0268) plus `/join`, `/join-us`, `/apply`, `/onboarding`, `/signup` and `/register` redirect above `/:citySlug`, the not-found page now carries a shop line linking the lander, and `frontend/src/App.test.jsx` pins every alias reaching the lander, a real city route staying with `CityPage`, and the not-found shop link. |
| G3 | Medium | `frontend/src/pages/AdminShopPage.jsx` | The shop history page was originally read-only: no send-link, no copy-link, no issue-link. | An operator who opens a shop from history to fix its onboarding had to go back to the list. | **Closed (verified in AG-0278):** `AdminShopPage.jsx` exposes send and resend welcome (`adminSendWelcome`) plus copy controls for `intake_url` and `start_url` beside the readiness gates, and an issue or rotate action, so the screen that explains a gate also opens it. |
| G4 | Medium | `backend/offers.py`, `backend/intake.py` | It was unestablished whether a first price in an unlisted `planned` city (`public_listing_enabled=False`) could reach a driver through `/api/public/offers` or the offer photo route. It could: the exact-size query had no city gate, so the leak was real. | An unopened market would serve offers and photos before launch, and the shop's own page said "showing to drivers now" while its city stayed hidden. | **Closed in AG-0278:** `offers.public_offers_query`, `offers.unconfirmed_offers_count`, `offers.why_not_public` (which also gates `public_offer_photo`) and `offers.shop_visibility_reason(..., city=city)` now enforce `City.public_listing_enabled`, `intake.add_offer` tells a planned-city shop its price is saved and waits for launch instead of claiming it is showing, and `backend/tests/test_ag0278_ops_capacity_and_planned_city.py` pins the whole flow. |
| G5 | Low | `frontend/src/pages/ForShopsPage.test.jsx` | The page's submit and demand-display paths were covered, but nothing pinned `for-shops-jump-form` targeting `#shop-apply-form` or the confirmation's reference and next-step copy. | A lander whose main button does not reach its form is a silent conversion leak, and it would pass every current test. | **Closed in AG-0278:** `ForShopsPage.test.jsx` pins `for-shops-jump-form` (`href="#shop-apply-form"`) and asserts the confirmation's reference and next-step copy. |

Recorded elsewhere and still open by design, not re-litigated here: `source=shop_link` billing $0 under
client-controlled attribution, shop photos that can reveal signage, and staging mail proving only that
`console` accepts a message. See `docs/SHOP_VALUE_MAP.md` section 4.

## 5. Recommendations, in order

1. **Mint the link at conversion.** It removes the only dead end found in a path that is otherwise
   complete, and it costs one call in a function that already has the session. Landed in AG-0269.
2. **Make "send the link" the next visible step after a yes,** on the convert success panel and on the
   shop history header. The product already believes the send belongs during the call; the interface
   should make the intended next action the nearest one. The convert panel landed in AG-0269; the shop
   history header is closed and verified in AG-0278.
3. **Catch the wrong-URL shop.** Redirect the short list of shop-intent aliases to the lander and add a
   shop line to the not-found page. This is the cheapest fix for traffic that arrives with intent and
   the wrong address. Landed in AG-0277.
4. **Pin planned-city behaviour** with a test before the next market opens, so the answer is a decision
   rather than an accident. Enforced on `City.public_listing_enabled` and pinned in
   `backend/tests/test_ag0278_ops_capacity_and_planned_city.py` in AG-0278.
5. **Keep the two doors symmetric.** Whenever Door 1 gains a convenience (a prefilled field, an
   automatic email), ask whether Door 2 gets it too, and the reverse. The asymmetry in G1 exists
   because approval and conversion were built in different slices.

UI notes: G3 (`AdminShopPage.jsx`) is verified closed in AG-0278 and G5 (`ForShopsPage.test.jsx`) is
pinned there, so both of these lower-priority notes are done.

## 6. Test coverage this audit adds

`backend/tests/test_shop_conversion_journeys.py` walks both doors in order and asserts the seams, not
just the endpoints: application accepted, shop confirmation and desk alert recorded with their words,
the request in the desk queue, one-click approval with a real welcome mail, pre-filled beats, first
price going live, the single `shop_went_live` mail, the price visible in public results, and the desk
row agreeing. Door 2 repeats the last stretch from a converted prospect through the welcome send.

`backend/tests/test_seed_shop_application_demo.py` pins the new demo seed: the pending application is
where the desk looks, re-running never queues a duplicate, and production refuses it.

Existing suites still own their ground: `test_shop_journey_end_to_end.py` (the link already in the
inbox), `test_shop_onboarding_self_and_photos.py` (application and approval endpoints, photos),
`test_shop_start.py` (the four beats), `test_checkpoint11_shop_onboarding.py` (signed shops visible to
drivers), `test_emails.py` (the words of every shop message), and
`test_ag0278_ops_capacity_and_planned_city.py` (planned-city offer and photo gating, same-day bay
capacity, rescue backup ranking and multi-size Rack Drop links).

What remains unproven, stated plainly: delivery to a real mailbox from staging (`console` only) and the
commercial policy choices recorded in `docs/SHOP_VALUE_MAP.md` section 4. The G2 alias routing is pinned
by `frontend/src/App.test.jsx` (AG-0277) and the G4 planned-city gate by the AG-0278 test.

## 7. Walking it on staging

- `python3 -m seed --with-test-shop` seeds a real, non-demo shop in Hamilton, already in `onboarding`
  with a link and a deliberately blank email, so the shop's own page can be walked from its first beat.
- `python3 -m seed --with-shop-application-demo` seeds one pending application in the desk queue
  (`Barton Street Tire (demo)`). Approve it on Admin → Prospects, then follow the link in the welcome
  mail it sends. It refuses to run in production, creates no shop of its own, and never appears to a
  driver. Applications have no `is_demo` column, so this row is kept out of production by the
  staging/development guard and by its explicit demo naming rather than by a flag.
- Staging email is `transport: "console"`: every message is recorded and readable in the admin record,
  but no mailbox receives it. Do not treat a console "sent" as proof of arrival.
- Live desk, rescue-ranking, capacity-preview, and mail readiness check (read-only by default):
  `BASE_URL="<approved-current-origin>" ADMIN_TOKEN="..." python3 backend/scripts/verify_live_desk_and_mail.py`
  (pass `--lead-id <uuid> --appointment-at YYYY-MM-DDTHH:MM` to check bay load for a picked day, and
  `--send-test-email you@example.com --require-live-mail` only when you intentionally want to send one
  owner test message through `/api/admin/settings/email/test`).

## 8. For future agents: the conversion micro-check

Before finishing any change that touches a shop-facing screen, email, seed or endpoint, ask these five
questions. They are the small areas where a shop is lost, and each one has already cost something:

1. **Does the shop have a working link at every moment it is told to do something?** A reminder without
   a URL is worse than no reminder (G1).
2. **Can an operator act from the screen that explains the problem?** If a page says a gate is closed,
   the control that opens it belongs on that page (G3).
3. **Does the outside link with a guessed path still reach the shop lander?** Traffic arrives with
   intent and the wrong address more often than with the right one (G2).
4. **Are the two doors still symmetric?** A convenience added to self-serve or to the called path
   should be considered for the other before the slice closes.
5. **Is the new promise provable?** If copy says "live in a minute" or "showing to drivers now", a test
   should show the public result, not just the row's status (`test_shop_conversion_journeys.py` is the
   pattern).

Record any new gap here rather than in a commit message, and add the test that would have caught it.
