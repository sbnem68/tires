Updated: 2026-12-10, 18:42 EST (23:42 UTC, AG-0125 - **the AG-0124 slice is green on CI, measured.** Run
`48674057280` failed only where it should: the repository's no-writes contract enumerates every route allowed to
write, so the new `POST /api/shop/{token}/offers/{offer_id}/restore` had to be declared there with its reason - it
un-does one of the shop's own take-downs, publishes nothing a price had not already earned, and sends a
never-published price back to the desk's queue. That is now in `test_checkpoint2_no_writes.py`. The six AG-0124
backend tests passed on that run against PostgreSQL, so they are measured rather than written-only. Nothing about
the fixes changed. Still open: the 390px re-walk of `/shop/<token>` since these changes, then the AG-0123 patch
items. `main` still `8674e30`; nothing merged, nothing deployed, Supabase untouched.

Updated: 2026-12-10, 18:36 EST (23:36 UTC, AG-0124 - **the nine shop-page defects are fixed, worst first, and
both dead ends now have an undo that cannot publish more than a price earned.** Read on the goal rather than the
list: what a driver sees has to be true before anything is convenient, and a shop left without a next step stops
keeping its prices true. The preview shows a confirmation date only for `live`/`expiring` prices and otherwise says
why in that price's own words; a draft can be corrected (it goes back to the desk, still a draft) and taken down;
a taken-down price has "Put it back" - and a price that was never published returns to the desk's queue, not the
site, so a take-down and undo cannot publish a price no person read. A price's action answers inside its own card
and closes the change panel, replacing a confirmation that rendered 393px above the viewport. The summary says "3
prices are showing to drivers" with no denominator over waiting and taken-down prices, and an empty shop reads "No
prices yet" with what to do. One status sentence instead of two before the demand card; a blank size gets
blank-size words with the message under its own field; the setup nudge reads "Step 2 of 4 ... Done: ..." from
`frontend/src/lib/shopSteps.js`, shared with the wizard; placeholders are package examples one shade lighter than
typed text; "That price is off the site."; the photo badge is a small chip inside its 44px target; no orphaned
"tap". Frontend **348 passed across 32 suites** (`CI=true npx craco test --watchAll=false`, 8 new, one existing
test updated deliberately for the inline confirmation). Backend **6 tests written and not run**: there is no
PostgreSQL here and `DATABASE_URL` is unset, so `backend/tests/test_shop_defect_repairs_ag0124.py` is the one
unmeasured part of the slice - run it where a database exists before trusting it. New route: `POST
/api/shop/{token}/offers/{offer_id}/restore`. The page has not been re-walked at 390px since these changes. `main`
still `8674e30`; nothing merged, nothing deployed, Supabase untouched. Next action: run that backend test file with
`DATABASE_URL` set, then re-walk `/shop/<token>` at 390px against `test-shop-hamilton`, then take the AG-0123 patch
items (desk stage roll-up; the quote reveal gate as an explicit product decision).

Updated: 2026-12-10, 18:04 EST (23:04 UTC, AG-0123 - **nothing was built this turn: the open shop defects and
Sam's pasted upgrade patch are now on record, each with a risk read, so the next agent resumes rather than
re-deriving.** The nine shop defects stand as AG-0121 measured them, worst first - the driver preview saying
"Confirmed by the shop today" on a price drivers cannot see; the two dead ends (a taken-down price with no
republish, a waiting price with no "Change price"); a mid-page "Still this price" whose confirmation lands 393px
above the viewport and leaves the change panel open; "1 of 4 prices are showing to drivers" and "0 of 0" on an
empty shop; two identical status cards before the demand card; an empty size answering "does not look right ...
like 205/55R16" 400px from its field; a setup nudge that never shows progress; two placeholders that read as
values; and three small ones. The patch is not one thing: its driver hunks are the AG-0122 work already on this
branch, so `git apply` conflicts and a hand re-apply would undo seven fixes - take only the desk stage roll-up
(`backend/desk.py`, `GET /desk/stages`, `deskApi.adminDeskStages`, the `AdminDeskPage` panel) and the quote
reveal gate (`quotes._directions_url`/`_calendar_url`, `shop` null until accepted, `QuotePage`). Three parts will
cause problems as written: the reveal gate contradicts `test_checkpoint8_quote_link.py:136` and hides the shop on
the page the desk just emailed; the stage counts are accumulated over the last 40 rows but rendered as totals; and
"Checked by N drivers" is really "N requests chose this offer", a metric nothing records. No test ships with any
of it. State at `6a6b396`: frontend **340 across 32 suites**, backend **586 passed / 14 by-design**, build
compiles (measured in AG-0122, not re-run here). `main` still `8674e30`; nothing merged, nothing deployed,
Supabase untouched. Next action: shop defect 1, then 2 and 3, re-walking `/shop/<token>` at 390px after each.

Updated: 2026-12-10, 18:05 EST (23:05 UTC, AG-0122 - **the driver side is finished to meet the shop side,
walked at 390px, and the seven things that walk broke are fixed.** The wizard is five steps (City, Need, Size,
Prices, Request): saving a size opens the prices in one tap, "I don't know my size" takes year/make/model and
hands the car straight to the request as a four-step path, and the preferences step and travel radius are gone -
budget is a results filter, timing is asked with the request. Public offers now carry `shop_area` and `shop_key`
and never the shop's name, so a driver reads "Partner shop in Hamilton" until a price and a time are accepted;
the shop's "See it as a driver does" preview renders that same exported card, so the two sides cannot drift.
Seven defects found by walking `/tire-match?city=hamilton` at 390px against the same local `test-shop-hamilton`
data: "confirms this a pair" in the ask note; "1 offers" and a different question on the phone bar than on the
card above it; the bar fixed over the footer, hiding the last line of the page (now sticky, clear at maximum
scroll); 34px and 38px tap targets (now 44px); "Step 5 of 5" on a path that never offers the prices screen (now
"Step 4 of 4" and "Back to your car"); budget chips reading "$600-$800" while filtering as a ceiling of $800
(now "Under $800" everywhere, including `BUDGET_LABELS` on the desk); and a focus ring on a heading that read as
an empty field. Frontend **340 passed across 32 suites**, backend **586 passed / 14 by-design**, build compiles.
**The nine shop-page defects from AG-0121 are still open and are now written up in AG-0122 with an intended
approach for each** - item 1 (the driver preview claiming a confirmation on a price drivers cannot see) is the
next action. `main` still `8674e30`; nothing merged, nothing deployed, Supabase untouched.

Updated: 2026-12-10, 17:40 EST (22:40 UTC, AG-0121 - **the 390px walk is done and the page is not ready on a
phone.** Walked against `test-shop-hamilton` on a local stack (the host serves `main`, which has none of this
code): a fresh shop, an empty slot, a saved first price, two prices waiting for the desk, a taken-down price,
and the driver preview from each. Layout holds - `scrollWidth` is 390 in every state, nothing clipped, no
contrast failure, every control 44px except the 28px wordmark link. Nine things break. Worst: the driver
preview claims "Confirmed by the shop today" for a price that is *waiting for the desk* and for one that is
*taken down* - a confirmation claim on a price drivers cannot see, the AG-0119 defect one level up. Then two
dead ends: a taken-down price has no republish and a waiting price has no "Change price", so a mis-tap or a
typo is unfixable from the shop's side. "Confirmed for this week." after a mid-page tap renders 393px above
the viewport and leaves the change panel open. "1 of 4 prices are showing to drivers" is both a plural verb
and a denominator that counts waiting and taken-down prices; an empty shop reads "0 of 0". Two identical
status cards run ~200px before the demand card. An empty size answers "does not look right ... like
205/55R16" 400px below its field. The setup nudge never shows progress. Placeholders read as filled (the
change panel's is the current price). `main` still `8674e30`; nothing merged, nothing deployed, Supabase
untouched. Next action: fix the preview's state claim, then the two dead ends, then re-walk at 390px and once
in Safari.

Updated: 2026-12-10, 17:05 EST (22:05 UTC, AG-0120 - **the browser pass's small repairs are in, and the city
hero no longer says "booked".** The photo remove control is 44px over an 80px thumbnail; an empty slot's
message clears on the first edit and returns on save if it is still true; the `/hamilton` hero reads "Checked
with the shop before you decide". "1 needs a tap" and the hidden confirm/change buttons on a taken-down price
were already done in AG-0119 and were re-checked. Frontend **331 passed across 31 suites** (three new, one new
suite), build compiles. Mail and texts unchanged and not changeable here: the host's `/api/health` reports
`email: console / delivers false`, so an SMTP app password in `/admin/settings` is the unblock, and `twilio`
appears nowhere in the code - Phase 2's SMS slice plus its three credentials are needed. `main` still
`8674e30`; nothing merged, nothing deployed. Next action: walk `/shop/<token>` at 390px against
`test-shop-hamilton`, then the last page defect (tier summary before a brand is typed).

Updated: 2026-12-10, 16:50 EST (21:50 UTC, AG-0119 - **the preview stops inventing a confirmation date,
and the shop page stops claiming what a price is not doing.** `previewOffer` now carries only a price's real
`confirmed_at`; an empty slot's preview has none, so the card shows no trust line and a sentence underneath
says why, while a filled slot passes the price's own date and keeps the real "Confirmed by the shop ..." line.
`photoLine` speaks per state - a draft says drivers will see the photos once the price shows, a taken-down
price says nothing about drivers - and a taken-down price no longer offers "Still this price" or "Change
price", because re-confirming never republishes a paused offer. The weekly tap is now "1 needs a tap".
Frontend **328 passed across 30 suites** (six new) measured with `npx craco test --watchAll=false` and
`REACT_APP_BACKEND_URL=` empty; build compiles. Nothing merged, nothing deployed, `main` still `8674e30`.
Still open from the handoff's browser list: the stale empty-slot validation message, the 24px photo remove
target, the tier summary before a brand is typed, and the `/hamilton` "Booked only once the shop confirms"
line. Next action: walk `/shop/<token>` at 390px against `test-shop-hamilton`.

# Tires4Today Workspace State

> Read [`AGENTS.md`](./AGENTS.md) and [`AGENT_LOG.md`](./AGENT_LOG.md) first. This file is the
> environment and approval snapshot; `AGENT_LOG.md` is the record of who is doing what right now.

Updated: 2026-12-10, 16:45 EST (21:45 UTC, AG-0118 - **the builder's handoff document is read.** It adds
seven browser-pass defects on the review branch (an empty slot keeps its stale validation message; a 24px
photo remove target; draft and paused prices say "Drivers see these on your price" when they do not; a
taken-down price still shows "Still this price" and "Change price" although re-confirming never republishes
it; the summary prints "well-known brand" before a brand is typed; "1 need a tap" should be "1 needs a
tap"; and the `/hamilton` hero says "Booked only once the shop confirms", which is forbidden copy on a live
page). It also records that **Phase 2 and Phase 3 are approved and not started** - Phase 2 is email-first
contact with an options-table email and opt-in Twilio texts honouring STOP, Phase 3 is a vision model
reading a shop's photos to pre-fill an empty slot, hooked at `EmptySlot` or on upload - and that
`scripts/live_check_shop_slots.py` reads `SUPABASE_POOLER_URL` and **must always roll back**, because a
committed test price on `test-shop-hamilton` would publish to real Hamilton drivers. One item for Sam: a
GitHub token was pasted into chat and an SSH key displayed during the build, so both should be revoked.
AG-0117's account of the builder's fifteenth by-design failure is corrected here - its cause is open, and
CI's 14 is the measurement. Next action: fix the preview/draft/paused price-honesty items as one change,
then walk the page at 390px.

Updated: 2026-12-10, 16:25 EST (21:25 UTC, AG-0117 - **the review is finished; the merge is not.** The review
branch `review/ag-0116` (`edd93ba`, draft PR #30) is congruent with the build and carries real value, and the
argument is written down in `AGENT_LOG.md` AG-0117 so it does not have to be made twice. In short: the patch
applies per file rather than in one piece, but the drift is line offsets and the two log files; every symbol
it needs exists on `main`; the only allow-list change is 11 lines for the two photo routes; `OfferCard` is
exported and reused instead of a second driver card being written; `DetailsCard` from #29 survives; photos
are Postgres bytes through the existing `offer_photos` table; `demand_gaps` reads real `Lead` rows and never
shows zero. Measured on CI: run `48647639804` green on backend, frontend and log, **584 passed / 14
by-design** and **322 across 30 suites**; the follow-up run `48648059354` on the documentation commit is
green too. **Three things must be fixed or done before merge**: `previewOffer` stamps `freshness.confirmed_at`
to now, so the previewed card can read as freshly confirmed when the price is not; the 506-line
`ShopPage.jsx` rewrite has never been opened in a browser, so the shop page needs a walk against
`test-shop-hamilton`; and `/api/admin/nudges/due` is still unobserved on the host for want of an admin
token. `main` is still `8674e30` and the host still serves it - nothing merged, nothing deployed, no
migration run, and the hosted `test-shop-hamilton` row untouched. Next action: Sam's decision on PR #30.

Updated: 2026-12-10, 16:20 EST (21:20 UTC, AG-0116 - **the four-slot shop page is on a review branch, not
on `main`.** Built by an Emergent session in `/app` and handed over as a patch on top of `66bf05e`; applied
here on `8674e30`, renumbered from the handoff's AG-0115 because `main` already carries one, with `handoff/`,
`test_reports/iteration_5.json` and the extra `plan/plan.md` left out. It turns the shop page into four
labelled slots with a real driver preview and phone photos, adds token-scoped photo routes over the existing
`offer_photos` table, draws real demand counts from `Lead` rows, gates the staging bar on a desk session, and
carries a city from a city page into the wizard. The patch does not apply in one piece but does per file;
every symbol it needs exists. CI on the branch is the measurement; nothing is merged and the host still
serves `8674e30`.

Updated: 2026-12-10, 14:40 EST (19:40 UTC, AG-0115 - **#29 is merged and the card is live on the host.**
`main` is `66bf05e`; Railway redeployed, and the host answered 502 during the restart before returning 200
with `0019`, `environment: "staging"`, console mailbox. The served bundle moved `main.0f2dd6b0.js` ->
`main.32e0fdbb.js` and carries "Your shop details", "There is no email on file" and "Check or change", so
the card is the shipped build. `GET /api/shop/<token>` carries `profile` with `has_email` false. The save
path was walked through `POST /profile`: an email flipped `has_email` true and the step 0 -> 1, clearing it
flipped it back, and the step was restored to 0 by SQL so the row is exactly as AG-0114 created it.
**Not observed**: `/api/admin/nudges/due` needs an admin token this session lacks, so the reason flip is
asserted by `nudges._reachable` and its three tests, not seen on the host. Tests not run locally (no
`DATABASE_URL`, no `node_modules`); CI was green on `e3d7a9f` before the merge. Next action: an SMTP app
password in `/admin/settings`, then **Send a test**.

Updated: 2026-12-10, 14:30 EST (19:30 UTC, AG-0114 - **the fifth shop is on the host, and the host is one
merge behind it.** The Supabase connector was connected, so `test-shop-hamilton` was written into the hosted
project with SQL matching `TEST_SHOP` field for field - non-demo, onboarding, address, phone, capacity 4,
`nudge_opt_in`, blank email, a 32-character url-safe link minted at creation - under
`on conflict (slug) do nothing`, so a re-run adds nothing and rotates nothing. The token was never printed;
copy the link from Admin -> Shops. Verified on the host: `/api/shop/<token>` **200**, `/shop/<token>` **200**,
`/api/health` `0019`, `environment: "staging"`, `email` console-only. **The walk is still not possible**: the
payload has no `profile` key, so the host serves `main` and the card from **#29** is not deployed. Also
corrects AG-0113 - the host reports `staging`, so the seed's production guard was never the blocker, the
missing `DATABASE_URL` was. Tests not run this commit (documents only; no `DATABASE_URL`, no `node_modules`).
Next action: done in AG-0115 - #29 merged as `66bf05e`.

Updated: 2026-12-10, 15:05 EST (20:05 UTC, AG-0113, superseded by AG-0114 on the host - **a shop that can actually be walked.** Every router
and every reminder skips a demo shop, so the four demo partners can never prove the hub works.
`seed.py --with-test-shop` creates one non-demo staging shop, `test-shop-hamilton` - onboarding, with an
address, a phone, a sets-a-day figure and a link minted at creation - and never prints its token. Its email
is blank on purpose: filling that line in on its own page is the first thing the hub is for. Backend
**573 passed / 14 by-design**, frontend **306 across 29 suites**. PR **#27 merged** (`d30216d`); the hub PR
is now **#29** into `main`, with this as its third commit. Run against the hosted database by AG-0114.

Updated: 2026-12-10, 14:35 EST (19:35 UTC, AG-0112 - **the hub card was walked in a browser and corrected.**
Three defects the tests could not see: the "Check or change" control wrapped under its own text, the closed
card repeated the visibility sentence already printed above it instead of naming the line to fix, and the
"Saved" confirmation vanished because saving reloads the view and unloads the card - the message now goes to
the page's notice, which stays. A blank phone number no longer opens the form, because a missing phone hides
nothing; the field is still editable under "Check or change". Branch `feature/shop-hub`, stacked on the
still-unmerged #27. Backend **570 passed / 14 by-design**, frontend **306 across 29 suites**, build compiles.

Updated: 2026-12-10, 13:58 EST (18:58 UTC, AG-0111 - **the shop's details now live on the page the shop
already opens.** `GET /api/shop/<token>` carries `profile`, and `ShopPage.jsx` renders a "Your shop details"
card directly above the price sections: closed to one line when nothing is missing, open with the specific
sentence when a line is what hides every price, posting only the fields that changed to the same endpoint
the wizard already uses. `docs/SHOP_HUB.md` makes the principle binding - no email may carry the only copy
of anything; the hub is the base and a notification only points at it. Backend **570 passed / 14 by-design**,
frontend **305 across 29 suites**, build compiles. Two PRs open and stacked: **#27** (`can_deliver` honesty,
one line) and this slice on top of it.

Updated: 2026-12-10, 12:55 EST (17:55 UTC, AG-0105 - **PR #23 and #22 are merged and on `main`.** `main`
is `cf7d1ac`: the access portal now commits its writes (a link, its email row and any desk session survive
the request that made them), and the public site carries the two entry points - a "Shops and desk staff"
band under Locations, the same two links in the footer of every page, and `?mode=` deep links into
`/access`. The host answers `/api/health` `0018` (neither PR carried a migration) and
`POST /api/access/admin` mints instead of failing. Migration `0019` (RLS on the five tables `0012`
predates) is on `chore/rls-guard-0019`, PR **#24**, waiting)

Updated: 2026-12-10, 13:25 EST (18:25 UTC, AG-0109 - **the nudge run is armed and green, and the live
link row is proved.** Sam said yes, so `ADMIN_BASE_URL` (`https://t4.up.railway.app`) and
`SCHEDULER_TOKEN` are repository secrets; the "Daily nudges" scheduler account was re-keyed once rather
than duplicated, and run `48613181309` succeeded in 10s where `48572163327` had failed at "Check the run is
armed". `select count(*) from access_links` on the Supabase project returns **1** with one
`email_messages` row, which is the live proof AG-0107 could not make. The hosted project still reports
`rowsecurity = false` on the same five tables and `/api/health` still reports `0018` with
`email: {"transport": "console", "delivers": false}`. On `feat/email-provider-presets` (stacked on
`chore/rls-guard-0019`, PR #24): a provider picker and a `providers` endpoint for the mailbox,
`email` readiness on `/api/health`, and `docs/EMAIL_SETUP.md`. Backend **565 passed / 14 by-design**,
frontend **301 across 29 suites**, build compiles. Still missing: an SMTP credential, and an address on
all four demo shops)

Updated: 2026-12-10, 14:05 EST (19:05 UTC, AG-0110 - **#24 and #26 are merged and deployed.** `main` is
`8e4f91f`; `/api/health` on the host reports `0019` and `"email": {"transport": "console", "delivers":
false}`; `pg_tables` on Supabase reads `rowsecurity = true` for `access_links`, `admin_sessions`,
`email_messages`, `email_settings` and `shop_nudges` (only `alembic_version` is open, as designed). The
four demo shops carry addresses, `email_settings` row 1 points `public_app_url` at the live host, and
`can_deliver()` no longer claims delivery for a host with no password. Backend **568 passed / 14
by-design**, frontend **301 across 29 suites**, build compiles. The one missing piece for mail is a Google
app password)

Updated (previous, AG-0104): 2026-12-10, 12:52 EST (17:52 UTC, AG-0104 - the RLS gap closed. Six tables in `public` had
`rowsecurity = false`: `access_links`, `admin_sessions`, `email_messages`, `email_settings`, `shop_nudges`
and `alembic_version`. The first five are application data, and two of them hold hashes of live
sign-in links and live desk sessions, readable with the anon key - the exact defect `0012` closed and
`0015` to `0018` reopened by adding tables after it. Migration **`0019`** turns RLS on for those five,
creates no policies (same reasoning as `0012`: table owner bypasses, anon gets nothing), and
`backend/tests/test_rls_guard.py` now reads `pg_tables` and fails the suite if any table but
`alembic_version` is open, so `0020` cannot repeat it quietly. Local database at `0019`; host still `0018`
until PR **#24** merges. Backend 536 passed / 42 failed - the same 42 local-data failures as before,
plus the two new passes)

Updated (previous, AG-0102): 2026-12-10, 12:35 EST (AG-0102 - the access portal was writing nothing. `db.get_session` closes
without committing and `/api/access/*` never called `session.commit()`, so every minted link, its email
row and any admin session were rolled back when the request closed: on the host `POST
/api/access/admin` answered "check the log" while `access_links` stayed at 0 rows, and a token-authenticated
`GET /api/admin/me` left `admin_users.last_seen_at` null. Fixed in three places plus a regression test that
runs the route on its own session and reads the row back on another connection. Separately, the first owner
account now exists on the host (Sam, atireok@gmail.com, role `owner`, created directly in Supabase), so
`/api/access/state` answers `accounts: 1, desk_open: true`, that account's token is the way into `/admin`,
and the shared `ADMIN_TOKEN` bootstrap window is closed unless `ADMIN_ALLOW_SHARED_TOKEN` is set. Two PRs are
open and neither is merged: **#22** (AG-0101, entry links on the landing page and footer, frontend 299 tests
across 29 suites) and **#23** (AG-0102, this fix, backend `access_portal` 12 passed, full suite 534/42 the
same 42 that fail on an untouched tree here). `main` has not moved: `3d77eee`. Still missing for a real
sign-in on the host: SMTP (`can_email: false`, transport `console`) and an email on any of the 4 shops)

Updated (previous, AG-0099): 2026-12-09, 15:35 EST (AG-0099 - PR triage on Sam's "merge only those pr that are in scope". One PR
was open, #4, and it was closed rather than merged: 135 commits behind, the old offers shape, and its
premise already true on `main`, so merging it would move backwards. **No PR and no branch but `main` is
open.** `ROADMAP.md` gained §12e, the next three slices in order: make one hosted shop reachable (set an
email, configure the mailbox, walk ask -> reply -> receipt), give the quote page its "we emailed you" and
resend, then a paste-a-list intake for shops. No code changed, nothing deployed)

Updated (previous, AG-0097): 2026-12-09, 14:40 EST (AG-0097 - PR #21 **merged** as `2f18a5d` and deployed: the host serves
`main.71a56baf.js` with the new change-price copy, so the self-publish band there is 20% with a $25 floor
and a $300 ceiling (AG-0096). `/api/health` reports `0018`. Main is at this commit. Still blocking a hosted
walkthrough: no shop on the host has an email address, and the desk key is not in this session)

Updated (previous): 2026-12-09, 14:50 EST (AG-0096 - Sam: "if the 30 % doesn't make sense set logical parameters".
It did not: one percentage polices a $99 pair by a rounding and lets a $1,200 set promise $360 unread. The
self-publish band is now 20% with a $25 floor and a $300 ceiling (`intake.inside_publish_band`), with the
sentences that describe it aligned. Backend 561 passed / 14 by-design, frontend 293 across 28 suites,
build compiles. On `build/price-band`, PR #21, no migration; **awaiting Sam's word to merge**)

Updated (previous): 2026-12-09, 14:05 EST (AG-0095 - PR #20 **merged** as `4054c34` on Sam's "Yes, merge #20" and
deployed: the host serves `main.17c60a78.js`, which carries the honest copy, and `/api/health` reports
`0018`. Main is at this commit. AG-0094 before it walked the onboarded shop's prices page - confirm, small
change, big jump, pause, add a size - and fixed the two sentences it found. Still blocking a hosted
walkthrough: no shop on the host has an email address, and the desk key is not in this session)

Updated (previous): 2026-12-09, 14:20 EST (AG-0094 - the onboarded shop's prices page walked in a browser: confirm,
small change, big jump, pause, add a size, all behaving. Two false sentences fixed on that page - the
"showing to drivers" line no longer claims showing when nothing is confirmed this week, and the
change-price helper now says a small change publishes itself while a big jump is checked. Front-end copy
only, no migration. Backend 559 passed / 14 by-design, frontend 293 across 28 suites, build compiles.
Still blocking a hosted walkthrough: no shop on the host has an email address, and the desk key is not in
this session)

Updated (previous): 2026-12-09, 14:10 EST (AG-0092 - the shop's own journey walked end to end in one test and in a
browser, which found three silences: a shop's **first price never went live** (`has_live_price` read a
stale `shop.offers`), a finished shop kept its "you haven't finished setting up" banner (the beats never
wrote step 5), and an opening price carried no tire type so a driver filtering by type never matched it.
All three fixed with tests. Backend 559 passed / 14 by-design, frontend 291 across 28 suites, build
compiles. The host is at `0018` and still cannot email any shop - none of its four has an address)

Updated (previous): 2026-12-09, 19:30 EST (AG-0090 - the relay walked end to end in one test, and the
mailbox made a screen: `email_settings`, migration `0018`, three owner-only routes and `/admin/settings`.
Hosted project re-measured read-only at `0017`, and **none of its four shops has an email address**, so
no ask can be emailed there yet)

Updated (previous): 2026-12-09, 18:40 EST (AG-0089 - Slice A of `RELAY_AUTOMATION_PLAN.md`. The recheck now has
its own row at the top of Today and a "gone" answer now carries real alternatives; no migration, no route
added, nothing deployed. On `build/slice-a`, awaiting review)

Updated (previous): 2026-12-09, 12:50 EST (AG-0088 - PR #16 merged as `ca1e8c9` on Sam's "Merge it now". The access
portal is **deployed**: the host reports `migration_revision: "0017"`, `/access` serves 200, and
`/api/access/state` answers `can_email: false, transport: console, accounts: 0, desk_open: false`. One
sentence corrected so an unissued token is told apart from a spent one. The portal cannot actually email
until SMTP is set, and there are still no owner accounts - `ADMIN_TOKEN` is the only key)

## Latest state (2026-12-10, AG-0102) - the portal answers, and the answer was the only thing it made

Three things came out of finishing the first owner account, and only the first was the plan.

- **The sign-in portal wrote nothing.** `POST /api/access/admin` and `/shop` answered 200 with the
  "preview: check the log" sentence, `POST /api/access/verify` answered 200 and set a cookie, and none of
  it survived the request: `access_links` was still empty on the host and `admin_users.last_seen_at` was
  still null. `db.get_session` closes the session without committing, and `access_api` never committed -
  every other router does. Three commits and one test later, a link outlives the request that minted it,
  which is the whole premise of an emailed link.
- **The band on the landing page points at that portal.** `feature/home-signin-links` (PR **#22**) adds
  "Shops and desk staff" under Locations with two pills, a footer nav item on every page, and
  `?mode=shop|desk` so `/access` opens on the side the visitor already chose. The desk tab says plainly
  when a deployment has no desk account instead of offering a door that cannot open.
- **The first owner exists on the host.** Sam (`atireok@gmail.com`, role `owner`) created directly in
  Supabase, verified against `/api/admin/me` on the live host. That closes the bootstrap window: the
  shared `ADMIN_TOKEN` no longer signs anyone in there unless `ADMIN_ALLOW_SHARED_TOKEN` is set.

**Measured.** Local PostgreSQL 18.7 at `0018` with `python -m seed`: `test_access_portal.py` 12 passed;
full backend 534 passed / 42 failed, and the same 42 fail on the unmodified tree in this environment
(local-data assumptions in older suites), so the change adds one pass and no failures. Frontend 299 passed
across 29 suites; `craco build` compiles. Hosted project read directly: 1 admin account, 0 access links,
6 tables with RLS still off (`access_links`, `admin_sessions`, `email_settings`, `email_messages`,
`shop_nudges`, `alembic_version`) because `0012` predates them.

**Still blocking a real sign-in.** `can_email: false` with transport `console`, so a link lands in the
server log rather than an inbox, and all four shops have a null email so `/api/access/shop` has nowhere to
send. Set SMTP in `/admin/settings` and give one shop an address, then walk
`/access?mode=shop` -> link -> signed in.

## Latest state (2026-12-09, AG-0090) - the relay has one test, and the mailbox has a screen

Two things were true before this slice and are not now.

- **The relay was tested in parts, never in one piece.** Every hop had a suite of its own, so "the wiring
  is sound" was an inference. `backend/tests/test_relay_end_to_end.py` now walks a request from the public
  route through the desk, the ask, the shop's own reply token, the automatic quote, the driver's
  acceptance, the booking taken from the shop's window, the visit recorded as `came`, and reads the
  install and the referral fee back off the shop's receipt. Three scenarios, no stubs in the middle.
- **The mailbox could only be changed by editing a host variable.** `email_settings` (migration `0018`,
  one row) plus `email_settings.py` resolve a saved value first and the environment second, and
  `notifications` reads through it for the transport, From, Reply-To, desk address and public app URL.
  `GET/PUT /api/admin/settings/email` and `POST /api/admin/settings/email/test` are owner-only, the
  password is write-only, and the test-send goes through `emails.send` as the `settings_test` kind so it
  is recorded beside the real messages. `/admin/settings` is the screen, owner-only, with each field
  showing where its value came from.

**Measured.** Backend `556 passed, 14 deselected` with the exact CI deselect list; frontend `288 passed
across 28 suites`; `yarn build` compiles. Hosted project read directly the same day: `0017`, 4 shops,
40 offers, 1 lead, 0 quotes, 0 emails, 0 admin accounts, 0 installs.

**The one live blocker this exposed.** All four hosted shops have no email address, so
`routing.send_alert` refuses every ask with a clear sentence and a phone-call alternative. The settings
screen counts the gap out loud ("0 of 4 shops have an address"); filling it in is a `PATCH
/api/admin/shops/{id}` edit, not a code change.

**Not done, on purpose.** `0018` is not on the host and the branch is not merged - merging applies the
migration through Railway's start command. `RELAY_WIRING_AUDIT.md` is the hop-by-hop record.

## Latest state (2026-12-09, AG-0089) - the warmest signal has a row, and "gone" has an answer

Two promises the build made in writing and did not keep, closed on `build/slice-a`.

- **The recheck row.** `quotes.request_recheck` stamps `lead.recheck_requested_at`, emails the desk, and
  until now the request lived nowhere an operator looks: the queue selected `status == "new"` with no
  shop assigned, and a recheck lead is already quoted. `relay._recheck()` now selects it while the
  request is unanswered (no newer confirmation, no newer sent quote, no acceptance), returns the set, the
  shop, the price and the minutes the driver has waited, and the queue puts it first - `counts["recheck"]`,
  a `recheck` list, `next_action` ahead of the chase list, and the desk headline above receipts.
- **The gone answer.** The shop was told "the driver gets the closest alternatives" and the driver was
  told "we'll send the closest alternatives", and no code produced any, while the chase list kept ringing
  a shop that had answered. `relay._gone()` now attaches up to three real alternatives from
  `routing.candidates` (exact matches first, the shop that said no excluded), `_awaiting_shop` skips those
  leads so nothing is chased twice, and both sentences were rewritten: the shop reads "We stop asking
  about this one. No reply needed." and the driver reads "we'll come back with the closest alternatives we
  can confirm". When nothing else in the city is priced, the row says that and the work is a call.
- **Screens.** `AdminDeskPage` gained "Asked for a fresh check" and "The shop said gone" sections, two
  count tiles, and one link per row that opens the lead to act; the gone row lists the alternatives with
  prices and the reason each is a near miss.

**Measured locally.** PostgreSQL 18.7 at `0017`, backend `539 passed, 14 deselected` with the exact CI
deselect list (17 new tests), frontend `282 passed across 27 suites`, `yarn build` compiles. No route was
added, so `tests/test_checkpoint2_no_writes.py` is untouched.

**Not done, on purpose.** Nothing is merged, so the host is unchanged; the driver's quote page still shows
no alternatives of its own - the promise is kept through one operator action on the desk, which is what
the copy now says.

## Latest state (2026-12-09, AG-0088) - the portal is live, and the build's last blocker is a mailbox

Merged and measured, not assumed. `ca1e8c9` deployed through Railway's own start command, so
`0017_access_links` applied itself and the seed re-ran without touching anything the migration owns.
`GET https://t4.up.railway.app/api/health` → `ok`, `database: connected`, `0017`, `staging`. `/access`
serves 200. `GET /api/access/state` → `{"can_email": false, "transport": "console", "accounts": 0,
"desk_open": false}`: the portal is honest about its own state on the live host, which is the property it
was built for.

What that means in practice: **the desk's way in exists but cannot deliver a message yet.** Setting
`SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` and `EMAIL_REPLY_TO` on Railway turns the same code
from honest refusal into working sign-in - there is no second build. Then the first owner account, because
`accounts: 0` keeps `ADMIN_TOKEN` as the only key to every admin screen.

Corrected in this slice: `POST /api/access/verify` with a token we never issued used to say "already been
used", which is false and sends a person looking for who used it. It now says "not valid" and keeps
"already been used" for a genuinely spent link. One test pins both.

## Latest state (2026-12-09, AG-0086) - the way in is an email, not a password

The desk had one key for everybody: `ADMIN_TOKEN`. That is enough to keep strangers out and useless for
anything else - it cannot say which person confirmed an ask, it has to be reissued when a phone is lost,
and a shop that loses its link has to telephone. `build/access-portal` adds the other door and leaves the
old one working.

- **Desk.** `POST /api/access/admin` with an address the account is on file with emails a one-use link
  that dies after 20 minutes. Opening it (`POST /api/access/verify`) spends the link and returns a
  12-hour session token, which `adminauth.authenticate` accepts on every `/api/admin` route beside the
  account's own token. Revoking an account ends every session for it. The account token is never in an
  email.
- **Shop.** `POST /api/access/shop` re-sends the link the shop already has. No new credential: the copy
  already taped to the counter keeps working.
- **Honesty.** The answer is byte-for-byte identical whether the address is an owner's, a shop's, or
  nobody's. The only variation is a fact about the deployment: with SMTP the page says a link is coming,
  on staging it says the mail goes to the log, and in production without SMTP it says nothing could be
  sent. `GET /api/access/state` reports the same in three fields.
- **Shape.** Migration `0017` (`access_links`, `admin_sessions`), `backend/access.py` (the rules),
  `backend/access_api.py` (four routes), two email kinds, `frontend/src/pages/AccessPage.jsx` at
  `/access`, `lib/accessApi.js`, and a "Email me a sign-in link instead" link under `AdminGate`'s token
  form.

**Measured locally.** PostgreSQL 18.7 with migration `0017` applied; backend `521 passed, 14 deselected`
with the exact CI deselect list; `tests/test_access_portal.py` 10 tests; `tests/test_checkpoint2_no_writes.py`
6 passed with the three new public writes added to both allow-lists deliberately. Frontend `279 passed
across 27 suites`; `yarn build` compiles.

**Not done, on purpose.** Nothing was merged, so the hosted database remains at `0016` and the Railway
host does not have the portal. The portal cannot actually email until SMTP exists; that is the same
blocker as every other email in the build, and the page states it instead of hiding it.

## Latest state (2026-12-09, AG-0085) - the relay, the desk and earned automation are on one map

`RELAY_AUTOMATION_PLAN.md` is the document that was missing: the four existing plans each own a piece, and
none of them said how an operator's manual step becomes a rule, or what evidence permits it. It records
the three loops and the one number each must move, the full signal inventory with its consumers, the
consolidated gap list (G1-G19, P0/P1/P2), a four-rung ladder (manual, drafted, auto-ask, auto-relay) whose
gates are counted from `lead_events` and `shop_offers` rather than felt, demotion rules including the
shop's own off switch, and a six-slice sequence. Nothing in it is built and no code changed.

Two discrepancies were found while auditing and are written into it as G2 and G3: `recheck_requested_at`
is never read by `desk.py` or `relay.py`, so the "warmest thing in the funnel" has no row on Today even
though `OPERATOR_DESK.md` says it is sorted first; and the shop's "gone" choice tells the shop the driver
"gets the closest alternatives" when no route, page or email produces them.

**Decisions still needed from Sam, unchanged by this slice:** SMTP credentials and `EMAIL_REPLY_TO`,
the first owner account, the gate numbers in §5.2, whether rung 3 should ever auto-quote without a
person, and the provincial tax table.

## Latest state (2026-12-09, AG-0084) - the reconciliation is merged, deployed and verified

PR #15 merged as `1fa4ad7` on Sam's explicit authorisation, after being told that a merge to `main` deploys
the Railway staging host and re-runs the seed against the shared Supabase database. Measured after the
deploy: `/api/health` returns `ok`, database connected, `migration_revision: "0016"`, `environment:
"staging"`; `/api/public/locations` returns Hamilton and Toronto `live` and Ottawa `onboarding`; the
database holds 45 cities (2 `live`, 1 `onboarding`, 42 `planned`) with per-group counts identical to
`seed_data.py`. The seed re-run rewrote `sort_order` and nothing else. CI is green on `1fa4ad7` (backend,
frontend, log). AG-0082 and AG-0083 were stamped five hours ahead UTC; AG-0084 corrects the clock without
editing them. **The build itself has not moved: still no real shop, no SMTP, no `EMAIL_REPLY_TO`, and zero
admin accounts in the hosted database.**

## Latest state (2026-12-09, AG-0082) - the documents agree with the database again

Read-only measurement of the Supabase project and the live host produced five disagreements with the
repository's own documents, and all five were resolved in the direction the product needs, not by
softening the text:

- **Directory.** The hosted database held 45 cities; `seed_data.py` defined 28. The 17 extra markets
  (Cornwall, Halton Hills, Brantford, Caledon, Newmarket, Sarnia, St. Thomas, Woodstock, Chatham, Simcoe,
  Orillia, Lindsay, Belleville, Ajax, Thunder Bay, North Bay, Sault Ste. Marie) arrived with the Overture
  shop import of 2026-11-18, which placed 1,500 prospects in 44 of the 45 cities. They are now in the
  seed, all `planned` and unlisted, so a fresh environment reproduces production and every prospect has a
  city a deploy would create. The driver-facing launch set is unchanged: Hamilton and Toronto `live`,
  Ottawa `onboarding`, 42 `planned`, none indexable. Six assertions that pin directory counts were moved
  with it (45 cities, 46 after adding one, 44 planned, the corridor's seven).
- **Planning numbers.** 348 is the brief's planning total and stays 348; `prospects` holds 1,500 rows from
  the import. The documents now say both, and say they are not supposed to agree.
- **Checkpoint status.** `README.md` and `ROADMAP.md` section 4 still said Checkpoints 8 to 14 were "not
  started" while the code, the log and `CHECKPOINTS.md` carried 8 (built), 9 (built and merged) and 10 and
  11 (partly built). The tables now match the code. No approval was invented: 9, 10 and 11 remain
  unapproved and are marked as such.
- **Migration state.** `ROADMAP.md` section 12 and several older notes said `0012`; the host and the
  database both measure `0016`. Corrected, with the measurement date.
- **Deployment.** "Not deployed" and "the host returns a 404" were wrong. `main` deploys itself to
  `https://t4.up.railway.app` as staging, reading the Supabase project, at `0016`; production traffic is
  still not approved, indexing is off and every offer is demo.

One finding is a decision, not a document error: **the hosted database has zero admin accounts**, so the
bootstrap `ADMIN_TOKEN` is the only key to `/api/admin/*`. The desk needs one named owner created with the
documented command before anyone can work it as themselves.

 - the plan's last three slices built and merged as PR #14, `main` at `fc965d5`: the nudge scheduler with
`shop_nudges` and migration `0016`, the operator's half of the shop list, and the driver's pair-to-set line.
Two of five proposed nudge triggers were deliberately not built because they are no longer in sync with what
the product already emails. Backend 511 passed / 14 by-design, frontend 274 across 26 suites, build compiles.
See `AGENT_LOG.md` AG-0078 to AG-0081)

## Latest state (2026-12-09, AG-0078 and AG-0079) - the plan's unbuilt tail is built and merged

Sam asked for the logs to be read for unbuilt work and for it to be completed and merged only where it is
still in line with what the product is. Three slices passed that test, were built on `build/shop-nudges`, and merged as PR #14 - `main` is `fc965d5`, all three CI jobs green on the PR before the merge:

- **The nudge scheduler.** `backend/nudges.py` with `shop_nudges` (migration `0016`), three triggers
  (`first_price_missing`, `request_waiting`, `dormant`), one nudge per shop per 24 hours, opt-in checked at
  send time, every decision written down with its outcome. `GET /api/admin/nudges/due`,
  `POST /api/admin/nudges/run`, `GET /api/admin/nudges/recent`,
  `POST /api/admin/shops/{id}/nudge-stop`, and `.github/workflows/shop-nudges.yml` daily at 13:00 UTC, dry
  unless sent deliberately. 20 tests.
- **The operator's half.** `_shop_row` now carries `went_live_at`, `self_published_7d` and a `demand` block
  counted from `leads.tire_size_normalized`; `AdminShopsPage` shows it as one line, only when it exists.
- **The driver's pair line.** `fourForLine` matches a pair against a set of four at the same shop, brand,
  condition and size, and the pair card says what four costs and what two pairs would - only when the same
  tires exist both ways and only inside the driver's budget.

Two proposed triggers were not built: `onboarded` duplicates `emails.shop_welcome`, and `weekly_confirm`
belongs inside the weekly receipt rather than beside it. `shop_nudges` carries `held` as sent for the quiet
rule, because a deployment without SMTP holds everything. **`0016` reached the hosted database through the deploy, not by hand.**
`backend/railway.json` runs `alembic upgrade head && python seed.py` at start, so merging PR #14 applied it;
`GET /api/health` now reports `migration_revision: "0016"` and the nudge routes answer `401`. No deployment or
migration was run by hand. The lesson for the next slice: a merge to `main` is a migration.

## Latest state (2026-12-09, AG-0077) - `main` carries the whole shop loop

Three slices merged in stack order on Sam's instruction: #11 (`1e5ea79`, the first ten minutes - migration
`0014`, four beats, the first price publishing itself), #12 (`b710a94`, the email wire - `emails.py`, one
record per message in `email_messages`, migration `0015`, the desk digest, the went-live email) and #13
(`b03a08e`, after the call - the shop checks the details the desk wrote down, and the link is emailed while
it is still on the phone). `main` is `b03a08e`; `SHOP_AFTER_THE_CALL.md` describes the flow from the dial to
a shop that has gone quiet, and names the two emails still missing.

Measured on merged `main`, not assumed: backend 491 passed / 14 by-design failures, frontend 269 of 269
across 26 suites, production build compiles. `GET https://t4.up.railway.app/api/health` returns `ok`, the
database connected and `migration_revision: "0015"`; the two new admin routes answer `401` rather than
`404`, so the host carries the merged code. **Railway builds `main`; no deployment was triggered by hand,
and no migration was run by this session - the hosted database reporting `0015` supersedes the older
`0010`/`0013` notes in this file.** That someone applied `0014` and `0015` to the host is worth confirming.
Sending still needs SMTP (D2) and an `EMAIL_REPLY_TO` mailbox; until then production-shaped deployments
record messages as `held` in full rather than dropping them.

## Current baseline
- Repository remote: https://github.com/sbnem68/tires
- Current branch (2026-12-10, AG-0125): **`review/ag-0116` at `1f4b46b`**, level with `origin` and clean. It
  carries AG-0116 to AG-0125 - the four-slot shop page, the driver side (AG-0122), the nine AG-0121 shop-page
  defects fixed worst-first (AG-0124) and the CI correction that declared the new restore route (AG-0125).
  `main` is still **`8674e30`** and the host serves it, so none of this is deployed. Draft PR **#30** is this
  branch and must not be merged until the remaining items under "Open items on the review branch" are cleared.
- Current branch (previous, 2026-12-10, AG-0113): `main` at `d30216d` (#27 merged) - #24 (RLS `0019` plus the guard test) and #26
  (the provider picker, `email` on `/api/health`, `docs/EMAIL_SETUP.md`) are merged and deployed. Two PRs are
  open and stacked: **#27** `fix/host-is-not-delivery` (one line - `can_deliver()` required a password, so
  the probe stops claiming delivery the page denies) and `feature/shop-hub` on top of it, which is this
  slice and carries AG-0111, AG-0112 and AG-0113 (the second commit is the browser-found corrections and
  the third is the walkthrough shop, each kept as its own entry because the log is append only). The stack
  existed only because log ids must stay sequential: #27 wrote AG-0110, so those entries are AG-0111 onward
- Test state (2026-12-10, AG-0125, measured on CI run `48674354024`): backend **592 passed / 14 by-design
  deselected**, frontend **348 passed across 32 suites**, log check OK. The frontend number was reproduced
  locally the same session with `CI=true npx craco test --watchAll=false`. The six backend tests added in
  AG-0124 pass there against PostgreSQL - they could not run in the build sandbox, which has no database.
- Test state (previous, AG-0113): backend **573 passed / 14 by-design failed** (the documented 9 in
  `test_checkpoint0`, 4 in `test_checkpoint1` and the staging architecture test, because the local seed is
  the three-city preview plus demo offers), frontend **306 passed across 29 suites**, `CI=true yarn build`
  compiles. Delete any local `walk-%`, `qa-%` or `test-shop-hamilton` row before the backend run or the non-demo shop
  test fails with the rest. Reseed with `python seed.py --review-cities-only --with-demo-offers` if the local database has been
  emptied The frontend
  commands that work are in `frontend/UI_SYSTEM.md`: `CI=true npx craco test --watchAll=false` and
  `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`
- Deploy state now: the host serves `main.71a56baf.js`, `GET /api/health` reports `0018` with the database
  connected, and the deployed code carries the 20% / $25 / $300 self-publish band (AG-0096, AG-0097)
- Still the one live blocker: **no shop on the host has an email address**, so `routing.send_alert`
  refuses every ask, and the desk key is not in this session, so the hosted shop loop cannot be walked
- Current branch (previous): `main` at `1fa4ad7` (the PR #15 merge, carrying AG-0082 and AG-0083), level with
  `origin/main` and clean, carrying AG-0073 to AG-0084. The `reconcile/state-20261209` branch is deleted; PR
  #4 remains the only open one, still a draft and still superseded. The only open PR is #4, which AG-0081 assessed as superseded (108 commits behind, four conflicts, an older public offers route shape) and did not merge. The four build branches remain on the remote for history, and no work is stacked on an unmerged base.
- Current main HEAD (previous, superseded by the line above): `028e53b` (AG-0081) on `62a2d92` (the AG-0080 correction commit), on `fc965d5` (the PR #14 merge), on `8927dd0` (AG-0077 docs) and `b03a08e` (the PR #13 merge). Before it `b710a94` (PR #12) and `1e5ea79` (PR #11), all three landed 2026-12-09; before them `af256b4` was the PR #10 merge. Before it: the AG-0063 commit (on top of AG-0062's `03185c4`, AG-0061's `8f90507` and
  AG-0060's documentation verification on top of AG-0059's `29a6d8f`;
  before it AG-0057's listing clarity, AG-0056's RLS migration `0012`, AG-0055's sign-in hardening,
  AG-0054's one sign-in for the six admin screens, AG-0049's documentation sync, AG-0048's named admin
  accounts, AG-0047's shop onboarding route, AG-0046's came / did not come, AG-0045's promise line and
  AG-0044's notice line; earlier, AG-0037's shop one-tap reply, AG-0036's log correction, AG-0035's
  operator Today screen, AG-0034's weekly receipt run, AG-0033's shop receipt and driver freshness line,
  AG-0032's handoff and `848fc12`, the four-price listing and the operator queue, and AG-0019's picture
  strip. Earlier still: `56a3f67` (the photograph backend), `2df3721` (the staging scenario city and two
  quote-page corrections, plus a recorded walkthrough of the driver journey), `2fee545` (the driver
  notification), `f4e616f` (the driver's quote page), `8eda7a8` (quote and booking), `f9d1d0c` (the
  workspace-snapshot rule in `AGENTS.md`), `88e0093` (Checkpoint 8, operator screen), `d05c884`
  (availability conversation), `1a24584` (product model), `ba44dc5` (prospect status + sign shop),
  `960fdc2` (admin shop-onboarding page), `1fa8217` (prospect intake), `6c3d98e` and `118a585`
  (Checkpoint 7 close-out), `e5b1b64` (log rules). Recovery merge: `db315c0` (PR #7, squash).
- Latest verified checkpoint: Checkpoints 0, 1, 3, 4, 5 and 6 approved by Sam on 2026-12-08 ("i approve all logical changes"). Checkpoint 2 remains approved for development only. Checkpoint 7 is approved 2026-12-08, conditional on the flow staying logical and high-converting for the driver and on keeping shop onboarding in view ("approved as long as it is logical and high converting to the user(driver)... onboarding of the shops is where the revenue and reason for the flow comes"). No tags were created.
- Latest recovery action: PR #7 merged. History-only merge commit `065ed1a` (`-s ours`) accepted by Sam. Backup branch `backup/main-before-rebaseline-20261208` (`d49df04`) and recovery branch `recovery/rebaseline-main-from-checkpoint-2` (`065ed1a`) both kept.
- Latest push (2026-12-09): `main` at https://github.com/sbnem68/tires, `68073a6` (AG-0068 - the interface
  pass, merged from `polish/ui-30` as PR #8), verified 0 ahead / 0 behind `origin/main`. **This push is
  deployed**: both Railway services rebuilt, the host is serving bundle `main.fa8982fa.js`, and the wizard
  was walked on the live host afterwards. Every slice from AG-0054 to AG-0066 was pushed with its own `AGENT_LOG.md` entry and its own commit, and the `Tests` workflow from AG-0063 is green on each of the last three pushes (backend, frontend and log jobs).
- Latest slice (2026-12-09, AG-0068): the public interfaces, rebuilt as one system. `index.css` now carries
  the tokens and primitives (ink/slate/hairline surfaces, one CTA, one price style with tabular figures, a
  skeleton, reduced motion); home states the promise beside a receipt of what the all-in price includes;
  the wizard became a 12-column workspace with a summary rail that keeps every answered question visible
  and editable; the offer deck became one offer per row with the all-in price opposite the title, per-tire
  maths in a disclosure, and one desk note under the deck instead of five; the request step leads with the
  contact method and shows a receipt naming the frozen offer. 243 of 243 frontend tests pass, the build
  compiles, and the deploy was verified against the live bundle. The interface rules a next agent must
  follow are written down in `frontend/UI_SYSTEM.md` - read it before designing anything new
- Latest slice (2026-12-09, AG-0072): documentation only. `ONBOARDING_SHOPS.md` plans the shop's first ten
  minutes as a sale: two questions about their own numbers, then the live desk card rendered from their own
  first price, then the weekly ritual and the reminder switch, then a real request preview and their own
  arithmetic. Built on Ziglar (ask, serve, smallest yes) and Hormozi's value equation, with the honest risk
  reversal already in the code - $45 a set / $22.50 a pair, owed only when a driver installs
  (`visits.record(came=True)`). Explicit rails against looking like a job board, and against invented
  numbers, fake scarcity or testimonials. Build items: `Shop.onboarding_step`, `avg_set_cents`,
  `wanted_sets_week`, and a preview mode that reuses `offers.serialize_public_offer` so the card cannot drift
  from the real one. The deck offer page is settled as the wizard's offer deck (no separate route), used on
  three surfaces. Log checker: 72 entries
- Latest slice (2026-12-09, AG-0069 to AG-0071): documentation only, nothing deployed and no product code
  touched. `PROPOSAL_SHOP_NUDGES.md` plans the shop nudge scheduler: an on/off reminder switch
  (`shops.nudge_opt_in`, default on), one deep link per email to `#shop-needing` plus a one-tap
  "confirm all four", and the two gates that currently stop a shop's update reaching a driver (a changed
  price goes to draft, and an `onboarding` shop cannot show prices at all). Section 10 takes the seven
  decisions, including a +/-30% self-publish band, automatic activation on the first live price, cutting
  the Wednesday reminder for a `request_waiting` trigger, and adding `EMAIL_REPLY_TO` because `EMAIL_FROM`
  is `no-reply@tires4today.ca` while the receipt asks shops to reply. Blocked on SMTP (D2). The deck-offer
  page item is recorded as outstanding, not shipped. Log checker: 71 entries
- Latest slices (2026-12-09, AG-0064 to AG-0066): A9 answered by Sam and then measured - the live host reads
  Supabase, and that project is at `0012` with RLS on for 17 of 18 tables, zero policies, and the anon key
  refused with `42501` on `leads`, `shops`, `quotes`, `installs` and `admin_users`. Then
  `.github/workflows/uptime.yml` probes the host every fifteen minutes (health with its migration revision,
  the frontend root, public config and locations), retrying three times fifteen seconds apart so the 502 a
  redeploy produces does not read as an outage - its first live run caught exactly that. Before them,
  AG-0063: measurement and guardrails. `backend/metrics.py` plus
  `GET /api/admin/metrics` count a cohort of requests through eight stages (requests, asked, responded,
  confirmed, quoted, accepted, booked, came), each rate against the stage immediately before it, `null`
  where a denominator is empty, demo rows excluded by default, and rows that skip a step reported in
  `quality` rather than smoothed. The desk shows it on Today (`ConversionPanel`), not as a seventh nav
  item. Both public POSTs now share a separate 20-per-10-minutes throttle per connection, per form, so a
  script cannot fill the desk and one form cannot block the other. `.github/workflows/tests.yml` runs the
  backend suite against a Postgres service, the frontend suite, the build and the log gate; the 14
  by-design failures are named and deselected, so a new failure is always red. `requirements.txt` lost the
  unused Google/Gemini stack, which was unresolvable (`ResolutionImpossible`: `google-api-core 2.33` wants
  `grpcio-status >= 1.75`, the pin was `1.71.2`) and made the documented install step fail for everyone.
  Measured: backend 436 passed / 14 by-design failures (436 passed with those 14 deselected), frontend 243
  of 243 across 23 suites, build compiles
- Earlier slice (2026-12-09, AG-0060): verification, not new product. Both suites were re-run from an empty
  database (`alembic upgrade head`, three-city seed with demo offers): backend 422 passed / 14 by-design
  failures, frontend 239 of 239 across 22 suites, production build compiles - the same numbers AG-0057
  recorded, reproduced rather than inherited. A live server confirmed the sign-in contract from AG-0054 and
  AG-0055: scheduler 200 on `/api/admin/receipts/due` and 403 on `/api/admin/desk`, owner `/api/admin/me`
  returns a name and `can_manage_accounts`, no token 401, last-owner self-demotion 409, `role: wizard` 400,
  and nine wrong tokens give eight 401s then 429 with `Retry-After`. 17 of the 18 tables in `public` have RLS
  on with `alembic_version` off, as AG-0056 wrote it. This file and the log's Status Snapshot were both
  describing AG-0047 / AG-0049 while `main` was `29a6d8f`; both now describe the real state, and AG-0022's
  missing `Files changed` line was restored so the log gate passes again. No code, migration or deploy
- Previous slice (2026-12-09, AG-0057): two tires or four, said once. The count is the fact and the shop's
  word for it only sits beside it: a 2 / 4 tire chip on every offer card, "all-in for 4 tires" on the price
  line, the count in the heading, in the request summary, on the receipt, in the driver's confirmation and
  in both lines of the shop's message; the per-tire figure moved into a disclosure that calls itself a
  guide for comparing. Migration `0012` (AG-0056) turns RLS on for the 17 application tables with no
  policies, default deny, proved locally including the downgrade; Supabase is still at `0010`. No deploy
- Previous slice (2026-12-09, AG-0054 / AG-0055): one sign-in for the six admin screens, verified against
  `GET /api/admin/me` before a screen renders, held in `sessionStorage` only, with a Sign out, an email that
  must match the token's own, Accounts owner-only in nav and API, failed sign-ins counted per caller (8 in
  five minutes -> 429 with `Retry-After`), a role change that does not reissue the token, and a `scheduler`
  account creatable from the Accounts screen
- Earlier slice (2026-12-09, AG-0047): the shop onboarding route. Signing a prospect now sets
  `install_capacity_per_day` (default 4) - the gate the public results apply, which `convert` used to
  leave NULL, making a signed shop with published prices invisible to every driver. `PATCH
  /api/admin/shops/{id}` sets capacity, status and the receipt email; `GET /api/admin/shops` returns each
  shop's `intake_url`, `showing` and `not_showing_reason`. New `/admin/shops` page (fifth nav item) hands
  out and rotates each shop's link, shows "0 of 2 published prices showing to drivers" beside the reason,
  and is reachable from a signed row on `/admin/prospects`. `offers.shop_visibility_reason` is the one
  sentence for the two shop-level gates. No migration. 8 backend tests, 4 frontend tests. Nothing
  deployed.
- Previous slice (2026-12-09, AG-0046): came, or did not come. A booked lead now ends in one of two
  recorded outcomes instead of looking identical either way. On an open lead, `backend/visits.py` backs
  `GET`/`POST /api/admin/leads/{id}/visit`: `came: true` creates the `installs` row at the shop's own fee
  for the package and completes the lead; `came: false` closes the lead as lost with a reason and writes
  `driver_no_show`. It refuses before a booking and refuses a second recording. The shop's receipt gains
  a `visits` block - recorded / came / did_not_come / show_rate_pct, null rather than 0% when nothing
  has been recorded - and says "1 booked driver did not come" in the summary and "Of 2 booked drivers we
  checked up on, 1 came and 1 did not (50% came)" in the email. The operator screen (`LeadQuotePanel`)
  shows "After the visit" with two buttons and an optional note. No migration. 10 backend tests, 2
  frontend tests. Nothing deployed.
- Previous slice (2026-12-09, AG-0045): who answers, and how fast. Under "Ask about this offer" and again
  above the email field, the site now says "Sam answers these personally, usually within the hour,
  9am-6pm." - one sentence from `lib/desk.js`, with the name coming from `REACT_APP_DESK_NAME` /
  `OPERATOR_NAME` and the backend confirmation carrying the same line. No new step, no new required
  field, no chat surface, nothing about stock. 2 backend tests, 3 frontend tests. Nothing deployed.
- Previous slice (2026-12-09, AG-0044): how much notice a shop needs, said out loud and enforced nowhere.
  The driver's intake confirmation and the quote page both print "Most shops need about a day's notice,
  so the earliest this can usually be fitted is Thursday, December 10." Both read it from
  `routing.notice_line()`, so the two screens cannot drift, and the weekday roll means a Friday request
  reads Monday rather than a Saturday night. One constant, no column, no field on the shop's intake
  link, no rule that refuses anything: a test confirms a shop can still name a time two hours out and be
  recorded. 6 backend tests, 2 frontend tests. Nothing deployed. Suite rebuilt from an empty database
  this session (`alembic upgrade head`, `seed.py --review-cities-only --with-demo-offers`), which
  reproduces the documented 357/14 baseline at the parent commit, then 363 pass / 14 by design
- Previous slice (2026-12-09, AG-0043): the yes can carry a time. When a shop taps "Yes, still
  available" the reply page offers four optional chips - today morning, today afternoon, tomorrow
  morning, tomorrow afternoon - and the one it taps resolves to a real date at that moment, so the
  driver reads "Thu 10 Dec, morning" instead of a word that goes stale. Windows already past are not
  offered; a clock is never a required field; a time on "gone" is refused. The driver's quote and its
  email show the window, because `appointment_at` was already plumbed through. No migration. 4 backend
  tests, 3 frontend tests. Nothing deployed.
- Previous slice (2026-12-09, AG-0042): "all-in" means the same thing on both screens. The ask email and
  the one-tap reply page now say what the listed price covers, in words taken from the shop's own
  inclusion flags ("The price covers the tires, mounting, balancing, taking the old tires away and
  taxes - nothing added at the counter"), and name anything missing rather than glossing it. No new
  field, no schema change, and no exclusions editor by decision: `ck_shop_offers_all_in` already makes
  an exclusion impossible on an active listing. 2 backend tests, 1 frontend test. Nothing deployed.
- Previous slice (2026-12-09, AG-0041): the shop sees the car. The ask email and the one-tap reply page
  now carry the vehicle as the driver gave it (`2018 Honda Civic LX`), and a hand-typed tire size is
  marked "(the driver typed this in - worth a glance)". A lead with no vehicle says "not given" in the
  email and renders no row at all. No migration, no new field on the shop's form, no driver identity
  exposed; 2 backend tests and 2 frontend tests added. Nothing deployed.
- Previous slice (2026-12-09, AG-0039): the driver can ask for a fresh check. A quote more than 24
  hours old now offers one tap - "Is this still the price?" with its age in hours - which stamps
  `leads.recheck_requested_at`, writes one `recheck_requested` event and emails the desk the set, the
  price, the shop and the dashboard link. A second tap returns the same state; a price checked this
  morning, an accepted quote and the 6-hour cooldown all show why instead of a button. Migration `0009`
  (local only); 7 backend tests, 3 frontend tests. Nothing deployed; Supabase still at `0004`.
- Previous slice (2026-12-09, AG-0038): the yes becomes a quote in the same minute. A recorded
  confirmation now draws the quote from itself and emails it, from both the desk route and the shop's
  one-tap reply, so no operator sits between a warm answer and the driver's inbox. The quote and its
  email itemise what "all in" covers from the shop's own flags and print who checked the price and
  when, which is the claim a listing site cannot make. Idempotent against a double tap; a lead with no
  email gets a draft plus a visible skip instead of a "sent" quote nobody received. 10 new backend
  tests, 3 new frontend tests. Nothing deployed; Supabase still at `0004`.
- Previous slice (2026-12-09, AG-0037): the shop's answer in one tap. The ask email now ends with three
  links - Yes, Change, Gone - each a token-gated page at `/r/{token}` that shows the set, the price and
  the timing and nothing about the driver. Opening the link answers nothing (mail scanners open links
  before the shop does); the tap on the page records it, through the same `routing.record_answer` the
  operator uses, with the event actor `shop`. A confirmation needs a real price - the listed one when
  there is an offer, typed in when the offer has gone - and a different set needs a sentence. Repeating
  an answer writes nothing; changing one is refused. Migration `0008` adds the token; 13 backend tests,
  10 frontend tests. Nothing deployed; Supabase still at `0004`.
- Latest build action (2026-12-09): the staging scenario city. `backend/scenario_open_city.py` opens one
  city as live-but-not-indexable with two `is_demo` shops carrying eight offers at two sizes, records who
  approved it, refuses to run in production, and is idempotent; 12 tests. The results screen no longer
  says how many shops are behind the offers - Sam's correction is that the driver picks an offer, not a
  shop - and each card now reads "<shop> gave us this price". Two corrections came out of walking the
  journey: the shop's number is formatted, and the quote row says "Time the shop offered" rather than
  "Appointment you asked for". The walkthrough itself ran in the sandbox browser end to end against a
  local `hamilton` database: hero, size, preferences, four offers from two shops, ask, contact, request
  sent, then assign, phone ask, confirmation, 72-hour quote, and the quote accepted at `/q/{token}`.
  Before it, the driver notification - `POST /api/admin/quotes/{quote_id}/send`
  emails the quote link to the address the lead already gave, in the city's own timezone, built from
  the shop's confirmation; the link is a credential, so it is shown to the operator and never logged or
  recorded; a failed delivery is reported with the link still on screen. 11 backend tests, 3 frontend
  tests. Email only - SMTP is unset here, so the console transport logs and nothing reaches a real
  driver. Before it, the fifth slice - the driver's own quote at `/q/{token}`:
  a read-only public view whose payload is an allow-list (no contact detail, no pipeline field), and the
  driver acceptance, the one approved public write, `POST /api/public/quotes/{token}/accept`. It is
  idempotent, refuses an expired or superseded quote, records the event as the driver's, and books
  nothing. 9 backend tests and 7 frontend tests. Before it, the fourth slice - `backend/quotes.py` with the quote
  drawn from a recorded confirmation, its 72-hour expiry, the acceptance, and a booking refused without
  an accepted, unexpired quote; four admin routes; 22 backend tests; `LeadQuotePanel` under the
  availability panel with 10 tests. Lead status now runs `new` -> `matched` -> `quoted` -> `booked`.
  Before that, on 2026-12-08, Checkpoint 8 in three slices on `main` - prospect intake from Sam's
  348-shop list with the onboarding order, call recording and prospect-to-shop conversion (`1fa8217`,
  `960fdc2`, `ba44dc5`); the availability conversation in `backend/routing.py` with a signed shop able
  to hold agreed offers before launch (`d05c884`); and the operator panel on `/admin/leads` (`88e0093`).
  Earlier the same day: the product model recorded as binding and the driver copy moved from
  "confirmed offers" to "available offers" (`1a24584`).
- Latest test status (local, 2026-12-09 after AG-0048): frontend 219 of 219 across 19 suites; backend
  396 pass and 14 by-design failures on the three-city seed plus demo offers (9 full-28-city directory
  tests in `test_checkpoint0` including the staging architecture-endpoint test, and 5 in
  `test_checkpoint1` including `test_no_public_write_endpoints_exist`). The earlier note of "4 in
  `test_checkpoint1`" was an undercount; 5 is the true number on this seed, verified by stashing the
  work and re-running. Production build compiles. Never "fix" a by-design failure by changing the test
  or the seed - but a test whose assertion no longer matches the product does get corrected, and two
  `test_scenario_open_city` tests were, because they assert "two shops, two brands each" while the
  south demo shop has listed a used set since AG-0026. `scripts/agent_log_check.py` reports one
  pre-existing problem, AG-0022 missing its `Files changed` field; it is left uncorrected because the
  log is append-only.
- Latest migration head: `0015_email_messages` locally (AG-0075; one row per message, partial
  unique dedupe index, working downgrade). Before it `0014_shop_first_ten_minutes` (AG-0074; adds the three shop
  columns the first ten minutes remember, with a working downgrade). Before it `0013_shop_goes_live`,
  and before that `0012_rls_public_tables` locally - row level security on the 17 application
  tables in `public`, no policies, so the anon key sees nothing; `alembic_version` is left out on
  purpose. Proved locally (owner sees three cities where a granted stranger sees none; downgrade turns
  all 17 off again). Applying it to a hosted database is a command with that database's credentials.
  Before it, `0011_scheduler_role` locally (widens the `admin_users` role check so a
  `scheduler` account can exist; applied to the local test database only; never run against a hosted
  database). Before it, `0010_admin_users`. The hosted database is at `0015` as of
  2026-12-09 16:40 UTC, measured through `GET /api/health` (`migration_revision`), which supersedes the
  earlier `0010` reading in AG-0052 - `0005`-`0015` are applied there. Earlier notes in this file and the log that said `0004` were stale. The migration does not carry a token from the
  old world into the new one - the shared `ADMIN_TOKEN` keeps working until the first owner account
  exists, so the first owner is created with it and the env var can then be removed. Before it,
  `0009_lead_recheck_requested` and `0008_lead_ask_reply_token` locally (one nullable, unique column on `leads`;
  never run against a hosted database). Before it `0007_shop_receipt_sent_at` locally (single head, applied to the local test
  database; Supabase is still at `0004` and has not been migrated). AG-0034 adds one nullable timestamp
  so the weekly receipt run is idempotent without a job table. AG-0030 adds `shops.offer_slot_limit` (default 4, even and at least 2)
  so a shop's listing is a commercial term rather than a constant in code. AG-0029 makes a lead reachable by email alone, gives each
  shop a rotatable intake token, and stamps every offer with `confirmed_at`, `price_week_start` and
  `confirmed_via` so a price that nobody confirmed this week stops being shown. Before it, `0004_offer_photos` (single head, applied locally to the `tires` test database and
  to the walkthrough's `hamilton` database). Never run it against a hosted database.
- Seed mode in use: local `python seed.py --review-cities-only --with-demo-offers` (Ottawa, Toronto, Hamilton plus the `is_demo` partner ABC Auto and four offers).
- Known product gaps: the quote link is emailed only, so a driver who gave just a mobile number has it
  read out rather than texted - SMS needs a provider and its own approval; the install and commission
  part of the cycle (`installs`, referral fee) is still unbuilt and belongs to a later checkpoint; real shops hold
  no agreed offers locally, so the first real availability conversation needs one signed shop's prices
  imported; budget tiers start at "Under $400"; the city badge reads "Not open for requests yet" while
  demo prices are shown, because Ottawa is `onboarding` in the seed.
- Known blockers: no Railway access (credential request declined, dashboard logged out, preview domain returns Railway 404); **GitHub access is resolved** (GitHub CLI authenticated in the Perplexity cloud sandbox; `main` pushed 2026-12-08, see `AGENT_LOG.md` AG-0001) — pushes from a sandbox without `gh` still need Sam's token; Wheel-Size widget shows "Domain Not Authorized" and its selection events are undocumented, so widget selection is not captured; no real partner data; the admin page now has named accounts (AG-0048), but there is no rate limit or lockout on them, and no way to change a role without reissuing a token.
- Local staging scenario (local only): `backend/scenario_open_city.py --city hamilton --demo` opens a
  city on a throwaway database with two chooseable demo shops built from Sam's master list, eight offers
  across two sizes (each now carrying three drawn pictures), indexing off and an honest staging approval
  label. It refuses in production and was used to walk the whole driver journey in the sandbox browser,
  from the hero to an accepted quote and back through the operator's picture uploader.
- Offer photographs (AG-0018 and AG-0019, done): a shop sends 3 to 11 pictures of the set, the operator
  loads them on `/admin/offers`, and the driver sees them on every offer card and on `/q/{token}` with a
  full-screen view. The staging scenario draws three per demo offer so a walkthrough shows galleries.
  Nothing has been tested with a real photograph yet, which is the next honest check.
- The shop's receipt (AG-0033 and AG-0046, local only): `backend/receipt.py` counts what the listing
  produced from `lead_events` and `installs` - requests sent, answered, the answer rate, outcomes,
  quotes, booked, installs, referral owed and paid - and, since AG-0046, whether the drivers we booked
  actually came (`visits`: recorded, came, did_not_come, show_rate_pct, counted from `install_recorded`
  and `driver_no_show`). It says zero honestly, and it says "unknown" rather than 0% when nobody has
  recorded an outcome yet. `GET /api/admin/shops/{id}/receipt` reads
  it, `POST /api/admin/shops/{id}/receipt/send` emails it (the only new write route, named in the
  no-writes allow-list), a shop with no email gets a 409, and the shop's own page carries the same two
  numbers in `week`. No driver name, phone, email or "went elsewhere" is in it. `OPERATOR_DESK.md` has
  the section; 11 backend tests. The driver side of the same slice: `freshnessLine` puts "Confirmed by
  the shop today / yesterday / N days ago" on every card, above ask copy that says a person rings the
  set in and that details go to us, not the shop. 3 frontend tests.
- The operator's Today screen (AG-0035, local only): `/admin/desk` renders `GET /api/admin/desk` -
  calls to make now, requests one message away with their recommended shop and price, requests with no
  price behind them, shops whose prices are fading, and the receipts owed - with the day's headline
  naming whatever expires first. Only two actions: copy the exact ask (the words the shop would
  receive) and send the receipts that are owed. A lead is still changed only on `/admin/leads`.
  `AdminNav` links the four admin screens. 6 page tests, 7 backend tests.
- The Monday run (AG-0034, local only): `GET /api/admin/receipts/due` lists the shops owed a receipt
  with their two numbers and the sentence they would receive, plus every skip with its reason (no email,
  paused, demo, already sent); `POST /api/admin/receipts/run` is a dry run unless `?confirm=true`, and
  then sends each due shop once and stamps `shops.receipt_sent_at` only on success, so a failed send
  leaves the shop due. Demo shops and non-`active` shops are never emailed. 9 new backend tests; the
  runbook section is in `OPERATOR_DESK.md`. Since AG-0051 it also has a clock:
  `.github/workflows/monday-receipts.yml` calls the same two routes at 13:00 UTC on Mondays as a
  `scheduler` account (7 new backend tests), inert until `ADMIN_BASE_URL` and `SCHEDULER_TOKEN` are set
  and, in production, still dependent on SMTP being configured.
- Operator desk (AG-0030, local only): `OPERATOR_DESK.md` is the runbook. `GET /api/admin/relay/queue`
  returns the chase list, the waiting requests with their three best shops and a turn count, and the
  shops to nudge, in one read-only response; the shop's page shows how much of its listing is used and
  offers more slots instead of a dead add button. Nothing was deployed and the Supabase project was not
  migrated.
- Approved next action: the alternatives a "gone" answer deserves - two or three ranked sets within
  minutes instead of silence, with one tap to ask about the closest. The one-tap reply was built in AG-0037 and the auto-quote in AG-0038. The conversion
  item still unbuilt is the demand signal on the shop page
  ("11 drivers in Hamilton wanted 205/55R16 and you had no price"). Beyond those: either
  put one real phone photograph of a real set through the operator screen
  before trusting the strip with one, or the remaining detail of Checkpoint 9's quote card, at Sam's
  choice. The install/referral-fee part still needs Sam's approval to start; SMS needs a provider and its
  own approval. Separately, the live preview
  needs `DATABASE_URL` set in the Railway environment before any driver can get past the first screen,
  and the Supabase project is still at migration `0002` with no connection string in this sandbox.
- Prohibited next actions: deploying, running migrations against Railway, modifying Railway settings,
  touching `asb1.up.railway.app` (unrelated application), force-push, reset, rebase, tagging an approved
  checkpoint, and beginning Checkpoint 9's wider scope without Sam's approval of Checkpoint 8.

## Local environment
- Local repository location: `~/work/tires` in the sandbox that built AG-0001 to AG-0013. The sandbox
  that built AG-0014 and AG-0015 had no such directory and cloned fresh to `/tmp/tires` (remote
  `https://github.com/sbnem68/tires`). Check which one exists before cloning again. Earlier sessions
  used `/app`; that path is historical.
- Backend run command: `cd backend && DATABASE_URL="postgresql+psycopg://t4t:t4tlocal@127.0.0.1:5432/tires" APP_ENV=staging ADMIN_TOKEN=test-token python3 -m uvicorn server:app --host 127.0.0.1 --port 8001`. Use `python3`; there is no `/tmp/venv` here. A stale API process serves 404 for newly added routes, so restart it after pulling.
- Frontend run command: `cd frontend && PORT=3000 BROWSER=none yarn start` (proxies `/api` to 127.0.0.1:8001)
- Python in the AG-0014 and AG-0015 sandbox: 3.14 with `/tmp/venv`. `requirements.txt` does not resolve there (a
  `google-api-core` 2.33.0 / `grpcio-status` conflict), so the backend was installed by hand:
  `fastapi==0.110.1 uvicorn==0.25.0 sqlalchemy>=2.0.43 alembic==1.20.1 psycopg==3.3.9 pydantic==2.14.3
  pytest==9.2.0 python-dotenv python-multipart httpx email-validator requests`. SQLAlchemy 2.0.36 fails
  on 3.14; 2.1.x works. `ADMIN_TOKEN=test-token` must be in the environment: `AGENTS.md` documents it
  and the admin tests depend on it
- Seed in that sandbox: `APP_ENV=staging` is required or `--with-demo-offers` refuses to run
- Frontend in that sandbox: Node 20 with `yarn` 1.22.22 installed globally; `node_modules` was not
  committed, so every fresh clone needs `yarn install --frozen-lockfile`
- Test commands: `cd backend && DATABASE_URL=postgresql://t4t:t4tlocal@127.0.0.1:5432/tires APP_ENV=staging ADMIN_TOKEN=test-token /tmp/venv/bin/python -m pytest -n 0 -q`; `cd frontend && CI=true yarn test --watchAll=false`; browser: `tests/e2e/checkpoint2_browser.py`, `tests/e2e/checkpoint3_browser.py`, `tests/e2e/checkpoint4_browser.py` (set `T4T_BASE_URL`, `PLAYWRIGHT_CHROME_EXECUTABLE_PATH`)
- Production build command: `cd frontend && CI=true yarn build`
- Local Postgres status: system cluster 18/main on port 5432; role `t4t` (password `t4tlocal`); databases `tires` and `full28`. Background services may not survive a machine sleep; restart uvicorn and the dev server if a request fails.
- Seed status: `tires` has the three review cities plus the four demo offers; `full28` has the full 28-city seed without demo offers.

## Railway

Measured 2026-12-09 by AG-0062 with plain HTTP, because the notes in this section had drifted badly
(they said "no service" and a 404 on a different hostname).

- Live host: `https://t4.up.railway.app` (note: `t4`, not `t4t`, which is the hostname older notes name
  and which is not the service this repository deploys)
- `GET /api/health` -> 200 `{"status":"ok","database":"connected","migration_revision":"0019","environment":"staging",
  "email":{"transport":"console","delivers":false}}` as measured in AG-0115 on 2026-12-10, so the host is at the
  same migration head as `main` and the local test database. The `0012` this line carried was the AG-0062
  reading and had drifted
- `GET /` -> 200, the built frontend; `/api/public/config` -> `{"environment":"staging","preview_enabled":true,"site_indexing_enabled":false}`
- `GET /api/public/locations` -> three cities; `GET /api/public/offers?city=hamilton&need=buy_4_tires&size=205/55R16`
  -> five offers, every one `Demo Hamilton Tire North` / `South` (demo data, `is_demo = true`)
- `GET /api/admin/me` without a token -> 401, so the admin gate is live on the host too
- Which database backs it: **answered by Sam (2026-12-09) - the Supabase project**. Measured read-only in
  AG-0064: that database is at `0012`, RLS is on for 17 of 18 public tables (`alembic_version` off by
  design), there are zero policies so it is default deny, every table is owned by `postgres` (which
  bypasses RLS, which is why the app works), and the project's anon key is refused with `42501` on
  `leads`, `shops`, `quotes`, `installs` and `admin_users`. A9 is closed
- Railway project ownership, service name, backup retention and whether the deployment is the one Sam
  intends to keep: still unknown from this sandbox, and changing any Railway setting is prohibited
- Deployment authorisation: still not approved by Sam for production traffic. The staging host is
  reachable and is being treated here as staging, not as a launch

## Open items on the review branch (refreshed at AG-0125)

Nothing here is merged. This list replaces the one AG-0117 and AG-0118 wrote; do not redo what it marks done.

**Done since that list was written - do not rebuild it:**

- Price honesty, one subject: `previewOffer` carried only a real `confirmed_at` (AG-0119), then a date only for
  a `live`/`expiring` price with a per-state reason otherwise (AG-0124); the draft and paused photo lines
  (AG-0119); a taken-down price no longer offers "Still this price" or "Change price" and now has "Put it back"
  (AG-0119, AG-0124)
- The 390px browser walk of the four-slot shop page, which AG-0121 made: it found nine defects and they are all
  fixed in AG-0124
- The small items from AG-0118 except one: the stale empty-slot validation message (AG-0120 and AG-0124, which
  also moved it under its field), the 24px photo remove target (AG-0120, now a chip inside a 44px target in
  AG-0124), and "1 need a tap this week" (AG-0119)
- The `/hamilton` hero's "Booked only once the shop confirms" wording (AG-0120)

**Still open:**

- A fresh 390px walk of `/shop/<token>` against `test-shop-hamilton` since AG-0124 changed the page. The layout
  claims there are the tests' and the reasoning's, not a measurement. This is the next action
- The "well known brand" summary appearing before a brand is typed (AG-0118). Not verified since; check before
  rebuilding anything
- Not observed on any host: `/api/admin/nudges/due`, and mail cannot leave until an SMTP app password is set in
  `/admin/settings`
- For Sam: revoke the GitHub token pasted into the builder's chat and delete the SSH key generated there

## Handoff
- What the next agent must do first: read `AGENTS.md`, the `AGENT_LOG.md` Status Snapshot, then this
  file's current baseline. Run `git fetch origin` and `git log --oneline -10`. As of AG-0125 `main` is
  `8674e30` and the host serves it; the review branch `review/ag-0116` is at `1f4b46b` (draft PR #30) and must
  **not** be merged until the remaining items under "Open items on the review branch" are cleared - a fresh
  390px walk of the shop page as changed in AG-0124, `/api/admin/nudges/due` unobserved on any host, and the
  SMTP mailbox. The price-honesty work and the AG-0121 walk are already done; redoing them is the double work
  this file exists to prevent. Then read `ROADMAP.md` section 1a, which binds every driver-facing screen, and
  continue with the next action in the newest `AGENT_LOG.md` entry, which at AG-0125 is: re-walk
  `/shop/<token>` at 390px, then take the AG-0123 patch items (the desk stage roll-up, and the quote reveal
  gate as an explicit product decision). Earlier, still open: put one shop's email on the host
  (`PATCH /api/admin/shops/{id}`), configure the mailbox at `/admin/settings`, and walk ask -> shop reply ->
  receipt there
- Do not re-review the four-slot patch from scratch: AG-0117 carries the congruence argument, the two CI
  runs and the three open defects. Re-deriving it is the double work this file exists to prevent
- What the next agent should know before touching prices: the self-publish band is 20% with a $25 floor
  and a $300 ceiling (`intake.inside_publish_band`, AG-0096). A change outside it still lands as `draft`,
  so the shop's live price comes off the site until an operator approves - that trade-off is a recorded
  open product question (AG-0094), not a defect, and changing it needs a schema change and Sam's word
- What the next agent must not do: deploy, run migrations on Railway, change Railway settings, touch `asb1.up.railway.app`, start Checkpoint 8, tag anything approved, put a secret in chat or in the repository.
- Supabase (connected 2026-12-09, and confirmed by Sam as the database the live host reads; the numbers
  below are the AG-0064 measurement and have not been re-measured since - AG-0090 read the hosted project
  at `0017`, and the Railway host now reports `0018`): project
  `sbnem68's Project` (`yhvnhzkwbvbfpozofjnw`, us-east-1, ACTIVE_HEALTHY). Measured read-only on
  2026-12-09 (AG-0064): `alembic_version` = `0012`, 18 public tables, `rowsecurity` on for 17
  (`alembic_version` off by design), `pg_policies` = 0, all tables owned by `postgres`
  (`rolbypassrls = true`), and the anon key refused with `42501 permission denied` on `leads`, `shops`,
  `quotes`, `installs` and `admin_users` through PostgREST. Migration `0012` is therefore applied where
  it matters; the earlier note that this project sat at `0010` with every table open was stale and is
  corrected here. The one assumption to keep in mind: the app works with RLS on because it connects as
  the table owner - pointing `DATABASE_URL` at a non-owner role would make queries return zero rows
  instead of failing loudly
- Current approval status: Checkpoints 0, 1 and 3-8 approved on 2026-12-08 (Checkpoint 1 from
  2026-11-24); Checkpoint 2 approved for development only. Deployment not approved.
- Outstanding Sam decisions: review the CP8 quote/booking slice and approve a driver-facing quote page
  if that is the next step; approve Checkpoint 8 and the shop onboarding path (and set `NOTIFY_TRANSPORT`, `SMTP_*`, `OPERATOR_ALERT_EMAIL` and `PUBLIC_APP_URL` when CP7 goes live); choose and enter the live `DATABASE_URL`; decide whether to add budget tiers below $400; authorize the Wheel-Size domains for the preview and production hosts; supply or approve real partner and offer data; decide which Railway project and service own `t4t.up.railway.app`; database choice (Railway Postgres or Supabase, and which pooler port); approve migrations and seed mode for preview; whether to delete the unused Railway Postgres.
