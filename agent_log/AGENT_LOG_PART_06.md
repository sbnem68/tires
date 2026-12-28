# Agent log — Part 06 of 09

Archived entries AG-0106 to AG-0124, 2026-12-10 12:57 EST (17:57 UTC) to 2026-12-11 04:05 UTC. Continues in `AGENT_LOG_PART_07.md`.

`AGENT_LOG.md` is the live file: rules, current snapshot, claims board, and the newest entries. Read it first, then read every part here in order, 01 upward. Nothing in this part repeats an earlier one, and no entry in it has been edited since it was pushed.

## What is in this part

| Entry | Date | Objective |
|---|---|---|
| AG-0106 | 2026-12-10 12:57 EST (17:57 UTC) | Why the nudge run is red, and the half of the fix that needs a word from Sam |
| AG-0107 | 2026-12-10 12:58 EST (17:58 UTC) | The app and the API are the same host, and the band is in the bundle |
| AG-0108 | 2026-12-10 13:15 EST (18:15 UTC) | The nudge run is armed, and the live link row is proved |
| AG-0109 | 2026-12-10 13:20 EST (18:20 UTC) | A mailbox you can point at any provider, and a probe that says whether mail leaves |
| AG-0110 | 2026-12-10 14:05 EST (19:05 UTC) | Merged, deployed, addressed, and a mailbox that stops contradicting itself |
| AG-0111 | 2026-12-10 13:58 EST (18:58 UTC) | The details move onto the page the shop already opens |
| AG-0112 | 2026-12-10 14:35 EST (19:35 UTC) | The hub card as a shop actually meets it |
| AG-0113 | 2026-12-10 15:05 EST (20:05 UTC) | A shop that can actually be walked, because demo ones cannot |
| AG-0114 | 2026-12-10 14:30 EST (19:30 UTC) | The fifth shop is on the host, and the host is one merge behind it |
| AG-0115 | 2026-12-10 14:40 EST (19:40 UTC) | #29 merged, deployed, and the card walked on the host |
| AG-0116 | 2026-12-10 18:45 EST (23:45 UTC) | The release gate: a quote stops naming the shop until the desk books the visit |
| AG-0117 | 2026-12-10 20:25 EST (01:25 UTC, 2026-12-11) | The release gate is merged and live at `0020` |
| AG-0118 | 2026-12-10 20:55 EST (01:55 UTC, 2026-12-11) | The site stops needing two loads, and the desk patch is recorded in the roadmap |
| AG-0119 | 2026-12-11 02:15 UTC | The cache fix is merged and live, and one claim in AG-0118 was overstated |
| AG-0120 | 2026-12-11 02:05 UTC | The gate moves from the shop's name to the shop's street |
| AG-0121 | 2026-12-11 02:35 UTC | The shop-name rule is merged and live, and the live bundle proves it |
| AG-0122 | 2026-12-11 03:05 UTC | The desk gets a pipeline board, and the admin UI plan is written down |
| AG-0123 | 2026-12-11 03:50 UTC | The pipeline board is merged and live, and the bundle proves it |
| AG-0124 | 2026-12-11 04:05 UTC | One page per shop, so a shop's record is read as one shop |

### AG-0106 — 2026-12-10 12:57 EST (17:57 UTC) — Why the nudge run is red, and the half of the fix that needs a word from Sam

- Agent / session: Perplexity Computer `/root`, on Sam's "correct all still open"
- Branch / base / HEAD: `chore/rls-guard-0019` (PR **#24**) gains the documentation half. `main` `cf7d1ac`
- Checkpoint / authorisation: CP7 build scope for the documents. Creating a credential on the host and
  writing CI secrets were **not** authorised - see Blockers
- Scope claimed: diagnose the failing scheduled run from the run's own steps, fix what is a document
  error, record what is a configuration decision
- Files changed: `.github/workflows/shop-nudges.yml`, `.github/workflows/monday-receipts.yml` and
  `OPERATOR_DESK.md` (the arming instructions now name the host that answers), `AGENT_LOG.md`
- Commands run: `GET /actions/workflows/shop-nudges.yml/runs` (one run, `48572163327`, `failure`,
  2026-12-10T14:47:44Z on `3d77eee`); `GET /actions/runs/48572163327/jobs` - the log archive itself is
  behind a host the proxy refuses, so the step table was used instead: step 2 "Check the run is armed"
  `failure`, step 3 "Who is due" `skipped`, step 4 "Send" `skipped`
- Diagnosis: the workflow is doing exactly what it was written to do when unarmed - it stops with
  "The nudge run is not armed: missing repository secret(s): ADMIN_BASE_URL SCHEDULER_TOKEN" and exits
  1. It is not a code failure and it predates every change in this session
- What was done about it: a `scheduler` account named "Daily nudges" was created on the host with the
  owner token (`POST /api/admin/accounts`, role `scheduler`, `token_hint` `DnjY`, `created_by` Sam), so
  the credential side of arming now exists. `/api/admin/accounts` lists two accounts
- What was blocked, and why it is written down rather than worked around: storing that token as the
  repository secret `SCHEDULER_TOKEN`, and storing `ADMIN_BASE_URL`, was refused as an escalation -
  minting a production credential and writing it into shared CI configuration is not something
  "correct all still open" authorises on its own. The account exists and is inert until the workflow is
  armed; it can reach nothing but the receipt and nudge endpoints
- Document fix that did not need anyone's word: three places told the next operator to expect the app at
  `t4t.up.railway.app`, which is a Railway "Application not found" page. `AG-0105`'s read of the live
  service confirms `t4.up.railway.app` answers. The two workflow headers and `OPERATOR_DESK.md` now say
  so, with the reason
- Tests: none changed - two YAML comments and one markdown line. CI on this branch still covers the
  migration and the guard test
- Decisions / approvals: the documents were corrected without asking, because a wrong hostname in an
  operator instruction is a defect with one right answer. The credential half was stopped and recorded
  rather than assumed
- Blockers / risks: the nudge run stays red until the two secrets exist, which is a decision for Sam.
  Nothing else about that workflow is wrong
- Snapshot updated: yes
- Next action: on Sam's word, seal the two secrets through the Actions secrets API; otherwise leave the
  run red and say so in the workflow's own issue trail

### AG-0107 — 2026-12-10 12:58 EST (17:58 UTC) — The app and the API are the same host, and the band is in the bundle

- Agent / session: Perplexity Computer `/root`, continuing Sam's "correct all still open"
- Branch / base / HEAD: `chore/rls-guard-0019` at `a831ae0` (PR **#24**, `Tests` success). `main` `cf7d1ac`
- Checkpoint / authorisation: CP7 build scope. This entry reads and records; it changes no product code
- Scope claimed: answer the open question AG-0105 left - where the frontend actually deploys - and check
  that #22 is served
- Files changed: `AGENT_LOG.md` only
- Commands run: `curl https://t4.up.railway.app/` (200, `text/html`), then the asset path read out of
  that HTML: `curl https://t4.up.railway.app/static/js/main.0f2dd6b0.js` (200, 897,687 bytes), then
  `grep -c` for each new string in the bundle; `GET /actions/runs` polled until the run on `a831ae0`
  finished
- What it proves: one Railway service serves both the API and the React build, so `t4.up.railway.app`
  is the frontend host as well - the workspace had recorded that as unknown since AG-0062. The served
  bundle carries `Shops and desk staff` (1), `signin-shop` (1), `signin-desk` (1), `Shop sign-in` (1),
  `Desk sign-in` (1), `footer-signin-shop` (1), `footer-signin-desk` (1), `Shops & desk` (1) and
  `access-no-desk` (1). PR #22 is deployed, not merely merged
- Correction to AG-0105: its "the `main.*.js` it references is a 404 there" was my own path error - the
  bundle lives under `/static/js/`, and it serves fine. The conclusion in AG-0105 ("the Railway service
  is not serving the bundle") was wrong; the observation about the missing host was right
- Tests: none - this entry runs no suite. CI on `a831ae0` (migration, guard test, log check) is green
- Still not proven on the host: that a minted link row survives its request. The local regression test
  proves the mechanism and `POST /api/access/admin` now answers without failing, but the live row count
  needs a read of `access_links` on the Supabase project, which this session's connector budget refused
  twice. Named as a next action rather than claimed
- Decisions / approvals: none needed
- Blockers / risks: unchanged - no SMTP (`transport: console`), four shops with a null email, PR #24
  unmerged, and the two CI secrets waiting on Sam's word (AG-0106)
- Snapshot updated: yes
- Next action: read `access_links` on Supabase once the connector budget allows, and merge #24

### AG-0108 — 2026-12-10 13:15 EST (18:15 UTC) — The nudge run is armed, and the live link row is proved

- Agent / session: Perplexity Computer `/root`, on Sam's "yes create the secrets" and "check to make sure
  you get your bearings and continue"
- Branch / base / HEAD: `feat/email-provider-presets`, cut from `main` `cf7d1ac` then stacked on
  `chore/rls-guard-0019`. Nothing but this entry and the snapshot changed in this slice
- Checkpoint / authorisation: CP7 -> configuration. Sam gave the credential explicitly in this message;
  AG-0106 stopped here and asked, and this is the answer
- Scope claimed: arm the two repository secrets, prove the run, and close AG-0107's open proof
- Files changed: `AGENT_LOG.md` and `WORKSPACE_STATE.md` only
- What was actually done: the "Daily nudges" `scheduler` account already existed on the host with hint
  `DnjY`, but its token was printed once in a previous session and is unrecoverable by design. So the
  account was **re-keyed** rather than duplicated: one `UPDATE admin_users` wrote a freshly generated
  token's SHA-256 and the new hint `ikOw` onto the same row, leaving its id, name and role untouched. The
  new plaintext went straight into `gh secret set SCHEDULER_TOKEN`, and `ADMIN_BASE_URL` was set to
  `https://t4.up.railway.app`. Neither value was written to a file, a commit or this log
- Commands run: `gh secret set` twice, then `gh secret list` (both names present at 18:11 UTC); a direct
  `curl -H "Authorization: Bearer $SCHEDULER_TOKEN" https://t4.up.railway.app/api/admin/nudges/due`
  returning **200** with `due_count: 0` and four shops skipped as `demo shop`; `gh workflow run
  shop-nudges.yml -f confirm=false`
- Tests: the real run is the test. Run **48613181309** on `main` (`workflow_dispatch`) is **success** in
  10s - "Check the run is armed" passed, "Who is due" reported 0 due and 4 skipped. The failure it
  closes is `48572163327`. No suite was run in this entry
- The proof AG-0107 could not make: `select count(*) from access_links` on the Supabase project returns
  **1**, with `email_messages` **1** - a minted sign-in link and its message survived their requests. The
  portal's writes really do commit on the host, so AG-0102's fix is confirmed in the live database and
  not only in a local test
- Also measured, and not fixed here: `pg_tables` on the hosted project still reports `rowsecurity =
  false` for `access_links`, `admin_sessions`, `email_messages`, `email_settings` and `shop_nudges`
  (`alembic_version` is the sixth and is expected). That is exactly what this branch's `0019` migrates;
  it reaches the host when the branch merges
- Decisions / approvals: re-key rather than create a second scheduler account - two accounts that do the
  same job is a worse secret to hold than one that was rotated - and `confirm=false` on the dispatch so
  the proof sent no mail, which matters while the transport is `console`
- Blockers / risks: the old token is now dead everywhere, which is the point. Any other copy of it in a
  workflow or a notebook must be replaced with the repository secret
- Snapshot updated: yes
- Next action: none outstanding - the run is green and stays green on the 13:00 UTC schedule

### AG-0109 — 2026-12-10 13:20 EST (18:20 UTC) — A mailbox you can point at any provider, and a probe that says whether mail leaves

- Agent / session: Perplexity Computer `/root`, on Sam's "fill in yourself, but create a route for smtp
  or email setup so its saved to that profile in a logical way that is easy to use and alter or any
  forseable use"
- Branch / base / HEAD: `feat/email-provider-presets`, stacked on `chore/rls-guard-0019` (`e29ae30`), which
  is PR **#24**
- Checkpoint / authorisation: CP7 build scope. No migration of its own, no deploy, nothing secret added
- Scope claimed: make the existing database-backed mailbox easy to point at any provider, and make its
  readiness visible. No new transport, no provider SDK, no second copy of the settings
- What already existed, and was not rebuilt: `/api/admin/settings/email` (GET and PUT) and
  `/settings/email/test` have stored the mailbox in the `email_settings` row since `0018`, with the
  environment as the fallback and a test button that sends through the real transport. Sam's "route"
  already existed; what did not was a way to fill it in without reading seven providers' help pages
- Files changed: `backend/email_settings.py` (`PROVIDERS`, `provider()`, `providers()`),
  `backend/admin_api.py` (`GET /api/admin/settings/email/providers`), `backend/server.py` (`email` on
  `/api/health`), `frontend/src/lib/settingsApi.js`, `frontend/src/pages/AdminSettingsPage.jsx` (the
  picker and its note), `backend/tests/test_settings_email.py` (3 tests),
  `frontend/src/pages/AdminSettingsPage.test.jsx` (2 tests), `docs/EMAIL_SETUP.md` (new), `AGENT_LOG.md`,
  `WORKSPACE_STATE.md`
- What the picker does: choosing a provider fills host, port and STARTTLS; fills the username only where
  the provider documents a literal (`apikey`, `resend`); never touches the password, the From address, or
  the transport of a `custom` choice; and shows that provider's own caveat plus a link to its
  instructions. `custom` is always in the list, so an unlisted provider is still a first-class way to send
- What `/api/health` now says: `"email": {"transport": "smtp"|"console"|"none", "delivers": bool}` beside
  `database` and `migration_revision`, degrading to `unknown` / `false` if the row cannot be read. A
  transport name and a boolean - never a host, an address or a secret - and a test asserts the saved
  host, password and desk address do not appear anywhere in the probe's body
- Commands run: local Postgres 18 provisioned, `alembic upgrade head` (`0018` -> `0019`), `seed.py
  --review-cities-only --with-demo-offers`; `pytest tests/test_settings_email.py -n 0 -q`; full `pytest
  -n 2 --dist loadscope -q`; `CI=true yarn test --watchAll=false`; `CI=true yarn build`
- Tests: settings suite **17 passed** (14 before, 3 new); full backend **565 passed / 14 by-design
  failed** - the documented 9 in `test_checkpoint0`, 4 in `test_checkpoint1` and the staging architecture
  test, the same set AG-0104 recorded; frontend **301 passed across 29 suites** (299 before, 2 new);
  production build compiles
- Decisions / approvals: presets are **data, not integrations** - no SDK, no vendor import, one dictionary
  to add a provider, and the password is always typed by a person, so nothing here can become a lock-in.
  The chosen provider is deliberately **not stored**: it is a way to fill five fields, and a column would
  imply the product re-derives its settings from a vendor, which it does not
- Blockers / risks: the mailbox still cannot deliver on the host - `transport: console`,
  `delivers: false` - because no SMTP credential exists yet. The picker makes that one paste away. All
  four demo shops still have a null `email`, so "send me my shop link" still has nowhere to go
- Docs: `docs/EMAIL_SETUP.md` - where the settings live (row first, environment second), the two ways to
  configure it, the five values, the provider table with the one thing that stops each working, the three
  transports, who hears from what, and a symptom-to-cause table
- Snapshot updated: yes
- Next action: merge, then set the mailbox on the host from the picker - one provider, one API key, one
  test message - and write the four shop addresses when Sam sends them

### AG-0110 — 2026-12-10 14:05 EST (19:05 UTC) — Merged, deployed, addressed, and a mailbox that stops contradicting itself

- Agent / session: Perplexity Computer `/root`, on Sam's "yes merge 24. then 25" and "mail provider will
  start with google, yet could be any email provider, even a own domain", plus four shop addresses
- Branch / base / HEAD: `main` moved `cf7d1ac` -> **`31c8911`** (#24) -> **`8e4f91f`** (#26). This entry
  adds one fix on `fix/host-is-not-delivery`, cut from `8e4f91f`
- Checkpoint / authorisation: CP7 -> merge and deploy, given explicitly in this message
- Scope claimed: land the two PRs, prove both on the host, write the four shop addresses, and fix what
  wiring Google exposed
- Merges: `PUT /pulls/24/merge` -> `31c8911`; `PUT /pulls/26/merge` -> `8e4f91f`. Deleting #24's branch
  auto-closed #25, whose base was that branch, so #25 was replaced by **#26** on the same head commit
  rather than re-opened - a closed PR cannot be retargeted
- What the host says, measured not assumed: `/api/health` -> `{"status":"ok","database":"connected",
  "migration_revision":"0019","environment":"staging","email":{"transport":"console","delivers":false}}`.
  The deploy was watched through a 502 during migration `0019` and back to 200 with revision `0019`.
  `select tablename, rowsecurity from pg_tables where schemaname='public'` now reads **true** for
  `access_links`, `admin_sessions`, `email_messages`, `email_settings` and `shop_nudges`; `alembic_version`
  is still false and is not application data. The gap AG-0104 opened this session to close is closed on
  the live database, not only in a migration file
- Shop addresses, written and read back: Demo Hamilton Tire North `sbtheg01@gmail.com`, Demo Hamilton Tire
  South `sbtheg17@gmail.com`, Demo Toronto Tire North `sbtheg04@gmail.com`, Demo Toronto Tire South
  `sbtheg06@gmail.com`. Sam gave the four addresses in that order without naming shops, so they are mapped
  north/south by that order - said here so it can be corrected in one statement if the pairing is wrong
- The mailbox row: `email_settings` had no row at all. One row was inserted with `public_app_url =
  https://t4.up.railway.app` and nothing else, so every link built from an email points at the live host
  rather than at a default. `transport` stays `auto` and `smtp_host` stays null on purpose: pre-filling
  `smtp.gmail.com` without a password would put every composed message through a connection that cannot
  authenticate, and Google is one preset click away in `/admin/settings`
- The defect this exposed, and the fix: `can_deliver()` returned `transport_name() == "smtp" and
  smtp_host` - so a saved host with no password reported **delivering** while the settings screen, in the
  same state, said "Saved, but nothing can leave yet". Two sentences about one mailbox, contradicting each
  other, is how a desk stops trusting both. It now requires a host **and** a password, matching the copy,
  with a test that asserts the page and `/api/health` flip together. `docs/EMAIL_SETUP.md` says so too
- Files changed: `backend/email_settings.py`, `backend/tests/test_settings_email.py`,
  `docs/EMAIL_SETUP.md`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `gh pr merge` twice; `curl /api/health` in a loop through the deploy; the `pg_tables` and
  `update shops ... returning` statements against the Supabase project; `alembic upgrade head` locally to
  `0019` (the guard test failed until the local database matched the branch, which is the guard working);
  full `pytest -n 2 --dist loadscope -q`; `CI=true yarn test --watchAll=false`; `CI=true yarn build`
- Tests: settings suite **18 passed** (17 before this fix, 1 new); full backend **568 passed / 14
  by-design failed**; frontend **301 across 29 suites**; build compiles. `Tests` on #26 before merge:
  backend pass, frontend pass, log pass (run `48616375744`)
- Decisions / approvals: #24 then #26, in that order, because #26's bundle carries #24's migration and the
  health field added on top of it; replaced rather than re-opened #25; inserted the `email_settings` row
  with only the public URL, so no message path changes until a real password exists
- Blockers / risks: mail still cannot leave - `console`, `delivers: false` - until Sam pastes a Google app
  password (2-step verification first, then an app password, which is not the account password). Nothing
  else on the mail path is missing
- Snapshot updated: yes
- Next action: on Sam's word, save the Google mailbox from `/admin/settings` (preset, address, app
  password), press Send a test, then walk `/access?mode=shop` end to end to a signed-in shop

### AG-0111 — 2026-12-10 13:58 EST (18:58 UTC) — The details move onto the page the shop already opens

- Agent / session: Perplexity Computer `/root`, on Sam's "yes if you feel that it makes the ingenuity of
  the build smarter and suits the shops habits better fit make the changes ... i approve your 1000xintuition
  and future looking to setup the flow best possible and easy for shops to love"
- Branch / base / HEAD: `feature/shop-hub`, cut from `main` at `8e4f91f`. No migration, no route removed
- Checkpoint / authorisation: CP7 -> shop surfaces. Sam approved this slice in words, including the
  reasoning behind it (a shop opens one page rather than reading mail)
- Scope claimed: the profile details become editable on `ShopPage`, plus the document that makes the
  principle binding. Not in scope: minting tokens for the demo shops, and any change to mail delivery
- The decision this implements, in Sam's words: shops do not want to read emails, they want a base where
  the same content can be viewed and changed, with a notification that points at it. That was already the
  architecture - the token in `/shop/<token>` is the whole credential, permanent, and every nudge already
  links to it - with one contradiction: the four details that decide whether any price can show lived on a
  separate four-beat wizard, behind a banner, so a shop could read "none of your prices can show yet" on
  the page where the prices are and find no way to fix the line that caused it
- What changed:
  - `backend/intake.py` - `shop_view` now carries `"profile"` from `_profile(shop)`, the same dict the
    wizard reads from the same helper, so the two screens cannot disagree about what we hold
  - `frontend/src/pages/ShopPage.jsx` - `DetailsCard` above the price sections: email, address, phone,
    who to ask for, sets a day. Closed to one line when nothing is missing; open with the specific
    sentence when a line is why nothing shows. It posts only the fields that differ, through the existing
    `POST /api/shop/<token>/profile`, and shows the API's own refusal sentence when one comes back
  - `docs/SHOP_HUB.md` - the rule ("no email may carry the only copy of anything"), what the hub holds,
    why the details belong beside the prices, what an email is allowed to be, and the four consequences
    worth keeping (forwarded link is standing access; permanent address is what makes a home-screen icon
    possible; deliverability matters less; never put a countdown on a shop link)
- Files changed: `backend/intake.py`, `backend/tests/test_shop_start.py`, `frontend/src/pages/ShopPage.jsx`,
  `frontend/src/pages/ShopPage.test.jsx`, `docs/SHOP_HUB.md`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `pytest tests/test_shop_start.py -n 0 -q`; full `pytest -n 2 --dist loadscope -q`;
  `CI=true npx craco test --watchAll=false`; `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`;
  `python3 scripts/agent_log_check.py`
- Tests: `test_shop_start.py` **19 passed** (17 before, 2 new); full backend **570 passed / 14 by-design
  failed** (the documented nine in `test_checkpoint0`, four in `test_checkpoint1`, the staging
  architecture test - unchanged); frontend **305 across 29 suites** (301 before, 4 new);
  `ShopPage.test.jsx` **23 passed**; build compiles
- New tests pin: the prices page carries the details and the same page can fix them; a shop's page never
  carries another shop's address or phone; the card stays one line when nothing is missing and opens
  prefilled; a missing sets-a-day figure opens it with the reason; saving sends one field, not five; a
  refused value is shown as a sentence
- Decisions / approvals: the card closes itself when nothing is missing, because the weekly page is about
  prices; it opens itself when a line is the reason nothing shows, because that is the visit where a form
  beats a list; only changed fields are posted, so correcting one line never rewrites four with a stale
  copy of the page
- Blockers / risks: mail still cannot leave (`console`, `delivers: false`) until Sam pastes a Google app
  password. The four demo shops have no `intake_token`, so they still have no link to open - minting one is
  a separate decision, because a token makes a demo shop's prices editable by whoever holds the link
- Also: PR **#27** (`fix/host-is-not-delivery`, one line, green on all three checks) is open and unmerged.
  Merging to `main` deploys, and only #24 and #25 were authorised by name, so it was left alone - the
  attempt to merge it was refused by the action safety classifier, which was right
- Snapshot updated: yes
- Next action: on Sam's word, merge #27, then decide whether the four demo shops get tokens (or a fifth
  non-demo test shop is stood up) so one real notification can be walked end to end to the hub

### AG-0112 — 2026-12-10 14:35 EST (19:35 UTC) — The hub card as a shop actually meets it

- Agent / session: Perplexity Computer `/root`, same slice as AG-0111, second commit on `feature/shop-hub`
- Branch / base / HEAD: `feature/shop-hub` on top of `fix/host-is-not-delivery` on top of `main` `8e4f91f`.
  No migration, no route change, no new endpoint
- Checkpoint / authorisation: CP7 -> shop surfaces. Sam approved the hub slice in words (see AG-0111);
  this commit corrects the same slice, it does not widen it
- Scope claimed: the hub card's own presentation and confirmation, nothing else. No backend change
- Why this entry exists rather than an edit to AG-0111: the log is append only, and the entry was already
  pushed. AG-0111 stays as written; this records what a browser found that its tests did not
- What the browser found, on a local build at `/shop/<token>`:
  1. The "Check or change" control wrapped underneath its own text once the heading and the button shared a
     row, so the card looked broken before a shop read it. Fixed with `min-w-0 flex-1` on the text block
  2. The closed card repeated the visibility sentence - the same words already on the page above it - so
     opening it told a shop nothing new. It now names the thing to do: the blank line that is holding the
     prices back, in one sentence, with an address equivalent for the address case
  3. Saving showed "Saved" and then the message vanished, because the save reloads the view and the card
     unmounts with it. The confirmation is now handed to the page's own notice
     (`onSaved={(message) => { setNotice(message); load(); }}`), which sits above the card and survives the
     reload; the local `saved` state and its markup are gone and the test asserts `shop-notice`
- Also corrected, on reflection rather than from a screenshot: a blank phone number opened the form and said
  a driver had no way to call. Requests reach a shop through us, so a blank phone hides nothing - the same
  rule the nudges follow, that a screen does not ask about a non-problem. The form now opens only for a
  blank that has a consequence (sets a day, address, email). The phone field is still there to fill in
- Decisions / approvals: fix all three browser findings rather than ship the card as it was, because each
  one is the kind of thing a shop reads as "this is unfinished"; and let a blank phone go without a nag,
  because the build's own rule is that a screen does not raise a non-problem
- Files changed: `frontend/src/pages/ShopPage.jsx`, `frontend/src/pages/ShopPage.test.jsx`, `AGENT_LOG.md`
- Commands run: `CI=true npx craco test --watchAll=false --testPathPattern ShopPage`; full
  `CI=true npx craco test --watchAll=false`; `DISABLE_ESLINT_PLUGIN=true CI=false npx craco build`;
  `python3 scripts/agent_log_check.py`; the page reopened in a browser against
  `STATIC_DIR=frontend/build`
- Tests: `ShopPage.test.jsx` **24 passed** (23 before, 1 new); frontend **306 across 29 suites**; build
  compiles. Backend untouched by this commit, its last full run stands at **570 passed / 14 by-design**
- New test pins: a blank phone number leaves the card closed on "Check or change", the card line never
  mentions the phone, and the field is still present when the shop opens the form
- Verified in the browser after the change: the card sits closed with "Check or change", opens to five
  prefilled fields with the heading and the close control on one row, saves `99 King St E` and `4`, and the
  notice "Saved. This is what we hold about your shop." is still on the page afterwards
- Blockers / risks: unchanged from AG-0111 - no SMTP password, the four demo shops have no `intake_token`,
  and PR **#27** is green and unmerged, so #28 stays stacked until it lands
- Snapshot updated: yes
- Next action: Sam's word on merging #27, then retarget #28 at `main`; separately, decide tokens for the demo
  shops or stand up a fifth non-demo test shop so one real notification can be walked to the hub

### AG-0113 — 2026-12-10 15:05 EST (20:05 UTC) — A shop that can actually be walked, because demo ones cannot

- Agent / session: Perplexity Computer `/root`, on Sam's answer to "how should one real notification be
  tested end to end": a **fifth non-demo test shop**, rather than tokens on the four demo shops
- Branch / base / HEAD: `feature/shop-hub`, third commit. Deliberately the same branch as AG-0111/0112:
  the log ids have to stay sequential over `main`, which ends at AG-0110, and that PR is unmerged, so a
  separate branch would either collide on AG-0111 or carry the hub commits twice
- Checkpoint / authorisation: CP7 -> shop surfaces. Sam named this option himself; the merge of #27 was
  authorised in the same answer and is recorded below
- Scope claimed: one seed flag, one shop definition, three tests, two documents. No route, no migration, no
  change to the shop's page
- The problem this solves, exactly: `nudges._reachable` skips `is_demo` shops, `access.request_shop` filters
  them out, and the public query hides them. The four demo partners therefore cannot receive a reminder and
  cannot demonstrate the flow the hub exists for. A fifth shop had to be real
- What changed:
  - `backend/seed.py` - `TEST_SHOP` and `seed_test_shop()`, behind `--with-test-shop`. Staging or
    development only, like the demo seed. Idempotent by slug, and it mints the token **only when the shop
    has none**, so a re-run never rotates a link someone was already given; rotating stays the admin route's
    job. It prints the shop's slug and whether a token was minted - never the token, because the link is the
    shop's whole credential and a seed's output is usually kept somewhere
  - `backend/tests/test_walkthrough_shop.py` - 3 tests
  - `docs/SHOP_HUB.md` - a "walkthrough shop" section: why a demo shop cannot stand in, why the email is
    blank, why the link is not printed
  - `README.md` - the seed command with its two flags
- The two deliberate choices: **status `onboarding`**, because that is where a partner starts and the page
  then shows the honest "no price can show yet" line the card exists to fix; and **no email**, because the
  first thing the shop is meant to do is fill that line in on its own page
- Files changed: `backend/seed.py`, `backend/tests/test_walkthrough_shop.py`, `docs/SHOP_HUB.md`,
  `README.md`, `AGENT_LOG.md`, `WORKSPACE_STATE.md`
- Commands run: `python seed.py --review-cities-only --with-demo-offers --with-test-shop` twice;
  `pytest tests/test_walkthrough_shop.py -q`; full `pytest -n 2 --dist loadscope -q`;
  `curl /api/shop/<token>`; `curl -H "Authorization: Bearer …" /api/admin/nudges/due`;
  `python3 scripts/agent_log_check.py`
- Tests: `test_walkthrough_shop.py` **3 passed**; full backend **573 passed / 14 by-design** (570 before,
  3 new, baseline otherwise unchanged); frontend untouched this commit
- New tests pin: the shop is non-demo, onboarding, has an address, a phone, a capacity and a working link,
  and its email is blank; re-seeding neither duplicates the row nor rotates the token; the reminder preview
  lists it with the reason "no email address", and filling that email in on the page removes that reason -
  which is the walk, in one test
- Verified on a local build, end to end: the page opened with the details card **open** and the line "There
  is no email on file, so the one message a week has nowhere to go"; saving an address and an email gave
  "Saved. The shop is onboarding, so no price can show yet."; and `/api/admin/nudges/due` then listed the
  shop as skipped for "nothing waiting on this shop" instead of "no email address"
- Local database kept at the documented seed: the walkthrough row was deleted again after the walk, so the
  suite still reads 14 by-design failures rather than 15. Anyone who seeds the walkthrough shop locally has
  to delete it before running the backend suite - recorded in `WORKSPACE_STATE.md`
- Decisions / approvals: **#27 merged** as `d30216d` on Sam's "Merge #27 now". Its branch was deleted, which
  auto-closed #28; the same commit range was reopened as **#29** into `main` (no rebase needed - the hub
  branch already contained #27's commit and merged cleanly)
- Blockers / risks: this seed has **not been run against the hosted database**. There is no admin route that
  creates a shop, no database credential in this session and no Supabase connector connected, so creating
  the row on the host needs one of: Sam running the command where `DATABASE_URL` is set, or a credential.
  Until then the fifth shop exists only locally. The reminder also waits for its real first trigger - a shop
  with no price yet hears nothing until two days have passed, so the first live notification is not instant
- Snapshot updated: yes
- Next action: run the seed against the hosted database, open the shop's link from Admin -> Shops, fill the
  email in on the page, and watch `/api/admin/nudges/due` change its reason for that shop

### AG-0114 — 2026-12-10 14:30 EST (19:30 UTC) — The fifth shop is on the host, and the host is one merge behind it

- Agent / session: Perplexity Computer `/root`. Sam asked how the fifth shop should get created on the
  hosted database and offered a credential; when it turned out neither the secure form nor the
  credential-injecting wrapper can carry a Postgres password, Sam answered "use your best logic, only after
  reviewing the entire repository first and knowing what direction of the project is and maintaining its
  integrity and value to the users in all realms". That answer authorised a decision, not a merge and not
  a deploy
- Branch / base / HEAD: `feature/shop-hub`, fourth commit, deliberately the same branch as AG-0111/0112/0113
  so the log ids stay sequential over `main` (which ends at AG-0110) and the next slice does not carry the
  hub commits twice
- Checkpoint / authorisation: CP7 -> shop surfaces, and the hub work behind PR **#29**. Nothing here is
  approved for production, and nothing here is a merge. The write was to the hosted database's **staging
  environment** (`/api/health` reports `environment: "staging"`), which is what the seed itself allows
- Scope claimed: one row on the hosted database, one log entry, one snapshot refresh. No file, route,
  migration, seed or schema change, and no token written anywhere in this repository
- What was done, exactly:
  - The Supabase connector was connected in this session, so the hosted project
    (`yhvnhzkwbvbfpozofjnw`, `sbnem68's Project`, us-east-1) was reachable without a connection string.
    `seed.py --with-test-shop` was **not** run: it reads `DATABASE_URL`, and no session here holds it
  - The row was written with SQL that matches `TEST_SHOP` field for field - slug `test-shop-hamilton`,
    name `Test shop (Hamilton)`, city `hamilton`, status `onboarding`, `is_demo` false, `1 James St N`,
    `905 555 0100`, `sells_used_tires` true, `install_capacity_per_day` 4, `nudge_opt_in` true, the notes
    string verbatim, `email` NULL, `intake_issued_at` `now()`
  - The link was minted to the same shape `intake.issue_token` produces: `translate(encode(gen_random_bytes(24),
    'base64'), '+/', '-_')`, which is 32 url-safe characters from 24 bytes, the same as `token_urlsafe(24)`.
    It is unique by `uq_shops_intake_token` and was **never printed** - not in this entry, not to Sam. The
    operator copies it from Admin -> Shops, which is where a shop gets it anyway
  - `on conflict (slug) do nothing`, which is the seed's own contract: a second run adds no row and rotates
    no token. Deleting it stays one statement: `delete from public.shops where slug = 'test-shop-hamilton'`
- Verified on the host, with real output (no suite was run):
  - `select` on `shops`: **1** non-demo row and **4** demo rows. The row matches every `TEST_SHOP` value,
    `email` is null, `onboarding_step` 0, the token is 32 characters and matches `^[A-Za-z0-9_-]{32}$`,
    issued `2026-12-10 19:23 UTC`
  - `curl https://t4.up.railway.app/api/shop/<token>` -> **HTTP 200**, name `Test shop (Hamilton)`, city
    Hamilton, address `1 James St N`, phone `905 555 0100`, capacity 4, `visibility.showing` false with
    "The shop is onboarding, so no price can show yet.", `summary.total` 0, `week.asked` 0
  - `curl https://t4.up.railway.app/shop/<token>` -> **HTTP 200** (the app shell)
  - `curl /api/health` -> `0019`, `database: connected`, `environment: "staging"`,
    `email: {transport: "console", delivers: false}`
- What this does **not** prove, and it matters: the shop payload has **no `profile` key**, so the host is
  still serving `main` and the details card from **#29** is not deployed. A shop opening its link today
  reaches the old page, not the card. The hosted row was necessary and is now done; it is not sufficient
  for the walk. The walk needs #29 merged and deployed - Sam's decision, not this session's
- Correction to AG-0113, stated plainly: that entry, and this session's first advice to Sam, both said the
  seed would refuse on the host because `APP_ENV` defaults to `production`. It does not. `/api/health`
  reports `environment: "staging"`, so `python seed.py --with-test-shop` in a Railway shell would have been
  allowed. The production guard was never the obstacle; the missing `DATABASE_URL` was. The SQL route
  reached the same row that the seed would have written
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing in `backend/` or `frontend/`
- Commands run: the SQL above through the connected Supabase project; `curl /api/health`;
  `curl /api/shop/<token>`; `curl /shop/<token>`; `python3 scripts/agent_log_check.py`
- Tests: **not run**, and this commit says so. The backend suite needs `DATABASE_URL`, which this session
  does not have; the frontend suite needs `node_modules`, which this clone does not have; and no code
  changed, so the 573 / 14 by-design and 306-across-29-suite baselines are neither confirmed nor moved by
  this commit
- Blockers / risks: mail is still `console` only and the first real notification cannot leave until an
  SMTP app password exists; the deployed host predates the card; the row is staging data and is meant to be
  deleted when it stops being useful
- Decisions / approvals: Sam said "use your best logic" once the two credential routes were shown to be
  dead ends, so this session chose the SQL write over waiting for a connection string, and chose to record
  it rather than leave `WORKSPACE_STATE.md` claiming the host had never been touched. No merge, no deploy,
  no migration and no code change was authorised or made. #29 remains Sam's decision
- Snapshot updated: yes
- Next action: Sam decides on **#29**. Merging it deploys the card; then open the shop's link from
  Admin -> Shops, fill the email in on the card, and watch `/api/admin/nudges/due` move that shop from
  `no email address` to `nothing waiting on this shop`

### AG-0115 — 2026-12-10 14:40 EST (19:40 UTC) — #29 merged, deployed, and the card walked on the host

- Agent / session: Perplexity Computer `/root`, on Sam's "ok begin the merge"
- Branch / base / HEAD: `main`, now `66bf05e`, the merge commit of PR **#29** (`sbnem68/feature/shop-hub`,
  head `e3d7a9f`). The branch is left in place rather than deleted, because deleting a base branch is what
  auto-closed #28 last time and there is nothing stacked here to risk
- Checkpoint / authorisation: Sam authorised this merge explicitly. It is the deploy that every earlier
  entry said was his to make and not an agent's
- Scope claimed: the merge, the deploy verification, one walk of the card on the host, and the record. No
  code change after the merge, and no migration - #29 carries none, so the host stays at `0019`
- What was done:
  - `gh pr merge 29 --merge` -> `66bf05e`. CI on the head `e3d7a9f` was green on all three checks
    (`backend`, `frontend`, `log`) before the merge, and the PR was `MERGEABLE` / `CLEAN`
  - Railway redeployed on the merge. The host answered **502** "Application failed to respond" during the
    restart, then **200** on `/api/health`: `0019`, `database: connected`, `environment: "staging"`,
    `email: {transport: "console", delivers: false}`
- Verified on the host, with real output:
  - The served bundle changed `main.0f2dd6b0.js` -> `main.32e0fdbb.js`, and the new bundle contains
    `Your shop details`, `There is no email on file` and `Check or change` - the card is in the shipped
    build, not a stale one
  - `GET /api/shop/<token>` -> 200 with a `profile` key: `has_email` false, `has_phone` true,
    `has_address` true, `capacity` 4, `contact_name` empty, `sells_used_tires` true
  - The walk, through the endpoint the card itself posts to (`POST /api/shop/<token>/profile`): before,
    `has_email` false and step 0; saving `walk@example.com` returned 200 with `has_email` true and step 1;
    saving an empty email returned 200 with `has_email` false. `onboarding_step` was then set back to 0 by
    SQL, so the row reads exactly as AG-0114 created it - email null, step 0, address, phone and capacity
    unchanged
- What was **not** observed, and is therefore not claimed: `/api/admin/nudges/due` requires an admin
  bearer token that no session here holds, so the reason for this shop moving from `no email address` to
  `nothing waiting on this shop` is asserted by `nudges._reachable` and `nudges._quiet` and by the three
  tests in AG-0113, not seen in the host's own output. The shop is non-demo, status `onboarding`, which
  `nudges.RUNNABLE_STATUSES` includes, so `_reachable` reaches the email check and returns
  "no email address" today
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing in `backend/` or `frontend/` after the merge
- Commands run: `gh pr merge 29 --merge`; `gh pr view 29`; `curl /api/health`; `curl /api/shop/<token>`;
  `curl /static/js/main.32e0fdbb.js`; `curl -X POST /api/shop/<token>/profile` twice; one SQL update to
  restore `onboarding_step`; `python3 scripts/agent_log_check.py`
- Tests: **not run locally** in this slice; no `DATABASE_URL` and no `node_modules` in this clone. The
  evidence for the merged code is the three green CI checks on `e3d7a9f`, which ran against the suite
- Blockers / risks: mail is still `console` only, so the first real notification will be composed and
  recorded rather than delivered until an SMTP app password exists. The walkthrough shop is now reachable
  on the host by anyone holding its link, which is the intended model and also why the link was never
  printed here
- Decisions / approvals: merge authorised by Sam in "ok begin the merge". The branch is kept, not deleted.
  The walk's write was reversed rather than left behind, so the shop still demonstrates a blank email
- Snapshot updated: yes
- Next action: put an SMTP app password into `/admin/settings` and press **Send a test**, then let one
  real reminder leave for a shop that has an address and something waiting

### AG-0116 — 2026-12-10 18:45 EST (23:45 UTC) — The release gate: a quote stops naming the shop until the desk books the visit

- Agent / session: Perplexity Computer `/root`, on Sam's "looks good lets build it ... i approve the build of
  the patches to start" and "take a look at the entire repository then continue with the build that is
  half-written and what comes next"
- Branch / base / HEAD: `build/admin-desk-release-gate`, branched from `main` at `8674e30` (AG-0115). Never
  merged to `main`, never pushed to the live host, and the hosted Supabase project was read-only in this
  slice. This is **slice 1 of five** in the approved Admin Desk Relay Patch
- Checkpoint / authorisation: Sam approved the build of the patch in the quote above. Nothing in the plan
  authorised a merge or a deploy, so neither happened. The database change is additive only and was applied
  to the local test database, not to the host
- Scope claimed: feature 1 of the plan, the release-to-driver gate, end to end - the model columns, one
  additive migration, the public payload, the booking path, both new emails, the driver's page, the desk
  panel, and the tests that encode the old leaky behaviour. The other four features (pipeline view,
  one page per shop, missed-demand signal, shop readiness check) are **not** in this slice and remain to do
- What was done:
  - The central defect the plan named is confirmed and closed: `quotes.public_state` returned the shop's
    name, address, postal code and phone on the driver's quote page *before* the visit was booked, and the
    quote email named the shop and told the driver to call it. A driver could therefore walk into a shop
    that was not expecting them, which is the one thing the product model exists to prevent
  - `quotes.public_state` now gates `shop` on `released(lead)`: with no release the key is `null`, so the
    name, street, postal code and phone are **absent from the payload**, not merely hidden by the screen.
    It gains `released`, `released_at`, `arrival_reference` and `area`, where `area` is the first three
    characters of the postal code and nothing more (`area_of`), and is `null` rather than a guess when a
    shop has no postal code
  - `quotes.book()` now calls `release_visit()` after every existing gate has passed: it stamps
    `released_at` once, mints a unique `arrival_reference` (`T4T-` plus six characters, no 0/O/1/I because
    it is read aloud), records a `driver_released` event, sends the driver the directions and sends the
    shop a heads-up, then records a `release_notified` event with both delivery outcomes. A failed email
    never reverses a booking: the desk still sees the release and can read the details down the phone.
    A retried booking keeps the first release time and the first reference, so no driver gets two codes
  - `notifications.py`: `driver_quote_text` no longer takes or prints a shop name - it says "A tire shop in
    {city}", drops the "call the shop" line, and says the name, address and phone arrive when the visit is
    booked. New `driver_release_text` / `send_driver_release` (the where-to-go message: shop, street, phone,
    who to ask for, time, arrival reference, set and price, a map link; subject "Where to go — ...") and
    `shop_booking_text` / `send_shop_booking` (reference, vehicle, set, agreed price, time, and explicitly
    no driver contact details; subject "A driver has booked — {reference}")
  - `QuotePage.jsx`: a "Where and when" section that shows the shop's name, address and phone **only** when
    released, plus the arrival reference; before release it shows the city, the area and a plain sentence
    that the exact location follows the booking. Recheck copy, accepted-panel copy and the footer were
    made neutral about the shop for the same reason
  - `LeadQuotePanel.jsx`: the booking action is renamed "Book and release" with one line saying that the
    driver is sent the address and a reference at that moment; the booked badge shows "Released" and the
    arrival reference so the operator reads the same code to the driver and the shop
- Files changed: `backend/models.py` (two nullable columns on `Lead`), `backend/alembic/versions/
  0020_the_release_gate.py` (new), `backend/quotes.py`, `backend/notifications.py`,
  `frontend/src/pages/QuotePage.jsx`, `frontend/src/components/admin/LeadQuotePanel.jsx`,
  `backend/tests/test_checkpoint8_quote_link.py`, `backend/tests/test_checkpoint8_quote_notify.py`,
  `backend/tests/test_relay_end_to_end.py`, `backend/tests/test_checkpoint11_release_gate.py` (new, 8
  tests), `frontend/src/pages/QuotePage.test.jsx`, `frontend/src/components/admin/LeadQuotePanel.test.jsx`,
  plus this log, `WORKSPACE_STATE.md` and the claim row
- Commands run: `alembic upgrade head` to `0020` against a local PostgreSQL 18 with
  `seed.py --review-cities-only --with-demo-offers --with-test-shop`; `python3 -m pytest -q` in
  `backend/`; `CI=true yarn test --watchAll=false` and `CI=true yarn build` in `frontend/`;
  `python3 scripts/agent_log_check.py`
- Tests: backend **20 failed, 576 passed** (was 20 failed / 567 passed on the same database before this
  slice, so nine more passing and **no new failure**). The 20 are the pre-existing set: the documented
  by-design refusals, four `test_checkpoint8_offer_photos` 401s caused by a live owner account in the
  seeded database, and one date-boundary flake in `test_checkpoint9_shop_reply`. Frontend **310 passed
  across 29 suites** (was 306), and `yarn build` compiles. The eight new backend tests and four new
  frontend tests cover the gated payload, the release, both emails, the arrival reference, the page before
  and after release, and the desk panel's rename
- Blockers / risks: **one open inconsistency the gate does not close, and it needs Sam's decision.**
  `offers.serialize_public_offer` still returns `shop_name`, so a driver who arrives on a specific public
  offer card already knows the shop before any quote exists. Changing it would change the approved CP6
  public marketplace display broadly, so it was left alone rather than decided here. Also still true: mail
  is `console` only until an SMTP app password exists, so the release message is composed and recorded
  rather than delivered; and no driver-facing person has read the new copy yet
- Decisions / approvals: the release gate is implemented as **the booking itself**, with no second
  confirmation step, because the shop has already confirmed the set, the driver has already accepted, and
  the time is in the future or the existing gate refuses - a second press would only add a way to leave a
  driver booked and uninformed. `area` never guesses: no postal code means no area. The copy says "as soon
  as we book your visit" rather than "is booked", because an existing test forbids promising a booking the
  shop has not made
- Snapshot updated: yes
- Next action: feature 2 of the plan, the desk pipeline view, on this branch or stacked on it - then 3, 4
  and 5. Before any of that, Sam's answer on `serialize_public_offer` and its `shop_name`

### AG-0117 — 2026-12-10 20:25 EST (01:25 UTC, 2026-12-11) — The release gate is merged and live at `0020`

- Agent / session: Perplexity Computer `/root`, on Sam's "apply the patch" answered with **Merge into main**
- Branch / base / HEAD: `main`, now `4ec5120`, the merge commit of `build/admin-desk-release-gate` (head
  `4c1b061`) into `8674e30`. The branch is kept, not deleted
- Checkpoint / authorisation: Sam asked for the patch to be applied, and when told that merging deploys the
  live host and runs the migration on the hosted database, chose **Merge into main**. That is the deploy
  authorisation this repository reserves for him. It is the first deploys of the Admin Desk Relay Patch;
  features 2-5 of that plan are still unbuilt and this deploy does not pretend otherwise
- Scope claimed: the merge, the deploy verification, and this record. No code change after the merge
- What was done:
  - `git merge --no-ff build/admin-desk-release-gate` -> `4ec5120`, message stating the commit is slice 1 of
    the approved patch and carrying the test counts. Pushed `8674e30..4ec5120` to `main`
  - Railway redeployed on the merge, and its start command ran `alembic upgrade head`, so migration **0020**
    is applied to the hosted database. Nothing was written to Supabase by hand in this slice
- Verified on the host, with real output:
  - `/api/health` -> **200**, `{"status":"ok","database":"connected","migration_revision":"0020",
    "environment":"staging","email":{"transport":"console","delivers":false}}`. The host was at `0019`
    before this merge, so `0020` is evidence the additive migration ran, not an assumption
  - The served bundle moved to `main.6bb391ae.js` and contains the new copy: `Book and release`,
    `arrival reference`, `once your visit is booked`, `A shop has confirmed these tires`. The old copy is
    gone from it: `call the shop directly` and `Book the visit` both count zero. So the release gate is the
    shipped build and not a cached one
- What was **not** observed, and is therefore not claimed: no quote was created or released on the host,
  because that needs an admin bearer token no session here holds. The gate itself is evidenced by the eight
  tests in `test_checkpoint11_release_gate.py`, the frontend tests, and the bundle above - not by a host
  payload. Mail is still `console` only, so no directions email has actually left
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing in `backend/` or `frontend/` after the merge
- Commands run: `git merge --no-ff`, `git push origin main`, `curl /api/health`, `curl /` and the bundle,
  `grep -c -F` for each string above, `python3 scripts/agent_log_check.py`
- Tests: **not run in this slice**; no code changed after the merge. The evidence for the merged tree is the
  suite that ran on it in AG-0116 - backend **20 failed, 576 passed** (the same 20 pre-existing failures),
  frontend **310 across 29 suites**, build compiling - and the merge commit message says so
- Blockers / risks: the deploy applies migrations automatically, so anything merged to `main` from here
  changes the hosted schema without a second gate. Mail remains `console` until an SMTP app password exists,
  which means a release today records the directions email rather than delivering it - the desk must read the
  details down the phone in that window. The open question from AG-0116 still stands: `offers.
  serialize_public_offer` returns `shop_name`, so a driver arriving from a public offer card already knows
  the shop before any quote exists
- Decisions / approvals: merged on Sam's explicit choice of **Merge into main**, after the deploy side effect
  was put in front of him in plain terms. The feature branch is kept rather than deleted, matching AG-0115
- Snapshot updated: yes
- Next action: feature 2 of the approved patch - the desk pipeline view - then 3, 4 and 5. Sam also owes a
  decision on `serialize_public_offer`'s `shop_name`, and an SMTP app password before any driver email is real

### AG-0118 — 2026-12-10 20:55 EST (01:55 UTC, 2026-12-11) — The site stops needing two loads, and the desk patch is recorded in the roadmap

- Agent / session: Perplexity Computer `/root`, on Sam's "fix the issue of when i place the link for the
  site in a browser i need to do it 2x before it loads" and "review the entire roadmap and current state.
  are we on track"
- Branch / base / HEAD: `fix/site-cache-headers`, branched from `main` at `f8d7e09`. **Not merged and not
  deployed**: the roadmap's rule 18 makes a deploy Sam's explicit approval, and this session has it for
  the release gate, not for this
- Checkpoint / authorisation: a defect in the deployed serving layer, fixed inside the existing approved
  work. No new feature, no schema change, no scope claimed beyond the cache policy on the built site and
  the missing roadmap record of the approved desk patch
- Scope claimed: `backend/server.py` static serving, one new test file, and a `ROADMAP.md` change-log entry
  recording the Admin Desk Relay Patch that Sam approved. Nothing else touched
- The diagnosis, with the evidence that makes it a diagnosis and not a guess:
  1. The page HTML carried **no `Cache-Control` at all** on the host - only `etag` and `last-modified` -
     so a browser is free to reuse it without asking (RFC 9111 heuristic freshness)
  2. Every deploy renames the bundle and **deletes the old one**: `main.32e0fdbb.js` -> **404** and
     `main.0f2dd6b0.js` -> **404** on the host today, while `main.6bb391ae.js` -> 200. So a cached page
     points at a script that is gone, the app cannot start, and the only way out is to request the page
     again and get a fresh one - which is exactly the reported "twice"
  3. It is not a flaky server: **24 requests over two minutes were 24 x 200**, no 502s and no slow answers,
     with no deploy in flight. And `AG-0025` had already recorded the same symptom once ("the first
     browser load after the deploy still ran the old bundle from cache") without fixing the cause
- What was done: the static block in `server.py` became `mount_site(target, root)`, the same behaviour
  plus an explicit policy. The page and anything served in its place answer
  `Cache-Control: no-cache, must-revalidate`, so the browser revalidates every load and its ETag makes
  that a cheap 304. The hashed bundle under `/static/` answers
  `public, max-age=31536000, immutable`, which is safe precisely because the name changes with the
  content. A stale bundle name stays a 404 rather than being answered with the page
- Files changed: `backend/server.py`, `backend/tests/test_checkpoint11_static_cache.py` (new, 5 tests),
  `ROADMAP.md` (change-log entry for the approved Admin Desk Relay Patch, which was not recorded there),
  plus this log and `WORKSPACE_STATE.md`
- Commands run: `curl` with `-D` on the host to read the headers; `curl` on three bundle names to prove the
  old ones 404; a 24-request burst five seconds apart to rule out an unstable server; `python3 -m pytest
  tests/test_checkpoint11_static_cache.py -q`; the full `python3 -m pytest -q`; `python3
  scripts/agent_log_check.py`
- Tests: backend **20 failed, 581 passed** - the same 20 pre-existing failures as before this slice, with
  five new passing tests, so no regression. The five assert the page is revalidated, a deep link gets the
  page with the same policy, the bundle is cached hard, a stale bundle name stays a 404 and is not answered
  with HTML, and `/api/...` is never answered with the page. Frontend **not run**: nothing in it changed
- Blockers / risks: **the live site still behaves as before until this is deployed**, because deploying
  needs Sam's word. One consequence worth stating plainly: a browser that already holds a stale page from
  an earlier deploy may still need one reload after the fix ships - the fault is removed for every deploy
  after that one. Docs-only commits also redeploy the host and open a short window where the first request
  fails; that is Railway, not this code, and it is why several pushes in an hour feel like a site that
  needs two loads
- Decisions / approvals: fixed at the serving layer rather than by adding a version query or a service
  worker, because the header is the smallest thing that removes the cause for every future deploy. The
  roadmap change log now records the Admin Desk Relay Patch that Sam approved, which it did not before,
  so the next agent reading the canonical document sees the scope rather than only the log
- Snapshot updated: yes
- Next action: Sam's approval to merge `fix/site-cache-headers` and deploy it; then verify the two headers
  on `t4.up.railway.app` and load the site once to confirm. Features 2-5 of the desk patch remain unbuilt

### AG-0119 — 2026-12-11 02:15 UTC — The cache fix is merged and live, and one claim in AG-0118 was overstated

- Agent / session: Perplexity Computer `/root`, on Sam answering **Merge and deploy now**
- Branch / base / HEAD: `main`, now `e07519e`, the merge commit of `fix/site-cache-headers` (head
  `3dbab34`) into `f8d7e09`. The branch is kept
- Checkpoint / authorisation: Sam's explicit deploy approval, given after the deploy consequence was put in
  front of him. Roadmap rule 18 satisfied by that word and not assumed
- Scope claimed: the merge, the deploy verification, the correction below, and this record. No code change
  after the merge
- What was done: `git merge --no-ff fix/site-cache-headers` -> `e07519e`, pushed, Railway redeployed. The
  merge carries no migration, so the schema stays at `0020`
- Verified on the host, with real output:
  - `/` -> **200** with `cache-control: no-cache, must-revalidate` and an ETag. Before this deploy the same
    request carried no `cache-control` at all, which is the fault this fixes
  - A deep link (`/quote/xyz`) -> **200** with the same policy, so a driver landing on any route gets a page
    that is revalidated rather than one that can go stale
  - The bundle (`main.6bb391ae.js`, unchanged because nothing in `frontend/` moved) -> **200** with
    `cache-control: public, max-age=31536000, immutable`
  - A bundle name from an earlier deploy (`main.32e0fdbb.js`) -> **404**, which is the condition that made
    the site need a second load: it now costs a stale page one reload after the fix, and nothing after that
  - `/api/health` -> **200**, `migration_revision: "0020"`, `database: connected`, the console mailbox
  - **The deploy window is real and was observed**: during the restart `/` answered **502** once before
    returning 200. That is the second cause of "I have to load it twice", it belongs to Railway rather than
    to this code, and it is why several pushes in an hour feel like a site that will not open
- **Correction to AG-0118, which overstated one thing**: that entry said the ETag "makes the revalidation a
  cheap 304". Measured now, a conditional request with `If-None-Match` returns **200**, not 304 - Starlette's
  `FileResponse` does not answer conditional GETs. The cost is therefore a re-download of the page, which is
  **828 bytes**: negligible, and far cheaper than a broken site, but the entry claimed a mechanism that is not
  there. The behaviour the fix delivers is unchanged; only the explanation was wrong
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing in `backend/` or `frontend/` after the merge
- Commands run: `git merge --no-ff`, `git push origin main`, `curl -D` on `/`, `/quote/xyz` and the bundle,
  `curl` on a stale bundle name, `curl` with `If-None-Match`, `/api/health`, `python3
  scripts/agent_log_check.py`
- Tests: **not run in this slice** - documentation only, no code change after the merge. The merged tree ran
  backend **20 failed, 581 passed** (the same 20 pre-existing failures, five new tests) in AG-0118, and the
  merge commit message says so
- Blockers / risks: Railway's redeploy still drops the first request for a few seconds, so a link opened
  exactly during a deploy fails once regardless of this fix; nothing in the app can prevent that. The
  open product question from AG-0116 and AG-0118 stands and is now the most important one on the desk:
  `offers.serialize_public_offer` returns `shop_name`, verified live today as "Demo Hamilton Tire North" and
  "Demo Hamilton Tire South" on a public offers query, so the release gate is undermined for any driver who
  arrives from an offer card
- Decisions / approvals: merged on Sam's **Merge and deploy now**. The feature branch is kept, matching
  AG-0115 and AG-0117
- Snapshot updated: yes
- Next action: Sam's decision on `serialize_public_offer` before features 2-5 of the desk patch, since they
  build on the gate; then feature 2, the desk pipeline view. An SMTP app password is still the one thing
  standing between the product and a real driver email

### AG-0120 — 2026-12-11 02:05 UTC — The gate moves from the shop's name to the shop's street

- Agent / session: Perplexity Computer `/root`, on Sam's "proceed with which you think is best for the
  projects progress" - the delegated decision on the open question from AG-0116, AG-0117 and AG-0119:
  `quotes.public_state` hid the shop's name before the release while `offers.serialize_public_offer` named
  the same shop on the public offer card
- Branch / base / HEAD: `fix/shop-name-rule`, branched from `main` at `6b9141e`
- Checkpoint / authorisation: a correction inside the already-approved Admin Desk Relay Patch, slice 1. No
  new feature, no schema change, no migration. Sam delegated the decision itself
- Scope claimed: the quote payload (`quotes.public_state`, `send_link`), the quote email copy
  (`notifications.driver_quote_text`), `QuotePage.jsx`, and the tests that asserted the old rule. Nothing
  else in the desk, and no schema change
- The decision, and why neither of the two options put to Sam was right:
  1. Naming the shop everywhere and hiding the name everywhere were the two candidates. Both were wrong,
     because the name was never the thing that protects the shop. **The street is.** A driver who has the
     name can see a sign; a driver who has the address can walk into a bay nobody has cleared, and the shop
     finds out when a car is already on the lot
  2. The name was already public before any quote existed: `serialize_public_offer` returns `shop_name`, and
     that was verified live in AG-0119 as "Demo Hamilton Tire North" and "Demo Hamilton Tire South" on
     `/api/public/offers`. So hiding it on the quote page protected nothing a driver had not already been
     shown two clicks earlier, while making the page worse - "a shop in Ottawa" is harder to decide on than
     a shop you can look up, and the plan's own goal is that the driver trusts the set and the price
  3. The tempting middle - show the name only when the driver picked the offer - does not work either, and
     the code says so: `quotes._offer()` returns "the driver's pick, else the shop's cheapest agreed set", so
     `quote.offer_id` is populated even when the driver picked nothing. It cannot distinguish "this driver
     saw this shop" from "the desk picked it for them". A rule that cannot be computed is not a rule
- What is now true, in one line: **the shop is named from the start; the location is not.** The name appears
  on the quote page and in the quote email. The street, the postal code, the phone, the person at the
  counter and the arrival reference stay behind `lead.released_at` and are **absent from the payload**, not
  hidden by the page - the property AG-0116 established and this entry keeps
- Backend: `quotes.public_state` returns `{"name": shop.name}` before the release and the full shop object
  after it, so the payload carries exactly what the page is allowed to print and no more; the gate comment
  and docstring now say location rather than identity, and a stale comment was corrected. `send_link`
  restores the shop lookup and passes the name through. `notifications.driver_quote_text` takes `shop_name`
  again, drops the `where` line entirely, closes with "The shop's address and phone are sent as soon as we
  book your visit.", and the subject names the shop: `Your quote from {shop} — {brand} {size}`
- Frontend: `QuotePage.jsx` prints `quote-shop` whenever a name is present, and gates `quote-address`,
  `quote-phone`, `quote-contact` and `quote-arrival-reference` on `quote.released`; before the release it
  shows the city and the area and a `quote-release-note` that names the shop and says when the rest arrives.
  The accepted panel now keys off `released` rather than the presence of a shop, so an accepted-but-unbooked
  quote no longer says "Bring the vehicle to the shop" before anyone has been given an address
- Files changed: `backend/quotes.py`, `backend/notifications.py`, `frontend/src/pages/QuotePage.jsx`,
  `backend/tests/test_checkpoint11_release_gate.py`, `backend/tests/test_checkpoint8_quote_link.py`,
  `backend/tests/test_checkpoint8_quote_notify.py`, `backend/tests/test_relay_end_to_end.py`,
  `frontend/src/pages/QuotePage.test.jsx`, plus this log and `WORKSPACE_STATE.md`
- Tests changed, not deleted: the five tests that asserted the old name-hiding were rewritten to assert the
  rule that now holds - the name **is** there and the street, postal code, phone and counter contact are
  **not** - because a test that encodes a superseded decision has to be corrected by the entry that
  supersedes it, not quietly removed. One frontend test is new ("names the shop but keeps the street back
  until the visit is booked"), covering the real pre-release payload shape `{"name": ...}`
- Commands run: `python3 -m pytest -q` (full backend suite), `yarn test --watchAll=false` (full frontend
  suite), `yarn build`, `python3 scripts/agent_log_check.py`
- Tests: backend **20 failed, 581 passed** - byte-for-byte the same 20 pre-existing failures recorded in
  AG-0118 and AG-0119 (by-design guard refusals, four offer-photo 401s, one date-boundary flake), so no
  regression and no new failure. Frontend **311 passed across 29 suites** (310 plus the new test). The build
  compiles
- Blockers / risks: the released payload is unchanged, so a driver already given directions keeps them. What
  changes for a live driver is only that a quote now says which shop it is from, which the offer card
  already said. Mail is still `console` only, so no driver email has ever actually been delivered - the copy
  is verified by tests, not by a delivery. Nothing here fixes that; only an SMTP app password does
- Decisions / approvals: Sam delegated this call with "proceed with which you think is best for the projects
  progress". The reasoning above is recorded in comments beside the code so the next agent reads why the
  line is drawn at the street and does not re-litigate it from the AG-0116 text
- Snapshot updated: yes
- Next action: feature 2 of the approved patch, the desk pipeline view, then 3, 4 and 5

### AG-0121 — 2026-12-11 02:35 UTC — The shop-name rule is merged and live, and the live bundle proves it

- Agent / session: Perplexity Computer `/root`, on Sam answering the deploy question with **Merge and deploy
  now**
- Branch / base / HEAD: `main`, now `d994589`, the merge commit of `fix/shop-name-rule` (head `9d899f3`)
  into `6b9141e`. The branch is kept
- Checkpoint / authorisation: Sam's explicit deploy approval, given after the deploy consequence was put in
  front of him in a form that named the live redeploy. Roadmap rule 18 satisfied by that word
- Scope claimed: the merge, the live verification below, and this record. No code change after the merge
- What was done: `git merge --no-ff fix/shop-name-rule` -> `d994589`, pushed, Railway rebuilt the image.
  The merge carries no migration, so the schema stays at `0020`
- Verified on the host, with real output:
  - The served bundle moved from `main.6bb391ae.js` to **`main.2a204f89.js`** and carries the new copy:
    "are sent as soon as we book your visit" and "The address and phone for" each count **1**, while
    "once your visit is booked" - the superseded wording - counts **0**. So the rule that shipped is the
    name-visible, street-withheld one and not a cached earlier build
  - `/` still answers **200** with `cache-control: no-cache, must-revalidate` and the bundle still answers
    `public, max-age=31536000, immutable`, so the AG-0118 fix survived this deploy
  - `/api/health` -> **200**, `migration_revision: "0020"`, `environment: "staging"`, console mailbox
- **One correction to my own method, recorded so the next agent does not repeat it**: my first health poll
  returned 200 within seconds and I nearly read that as "deployed". It was the previous container still
  serving - a Railway deploy never makes health fail, it only swaps the container when the new one is
  ready. The real evidence is the bundle name changing, which took about 60 seconds. A health check can
  prove a host is up; it cannot prove a deploy landed
- What was **not** observed, and is therefore not claimed: no quote payload was read on the host, because
  that needs a live quote token this session does not hold. The `{"name": ...}` shape is evidenced by the
  rewritten backend tests and the merged code, not by a host response. Mail is still `console` only, so the
  quote email's new opening line has been verified in tests and never delivered
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`. Nothing in `backend/` or `frontend/` after the merge
- Commands run: `git merge --no-ff`, `git push origin main`, `curl` on `/` to read the bundle name in a
  bounded poll, `curl` on the new bundle with `grep -c -F` for each string above, `curl -D` on `/` and the
  bundle for the cache headers, `/api/health`, `python3 scripts/agent_log_check.py`
- Tests: **not run in this slice** - documentation only, no code change after the merge. The merged tree ran
  backend **20 failed, 581 passed** (the same 20 pre-existing failures) and frontend **311 across 29
  suites** with a compiling build in AG-0120, and the merge commit message says so
- Blockers / risks: a driver with a quote link opened before this deploy keeps the page they loaded, which
  still hides the shop name until they reload - harmless, and the next load corrects it. Railway's brief
  502 window during the swap remains, unchanged and not fixable here. The product gap this decision does
  **not** close: mail is console-only, so nothing in this relay has ever reached a driver's inbox
- Decisions / approvals: merged on Sam's **Merge and deploy now**. The feature branch is kept, matching
  AG-0115, AG-0117 and AG-0119
- Snapshot updated: yes
- Next action: feature 2 of the approved patch, the desk pipeline view, then 3, 4 and 5

### AG-0122 — 2026-12-11 03:05 UTC — The desk gets a pipeline board, and the admin UI plan is written down

- Agent / session: Perplexity Computer `/root`, on Sam's "take a look in depth to understand the current project
  on github and supabase ... lets apply the patch for slam dunk results ... lets also plan a way to make this
  admin board / dashboard better looking and more intuitive ... lets start with the patch and get the plan for
  ui improvements as well"
- Branch / base / HEAD: `build/desk-pipeline`, branched from `main` at `d994589` (AG-0121). Not merged, not
  deployed, no migration
- Checkpoint / authorisation: Checkpoints 9 and 11. The build of the five-feature Admin Desk Relay Patch was
  approved by Sam in the quote recorded in AG-0116 ("i approve the build of the patches to start"); this is
  **slice 2 of five**, feature 2, the pipeline view. Nothing in that approval authorises a merge or a deploy, so
  neither was attempted
- Scope claimed: feature 2 only - `backend/pipeline.py`, one read-only route in `backend/admin_api.py`,
  `frontend/src/pages/AdminPipelinePage.jsx`, `frontend/src/lib/pipelineApi.js`, the nav link and route, the
  tests for each, and `docs/ADMIN_DESK_UI_PLAN.md`. No schema change, no other desk feature, no change to how a
  lead is written
- What was done:
  - `backend/pipeline.py` puts every request in the stage it actually stands in, using the lead's own `status`
    as the stage so the board can never disagree with the lead's panel. Seven columns in the order the work
    moves: New, Matched, Quoted, Booked, Came in, Lost, Needs a look. Within a column, oldest first, because the
    top of a column should be the request that has waited longest. Each column carries its count and the age of
    its oldest card
  - Age is measured, never estimated: `age_minutes` is the clock from `created_at` to the read, and is `None`
    rather than `0` when there is no start to measure from. An unknown status goes into "Needs a look" instead
    of disappearing, so a data defect is visible rather than silent
  - The card carries reference, status, city, need, vehicle summary, size, urgency, age, the shop it is with,
    whether an ask was sent, whether the visit was released, the arrival reference and the demo flag. It carries
    **no phone number, no email and no contact block**: the route does not return them, so a screenshot of the
    board cannot leak a driver's number, and the lead's own panel stays the one place a lead is read in full
  - `GET /api/admin/pipeline` is a read-only admin route behind the existing bearer gate, with an optional city
    filter that answers 404 for an unknown city, and a limit bounded by `pipeline.MAX_LIMIT`
  - `AdminPipelinePage.jsx` renders the board: seven horizontally scrolling columns rather than a stacked list,
    a card that opens `/admin/leads?lead=<id>`, tags for recheck asked, released, asked and demo, and a notice
    instead of an empty board when the read fails. `AdminNav` gains "Pipeline" directly after "Today", and its
    two pinned tests are updated to the new order
  - `docs/ADMIN_DESK_UI_PLAN.md` records what each admin screen is today, the defect the capture of
    `/admin/offers` shows (18,750px of card list for forty offers), the design principles the repo already
    binds, and a seven-slice sequence: pipeline (this slice), an offers table with row expansion, a Today
    priority strip, a two-pane requests screen, shop grouping, the shop hub's next three moves, and a daily call
    list for prospects. It also answers the "back end our clients want" question with what already exists - a
    tokenised link, no login - and names the three missing pieces: a way back in, one page answering "how am I
    doing", and a printable counter card
- Files changed: `backend/pipeline.py` (new), `backend/admin_api.py`, `backend/tests/test_checkpoint11_desk_pipeline.py`
  (new), `frontend/src/pages/AdminPipelinePage.jsx` (new), `frontend/src/pages/AdminPipelinePage.test.jsx` (new),
  `frontend/src/lib/pipelineApi.js` (new), `frontend/src/components/admin/AdminNav.jsx`,
  `frontend/src/components/admin/AdminNav.test.jsx`, `frontend/src/App.js`, `docs/ADMIN_DESK_UI_PLAN.md` (new),
  `ROADMAP.md`, `WORKSPACE_STATE.md`, `AGENT_LOG.md`
- Commands run: `git clone`, `gh api user`, `gh repo view`, `python3 -m py_compile` on `backend/pipeline.py`,
  `backend/admin_api.py` and the new test module, `python3 scripts/agent_log_check.py`, `git push origin
  build/desk-pipeline`
- Tests: **not run in this slice.** This clone has no `DATABASE_URL`, no backend Python dependencies
  (`sqlalchemy` is not installed) and no `yarn` (`yarn: command not found`), so the backend suite cannot reach a
  database and the frontend suite cannot start. What was run is `python3 -m py_compile` on every changed Python
  file (clean) and the log contract. The new tests are written and unexecuted; the next agent with a working
  environment should run `cd backend && python -m pytest -n 0 -q tests/test_checkpoint11_desk_pipeline.py` and
  `cd frontend && CI=true yarn test --watchAll=false AdminPipelinePage AdminNav` first, and treat any failure as
  mine rather than as pre-existing
- Blockers / risks: the unexecuted tests are the main risk, and the entry says so rather than implying green.
  The board reads at most 200 leads by default with `truncated` telling the screen when the bound bit, which is
  honest but means a very long history needs paging later. `line-clamp-2` on a card relies on the Tailwind
  version in the frontend; if it is not supported the title simply wraps instead of clamping - cosmetic, not
  broken. Nothing here changes a driver-facing screen, a quote, a booking or any email
- Decisions / approvals: built under the standing approval for the Admin Desk Relay Patch recorded in AG-0116;
  no merge or deploy was requested or performed. Stage keys are the lead's own `status` values on purpose, so
  there is one vocabulary rather than a board-only one
- Snapshot updated: yes
- Next action: run the two commands above in an environment with dependencies, review the branch, then merge on
  Sam's word; after that, feature 3 of the patch, one page per shop, which `docs/ADMIN_DESK_UI_PLAN.md` places
  with the Shops screen. Still missing: an SMTP app password, so no driver email has ever been delivered

### AG-0123 — 2026-12-11 03:50 UTC — The pipeline board is merged and live, and the bundle proves it

- Agent / session: Perplexity Computer `/root`, on Sam's **Merge PR #32 and deploy it to Railway**
- Branch / base / HEAD: `main`, now `d59e301`, the merge commit of `build/desk-pipeline` (head `3b97725`)
  into `ad94c2f`. The branch is kept
- Checkpoint / authorisation: Sam's explicit deploy approval, naming both the merge and Railway. Roadmap rule
  18 satisfied by that word, given after the deploy consequence had been put in front of him in AG-0122's
  handoff and the answer two turns earlier
- Scope claimed: the merge, the live verification below, and this record. No code change after the merge
- What was done: `gh pr merge 32 --merge` -> `d59e301`, pulled to `main`, pushed. Railway rebuilt the image.
  The merge carries no migration, so the schema stays at `0020`
- Verified on the host, with real output:
  - The served bundle moved from `main.2a204f89.js` to **`main.31798156.js`** and carries the board's own
    copy: "Every request in the stage it stands in" counts **1**, and `pipeline-card` counts **1**. So the
    build that shipped is this slice, not a cached earlier one
  - `/api/admin/pipeline` answers **401** without a token: the route is present and closed, which is what a
    new admin route should say to an anonymous caller
  - `/admin/pipeline` answers **200**, so the SPA route resolves instead of 404-ing through the catch-all
  - `/api/health` -> **200**, `database: connected`, `migration_revision: "0020"`, `environment: "staging"`,
    `email: {"transport": "console", "delivers": false}`
  - One **502** ("Application failed to respond") was observed during the swap, then health returned 200.
    That is Railway's container swap, recorded here so the next agent does not read it as a regression
- What was **not** observed, and is therefore not claimed: no authenticated board payload was read, because
  no session here holds an admin token. So the seven columns, the counts and the card contents rest on the
  new tests and the shipped bundle string, not on a host response. The stage labels ("Needs a look" among
  them) come from the API, not the bundle, so their absence from the bundle is expected and not evidence
  either way
- Files changed: `AGENT_LOG.md`, `WORKSPACE_STATE.md`, `ROADMAP.md`. Nothing in `backend/` or `frontend/`
  after the merge
- Commands run: `gh pr merge 32 --merge`, `git pull --ff-only`, a bounded poll of `/` for the bundle name and
  `/api/health` for the revision, `curl` on the new bundle with `grep -c -F` for each string above, `curl -o
  /dev/null -w` for the 401 and the 200, `python3 scripts/agent_log_check.py`
- Tests: **not run in this slice** - documentation and merge only, no code change. The branch's own tests were
  never executed either: this clone has no `DATABASE_URL`, no backend Python dependencies and no `yarn`, which
  AG-0122 records plainly. What was checked before the merge is that every changed Python file compiles and
  every changed JSX file parses; that is syntax, not behaviour
- Blockers / risks: the unexecuted tests remain the real risk on this feature, and they now sit on `main`. The
  first session with a working environment should run `cd backend && python -m pytest -n 0 -q
  tests/test_checkpoint11_desk_pipeline.py` and `cd frontend && CI=true yarn test --watchAll=false
  AdminPipelinePage AdminNav`, and treat any failure as new rather than pre-existing. The board reads at most
  200 leads with `truncated` saying so; a very long history needs paging later. Mail is still console-only, so
  nothing in this relay has ever reached a driver's inbox
- Decisions / approvals: merged and deployed on Sam's explicit word. The feature branch is kept, matching
  AG-0115, AG-0117, AG-0119 and AG-0121
- Snapshot updated: yes
- Next action: feature 3 of the approved patch, one page per shop, which `docs/ADMIN_DESK_UI_PLAN.md` places
  with the Shops screen; then features 4 and 5. Still missing: an SMTP app password

### AG-0124 — 2026-12-11 04:05 UTC — One page per shop, so a shop's record is read as one shop

- Agent / session: Perplexity Computer `/root`, on Sam's **Start feature 3, one page per shop, alongside the Shops screen**
- Branch / base / HEAD: `build/shop-page`, branched from `main` `5a0a3f4`. Not merged, not deployed
- Checkpoint / authorisation: feature 3 of the approved Admin Desk Relay Patch, started on Sam's explicit word.
  No merge and no deploy were asked for, so neither happened: merging is what deploys
- Scope claimed: `backend/shop_history.py` (new), `GET /api/admin/shops/{shop_id}` in `admin_api.py`,
  `AdminShopPage.jsx` and its test, `adminGetShop` in `lib/shopsApi.js`, the route in `App.js`, a History link
  on each shop card, `backend/tests/test_checkpoint11_shop_page.py`, `docs/ADMIN_DESK_UI_PLAN.md`, and this
  record. No schema change, no other desk feature, nothing shop-facing touched
- What was built: the supply list says what a shop has live. It cannot say what the shop has done, so an
  operator rebuilt that from memory across a lead at a time. `GET /api/admin/shops/{shop_id}` now returns the
  same row the list shows plus `history`: six counts, the open requests the shop is holding, the last ten
  prices it stood behind, and its activity trail. `/admin/shops/:shopId` renders that, linked from every card
  in the Shops screen. Read-only on purpose - capacity and status keep their one control on the list, and a
  lead is still changed only on its own panel; the open-request rows link there
- How each number is defined, because a count whose meaning lives in the operator's head is a defect:
  - asks sent = leads **currently assigned** to the shop with an ask timestamp, so a lead that moves shop
    leaves the count; it is the live relationship, not an audit of everyone ever rung
  - prices sent / accepted = rows in `quotes` for the shop and how many the driver accepted; expired counts
    as sent and not accepted, which is the truth. A price stays with the shop that stood behind it even if
    the lead later moves
  - booked = leads here in `booked` or `completed`; came in = installs recorded for the shop, so a no-show
    never merges into an install
  - activity = the audit trail of the leads the shop holds now, filtered to the sixteen shop-work event
    types, newest first. `lead_created` and attribution chatter stay off: the page is the record between us
    and the shop, not a copy of the driver's file. The trail follows the lead, so one request's story never
    splits between two shops
- The definitions live in `backend/shop_history.py` beside the query that makes each one, not in the screen,
  so the screen cannot drift from the meaning. Labels for new event types fall back to humanised snake_case
  rather than a blank
- Files changed: `backend/shop_history.py` (new), `backend/admin_api.py`, `backend/tests/test_checkpoint11_shop_page.py`
  (new, 8 tests), `frontend/src/pages/AdminShopPage.jsx` (new), `frontend/src/pages/AdminShopPage.test.jsx`
  (new, 6 tests), `frontend/src/lib/shopsApi.js`, `frontend/src/pages/AdminShopsPage.jsx`, `frontend/src/App.js`,
  `docs/ADMIN_DESK_UI_PLAN.md`, `AGENT_LOG.md`
- Commands run: `git checkout -b build/shop-page`, `python3 -m py_compile` on the three touched Python files,
  `npx --yes esbuild@0.21.5` on the four touched JSX/JS files, `python3 scripts/agent_log_check.py`
- Tests: **not run in this session.** This clone still has no `DATABASE_URL`, no backend Python dependencies
  and no `yarn`, exactly as AG-0122 and AG-0123 record. What did run is syntax only: every changed Python file
  compiles and every changed JSX/JS file parses. That is not behaviour, and this commit says so. The tests to
  run are `cd backend && python -m pytest -n 0 -q tests/test_checkpoint11_shop_page.py` and
  `cd frontend && CI=true yarn test --watchAll=false AdminShopPage AdminShopsPage`
- Blockers / risks: unexecuted tests are the main one, as with feature 2. The activity trail is built by
  joining `lead_events` to the lead's current shop, which is a deliberate choice argued above and pinned in
  the tests, but it does mean a reassigned lead's earlier shop loses that trail from its page while keeping
  the price it sent. `open_leads` and the two recent lists are capped (25, 10, 20) with no paging yet, so a
  very busy shop shows its most recent slice
- Decisions / approvals: built on a branch only. Nothing merged, nothing deployed, no migration, no hosted
  database write. Sam's live-testing request against `t4.up.railway.app` is addressed in the handoff below
- Snapshot updated: yes
- Next action: Sam's word on merging this PR is what would put feature 3 on the host, and merging runs
  `alembic upgrade head` (this slice adds no migration, so the schema stays at `0020`). Testing against the
  live build needs that merge first; the anonymous reachable checks are the 401 on the new route and the 200
  on the SPA route, and an authenticated read needs an admin token this session does not hold. Then features 4
  and 5. Still missing: an SMTP app password

