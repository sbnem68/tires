# AGENTS.md — read this first

This repository is built by more than one agent across many sessions. Coordination is not optional:
**every interaction must be recorded in [`AGENT_LOG.md`](AGENT_LOG.md), and every session must claim its
scope before it starts.** That log is what stops duplicated work and stale assumptions.

If you are an agent asked to take over, continue, fix, test or deploy this build, run the protocol
below in order. Do not skip step 1 and do not skip step 6.

## Protocol

1. **Read.**
   - `AGENT_LOG.md` — Status Snapshot, Active Claims, and the last three entries.
   - `WORKSPACE_STATE.md` — environment, branch, approvals, blockers.
   - `CHECKPOINTS.md` and `plan.md` — the checkpoint you may work in, and its acceptance criteria.
   - `AGENT_PROGRESS.md` — long-form history of what is already built (avoid rebuilding it).
   - `frontend/UI_SYSTEM.md` — the interface system: tokens, primitives, layout rules, the copy and test
     ids the suite pins, and the build/test commands that actually work here. Read it before changing any
     public screen.
   - `docs/AGENT_PLAYBOOK.md` — how to prove a fix instead of assuming one: the symptom index into past
     failures, the evidence ladder that separates an app-side "sent" from a delivered message, the
     end-to-end walk that a mail-touching change has to pass, and the register of defects nobody has
     fixed yet. Read it before debugging anything that has already failed once.
   - `docs/SHOP_VALUE_MAP.md` — the shop's economics, the relay's blind-and-release rules, and where value
     can be added at each surface of the shop journey. Read it before changing anything a shop sees, pays,
     or is trusted with, and before proposing a pricing, outreach or identity change.
   - `git log --oneline -15` and `git status` — what actually landed.
2. **Check for collisions.** If an Active Claim covers the same files or checkpoint as your task, stop
   and ask Sam rather than doing it twice. Overlapping work is the failure mode this repository has
   already suffered from.
3. **Verify authorisation.** Work only inside an approved checkpoint. Checkpoint 7 onward requires
   Sam's explicit approval. Never deploy, never run migrations against a hosted database, never tag a
   checkpoint, never force-push, and never put a secret in a file, a commit or chat.
4. **Claim.** Add a row to Active Claims in `AGENT_LOG.md` with your scope, branch and start time.
   Commit that claim on your working branch before the first substantive edit.
5. **Work.** Stay inside the claimed scope. If the scope must grow, update the claim and say so in the
   entry. Run the documented test commands in `README.md` and `WORKSPACE_STATE.md`. Record failures
   exactly, including the by-design ones. On the three-city seed plus demo offers, 14 failures are
   expected: 9 full-45-city directory tests in `test_checkpoint0`, 4 in `test_checkpoint1` (one of
   which, `test_no_public_write_endpoints_exist`, predates the Checkpoint 7 public routes), and the
   staging architecture-endpoint test. On the full 45-city seed, 9 failures are expected because those
   tests assert the restricted three-city preview. Do not "fix" them by changing tests or seeds.
6. **Log.** Append an entry to `AGENT_LOG.md` using the template in that file, refresh the Status
   Snapshot, and release your claim. Then run `python3 scripts/agent_log_check.py`.
   - **Keep `WORKSPACE_STATE.md` true.** Refresh its HEAD, test counts, local paths, approvals, blockers
     and next action in the same commit as the work. A snapshot that lags two commits is how an agent
     ends up rebuilding something that exists.
   - **Assume you will be stopped without warning.** Credits run out, connections drop. Every slice
     ends with a pushed entry that names the exact state: what runs, the command you ran and its count,
     what is half-written, and one next action. If a slice will not finish in this session, push a
     handoff entry first and mark it as one in the title; never hold half-finished work locally.
   - A commit whose tests were not run says so in the entry and in the commit message.
   - One slice, one push: do not batch unfinished slices, so every commit behind you is trustworthy.
   - This is not optional and does not need asking. It is the reason the log exists.
7. **Push.** Commit the work and the log entry together and push immediately. Finished, tested work is
   never held locally — that is a standing instruction from Sam.
8. **Enable the guard once per clone.** `git config core.hooksPath .githooks`. The pre-commit hook then
   refuses any commit that stages build files without an `AGENT_LOG.md` update, and refuses any commit
   while the log is malformed. `SKIP_AGENT_LOG=1 git commit ...` is the deliberate escape hatch; if you
   use it, say why in the next log entry.

## Non-negotiables

- The product model in `ROADMAP.md` section 1a is binding: the driver finds the tires first, the request
  is the gate, and availability is confirmed with the shop after the ask. Never write copy or build a
  screen that implies locked stock, a booking or a shop checkout before someone has checked.

- Interface work follows `frontend/UI_SYSTEM.md` and the copy rules in `design_guidelines.md`. One
  system, not one style per screen: a new colour, shadow, radius or type size goes into
  `frontend/src/index.css` as a token first. Never invent a number, a testimonial, a statistic or a price
  to make a screen feel fuller.

- No analytics, tracking, cookies or session recording, in any form, in any environment.
- Drivers never sign in. No customer contact details are collected before Checkpoint 7 is approved.
- The public API is read-only except the approved admin routes; keep it that way.
- Demo partner data stays behind `is_demo` and out of production (`APP_ENV=production`).
- Secrets live in environment variables only.

## Admin access

The `/api/admin` routes take one of two bearer tokens:

- An account token from `admin_users`, created on `/admin/accounts` (owner only) or from the shell with
  `cd backend && python -m adminauth --name "Sam" --role owner`. It is shown once at creation and stored
  as a SHA-256, so it cannot be looked up later - only revoked and reissued.
- The shared `ADMIN_TOKEN` environment variable, which still works only while no live owner account
  exists, or always with `ADMIN_ALLOW_SHARED_TOKEN=true`. It is the bootstrap: create the first owner with
  it, then remove it from the deployment.

An `operator` works the desk; an `owner` can also add and revoke accounts. Every quote, booking and
recorded visit is stamped with the account's name, so a `lead_events` row says who and not just
"operator".

## Test commands

```bash
cd frontend && CI=true yarn test --watchAll=false     # unit
cd frontend && CI=true yarn build                     # production build
cd backend  && python -m pytest -n 0 -q               # backend, needs DATABASE_URL
python3 tests/e2e/checkpoint2_browser.py              # browser, needs T4T_BASE_URL
python3 scripts/agent_log_check.py                    # log contract
git config core.hooksPath .githooks                   # enable the pre-commit guard, once per clone
```

Exact environment setup is in `WORKSPACE_STATE.md`.

## Documents and their jobs

| File | Job |
|---|---|
| `AGENTS.md` | This protocol |
| `AGENT_LOG.md` | Mandatory append-only interaction log and claim board |
| `docs/IMAGE_LOG.md` | Image work folder by folder; read before touching any picture, and check with `python3 scripts/image_log_check.py` |
| `docs/SHOP_VALUE_MAP.md` | Where a shop's value is created, what the code charges, which leaks are recorded rather than fixed, and what would add value next |
| `WORKSPACE_STATE.md` | Current snapshot: branch, environment, approvals, blockers |
| `AGENT_PROGRESS.md` | Narrative history of completed work |
| `CHECKPOINTS.md` | Checkpoint scope and acceptance |
| `ROADMAP.md` | Canonical plan and change log |
| `RELAY_AUTOMATION_PLAN.md` | How manual work becomes measured automation: the loops, the signals, the ladder, the sequence |
| `plan.md` | Checklist of checkpoints and closed decisions |
| `README.md` | Setup, architecture, test and seed documentation |
