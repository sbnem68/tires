"""Whether the clock is actually running.

Why this module exists
----------------------
The chase on a silent shop, the reminder the day before a visit and the email-outbox drain are all started
by an outside scheduler - GitHub Actions in this deployment - and two of those promises are written in
minutes. Nothing wrote down that a scheduled call had happened, so the only way to know whether the clocks
ran often enough was to read run history by hand, which AG-0351 did: about three firings a day against a
workflow that declares one every five minutes.

A guarantee nobody can observe is a hope. This records one row per scheduled call at the moment the
credential authenticates, and answers the question the readiness readout needs: did the clock leave any gap
longer than the mark it promises to keep.

What counts as often enough
---------------------------
Not a round number. `shop_clock` gives a shop 90 desk minutes to answer before the desk chases, so a clock
that leaves a longer hole than that cannot start the chase inside the very mark it is there to keep. That
is the standard used here, taken from the promise rather than chosen for looks.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from models import SchedulerRun

# A day is long enough for a daily clock to show itself and short enough that a stopped clock is visible
# within a day of stopping.
WINDOW = timedelta(hours=24)

# The tightest promise the clock keeps: `shop_clock.chase_after_minutes` is 90 desk minutes on a weekday.
MAX_GAP = timedelta(minutes=90)

# Rows are only read inside `WINDOW`; a fortnight is kept so a person can read back a week of gaps without
# letting a five-minute clock fill the table.
RETENTION = timedelta(days=14)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def record_run(session: Session, path: str, account: Optional[str] = None,
               now: Optional[datetime] = None) -> SchedulerRun:
    """Record that the scheduler woke up and called `path`.

    Deliberately not committed here: the caller already owns the transaction at the point it
    authenticates, and a heartbeat must not commit a run's work on its behalf.
    """
    moment = now or _now()
    row = SchedulerRun(
        path=(path or "")[:120],
        account=(account or None) and str(account)[:120],
        ran_at=moment,
    )
    session.add(row)
    # Pruned as rows arrive rather than by a clock, because a retention job would need the very clock this
    # table exists to watch.
    session.execute(delete(SchedulerRun).where(SchedulerRun.ran_at < moment - RETENTION))
    return row


def health(session: Session, now: Optional[datetime] = None) -> dict:
    """Did the clock run, and did it leave any gap longer than the mark it promises to keep?"""
    moment = now or _now()
    since = moment - WINDOW
    stamps = [
        _aware(row.ran_at)
        for row in session.scalars(
            select(SchedulerRun).where(SchedulerRun.ran_at >= since).order_by(SchedulerRun.ran_at)
        ).all()
    ]
    required = int(MAX_GAP.total_seconds() // 60)
    if not stamps:
        return {
            "runs_24h": 0,
            "last_run_at": None,
            "longest_gap_minutes": None,
            "required_gap_minutes": required,
            "holds": False,
            "reason": (
                f"no scheduled run is recorded in the last {int(WINDOW.total_seconds() // 3600)} hours, "
                "so the clocks are not proven to be running at all"
            ),
        }

    # The gap that matters is the longest stretch with no run: from the start of the window to the first
    # run, between runs, and from the last run to now. A clock that ran at both edges and slept in between
    # is not a clock that keeps a 90-minute mark, and the middle gap is the one that hides that.
    gaps = [(stamps[0] - since).total_seconds()]
    gaps.extend((later - earlier).total_seconds() for earlier, later in zip(stamps, stamps[1:]))
    gaps.append((moment - stamps[-1]).total_seconds())
    longest = int(max(gaps) // 60)
    holds = longest <= required
    return {
        "runs_24h": len(stamps),
        "last_run_at": stamps[-1].isoformat(),
        "longest_gap_minutes": longest,
        "required_gap_minutes": required,
        "holds": holds,
        "reason": None if holds else (
            f"the longest stretch with no scheduled run was {longest} minutes, past the {required}-minute "
            "mark the chase promises, so a shop could sit past its chase mark with nothing running"
        ),
    }
