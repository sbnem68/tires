"""Did the work turn into a fitting? One first-party funnel, counted from the audit trail.

Why this exists
---------------
Every stage of this business is already recorded as an event, but nothing reads them back. That means
the desk can see forty leads today and still not know whether forty leads became four fittings, and a
number nobody can check is a number nobody should quote.

So this module answers one question, once, with arithmetic that can be audited:

    requests -> asked -> responded -> confirmed -> quoted -> accepted -> booked -> came

Each count is a count of *leads*, not of rows, and each rate is against the stage immediately before
it. Two rules make the percentages honest:

1. **A cohort, not a week's activity.** A lead counts from the day it was requested and is followed
   wherever it went afterwards. Counting "quotes sent this week" against "leads this week" would
   compare two different sets of people and produce a rate that can exceed 100%.
2. **Null is not zero.** A rate whose denominator is empty is `null`, because "no shop was ever asked"
   and "shops were asked and none answered" are different facts and one of them is a fire.

The pipeline itself is strictly ordered (`quote_rules` refuses a quote without a confirmation, and a
booking without an accepted quote), so adjacent-stage rates are meaningful rather than decorative.
Where the data nevertheless breaks that order, the break is reported in `quality` instead of being
smoothed away.

No cookies, no pixels, no third party: every number here is a `SELECT` against the app's own tables.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import Lead, LeadEvent

# The events each stage is defined by. Named here so the funnel and the modules that write the events
# cannot drift apart silently: if an event is renamed, this tuple is wrong in one place, visibly.
ASKED_EVENTS = ("shop_alert_sent", "shop_asked_by_operator")
ANSWERED_EVENTS = ("shop_availability_confirmed", "shop_alternative_offered", "shop_availability_gone")
CONFIRMED_EVENTS = ("shop_availability_confirmed",)
QUOTED_EVENTS = ("quote_sent",)
ACCEPTED_EVENTS = ("quote_accepted",)
BOOKED_EVENTS = ("booking_confirmed",)
CAME_EVENTS = ("install_recorded",)

# The order the stages are presented and the label a screen shows. `rate` is computed against the
# previous entry, so the list order is the definition of the maths, not a formatting choice.
STAGES = (
    ("requests", "Requests"),
    ("asked", "A shop asked"),
    ("responded", "A shop answered"),
    ("confirmed", "Price confirmed"),
    ("quoted", "Quote sent"),
    ("accepted", "Quote accepted"),
    ("booked", "Booked"),
    ("came", "Came in"),
)

MAX_WINDOW_DAYS = 365


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _rate(numerator: int, denominator: int) -> Optional[float]:
    """A percentage, or None when there is nothing to divide by.

    Rounded to one basis point so a screen never shows 33.333333% and two screens never disagree
    about the same numbers.
    """
    if not denominator:
        return None
    return round((numerator / denominator) * 100, 2)


def funnel(session: Session, days: int = 30, city_id: Optional[object] = None,
           include_demo: bool = False, now: Optional[datetime] = None) -> dict:
    """Count the cohort of leads requested in the last `days` days, and the rates between stages.

    `include_demo` is off by default. Demo partner rows are seeded fixtures, not demand, and mixing
    them in would inflate every rate in the funnel.
    """
    days = max(1, min(int(days or 30), MAX_WINDOW_DAYS))
    end = now or _now()
    start = end - timedelta(days=days)

    cohort_stmt = select(Lead.id, Lead.created_at, Lead.lead_origin).where(
        Lead.created_at >= start, Lead.created_at < end)
    if not include_demo:
        cohort_stmt = cohort_stmt.where(Lead.is_demo.is_(False))
    if city_id is not None:
        cohort_stmt = cohort_stmt.where(Lead.requested_city_id == city_id)

    cohort = {row.id: row for row in session.execute(cohort_stmt).all()}
    lead_ids = list(cohort.keys())

    stages = {key: 0 for key, _ in STAGES}
    stages["requests"] = len(lead_ids)

    # Keyed by the stage names themselves, so a stage and the events that fill it cannot drift apart:
    # an earlier version read `answered` into a stage called `responded` and reported zero forever.
    events: dict[str, set] = {key: set() for key, _ in STAGES if key != "requests"}
    first_answer: dict = {}
    leads_with_any_event: set = set()

    if lead_ids:
        rows = session.execute(
            select(LeadEvent.lead_id, LeadEvent.event_type, LeadEvent.created_at)
            .where(LeadEvent.lead_id.in_(lead_ids))
        ).all()
        for lead_id, event_type, created_at in rows:
            leads_with_any_event.add(lead_id)
            if event_type in ASKED_EVENTS:
                events["asked"].add(lead_id)
            if event_type in ANSWERED_EVENTS:
                events["responded"].add(lead_id)
                seen = first_answer.get(lead_id)
                if created_at is not None and (seen is None or created_at < seen):
                    first_answer[lead_id] = created_at
            if event_type in CONFIRMED_EVENTS:
                events["confirmed"].add(lead_id)
            if event_type in QUOTED_EVENTS:
                events["quoted"].add(lead_id)
            if event_type in ACCEPTED_EVENTS:
                events["accepted"].add(lead_id)
            if event_type in BOOKED_EVENTS:
                events["booked"].add(lead_id)
            if event_type in CAME_EVENTS:
                events["came"].add(lead_id)

    # A booking can also exist as a lead status without its event only if the lead was moved by hand;
    # count the status too so the number matches what the desk screen shows.
    if lead_ids:
        booked_by_status = session.execute(
            select(Lead.id).where(Lead.id.in_(lead_ids), Lead.status.in_(("booked", "completed")))
        ).scalars().all()
        events["booked"].update(booked_by_status)
        completed = session.execute(
            select(Lead.id).where(Lead.id.in_(lead_ids), Lead.status == "completed")
        ).scalars().all()
        events["came"].update(completed)

    for key in events:
        stages[key] = len(events[key])

    # Rates against the immediately preceding stage, in the order the stages are defined.
    rates = {}
    ordered = [key for key, _ in STAGES]
    for previous, current in zip(ordered, ordered[1:]):
        rates[f"{current}_per_{previous}"] = _rate(stages[current], stages[previous])

    # Quality: places where the data says two things that cannot both be true. Reported, not hidden.
    quoted_without_confirmation = events["quoted"] - events["confirmed"]
    accepted_without_quote = events["accepted"] - events["quoted"]
    booked_without_acceptance = events["booked"] - events["accepted"]
    came_without_booking = events["came"] - events["booked"]
    silent = len(lead_ids) - len(leads_with_any_event)

    # How fast the first answer came, which is the one lever the desk fully controls.
    gaps = []
    for lead_id, at in first_answer.items():
        created_at = cohort[lead_id].created_at
        if created_at is None or at is None:
            continue
        gap = (at - created_at).total_seconds() / 3600
        if gap >= 0:
            gaps.append(gap)
    gaps.sort()
    median_hours = None
    if gaps:
        middle = len(gaps) // 2
        median_hours = round(gaps[middle] if len(gaps) % 2 else (gaps[middle - 1] + gaps[middle]) / 2, 1)

    return {
        "window": {
            "days": days,
            "from": start.isoformat(),
            "to": end.isoformat(),
            "city_id": str(city_id) if city_id is not None else None,
            "include_demo": bool(include_demo),
            "cohort": "Leads requested in the window, followed to wherever they ended up.",
        },
        "stages": _stage_rows(stages, rates),
        "rates": rates,
        "quality": {
            "leads_without_events": silent,
            "quoted_without_confirmation": len(quoted_without_confirmation),
            "accepted_without_quote": len(accepted_without_quote),
            "booked_without_accepted_quote": len(booked_without_acceptance),
            "came_without_booking": len(came_without_booking),
            "demo_leads_excluded": (0 if include_demo else _demo_count(session, start, end, city_id)),
            "shop_organic_requests": sum(1 for row in cohort.values()
                                         if row.lead_origin == "shop_organic"),
        },
        "median_hours_to_first_answer": median_hours,
    }


def _stage_rows(stages: dict, rates: dict) -> list[dict]:
    """The stages in pipeline order, each with its rate against the one before it."""
    rows = []
    previous_key = None
    for key, label in STAGES:
        rows.append({
            "key": key,
            "label": label,
            "count": stages[key],
            "rate_from_previous": rates.get(f"{key}_per_{previous_key}") if previous_key else None,
        })
        previous_key = key
    return rows


def _demo_count(session: Session, start: datetime, end: datetime, city_id) -> int:
    stmt = select(func.count(Lead.id)).where(
        Lead.created_at >= start, Lead.created_at < end, Lead.is_demo.is_(True))
    if city_id is not None:
        stmt = stmt.where(Lead.requested_city_id == city_id)
    return int(session.execute(stmt).scalar() or 0)
