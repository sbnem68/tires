"""Where every request stands, in one read.

The desk already answers "what expires next" (`desk.today`) and "what did the funnel do"
(`metrics.funnel`). Neither answers the question an operator asks when a driver rings back: *where is
this one now?* Today that answer is a status filter and a memory. This module puts every open request in
the stage it actually stands in, oldest first inside each stage, so a week of chasing is visible as a
shape instead of a list.

Rules, and why they are rules:

1. **The stage is the lead's own status.** No second vocabulary is invented here. A card appears under
   the status the database holds, so the board cannot disagree with the lead's own page.
2. **Age is measured, never estimated.** `age_minutes` is the clock from `created_at` to this read; a
   lead with no `created_at` (impossible in practice, but honest in code) has no age rather than zero.
3. **Nothing is inferred about a shop's answer.** A stage says the ask was sent, not what came back; the
   answer lives on the lead's panel, and a board that guessed it would be a board that lies.
4. **Read-only.** This module and its route write nothing, send nothing and count nothing per visitor.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

import notifications
import routing
from models import City, Lead, Shop

# The order the day is read in: the earliest stage first, and the two closed stages last so a busy
# week's history never pushes today's work off the right-hand edge of the screen.
STAGES = (
    ("new", "New"),
    ("matched", "Matched"),
    ("quoted", "Quoted"),
    ("booked", "Booked"),
    ("completed", "Came in"),
    ("lost", "Lost"),
    ("needs_operator_review", "Needs a look"),
)

STAGE_KEYS = tuple(key for key, _ in STAGES)
MAX_LIMIT = 500


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _minutes_since(moment: Optional[datetime], now: datetime) -> Optional[int]:
    """Whole minutes, or None when there is no honest start to measure from."""
    if moment is None:
        return None
    if moment.tzinfo is None:  # a naive column read back from the database is UTC by contract
        moment = moment.replace(tzinfo=timezone.utc)
    return max(0, int((now - moment).total_seconds() // 60))


def _card(lead: Lead, city_name: Optional[str], shop_name: Optional[str], now: datetime) -> dict:
    """One request, as the board needs it: what it is, how long it has been open, and how far it got.

    Deliberately no contact detail: the board is an index, and the lead's own panel is the one place a
    driver's phone number is shown, so a screenshot of the board can never leak one.
    """
    return {
        "id": str(lead.id),
        "reference": str(lead.id)[:8].upper(),
        "status": lead.status,
        "city": city_name,
        "need": lead.need_type,
        "need_label": routing.NEED_LABELS.get(lead.need_type, lead.need_type),
        "vehicle": notifications.vehicle_summary(lead),
        "tire_size": lead.tire_size,
        "urgency": lead.urgency,
        "age_minutes": _minutes_since(lead.created_at, now),
        "recheck_requested": lead.recheck_requested_at is not None,
        "shop": shop_name,
        "asked": lead.shop_alert_sent_at is not None,
        "released": lead.released_at is not None,
        "arrival_reference": lead.arrival_reference,
        "is_demo": bool(lead.is_demo),
    }


def board(session: Session, city: Optional[City] = None, limit: int = 200,
          include_demo: Optional[bool] = None) -> dict:
    """Every request, bucketed by the stage it stands in.

    `limit` bounds the read, newest requests first, so a long history cannot make the screen slow; the
    count on each column is the count of what was read, and `truncated` says so when the bound bit.
    `include_demo` defaults to False in production and True in staging/development so staging desks
    never empty while production stays free of demo noise.
    """
    import settings

    show_demo = (not settings.is_production()) if include_demo is None else bool(include_demo)
    limit = max(1, min(limit, MAX_LIMIT))
    query = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .order_by(Lead.created_at.desc())
        .limit(limit)
    )
    if city is not None:
        query = query.where(Lead.requested_city_id == city.id)
    if not show_demo:
        query = query.where(Lead.is_demo.is_(False))
    rows = session.scalars(query).unique().all()

    # One extra read for the shop names, because the board shows forty cards and forty lazy loads is a
    # screen that arrives in pieces.
    shop_ids = {lead.assigned_shop_id for lead in rows if lead.assigned_shop_id}
    shop_names = {}
    if shop_ids:
        shop_names = dict(session.execute(
            select(Shop.id, Shop.name).where(Shop.id.in_(shop_ids))
        ).all())

    now = _now()
    buckets = {key: [] for key in STAGE_KEYS}
    for lead in rows:
        # An unknown status is a data defect, not a lead to hide: it goes to the last column so somebody
        # sees it instead of it silently falling off the board.
        buckets.get(lead.status, buckets["needs_operator_review"]).append(
            _card(lead, lead.requested_city.name if lead.requested_city else None,
                  shop_names.get(lead.assigned_shop_id), now)
        )

    stages = []
    for key, label in STAGES:
        cards = sorted(buckets[key], key=lambda card: card["age_minutes"] or 0, reverse=True)
        ages = [card["age_minutes"] for card in cards if card["age_minutes"] is not None]
        stages.append({
            "key": key,
            "label": label,
            "count": len(cards),
            "oldest_minutes": max(ages) if ages else None,
            "leads": cards,
        })

    return {
        "city": city.name if city is not None else "All cities",
        "city_slug": city.slug if city is not None else None,
        "include_demo": show_demo,
        "checked_at": now.isoformat(),
        "total": len(rows),
        "truncated": len(rows) >= limit,
        "counts": {stage["key"]: stage["count"] for stage in stages},
        "stages": stages,
    }
