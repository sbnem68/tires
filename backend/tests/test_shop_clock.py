"""The desk clock, pinned to fixed dates so the answer cannot depend on when the suite runs.

Wall-clock minutes made every shop that answers on Monday morning look like it ignored Friday's
request for three days. These tests fix the arithmetic that replaces it: desk minutes only, on the
hours the counters are open, in Eastern time.
"""
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shop_clock  # noqa: E402

DESK = ZoneInfo("America/Toronto")

# 2026-06-08 is a Monday, 06-12 a Friday, 06-13 a Saturday and 06-14 a Sunday.
MONDAY = date(2026, 6, 8)
FRIDAY = date(2026, 6, 12)
SATURDAY = date(2026, 6, 13)
SUNDAY = date(2026, 6, 14)
NEXT_MONDAY = date(2026, 6, 15)


def at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=DESK)


def test_an_open_weekday_counts_every_minute():
    assert shop_clock.desk_minutes(at(MONDAY, 8, 0), at(MONDAY, 9, 30)) == 90


def test_the_hours_before_opening_and_after_closing_do_not_count():
    assert shop_clock.desk_minutes(at(MONDAY, 5, 0), at(MONDAY, 9, 0)) == 60   # 08:00-09:00 only
    assert shop_clock.desk_minutes(at(MONDAY, 16, 30), at(MONDAY, 20, 0)) == 30  # to the 17:00 close


def test_overnight_counts_only_the_two_open_ends():
    # 16:30 to 17:00 on Monday, then 08:00 to 08:30 on Tuesday.
    assert shop_clock.desk_minutes(at(MONDAY, 16, 30), at(MONDAY + timedelta(days=1), 8, 30)) == 60


def test_a_sunday_is_not_desk_time_at_all():
    assert shop_clock.desk_minutes(at(SUNDAY, 0, 0), at(SUNDAY, 23, 59)) == 0


def test_a_weekend_counts_fridays_tail_saturdays_hours_and_mondays_head():
    # Friday 16:30-17:00 (30), Saturday 09:00-13:45 (285), Monday 08:00-08:30 (30).
    assert shop_clock.desk_minutes(at(FRIDAY, 16, 30), at(NEXT_MONDAY, 8, 30)) == 345


def test_a_saturday_shuts_at_13_45_and_opens_at_9():
    assert shop_clock.desk_minutes(at(SATURDAY, 8, 0), at(SATURDAY, 10, 0)) == 60
    assert shop_clock.desk_minutes(at(SATURDAY, 13, 0), at(SATURDAY, 18, 0)) == 45


def test_the_chase_mark_is_ninety_minutes_on_a_weekday_and_forty_five_on_a_saturday():
    assert shop_clock.chase_after_minutes(at(MONDAY, 10, 0)) == 90
    assert shop_clock.chase_after_minutes(at(SATURDAY, 10, 0)) == 45
    # An ask that lands on a closed Sunday is still measured against the weekday mark, because the
    # clock does not start until Monday morning.
    assert shop_clock.chase_after_minutes(at(SUNDAY, 12, 0)) == 90


def test_the_move_on_mark_is_three_desk_hours_on_a_weekday():
    assert shop_clock.move_on_after_minutes(at(MONDAY, 9, 0)) == 180


def test_on_a_saturday_the_move_on_mark_is_ninety_minutes_or_the_close():
    # Asked at opening: a full 90 minutes fits before 13:45, so 90 is the mark.
    assert shop_clock.move_on_after_minutes(at(SATURDAY, 9, 0)) == 90
    # Asked at 13:00: only 45 minutes are left before the counter shuts, so the close is the mark.
    assert shop_clock.move_on_after_minutes(at(SATURDAY, 13, 0)) == 45


def test_shift_back_is_the_inverse_of_desk_minutes_across_a_weekend():
    end = at(NEXT_MONDAY, 8, 30)
    start = shop_clock.shift_back(end, 345)
    assert start == at(FRIDAY, 16, 30)
    assert shop_clock.desk_minutes(start, end) == 345


def test_shift_back_inside_one_open_day_lands_exactly():
    end = at(MONDAY, 12, 0)
    assert shop_clock.shift_back(end, 120) == at(MONDAY, 10, 0)


def test_desk_minutes_never_go_negative_and_tolerate_a_missing_moment():
    assert shop_clock.desk_minutes(at(MONDAY, 12, 0), at(MONDAY, 9, 0)) == 0
    assert shop_clock.desk_minutes(None, at(MONDAY, 9, 0)) == 0


def test_a_naive_timestamp_is_read_as_utc():
    naive = datetime(2026, 6, 8, 13, 0)  # 13:00 UTC is 09:00 in Toronto in June
    assert shop_clock.is_open(naive) is True
    assert shop_clock.desk_minutes(naive, naive + timedelta(minutes=60)) == 60


def test_is_open_knows_the_closed_hours():
    assert shop_clock.is_open(at(MONDAY, 8, 0)) is True
    assert shop_clock.is_open(at(MONDAY, 7, 59)) is False
    assert shop_clock.is_open(at(MONDAY, 17, 0)) is False
    assert shop_clock.is_open(at(SATURDAY, 13, 45)) is False
    assert shop_clock.is_open(at(SUNDAY, 12, 0)) is False


def test_plain_says_desk_minutes_as_a_person_reads_them():
    assert shop_clock.plain(0) == "under a minute"
    assert shop_clock.plain(1) == "1 minute"
    assert shop_clock.plain(45) == "45 minutes"
    assert shop_clock.plain(60) == "1 hour"
    assert shop_clock.plain(135) == "2 hours 15 minutes"
    assert shop_clock.plain(None) == "no time yet"
