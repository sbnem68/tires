"""The shop's answer, in one tap.

Why this exists
---------------
The ask email already carried everything the shop needs to decide: the set, the price, the size, the
timing. What it did not carry was a way to answer it. So the cheapest reply was "reply to this email
and I will pass it to the driver", which means the answer arrives whenever the shop next opens its
inbox and finds a keyboard - and it costs Sam a transcription.

Three links - Yes, Change, Gone - turn the answer into one decision on a phone at the counter. The
answer is the gate the roadmap describes: availability confirmed after the ask, never before. So the
links can only do what `routing.record_answer` already allows, with the same events and the same rule
that a confirmation needs a real price.

Why the links do not answer on the GET
--------------------------------------
A link in an email is fetched by more than the person it was sent to: Outlook Safe Links and every
corporate mail scanner open it before the shop ever sees it. A GET that wrote a confirmation would
let a scanner answer on the shop's behalf, and a false "yes" is the one error this flow cannot make.
So the GET only reads the ask, the choice in the query string is preselected, and the single POST
records it. One tap on the page, and nothing in an inbox can answer by itself.

What the shop may see
---------------------
The same allow-list the ask email already carries, and nothing more: no driver name, phone, email or
postal code. The token reaches exactly one lead, and it cannot be used to read or touch another.
"""
from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session

import routing
from models import City, Lead, Shop, ShopOffer

# 24 bytes of urlsafe base64. Long enough that guessing is not a path, short enough to survive a
# line break in an email client.
TOKEN_BYTES = 24

# The three answers a shop can give from the link, and the outcome each records. `no_answer` is not
# offered: silence is what the absence of an answer already means.
CHOICES = ("confirmed", "alternative", "unavailable")
SHORT_CHOICES = {"yes": "confirmed", "change": "alternative", "gone": "unavailable"}
CHOICE_LABELS = {
    "confirmed": "Yes, still available",
    "alternative": "A different set instead",
    "unavailable": "Gone - I can't do this one",
}
CHOICE_HINTS = {
    "confirmed": "Confirms the price we have listed for you. We pass it to the driver.",
    "alternative": "Say what you can do instead - a brand, a size or a price. We offer that.",
    # Shop-facing, so it describes what happens to the shop: nothing more is asked of it. The driver's
    # half of this promise is kept by the desk, which now shows the alternatives this answer produces
    # (AG-0089) - see the note on `relay._gone`.
    "unavailable": "We stop asking about this one. No reply needed.",
}


# Two days of windows, no calendar. A shop tapping at the counter should not be asked to type a date
# into a phone, and the driver only needs to know roughly when to turn up. Each window resolves to a
# real date the moment the shop picks it, so the answer never drifts ("tomorrow" stays the day the
# shop meant), and the driver's quote can print a date rather than a relative word.
SHOP_TZ = ZoneInfo("America/Toronto")
WINDOWS = (
    # key, label on the page, days from today, hour it starts, last hour it is still offered
    ("today_morning", "Today, morning (9am-12pm)", 0, 9, 11),
    ("today_afternoon", "Today, afternoon (1-5pm)", 0, 13, 16),
    ("tomorrow_morning", "Tomorrow, morning (9am-12pm)", 1, 9, None),
    ("tomorrow_afternoon", "Tomorrow, afternoon (1-5pm)", 1, 13, None),
)


class ShopReplyError(Exception):
    """A reply that cannot be recorded, with the sentence the page shows."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------------------- when they could do it

def _shop_tz(tz_name: Optional[str] = None):
    if not tz_name:
        return SHOP_TZ
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return SHOP_TZ


def offered_windows(now: Optional[datetime] = None, tz_name: Optional[str] = None) -> list[dict]:
    """Only the windows that are still ahead in the shop's local timezone."""
    zone = _shop_tz(tz_name)
    local = (now or _now()).astimezone(zone)
    return [{"key": key, "label": label}
            for key, label, _days, _hour, cutoff in WINDOWS
            if cutoff is None or local.hour < cutoff]


def resolve_window(key: str, now: Optional[datetime] = None, tz_name: Optional[str] = None) -> datetime:
    """Turn "tomorrow morning" into a real instant in the shop's timezone, refusing one already gone."""
    key = (key or "").strip().lower()
    if key not in {item["key"] for item in offered_windows(now, tz_name=tz_name)}:
        raise ShopReplyError("That time has already passed. Pick one of the times on the page.", 422)
    zone = _shop_tz(tz_name)
    local = (now or _now()).astimezone(zone)
    for window_key, _label, days, hour, _cutoff in WINDOWS:
        if window_key == key:
            start = (local + timedelta(days=days)).replace(hour=hour, minute=0, second=0,
                                                           microsecond=0)
            return start
    raise ShopReplyError("Pick one of the times on the page.", 422)


def window_label(at: datetime, tz_name: Optional[str] = None) -> str:
    """The shop's window, said back with the date pinned to it in the shop's local timezone."""
    zone = _shop_tz(tz_name)
    local = at.astimezone(zone) if at.tzinfo else at
    part = "morning" if local.hour < 12 else "afternoon"
    return f"{local:%a %d %b}, {part}"


# --------------------------------------------------------------------------- the token

def issue_token(session: Session, lead: Lead) -> str:
    """Mint (or return) the one token that answers this lead. Idempotent per lead."""
    if lead.ask_reply_token:
        return lead.ask_reply_token
    lead.ask_reply_token = secrets.token_urlsafe(TOKEN_BYTES)
    session.flush()
    return lead.ask_reply_token


def by_token(session: Session, token: str, *, for_update: bool = False) -> Lead:
    token = (token or "").strip()
    if len(token) < 16:
        raise ShopReplyError("That reply link is not valid. Ask Sam for a fresh one.", 404)
    query = select(Lead).where(Lead.ask_reply_token == token)
    lead = session.scalar(query.with_for_update() if for_update else query)
    if lead is None:
        raise ShopReplyError("That reply link is not valid. Ask Sam for a fresh one.", 404)
    return lead


# --------------------------------------------------------------------------- what the shop sees

def _offer(session: Session, lead: Lead, shop: Shop) -> Optional[ShopOffer]:
    return routing._lead_offer(session, lead, shop)


def _money(cents: Optional[int]) -> str:
    return f"${cents / 100:,.2f} all in" if cents else ""


def public_state(session: Session, lead: Lead) -> dict:
    """Everything the reply page may show. An allow-list, never a model dump."""
    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    city = session.get(City, lead.requested_city_id)
    offer = _offer(session, lead, shop) if shop else None
    answered = lead.shop_confirmation or None
    closed = lead.status in ("lost", "completed")

    answer = None
    if answered:
        answer = {
            "outcome": answered.get("outcome"),
            "label": routing.OUTCOME_LABELS.get(answered.get("outcome") or "", ""),
            "note": answered.get("note"),
            "reason_code": answered.get("reason_code"),
            "at": answered.get("confirmed_at") or answered.get("recorded_at"),
            "window": answered.get("window_label"),
            "counts_as_confirmation": lead.shop_confirmed_at is not None,
        }

    # Whether the driver already has the price. The shop that just said yes should see that its
    # answer turned into something, not wonder whether the message went anywhere.
    price_sent = _price_sent(session, lead)

    return {
        "reference": str(lead.id)[:8].upper(),
        "driver_notified": price_sent is not None,
        "price_sent_at": price_sent,
        "shop_name": shop.name if shop else "",
        "city": city.name if city else "",
        "request": {
            "vehicle": routing.vehicle_line(lead) or "",
            "tire_size": lead.tire_size or "",
            "tire_size_source": lead.tire_size_source or "",
            "need": routing.NEED_LABELS.get(lead.need_type, lead.need_type),
            "timing": routing.URGENCY_LABELS.get(lead.urgency or "", ""),
            "budget": routing.BUDGET_LABELS.get(lead.budget or "", ""),
        },
        "offer": None if offer is None else {
            "label": f"{routing.PACKAGE_LABELS.get(offer.package_type, offer.package_type)}"
                     f" - {offer.brand} {', '.join(offer.tire_sizes or [])}",
            "condition": offer.condition,
            "brand": offer.brand,
            "tire_sizes": list(offer.tire_sizes or []),
            "price_all_in_cents": offer.price_all_in_cents,
            "price_display": _money(offer.price_all_in_cents),
            # What the price covers, in the same words the email used. The shop is not being asked to
            # confirm an all-in figure without seeing what "all-in" means.
            "all_in": routing.all_in_text(offer),
        },
        # A confirmation needs a price. Where we have no agreed offer for this shop, the page asks
        # for one rather than pretending the listed price is the shop's.
        "price_required": lead.shop_confirmed_at is None and offer is None,
        "state": "closed" if closed else ("answered" if answered else "open"),
        "can_answer": not closed and answered is None,
        "can_retract": not closed and bool(answered and answered.get("outcome") == "confirmed"),
        "answer": answer,
        "choices": [{"outcome": outcome, "label": CHOICE_LABELS[outcome],
                     "hint": CHOICE_HINTS[outcome]} for outcome in CHOICES],
        # Offered only while they are still ahead, and only where the page asks for an answer: the
        # shop can say when, but it is never a required field.
        "windows": offered_windows(tz_name=city.timezone if city else None) if not closed and answered is None else [],
    }


def _price_sent(session: Session, lead: Lead) -> Optional[str]:
    """When the driver's quote went out, if it has. Never the price or the driver's details."""
    import quotes as quote_rules

    quote = quote_rules.current_quote(session, lead)
    if quote is None or quote.status not in ("sent", "accepted"):
        return None
    return quote_rules.serialize(quote)["sent_at"]


def links(lead: Lead, token: str, base_url: str) -> dict:
    """The three links the email carries, keyed by outcome. Empty when there is no public URL."""
    base = (base_url or "").strip().rstrip("/")
    if not base:
        return {}
    url = f"{base}/r/{token}"
    return {outcome: f"{url}?choice={short}" for short, outcome in SHORT_CHOICES.items()}


# --------------------------------------------------------------------------- recording it

def record(session: Session, lead: Lead, outcome: str, note: Optional[str] = None,
           price_all_in_cents: Optional[int] = None, window: Optional[str] = None,
           reason_code: Optional[str] = None, retract_confirmed: bool = False,
           actor: str = "shop") -> dict:
    """Record what the shop tapped, with the same rules as the operator's own entry.

    Idempotent on the same answer: a shop that taps twice, or reloads and taps again, is not an
    error and does not write a second event. A different answer after one is recorded is refused -
    changing an answer is a conversation, not a second tap.
    """
    if lead.status in ("completed", "lost"):
        raise ShopReplyError("This request is closed. Nothing more to answer.", 409)
    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    if shop is None:
        raise ShopReplyError("This request is no longer with a shop.", 409)

    existing = lead.shop_confirmation or None
    if existing is not None:
        if existing.get("outcome") == outcome:
            return public_state(session, lead)
        if (existing.get("outcome") == "confirmed" and outcome == "unavailable"
                and retract_confirmed is True):
            import quotes as quote_rules

            quote = quote_rules.current_quote(session, lead)
            quote_id = str(quote.id) if quote and quote.shop_id == shop.id else None
            if quote_id:
                quote.status = "superseded"
            lead.shop_confirmed_at = None
            # A withdrawn yes is not a release: the quote link stops naming this shop and no
            # check-in may go out for a visit that no longer exists.
            withdrawn_visit = {
                "old_released_at": lead.released_at.isoformat() if lead.released_at else None,
                "old_arrival_reference": lead.arrival_reference,
                "checkin_sent_at": lead.checkin_sent_at.isoformat() if lead.checkin_sent_at else None,
            }
            lead.released_at = None
            lead.arrival_reference = None
            lead.checkin_token = None
            lead.shop_confirmation = {
                "outcome": "unavailable", "shop_id": str(shop.id), "shop_name": shop.name,
                "recorded_at": _now().isoformat(), "via": "shop" if actor == "shop" else "operator",
                "note": "Shop withdrew its earlier confirmation.", "withdrawn_quote_id": quote_id,
            }
            if lead.status == "quoted":
                lead.status = "matched"
            routing._event(session, lead, "shop_availability_retracted", actor=actor,
                           payload={"shop_id": str(shop.id), "quote_id": quote_id,
                                    "was_booked": lead.status == "booked", **withdrawn_visit})
            session.flush()
            routing.notify_unavailable(session, lead)
            return public_state(session, lead)
        raise ShopReplyError(
            "You have already answered this one. Call or email Sam if it has changed.", 409)

    body: dict = {"outcome": outcome, "note": (note or "").strip()[:500]}
    if reason_code is not None and str(reason_code).strip():
        body["reason_code"] = str(reason_code).strip().lower()
    if outcome == "confirmed":
        # The listed price is the agreed price. Only when no offer exists does the shop have to
        # name one, because there is nothing on file to confirm.
        offer = _offer(session, lead, shop)
        cents = price_all_in_cents
        if cents is None and offer is not None:
            cents = offer.price_all_in_cents
        if cents is None:
            raise ShopReplyError("Tell us the all-in installed price so the driver has a number.", 422)
        body["price_all_in_cents"] = cents
    if outcome == "alternative" and not body["note"]:
        raise ShopReplyError("Say what you can do instead, so the driver gets a real option.", 422)
    if (window or "").strip() and outcome != "confirmed":
        # A time only means something on a yes. On a "gone" it would be a promise we cannot keep.
        raise ShopReplyError("A time only goes with the yes answer.", 422)
    if (window or "").strip():
        city = session.get(City, lead.requested_city_id)
        tz_name = city.timezone if city else None
        at = resolve_window(window, tz_name=tz_name)
        body["window"] = window.strip().lower()
        body["window_label"] = window_label(at, tz_name=tz_name)
        body["appointment_at"] = at.isoformat()

    try:
        routing.record_answer(session, lead, body, actor="shop", via="shop")
    except routing.RoutingError as exc:
        raise ShopReplyError(exc.message, exc.status_code) from exc
    if outcome == "confirmed":
        # The yes draws its own quote and emails the driver, so the shop's tap is the whole handoff.
        import quotes as quote_rules

        quote_rules.auto_quote_after_answer(session, lead, actor="shop")
    elif outcome == "unavailable":
        routing.notify_unavailable(session, lead)
    return public_state(session, lead)
