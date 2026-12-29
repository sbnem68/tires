"""One shop's whole history, in one read.

The supply list answers "what does this shop have live". It cannot answer the question an operator asks
before a call: *what has this shop actually done with us?* Today that history is spread across a lead at
a time - the ask on one panel, the quote on another, the visit on a third - so a shop's record is
reconstructed from memory. This module reads it as one shop.

What it counts, and how each count is defined, so no number here can drift from its meaning:

- **Asks sent**: leads currently assigned to this shop whose ask timestamp is set. A lead reassigned to
  another shop leaves this count, which is deliberate - this is the shop's live relationship, not an
  audit of every shop that was ever rung.
- **Quotes / accepted**: rows in `quotes` for this shop, and how many of those the driver accepted. A
  quote that expired still counts as sent and not accepted, which is the truth. A price is the shop's own
  record and stays with the shop that stood behind it, even if the lead later moves.
- **Bookings**: leads currently assigned here in `booked` or `completed`.
- **Came in**: installs recorded for this shop. A no-show is a lost lead and not an install, so the two
  never merge.
- **Activity**: the audit trail for the leads this shop holds now, filtered to the events that are about
  a shop's work, newest first. The trail follows the lead, so it never splits one request's story between
  two shops. Nothing is summarised away; the operator reads the same events the lead's panel holds.

Read-only. No contact detail beyond what the shop already knows; the driver's phone stays on the lead.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

import routing
from models import Install, Lead, LeadEvent, Quote

# The events that are about a shop's work. `lead_created` and the attribution chatter are deliberately
# absent: a shop's page is a record of what happened between us and them, not a copy of the driver's file.
SHOP_EVENTS = (
    "shop_assigned", "shop_alert_sent", "shop_alert_failed", "shop_asked_by_operator",
    "shop_availability_confirmed", "shop_alternative_offered", "shop_availability_gone",
    "quote_sent", "quote_accepted", "quote_expired", "quote_superseded",
    "booking_confirmed", "driver_released", "release_notified",
    "install_recorded", "driver_no_show", "no_show", "recheck_requested",
)

EVENT_LABELS = {
    "shop_assigned": "Picked as the shop",
    "shop_alert_sent": "Ask sent",
    "shop_alert_failed": "Ask could not be sent",
    "shop_asked_by_operator": "Asked by hand",
    "shop_availability_confirmed": "Shop said yes",
    "shop_alternative_offered": "Offered a different set",
    "shop_availability_gone": "Shop said gone",
    "quote_sent": "Price sent to the driver",
    "quote_accepted": "Driver accepted",
    "quote_expired": "Price expired",
    "quote_superseded": "Price replaced",
    "booking_confirmed": "Visit booked",
    "driver_released": "Directions released",
    "release_notified": "Directions email recorded",
    "install_recorded": "Came in",
    "driver_no_show": "Did not come",
    "no_show": "Did not come",
    "recheck_requested": "Driver asked for a fresh check",
}

OPEN_STATUSES = ("matched", "quoted", "booked")
ACTIVITY_LIMIT = 20
QUOTE_LIMIT = 10
OPEN_LIMIT = 25


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _humanise(event_type: str) -> str:
    """A fallback label, so a new event type appears readable rather than as snake_case."""
    return event_type.replace("_", " ").capitalize()


def _at(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def _count(session: Session, statement) -> int:
    return int(session.scalar(statement) or 0)


def history(session: Session, shop, now: Optional[datetime] = None) -> dict:
    """The shop's counts, its open requests, its recent prices and its activity trail."""
    now = now or _now()

    asks_sent = _count(session, select(func.count(Lead.id)).where(
        Lead.assigned_shop_id == shop.id, Lead.shop_alert_sent_at.is_not(None)))
    quotes_sent = _count(session, select(func.count(Quote.id)).where(
        Quote.shop_id == shop.id, Quote.sent_at.is_not(None)))
    quotes_accepted = _count(session, select(func.count(Quote.id)).where(
        Quote.shop_id == shop.id, Quote.accepted_at.is_not(None)))
    bookings = _count(session, select(func.count(Lead.id)).where(
        Lead.assigned_shop_id == shop.id, Lead.status.in_(("booked", "completed"))))
    installs = _count(session, select(func.count(Install.id)).where(Install.shop_id == shop.id))

    open_rows = session.scalars(
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.assigned_shop_id == shop.id, Lead.status.in_(OPEN_STATUSES))
        .order_by(Lead.created_at.asc())
        .limit(OPEN_LIMIT)
    ).unique().all()

    open_leads = [{
        "id": str(lead.id),
        "reference": str(lead.id)[:8].upper(),
        "status": lead.status,
        "city": lead.requested_city.name if lead.requested_city else None,
        "need_label": routing.NEED_LABELS.get(lead.need_type, lead.need_type),
        "tire_size": lead.tire_size,
        "created_at": _at(lead.created_at),
        "asked_at": _at(lead.shop_alert_sent_at),
        "released": lead.released_at is not None,
    } for lead in open_rows]

    quote_rows = session.execute(
        select(Quote, Lead.id)
        .join(Lead, Lead.id == Quote.lead_id)
        .where(Quote.shop_id == shop.id)
        .order_by(Quote.created_at.desc())
        .limit(QUOTE_LIMIT)
    ).all()

    recent_quotes = [{
        "id": str(quote.id),
        "lead_reference": str(lead_id)[:8].upper(),
        "status": quote.status,
        "package_type": quote.package_type,
        "tire_size": quote.tire_size,
        "price_all_in_cents": quote.price_all_in_cents,
        "sent_at": _at(quote.sent_at),
        "accepted_at": _at(quote.accepted_at),
        "expires_at": _at(quote.expires_at),
        "is_demo": bool(quote.is_demo),
    } for quote, lead_id in quote_rows]

    event_rows = session.execute(
        select(LeadEvent, Lead.id)
        .join(Lead, Lead.id == LeadEvent.lead_id)
        .where(Lead.assigned_shop_id == shop.id, LeadEvent.event_type.in_(SHOP_EVENTS))
        .order_by(LeadEvent.created_at.desc())
        .limit(ACTIVITY_LIMIT)
    ).all()

    activity = [{
        "at": _at(event.created_at),
        "type": event.event_type,
        "label": EVENT_LABELS.get(event.event_type, _humanise(event.event_type)),
        "lead_reference": str(lead_id)[:8].upper(),
        "actor": event.actor,
        "notes": event.notes,
    } for event, lead_id in event_rows]

    return {
        "checked_at": now.isoformat(),
        "counts": {
            "asks_sent": asks_sent,
            "quotes_sent": quotes_sent,
            "quotes_accepted": quotes_accepted,
            "bookings": bookings,
            "installs": installs,
            "open_requests": len(open_leads),
        },
        "open_leads": open_leads,
        "recent_quotes": recent_quotes,
        "activity": activity,
    }
