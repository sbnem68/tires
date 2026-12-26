#!/usr/bin/env python3
"""Validate AGENT_LOG.md so the agent handoff contract is enforced, not just requested.

Checks:
  1. The file exists and has the required sections.
  2. Every entry has a sequential AG-#### id and all required fields.
  3. The Status Snapshot names the newest entry id.
  4. Active Claims rows are well formed and not stale.

Exit codes: 0 clean, 1 contract violation, 2 file missing.
Usage:
  python3 scripts/agent_log_check.py                  # validate the log
  python3 scripts/agent_log_check.py --quiet          # only print problems
  python3 scripts/agent_log_check.py --release-stale  # release claims older than 24h, then validate
  python3 scripts/agent_log_check.py --release-stale --dry-run   # show what would be released

The rule in AGENT_LOG.md says a claim older than 24 hours may be released by any agent that records
doing so. Releasing them by hand is slow and the backlog comes back, so --release-stale does the
mechanical part and prints the exact ids it removed for the log entry that must record them.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LOG = Path(__file__).resolve().parent.parent / "AGENT_LOG.md"

REQUIRED_SECTIONS = ["## Rules", "## Status Snapshot", "## Active Claims", "## Entries"]

REQUIRED_FIELDS = [
    "Agent / session",
    "Branch / base / HEAD",
    "Checkpoint / authorisation",
    "Scope claimed",
    "Files changed",
    "Commands run",
    "Tests",
    "Decisions / approvals",
    "Blockers / risks",
    "Next action",
    "Snapshot updated",
]

ENTRY_RE = re.compile(r"^### (AG-(\d{4})) — (.+?) — (.+)$", re.MULTILINE)
FIELD_RE = re.compile(r"^- ([^:\n]+): ?(.*)$", re.MULTILINE)
FENCE_RE = re.compile(r"^```.*?^```", re.DOTALL | re.MULTILINE)
STALE_HOURS = 24


def claim_rows(text: str) -> list[str]:
    """The Active Claims data rows, as whole lines, so a release can rewrite exactly those."""
    block = text.split("## Active Claims", 1)[1].split("## Entries", 1)[0]
    rows = [ln for ln in block.splitlines() if ln.strip().startswith("|") and "---" not in ln]
    return [r for r in rows if "Claim" not in r.split("|")[1:2][0] if r.count("|") >= 7]


def stale_claim_ids(text: str) -> list[str]:
    """Ids of claims past 24 hours. A row whose date cannot be read is left alone, never released."""
    out = []
    for row in claim_rows(text):
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) < 6 or cells[0] in {"\u2014", "-", ""}:
            continue
        try:
            when = datetime.strptime(cells[4], "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if (datetime.now(timezone.utc) - when).total_seconds() / 3600 > STALE_HOURS:
            out.append(cells[0])
    return out


def release_stale(text: str, dry_run: bool) -> list[str]:
    ids = stale_claim_ids(text)
    if not ids or dry_run:
        return ids
    kept = [ln for ln in text.splitlines() if not (
        ln.strip().startswith("|") and ln.strip().strip("|").split("|")[0].strip() in set(ids)
        and "Claim" not in ln.split("|")[1:2][0] and ln.count("|") >= 7
        and ln in claim_rows(text)
    )]
    LOG.write_text("\n".join(kept) + ("\n" if text.endswith("\n") else ""), encoding="utf-8")
    return ids


def parse_entries(text: str) -> list[dict]:
    entries = []
    matches = list(ENTRY_RE.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[m.end():end]
        fields = {name.strip(): value.strip() for name, value in FIELD_RE.findall(body)}
        entries.append({"id": m.group(1), "num": int(m.group(2)), "header": m.group(3),
                        "objective": m.group(4), "fields": fields, "body": body})
    return entries


def check_snapshot(text: str, entries: list[dict], errors: list[str], warnings: list[str]) -> None:
    block = text.split("## Status Snapshot", 1)[1].split("## Active Claims", 1)[0]
    if "Updated (UTC)" not in block:
        errors.append("Status Snapshot has no 'Updated (UTC)' line")
        return
    if not entries:
        return
    newest = entries[-1]["id"]
    if newest not in block:
        errors.append(f"Status Snapshot does not reference the newest entry {newest}")
    stamp = re.search(r"Updated \(UTC\): (\d{4}-\d{2}-\d{2} \d{2}:\d{2})", block)
    if stamp:
        try:
            when = datetime.strptime(stamp.group(1), "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - when).total_seconds() / 3600
            if age > STALE_HOURS:
                warnings.append(f"Status Snapshot is {age:.0f}h old; refresh it when you log")
        except ValueError:
            warnings.append("Status Snapshot timestamp is not parseable")


def check_entries(entries: list[dict], errors: list[str]) -> None:
    if not entries:
        errors.append("No AG-#### entries found")
        return
    expected = 1
    for e in entries:
        eid = e["id"]
        if e["num"] != expected:
            errors.append(f"{eid}: expected AG-{expected:04d} next; ids must be sequential and never reused")
            expected = e["num"]
        expected += 1
        for field in REQUIRED_FIELDS:
            if field not in e["fields"]:
                errors.append(f"{eid}: missing field '{field}'")
            elif not e["fields"][field]:
                errors.append(f"{eid}: field '{field}' is empty (write 'none' instead)")
        if "Snapshot updated" in e["fields"] and e["fields"]["Snapshot updated"].lower() != "yes":
            errors.append(f"{eid}: 'Snapshot updated' must be 'yes'")


def check_claims(text: str, errors: list[str], warnings: list[str]) -> None:
    block = text.split("## Active Claims", 1)[1].split("## Entries", 1)[0]
    rows = [ln for ln in block.splitlines() if ln.strip().startswith("|") and "---" not in ln]
    data_rows = [r for r in rows if "Claim" not in r.split("|")[1:2][0] if r.count("|") >= 7]
    for row in data_rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if cells and cells[0] in {"—", "-", ""}:
            continue
        if len(cells) < 6:
            errors.append(f"Active Claims row has {len(cells)} cells, expected 6: {row.strip()[:80]}")
            continue
        started = cells[4]
        try:
            when = datetime.strptime(started, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - when).total_seconds() / 3600
            if age > STALE_HOURS:
                warnings.append(f"Claim {cells[0]} is {age:.0f}h old; release it or record why it is held")
        except ValueError:
            warnings.append(f"Claim {cells[0]} start time '{started}' is not 'YYYY-MM-DD HH:MM' UTC")


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate AGENT_LOG.md")
    ap.add_argument("--quiet", action="store_true", help="print only problems")
    ap.add_argument("--release-stale", action="store_true",
                    help=f"release claims older than {STALE_HOURS}h, then validate; record the ids in your entry")
    ap.add_argument("--dry-run", action="store_true", help="with --release-stale, list without writing")
    args = ap.parse_args()

    if not LOG.exists():
        print(f"FAIL: {LOG} is missing. Every build repository must keep the agent log.")
        return 2

    text = LOG.read_text(encoding="utf-8")

    if args.release_stale and "## Active Claims" in text and "## Entries" in text:
        released = release_stale(text, args.dry_run)
        if released:
            verb = "would release" if args.dry_run else "released"
            print(f"{verb} {len(released)} stale claim(s): {', '.join(released)}")
            if not args.dry_run:
                text = LOG.read_text(encoding="utf-8")
        elif not args.quiet:
            print("no stale claims")

    errors: list[str] = []
    warnings: list[str] = []

    for section in REQUIRED_SECTIONS:
        if section not in text:
            errors.append(f"missing section '{section}'")

    visible = FENCE_RE.sub("", text)  # the template inside a code fence is not an entry
    entries = parse_entries(visible)
    if "## Entries" in text:
        check_entries(entries, errors)
    if "## Status Snapshot" in text:
        check_snapshot(text, entries, errors, warnings)
    if "## Active Claims" in text:
        check_claims(text, errors, warnings)

    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"FAIL: {e}")

    if errors:
        print(f"\nAgent log contract violated: {len(errors)} problem(s). Fix before pushing.")
        return 1

    if not args.quiet:
        print(f"OK: {len(entries)} entries, newest {entries[-1]['id']}, "
              f"{len(warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
