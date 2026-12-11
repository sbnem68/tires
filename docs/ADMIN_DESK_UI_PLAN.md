# The admin desk and the shop's back end — a UI plan

Written 2026-12-10 by Perplexity Computer `/root`, after reading the admin screens, the desk modules and
a full-page capture of `/admin/offers` on the hosted data. It is a plan, not a build: the only screen
built in this slice is the pipeline board (feature 2 of the approved Admin Desk Relay Patch). Everything
below says what changes, why, and what "done" means, so a later slice can pick up one section without
re-deciding it.

## What the screens actually are today

| Screen | Route | What it does now | The problem a person feels |
|---|---|---|---|
| Today | `/admin/desk` | One read of what expires: rechecks, chases, gone answers, waiting asks, nudges, receipts | Good bones. The counts are seven equal boxes, so the one that matters at 9am is not louder than the six that do not |
| Pipeline | `/admin/pipeline` | New in this slice: every request by stage, oldest first | — |
| Requests | `/admin/leads` | A filtered list plus one lead's panel (availability, quote, booking) | The list and the panel share a page; choosing a lead is a URL change, not a selection |
| Offers | `/admin/offers` | CSV import, then every offer as a full card with pictures, caption field and Pause | **The page is 18,750px tall on the hosted demo data.** Forty offers means forty photo strips before an operator reaches the second offer |
| Shops | `/admin/shops` | Shop list, intake links, nudges, went-live and demand | Correct, but reads as a table of record rather than "who needs me" |
| Shops to call | `/admin/prospects` | 1,500 imported prospects across 44 cities | A CRM screen in a product that is not a CRM; it needs one job, not six columns |
| Accounts | `/admin/accounts` | Owner-only named accounts, roles, revoke | Fine. Rarely visited, correctly last |
| Email | `/admin/settings` | Transport, From, Reply-To, test send, the wire | Fine, and it is the screen that unblocks every real notification |

The capture of `/admin/offers` is the single clearest defect in the admin product: three demo photos per
offer, a caption input per offer, a Pause button per offer, repeated forty times down one column. The
information an operator needs there — is it live, what size, what price, which shop — is four short
facts, and they are spread across a card the height of a phone screen.

## Principles the plan holds to

These come from `frontend/UI_SYSTEM.md` and `design_guidelines.md` and are not up for taste:

1. **One system.** A new colour, radius or shadow is a token in `index.css` first, never an inline value.
2. **The loudest thing is the decision.** On every admin screen, exactly one object should be visually
   dominant: the next action on Today, the column that is backing up on Pipeline, the price on an offer.
3. **No invented numbers, no fake urgency.** Counts come from rows; ages are measured; a rate with an
   empty denominator is `null`, not `0%`.
4. **Read in one place, act in one place.** The board indexes; the lead panel edits. A second editable
   surface is how two operators disagree about the same driver.
5. **Phone first for shops, desktop first for the desk.** The shop opens a texted link on a phone in a
   bay. The operator sits at a laptop with the phone beside it.

## The desk, screen by screen

### 1. Today — make the one number loud

Today already answers the right question; it presents all seven counts as equals. Proposal:

- A single **headline band** with the next action as the largest text on the screen, and one primary
  button that is that action (call, copy the ask, send the receipt).
- The seven counts become a **priority strip**: `Recheck`, `Calls now`, `Said gone` keep their colour
  weight; `To send`, `With a shop`, `Prices fading`, `Receipts owed` become a quieter secondary row of
  text links that filter the lists below.
- Sections below keep their current order. A section with nothing in it collapses to one muted line
  instead of an empty frame, so a quiet morning is short.

Done means: at 1440×900 the next action, its button and the three urgent counts are visible without
scrolling, and a screen reader reads the headline before the counts.

### 2. Pipeline — the board built in this slice

New `/admin/pipeline`, linked second in the nav, directly after Today:

- Seven columns in the order the work moves: New, Matched, Quoted, Booked, Came in, Lost, Needs a look.
- Each column header carries the count and the age of the oldest card ("Oldest 3d"), because a count
  without an age hides the thing that is actually wrong.
- Cards are oldest first: the top of a column is the request that has waited longest.
- A card carries reference, age, vehicle (or need), size and city, the shop it is with, and small tags
  for recheck asked, released, asked and demo. No phone number, no email — the route does not return
  them, so the board can be shown on a second screen.
- Clicking a card opens the lead's own panel. The board never edits.
- Horizontal scroll on narrow screens rather than stacking: a board that stacks is a list again.

Next refinements, once there is a week of real leads: per-column WIP limits with a muted warning, and a
"stale" rule (a card older than the stage's normal dwell gets a hairline accent, not a red alarm).

Done means: an operator can answer "where is this driver?" in one glance, and no lead can sit in a stage
without being visible.

### 3. Offers — stop rendering the whole catalogue as cards

This is the largest single win on the admin side and it is mechanical:

- Replace the card-per-offer list with a **table**: shop, size, package, brand, condition, all-in price,
  status, photos count, last changed. One line per offer, sortable, filterable by status and shop.
- Keep the photo strip, the caption field and Pause **behind a row expansion** — the same pattern the
  shop hub already uses for "Your shop details": closed to one line, open only for the one offer being
  worked.
- Put the **CSV import** in a collapsed panel at the top, closed by default once an import has run. It
  is a monthly action, not a daily one, and it currently occupies the first screen of the page.
- Add a small sticky summary above the table: live / draft / paused counts, and the count of offers with
  no photo yet (that is the one that costs a driver's trust).

Done means: forty offers fit in roughly two screens, and the import controls are not in the way of the
daily work.

### 4. Requests — a list, and a lead, not both at once

- On desktop, a **two-pane** layout: the list on the left (status chips, city, age, reference), the
  selected lead's panel on the right. Selecting is local state with the URL still carrying `?lead=`, so
  a link from an alert keeps working.
- On a phone, the list collapses to the panel once a lead is chosen, with a back link.
- Status chips replace the dropdown: `All · New · Matched · Quoted · Booked · Came in · Lost` as
  one-tap filters with counts, which is the same vocabulary the pipeline uses. One vocabulary, two
  views.

### 5. Shops — from table to three questions

Restructure into three groups, in the operator's order of concern:

1. **Needs something from us** — no email address, no prices live, a nudge waiting.
2. **Live and quiet** — prices live, nothing owed.
3. **Not started** — intake link issued, nothing filled in.

Each row keeps the intake link, the receipt action and the demand figure; nothing is removed, only
grouped. Feature 3 of the approved patch, one page per shop, is now delivered at `/admin/shops/:shopId`
and linked from every row here; the grouping above is that same idea taken one level up.

### 6. Shops to call — one job per screen

The 1,500-prospect screen should open on a **daily call list**: the next twenty prospects by city
priority, with the phone, the city, and one action (mark called, with a note). The full table stays
behind "All prospects". Import moves into a closed panel like the offers CSV.

## The shop's own back end — what they will actually use

The question "how do we get clients a back end they want to use" is already answered by the architecture,
and the answer is: **they already have one, and it is a link, not a login.**

Today a shop opens `/shop/<token>` from an email or a text. No password, no app, no account to forget.
`ShopPage.jsx` carries "Your shop details", the prices, the weekly tap, pause, and the ask they answer.
`docs/SHOP_HUB.md` already makes the principle binding: no email may carry the only copy of anything.

What is missing is not a dashboard. It is three things, in this order:

1. **A way back in.** A shop that loses the email has no door. Proposal: on the hub, a single line —
   "Bookmark this page; it is your shop's own address" — plus an owner action on `/admin/shops` to
   re-send the link. No login screen, because a login screen is a password reset queue.
2. **One page that answers "how am I doing".** Not analytics: this week's asks, how many answered, how
   many became visits, and the money those visits represent. Four numbers, all from rows the product
   already writes, each with the date range named. A shop that sees a booked visit from a Tuesday ask
   does not need a sales call.
3. **A printable counter card.** The arrival reference is read aloud at a counter; a shop needs the
   week's references on one page it can print. This is the cheapest trust builder in the product and it
   needs no new data.

Deliberately not proposed: a shop login, a shop-side inbox, per-user accounts inside a shop, or any
notification channel beyond email. Each adds a queue nobody staffs, and the product's promise is that
the desk does that work.

## Placement and efficiency

- **The nav is the day.** Today, Pipeline, Requests, Offers, Shops, Shops to call, then the two owner
  screens. Any new admin screen has to argue for a place in that sentence or live inside one of them.
- **One primary action per screen**, styled with the existing `--t4t-cta`. Today's is the headline
  action; Offers' is import; Shops' is nothing (it is a list, and a list with a primary button is a
  screen that has not decided what it is for).
- **Counts link to their list.** Every number on Today and every column on Pipeline must be clickable
  through to the rows behind it, so a number can never be a dead end.
- **A quiet screen is short.** Empty sections collapse; zero counts stay visible but muted. This is the
  difference between a calm desk and a desk that looks broken.
- **Density is a desktop decision, comfort is a phone decision.** Tables at `sm` and up; cards below.
  The shop hub stays card-based at every width because it is read on a phone in a bay.
- **Every list sorts by what expires**, not by what was created, unless the screen says otherwise in its
  subtitle.

## Sequence

| Slice | What | Effort | Why now |
|---|---|---|---|
| 1 | Pipeline board (this slice) | S | Answers "where is this driver" with no schema change |
| 2 | Offers table with row expansion, import collapsed | S | The 18,750px page is the worst screen in the product |
| 3 | Today priority strip and one primary action | S | Makes the desk's own order visible |
| 4 | Requests two-pane, status chips | M | Same vocabulary as the pipeline, one list less |
| 5 | Shops grouping (feature 3, one page per shop, already delivered at `/admin/shops/:shopId`) | M | Pairs with the approved patch's next feature |
| 6 | Shop hub: bookmark line, resend link, "how am I doing", counter card | M | The client-facing half of the same question |
| 7 | Prospects daily call list | S | Turns 1,500 rows into a morning |

Every slice obeys the same three rules: tokens before inline styles, no invented numbers, and the lead
(or the shop) is still edited in exactly one place.

## What this plan does not claim

- No measured conversion improvement is asserted anywhere above. The claims are about distance,
  ordering and density, which are countable on the screen.
- The 18,750px measurement is of `/admin/offers` on the hosted demo data as captured on 2026-12-10; a
  different data set changes the height, not the cause.
- Feature 4 (the missed-demand signal) is built at `/admin/missed-demand` on `build/missed-demand`,
  AG-0129, unmerged: it answers where drivers asked for a size no shop in their city prices, which is
  the recruiting question behind items 5 and 6. Feature 5 (shop readiness check) of the approved Admin
  Desk Relay Patch remains unbuilt. Feature 3 (one page per shop) is
  delivered at `/admin/shops/:shopId`, read-only, with its counts defined beside the queries that make
  them in `backend/shop_history.py`.
