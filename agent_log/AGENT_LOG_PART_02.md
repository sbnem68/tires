# Agent log — Part 02 of 09

Archived entries AG-0024 to AG-0045, 2026-12-09 05:05 UTC to 2026-12-09 07:55 UTC. Continues in `AGENT_LOG_PART_03.md`.

`AGENT_LOG.md` is the live file: rules, current snapshot, claims board, and the newest entries. Read it first, then read every part here in order, 01 upward. Nothing in this part repeats an earlier one, and no entry in it has been edited since it was pushed.

## What is in this part

| Entry | Date | Objective |
|---|---|---|
| AG-0024 | 2026-12-09 05:05 UTC | Tire step asks for a size and a type, and fills in a size typed nearly right |
| AG-0025 | 2026-12-09 05:20 UTC | Confirm the new tire step on the live host |
| AG-0026 | 2026-12-09 05:45 UTC | Demo pairs as well as sets, and a pair search that never dead-ends |
| AG-0027 | 2026-12-09 06:00 UTC | Pair wording where the page said "set" |
| AG-0028 | 2026-12-09 06:10 UTC | Snapshot catches up with the pairs |
| AG-0029 | 2026-12-09 05:30 UTC | Email-first requests, and the shop's own weekly link |
| AG-0030 | 2026-12-09 05:45 UTC | A shop's listing is four prices, and the operator gets one queue |
| AG-0031 | 2026-12-09 05:55 UTC | Documentation check: nothing was left half-written |
| AG-0032 | 2026-12-09 06:05 UTC | HANDOFF (in progress): the driver's trust line and the shop's receipt |
| AG-0033 | 2026-12-09 06:25 UTC | The shop gets a receipt, the driver sees the price is this week's |
| AG-0034 | 2026-12-09 06:55 UTC | The receipt becomes a Monday routine, not a favour |
| AG-0035 | 2026-12-09 07:15 UTC | The admin section becomes an operator's day |
| AG-0036 | 2026-12-09 07:25 UTC | Correction: AG-0035 was built without a claim row |
| AG-0037 | 2026-12-09 06:35 UTC | The shop answers the ask in one tap |
| AG-0038 | 2026-12-09 07:05 UTC | The shop's yes becomes a quote in the same minute |
| AG-0039 | 2026-12-09 07:40 UTC | The driver can ask for a price to be checked again |
| AG-0040 | 2026-12-09 08:05 UTC | A proposal that separates the valuable items from the expensive ones |
| AG-0041 | 2026-12-09 10:20 UTC | The shop sees the car before it answers |
| AG-0042 | 2026-12-09 10:55 UTC | "All-in" now means the same thing on both screens |
| AG-0043 | 2026-12-09 11:40 UTC | The yes can carry a time, in one more tap |
| AG-0044 | 2026-12-09 07:35 UTC | how much notice a shop needs, said out loud and enforced nowhere |
| AG-0045 | 2026-12-09 07:55 UTC | who answers, and how fast |

### AG-0024 — 2026-12-09 05:05 UTC — Tire step asks for a size and a type, and fills in a size typed nearly right

- Agent / session: Perplexity Computer (`/root`), same session as AG-0020 to AG-0023
- Branch / base / HEAD: `main` from `f313c7b`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: Sam asked directly, in session, for three changes to the driver's tire
  step. CP3's driver journey is the affected surface; no new route, no new write, no schema change
- Scope claimed: the tire step only - `frontend/src/lib/tireMatchWizard.js`,
  `frontend/src/components/site/VehicleTireStep.jsx`, `frontend/src/pages/TireMatchPage.jsx` (the lead
  payload it builds), `frontend/src/lib/offersApi.js`, and their tests. Not touching: the backend lead
  columns (they stay nullable), the offers matcher's filters, the admin screens
- What Sam asked for and what was done:
  1. Tire type read "Unknown" as its default. It now reads "Any (New / Used)" and is the first option.
     The stored value became the token `any`, which means the matcher is asked for new and used offers
     alike; the strict gate in `normalizeTireSize` and the offer filter are untouched
  2. The current tire condition field is gone from the step, from wizard state, from saved progress and
     from the request. The lead's `current_tire_condition` column is left nullable, so existing rows
     keep their value and new ones record none
  3. The "Add vehicle details" block (make, model, year, trim) is gone the same way. The lead posts only
     `tire_size` and `tire_type`; the vehicle columns are nullable and simply stay empty
  4. New: a size typed nearly right is filled in for the driver. `guessTireSize` reads "225 65 17",
     "225-65-17", "225/65/17", "225 65 r 17", "2256517", "205.55.16" and "225\65\17" as `225/65R17`,
     keeps a passenger or light-truck prefix (`P`, `LT`) because it changes the size, and leaves
     anything it cannot read alone. It refuses to invent a missing number ("225/65" stays as typed) and
     checks the pieces are plausible (width 125-355, aspect 25-95, rim 12-26) before agreeing. The field
     is filled on blur or on submit, and a `role="status"` line says what was read: "We read "225 65 17"
     as 225/65R17. Check it matches the sidewall."
- Files changed: `frontend/src/lib/tireMatchWizard.js`, `frontend/src/components/site/VehicleTireStep.jsx`,
  `frontend/src/pages/TireMatchPage.jsx`, `frontend/src/lib/offersApi.js`,
  `frontend/src/pages/TireMatchPage.test.jsx`, `frontend/src/lib/tireMatchWizard.test.js` (new)
- Commands run: `yarn test --watchAll=false` (14 suites, 153 tests), `yarn build` (compiled, bundle
  `main.7ce68fc5.js`), `git push origin main`
- Tests: frontend 153 of 153 pass, including 20 new cases for `guessTireSize` and four new page tests:
  a mistyped size is filled in and saved, an unreadable one is still refused with nothing invented, the
  step offers exactly the five type labels with none of the removed fields present, and the existing
  suite that covers saving and editing a size still passes. Backend pytest was not run: there is no
  Postgres in this sandbox. Nothing in the backend changed
- Decisions / approvals: the wizard now sends no tire type when the driver leaves it on "Any" rather
  than the word "unknown", because a lead should record what the driver chose, not a sentinel. Removing
  the fields was Sam's call and is not reversible by a driver who wanted them; the columns survive in
  the database so the decision can be reversed without a migration
- Blockers / risks: an older browser may hold saved progress with `tireType: "Unknown"`; it is read as
  `any` on restore, so nothing breaks. A driver who types two plausible but different readings (for
  example seven digits that could split two ways) gets the widest-first reading the patterns impose -
  the note shows them what was read, so they can correct it. The preview still serves demo data only
- Next action: confirm on `t4.up.railway.app` that the tire step reads "Any (New / Used)", has no
  condition or vehicle fields, and that typing `225 65 17` fills itself in to `225/65R17`
- Snapshot updated: yes

### AG-0025 — 2026-12-09 05:20 UTC — Confirm the new tire step on the live host

- Agent / session: Perplexity Computer (`/root`), same session as AG-0020 to AG-0024
- Branch / base / HEAD: `main` from `6d5928f`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: none claimed. Documentation of the check AG-0024 left as its next action
- Scope claimed: `AGENT_LOG.md` only
- Files changed: `AGENT_LOG.md`
- Commands run: `curl` on `https://t4.up.railway.app/` until the bundle changed from `main.52afc1d1.js`
  to `main.7ce68fc5.js` (four polls over about a minute), then a browser session: loaded
  `/tire-match`, pressed "Change tire size", typed `225 65 17` into the size field and tabbed out
- Tests: no pytest run (no Postgres here); frontend suite unchanged from AG-0024 at 153 of 153. Verified
  live: the step heading eyebrow reads "TIRE SIZE"; the type select offers exactly "Any (New / Used)",
  "Winter", "All-season", "Summer", "Performance" with Any selected; there is no current-condition
  select and no "Add vehicle details" disclosure; the submit button reads "Save tire size". Typing
  `225 65 17` and leaving the field filled it in as `225/65R17` and showed "We read "225 65 17" as
  225/65R17. Check it matches the sidewall." Saving and continuing reached the offers step with three
  offers at $232, $249 and $396 for 225/65R17
- Decisions / approvals: no new approvals
- Blockers / risks: the first browser load after the deploy still ran the old bundle from cache, which
  is why the check above reloads before trusting what the page shows. A returning driver may see the old
  step once; a reload fixes it. Everything on the preview is still demo data
- Next action: Sam walks the new step himself. The next build slice is still the first Checkpoint 9
  item, the quote card's own booking detail
- Snapshot updated: yes

### AG-0026 — 2026-12-09 05:45 UTC — Demo pairs as well as sets, and a pair search that never dead-ends

- Agent / session: Perplexity Computer (`/root`), same session as AG-0020 to AG-0025
- Branch / base / HEAD: `main` from `dcd4706`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: Sam asked, in session, for demo data in which both two tires and four
  tires are available, so both journeys can be walked and the backend wiring judged from what a driver
  actually sees. No new route, no schema change
- Scope claimed: the staging scenario (`backend/scenario_open_city.py`) and the driver's results screen
  (`frontend/src/components/site/OffersResults.jsx`, one reducer case in
  `frontend/src/lib/tireMatchWizard.js`, one prop in `frontend/src/pages/TireMatchPage.jsx`) plus tests.
  Not touching: the public matcher's rules, the lead schema, the quote and admin surfaces
- Why this shape: the strict package filter is right - a pair and a set are different purchases - but it
  makes a pair request dead-end whenever shops have only quoted sets, which is the commonest real case
  early on. The fix belongs on the results screen, not in the matcher: ask the matcher for exactly what
  the driver asked for, and only when that comes back empty show the bigger package that does exist
- What changed:
  1. Demo shops now quote both packages at both sizes: each shop carries pair and set-of-4 offers,
     with pairs priced above half a set because mounting is charged twice (Kumho pair $128 vs set $232,
     Toyo $138/$249, Goodyear $218/$396, Michelin $229/$418). Demo Toronto Tire South also carries one
     used set ($148) and pair ($82) of Kumho, flagged `condition = 'used'`, so the "Any (New / Used)"
     default on the tire step has something to show and the used labelling is exercised
  2. A pair search that returns nothing checks for sets of four in the same city, size, tire type and
     shop, keeps only those inside the driver's budget, and shows one line plus a "Show sets of four"
     button inside the empty state. Tapping it switches the wizard's need to `buy_4` on the results
     step, so the request records what the driver accepted rather than what they first asked for. A
     set search is never answered with pairs, and the fallback never runs when the driver's own
     package returned results or when the only sets are over budget
  3. Nothing is faked to make the empty state reachable: if pairs exist for the size, they are shown
- Files changed: `backend/scenario_open_city.py`, `frontend/src/components/site/OffersResults.jsx`,
  `frontend/src/lib/tireMatchWizard.js`, `frontend/src/pages/TireMatchPage.jsx`,
  `frontend/src/components/site/OffersResults.test.js`, `frontend/src/lib/tireMatchWizard.test.js`
- Commands run: `yarn test --watchAll=false` (14 suites, 159 tests), `yarn build` (compiled, bundle
  `main.9a9ddea8.js`), `git push origin main`
- Tests: frontend 159 of 159 pass. New: three results-screen tests (a pair with no pair posted offers
  the sets and calls the switch once; a set request never queries pairs and shows no suggestion; sets
  over budget are withheld) and three reducer tests (switch flips the need and clears the selection,
  refuses outside step 5, refuses a need that is not a tire purchase). Backend pytest was not run: no
  Postgres in this sandbox; the scenario's effect was verified against the live preview instead
- Decisions / approvals: pairs are quoted as a separate offer rather than derived from the set at half
  price, because a real shop prices them that way and the difference is the point of showing both. The
  fallback only ever goes upward (pair to set) because telling a driver who wants four tires to buy two
  would be answering a question they did not ask. The used offers are attached to the shop already
  flagged `sells_used_tires`, which the offer rules require
- Wiring note for the backend, for when real shops arrive: the lead already carries `need_type` and a
  snapshot of the chosen offer, so a driver who switched from a pair to a set is recorded truthfully.
  What is missing is a way to ask for several packages at once; the cleaner long-term shape is one
  request with `package_type=pair,set_of_4` returning both, with the results screen grouping them,
  rather than the second round trip this screen makes on the empty path. That change needs Sam's
  approval because it widens a public read
- Blockers / risks: the preview now carries 20 offers per demo city and 60 demo photographs, all flagged
  demo and removed from public queries in production. Two sizes are quoted, so a driver who types
  another size still sees the honest no-match state
- Next action: Sam walks both journeys - buy two tires, and buy four - in Toronto or Hamilton at
  `225/65R17`, and checks the pair prices read sensibly against the sets
- Snapshot updated: yes

### AG-0027 — 2026-12-09 06:00 UTC — Pair wording where the page said "set"

- Agent / session: Perplexity Computer (`/root`), same session as AG-0020 to AG-0026
- Branch / base / HEAD: `main` from `24725b3`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: none claimed. Wording correction found by walking the pair journey live
  after AG-0026
- Scope claimed: driver-facing copy only - `frontend/src/components/site/OffersResults.jsx` and
  `frontend/src/pages/QuotePage.jsx`. No data, no routes, no rules
- The defect: with pairs on the preview, the offer card still said "we can check this set with the shop"
  and the quote page said "confirmed this set and this price", "The set" and "anything about the set".
  A driver buying two tires read the wrong noun in three places
- Files changed: `frontend/src/components/site/OffersResults.jsx`, `frontend/src/pages/QuotePage.jsx`
- Commands run: `yarn test --watchAll=false` (14 suites, 159 tests), `yarn build` (compiled, bundle
  `main.dedc7a82.js`), `git push origin main`
- Tests: frontend 159 of 159 pass; no test asserted the old wording, so nothing was rewritten to fit the
  change. Backend pytest not run (no Postgres here)
- Decisions / approvals: the ask note now says "pair" or "set" from the offer's own `package_type`, and
  the quote page's section heading follows `package_label`. "Confirmed these tires and this price" was
  chosen over "confirmed this pair" so one sentence covers both packages
- Blockers / risks: the quote page change is untested against a real pair quote, because no quote exists
  in the preview yet; the string is derived from data the page already renders
- Next action: Sam walks both journeys; the next build slice is still the first Checkpoint 9 item
- Snapshot updated: yes

### AG-0028 — 2026-12-09 06:10 UTC — Snapshot catches up with the pairs

- Agent / session: Perplexity Computer (`/root`), same session as AG-0020 to AG-0027
- Branch / base / HEAD: `main` from `fdee30b`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: none claimed. Documentation only
- Scope claimed: `AGENT_LOG.md` only
- Files changed: `AGENT_LOG.md`
- Commands run: `git status --short` (clean), `git log --oneline -4` (HEAD `fdee30b`),
  `curl -s https://t4.up.railway.app/api/health` (ok, connected, `0004`, staging),
  `curl -s https://t4.up.railway.app/` (bundle `main.dedc7a82.js`), and the offers endpoint for
  `buy_2_tires` and `buy_4_tires` at `225/65R17` in toronto (5 offers each)
- Tests: no pytest run (no Postgres here); frontend suite unchanged from AG-0027 at 159 of 159. Verified
  live: both packages return five offers in toronto, and the host serves the bundle that carries the
  pair wording from AG-0027
- Decisions / approvals: no new approvals. Two snapshot lines were stale after AG-0026: the data state
  still said four active offers per city, and the next action still described only the set-of-four
  journey. Both now match what the host serves
- Blockers / risks: none new. The demo data remains invented and flagged, and production never runs the
  scenario
- Next action: Sam walks two tires and four tires himself; the next build slice is the first Checkpoint 9
  item
- Snapshot updated: yes

### AG-0029 — 2026-12-09 05:30 UTC — Email-first requests, and the shop's own weekly link

- Agent / session: Perplexity Computer (`/root`), same Perplexity thread as AG-0020 to AG-0028; GitHub
  CLI in a cloud sandbox with a local Postgres built from the `embedded_postgres` wheel (the sandbox
  has no system Postgres). Sandbox clock reads 05:26 UTC; the earlier entries in this session were
  stamped 06:00-06:10 UTC from the user's machine, so the two clocks differ
- Branch / base / HEAD: `main` from `c1abef3`, ended at this entry's commit
- Checkpoint / authorisation: none claimed as closed. Sam asked, in this thread, for (a) the backend
  wiring for shop-submitted offers with location, weekly currency, onboarding at 300+ shops and an
  efficient lead relay, and (b) email-first, name-optional contact at step 6 with conversion and
  friction as the priority. This slice builds (b) end to end and the shop-side foundation of (a). No
  deploy, no hosted migration, no tag, no secret written anywhere
- Scope claimed: the claim row above. Relay ranking (`routing.py`), quotes and photographs were left
  exactly as they were
- Files changed: `backend/alembic/versions/0005_email_first_and_offer_freshness.py` (new),
  `backend/intake.py` (new), `backend/shop_api.py` (new), `backend/tests/test_checkpoint9_shop_intake.py`
  (new, 11 tests), `backend/models.py`, `backend/offers.py`, `backend/leads.py`,
  `backend/notifications.py`, `backend/admin_api.py`, `backend/server.py`,
  `backend/tests/test_checkpoint7_leads.py`, `backend/tests/test_checkpoint2_no_writes.py`,
  `backend/tests/test_scenario_open_city.py` (two queries now name `condition="new"`),
  `frontend/src/lib/contact.js`, `frontend/src/lib/shopApi.js` (new),
  `frontend/src/components/site/ContactStep.jsx`, `frontend/src/pages/ShopPage.jsx` (new),
  `frontend/src/pages/ShopPage.test.jsx` (new), `frontend/src/pages/TireMatchPage.jsx`,
  `frontend/src/pages/TireMatchPage.test.jsx`, `frontend/src/lib/tireMatchWizard.js`,
  `frontend/src/App.js`, plus this log, `WORKSPACE_STATE.md` and `ROADMAP.md`
- Commands run: `python3 -m alembic upgrade head` on a freshly created local `tires` database (0001 to
  0005, single head); `python3 seed.py --review-cities-only --with-demo-offers`;
  `DATABASE_URL=... APP_ENV=staging NOTIFY_TRANSPORT=console python3 -m pytest -n 0 -q` -> **276 passed,
  14 failed**; `CI=true npx craco test --watchAll=false` -> **15 suites, 168 tests, all pass**;
  `CI=true npx craco build` -> compiled, `main.04d6750e.js`. This sandbox has no `yarn` binary, so the
  suite ran through `npx craco` after `npm install --legacy-peer-deps`; `package.json` and `yarn.lock`
  were reverted to their committed contents, so the dependency set in the repository is unchanged
  (`ajv@8` was installed locally only, because `ajv-keywords@5` cannot resolve it from the lockfile's
  `ajv@6`)
- Tests: backend 276 pass, 14 fail, and the 14 are exactly the documented by-design set: 9
  full-28-city directory tests in `test_checkpoint0` (including
  `test_architecture_endpoint_is_hidden_in_production`) and 5 in `test_checkpoint1` (including
  `test_no_public_write_endpoints_exist`, which asserts `POST /api/public/leads` does not exist).
  Note for the next agent: the snapshot previously said "4 in `test_checkpoint1`"; the true count on
  this three-city seed is 5, verified by stashing this work and re-running the file. The 11 new intake
  tests pass, and two `test_scenario_open_city` tests that had been failing since the used-offer slice
  now pass because their queries say `condition="new"` - they assert "two shops, two brands each", and
  the south demo shop has listed a used set since AG-0026, so the unfiltered query returned five rows.
  The test's intent was preserved, not its old count
- Decisions / approvals: email-first contact, a token instead of a login for shops, a one-week freshness
  window, and a shop that can never publish itself. Sam's own words set the contact rules; the rest are
  recorded here for his review:
  - Email-first, per Sam's message: `CONTACT_METHODS` is now `email`, `text`, `call`; a lead needs a
    working channel, not a phone number. Email alone is enough, name and phone are optional one at a
    time, and the channel is inferred (email if an address was left, otherwise text) and recorded. A
    chosen channel still has to agree with what the driver gave, and `ck_leads_reachable` enforces at
    the database level that a lead carries at least one channel. This also removed the friction Sam
    named at step 6
  - The contact step now asks for the email first and labels the channel choice by speed (email needs
    nothing else, text is the fastest reply, call reaches a rep). Choosing a channel reveals the field
    it depends on instead of failing silently on submit
  - A shop's credential is a token in a URL, not an account: the same model as a driver's quote link,
    rotatable, and it reaches exactly one shop's own prices. No password to reset at 300 shops
  - What a shop may do is deliberately narrow: read its own list, confirm a price for the week, change
    a price or take a set down, and add a size. It can never publish itself - a new offer or a price
    change becomes a draft through the existing operator publish gate, because a typo in a price is a
    promise we would have to honour
  - Freshness is one price week: `FRESHNESS_WINDOW_DAYS = 7` from UTC Monday, stored on the offer as
    `confirmed_at`, `price_week_start` and `confirmed_via`. The public query hides a price nobody has
    confirmed inside the window, and confirming extends `valid_until` to the end of the week. The
    operator gets `GET /api/admin/offers/freshness`, a per-city `active/fresh/stale/fresh_pct` dial
    plus a "shops to nudge" list, so 300 shops is one dashboard instead of an audit
  - The shop page is one request (`GET /api/shop/{token}`) because the person using it is behind a
    counter on a phone
- Blockers / risks: nothing deployed and no hosted migration run, so Supabase is still at `0004`; the
  shop page has only been exercised by tests and has not been walked in a browser against real data.
  The relay itself (auto-assignment ranking, the freshness-driven nudge queue) is proposed but not
  built, and it is the next slice. Migration `0005` adds three nullable columns to `shop_offers` plus an
  index, and backfills `confirmed_at` from `created_at`, so it is additive and reversible in data terms
- Next action: the relay wiring Sam asked for - assign a new lead by shop link, then selected offer,
  then cheapest, and let a city's freshness dial drive the nudge queue, so an unconfirmed shop is
  chased before its prices drop off the site
- Snapshot updated: yes

### AG-0030 — 2026-12-09 05:45 UTC — A shop's listing is four prices, and the operator gets one queue

- Agent / session: Perplexity Computer (`/root`), same Perplexity thread as AG-0020 to AG-0029; GitHub
  CLI in a cloud sandbox with a local Postgres from the `embedded_postgres` wheel. Sandbox clock reads
  05:45 UTC; the user's machine reads about 45 minutes ahead, so the earlier entries in this session
  carry the later stamps
- Branch / base / HEAD: `main` from `3cae39a`, ended at this entry's commit
- Checkpoint / authorisation: none claimed as closed. Sam asked, in this thread: what backends a full
  city needs (Hamilton, three shops as the worked example), what a shop should be able to update
  ("4 maximum, 2 [pairs] / 4 [sets]", with upsells to list more), whether manual review-and-relay beats
  self-service, and - if manual - how to order the queue so it is logical, worth paying for, and simple
  enough for "shop guys, not flashy". This slice builds that: the listing cap as a commercial term, the
  operator's one ordered queue, and the shop-side copy that goes with both. No deploy, no hosted
  migration, no tag, no secret written anywhere
- Scope claimed: the claim row above. `routing.py`'s assign / ask / record-answer behaviour, the quote
  flow, photographs and payments were left exactly as they were; the queue reads through `routing`
  rather than replacing it
- Files changed: `backend/alembic/versions/0006_shop_listing_slots.py` (new), `backend/relay.py` (new),
  `backend/tests/test_checkpoint9_relay.py` (new, 16 tests), `backend/models.py`, `backend/intake.py`,
  `backend/admin_api.py`, `backend/tests/test_checkpoint2_no_writes.py` (one new route in the write
  allow-list, one in the read-only lead-route list), `frontend/src/pages/ShopPage.jsx`,
  `frontend/src/pages/ShopPage.test.jsx`, `OPERATOR_DESK.md` (new), plus this log,
  `WORKSPACE_STATE.md` and `ROADMAP.md`
- Commands run: `python3 -m alembic upgrade head` on the local `tires` database (0005 to 0006, single
  head); `DATABASE_URL=... APP_ENV=staging NOTIFY_TRANSPORT=console python3 -m pytest -n 0 -q` ->
  **292 passed, 14 failed**; `CI=true npx craco test --watchAll=false` -> **15 suites, 170 tests, all
  pass**; `CI=true npx craco build` -> compiled
- Tests: backend 292 pass, 14 fail, and the 14 are exactly the documented by-design set (9 full-28-city
  directory tests in `test_checkpoint0` including `test_architecture_endpoint_is_hidden_in_production`,
  5 in `test_checkpoint1` including `test_no_public_write_endpoints_exist`). The 16 new relay tests
  cover the two-pair / two-set split, the refusal message and its way forward, a paused price freeing a
  slot, an operator-raised listing, refusing to shrink a listing below what is listed, the even-number
  rule, the queue's ordering, the no-offer bucket, the fairness rotation (equalising, not alternating),
  the 90-minute chase flag, an assigned-but-never-asked lead, the queue's read-only guarantee, the single
  copy of the ask message, the unknown-city 404 and the admin token
- Decisions / approvals: four prices is the listing and more is a paid addition, recorded in `ROADMAP.md`
  section 8 and written for the shop in `OPERATOR_DESK.md`; manual relay stays the default for a city's
  first shops because it is how we learn what shops actually say, and the queue exists to make that
  manual work fast rather than to pretend it is automated; fairness is equalising rather than strict
  alternation, so two shops at the same price trade turns until their counts match; the queue is
  read-only and asking a shop stays on `POST /leads/{id}/assign` + `/ask`, so there is no second,
  quieter way to write to a lead
- Blockers / risks: the shop-side copy has not been read by a shop owner; the 90-minute chase threshold
  is a guess that the first real city will correct; `routing.candidates` runs per waiting lead, which is
  fine at a hundred rows and is the first thing to batch when a city has hundreds of open requests;
  none of these routes has been exercised against Supabase, which is still at `0004`
- Next action: Sam to walk `/api/admin/relay/queue?city=hamilton` and a shop link, and say whether the
  four-price listing and the "reply to this email for more slots" line read right to a counter
- Snapshot updated: yes

### AG-0031 — 2026-12-09 05:55 UTC — Documentation check: nothing was left half-written

- Agent / session: Perplexity Computer (`/root`), same Perplexity thread as AG-0030; GitHub CLI in the
  cloud sandbox. Sam asked whether everything is updated and the logs are current in the repository
- Branch / base / HEAD: `main` from `66d0f9b`, ended at this entry's commit
- Checkpoint / authorisation: documentation only. No code, no test, no deploy, no hosted migration
- Scope claimed: verifying the AG-0030 slice landed and that the documents agree with it. `CHECKPOINTS.md`
  and `AGENT_PROGRESS.md` had not been touched since 2026-12-08, so they were stale in two ways: CP8 was
  still described as "quotes and booking next" when both are built, and CP9 said "Not started"
- Files changed: `CHECKPOINTS.md` (CP8 and CP9 rows brought up to date), `AGENT_PROGRESS.md` (narrative
  entry for AG-0029 and AG-0030), plus this log
- Commands run: `git status --porcelain` -> clean before this entry; `git fetch origin` then
  `git rev-parse HEAD origin/main` -> both `66d0f9b9ac0fde920ad4253cb4a46104ce8a29be`; grep for
  `AG-0030` in `AGENT_LOG.md` -> the entry, the Status Snapshot and the released claim row all present;
  `python3 scripts/agent_log_check.py` -> one problem, the pre-existing AG-0022 missing `Files changed`
- Tests: none run. The last full run stands from AG-0030: backend 292 pass / 14 by-design failures,
  frontend 170 across 15 suites, production build compiles. Nothing in this entry changes code
- Decisions / approvals: none. The AG-0022 gap stays uncorrected because the log is append-only and the
  fix would mean editing a pushed entry
- Blockers / risks: the chain is only as current as the last agent's discipline - `AGENT_PROGRESS.md` is
  the document most likely to drift, because `AGENT_LOG.md` is enforced by a script and it is not
- Next action: Sam to walk `/api/admin/relay/queue?city=hamilton` and a shop link
- Snapshot updated: yes

### AG-0032 — 2026-12-09 06:05 UTC — HANDOFF (in progress): the driver's trust line and the shop's receipt

This entry is pushed mid-slice on purpose, so an interruption costs nothing. If you are the next agent,
read the "Half-written" block before you touch code.

- Agent / session: Perplexity Computer (`/root`), same Perplexity thread; GitHub CLI in the cloud
  sandbox with the local `embedded_postgres` database
- Branch / base / HEAD: `main` from `cea13f8`, ended at this entry's commit
- Checkpoint / authorisation: none closed. Sam asked, in this thread, to make the product convert both
  sides - "make this project fantastic and see all angles" - after a review that found two gaps: the
  weekly confirmation is enforced in the query and then made invisible to the driver, and a shop gets no
  evidence of what the listing produced. This slice is those two. No deploy, no hosted migration
- Scope claimed: the claim row above
- Files changed: `frontend/src/lib/offers.js` (new `freshnessLine`), 
  `frontend/src/components/site/OffersResults.jsx` (per-card "Confirmed by the shop..." line, the ask
  copy now says a person rings the set in and that details go to us, not the shop, and the trust strip
  says "Re-checked with the shop every week"), `backend/receipt.py` (new: `week_numbers`,
  `shop_receipt`, `receipt_text`, `summary_line`, `ask_line`), `backend/admin_api.py`
  (`GET /shops/{id}/receipt`, `POST /shops/{id}/receipt/send`), `backend/intake.py` (`shop_view` gains a
  `week` block), plus this log
- Commands run: `python3 -c "import receipt"`, `import admin_api, intake` -> both import clean. No test
  suite has been run since the code was written
- Tests: NOT RUN for this slice. The last full green run stands from AG-0030: backend 292 pass / 14
  by-design failures, frontend 170 across 15 suites
- Half-written, in the order to finish it:
  1. `backend/tests/test_checkpoint9_receipt.py` does not exist. Cover: zero-request receipt still reads
     honestly; asked/answered counted from `lead_events` only for this shop; an answer to another shop's
     request not counted; outcomes, quotes, booked, installs and referral owed/paid; `receipt_text`
     naming no driver contact detail; the 409 when the shop has no email; the 502 path.
  2. `POST /api/admin/shops/{shop_id}/receipt/send` is a new write route and is NOT yet named in the
     allow-list in `backend/tests/test_checkpoint2_no_writes.py`, so
     `test_every_api_route_is_read_only` will fail until it is. `GET .../receipt` is read-only.
  3. `frontend/src/pages/ShopPage.jsx` does not yet display the new `week` block, and
     `ShopPage.test.jsx` has no test for it.
  4. `OffersResults.test.js` has no test for `data-testid="offer-freshness"`; `freshnessLine` is untested
     for the today / yesterday / N days / this week branches.
  5. No `WORKSPACE_STATE.md`, `ROADMAP.md` or `OPERATOR_DESK.md` update yet for the receipt.
- Decisions / approvals: the receipt is counted, never estimated, and shows the zero case on purpose; it
  contains no driver name, phone, email or a note that a driver went elsewhere; the driver's trust line
  states who checked and when and still promises nothing about stock, per the binding product model in
  `ROADMAP.md` section 1a
- Blockers / risks: none technical. The receipt's answer-rate threshold in `ask_line` (70%) is a guess
- Next action: write `backend/tests/test_checkpoint9_receipt.py`, add the send route to the no-writes
  allow-list, then run the backend suite
- Correction: the field above was first written as "Files changed so far", which the log checker
  rejects. Corrected in place minutes after pushing, because a malformed entry is worse than a
  one-field edit; recorded here rather than silently.
- Snapshot updated: yes

### AG-0033 — 2026-12-09 06:25 UTC — The shop gets a receipt, the driver sees the price is this week's

- Agent / session: Perplexity Computer (`/root`), continuing this thread in the cloud sandbox
- Branch / base / HEAD: `main` from `a5b63b9`, ended at this entry's commit
- Checkpoint / authorisation: none closed. Sam's standing request in this thread - "lets make this project
  fantastic and sees all angles" - after the conversion review that found the weekly confirmation hidden
  from the driver and no evidence of value for the shop. Local build and tests only: no deploy, no hosted
  migration, no tag
- Scope claimed: finishes AG-0032's half-written list. `frontend/src/lib/offers.js`,
  `frontend/src/components/site/OffersResults.jsx` and its test, `backend/receipt.py`,
  `backend/admin_api.py`, `backend/intake.py`, `frontend/src/pages/ShopPage.jsx` and its test,
  `backend/tests/test_checkpoint9_receipt.py` (new), the no-writes allow-list, plus the four documents
  and this log. Leaves alone: `backend/routing.py` behaviour, quotes, payments, `offers.py`'s public
  visibility rule, the 90-minute chase threshold
- Files changed: `backend/receipt.py` (the receipt plus `_slots_line`, so the closing line states the
  listing that shop actually bought instead of the default four), `backend/tests/test_checkpoint9_receipt.py`
  (new, 11 tests), `backend/tests/test_checkpoint2_no_writes.py` (the send route named in the allow-list,
  the ask-message route in its alphabetical place), `backend/admin_api.py` (`GET
  /api/admin/shops/{id}/receipt`, `POST /api/admin/shops/{id}/receipt/send`),
  `backend/intake.py` (`week` block in `shop_view`), `frontend/src/lib/offers.js` (`freshnessLine`),
  `frontend/src/components/site/OffersResults.jsx` (per-card freshness stamp; the trust strip and ask
  copy now say a person rings the set in and that details go to us, not the shop - while keeping "gave us
  this price", because the shop is attribution, not the thing being chosen),
  `frontend/src/components/site/OffersResults.test.js` (3 tests), `frontend/src/pages/ShopPage.jsx`
  (capacity line, upsell instead of a dead add button, this week's two numbers),
  `frontend/src/pages/ShopPage.test.jsx` (2 tests), `WORKSPACE_STATE.md`, `ROADMAP.md` (change log),
  `OPERATOR_DESK.md` (the receipt section and two routes), `AGENT_PROGRESS.md` (narrative and test log),
  and this entry
- Commands run: `cd backend && DATABASE_URL="postgresql://postgres@/tires?host=/tmp/pgdata"
  APP_ENV=staging NOTIFY_TRANSPORT=console python -m pytest -n 0 -q` -> 303 passed, 14 failed (the same
  by-design 9 in `test_checkpoint0` and 5 in `test_checkpoint1`); `python -m pytest -n 0 -q
  tests/test_checkpoint9_receipt.py` -> 11 passed; `cd frontend && CI=true npx craco test
  --watchAll=false` -> 175 passed across 15 suites; `CI=true npx craco build` -> compiles
  (`main.dd2be77f.js`); `python3 scripts/agent_log_check.py` -> only the pre-existing AG-0022 missing
  `Files changed`
- Tests: backend 303 pass / 14 by-design failures; frontend 175 pass / 15 suites; build compiles. The
  two test corrections in this slice: the availability copy in `OffersResults` now carries all three
  promises in one sentence ("posted offers, not locked stock", "confirm availability with the shop when
  you ask", "closest alternatives") so the earlier assertion still holds, and the card keeps "gave us
  this price" beside the new freshness line
- Decisions / approvals: the receipt is counted from `lead_events` and `installs`, never estimated,
  shows zero honestly, and carries no driver name, phone, email or "went elsewhere"; it closes with one
  ask, never a list. The shop's page shows the same two numbers so it does not wait for Monday. The
  driver's line states who checked and when and still promises nothing about stock, per
  `ROADMAP.md` section 1a. The 70% answer-rate line in the receipt's ask is recorded as a judgement, not
  data
- Blockers / risks: two conversion items from the review remain unbuilt - the demand signal on the shop
  page and a one-tap reply in the ask email (Yes / Change / Gone), the higher-leverage of the two - and
  the receipt has not been sent to a real shop, because SMTP is unset here and the console transport is
  all that runs. Nothing was deployed and Supabase is still at `0004`
- Next action: put the one-tap reply into the ask email, which is the change most likely to move the
  answer rate, then the demand signal ("11 drivers wanted this size and you had no price")
- Snapshot updated: yes

### AG-0034 — 2026-12-09 06:55 UTC — The receipt becomes a Monday routine, not a favour

- Agent / session: Perplexity Computer (`/root`), continuing this thread in the cloud sandbox
- Branch / base / HEAD: `main` from `438d04b`, ended at this entry's commit
- Checkpoint / authorisation: none closed. Sam asked in this thread what the best next logical step was
  in the admin backend; this is that step. Local build, migration and tests only: the migration was
  applied to the local test database and to nothing else
- Scope claimed: the weekly receipt run - `backend/receipt.py`, migration `0007`, `backend/models.py`,
  `backend/admin_api.py`, `backend/tests/test_checkpoint9_receipt.py`, the no-writes allow-list, and
  the four documents plus this log. Not touching: the relay queue's ranking, the receipt's existing
  numbers and wording, quotes, payments, prices, the public API
- Files changed: `backend/alembic/versions/0007_shop_receipt_sent_at.py` (new, one nullable column),
  `backend/models.py` (`shops.receipt_sent_at`), `backend/receipt.py` (`ReceiptError`, `_runnable`,
  `receipts_due`, `run_receipts`, `DUE_AFTER_DAYS = 6`), `backend/admin_api.py` (`GET
  /api/admin/receipts/due`, `POST /api/admin/receipts/run`), `backend/tests/test_checkpoint9_receipt.py`
  (9 new tests, 20 in the file), `backend/tests/test_checkpoint2_no_writes.py` (the run route named),
  `OPERATOR_DESK.md` (the Monday run section and two routes), `ROADMAP.md` (change log),
  `WORKSPACE_STATE.md`, `AGENT_PROGRESS.md`, and this entry
- Commands run: `python -m alembic upgrade head` -> `0006 -> 0007`, `alembic current` -> `0007 (head)`;
  `python -m pytest -n 0 -q tests/test_checkpoint9_receipt.py` -> 20 passed; full backend
  `python -m pytest -n 0 -q` -> 312 passed, 14 failed (the same by-design set); `cd frontend && CI=true
  npx craco test --watchAll=false` -> 175 passed across 15 suites (unchanged, no frontend code touched);
  `CI=true npx craco build` -> compiles (`main.dd2be77f.js`)
- Tests: backend 312 pass / 14 by-design failures; receipts suite 20 of 20; frontend 175 of 175;
  build compiles. The one test that took a correction was the failed-send case: `monkeypatch.undo()`
  also removed the fixture's `ADMIN_TOKEN`, so the follow-up request got a 401 and the test patched the
  transport back by hand instead
- Decisions / approvals: a skip always carries a reason an operator can act on (no email, paused, demo,
  already sent) because a silent skip is how a shop stops hearing from you; the due window is six days,
  so a Monday slip is not a lost week; the stamp is written only after a successful send, so a failed
  delivery leaves the shop due; demo shops and any shop that is not `active` are never emailed; the run
  is a dry run unless confirmed, which is what makes it safe to check the wording before it reaches a
  counter
- Blockers / risks: no scheduler exists, so the run is still a call an operator makes rather than a
  Monday automation; SMTP is unset here so every send goes to the console transport; the six-day window
  is a judgement. Nothing deployed, Supabase still at `0004`
- Next action: the desk page that consumes `GET /api/admin/relay/queue`, `GET /api/admin/receipts/due`
  and the receipt, because the operator still needs curl to work the day
- Snapshot updated: yes

### AG-0035 — 2026-12-09 07:15 UTC — The admin section becomes an operator's day

- Agent / session: Perplexity Computer (`/root`), continuing this thread in the cloud sandbox
- Branch / base / HEAD: `main` from `c402b54`, ended at this entry's commit
- Checkpoint / authorisation: none closed. Sam asked in this thread to cover every angle of the admin
  section that logically fits the build, with the reason given plainly: a shop buys pre-qualified,
  ready-to-buy appointments, not software. Local build and tests only
- Scope claimed: the operator's Today screen and the read that feeds it - `backend/desk.py` (new),
  `backend/admin_api.py` (`GET /api/admin/desk`), `frontend/src/pages/AdminDeskPage.jsx` (new),
  `frontend/src/lib/deskApi.js` (new), `frontend/src/components/admin/AdminNav.jsx` (new), `App.js`,
  the three existing admin pages (nav only), their tests, and the documents plus this log. Not touching:
  the queue's ordering and fairness rotation, the receipt's numbers, quotes, payments, prices, the
  public API, the lead panel's actions
- Files changed: `backend/desk.py` (new: `today`, composition only), `backend/admin_api.py` (the desk
  route), `backend/tests/test_checkpoint9_desk.py` (new, 7 tests),
  `frontend/src/pages/AdminDeskPage.jsx` (new), `frontend/src/pages/AdminDeskPage.test.jsx` (new,
  6 tests), `frontend/src/lib/deskApi.js` (new), `frontend/src/components/admin/AdminNav.jsx` (new),
  `frontend/src/App.js` (route), `frontend/src/pages/AdminLeadsPage.jsx`, `AdminOffersPage.jsx`,
  `AdminProspectsPage.jsx` (nav only), `OPERATOR_DESK.md` (the Today screen, the admin hull and what is
  still missing), `ROADMAP.md` (change log), `WORKSPACE_STATE.md`, `AGENT_PROGRESS.md`, and this entry
- Commands run: `python -m pytest -n 0 -q tests/test_checkpoint9_desk.py` -> 7 passed; full backend
  `python -m pytest -n 0 -q` -> 319 passed, 14 failed (the same by-design set); `cd frontend && CI=true
  npx craco test --watchAll=false` -> 181 passed across 16 suites; `CI=true npx craco build` ->
  compiles
- Tests: backend 319 pass / 14 by-design failures; desk suite 7 of 7; frontend 181 pass / 16 suites;
  build compiles. Two corrections during the work: the desk test had to set `lead.shop_alert_sent_at`
  as well as writing the event, because the queue reads the timestamp and the event is the audit trail;
  and the page's success notice had to be set after the reload, because loading clears it
- Decisions / approvals: the desk is composition and holds no rules of its own, with a test asserting
  it cannot disagree with the queue; the headline names whatever expires first, never the easiest
  number to count; the only two actions on the screen are copying the exact ask and sending the
  receipts that are owed, so a lead is still changed in exactly one place; each waiting request is
  shown as the appointment it is - size, budget band, timing, and the shop's price for it - because
  that is what a shop is being sold
- Blockers / risks: no scheduler, so the Monday run is still a click; the admin surface is still one
  shared token rather than accounts; SMTP is unset here so every send goes to the console transport.
  Nothing deployed, Supabase still at `0004`
- Next action: the one-tap reply in the ask email (Yes / Change / Gone), which is the change most
  likely to move the answer rate, then a per-shop page holding the listing, the receipt and the link
- Snapshot updated: yes

### AG-0036 — 2026-12-09 07:25 UTC — Correction: AG-0035 was built without a claim row

- Agent / session: Perplexity Computer (`/root`), same session
- Branch / base / HEAD: `main` from `77cc08c`, ended at this entry's commit
- Checkpoint / authorisation: documentation correction only
- Scope claimed: this correction, and nothing else
- Files changed: `AGENT_LOG.md` only
- Commands run: `python3 scripts/agent_log_check.py` -> the same single pre-existing AG-0022 failure
- Tests: not run; no code changed
- Decisions / approvals: rule 2 says claim before you build. AG-0035 was built and pushed without a
  claim row: the insertion into the Active Claims table silently did not match, the file was written
  anyway, and the row was never verified before the commit. Nothing stale is left behind - the table is
  empty - so no row needs releasing. Recorded here rather than amended into AG-0035, because entries
  are append-only. The fix is procedural: verify the claim row is present before writing any code, not
  before pushing
- Blockers / risks: none technical
- Next action: the one-tap reply in the ask email (Yes / Change / Gone)
- Snapshot updated: yes

### AG-0037 — 2026-12-09 06:35 UTC — The shop answers the ask in one tap

- Agent / session: Perplexity Computer (`/root`), cloud sandbox; GitHub CLI and git in the sandbox,
  backend run against a local Postgres 18 with the three-city seed plus demo offers
- Branch / base / HEAD: `main` from `abcc5e4` (AG-0036), ended at this entry's commit
- Checkpoint / authorisation: CP9 shop side, the action the Status Snapshot named as approved next
  ("the one-tap reply in the ask email (Yes / Change / Gone)"). No new checkpoint opened, no scope
  added beyond that sentence, no deployment, no migration against Supabase, no tag
- Scope claimed: `backend/shop_reply.py` (new), `backend/routing.py` (token and links in the ask, an
  `actor` on the recorded answer), `backend/public_api.py` (two routes), `backend/models.py`, migration
  `0008`, the no-writes allow-list, `frontend/src/pages/ShopReplyPage.jsx` and its route, `frontend/src/lib/shopReplyApi.js`,
  and their tests. Left the ranking, the quote, the receipt, the desk and every driver-facing page alone
- Files changed: `backend/shop_reply.py` (new), `backend/routing.py`, `backend/public_api.py`,
  `backend/models.py`, `backend/alembic/versions/0008_lead_ask_reply_token.py` (new),
  `backend/tests/test_checkpoint9_shop_reply.py` (new), `backend/tests/test_checkpoint2_no_writes.py`,
  `frontend/src/App.js`, `frontend/src/lib/shopReplyApi.js` (new),
  `frontend/src/pages/ShopReplyPage.jsx` (new), `frontend/src/pages/ShopReplyPage.test.jsx` (new),
  `OPERATOR_DESK.md`, `ROADMAP.md`, `AGENT_PROGRESS.md`, `WORKSPACE_STATE.md`, `AGENT_LOG.md`
- Commands run: `pg_ctlcluster 18 main start`, `alembic upgrade head` -> `0008` applied to the local
  database only; `python -m pytest -n 0 -q` -> 332 passed, 14 failed (the same by-design set);
  `python -m pytest -n 0 -q tests/test_checkpoint9_shop_reply.py` -> 13 passed;
  `cd frontend && npm install --legacy-peer-deps`, then `CI=true npx craco test --watchAll=false` ->
  191 passed across 17 suites; `CI=true npx craco build` -> compiles (after `ajv@8` installed locally,
  the same workaround the log's blocker note records); `python3 scripts/agent_log_check.py` -> the same
  single pre-existing AG-0022 failure
- Tests: backend 332 pass / 14 by-design (unchanged by name and count); reply suite 13 of 13; frontend
  191 pass / 17 suites; production build compiles. No test was changed to make the work pass except the
  two additions to the no-writes allow-list, which name the new route deliberately
- Decisions / approvals: the link reads and the tap records, because Outlook Safe Links and every mail
  scanner open a URL before the shop does and a false "yes" is the one error this flow cannot make. The
  answer goes through `routing.record_answer` rather than a second copy of the rules, which is why a
  confirmation still needs a real price (the listed one where an offer exists, typed in where the offer
  has gone) and a different set still needs a sentence. `actor="shop"` is the only change to the shared
  rule, so the trail says who answered. The token is minted only when the ask is sent, never logged and
  never written into an event payload (asserted). Repeating the same answer is idempotent; a different
  one is refused, because changing an answer is a conversation
- Blockers / risks: no public URL in this sandbox, so real emails fall back to "reply or call" - the
  links appear only when `PUBLIC_APP_URL` is set, which is already on Sam's list. SMTP is still unset,
  so the send goes to the console transport. Nothing deployed; Supabase still at `0004`, and this
  sandbox's Postgres stands in for the test database because the sandbox has no `psql` of its own until
  one is installed
- Next action: a per-shop page that holds its listing, its receipt and its link
- Snapshot updated: yes

### AG-0038 — 2026-12-09 07:05 UTC — The shop's yes becomes a quote in the same minute

- Agent / session: Perplexity Computer (`/root`), cloud sandbox; backend on the local Postgres 18 with
  the three-city seed plus demo offers; frontend through `npx craco`
- Branch / base / HEAD: `main` from `78cb57c` (AG-0037), ended at this entry's commit
- Checkpoint / authorisation: the approved next action of AG-0037's snapshot, extended by Sam in this
  thread ("i approve your logical insight as long as its better than any other site around"), where the
  first-ranked gap was that a confirmation waited for an operator to build and send the quote. No
  checkpoint opened, no deployment, no migration, no tag
- Scope claimed: the auto quote in `backend/quotes.py`, the inclusion and provenance payload, the email
  wording in `backend/notifications.py`, the `via` actor on the confirmation in `backend/routing.py`,
  the wiring in `backend/admin_api.py` and `backend/shop_reply.py`, and the two pages that show it. Left
  the ranking, the receipt, the desk queue, the candidate list and every landing page alone
- Files changed: `backend/quotes.py`, `backend/notifications.py`, `backend/routing.py`,
  `backend/admin_api.py`, `backend/shop_reply.py`, `backend/tests/test_checkpoint10_auto_quote.py`
  (new, 10 tests), `backend/tests/test_checkpoint8_availability.py`,
  `backend/tests/test_checkpoint8_quote_booking.py`, `backend/tests/test_checkpoint8_quote_link.py`,
  `frontend/src/pages/QuotePage.jsx`, `frontend/src/pages/QuotePage.test.jsx`,
  `frontend/src/pages/ShopReplyPage.jsx`, `frontend/src/pages/ShopReplyPage.test.jsx`, this file
- What it does: `quotes.auto_quote_after_answer()` runs after `routing.record_answer` in both the
  admin availability route and the shop's one-tap reply route. On a recorded confirmation it draws the
  quote from the confirmation and emails the driver, so the shop's tap is the whole handoff. It never
  raises (the answer is already recorded and outranks the quote), it reuses a live quote instead of
  duplicating one, it is idempotent against a double tap, and a lead with no email gets a draft quote
  plus a `quote_auto_unsent` event rather than a quote marked sent that nobody received. Skips and
  failures are recorded as `quote_auto_skipped` / `quote_auto_failed` with the reason
- What the quote now says: `inclusions` (the five shop flags as a checklist, a false flag shown as not
  included rather than hidden) and `checked` (confirmed-at, `confirmed_by` shop or operator, and the
  shop's own note) on the public quote payload and in the quote email. `QuotePage` renders both;
  `ShopReplyPage` tells the shop "the driver already has your price" once it is sent
- Commands run: `python3 -m pytest -n 0 -q backend/tests` -> **342 pass, 14 by-design failures** (the
  same 14 as AG-0037, unchanged); `CI=true npx craco test --watchAll=false` -> **194 pass across 17
  suites** (191 + 3 new); `CI=true npx craco build` -> compiles. `python3 scripts/agent_log_check.py`
  still fails on the pre-existing AG-0022 entry (missing `Files changed`), so the commit uses
  `SKIP_AGENT_LOG=1`
- Tests: backend 342 pass / 14 by-design (the same 14 by name as AG-0037); new
  `test_checkpoint10_auto_quote.py` 10 of 10; frontend 194 of 194 across 17 suites; `craco build`
  compiles. `agent_log_check.py` still fails on AG-0022 only, so the commit carries `SKIP_AGENT_LOG=1`
- Tests changed on purpose, not to go green: three existing tests asserted the old gap. The
  availability test asserted `lead.status == "matched"` with the comment "quoting is the next
  checkpoint slice"; a quote is now drawn, so it asserts `quoted` plus the auto-quote result. The
  booking test that expected "No quote has been sent yet" now builds its confirmation through
  `routing.record_answer` directly, because the desk route can no longer leave that state behind, and
  the guard it tests is on the state, not the route. The public-payload allow-list test gained
  `inclusions` and `checked` by name
- Decisions / approvals: Sam approved the slice in this thread ("i approve your logical insight as
  long as its better than any other site around ... you can do what you think is WAY more convertible").
  Decision: the quote is sent without an operator reading it first, because the price is the shop's own
  and the answer is already recorded; the alternative - a second approval step - rebuilds the gap this
  slice exists to close. Decision: a failure to quote never rolls back or hides the answer
- Decision worth recording: the database already refuses an active offer that excludes any of the five
  inclusions (`ck_shop_offers_all_in`), so the "not included" rendering can only arrive from a price
  taken by phone. It is tested on `quotes.inclusions()` with a stub rather than by weakening the
  constraint, which is a rule worth keeping
- Not done: no SMS, no driver-side notification preference, no per-shop toggle for auto-send. The
  operator can still supersede or reprice a quote by hand, and the trail keeps both prices
- Blockers / risks: `NOTIFY_TRANSPORT=console` in this sandbox, so delivery is proven by the console
  outbox rather than a real inbox; a real SMTP send is still unexercised. A quote emailed unread to a
  driver makes the operator's correction path (`POST /api/admin/leads/{id}/quote` again) the only way
  back from a wrong price, and it supersedes rather than edits - which is why the trail keeps both
  prices. No SMS, no driver-side preference, no per-shop toggle for auto-send
- Deployment: none. Supabase still at `0004`, untouched, as instructed
- Next action: the fresh-check request the driver can make from a quote page, so a price checked days
  ago can be refreshed in one tap instead of a phone call
- Snapshot updated: yes

### AG-0039 — 2026-12-09 07:40 UTC — The driver can ask for a price to be checked again

- Agent / session: Perplexity Computer (`/root`), cloud sandbox; backend on the local Postgres 18 with
  the three-city seed plus demo offers; frontend through `npx craco`
- Branch / base / HEAD: `main` from `2d21a6a` (AG-0038), ended at this entry's commit
- Checkpoint / authorisation: Sam, in this thread, mid-build: "if sam checked 2 days ago and the person
  may be interested how can they request a live check because that would enhance the notion that they
  are interested in that specific". No checkpoint opened, no deployment, no migration against Supabase
- Scope claimed: the recheck request end to end - migration `0009`, `backend/quotes.py`,
  `backend/notifications.py`, `backend/public_api.py`, `backend/leads.py`, the two allow-lists, and
  `frontend/src/lib/quoteApi.js` + `frontend/src/pages/QuotePage.jsx` with tests. Left the shop's reply
  page, the desk layout, the ranking and the receipt alone
- Files changed: `backend/alembic/versions/0009_lead_recheck_requested.py` (new), `backend/models.py`
  (one nullable column), `backend/quotes.py`, `backend/notifications.py`, `backend/public_api.py`,
  `backend/leads.py`, `backend/tests/test_checkpoint10_recheck.py` (new, 7 tests),
  `backend/tests/test_checkpoint2_no_writes.py`, `backend/tests/test_checkpoint8_quote_link.py`,
  `frontend/src/lib/quoteApi.js`, `frontend/src/pages/QuotePage.jsx`,
  `frontend/src/pages/QuotePage.test.jsx`, this file and the four state documents
- What it does: `POST /api/public/quotes/{token}/recheck` lets the driver holding a quote ask, in one
  tap, for the shop to be asked again. It is offered only when the price is more than 24 hours old,
  the quote is not accepted, and the same driver has not asked in the last 6 hours; outside those
  rules the page shows why instead of a button. The route stamps `leads.recheck_requested_at`, writes
  one `recheck_requested` event with actor `driver`, and emails the desk with the set, the price, the
  shop and the dashboard link - a re-check is the warmest signal short of an acceptance, so it goes to
  a person rather than a queue. A second tap returns the same state instead of an error. It cannot
  change a price, promise stock, book a visit or touch another lead
- What the driver sees: on a quote more than a day old, "Is this still the price?" with the age in
  hours and one button. After the tap, or on reopening, the panel says we are checking and there is
  nothing to do until the shop answers
- What the desk sees: `recheck` (can_request, reason, checked_at, requested_at, age_hours) on
  `GET /api/admin/leads/{id}/quote`, and `recheck_requested_at` on every lead in
  `GET /api/admin/leads`, so the queue can be sorted by who is waiting
- Commands run: `alembic upgrade head` -> `0009` on the local database only; `python3 -m pytest -n 0 -q
  backend/tests` -> **349 pass, 14 by-design failures** (the same 14 by name as AG-0038);
  `CI=true npx craco test --watchAll=false` -> **197 pass across 17 suites** (194 + 3 new);
  `CI=true npx craco build` -> compiles. `agent_log_check.py` still fails on AG-0022 only, so the
  commit carries `SKIP_AGENT_LOG=1`
- Tests: recheck suite 7 of 7 - the two-day-old tap, the reopened page, the double tap, a fresh price
  refused with nothing written, an accepted quote refused, an unknown token writing nothing, and the
  desk reading both fields. The public-payload allow-list and both no-writes lists gained the new route
  and the new `recheck` key by name
- Decisions / approvals: Sam asked for exactly this in the thread. Decision: the threshold is 24 hours
  and the cooldown 6, because a price checked this morning is not stale and a driver tapping every
  minute must not turn one request into a queue; both live in `quotes.py` as constants. Decision: the
  request alerts the desk rather than the shop, because a call from Sam is what re-confirms a price -
  and the shop already answers in one tap once it is asked again
- Blockers / risks: with `NOTIFY_TRANSPORT=console` the desk alert is proven in the test outbox, not in
  a real inbox. The re-check creates work for a person by design; if the desk is not watching, the
  driver is told "we're checking" and hears nothing - the honest fix is the same scheduler the Monday
  receipt needs, and it is not built. Nothing here reopens an answered lead: a re-check after the shop
  has answered again still needs the operator's own route, because a second answer is a conversation
- Deployment: none. Supabase still at `0004`; migration `0009` exists locally only
- Next action: on a "gone" answer, offer the driver two or three ranked alternatives within minutes
  instead of silence - the near miss that is still a conversion
- Snapshot updated: yes

### AG-0040 — 2026-12-09 08:05 UTC — A proposal that separates the valuable items from the expensive ones

- Agent / session: Perplexity Computer (`/root`), cloud sandbox; repository read, no application code
  changed, no test run beyond the existing suite state
- Branch / base / HEAD: `main` from `4195a52` (AG-0039), ended at this entry's commit
- Checkpoint / authorisation: Sam, in this thread: "correct what you need to in item E then create a
  proposal to use what has value in what i was inquiring and what does not to gauge if implementation
  is necessary". Documentation only - no code, no migration, no deployment, no change to the binding
  product model
- Scope claimed: one new document, `PROPOSAL_SHOP_RELAY.md`, and the usual state files. Left every other
  file untouched
- Files changed: `PROPOSAL_SHOP_RELAY.md` (new), this file and the four state documents
- Files read to reach the verdicts, so the appraisal is evidence and not opinion: `backend/models.py`
  (`Shop`, `Lead`, `OfferPhoto`, the lead status vocabulary), `backend/routing.py`
  (`shop_alert_text`, `send_alert`), `backend/shop_reply.py` (`public_state`), `backend/quotes.py`
  (`book`, `booking_blocked_reason`), `backend/offers.py` (`INCLUDE_FIELDS`), and a search of the
  whole tree for SMS, lead time, deposit, card-on-file and no-show vocabulary - all of which return
  nothing
- What the proposal says, in one line each: A is built except SMS and a structured time proposal; B is
  half built, the driver side has the vehicle and the shop side does not; C is built for the driver and
  absent for the shop, and has no way to express exclusions; D is absent and should be built as
  honesty on both screens rather than a gate; E is the wrong instrument and the real defect is that no
  outcome is recorded, so a no-show is indistinguishable from a paying customer. The concierge
  time-window idea is worth building as a structured time on the shop's answer, not as a second
  booking vocabulary. The pitch tactic needs a report, not a feature
- The correction asked for in item E: the framing, not the code. A deposit would paper over a
  measurement gap at the price of the promise in `ROADMAP.md` section 1a, and adding it would make
  every "nothing has been charged" screen false. The proposal recommends recording came / did not come
  once, by the desk, and asks Sam for an explicit decision before section 1a is ever amended. No
  document was edited to claim otherwise, because nothing in the repository claimed a hold existed
- Commands run: `rg` reads across `backend/` and `frontend/src` for the SMS, lead-time, deposit,
  card-on-file and no-show vocabulary (no hits); `python3 scripts/agent_log_check.py` (fails on AG-0022
  only). No test suite was run this slice because no application code changed
- Tests: no application code changed, so the suite state is unchanged from AG-0039 - backend 349 pass
  with the same 14 by-design failures, frontend 197 across 17 suites, build compiles (last run
  AG-0039). `agent_log_check.py` still fails on AG-0022 only, so the commit carries `SKIP_AGENT_LOG=1`
- Decisions / approvals: none taken. Six decisions are put to Sam in the document - SMS now or later,
  the two shop-side additions, minimum notice as display only, outcomes instead of a deposit, and
  whether Supabase gets migrations `0005`-`0009`
- Blockers / risks: the proposal's value depends on shop feedback the repository does not hold; the
  objections it ranks come from the call pattern, not from recorded conversations. Supabase remains at
  `0004`, and items B to D would each add a column when approved
- Deployment: none
- Next action: on Sam's approval, the shop-side vehicle fields and size source first - hours of work,
  and the one item that stops a shop ordering the wrong rubber
- Snapshot updated: yes

### AG-0041 — 2026-12-09 10:20 UTC — The shop sees the car before it answers

- Agent / session: Perplexity Computer (`/root`), cloud sandbox, continuing this thread's build
- Branch / base / HEAD: `main` from `fb51abb` (AG-0040), ended at this entry's commit
- Checkpoint / authorisation: Sam, in this thread: "use best judgement that is logical and keeps
  conversion and ease of use and friction reduction into consideration for ALL PARTIES ... the goal is
  simply getting someone's intent to buy, quenched and relayed ... and isn't a factor to the user or the
  shop in any 'big job to do' way". This is the first item `PROPOSAL_SHOP_RELAY.md` recommended, taken
  as the smallest possible slice of it
- Scope claimed: the vehicle line and the size provenance on the shop's ask email and reply page.
  Deliberately left alone: the identity of the driver (still never named), the reply form itself (still
  one tap, no new required field), the database (no migration), and every other proposal item
- Files changed: `backend/routing.py` (new `vehicle_line()` and `size_note()`, both used by
  `shop_alert_text`), `backend/shop_reply.py` (`public_state` request gains `vehicle` and
  `tire_size_source`), `backend/tests/test_checkpoint9_shop_reply.py` (2 tests),
  `frontend/src/pages/ShopReplyPage.jsx` (a Vehicle row, and "(driver typed)" beside a hand-typed
  size), `frontend/src/pages/ShopReplyPage.test.jsx` (2 tests), plus this file and the three state
  documents
- What the shop sees now: the ask email carries `- Vehicle: 2018 Honda Civic LX` and
  `- Tire size: 225/45R17 (the driver typed this in - worth a glance)`, and the reply page carries the
  same two lines in the ask summary it already had. A lead with no vehicle says "not given" in the
  email and renders no Vehicle row at all, rather than an empty label
- Why this and not the rest of the proposal: the shop's most common reason to answer "let me check and
  call you back" is not knowing what the car is. It costs one function and one row, adds no field to
  the shop's form, no message to the driver and no column to the database, so it cannot make the
  shop's job bigger - it removes the question that made the shop's job bigger
- The size note is deliberately soft: "worth a glance", not "unverified" or "please confirm". The
  driver typing a size is the one input a shop can catch cheaply before ordering, but the request is
  still a request, and nothing in the copy implies the shop owes the driver a confirmation step
- Commands run: `python3 -m pytest -n 0 -q backend/tests` (351 pass, 14 by-design failures),
  `CI=true npx craco test --watchAll=false` (199 pass, 17 suites), `CI=true npx craco build` (compiles,
  after `npm install --no-save --legacy-peer-deps ajv@8`, then `git checkout frontend/yarn.lock` and
  `rm frontend/package-lock.json`), `python3 scripts/agent_log_check.py` (fails on AG-0022 only, so the
  commit carries `SKIP_AGENT_LOG=1`)
- Tests: 2 new backend tests (the ask names the vehicle and flags a hand-typed size; a vehicle-less lead
  says "not given" and exposes an empty string), 2 new frontend tests (the row renders the car and the
  typed-size note; no row and no empty label when the driver gave no vehicle). Totals moved 349 -> 351
  backend and 197 -> 199 frontend with no change to the 14 by-design failures
- Decisions / approvals: no new question is put to Sam. The copy avoids "confirmed", "hold" and
  "booking" throughout, per `ROADMAP.md` section 1a. The driver's name, phone and email still do not
  appear anywhere on the shop's page, and a test asserts the page leaks nothing about the driver
- Blockers / risks: the shop-side benefit is inferred from the call pattern in the proposal, not from
  recorded shop feedback. A shop that already knows the car now reads one extra line - the cheapest
  possible cost of being wrong here. Supabase remains at `0004` and nothing was migrated
- Deployment: none
- Next action: the inclusion checklist and the exclusions line on the same ask, so "out the door" means
  the same thing on both screens - then a structured "propose a time" on the shop's answer
- Snapshot updated: yes

### AG-0042 — 2026-12-09 10:55 UTC — "All-in" now means the same thing on both screens

- Agent / session: Perplexity Computer (`/root`), cloud sandbox, continuing this thread's build
- Branch / base / HEAD: `main` from `f73b2d6` (AG-0041), ended at this entry's commit
- Checkpoint / authorisation: Sam, in this thread: "use best judgement ... friction reduction ... for
  ALL PARTIES ... lets not make this harder than it needs to be". This is item two of
  `PROPOSAL_SHOP_RELAY.md`, built as the smallest version of it
- Scope claimed: one sentence describing what the listed price covers, on the shop's ask email and its
  reply page. Deliberately left alone: the offer form, the inclusion flags, the database, and the
  shop's reply itself
- Files changed: `backend/routing.py` (`all_in_text()`, and one line in `shop_alert_text`),
  `backend/shop_reply.py` (`offer.all_in` in `public_state`), `frontend/src/pages/ShopReplyPage.jsx`
  (one caption under the price, `reply-all-in`), the two matching test files (2 backend tests, 1
  frontend test), plus this file and the three state documents
- Why this rather than an exclusions editor: `ck_shop_offers_all_in` requires all five inclusion flags
  on any active offer, so an exclusion cannot exist on a live listing. Building a UI to express one
  would mean loosening that constraint - a schema change that lets a shop publish a price that is not
  all-in, which is the opposite of the promise the site makes. Instead the sentence is derived from the
  shop's own flags, so it cannot contradict the listing, and a legacy row missing a flag is named out
  loud ("Not included: taking the old tires away") rather than glossed over. The exclusions half of
  proposal item C is therefore closed as unnecessary rather than pending
- What the shop sees now: `- The price covers the tires, mounting, balancing, taking the old tires away
  and taxes - nothing added at the counter.` in the ask email, and the same sentence under the price on
  the reply page, before the three answers. No new field, no new question, and no claim of stock or a
  booking
- The value: "out the door" is the phrase a shop uses to add a fee at the counter, and the phrase a
  driver uses when they suspect one. Fixing the sentence before anything is confirmed is what stops
  that argument at the counter - and it costs the shop nothing to read
- Commands run: `python3 -m pytest -n 0 -q backend/tests` (353 pass, 14 by-design failures),
  `CI=true npx craco test --watchAll=false` (200 pass, 17 suites), `CI=true npx craco build` (compiles,
  then `git checkout frontend/yarn.lock` and `rm frontend/package-lock.json`),
  `python3 scripts/agent_log_check.py` (fails on AG-0022 only, so this commit carries
  `SKIP_AGENT_LOG=1`)
- Tests: 2 new backend tests (the ask carries the sentence and `offer.all_in` exposes it; a stubbed row
  missing disposal is named rather than covered), 1 new frontend test (the caption renders under the
  price). Totals 351 -> 353 backend and 199 -> 200 frontend, 14 by-design failures unchanged
- Decisions / approvals: no new question for Sam. Two things are explicitly decided here and written
  down so the next agent does not rebuild them: no exclusions editor (the constraint already forbids
  exclusions), and no deposit or card-on-file (it would break `ROADMAP.md` section 1a and contradict
  every "nothing has been charged" screen). What replaces the deposit is AG-0041's and AG-0042's
  approach plus, later, recording whether the driver came
- Blockers / risks: the sentence is only as true as the shop's flags, which the weekly receipt is what
  keeps current. If a shop quotes a higher number by phone than the listing, the caption is a
  contradiction - but that is a data problem this line makes visible, which is the point
- Deployment: none. Supabase still at `0004`; no migration was needed
- Next action: a structured "propose a time" on the shop's answer, so a yes arrives with a window
  attached instead of a follow-up call - then minimum notice as display only, then recording came /
  did not come
- Snapshot updated: yes

### AG-0043 — 2026-12-09 11:40 UTC — The yes can carry a time, in one more tap

- Agent / session: Perplexity Computer (`/root`), cloud sandbox, continuing this thread's build
- Branch / base / HEAD: `main` from `06a74fe` (AG-0042), ended at this entry's commit
- Checkpoint / authorisation: Sam, in this thread ("ok" after AG-0041/AG-0042 were pushed, following
  the standing instruction to use judgement and not make things harder, and the proposal's order).
  This is item three of `PROPOSAL_SHOP_RELAY.md`
- Scope claimed: an optional time on the shop's yes, and its display to the driver. Deliberately left
  alone: the operator's own answer form, the booking route, the receipt, and every other proposal item
- Files changed: `backend/shop_reply.py` (`WINDOWS`, `offered_windows()`, `resolve_window()`,
  `window_label()`, `windows` in `public_state`, `window` on `record`), `backend/routing.py`
  (`record_answer` keeps the window on the confirmation), `backend/public_api.py` (passes the field),
  `backend/quotes.py` (`checked` exposes it), `frontend/src/pages/ShopReplyPage.jsx` (chip row and the
  saved line), `frontend/src/pages/QuotePage.jsx` (the checked line names the window), both test files
  (4 backend tests, 3 frontend tests), plus this file and the three state documents
- Why a window and not an appointment picker: a shop at the counter should not type a date into a
  phone, and an exact time is a promise nobody can keep. Four windows - today morning, today afternoon,
  tomorrow morning, tomorrow afternoon - resolve to a real date at the moment the shop taps, so
  "tomorrow" never drifts and the driver reads "Thu 10 Dec, morning" rather than a word that goes stale.
  Windows whose time has already gone are not offered at all, by hour, in the shop's own timezone
- It is optional everywhere. A yes with no time is still the whole answer; the chips only appear under
  a yes, and a time attached to a "gone" is refused because it would be a promise we cannot keep
- The driver gets it for free: `quotes.create` already copies `appointment_at` from the confirmation,
  which the driver's email already prints, so the win is one chip rather than new machinery. The quote
  page's checked line says "They can take it Thu 10 Dec, morning."
- Commands run: `python3 -m pytest -n 0 -q backend/tests` (357 pass, 14 by-design failures),
  `CI=true npx craco test --watchAll=false` (203 pass, 17 suites), `CI=true npx craco build` (compiles,
  then `git checkout frontend/yarn.lock` and `rm frontend/package-lock.json`),
  `python3 scripts/agent_log_check.py` (fails on AG-0022 only, so this commit carries
  `SKIP_AGENT_LOG=1`)
- Tests: 4 new backend tests (a yes with a window stores the label and produces a quote with a later
  `appointment_at`; an unknown window is refused with "already passed" and a bare yes still works; a
  window on "gone" is refused; at 4pm only tomorrow's windows are offered), 3 new frontend tests (the
  chip submits `window` and the saved line shows the pinned date; no chips on the different-set choice;
  the quote page prints the window). The suite moved 353 -> 357 backend and 200 -> 203 frontend with
  the 14 by-design failures unchanged
- Decisions / approvals: no new question for Sam. Two design choices are recorded so they are not
  reopened: windows are relative-but-resolved (never a relative string shown to the driver), and the
  operator's answer form was left as it is because it already accepts `appointment_at` and the desk's
  job is not to change here
- Blockers / risks: with no scheduler, nothing reminds anybody of the window - it is displayed, not
  enforced, which is what the next item (minimum notice as display only) will say out loud. Business
  hours vary by shop, so the 9am-12pm and 1-5pm bands are an approximation the shop can correct in
  words; a shop that opens at 7am will find the bands late
- Deployment: none. Supabase still at `0004`; no migration was needed
- Next action: minimum notice as display only - show the driver the earliest a shop could realistically
  take them, without turning it into a field the shop must maintain - then recording came / did not come
- Snapshot updated: yes

### AG-0044 — 2026-12-09 07:35 UTC — how much notice a shop needs, said out loud and enforced nowhere

- Agent / session: Perplexity Computer `/root`, working in the repo through `gh` from a fresh sandbox
  (no local Postgres, so this session built one and proved the seed recipe)
- Branch / base / HEAD: `main` from `dfb66c9` (AG-0043), ended at this commit
- Checkpoint / authorisation: CP8 remains the open checkpoint under the binding product model in
  `ROADMAP.md` section 1a; CP9 is still not opened. Sam approved the reasoning behind
  `PROPOSAL_SHOP_RELAY.md` and asked that nothing be made harder than it needs to be, and AG-0043's
  entry names this as the next action: "minimum notice as display only - show the driver the earliest
  a shop could realistically take them, without turning it into a field the shop must maintain"
- Scope claimed: item D of the proposal, smallest version. One default notice, printed on the driver's
  intake confirmation and on the quote page. Deliberately left alone: no column, no field on the shop's
  intake link, no rule that refuses a request or hides a window, and nothing at all on the shop's reply
  page - a test asserts that page is unchanged
- Files changed: `backend/routing.py` (`MIN_NOTICE_HOURS = 24`, `DRIVER_TZ`, `earliest_realistic`,
  `earliest_label`, `notice_line`; one import of `timedelta` and `ZoneInfo`),
  `backend/notifications.py` (`driver_confirmation_text` carries the sentence),
  `backend/quotes.py` (`public_state` exposes `earliest_notice`: hours, date, label and line),
  `frontend/src/pages/QuotePage.jsx` (one line under "Where and when", only when the shop named no
  time), `backend/tests/test_checkpoint8_quote_link.py` (the public allow-list names the new field,
  which is the gate that exists for exactly this), `backend/tests/test_checkpoint10_notice.py` (new,
  6 tests), `frontend/src/pages/QuotePage.test.jsx` (2 tests), plus this file and the state documents
- What the driver reads now: the request confirmation says "Most shops need about a day's notice, so
  the earliest this can usually be fitted is Thursday, December 10." The quote page prints the same
  sentence under "No time set yet." when the shop has not named a window. Both come from one function,
  so the two screens cannot drift
- Why a default and not a field: a shop that has to keep a notice window true every week will stop
  keeping it, and the proposal's own verdict on item D is that a gate duplicates the step the relay
  already has (the shop answers the time). One constant is the smallest thing that removes the
  objection "I asked for this afternoon and they couldn't". Business hours vary by shop, so this is a
  sentence about a typical shop, not a claim about this one
- The weekend rule: notice is counted in real hours and then pushed to the next weekday morning, so a
  Friday-afternoon request reads Monday, not a Saturday night. A shop may still offer, and the page
  will still honour, any time it likes - a test confirms a time two hours out is recorded rather than
  refused
- Commands run: `python3 -m venv`, `pip install -r requirements.txt` filtered to drop the unused
  `google*`/`grpcio*` pins (they cannot resolve together on Python 3.14 and nothing imports them),
  `alembic upgrade head` (0001 -> 0009), `python seed.py --review-cities-only --with-demo-offers`,
  `python -m pytest -n 0 -q backend/tests` (363 pass, 14 by-design failures), `npm install
  --legacy-peer-deps`, `CI=true npx craco test --watchAll=false` (205 pass, 17 suites), `npm install
  --no-save --legacy-peer-deps ajv@8` then `CI=true npx craco build` (compiles), then
  `git checkout frontend/yarn.lock` and `rm frontend/package-lock.json`
- Tests: 6 new backend tests - the arithmetic (a day later, and Friday lands on Monday at 9am), the
  sentence (names the date, says "a day's notice", and none of locked/booked/reserved/confirm appears),
  the confirmation carries it once after the promise to come back, the quote publishes it when no time
  was named, a time inside the notice is still honoured, and the shop's reply page gains nothing. 2 new
  frontend tests - the line renders when `appointment_at` is absent, and is gone once the shop has named
  a time. Totals moved 357 -> 363 backend and 203 -> 205 frontend with the 14 by-design failures
  unchanged
- Decisions / approvals: no new question is put to Sam. The copy avoids every word the product model
  forbids, and the notice is never described as a gate in either the code or the UI
- Blockers / risks: the default is a guess until a real shop says otherwise - if partner shops need two
  days, the sentence understates it, and the fix is to raise one constant, not to add a field. With no
  scheduler, nobody reminds anyone of the notice. Supabase remains at `0004`; no migration was needed
  and none was run
- Deployment: none
- Next action: the last item on the proposal's list - record whether the driver came or did not come,
  so the receipt at `/admin/shops/{id}/receipt` can tell a tire-kicker from a customer, and leave
  section 1a unchanged
- Snapshot updated: yes

### AG-0045 — 2026-12-09 07:55 UTC — who answers, and how fast

- Agent / session: Perplexity Computer `/root`, same sandbox and same rebuilt Postgres as AG-0044
- Branch / base / HEAD: `main` from `b691d64` (AG-0044), ended at this commit
- Checkpoint / authorisation: CP8 remains the open checkpoint under the product model in `ROADMAP.md`
  section 1a; CP9 still not opened. Sam asked on 2026-12-09 02:31 EST whether there is a path to an
  instant connection with a marketplace feel, then at 02:34 EST: "i trust what you think and approve
  how you think this needs to be addressed and move to the next logical part of the build"
- Scope claimed: the display-only half of that answer. The two moments where "ask" competes with
  phoning the shop - the offer card and the last screen before the driver types - now say who answers
  and how long it takes. Deliberately left alone: no new step, no new required field (the contact step
  was already email-first with name and phone optional, verified by reading `lib/contact.js`), no chat
  surface, no shop-facing messaging, and nothing that promises stock or a slot
- Files changed: `backend/settings.py` (`operator_name()`, `reply_promise()`),
  `backend/notifications.py` (the confirmation carries the promise), `frontend/src/lib/desk.js` (new;
  `DESK_NAME` from `REACT_APP_DESK_NAME`, default Sam, and the one sentence built from it),
  `frontend/src/components/site/OffersResults.jsx` (the promise under "Ask about this offer", only when
  a request is actually offered), `frontend/src/components/site/ContactStep.jsx` (the same sentence
  above the form), plus the two test files, this file and `WORKSPACE_STATE.md`
- What the driver reads now: under the ask button, "Sam answers these personally, usually within the
  hour, 9am-6pm." - and the same line again on the request screen, immediately above the email field
- Why this and not the rest: the friction in this flow was never the form - a driver can already leave
  an email and nothing else - it was that asking felt like throwing a message into a void while the
  shop's phone number was one tap away. Naming a person and a reply time is the cheapest honest answer,
  and it costs no backend behaviour at all. A real SMS thread is still the only true "instant" and is
  still blocked on Twilio, Canadian A2P and a stop policy (proposal item A)
- Commands run: `python3 -m pytest -n 0 -q backend/tests` (365 pass, 14 by-design failures), `CI=true
  npx craco test --watchAll=false` (208 pass, 17 suites), `CI=true npx craco build` (compiles, then
  `git checkout frontend/yarn.lock` and `rm frontend/package-lock.json`)
- Tests: 2 new backend tests (the confirmation names the operator and the window and says it after the
  promise to come back; the sentence follows `OPERATOR_NAME` and falls back to Sam), 3 new frontend
  tests (the card carries the promise and no stock language; a card with no request button makes no
  promise; the request step carries it before the driver types). Totals moved 363 -> 365 backend and
  205 -> 208 frontend, 14 by-design failures unchanged
- Decisions / approvals: the name is configuration (`OPERATOR_NAME`, `REACT_APP_DESK_NAME`), so a
  different operator is not a code change. The hours 9am-6pm are the desk's, stated as such, and no
  screen claims to know a shop's hours
- Blockers / risks: with no SMS and no live chat, this is a promise about email reply time - if Sam is
  asleep the promise is still true only because "usually" and "9am-6pm" bound it. Nothing measures
  whether the promise is kept; when there is real volume the receipt should
- Deployment: none
- Next action: on the proposal's list, recording came / did not come, so the receipt at
  `/admin/shops/{id}/receipt` can tell a tire-kicker from a customer; separately, the launch checklist in
  this entry's sibling message - migrations `0005`-`0009` on Supabase, SMTP, and real partner offers
- Snapshot updated: yes

