# The logic of use: where the supply-side rules disagree with themselves

Written 2026-12-13 by Perplexity Computer `/root`, after reading the code paths and querying the hosted
Supabase project (`yhvnhzkwbvbfpozofjnw`) read-only. This is a review, not a build and not a plan. Every
number below was measured on 2026-12-13; every code claim names the file and function that makes it true.
Where a reading is an inference from code rather than an observation, it says so.

The question this answers: does the product's own logic hold together - do the definitions of "visible",
"ready", "askable" and "reachable" agree with each other and with the data the desk actually organises?

They do not, in five places. One of them is a latent-only divergence today (finding 6), and two of the
five popular readings of this codebase are wrong in ways that change what should be fixed first (findings
1 and 2 carry corrections). Those corrections matter more than the confirmations, because acting on the
wrong ones would build the wrong thing.

## Summary

| # | Claim | Verdict | Where it lives |
|---|---|---|---|
| 1 | Visibility and readiness disagree about whether a shop can be asked | **Partly true, and the framing is wrong** | `offers.maybe_activate`, `offers.shop_visibility_reason`, `routing.send_alert`, `frontend/src/lib/shopReadiness.js` |
| 2 | The imported supply cannot serve the product's gates | **True, but the desk's real blocker is the link, not email** | `prospects.py`, `AdminShopsPage.jsx` `NEEDS`, hosted data |
| 3 | Price freshness switches supply off passively | **True, with one mitigation the reading missed** | `offers.FRESHNESS_WINDOW_DAYS`, `intake.offer_state`, `nudges.py` |
| 4 | Sign-in recovery is circular | **True** | `access.request_admin`, `access.access_state`, `notifications.transport_name` |
| 5 | The core loop has never run against real mail | **True** | hosted `leads`/`quotes`/`installs`, host health |
| 6 | A live shop with no link is reported as blocked | **New - true on staging today** | `AdminShopsPage.jsx` bucket order |

## 1. Visibility and readiness disagree about whether a shop can be asked

The reading says a shop can go live and be visible while being impossible to ask, because activation and
visibility never check email but the relay refuses an ask without one. The code confirms the split:

- `offers.maybe_activate` flips `onboarding` to `active` on three facts only: a non-blank `address`, an
  `install_capacity_per_day` above zero, and `has_live_price`. No contact field is consulted.
- `offers.shop_visibility_reason` returns a refusal for exactly two conditions: capacity at zero, and
  `status != "active"`. Email is not one of its gates.
- `public_offers_query` repeats those same two shop gates in SQL; no contact column appears in it.
- `routing.send_alert` raises a 409 when `shop.email` is empty, with the text "A call works too - record
  it as \"asked by phone\"".
- `frontend/src/lib/shopReadiness.js` makes email one of four blocking gates, so the same shop can read
  "Not ready yet" on its checklist while being live and showing prices to drivers.

So there are three answers to one question: activation ignores contact, visibility ignores contact,
readiness treats it as disqualifying.

**The correction that changes the fix.** "Impossible to ask" is not the state the data shows. The phone
path is already first-class in the backend: `routing.mark_asked(..., how="phone")` records an ask made by
phone or in person, and the desk has a "Mark asked by phone" control in
`components/admin/LeadAvailabilityPanel.jsx`. Measured on the hosted database:

| Status | Shops | With email | With phone | With neither |
|---|---|---|---|---|
| `onboarding` | 343 | 0 | 342 | 1 |
| `active` | 4 | 4 | 4 | 0 |

342 of 343 onboarding shops are reachable by phone. A visible shop that cannot be emailed is askable by
the desk; that is the workflow the relay's own error message describes. The genuine hole is narrower and
sharper: a shop with **neither** email nor phone can be activated and shown, and one such row exists
today. It cannot currently activate, because it also has no capacity - so the hole is reachable by code
path, not yet by data.

What is missing is one definition of reachability used everywhere. `email or phone` is the honest
predicate; email alone is not, and phone alone is not. Readiness should report which channel exists
("email - asks go out automatically" versus "phone only - the desk calls"), activation should refuse a
shop with no channel at all, and visibility can keep ignoring contact because a price a driver can see is
not the same promise as a shop that answers. That last distinction is the one the current screens blur.

**Severity:** the inconsistency is real and cheap to hold in one place; the doomsday version of it is not
supported by the data. This needs Sam's word, because `AG-0155` already recorded the email gate as "a
judgement Sam can overrule".

## 2. The supply population does not fit the product's gates - and the desk's first blocker is the link

Measured, not inferred:

| Fact | Value |
|---|---|
| Shops | 347 (4 `is_demo`) |
| `onboarding` | 343, of which 0 have an email, 1 has a capacity, 1 has an intake token |
| `active` | 4, all demo, all with email and capacity |
| Prospects | 1,511, all `not_contacted` |
| Leads / quotes / installs | 1 / 0 / 0 |

So the import optimised for coverage while the unit of value is one shop that can answer a request. That
part of the reading is right.

**The correction.** The reading says 343 rows land in "No email" and "No installs a day" at once and that
"Live" holds four demos. The desk does not work that way. `AdminShopsPage.jsx` assigns each shop exactly
one bucket through `firstBlocking`, which walks `NEEDS` in order until a test matches. Replaying that
order against the hosted data gives:

| Bucket | Shops | Of which demo |
|---|---|---|
| No link yet | 344 | 2 |
| Live for drivers | 2 | 2 |
| No email | 1 | 0 |

"Prices not showing" and "No installs a day" are empty, because every shop with an active offer is either
showing or has no link yet, and the link test comes first. Two consequences:

- The dominant blocker is **no intake link** (342 real shops), not no email. The first bulk action the
  product needs is issuing links, not collecting email addresses.
- The "Live" bucket is two demos, not four, because the other two demos have no token and are bucketed as
  blocked before the live test is reached - which is finding 6.

This still supports the reading's conclusion: no real shop can currently be asked anything, and the missing
piece is a bulk path from imported prospect to callable shop. But it changes what that path does first.
Issuing a link and capturing three fields (email, capacity, a first price) is the work; a phone campaign to
collect email addresses is not the bottleneck the data describes.

## 3. Price freshness switches supply off, and the lapse is passive

`offers.FRESHNESS_WINDOW_DAYS = 7`; `has_live_price` and `public_offers_query` both require
`coalesce(confirmed_at, created_at) >= now - 7 days`. A price confirmed on a Monday stops showing the next
Monday. A stale price is worse than none, so the rule is defensible; the failure is that nothing pushes a
reminder before the boundary.

**The mitigation the reading missed.** The shop's own page already names the state:
`intake.offer_state` returns `expiring` when fewer than two days remain in the window, with the copy
"Showing to drivers, but this confirmation is nearly a week old." So the warning exists - but it is
pull-only. It requires the shop to open its link, and exactly one onboarding shop has one. The weekly
receipt and the nudges that would prompt reconfirmation travel by email (`nudges.py`), which per finding 2
no real shop has. The desk's own "in the order they expire" ordering in `desk.py` covers leads and
receipts, not price freshness.

So: the supply decays quietly from the shop's point of view, and the one surface that would tell it so is
the one most shops cannot open. A desk-side "goes dark in 2 days" list, independent of email, is the cheap
fix; a scheduled reminder is the expensive one, and it is blocked on SMTP regardless.

## 4. Sign-in recovery is circular

`access.request_admin` mints a one-time link and emails it. On a host whose transport is `console`,
`notifications.transport_name` logs the message instead of delivering it, `access.access_state` reports
`can_email: false`, and the page says to check the log for the link. The host reports `console` with
`delivers: false`.

That leaves recovery as: read the server log, or set an environment variable. `AGENTS.md` records that the
shared `ADMIN_TOKEN` works only while no live owner account exists (or with
`ADMIN_ALLOW_SHARED_TOKEN=true`), and one owner exists, so the bootstrap door is closed. A second owner, or
a documented break-glass route, removes the single point of failure; today there is exactly one account
that can let anyone in, and its only self-service path runs through a mailbox that does not deliver.

This is a real operational risk with a cheap fix that is entirely within existing design: a second owner
account costs one command (`python -m adminauth --name ... --role owner`), and the break-glass route is a
decision about which environment variable is acceptable to document.

## 5. The core promise has never run against real mail

1 lead, 0 quotes, 0 installs, in the entire history of the hosted database, with the host on the console
transport. The end-to-end relay test walks the flow against the console transport, which proves the wiring
and nothing about deliverability, batching, bounces, or what a shop does with the email when it lands.

This is not a code defect. It is the highest-risk integration in the product and the least exercised, and
it is blocked behind a missing SMTP credential rather than engineering work. Every claim that the loop
works is an inference from code and stubs, and this document does not change that.

## 6. New: a live shop with no link is reported as blocked

`AdminShopsPage.jsx` orders its buckets `not_showing`, `no_link`, `no_capacity`, `no_email`, `live`, and
`firstBlocking` returns the first match. A shop that is live and showing prices but never needed an intake
token therefore matches `no_link` first and is filed as blocked, with "No link yet" as its next step, even
though drivers can already see its prices.

This is observable today: four demo shops show prices, but only two have tokens, so two live shops are
bucketed as "No link yet". On staging the consequence is a misleading count; for a real shop activated by
an operator the risk is lower, because `maybe_activate` emails the went-live notice through
`emails.shop_went_live`, which mints a token when one is absent. The fix is ordering, not logic: test
"live" before "no link", or make the link bucket exclude shops that are already showing. It needs a
frontend test update because the suite pins the bucket copy.

## Latent, not live

`showing` in `admin_api._shop_row` is `len(fresh)` where `is_fresh` reads only the confirmation window; the
public query additionally requires `valid_until >= now`. A price confirmed this week but past its own end
date would therefore count as showing on the desk and be invisible to drivers. Measured today: 0 of 40
active offers are past `valid_until`, so the divergence is latent. It is worth a test rather than a fix.

## What I checked and found sound

- A paused shop cannot slip through the readiness price gate: `showing` is forced to zero whenever
  `shop_visibility_reason` returns anything, so a paused shop fails that gate and the reason names the
  pause in the backend's own words.
- `has_live_price` reads the database rather than the loaded collection, which correctly fixes the
  first-price-invisible bug the older code had.
- The relay's refusal without email is honest and actionable: it names the shop, says a call works, and
  tells the operator what to record. It is the rest of the system that fails to agree with it.

## Recommended order

1. **Decide the reachability definition** (finding 1) - `email or phone`, one function, used by activation
   and readiness. Everything else in the supply flow inherits this answer, so it is the wrong thing to
   build around. One word from Sam unblocks it.
2. **Bulk link issuance and the three-field capture** (finding 2) - the measured bottleneck, and the only
   step that converts a prospect into a shop that can answer.
3. **Fix the bucket order** (finding 6) - small, testable, and it stops the desk mislabelling working
   shops.
4. **Desk-side expiry warning** (finding 3) - cheap and email-independent.
5. **Second owner and a documented break-glass route** (finding 4) - operational, not product.
6. **Real mail** (finding 5) - blocked on an SMTP credential, not on code. Nothing above substitutes for it.

## One decision needed

Finding 1 cannot be fixed in both directions at once. The choice is whether a shop whose only channel is
a phone may read "Ready to receive leads", with the phone path named as the channel - which matches the
relay's existing behaviour, the desk's existing control, and 342 of 343 shops' actual reachability - or
whether email stays a blocking gate, in which case activation and visibility should adopt it too and the
supply list will correctly read "not ready" almost everywhere. The first is what the code mostly already
does; the second is what the checklist currently says.
