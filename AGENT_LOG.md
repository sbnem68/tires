# Agent Log

**This file is the required coordination log for every agent that touches this repository.**
Reading it is the first action of any session; appending to it is the last action. An agent that
starts work without a claim here, or finishes without an entry here, has broken the handoff contract.

Purpose: keep the build current and prevent duplicated work. Two agents must never build the same
thing twice, and no agent should have to guess what the previous one did.

Related documents (read alongside this file):

| Document | Role |
|---|---|
| `AGENTS.md` | Entry point: the read/claim/work/log protocol in order |
| `WORKSPACE_STATE.md` | Snapshot of environment, branch, approvals, blockers |
| `AGENT_PROGRESS.md` | Narrative history of completed checkpoint work (long form) |
| `CHECKPOINTS.md` | Checkpoint scope, acceptance criteria, approval gates |
| `ROADMAP.md` | Canonical build plan and change log |
| `plan.md` | Checkpoint checklist and closed decisions |

If this log and any other document disagree, **this log wins for "what is happening right now"** and
`ROADMAP.md` wins for "what is planned". Correct the stale document in the same commit.

---

## Rules

1. **Read before you start.** Read `AGENTS.md`, this file's Status Snapshot and Active Claims, then
   `WORKSPACE_STATE.md` and `CHECKPOINTS.md`. Check recent commits (`git log --oneline -15`).
2. **Claim before you build.** Add a row to Active Claims naming the exact scope you are taking.
   If another agent holds a conflicting claim, do not duplicate it: message Sam, or take a
   non-overlapping slice and say so in your entry.
3. **One entry per interaction.** Any session that reads the repo with intent to act, changes a file,
   runs tests, deploys, or makes a decision must append an entry — even a session that only
   investigated and changed nothing.
4. **Append only.** Never edit or delete a previous entry. Correct mistakes by appending a new entry
   that supersedes the old one and names its ID. The only editable regions are the Status Snapshot,
   the Active Claims table, and this Rules section.
5. **Update the snapshot.** Every entry refreshes the Status Snapshot (branch, HEAD, test state,
   approval state, next action) so the next agent reads one block instead of the whole history.
6. **Record real state, not intentions.** Every entry states what was actually run and what actually
   passed or failed, including by-design failures. "Tests pass" without a command and a count is not
   an entry.
7. **Log the gate.** State which checkpoint you are in, whether it is approved, and what you were
   authorised to do. If authorisation is unclear, stop and ask Sam.
8. **Push the log with the work.** The log entry is committed and pushed in the same push as the work
   it describes, never later. See the standing instruction in `AGENT_PROGRESS.md`.
9. **Keep secrets out.** Never write tokens, connection strings, passwords, or customer contact data
   in this file.
10. **Numbers are sequential.** Take the next `AG-####` after the highest existing entry. Do not
    renumber.

Validate the file before pushing:

```bash
python3 scripts/agent_log_check.py
```

---

## Status Snapshot

Updated by the most recent entry. Keep to one screen.

- Updated (UTC): 2026-12-08 by AG-0002
- Branch / HEAD: `main`, based on `fb5666f`, this entry's commit on top
- Checkpoint status: CP0, CP1 approved; CP2 approved for development only; CP3-CP6 approved
  2026-12-08; CP7 built and verified 2026-12-08, awaiting approval (authorised to build by Sam)
- Test state (local, last full run): frontend 64 of 64 (6 suites); backend 98 pass / 14 by-design
  failures on the three-city seed plus demo offers (13 full-28-city directory tests, 1 staging
  architecture endpoint test); production build compiles
- Deployment: the Railway preview serves the frontend but has no working database - `/api/health` is
  503 "Database unavailable or not migrated" and `/api/public/locations` is 500
- Approved next action: Sam approves CP7; CP8 only after that. Separately, fix the preview database
- Blocked: live `DATABASE_URL` on Railway; Wheel-Size domain authorisation; real partner offer data
- Working rule: push every completed, tested change immediately

## Active Claims

Add one row when you start; delete your row only when your entry is pushed. Stale rows older than
24 hours may be released by any agent that records doing so.

| Claim | Agent / session | Scope (files, checkpoint, area) | Branch | Started (UTC) | Status |
|---|---|---|---|---|---|
| — | — | No active claims | — | — | — |

---

## Entries

Append new entries at the bottom, oldest first. Copy this template verbatim and fill every field;
write `none` rather than leaving a field blank.

```markdown
### AG-0000 — 2026-01-01 00:00 UTC — <one-line objective>

- Agent / session: <name, model or tool, and how it was invoked>
- Branch / base / HEAD: <branch> from <base sha>, ended at <sha>
- Checkpoint / authorisation: <checkpoint and what Sam approved; or "documentation only">
- Scope claimed: <what you reserved; what you deliberately left alone>
- Files changed: <paths, or "none">
- Commands run: <commands and the result of each>
- Tests: <suite, count, pass/fail, and which failures are by design>
- Decisions / approvals: <what was decided, and by whom>
- Blockers / risks: <what stopped you, what the next agent must watch>
- Next action: <the single next thing>
- Snapshot updated: yes
```

### AG-0001 — 2026-12-09 03:05 UTC — Establish the required agent interaction log

- Agent / session: Perplexity Computer (`/root`), invoked from the Perplexity thread; GitHub CLI in a
  cloud sandbox, repository cloned to a scratch directory
- Branch / base / HEAD: `main` from `371c11f`, ended at the commit that added this log
- Checkpoint / authorisation: documentation and coordination only. No checkpoint work, no code changes
  to application behaviour, no deployment. Sam asked that takeover agents be kept current through a
  log that must be updated on every interaction, and asked for a check of the repository's current
  state
- Scope claimed: repository coordination documents and one check script. Left all application code,
  migrations, seeds, tests and Railway settings untouched
- Files changed: `AGENT_LOG.md` (new), `AGENTS.md` (new), `scripts/agent_log_check.py` (new),
  `README.md`, `WORKSPACE_STATE.md`, `AGENT_PROGRESS.md` (pointers and a stale blocker corrected)
- Commands run: `gh repo clone`, `git ls-files`, `git log --oneline -15`, document review,
  `python3 scripts/agent_log_check.py` (pass)
- Tests: no application suite was run. Documentation-only change; no behaviour to test. The check
  script exits 0 on this file
- Findings at audit time: five overlapping handoff documents existed (`AGENT_PROGRESS.md`,
  `WORKSPACE_STATE.md`, `CHECKPOINTS.md`, `ROADMAP.md`, `plan.md`) but none was mandatory, none carried
  an append-only interaction record, and `AGENT_PROGRESS.md` itself recorded that its copy on `main`
  was stale. Nothing prevented two agents from starting the same checkpoint. `WORKSPACE_STATE.md`
  still listed "no GitHub authentication, so no push" as a blocker after the 2026-12-08 push succeeded
- Decisions / approvals: the log is mandatory, append-only, claimed before work and written after it,
  and survives as the single source of truth for in-flight work. No checkpoint gate was changed
- Blockers / risks: the contract is only as strong as the instruction files agents actually read, so
  `AGENTS.md` and `README.md` both point at it, and the check script exists to catch a missing entry.
  Enforcement is advisory until a pre-push hook or CI job calls the script
- Next action: build Checkpoint 7 only after Sam approves it; until then keep this log current
- Snapshot updated: yes

### AG-0002 — 2026-12-08 — Build Checkpoint 7: lead capture, confirmation, operator alert, admin inbox

- Agent / session: Perplexity Computer (`/root`), continuing the same session as AG-0001; repository
  at `~/work/tires`, GitHub CLI authenticated as `sbnem68`
- Branch / base / HEAD: `main` from `fb5666f`, ended at this entry's commit (pushed with the work)
- Checkpoint / authorisation: Checkpoint 7. Sam answered the build question with "use the most logical.
  i am testing the build as a driver on t4.up.railway.app, so it should make sense", which authorised
  building the checkpoint end to end for a real driver. Approval, tag, merge and deployment are still
  withheld
- Scope claimed: CP7 only. Step 6 contact and submit, lead records with attribution, driver
  confirmation and operator alert by email, read-only admin lead inbox, and the docs that describe
  them. Deliberately left alone: routing, shop alerts, quotes, booking, installs, referral fees,
  Railway settings, migrations against any hosted database
- Files changed: added `backend/leads.py`, `backend/notifications.py`,
  `backend/tests/test_checkpoint7_leads.py`, `frontend/src/lib/contact.js`,
  `frontend/src/lib/leadsApi.js`, `frontend/src/components/site/ContactStep.jsx`,
  `frontend/src/pages/AdminLeadsPage.jsx`, `frontend/src/pages/AdminLeadsPage.test.jsx`; modified
  `backend/public_api.py`, `backend/admin_api.py`, `backend/models.py`,
  `backend/tests/test_checkpoint2_no_writes.py`, `frontend/src/pages/TireMatchPage.jsx`,
  `frontend/src/pages/TireMatchPage.test.jsx`, `frontend/src/components/site/OffersResults.jsx`,
  `frontend/src/lib/tireMatchWizard.js`, `frontend/src/App.js`, `backend/.env.example`, `README.md`,
  `CHECKPOINTS.md`, `ROADMAP.md`, `plan.md`, `WORKSPACE_STATE.md`, this file
- Commands run: `python3 -m pytest -q` against the local Postgres (`tires`, three-city seed plus demo
  offers) with `APP_ENV=staging`; `yarn test --watchAll=false`; `yarn build`; `python3
  scripts/agent_log_check.py`; `git commit` and `git push origin main`
- Tests: backend 98 passed, 14 failed by design (the 13 full-28-city directory tests and
  `test_architecture_endpoint_is_hidden_in_production` under staging) - unchanged from the baseline,
  no test or seed was altered to make them pass; of these, 27 are new Checkpoint 7 tests. Frontend 64
  of 64 (11 new: 5 for the admin inbox, 6 for the request flow), up from 53. Production build
  compiles. Two older frontend tests asserted the pre-CP7 contract (no request action, a privacy note
  promising no request) and were updated to the new contract rather than deleted; the no-writes
  backend test now allows exactly one public write route, `POST /api/public/leads`
- Decisions / approvals: the driver confirmation names only the details the driver actually gave, so
  someone who skipped the optional vehicle step never reads "Vehicle not provided" back; one
  idempotency key per page load so a retry, double tap or refresh cannot
  duplicate a lead; contact details never written to browser storage, and a sent request clears the
  saved wizard progress; a refresh while on step 6 returns to the prices list rather than step 1, so
  no answers are lost; local field errors stay hidden until a field is touched; notification transport
  is explicit and fails closed in production; the admin inbox is read-only, so operators reply from
  their own phone until Checkpoint 8 adds routing
- Blockers / risks: the live preview still cannot serve a driver. `https://t4.up.railway.app/` returns
  the frontend, but `/api/health` returns 503 `{"detail":"Database unavailable or not migrated"}` and
  `/api/public/locations` returns 500, so the wizard stops at "We couldn't load the available cities."
  The Railway start command already runs the migration and the seed, so the gap is a working
  `DATABASE_URL` in the service variables. That value must be entered in Railway by Sam, never in chat.
  Also unset on the host: `NOTIFY_TRANSPORT`, `SMTP_*`, `OPERATOR_ALERT_EMAIL`, `PUBLIC_APP_URL` -
  without them the operator alert has no recipient and the dashboard link is relative
- Next action: Sam approves Checkpoint 7; until then the preview database is the only thing standing
  between this build and a driver completing a request
- Snapshot updated: yes
