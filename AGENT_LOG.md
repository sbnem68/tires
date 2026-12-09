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

- Updated (UTC): 2026-12-09 03:05 by AG-0001
- Branch / HEAD: `main` at the commit that added this log
- Checkpoint status: CP0, CP1 approved; CP2 approved for development only; CP3-CP6 approved
  2026-12-08; CP7 not started and not approved
- Test state (local, last full run): frontend 53 of 53; backend 72 pass / 13 by-design failures on the
  three-city seed plus demo offers; browser CP2 54 of 54, CP3 and CP4 pass; build compiles
- Deployment: nothing deployed; `t4t.up.railway.app` returns a Railway 404
- Approved next action: build CP7 only after Sam approves it; otherwise documentation and hardening
- Blocked: Railway access; Wheel-Size domain authorisation; real partner offer data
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
