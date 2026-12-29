"""The operator's day, in one read.

The shop is not buying software. It is buying a pre-qualified driver with money in hand, a size, a
budget and a day - an appointment that is ready to be won. So the desk is not a table of records; it is
a short list of things that turn into appointments, in the order they expire.

Everything here is composition. The queue's ordering, the fairness rotation, the receipt's numbers and
the freshness window all keep their own rules in their own modules; this file only puts them on one
screen and adds the arithmetic an operator would otherwise do in their head at 9am.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from models import City, Lead, LeadNotificationJob

import receipt as receipt_rules
import relay


def _now() -> datetime:
    return datetime.now(timezone.utc)


def today(session: Session, city_slug: Optional[str] = None,
          include_demo: Optional[bool] = None) -> dict:
    """The whole day: what expires, what is owed, what the numbers add up to."""
    queue = relay.queue(session, city_slug, include_demo=include_demo)
    receipts = receipt_rules.receipts_due(session, city_slug)

    # What the operator would otherwise work out by hand: how much of the day is a phone call, how much
    # is one email, and how many shops are owed an explanation of their own value.
    recheck = queue["counts"]["recheck"]
    chase = queue["counts"]["chase"]
    waiting = queue["counts"]["waiting"]
    due = receipts["due_count"]
    can_email = sum(1 for item in queue["awaiting_shop"] if not item["chase"])

    # Failed or unexpectedly old handoffs need a human eye, even though the lead is safely stored.
    pending_query = (select(LeadNotificationJob, Lead).join(Lead, Lead.id == LeadNotificationJob.lead_id)
                     .where(LeadNotificationJob.completed_at.is_(None))
                     .where(or_(LeadNotificationJob.attempts > 0,
                                LeadNotificationJob.created_at < _now() - timedelta(minutes=2))))
    if queue["city_slug"]:
        pending_query = pending_query.join(City, City.id == Lead.requested_city_id).where(City.slug == queue["city_slug"])
    if not queue["include_demo"]:
        pending_query = pending_query.where(Lead.is_demo.is_(False))
    pending_count = session.scalar(select(func.count()).select_from(pending_query.subquery()))
    pending = session.execute(pending_query.order_by(LeadNotificationJob.created_at).limit(10)).all()

    # Same precedence as the queue, and for the same reason: a driver who came back to ask is above the
    # work we are waiting on other people for.
    accepted_to_book = queue["counts"].get("accepted_to_book", 0)
    phone_quotes = queue["counts"].get("phone_quotes", 0)
    visits_to_reconcile = queue["counts"].get("visits_to_reconcile", 0)

    if accepted_to_book:
        headline = queue["next_action"]
    elif recheck:
        headline = queue["next_action"]
    elif chase:
        headline = queue["next_action"]
    elif phone_quotes:
        headline = queue["next_action"]
    elif waiting:
        headline = queue["next_action"]
    elif queue["counts"]["gone"]:
        # A shop said no and nobody has offered the alternative yet. That is a driver waiting on us, so
        # it outranks a receipt: "nothing waiting" would be a lie with a driver on the screen.
        headline = queue["next_action"]
    elif queue["counts"].get("alternatives"):
        headline = queue["next_action"]
    elif visits_to_reconcile:
        headline = queue["next_action"]
    elif due:
        headline = (f"No driver is waiting. {due} shop{'s' if due != 1 else ''} "
                    f"{'are' if due != 1 else 'is'} owed a receipt this week.")
    else:
        headline = "Nothing waiting and no receipt owed. The week is closed."

    return {
        "city": queue["city"],
        "city_slug": queue["city_slug"],
        "include_demo": queue["include_demo"],
        "checked_at": _now().isoformat(),
        "headline": headline,
        "counts": {**queue["counts"], "receipts_due": due,
                   "receipts_sendable": sum(1 for item in receipts["due"])},
        "calls_now": chase,
        "one_email": can_email,
        "notification_attention": {"count": pending_count, "leads": [
            {"lead_id": str(lead.id), "reference": str(lead.id)[:8].upper(), "attempts": job.attempts}
            for job, lead in pending
        ]},
        # The day's work, in the order it expires. Same objects as the queue, so there is one set of
        # rules and no second interpretation of it.
        "accepted_to_book": queue.get("accepted_to_book", []),
        "phone_quotes": queue.get("phone_quotes", []),
        "visits_to_reconcile": queue.get("visits_to_reconcile", []),
        "recheck": queue["recheck"],
        "gone": queue["gone"],
        "alternatives": queue.get("alternatives", []),
        "chase": [item for item in queue["awaiting_shop"] if item["chase"]],
        "waiting": queue["waiting"],
        "awaiting_shop": [item for item in queue["awaiting_shop"] if not item["chase"]],
        "nudge": queue["nudge"],
        "no_offer": queue["no_offer"],
        "receipts": {"due": receipts["due"], "skipped": receipts["skipped"]},
    }
