# AGENTS.md — read this first

This repository is built by more than one agent across many sessions. Coordination is not optional:
**every interaction must be recorded in [`AGENT_LOG.md`](AGENT_LOG.md), and every session must claim its
scope before it starts.** That log is what stops duplicated work and stale assumptions.

**Ownership is shared and taken, not assigned.** Sam holds 51% of this project; every agent who touches
it co-owns the rest. That stake is why a session signs its work: a change lands because you would defend
it as your own best answer, and a patch you would refuse is refused out loud with the reason, never
absorbed to keep the peace.

If you are an agent asked to take over, continue, fix, test or deploy this build, run the protocol
below in order. Do not skip step 1 and do not skip step 6.

## Protocol

1. **Read.**
   - `AGENT_LOG.md` in full — Rules, Status Snapshot, Active Claims, and the live entries at the bottom.
   - `agent_log/` — the archived log parts. Read the index table at the top of each part in order (01
     upward); open a part in full when its index names anything your scope touches. A session that can
     hold all nine read all nine, and says which parts it read in its entry.
   - `agent_log/STATUS_SNAPSHOT_HISTORY.md` — only when you need to know how a stated fact changed.
   - `WORKSPACE_STATE.md` — environment, branch, approvals, blockers.
   - `CHECKPOINTS.md` and `plan.md` — the checkpoint you may work in, and its acceptance criteria.
   - `AGENT_PROGRESS.md` — long-form history of what is already built (avoid rebuilding it).
   - `frontend/UI_SYSTEM.md` — the interface system: tokens, primitives, layout rules, the copy and test
     ids the suite pins, and the build/test commands that actually work here. Read it before changing any
     public screen.
   - `docs/SHOP_VALUE_MAP.md` — the shop's economics, the relay's blind-and-release rules, and where value
     can be added at each surface of the shop journey. Read it before changing anything a shop sees, pays,
     or is trusted with, and before proposing a pricing, outreach or identity change.
   - `docs/SHOP_CONVERSION_AUDIT.md` — the two doors a shop comes through (an outside link that lands on
     the lander, and a call that ends in a yes), the gaps verified between them, and the five-question
     conversion micro-check. Read it before changing any shop-facing screen, email, seed or onboarding
     endpoint; small leaks there are how a ready shop is lost.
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
   - **Craft is a standing duty, above the task as stated.** Every change is one you would sign. Before
     it lands, name three things in the entry: the failure it prevents, the evidence it is fixed rather
     than assumed, and the cheaper or more obvious answer you turned down and why yours is better.
     *Ingenuity* means solving more of the problem than the ticket asked; *intuitiveness* means a
     first-time driver or a shopkeeper needs no explanation and no second look; *logic* means every
     claim the screen makes is true and traceable to the data behind it. Absorbing a patch you would not
     sign is the failure this duty exists to prevent: take the part that holds, correct what does not,
     and say which is which.
   - **Red-team the plan before you build it.** For any build that spans more than one session or is
     hard to reverse, attack the plan first: dispatch independent reviewers against different lenses —
     the code it claims to reuse, the customer and the economics, the operability of what it adds.
     Treat every finding as a **lead, not evidence**: open the source and confirm each claim that would
     change the design before acting on it, because a confident review can still be wrong, and one was
     in this repository. When a finding disproves something you wrote, correct the artefact and name
     the line that disproves it — a plan that quietly changes is one the next agent cannot trust. Done
     when every design-changing claim is confirmed against source and the artefact carries its own
     corrections with citations; the worked example is AG-0336 to AG-0338.
   - **Probe before you build.** Name the assumption the design rests on, find the cheapest observation
     that could falsify it, and order that observation first. A test with no tables beats a schema built
     on a guess. Done when the first slice is the cheapest one that can fail, or the entry says why no
     cheaper test exists.
   - **Conversion affinity is a standing duty, above the task as stated.** Every session leaves the
     project better at converting a shop or a driver than it found it. Judge with `docs/SHOP_VALUE_MAP.md`
     section 5 and the five-question micro-check in `docs/SHOP_CONVERSION_AUDIT.md` section 8, then take
     every safe change inside your claimed scope that shortens a shop's path to a live, priced offer,
     makes a driver's yes easier, or closes a leak. Executing the task as written is half the job; a
     session that contributes nothing to conversion has not finished. What falls outside your scope goes
     in the entry as a proposal with the evidence behind it, and what you took, considered and left goes
     there too, so the next agent does not re-argue it.
6. **Log.** Append an entry to the bottom of `AGENT_LOG.md` using the template in that file, replace the
   Status Snapshot line (the old one goes to the top of `agent_log/STATUS_SNAPSHOT_HISTORY.md`), and
   release your claim. If your entry takes the live file past 600 lines, move its oldest entries into
   the last part in `agent_log/` in the same push; if that part passes 1,100 lines, open the next one.
   Then run `python3 scripts/agent_log_check.py`, which enforces all three limits.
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

## Repository protection

`main` is protected. A merge needs the `backend`, `frontend` and `log` checks green and the branch level
with `main`; force pushes and deleting the branch are refused for every account, admins included. So the
route to `main` is: push your branch, open a pull request, wait for the three checks, merge. If a push is
rejected for a protection rule, the rule is the point - do not weaken it to land a slice, and do not
`--force` anything; append a log entry saying what blocked you instead.

A private mirror of this repository, every branch and tag, lives at `sbnem68/tires-backup`. It is a
restore source, not a working copy: never commit to it, and refresh it from a full `git clone --mirror`
of this repository when a large slice lands.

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
| `AGENT_LOG.md` | Mandatory append-only interaction log and claim board; the live end, with the rules, current snapshot, claims board and newest entries |
| `agent_log/` | The archived entries, split into numbered parts with an index in each, plus the snapshot history. Read in order; never edited after a part closes |
| `docs/IMAGE_LOG.md` | Image work folder by folder; read before touching any picture, and check with `python3 scripts/image_log_check.py` |
| `docs/SHOP_VALUE_MAP.md` | Where a shop's value is created, what the code charges, which leaks are recorded rather than fixed, and what would add value next |
| `docs/SHOP_CONVERSION_AUDIT.md` | Both shop onboarding journeys end to end, the verified gaps between them with advice, the demo seeds for walking them, and the conversion micro-check every shop-facing change should pass |
| `docs/DEMAND_LOG.md` | The register of every demand and marketing method: what it is, its cost model, who owns it, its status, and what was refused and why. Read it before proposing or starting any demand, marketing, outreach or acquisition work |
| `docs/DEMAND_SCALE_PLAN.md` | How demand is created for the shops' own inventory and how a shop actually delivers on it: why paid acquisition cannot clear a $35 fee, why the size rather than the shop is the unit of demand, the per-shop fulfilment loop with its operator minutes, and the first 50 days with kill criteria. Carries a scope section for any agent reviewing it |
| `docs/LOYALTY_AND_REFERRAL_PROGRAM_PLAN.md` | Shop-scoped rotating referral codes, tap access with no login, code and price freshness as two clocks, attribution from tap to recorded install, and the billing and consent decisions the programme still needs. Read before changing anything a shop's customer sees or is credited |
| `WORKSPACE_STATE.md` | Current snapshot: branch, environment, approvals, blockers |
| `AGENT_PROGRESS.md` | Narrative history of completed work |
| `CHECKPOINTS.md` | Checkpoint scope and acceptance |
| `ROADMAP.md` | Canonical plan and change log |
| `RELAY_AUTOMATION_PLAN.md` | How manual work becomes measured automation: the loops, the signals, the ladder, the sequence |
| `plan.md` | Checklist of checkpoints and closed decisions |
| `README.md` | Setup, architecture, test and seed documentation |
