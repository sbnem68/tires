"""Checkpoint 8: the quote and the booking that sit on top of a recorded confirmation.

The product model in `ROADMAP.md` section 1a is binding: the driver finds the tires first, the
request is the gate, and availability is confirmed with the shop after the ask. This module is the
last step of that path, and it keeps the same shape as `routing.py`:

    confirmed availability -> a quote with its 72-hour expiry -> an accepted quote -> a booking

Nothing here publishes an offer, changes a price the shop did not give, contacts a driver, or books
anything a shop has not already confirmed. Every step writes a `LeadEvent`, so a booked lead carries
its own audit trail: who quoted, at what price, until when, and when the driver said yes.

Two rules are enforced in code rather than in the screen:

1. A quote cannot exist without a confirmation, and it is priced from what the shop said.
2. A booking cannot exist without an accepted, unexpired quote. `routing.booking_blocked_reason`
   still runs first, so the confirmation gate is never bypassed by taking this path.
"""
from __future__ import annotations

import secrets
import re
import uuid
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import offers as offer_rules
import photos as photo_rules
import routing
from models import City, EmailMessage, Lead, LeadEvent, Quote, Shop, ShopOffer

# The roadmap's expiry for a driver-facing quote. Three days is long enough for a driver to decide
# and short enough that a shop's price is still the price it gave.
QUOTE_TTL_HOURS = 72

# A quote holds for 72 hours, but the price behind it was only true on the day it was checked. A
# driver can ask for a fresh check: not before the price is a day old (there is nothing to refresh),
# and not more than once every few hours (the same driver must not ring the bell every minute).
RECHECK_MIN_AGE_HOURS = 24
RECHECK_COOLDOWN_HOURS = 6

MAX_PRICE_CENTS = routing.MAX_PRICE_CENTS

PACKAGE_LABELS = offer_rules.PACKAGE_LABELS

# "All in" is the whole promise, and the only way a driver can check it is to see the parts. The
# shop's own flags are the answer; a flag that is false is shown as not included rather than hidden,
# because a quote that quietly omits disposal is the kind of surprise that turns a visit into a review.
INCLUSIONS = (
    ("includes_tires", "The tires"),
    ("includes_mounting", "Mounting"),
    ("includes_balancing", "Balancing"),
    ("includes_disposal", "Taking the old tires away"),
    ("includes_taxes", "Taxes"),
)

# Statuses that mean "this quote is still the one the driver is looking at".
LIVE_QUOTE_STATUSES = ("draft", "sent", "accepted")


class QuoteError(Exception):
    """A refusal the operator can act on, with the HTTP status the route should return."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _token() -> str:
    return secrets.token_urlsafe(24)


def _aware(value) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value


def _appointment_input(session: Session, lead: Lead, value) -> Optional[datetime]:
    city = session.get(City, lead.requested_city_id)
    try:
        return routing._appointment(value, city.timezone if city else "America/Toronto")
    except routing.RoutingError as exc:
        raise QuoteError(exc.message, exc.status_code) from exc


def _event(session: Session, lead: Lead, event_type: str, actor: str = "operator",
           notes: Optional[str] = None, payload: Optional[dict] = None) -> None:
    session.add(LeadEvent(lead_id=lead.id, event_type=event_type, actor=actor, notes=notes,
                          payload=payload or {}))


def _shop(session: Session, lead: Lead) -> Shop:
    if lead.assigned_shop_id is None:
        raise QuoteError("No shop has been asked yet, so there is nothing to quote.", 409)
    shop = session.get(Shop, lead.assigned_shop_id)
    if shop is None:
        raise QuoteError("The assigned shop no longer exists. Ask another shop first.", 409)
    return shop


def _offer(session: Session, lead: Lead) -> Optional[ShopOffer]:
    """Use the assigned set, never a different set from the same shop."""
    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    return routing._assigned_offer(session, lead, shop) if shop else None


def quote_blocked_reason(lead: Lead) -> Optional[str]:
    """Why a quote cannot be drawn yet, or None when one can. The confirmation gate, in words."""
    if lead.status in ("lost", "completed"):
        return "This lead is closed."
    if lead.assigned_shop_id is None:
        return "No shop has been asked yet."
    if lead.shop_confirmed_at is None:
        return "The shop has not confirmed this set is still available."
    if not (lead.shop_confirmation or {}).get("price_all_in_cents"):
        return "The confirmation has no price on it, so there is nothing to quote."
    if not routing.package_for(lead):
        return "A quote is for a pair or a set of four; this request is not."
    return None


def expire_stale(session: Session, lead: Lead) -> list[Quote]:
    """Close out quotes whose 72 hours ran out. Cheap, idempotent, and called before every read."""
    now = _now()
    stale = [
        q for q in session.scalars(select(Quote).where(Quote.lead_id == lead.id)).all()
        if q.status == "sent" and q.expires_at is not None and _aware(q.expires_at) <= now
    ]
    for quote in stale:
        quote.status = "expired"
        _event(session, lead, "quote_expired", payload={
            "quote_id": str(quote.id), "expires_at": _aware(quote.expires_at).isoformat()})
    if stale:
        session.flush()
    return stale


def current_quote(session: Session, lead: Lead) -> Optional[Quote]:
    """The newest quote that is still meaningful: draft, sent or accepted, newest first."""
    expire_stale(session, lead)
    rows = session.scalars(
        select(Quote).where(Quote.lead_id == lead.id, Quote.status.in_(LIVE_QUOTE_STATUSES))
        .order_by(Quote.created_at.desc(), Quote.id.desc())
    ).all()
    return rows[0] if rows else None


def serialize(quote: Quote) -> dict:
    expires_at = _aware(quote.expires_at)
    seconds_left = None
    if expires_at is not None:
        seconds_left = int((expires_at - _now()).total_seconds())
    return {
        "id": str(quote.id),
        "status": quote.status,
        "package_type": quote.package_type,
        "package_label": PACKAGE_LABELS.get(quote.package_type, quote.package_type),
        "tire_count": quote.tire_count,
        "brand": quote.brand,
        "condition": quote.condition,
        "tire_size": quote.tire_size,
        "price_all_in_cents": quote.price_all_in_cents,
        "price_display": f"${quote.price_all_in_cents / 100:,.2f}",
        "appointment_at": _aware(quote.appointment_at).isoformat() if quote.appointment_at else None,
        "counter_contact_name": quote.counter_contact_name,
        "sent_at": _aware(quote.sent_at).isoformat() if quote.sent_at else None,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "expires_in_seconds": seconds_left,
        "expired": bool(expires_at is not None and seconds_left is not None and seconds_left <= 0),
        "accepted_at": _aware(quote.accepted_at).isoformat() if quote.accepted_at else None,
        "public_token": quote.public_token,
        "is_demo": quote.is_demo,
    }


def inclusions(offer: Optional[ShopOffer]) -> list[dict]:
    """What the price covers, from the shop's own flags. Empty when there is no offer to read."""
    if offer is None:
        return []
    return [{"label": label, "included": bool(getattr(offer, field, False))}
            for field, label in INCLUSIONS]


def checked(session: Session, lead: Lead) -> dict:
    """Who confirmed the price, and when. The one thing a listing site cannot fake."""
    confirmation = lead.shop_confirmation or {}
    return {
        "confirmed_at": (_aware(lead.shop_confirmed_at).isoformat()
                         if lead.shop_confirmed_at else None),
        "confirmed_by": confirmation.get("via") or "operator",
        "note": confirmation.get("note"),
        # A time the shop named, already resolved to a date. Absent when the shop did not say.
        "window": confirmation.get("window_label"),
    }


def public_checked(session: Session, lead: Lead) -> dict:
    """Expose only known-format operational details, never a free-form shop note."""
    values = checked(session, lead)
    window = values.get("window") or ""
    if not re.fullmatch(r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) [0-3][0-9] "
                        r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec), "
                        r"(?:morning|afternoon)", window):
        window = None
    return {"confirmed_at": values["confirmed_at"],
            "confirmed_by": values["confirmed_by"] if values["confirmed_by"] in ("shop", "operator") else "operator",
            "window": window}


def mask_email(address: Optional[str]) -> str:
    """``j•••@gmail.com``: enough that a driver recognises their own address, not enough to harvest
    one from a link that was forwarded. The full address never leaves the server on this path."""
    address = (address or "").strip()
    if "@" not in address:
        return ""
    local, _, domain = address.partition("@")
    if not local:
        return ""
    return f"{local[0]}•••@{domain}" if domain else ""


def _quote_email_attempts(session: Session, quote: Quote) -> list[LeadEvent]:
    """Sends of *this* quote's link, newest first, so the page can report attempts separately
    rather than assuming the message arrived because we asked for it.

    A lead can carry more than one quote - a re-quote after the shop changed its price is ordinary -
    so the newest send event on the lead is not necessarily about this quote. Matching the recorded
    ``quote_id`` is what keeps a superseded quote's successful send from being reported as this one's.
    """
    rows = session.scalars(
        select(LeadEvent)
        .where(LeadEvent.lead_id == quote.lead_id,
               LeadEvent.event_type.in_(("quote_sent", "quote_resent")))
        .order_by(LeadEvent.created_at.desc(), LeadEvent.id.desc())
    ).all()
    # Creation is also named quote_sent, but has no delivery result.
    attempts = [row for row in rows if str((row.payload or {}).get("quote_id")) == str(quote.id)
                and "delivered" in (row.payload or {}) and "transport" in (row.payload or {})]
    def attempted(row):
        value = (row.payload or {}).get("attempted_at")
        try:
            return _aware(datetime.fromisoformat(value)) if value else _aware(row.created_at)
        except (ValueError, TypeError):
            return _aware(row.created_at)
    return sorted(attempts, key=lambda row: (attempted(row), str(row.id)), reverse=True)


def _emailed(payload: dict) -> bool:
    """True only when a message actually left through a real mailbox.

    The console transport writes to a log, so on staging nothing reaches the driver. A page that says
    "we emailed you" while mail is going to a log is the exact untruth this slice exists to remove.
    SMTP, Resend and Postmark all hand the message to a provider, so all three count; a hardcoded
    "smtp" here would call an HTTPS delivery a non-event and tell the driver we never wrote.
    """
    import notifications

    return bool(payload.get("delivered")) and payload.get("transport") in notifications.REAL_TRANSPORTS


def email_state(session: Session, quote: Quote, lead: Optional[Lead]) -> dict:
    """What the driver is told about the email: whether we have an address, what left, and whether
    they can ask for it again. The token holder may read this and nothing more about the contact."""
    address = (lead.email or "").strip() if lead is not None else ""
    attempts = _quote_email_attempts(session, quote) if lead is not None else []
    last = attempts[0] if attempts else None
    payload = (last.payload or {}) if last is not None else {}
    previously_accepted = any(_emailed(row.payload or {}) for row in attempts)
    attempted_at = None
    if last is not None:
        attempted_at = _aware(last.created_at)
    elif quote.sent_at is not None:
        attempted_at = _aware(quote.sent_at)
    expires_at = _aware(quote.expires_at)
    live = quote.status == "sent" and (expires_at is None or expires_at > _now())
    return {
        "on_file": bool(address),
        "masked_to": mask_email(address),
        # True only when a message left through SMTP. On the console transport this stays false,
        # because a log line is not an email and the driver would be waiting for nothing.
        "emailed": _emailed(payload),
        "ever_provider_accepted": previously_accepted,
        "delivery_status": ("provider_accepted" if _emailed(payload) else
                            "failed" if last is not None else "unknown"),
        "sent_at": attempted_at.isoformat() if attempted_at else None,
        "can_resend": bool(address) and live,
    }


def create(session: Session, lead: Lead, body: Optional[dict] = None,
           actor: str = "operator") -> dict:
    """Draw the driver-facing quote from what the shop confirmed.

    The price comes from the confirmation unless the operator overrides it, because the shop's
    answer is the only price that exists. Overriding is allowed and recorded: a shop sometimes
    corrects a number on the phone, and pretending it cannot happen would push that into chat.
    """
    body = body or {}
    reason = quote_blocked_reason(lead)
    if reason:
        raise QuoteError(reason, 409)

    shop = _shop(session, lead)
    confirmation = lead.shop_confirmation or {}
    offer = _offer(session, lead)
    if offer is None:
        raise QuoteError("Select the shop's actual offer before creating a quote.", 409)
    requested_size = offer_rules.normalize_size(lead.tire_size or "")
    # A size we cannot parse (a flotation listing, a load index) is unknown, not "different": an
    # empty string in this set used to block every metric quote against such a listing.
    listed_sizes = {normalized for normalized in
                    (offer_rules.normalize_size(size) for size in (offer.tire_sizes or [])) if normalized}
    if requested_size and listed_sizes and requested_size not in listed_sizes:
        raise QuoteError("The selected offer is a different size. Review fitment and confirm the driver's size before quoting.", 409)
    package = offer.package_type or routing.package_for(lead)
    if package not in ("pair", "set_of_4"):
        raise QuoteError("A quote is for a pair or a set of four; this request is not.", 409)

    price = body.get("price_all_in_cents")
    if price in (None, ""):
        price = confirmation.get("price_all_in_cents")
    try:
        price = int(price)
    except (TypeError, ValueError):
        raise QuoteError("Price must be a whole number of cents.")
    if not (0 < price <= MAX_PRICE_CENTS):
        raise QuoteError("Price must be between $0.01 and $10,000.")

    existing = current_quote(session, lead)
    if existing is not None:
        if existing.status == "accepted":
            raise QuoteError("The driver has already accepted this quote. Book it, or record what "
                             "went wrong before quoting again.", 409)
        existing.status = "superseded"
        _event(session, lead, "quote_superseded", actor=actor, payload={"quote_id": str(existing.id)})

    brand = (body.get("brand") or (offer.brand if offer else "") or "").strip()[:80]
    if not brand:
        brand = f"As quoted by {shop.name}"[:80]
    # The driver's own size only. The offer's size is not a substitute: a quote that names a size
    # the driver never gave is exactly the kind of promise the product model forbids.
    tire_size = (body.get("tire_size") or lead.tire_size or "").strip()[:40]
    if not tire_size:
        raise QuoteError("The request has no tire size, so a quote would be ambiguous.")
    condition = (body.get("condition") or (offer.condition if offer else "") or "new")
    if condition not in ("new", "used"):
        raise QuoteError("Condition must be new or used.")
    appointment = _appointment_input(session, lead, body.get("appointment_at")) or _aware(confirmation.get("appointment_at"))

    now = _now()
    quote = Quote(
        lead_id=lead.id,
        shop_id=shop.id,
        offer_id=offer.id if offer else None,
        public_token=_token(),
        status="sent",
        package_type=package,
        tire_count=2 if package == "pair" else 4,
        brand=brand,
        condition=condition,
        tire_size=tire_size,
        price_all_in_cents=price,
        appointment_at=appointment,
        counter_contact_name=(str(body.get("counter_contact_name") or "").strip()[:120] or None),
        sent_at=now,
        expires_at=now + timedelta(hours=QUOTE_TTL_HOURS),
        is_demo=bool(lead.is_demo or shop.is_demo),
    )
    session.add(quote)
    if lead.status in ("new", "matched"):
        lead.status = "quoted"
    session.flush()

    _event(session, lead, "quote_sent", actor=actor, payload={
        "quote_id": str(quote.id), "shop_id": str(shop.id), "shop_name": shop.name,
        "price_all_in_cents": price, "package_type": package,
        "expires_at": _aware(quote.expires_at).isoformat(),
    })
    session.flush()
    return state(session, lead)


def accept(session: Session, lead: Lead, quote_id, body: Optional[dict] = None,
           actor: str = "operator") -> dict:
    """The driver said yes. Recorded by the operator; the public API stays read-only."""
    body = body or {}
    quote = _quote_or_404(session, lead, quote_id)
    expire_stale(session, lead)
    if quote.status == "expired":
        raise QuoteError("This quote expired. Send a fresh one before booking.", 409)
    if quote.status == "accepted":
        raise QuoteError("This quote is already accepted.", 409)
    if quote.status != "sent":
        raise QuoteError("Only a sent quote can be accepted.", 409)

    quote.status = "accepted"
    quote.accepted_at = _now()
    note = (str(body.get("note") or "").strip())[:500]
    _event(session, lead, "quote_accepted", actor=actor, notes=note or None, payload={
        "quote_id": str(quote.id), "price_all_in_cents": quote.price_all_in_cents,
        "shop_id": str(quote.shop_id)})
    session.flush()
    return state(session, lead)


def _quote_or_404(session: Session, lead: Lead, quote_id) -> Quote:
    if quote_id in (None, ""):
        quote = current_quote(session, lead)
        if quote is None:
            raise QuoteError("There is no quote on this lead yet.", 404)
        return quote
    try:
        quote_uuid = uuid.UUID(str(quote_id))
    except (ValueError, TypeError, AttributeError):
        raise QuoteError("That is not a quote id.")
    quote = session.get(Quote, quote_uuid)
    if quote is None or quote.lead_id != lead.id:
        raise QuoteError("Quote not found on this lead.", 404)
    return quote


def _tz(tz_name: str = "America/Toronto"):
    try:
        return ZoneInfo(tz_name or "America/Toronto")
    except ZoneInfoNotFoundError:
        return timezone.utc


def booked_count_for_day(session: Session, shop_id, target_dt: datetime,
                         tz_name: str = "America/Toronto",
                         exclude_lead_id=None) -> int:
    """How many booked or already-completed visits this shop holds on the appointment's local calendar day."""
    zone = _tz(tz_name)
    local_day = _aware(target_dt).astimezone(zone).date()
    # Both midnights converted independently: a local day is 23 or 25 hours long across a daylight-saving
    # transition, so adding a fixed 24 hours to the UTC instant of midnight can land in the wrong local day
    # and miscount the shop's capacity.
    day_start = datetime(local_day.year, local_day.month, local_day.day, tzinfo=zone).astimezone(timezone.utc)
    next_day = local_day + timedelta(days=1)
    day_end = datetime(next_day.year, next_day.month, next_day.day, tzinfo=zone).astimezone(timezone.utc)
    stmt = (
        select(func.count(func.distinct(Lead.id)))
        .select_from(Lead)
        .join(Quote, Quote.lead_id == Lead.id)
        .where(
            Lead.assigned_shop_id == shop_id,
            Lead.status.in_(("booked", "completed")),
            Quote.shop_id == shop_id,
            Quote.status == "accepted",
            Quote.appointment_at >= day_start,
            Quote.appointment_at < day_end,
        )
    )
    if exclude_lead_id is not None:
        stmt = stmt.where(Lead.id != exclude_lead_id)
    return int(session.scalar(stmt) or 0)


def capacity_for_appointment(session: Session, shop: Optional[Shop],
                             appointment: Optional[datetime],
                             tz_name: str = "America/Toronto",
                             exclude_lead_id=None) -> Optional[dict]:
    """Bay-load snapshot for one shop and appointment day."""
    if shop is None or appointment is None:
        return None
    cap = int(shop.install_capacity_per_day or 0)
    zone = _tz(tz_name)
    local_day = _aware(appointment).astimezone(zone).date()
    booked = booked_count_for_day(session, shop.id, appointment, tz_name, exclude_lead_id=exclude_lead_id)
    return {
        "date": local_day.isoformat(),
        "booked": booked,
        "capacity": cap,
        # Zero and unknown capacity are both refusals at booking time. NULL means the shop never told
        # us its daily capacity; an explicit 0 means it can take no installs. Neither is permission to
        # book, so `book()` requires a noted, shop-confirmed override for both. `full` only covers a
        # positive capacity that is used up, because 0 is already caught by the unknown/zero branch.
        "full": bool(cap > 0 and booked >= cap),
    }


def booking_blocked_reason(session: Session, lead: Lead) -> Optional[str]:
    """The confirmation gate first, then the quote gate. Never bypassed by the screen alone."""
    if lead.status == "booked":
        return "This lead is booked."
    if lead.status == "completed":
        return "This visit is completed."
    confirmation_block = routing.booking_blocked_reason(lead)
    if confirmation_block:
        return confirmation_block
    quote = current_quote(session, lead)
    if quote is None:
        return "No quote has been sent yet."
    if quote.status == "expired":
        return "The quote expired. Send a fresh one."
    if quote.status != "accepted":
        return "The driver has not accepted the quote yet."
    if quote.expires_at is not None and _aware(quote.expires_at) <= _now():
        return "The quote expired. Send a fresh one."
    return None


def book(session: Session, lead: Lead, body: Optional[dict] = None,
         actor: str = "operator") -> dict:
    """Book the visit. Refuses without a confirmation, and again without an accepted quote."""
    body = body or {}
    reason = booking_blocked_reason(session, lead)
    if reason:
        raise QuoteError(reason, 409)
    quote = current_quote(session, lead)
    if quote is None:  # defensive: the reason above already covered it
        raise QuoteError("No quote has been sent yet.", 409)

    appointment = _appointment_input(session, lead, body.get("appointment_at")) or _aware(quote.appointment_at)
    if appointment is None:
        raise QuoteError("A booking needs the appointment time the shop gave.", 409)
    if appointment <= _now():
        raise QuoteError("That appointment is in the past. Confirm a new time with the shop first.",
                         409)

    # This path serializes bookings that take the same shop row lock. Lead locks alone cannot
    # serialize two drivers competing for its last bay. Refresh after waiting for the lock.
    shop = session.scalar(select(Shop).where(Shop.id == quote.shop_id).with_for_update()
                          .execution_options(populate_existing=True))
    if shop is None:
        raise QuoteError("The shop no longer exists. Contact the driver before booking.", 409)
    city = session.get(City, lead.requested_city_id)
    tz_name = city.timezone if city and city.timezone else "America/Toronto"
    cap_info = capacity_for_appointment(session, shop, appointment, tz_name, exclude_lead_id=lead.id)
    missing_capacity = shop.install_capacity_per_day is None or shop.install_capacity_per_day <= 0
    needs_override = missing_capacity or (cap_info and cap_info["full"])
    note = str(body.get("note") or "").strip()
    if needs_override:
        if not (body.get("override_capacity") is True and body.get("shop_confirmed_capacity") is True and note):
            detail = (f"{shop.name} already has {cap_info['booked']}/{cap_info['capacity']} installs booked on "
                      f"{cap_info['date']}. " if not missing_capacity else
                      "The shop has zero or unknown recorded capacity. ")
            raise QuoteError(detail + "Confirm the visit with the shop and supply override_capacity, "
                             "shop_confirmed_capacity and a note.", 409)
        _event(session, lead, "booking_capacity_override", actor=actor, notes=note[:500], payload={
            "shop_id": str(shop.id), "capacity": shop.install_capacity_per_day,
            "booked": cap_info["booked"], "date": cap_info["date"], "shop_confirmed": True,
        })

    quote.appointment_at = appointment
    lead.status = "booked"
    _event(session, lead, "booking_confirmed", actor=actor,
           notes=(str(body.get("note") or "").strip()[:500] or None),
           payload={
               "quote_id": str(quote.id), "shop_id": str(quote.shop_id),
               "price_all_in_cents": quote.price_all_in_cents,
               "appointment_at": appointment.isoformat(),
               "lead_status": "booked",
           })
    # Booking is the release. One action, no second confirmation: the shop already said it has the
    # set, the driver already accepted, and the time is in the future, or the gate above refused.
    release_visit(session, lead, quote, appointment, actor=actor)
    session.flush()
    return state(session, lead)


def _arrival_reference(session: Session) -> str:
    """A short code a driver can say at a counter. No 0/O or 1/I, because it is read aloud and
    written on a job sheet. Uniqueness is in the database; this only avoids the obvious collision."""
    alphabet = "ACDEFGHJKLMNPQRSTUVWXYZ23456789"
    for _ in range(8):
        code = "T4T-" + "".join(secrets.choice(alphabet) for _ in range(6))
        current = session.scalar(select(Lead.id).where(Lead.arrival_reference == code))
        historic = session.scalar(select(LeadEvent.id).where(
            LeadEvent.event_type == "driver_released", LeadEvent.payload["arrival_reference"].astext == code))
        if current is None and historic is None:
            return code
    raise QuoteError("Could not mint an arrival reference. Try booking again.", 409)


def release_visit(session: Session, lead: Lead, quote: Quote, appointment: datetime,
                  actor: str = "operator") -> dict:
    """Tell the driver where to go, and tell the shop they are coming.

    Called once by `book()`, after every gate has passed. Idempotent in the sense that matters: a
    lead already released keeps its first release time and its first arrival reference, so a retried
    booking cannot send a second set of directions with a different code.
    """
    import notifications

    shop = session.get(Shop, quote.shop_id)
    city = session.get(City, lead.requested_city_id)
    city_name = city.name if city else ""

    if lead.released_at is None:
        lead.released_at = _now()
        lead.arrival_reference = _arrival_reference(session)

    _event(session, lead, "driver_released", actor=actor,
           notes=f"driver told where to go; arrival reference {lead.arrival_reference}",
           payload={
               "quote_id": str(quote.id), "shop_id": str(quote.shop_id),
               "arrival_reference": lead.arrival_reference,
               "appointment_at": _aware(appointment).isoformat() if appointment else None,
               "released_at": _aware(lead.released_at).isoformat(),
           })

    import email_outbox

    driver_result = {"ok": False, "status": "skipped", "error": "no shop"}
    shop_result = {"ok": False, "status": "skipped", "error": "no shop"}
    if shop is not None:
        tz_name = city.timezone if city and city.timezone else "America/Toronto"
        counter_name = quote.counter_contact_name or shop.counter_contact_name
        driver_subject = (
            f"Where to go — {shop.name}, {notifications._when(appointment, tz_name)}"
            if appointment else f"Where to go — {shop.name}"
        )
        driver_body = notifications.driver_release_text(
            lead, quote, shop.name, city_name, shop.address, shop.phone,
            lead.arrival_reference or "", appointment, counter_name, tz_name,
        )
        shop_subject = (
            f"Driver booked ({lead.arrival_reference}) — {notifications._when(appointment, tz_name)}"
            if appointment else f"Driver booked ({lead.arrival_reference})"
        )
        shop_body = notifications.shop_booking_text(
            lead, quote, city_name, lead.arrival_reference or "", appointment, tz_name,
        )
        # The booking and the intention to notify it commit together: these rows are written here, in
        # this transaction, and the worker owns delivery. A provider timeout can no longer cost the
        # driver their directions, and a retried booking cannot send a second set with a different code.
        session.flush()
        driver_result, shop_result = email_outbox.queue_many(
            session,
            [
                {
                    "kind": "driver_release",
                    "to": lead.email or "",
                    "shop": shop,
                    "lead_id": lead.id,
                    "subject": driver_subject,
                    "body": driver_body,
                },
                {
                    "kind": "shop_booking",
                    "to": shop.email or "",
                    "shop": shop,
                    "lead_id": lead.id,
                    "subject": shop_subject,
                    "body": shop_body,
                },
            ],
        )

    # A queued or failed email never reverses a booking: the desk still sees the release, the state of
    # each message, and can read the shop details + Arrival Code down the phone. The final word on a
    # queued message is on its email_messages row and, if it never lands, an email_not_delivered event.
    _event(session, lead, "release_notified", actor=actor,
           notes=None if driver_result.get("ok") else "driver message not queued",
           payload={"driver": driver_result, "shop": shop_result, "dispatch": "queued"})
    return {"released_at": _aware(lead.released_at).isoformat(),
            "arrival_reference": lead.arrival_reference,
            "driver_message": driver_result, "shop_message": shop_result}


def _latest_email_outcome(session: Session, lead_id, kind: str) -> Optional[dict]:
    import notifications

    row = session.scalars(
        select(EmailMessage)
        .where(EmailMessage.lead_id == lead_id, EmailMessage.kind == kind)
        .order_by(EmailMessage.created_at.desc(), EmailMessage.id.desc())
        .limit(1)
    ).first()
    if row is None:
        return None
    return {
        "id": str(row.id),
        "to": row.to_address,
        "status": row.status,
        "transport": row.transport,
        "ok": row.status == "sent",
        "delivered": row.transport in notifications.REAL_TRANSPORTS and row.status == "sent",
        "error": row.error,
        "at": (row.sent_at or row.created_at).isoformat() if (row.sent_at or row.created_at) else None,
    }


def state(session: Session, lead: Lead, appointment_at: Optional[str] = None) -> dict:
    """The quote and booking half of the operator screen: what exists, and what still blocks."""
    import notifications

    expire_stale(session, lead)
    rows = session.scalars(
        select(Quote).where(Quote.lead_id == lead.id)
        .order_by(Quote.created_at.desc(), Quote.id.desc()).limit(10)
    ).all()
    current = current_quote(session, lead)
    blocked = booking_blocked_reason(session, lead)
    quote_reason = quote_blocked_reason(lead)
    live_link = (
        notifications.quote_link(current)
        if current is not None and current.status in ("sent", "accepted")
        else None
    )
    release_delivery = None
    if lead.released_at is not None or lead.status in ("booked", "completed"):
        driver_msg = _latest_email_outcome(session, lead.id, "driver_release")
        shop_msg = _latest_email_outcome(session, lead.id, "shop_booking")
        if driver_msg is not None or shop_msg is not None:
            release_delivery = {"driver": driver_msg, "shop": shop_msg}
    city = session.get(City, lead.requested_city_id)
    preview_dt = _appointment_input(session, lead, appointment_at) if appointment_at else None
    cap_target = preview_dt or (current.appointment_at if current else None)
    return {
        "lead_id": str(lead.id),
        "lead_status": lead.status,
        "timezone": city.timezone if city else "America/Toronto",
        "confirmation": lead.shop_confirmation,
        "confirmed_at": lead.shop_confirmed_at.isoformat() if lead.shop_confirmed_at else None,
        "quote_blocked": quote_reason,
        "can_quote": quote_reason is None,
        "current_quote": serialize(current) if current else None,
        "quotes": [serialize(q) for q in rows],
        # Returned directly so the desk can copy or read out the live quote link even when email
        # fails. Pre-release the link still hides the shop behind the partner area label.
        "link": live_link,
        "last_quote_delivery": _latest_email_outcome(session, lead.id, "driver_quote"),
        "release_delivery": release_delivery,
        "booking_blocked": blocked,
        # Booking and release are one action. The desk shows the reference it just handed over, so
        # an operator reading the screen to a driver and a shop is reading the same code.
        "can_book": blocked is None,
        "released_at": _aware(lead.released_at).isoformat() if lead.released_at else None,
        "arrival_reference": lead.arrival_reference,
        "quote_ttl_hours": QUOTE_TTL_HOURS,
        # The desk's copy of the driver's one-tap request: when they last asked for a fresh check.
        "recheck": recheck_state(session, current, lead) if current else None,
        "capacity_status": (
            capacity_for_appointment(
                session,
                session.get(Shop, current.shop_id),
                cap_target,
                (city.timezone if (city := session.get(City, lead.requested_city_id)) and city.timezone else "America/Toronto"),
                exclude_lead_id=lead.id,
            )
            if current and cap_target else None
        ),
    }


# ------------------------------------------------------------------ the driver's own view of a quote
#
# The token in the link is the only credential: 24 random bytes, unguessable, and it grants nothing
# but this one quote. The public payload therefore carries what a driver needs to decide - the set,
# the all-in price, the shop and where it is - and nothing about the pipeline behind it.

def _deliver_link(session: Session, quote: Quote, lead: Lead) -> dict:
    """Compose and send the driver's link. One place, so the first send and a resend say the same
    words about the same set; a resend that drifted from the original message would be its own bug."""
    import emails as email_rules
    import notifications
    import offers as offer_rules

    shop = session.get(Shop, quote.shop_id)
    city = session.get(City, lead.requested_city_id)
    city_name = city.name if city else ""
    tz_name = city.timezone if city and city.timezone else "America/Toronto"
    is_released = bool(released(lead) and quote.status == "accepted"
                       and lead.assigned_shop_id == quote.shop_id)
    display_shop = (
        shop.name if (shop and is_released)
        else offer_rules.partner_area_label(shop, city_name)
    )
    offer = session.get(ShopOffer, quote.offer_id) if quote.offer_id else None
    body = notifications.driver_quote_text(
        lead, quote, display_shop, city_name, tz_name,
        inclusions=inclusions(offer), checked=checked(session, lead),
        identity_hidden=not is_released,
    )
    subject = f"Your Tires4Today quote — {quote.brand} {quote.tire_size} (${quote.price_all_in_cents / 100:,.2f} all in)"
    return email_rules.send(
        session,
        "driver_quote",
        to=lead.email or "",
        shop=shop,
        lead_id=lead.id,
        subject=subject,
        body=body,
    )


def record_link_copied(session: Session, quote: Quote, actor: str = "operator",
                       note: Optional[str] = None) -> dict:
    """Record that an operator copied a live quote link for manual relay to the driver.

    The link carries acceptance authority and is meant for the driver's own channel only; logging the
    copy makes manual fallback measurable without ever storing the raw public token in `lead_events`.
    """
    import notifications

    lead = session.get(Lead, quote.lead_id, with_for_update=True)
    if lead is None:
        raise QuoteError("Lead not found.", 404)
    session.refresh(quote)
    expire_stale(session, lead)
    if quote.status == "expired":
        raise QuoteError("This quote has expired. Create a fresh one before sharing a link.", 409)
    if quote.status == "superseded":
        raise QuoteError("This quote was replaced. Share the current one instead.", 409)
    clean_note = (str(note or "").strip()[:300] or None)
    _event(
        session,
        lead,
        "quote_link_copied",
        actor=actor,
        notes=clean_note,
        payload={"quote_id": str(quote.id), "channel": "manual_copy"},
    )
    session.flush()
    return {
        "recorded": True,
        "quote_id": str(quote.id),
        "link": notifications.quote_link(quote),
    }


def send_link(session: Session, quote: Quote, actor: str = "operator") -> dict:
    """Email the driver their quote link.

    The token is the credential, so the link is returned to the operator and never written to the
    event trail. A delivery failure is recorded and reported instead of raised: the operator still has
    the link and can read it out, and a bounced email must not make the quote look unsent when it is
    the only copy of the price.
    """
    import notifications

    lead = session.get(Lead, quote.lead_id, with_for_update=True)
    if lead is None:
        raise QuoteError("Lead not found.", 404)
    session.refresh(quote)
    expire_stale(session, lead)
    if quote.status == "expired":
        raise QuoteError("This quote has expired. Create a fresh one before sending it.", 409)
    if quote.status == "superseded":
        raise QuoteError("This quote was replaced. Send the current one.", 409)
    if quote.status == "accepted":
        raise QuoteError("The driver has already accepted this quote.", 409)

    delivery = _deliver_link(session, quote, lead)

    if quote.status == "draft":
        quote.status = "sent"
    quote.sent_at = quote.sent_at or _now()
    _event(session, lead, "quote_sent", actor=actor, payload={
        "quote_id": str(quote.id), "channel": "email", "transport": delivery.get("transport"),
        "delivered": bool(delivery.get("ok")), "error": delivery.get("error"),
        "attempted_at": _now().isoformat()})
    session.flush()
    return {"quote": serialize(quote), "link": notifications.quote_link(quote),
            "delivery": {k: delivery.get(k) for k in ("to", "subject", "transport", "ok", "error")}}


def resend_link(session: Session, token: str) -> dict:
    """The driver asking, from their own page, for the same link to be sent again.

    The reason this exists is mundane and real: mail is delayed, filtered, or landed in a folder the
    driver does not look at. Before this, their only route back to the price was a phone call. Nothing
    here is a new promise - it is the same message, to the same address, about the same quote - so the
    only guard is that the quote must still be live and the address must exist. The caller is rate
    limited in the route; this function is the honest part.
    """
    quote = by_token(session, token)
    lead = session.get(Lead, quote.lead_id, with_for_update=True)
    if lead is None:
        raise QuoteError("That quote link is not valid. Ask for a fresh one.", 404)
    session.refresh(quote)
    expire_stale(session, lead)
    if quote.status == "accepted":
        raise QuoteError("You have already accepted this quote, so there is nothing left to send.", 409)
    if quote.status == "expired":
        raise QuoteError("This quote has expired. Ask us for a current price.", 409)
    if quote.status != "sent":
        raise QuoteError("This quote is no longer the one on offer. Ask for a fresh link.", 409)
    if not (lead.email or "").strip():
        raise QuoteError("We do not have an email address for you, so there is nowhere to send it.", 409)

    delivery = _deliver_link(session, quote, lead)
    _event(session, lead, "quote_resent", actor="driver", payload={
        "quote_id": str(quote.id), "channel": "email", "transport": delivery.get("transport"),
        "delivered": bool(delivery.get("ok")), "error": delivery.get("error"),
        "attempted_at": _now().isoformat()})
    session.flush()
    # The address itself is deliberately absent: the token holder gets the masked form and the
    # outcome, which is all the page prints.
    return {"email": email_state(session, quote, lead),
            "delivery": {"ok": bool(delivery.get("ok")), "error": delivery.get("error")}}


def recheck_state(session: Session, quote: Quote, lead: Optional[Lead]) -> dict:
    """Whether this driver can ask us to confirm the price again, and why not when they cannot.

    The request exists for the driver who found the quote a day or two after we checked it: they are
    interested, the number is stale, and the alternative is a phone call most people will not make.
    """
    now = _now()
    checked_at = _aware(lead.shop_confirmed_at) if lead is not None and lead.shop_confirmed_at else None
    requested_at = (_aware(lead.recheck_requested_at)
                    if lead is not None and lead.recheck_requested_at else None)
    state = {
        "can_request": False,
        "reason": None,
        "reason_code": None,
        "checked_at": checked_at.isoformat() if checked_at else None,
        "requested_at": requested_at.isoformat() if requested_at else None,
        "age_hours": int((now - checked_at).total_seconds() // 3600) if checked_at else None,
        "min_age_hours": RECHECK_MIN_AGE_HOURS,
        "cooldown_hours": RECHECK_COOLDOWN_HOURS,
    }
    if quote.status == "accepted":
        state.update(reason_code="accepted",
                     reason="You already accepted this quote. Call the shop if the time has to move.")
        return state
    if checked_at is None:
        state.update(reason_code="not_checked", reason="This price has not been confirmed yet.")
        return state
    age = now - checked_at
    if age < timedelta(hours=RECHECK_MIN_AGE_HOURS):
        state.update(reason_code="too_recent",
                     reason=f"We checked this price less than {RECHECK_MIN_AGE_HOURS} hours ago.")
        return state
    if requested_at is not None and now - requested_at < timedelta(hours=RECHECK_COOLDOWN_HOURS):
        state.update(reason_code="just_requested",
                     reason="You already asked us to check. We are on it.")
        return state
    state["can_request"] = True
    return state


def request_recheck(session: Session, token: str) -> dict:
    """The driver asking, in one tap, for the shop to be asked again.

    One public write, and a small one: it stamps the lead and tells the desk. It cannot change a price,
    promise stock or book anything - the shop still answers, and the answer still comes back as a fresh
    quote through the same route the first one did.
    """
    quote = by_token(session, token)
    lead = session.get(Lead, quote.lead_id)
    if lead is None:
        raise QuoteError("That quote is no longer with a lead.", 404)
    state = recheck_state(session, quote, lead)
    if not state["can_request"] and state["reason_code"] == "just_requested":
        # A second tap is the same request, not an error: the driver should see that we have it.
        return {"requested": False, "recheck": state, "quote": public_state(session, quote)}
    if not state["can_request"]:
        raise QuoteError(state["reason"] or "This quote cannot be re-checked.", 409)

    lead.recheck_requested_at = _now()
    shop = session.get(Shop, quote.shop_id)
    city = session.get(City, lead.requested_city_id)
    _event(session, lead, "recheck_requested", actor="driver", payload={
        "quote_id": str(quote.id), "checked_at": state["checked_at"],
        "age_hours": state["age_hours"]})
    session.flush()

    import emails as email_rules
    import notifications

    tz_name = city.timezone if city and city.timezone else "America/Toronto"
    shop_name = shop.name if shop else "the shop"
    city_name = city.name if city else ""
    checked_at = lead.shop_confirmed_at
    age_hours = state["age_hours"]
    subject = f"Re-check asked — {lead.first_name or 'a driver'}, {quote.brand} {quote.tire_size}"
    vehicle = notifications.vehicle_summary(lead)
    lines = [
        f"{lead.first_name or 'A driver'} opened their quote and asked us to check it again.",
        "",
        f"- Set: {quote.tire_count} x {quote.brand} {quote.tire_size}"
        + (f" for their {vehicle}" if vehicle else ""),
        f"- Price we quoted: ${quote.price_all_in_cents / 100:,.2f} all in",
        f"- Shop: {shop_name}" + (f" ({city_name})" if city_name else ""),
    ]
    if checked_at is not None:
        when_txt = notifications._when(checked_at, tz_name)
        lines.append(f"- Last checked: {when_txt}" + (f", {age_hours} hours ago" if age_hours else ""))
    lines += [
        "",
        "Call the shop, confirm the set and the price, then answer the availability question so the",
        "driver gets a fresh quote with a new clock on it:",
        notifications.dashboard_link(lead.id),
        "",
        "They asked from their quote page, which means they are still interested. This is the call worth",
        "making first.",
        "",
        "— Tires4Today",
    ]
    body_txt = "\n".join(lines)
    recipients = email_rules.admin_recipients(session)
    if recipients:
        results = [
            email_rules.send(session, "admin_recheck", to=addr, shop=shop, lead_id=lead.id,
                             subject=subject, body=body_txt)
            for addr in recipients
        ]
        delivery = {
            "to": ", ".join(r["to"] for r in results if r["to"]),
            "subject": subject,
            "transport": results[0]["transport"],
            "ok": any(r["ok"] for r in results),
            "error": None if any(r["ok"] for r in results) else results[0].get("error"),
        }
    else:
        delivery = email_rules.send(session, "admin_recheck", shop=shop, lead_id=lead.id,
                                    subject=subject, body=body_txt)
    return {"requested": True, "recheck": recheck_state(session, quote, lead),
            "delivery": {k: delivery.get(k) for k in ("to", "subject", "transport", "ok", "error")},
            "quote": public_state(session, quote)}


def auto_quote_after_answer(session: Session, lead: Lead, actor: str = "operator") -> dict:
    """The shop said yes: put the price in the driver's inbox in the same minute.

    The quote used to wait for an operator to read the answer, open the lead, build the quote and send
    it. That gap is where a warm answer goes cold, so a recorded confirmation now draws its own quote
    and emails it, with the shop's inclusions and the time it was checked.

    Never raises. The answer is already recorded and is the thing that matters; a quote that cannot be
    drawn (no size, no price, no email) is reported back and left as a visible skip on the lead, the
    same way a failed send is. Repeating it is safe: a live quote is reused, not duplicated.
    """
    confirmation = lead.shop_confirmation or {}
    if lead.shop_confirmed_at is None or confirmation.get("outcome") != "confirmed":
        return {"quoted": False, "sent": False, "reason": "not_a_confirmation", "quote": None}

    existing = current_quote(session, lead)
    if existing is not None and existing.status in ("sent", "accepted"):
        return {"quoted": False, "sent": existing.status == "sent", "reason": "already_quoted",
                "quote": serialize(existing)}

    reason = quote_blocked_reason(lead)
    if reason:
        _event(session, lead, "quote_auto_skipped", actor=actor, notes=reason)
        session.flush()
        return {"quoted": False, "sent": False, "reason": reason, "quote": None}

    try:
        create(session, lead, actor=actor)
    except QuoteError as exc:
        _event(session, lead, "quote_auto_failed", actor=actor, notes=exc.message)
        session.flush()
        return {"quoted": False, "sent": False, "reason": exc.message, "quote": None}

    quote = current_quote(session, lead)
    if quote is None:  # pragma: no cover - create() would have raised
        return {"quoted": False, "sent": False, "reason": "no_quote", "quote": None}
    if not lead.email:
        # Drawn but not delivered. Leaving it "sent" would tell the desk the driver has a price they
        # never received, so it goes back to a draft the operator can read down the phone.
        quote.status = "draft"
        quote.sent_at = None
        _event(session, lead, "quote_auto_unsent", actor=actor, notes="no email address on file",
               payload={"quote_id": str(quote.id)})
        session.flush()
        return {"quoted": True, "sent": False, "reason": "no_email", "quote": serialize(quote)}

    try:
        result = send_link(session, quote, actor=actor)
    except QuoteError as exc:
        _event(session, lead, "quote_auto_failed", actor=actor, notes=exc.message,
               payload={"quote_id": str(quote.id)})
        session.flush()
        return {"quoted": True, "sent": False, "reason": exc.message, "quote": serialize(quote)}

    ok = bool(result["delivery"]["ok"])
    return {"quoted": True, "sent": ok,
            "reason": None if ok else (result["delivery"].get("error") or "delivery_failed"),
            "quote": result["quote"]}


def by_token(session: Session, token: str) -> Quote:
    token = (token or "").strip()
    if not token:
        raise QuoteError("That quote link is incomplete.", 404)
    quote = session.scalar(select(Quote).where(Quote.public_token == token))
    if quote is None:
        raise QuoteError("That quote link is not valid. Ask for a fresh one.", 404)
    return quote


def area_of(shop: Optional[Shop]) -> Optional[str]:
    """The general area a driver may see before release: the first three characters of the postal
    code, which names a neighbourhood and not a street. Never the full postal code, never the
    address. A shop with no postal code gets nothing rather than a guess."""
    if shop is None or not shop.postal_code:
        return None
    code = str(shop.postal_code).replace(" ", "").upper()
    return code[:3] if len(code) >= 3 else None


def released(lead: Optional[Lead]) -> bool:
    """The one condition for naming the shop to the driver: the desk booked and released the visit."""
    return lead is not None and lead.released_at is not None


def _vehicle_label(lead: Optional[Lead]) -> Optional[str]:
    """The driver's own words for the vehicle, or nothing at all."""
    if lead is None:
        return None
    parts = [str(part) for part in (lead.vehicle_year, lead.vehicle_make, lead.vehicle_model) if part]
    return " ".join(parts) or None


def public_state(session: Session, quote: Quote) -> dict:
    """Driver view: identity and directions unlock only for this booked, released quote.

    A share-only shop flyer is a separate named entry point; public links are not a secrecy guarantee.
    """
    import offers as offer_rules

    lead = session.get(Lead, quote.lead_id)
    if lead is not None:
        expire_stale(session, lead)
    shop = session.get(Shop, quote.shop_id)
    city = session.get(City, lead.requested_city_id) if lead is not None else None
    city_name = city.name if city else ""
    expires_at = _aware(quote.expires_at)
    seconds_left = int((expires_at - _now()).total_seconds()) if expires_at else None
    live = quote.status == "sent" and (seconds_left is None or seconds_left > 0)
    # A later rebooking must not unlock the old, superseded quote's shop or old directions.
    is_released = bool(released(lead) and quote.status == "accepted"
                       and lead.assigned_shop_id == quote.shop_id)
    return {
        "status": quote.status,
        "timezone": city.timezone if city else "America/Toronto",
        "accepted": quote.status == "accepted",
        "can_accept": live,
        "expired": quote.status == "expired" or (seconds_left is not None and seconds_left <= 0),
        "package_label": PACKAGE_LABELS.get(quote.package_type, quote.package_type),
        "tire_count": quote.tire_count,
        "brand": quote.brand,
        "condition": quote.condition,
        "tire_size": quote.tire_size,
        # The vehicle the driver told us about, so the quote is unmistakably about their car. It is the
        # driver's own description, not a lookup, and it carries no plate, VIN or contact detail.
        "vehicle": _vehicle_label(lead),
        "price_all_in_cents": quote.price_all_in_cents,
        "price_display": f"${quote.price_all_in_cents / 100:,.2f}",
        "appointment_at": _aware(quote.appointment_at).isoformat() if quote.appointment_at else None,
        # What to say when the shop has not named a time: the same sentence the intake confirmation
        # used, drawn from the one notice default. The page prints it; nothing here enforces it.
        "earliest_notice": {
            "hours": routing.MIN_NOTICE_HOURS,
            "at": routing.earliest_realistic(tz_name=city.timezone if city else None).isoformat(),
            "label": routing.earliest_label(
                routing.earliest_realistic(tz_name=city.timezone if city else None),
                tz_name=city.timezone if city else None,
            ),
            "line": routing.notice_line(tz_name=city.timezone if city else None),
        },
        "expires_at": expires_at.isoformat() if expires_at else None,
        "expires_in_seconds": seconds_left,
        "accepted_at": _aware(quote.accepted_at).isoformat() if quote.accepted_at else None,
        # The double-blind release gate. Before `released_at`, the shop object carries only the
        # privacy-safe partner area label (`identity_hidden: True`) — never the business name,
        # street address, postal code, phone, counter name, or arrival reference. Once the desk
        # books and releases the visit, the full shop details unlock alongside the Arrival Code.
        "released": is_released,
        "released_at": _aware(lead.released_at).isoformat() if is_released else None,
        "arrival_reference": lead.arrival_reference if is_released else None,
        "shop": None if shop is None else (
            {
                "name": shop.name, "address": shop.address, "postal_code": shop.postal_code,
                "phone": shop.phone, "counter_contact_name": quote.counter_contact_name
                or shop.counter_contact_name,
                "identity_hidden": False,
            } if is_released else {
                "name": offer_rules.partner_area_label(shop, city_name),
                "identity_hidden": True,
            }
        ),
        # Where, roughly, before the release: the first three postal characters, never a guess.
        "area": area_of(shop),
        "city": city.name if city else None,
        # The shop's pictures of the set, so the driver sees what they are agreeing to.
        "photos": photo_rules.photo_strip(session, quote.offer_id, public_safe=True) if quote.offer_id else [],
        # What "all in" actually covers, and who confirmed it. Both answer the objection a cold shop
        # website creates: a number with no parts and no person behind it.
        "inclusions": inclusions(session.get(ShopOffer, quote.offer_id) if quote.offer_id else None),
        "checked": (public_checked(session, lead)
                    if lead is not None and lead.assigned_shop_id == quote.shop_id
                    and (lead.assigned_offer_id is None or lead.assigned_offer_id == quote.offer_id)
                    else {}),
        # One tap to ask us to confirm a price that has aged, so interest does not have to become a
        # phone call the driver will not make.
        "recheck": recheck_state(session, quote, lead),
        # What happened to the email, so the page can say it truthfully and offer to send it again.
        # Masked on purpose: this payload travels to whoever holds the link.
        "email": email_state(session, quote, lead),
    }


def _notify_desk_quote_accepted(session: Session, lead: Lead, quote: Quote,
                                timing_note: Optional[str] = None) -> None:
    """Alert the operator desk immediately when a driver accepts a quote so booking never waits."""
    import emails as email_rules
    import notifications

    shop = session.get(Shop, quote.shop_id)
    city = session.get(City, lead.requested_city_id)
    ref = str(lead.id)[:8].upper()
    price = f"${quote.price_all_in_cents / 100:,.2f}"
    subject = f"Driver accepted quote — {ref} ({quote.tire_size} at {shop.name if shop else 'shop'})"
    lines = [
        f"Request {ref} ({city.name if city else 'Unknown city'}) accepted their confirmed quote.",
        f"Shop: {shop.name if shop else 'Assigned shop'}",
        f"Set: {PACKAGE_LABELS.get(quote.package_type, quote.package_type)} — {quote.brand} {quote.tire_size} ({price} all-in)",
    ]
    if timing_note:
        lines.append(f"Driver timing note: {timing_note}")
    lines += [
        "",
        "Next step: book the visit and release the Arrival Code.",
        f"Open lead on desk: {notifications.dashboard_link(lead.id)}",
    ]
    body = "\n".join(lines)
    recipients = email_rules.admin_recipients(session)
    dedupe = f"quote-accepted-{quote.id}"
    try:
        if recipients:
            for idx, addr in enumerate(recipients):
                email_rules.send(
                    session, "admin_quote_accepted", to=addr, shop=shop, lead_id=lead.id,
                    subject=subject, body=body, dedupe_key=f"{dedupe}-{idx}",
                )
        else:
            email_rules.send(
                session, "admin_quote_accepted", shop=shop, lead_id=lead.id,
                subject=subject, body=body, dedupe_key=dedupe,
            )
    except Exception:
        # Mail failure must never block a driver from accepting a valid quote.
        pass


def accept_from_link(session: Session, token: str, timing_note: Optional[str] = None) -> dict:
    """The driver accepting their own quote. The one public write in this flow.

    Idempotent on purpose: a driver refreshing the page or double-tapping must not see an error for
    something that already happened. It records the acceptance as the driver's, alerts the desk so
    booking & Arrival Code release happen fast, and optionally records the driver's preferred timing.
    """
    quote = by_token(session, token)
    lead = session.get(Lead, quote.lead_id, with_for_update=True)
    if lead is None:
        raise QuoteError("That quote link is not valid. Ask for a fresh one.", 404)
    session.refresh(quote)
    expire_stale(session, lead)

    if quote.status == "accepted":
        return {"quote": public_state(session, quote), "already_accepted": True}
    if quote.status == "expired":
        raise QuoteError("This quote expired. Ask for a fresh one.", 409)
    if quote.status != "sent":
        raise QuoteError("This quote is no longer the one on offer.", 409)
    if quote.expires_at is not None and _aware(quote.expires_at) <= _now():
        expire_stale(session, lead)
        raise QuoteError("This quote expired. Ask for a fresh one.", 409)

    clean_timing = (str(timing_note or "").strip()[:160]) or None
    quote.status = "accepted"
    quote.accepted_at = _now()
    payload = {
        "quote_id": str(quote.id), "price_all_in_cents": quote.price_all_in_cents,
        "shop_id": str(quote.shop_id), "how": "driver_link",
    }
    if clean_timing:
        payload["preferred_timing"] = clean_timing
    _event(session, lead, "quote_accepted", actor="driver", notes=clean_timing, payload=payload)
    session.flush()
    _notify_desk_quote_accepted(session, lead, quote, timing_note=clean_timing)
    return {"quote": public_state(session, quote), "already_accepted": False}
