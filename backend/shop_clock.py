"""The desk clock: how long a shop has really had to answer.

Wall-clock minutes are the wrong measure of a shop's silence. A request asked at 16:30 on Friday and
answered at 08:30 on Monday has been ignored for 64 hours by the calendar and for one hour by the
counter, and only the second number says whether the shop is behaving. Counting nights, Sundays and
the hours the counter is shut turns every quiet shop into an overdue one and makes the chase list
worth ignoring, which is how a desk stops chasing.

So the clock here counts **desk minutes only**, in Eastern time, on the hours the shops and the desk
are actually open:

- Monday to Friday, 08:00 to 17:00
- Saturday, 09:00 to 13:45
- Sunday, closed

Two marks come out of it, and both are the plan's own numbers rather than a tuning choice:

- **The chase mark.** 90 desk minutes on a weekday, 45 on a Saturday, because a Saturday counter shuts
  at 13:45 and a shop asked at noon has not had 90 minutes to answer. Past this mark a call is worth
  more than a second email.
- **The move-on mark.** 3 desk hours on a weekday. On a Saturday it is 90 minutes or the 13:45 close,
  whichever comes first, for the same reason: a mark that lands after the counter shuts is not a mark.

Nothing here reads the database, sends anything or knows what a lead is. It is arithmetic on moments,
so it can be tested against fixed dates rather than against the day the test happens to run.
"""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

# Every moment in this module is computed in the desk's own zone, so the marks do not move with the
# server's clock or with daylight saving.
DESK_TZ_NAME = "America/Toronto"
DESK_TZ = ZoneInfo(DESK_TZ_NAME)

WEEKDAY_OPEN = time(8, 0)
WEEKDAY_CLOSE = time(17, 0)
SATURDAY_OPEN = time(9, 0)
SATURDAY_CLOSE = time(13, 45)

CHASE_MINUTES_WEEKDAY = 90
CHASE_MINUTES_SATURDAY = 45
MOVE_ON_MINUTES_WEEKDAY = 180
MOVE_ON_MINUTES_SATURDAY = 90

# A guard so arithmetic on a nonsense timestamp cannot walk a thousand days. A year of desk time is
# far past any mark here, so the answer stops changing long before this is reached.
MAX_DAYS = 400


def _aware(value: datetime) -> datetime:
    """A moment as a timezone-aware datetime. A naive one is read as UTC, matching the database."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _local(moment: datetime) -> datetime:
    return _aware(moment).astimezone(DESK_TZ)


def window(day: date) -> Optional[tuple[datetime, datetime]]:
    """The hours that day is open, or None when it is closed.

    Returned as a pair of aware datetimes on the desk's zone, so a comparison against any other aware
    moment is a comparison of instants.
    """
    weekday = day.weekday()
    if weekday <= 4:
        opens, closes = WEEKDAY_OPEN, WEEKDAY_CLOSE
    elif weekday == 5:
        opens, closes = SATURDAY_OPEN, SATURDAY_CLOSE
    else:
        return None
    return (datetime.combine(day, opens, tzinfo=DESK_TZ),
            datetime.combine(day, closes, tzinfo=DESK_TZ))


def is_open(moment: datetime) -> bool:
    """Whether the desk is open at this moment."""
    local = _local(moment)
    today = window(local.date())
    return today is not None and today[0] <= local < today[1]


def desk_minutes(start: Optional[datetime], end: Optional[datetime]) -> int:
    """Desk minutes between two moments. Never negative, and zero across a closed Sunday."""
    if start is None or end is None:
        return 0
    start, end = _aware(start), _aware(end)
    if end <= start:
        return 0
    total = 0
    day = _local(start).date()
    last = _local(end).date()
    for _ in range(MAX_DAYS):
        if day > last:
            break
        today = window(day)
        if today is not None:
            opens, closes = today
            lower, upper = max(opens, start), min(closes, end)
            if upper > lower:
                total += int((upper - lower).total_seconds() // 60)
        day += timedelta(days=1)
    return total


def shift_back(end: datetime, minutes: int) -> datetime:
    """The moment this many desk minutes before `end`. The inverse of `desk_minutes`.

    Used by the tests to express "asked 150 desk minutes ago" without depending on the hour the suite
    happens to run, and by nothing else.
    """
    remaining = max(0, int(minutes))
    moment = _aware(end)
    for _ in range(MAX_DAYS):
        if remaining <= 0:
            return moment
        local = _local(moment)
        today = window(local.date())
        if today is not None:
            opens, closes = today
            upper = min(closes, local)
            if upper > opens:
                available = int((upper - opens).total_seconds() // 60)
                if available >= remaining:
                    return upper - timedelta(minutes=remaining)
                remaining -= available
        # Nothing more today: step to the last instant of the day before and look again.
        moment = datetime.combine(local.date() - timedelta(days=1), time(23, 59, 59), tzinfo=DESK_TZ)
    return moment


def chase_after_minutes(asked_at: Optional[datetime]) -> int:
    """The mark past which a silent shop is worth a call rather than a second email.

    A Saturday ask gets the shorter mark because the counter shuts at 13:45: 90 minutes from a noon
    ask would land after the shop has gone home.
    """
    if asked_at is None:
        return CHASE_MINUTES_WEEKDAY
    return CHASE_MINUTES_SATURDAY if _local(asked_at).weekday() == 5 else CHASE_MINUTES_WEEKDAY


def move_on_after_minutes(asked_at: Optional[datetime]) -> int:
    """The mark past which the desk should ask the next shop instead of waiting.

    Three desk hours on a weekday. On a Saturday, 90 minutes or the close, whichever comes first.
    """
    if asked_at is None:
        return MOVE_ON_MINUTES_WEEKDAY
    local = _local(asked_at)
    if local.weekday() != 5:
        return MOVE_ON_MINUTES_WEEKDAY
    today = window(local.date())
    if today is None:  # defensive: a Saturday always has a window
        return MOVE_ON_MINUTES_SATURDAY
    until_close = desk_minutes(asked_at, today[1])
    return min(MOVE_ON_MINUTES_SATURDAY, until_close)


def plain(minutes: Optional[int]) -> str:
    """Desk minutes as a person reads them: "45 minutes", "2 hours 15 minutes"."""
    if minutes is None:
        return "no time yet"
    if minutes < 1:
        return "under a minute"
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''}"
    hours, rest = divmod(int(minutes), 60)
    if not rest:
        return f"{hours} hour{'s' if hours != 1 else ''}"
    return f"{hours} hour{'s' if hours != 1 else ''} {rest} minute{'s' if rest != 1 else ''}"
