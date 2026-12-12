"""Appointments a test can actually book.

An appointment in the past is refused by the product, and that refusal is correct. A test that
hardcodes a calendar date therefore passes until its date arrives and then fails forever, which is
what happened to the `2026-12-11T09:30` stamps these helpers replace (AG-0133, AG-0134).

Everything here is computed from the current time, two days ahead by default, so no run can book
into the past and no run drifts across midnight mid-suite. The date is deliberately not randomised:
a failure should read the same way in every run that sees it.
"""
from datetime import datetime, timedelta, timezone

# Far enough ahead that a slow suite cannot cross it, near enough that any date logic under test
# still sees an ordinary weekday-ish appointment rather than a distant one.
DEFAULT_DAYS_AHEAD = 2
DEFAULT_HOUR = 9
DEFAULT_MINUTE = 30


def at(days=DEFAULT_DAYS_AHEAD, hour=DEFAULT_HOUR, minute=DEFAULT_MINUTE):
    """The UTC instant `days` from now, at the given hour and minute."""
    day = datetime.now(timezone.utc) + timedelta(days=days)
    return day.replace(hour=hour, minute=minute, second=0, microsecond=0)


def iso(days=DEFAULT_DAYS_AHEAD, hour=DEFAULT_HOUR, minute=DEFAULT_MINUTE):
    """The same instant as a naive ISO-8601 string, the shape the admin routes accept."""
    return at(days, hour, minute).strftime("%Y-%m-%dT%H:%M:%S")
