"""What happened after the booking: the driver came, or did not.

Why this exists
---------------
Everything up to the booking is measurable, and then the trail stops. A lead that was booked and
installed and a lead that was booked and never showed look identical in the database, which means the
shop cannot tell a tire-kicker from a customer, and the receipt at `/admin/shops/{id}/receipt` counts
"booked" as if it were money.

The proposal (`PROPOSAL_SHOP_RELAY.md`, item E) named this as the real fix and the deposit as the wrong
instrument: what is missing is a measurement, not a payment. So this module records exactly one thing,
once, after the visit was supposed to happen:

    booked -> came  -> an Install exists, the shop owes the referral, the lead is completed
    booked -> gone  -> the lead is lost with the reason "did not come", and nothing is invented

It is deliberately operator-driven and single-shot. It cannot be recorded before a booking, it cannot
be recorded twice, and it never touches a price, a quote or a shop's listing.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import quotes as quote_rules
from models import FOUNDING_FREE_INSTALLS, Install, Lead, LeadEvent, Shop

# The two events a receipt reads. Named here so `receipt.py` and this module cannot disagree.
CAME_EVENT = "install_recorded"
NO_SHOW_EVENT = "driver_no_show"

CAME_LABEL = "Came and had the tires fitted"
NO_SHOW_LABEL = "Did not come"


class VisitError(Exception):
    """A visit that cannot be recorded, with the sentence the screen shows."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _monday(day: date) -> date:
    """The shop's statement week starts on the Monday of the visit, the same as the receipt's period."""
    return day - timedelta(days=day.weekday())


def _event(session: Session, lead: Lead, event_type: str, actor: str = "operator",
           notes: Optional[str] = None, payload: Optional[dict] = None) -> None:
    session.add(LeadEvent(lead_id=lead.id, event_type=event_type, actor=actor, notes=notes,
                          payload=payload or {}))


def blocked_reason(session: Session, lead: Lead) -> Optional[str]:
    """Why this visit cannot be recorded yet, or None when it can. Never bypassed by the screen."""
    install = session.scalar(select(Install).where(Install.lead_id == lead.id))
    if install is not None:
        return "This visit is already recorded as one where the driver came."
    if lead.status == "completed":
        return "This lead is already completed."
    if lead.status == "lost":
        return f"This lead is closed ({lead.lost_reason or 'no reason recorded'})."
    if lead.status != "booked":
        return "Only a booked visit can be marked as came or did not come."
    if quote_rules.current_quote(session, lead) is None:
        return "There is no quote on this lead to record a visit against."
    return None


def appointment_schedule(session: Session, lead: Lead) -> dict:
    """When the visit is due, and whether that moment has not arrived yet.

    The desk displays this state, and the server requires an explicit override and a
    non-empty audit note for both early arrivals and early no-shows. A genuine early
    arrival remains possible; the business must approve this policy before release.
    """
    quote = quote_rules.current_quote(session, lead)
    appointment = quote.appointment_at if quote is not None else None
    if appointment is None:
        return {"appointment_at": None, "appointment_in_future": False}
    aware = appointment if appointment.tzinfo is not None else appointment.replace(tzinfo=timezone.utc)
    return {"appointment_at": aware.isoformat(), "appointment_in_future": aware > _now()}


def state(session: Session, lead: Lead) -> dict:
    """What the operator screen needs: can this be recorded, and what was recorded."""
    install = session.scalar(select(Install).where(Install.lead_id == lead.id))
    events = session.scalars(
        select(LeadEvent).where(LeadEvent.lead_id == lead.id,
                                LeadEvent.event_type.in_((CAME_EVENT, NO_SHOW_EVENT)))
        .order_by(LeadEvent.created_at.desc())
    ).all()
    recorded = None
    if install is not None:
        recorded = {
            "came": True,
            "at": install.completed_at.isoformat() if install.completed_at else None,
            "referral_fee_cents": install.referral_fee_cents,
            "install_value_cents": install.install_value_cents,
            "label": CAME_LABEL,
        }
    elif events:
        event = events[0]
        recorded = {
            "came": False,
            "at": event.created_at.isoformat() if event.created_at else None,
            "referral_fee_cents": 0,
            "install_value_cents": 0,
            "label": NO_SHOW_LABEL,
            "note": event.notes,
        }
    return {
        "lead_status": lead.status,
        "can_record": blocked_reason(session, lead) is None,
        "blocked": blocked_reason(session, lead),
        "recorded": recorded,
        **appointment_schedule(session, lead),
    }


def founding_free_installs_left(session: Session, shop: Shop) -> int:
    """How many of a founding partner's free completed installs are still unused.

    A free install is counted only when it was actually granted: the install row carries
    `founding_free_install`, so an install that was already $0 (a shop-link driver) and demo data
    never use one up. A shop that is not a founding partner always gets 0, which is why the waiver
    cannot switch itself on for anyone else.
    """
    if not shop.founding_partner:
        return 0
    used = session.scalar(
        select(func.count())
        .select_from(Install)
        .where(
            Install.shop_id == shop.id,
            Install.is_demo.is_(False),
            Install.founding_free_install.is_(True),
        )
    ) or 0
    return max(0, FOUNDING_FREE_INSTALLS - int(used))


def record(session: Session, lead: Lead, came: bool, body: Optional[dict] = None,
           actor: str = "operator") -> dict:
    """Record that the driver came or did not, once.

    `came=True` is what creates the Install: the only place in the build where a referral fee is owed.
    The value defaults to the quote's all-in price because that is what the driver actually paid, and
    the fee comes from the shop's own terms by package, never from a percentage of the price. A
    founding partner's first completed installs are free, and the install row records the waiver so
    the promise can be counted rather than guessed at.
    """
    body = body or {}
    reason = blocked_reason(session, lead)
    if reason:
        raise VisitError(reason, 409)

    quote = quote_rules.current_quote(session, lead)
    if quote is None:  # defensive: blocked_reason already covered it
        raise VisitError("There is no quote on this lead to record a visit against.", 409)
    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    if shop is None:
        raise VisitError("This lead is not with a shop, so there is nothing to record.", 409)

    note = (str(body.get("note") or "").strip())[:500]
    schedule = appointment_schedule(session, lead)
    if schedule["appointment_in_future"]:
        if body.get("early_override") is not True or not note:
            raise VisitError("The appointment is in the future. Confirm the early record and explain what happened.", 409)
        _event(session, lead, "early_visit_override", actor=actor, notes=note,
               payload={"came": came, "appointment_at": schedule["appointment_at"]})
    appointment = quote.appointment_at.isoformat() if quote.appointment_at else None

    if came:
        founding_free_install = False
        if lead.lead_origin == "shop_organic" and (
            lead.shop_link_shop_id is None or lead.shop_link_shop_id == shop.id
        ):
            fee = 0
        else:
            fee = (shop.referral_fee_set_cents if quote.package_type == "set_of_4"
                   else shop.referral_fee_pair_cents)
            # A founding partner's first completed installs are free, and the row says so, so the
            # waiver is countable and auditable rather than an inference from a $0 fee.
            if founding_free_installs_left(session, shop) > 0:
                fee = 0
                founding_free_install = True
        value = body.get("install_value_cents")
        try:
            value = int(value) if value not in (None, "") else int(quote.price_all_in_cents)
        except (TypeError, ValueError):
            raise VisitError("The installed value must be a whole number of cents.")
        if value <= 0:
            raise VisitError("The installed value must be more than zero.")

        install = Install(
            lead_id=lead.id, quote_id=quote.id, shop_id=shop.id,
            package_type=quote.package_type, tire_size=quote.tire_size,
            install_value_cents=value, referral_fee_cents=fee,
            completed_at=_now(), statement_week_start=_monday(_now().date()),
            payment_status="pending", is_demo=bool(lead.is_demo or shop.is_demo), notes=note or None,
            founding_free_install=founding_free_install,
        )
        session.add(install)
        lead.status = "completed"
        _event(session, lead, CAME_EVENT, actor=actor, notes=note or None, payload={
            "quote_id": str(quote.id), "shop_id": str(shop.id),
            "package_type": quote.package_type, "tire_size": quote.tire_size,
            "install_value_cents": value, "referral_fee_cents": fee,
            "founding_free_install": founding_free_install,
            "appointment_at": appointment, "lead_status": "completed",
        })
    else:
        lead.status = "lost"
        lead.lost_reason = (note or "Driver did not come to the booked visit")[:200]
        _event(session, lead, NO_SHOW_EVENT, actor=actor, notes=note or None, payload={
            "quote_id": str(quote.id), "shop_id": str(shop.id),
            "appointment_at": appointment, "lead_status": "lost",
        })

    session.flush()
    return state(session, lead)
