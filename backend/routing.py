"""Checkpoint 8: the availability conversation between the operator and a shop.

The product model (ROADMAP section 1a) says a driver's request is the gate. Nothing is promised at
display, and the operator's job is to turn a question into a visit. So there is exactly one path:

    asked -> the shop answers -> only then a quote or a booking

This module records that path and nothing more. It never publishes an offer, never messages a driver
and never books anything. In order, it answers:

1. Which shop should be asked, and why that one (the roadmap's routing priority).
2. That the shop was asked, with the exact message it received.
3. What the shop said back: still available, a different set, gone, or no answer yet.

Every step writes a `LeadEvent`, so a lead carries its own audit trail and a later agent never has to
guess how a booking came about.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

import emails as email_rules
import notifications
import offers as offer_rules
import shop_clock
from models import City, Lead, LeadEvent, Quote, Shop, ShopOffer

# A signed shop may agree offers before it launches publicly; the public query still requires `active`.
PARTNER_STATUSES = ("onboarding", "active")

PACKAGE_FOR_NEED = {"buy_2": "pair", "buy_4": "set_of_4"}
PACKAGE_LABELS = offer_rules.PACKAGE_LABELS
PACKAGE_PLAIN = offer_rules.PACKAGE_PLAIN
NEED_LABELS = {"buy_2": "2 tires", "buy_4": "4 tires", "changeover": "changeover",
               "repair": "repair", "not_sure": "not sure yet"}

BUDGET_LABELS = {"under_400": "under $400", "400_600": "$400-$600", "600_800": "$600-$800",
                 "800_1000": "$800-$1,000", "over_1000": "over $1,000", "not_sure": "no budget given"}
URGENCY_LABELS = {"today": "today", "tomorrow": "tomorrow", "this_week": "this week",
                  "next_week": "next week", "flexible": "flexible"}

OUTCOMES = ("confirmed", "alternative", "unavailable", "no_answer")
OUTCOME_LABELS = {"confirmed": "Still available", "alternative": "Different set available",
                  "unavailable": "Gone", "no_answer": "No answer yet"}
OUTCOME_EVENTS = {"confirmed": "shop_availability_confirmed", "alternative": "shop_alternative_offered",
                  "unavailable": "shop_availability_gone", "no_answer": "shop_did_not_answer"}
# Optional structured reason codes for analytics & agent routing without replacing human notes.
REASON_CODES = ("has_it", "other_brand", "other_size", "no_stock", "price_moved", "closed_that_day")

ROUTING_REASONS = {"shop_link": "the driver arrived from this shop's link",
                   "selected_offer": "the driver asked about this shop's offer",
                   "best_match": "closest agreed offer in the city",
                   "operator_review": "chosen by the operator"}

MAX_PRICE_CENTS = 1_000_000

# A shop has to have the rubber on the rack before it can fit it, and nobody has told us how long
# that takes. One day is the honest default until a shop says otherwise. This is display only, on
# purpose: it never refuses a request, never hides a window the shop offered, and never becomes a
# field the shop has to keep true every week. It is the sentence that stops a driver asking for a
# time two hours out and hearing yes from a shop that needs a day.
MIN_NOTICE_HOURS = 24
DRIVER_TZ = ZoneInfo("America/Toronto")


class RoutingError(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def package_for(lead: Lead) -> Optional[str]:
    """The package an offer has to be to answer this lead. None when no offer can answer it."""
    return PACKAGE_FOR_NEED.get(lead.need_type or "")


def _now() -> datetime:
    return datetime.now(timezone.utc)


# --------------------------------------------------------------- when it could realistically happen

def _driver_tz(tz_name: Optional[str] = None):
    if not tz_name:
        return DRIVER_TZ
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return DRIVER_TZ


def earliest_realistic(now: Optional[datetime] = None, tz_name: Optional[str] = None) -> datetime:
    """The soonest a partner shop could plausibly have the tires and fit them.

    Notice is counted in real hours, then pushed forward to the next weekday: a request made on a
    Friday afternoon lands on Monday morning, not on a Saturday night. Nothing is refused by this
    - the shop can still name any time it likes - so the answer is a sentence, not a gate.
    """
    zone = _driver_tz(tz_name)
    local = (now or _now()).astimezone(zone) + timedelta(hours=MIN_NOTICE_HOURS)
    while local.weekday() >= 5:
        local = (local + timedelta(days=1)).replace(hour=9, minute=0, second=0, microsecond=0)
    return local


def earliest_label(at: datetime, tz_name: Optional[str] = None) -> str:
    """A date a driver reads at a glance: "Thursday, December 10"."""
    zone = _driver_tz(tz_name)
    local = at.astimezone(zone) if at.tzinfo else at
    return f"{local:%A, %B} {local.day}"


def notice_line(now: Optional[datetime] = None, tz_name: Optional[str] = None) -> str:
    """The one sentence both driver screens say, so the copy can never drift between them."""
    return ("Most shops need about a day's notice, so the earliest this can usually be fitted is "
            f"{earliest_label(earliest_realistic(now, tz_name=tz_name), tz_name=tz_name)}.")


def _active_offers(session: Session, lead: Lead, package: str) -> list[ShopOffer]:
    """Every agreed offer in the lead's city that could answer this request, cheapest first.

    Deliberately not the public query: a shop that has signed but not launched can still be asked,
    and the operator needs to see a close-but-not-exact set to offer as an alternative.
    """
    now = _now()
    q = (
        select(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .where(
            Shop.city_id == lead.requested_city_id,
            Shop.status.in_(PARTNER_STATUSES),
            ShopOffer.status == "active",
            ShopOffer.package_type == package,
            ShopOffer.price_all_in_cents > 0,
            (ShopOffer.valid_from.is_(None)) | (ShopOffer.valid_from <= now),
            (ShopOffer.valid_until.is_(None)) | (ShopOffer.valid_until >= now),
        )
        .options(joinedload(ShopOffer.shop).joinedload(Shop.city))
        .order_by(ShopOffer.price_all_in_cents, ShopOffer.id)
    )
    return list(session.scalars(q).all())


def _differences(offer: ShopOffer, lead: Lead, size: str) -> list[str]:
    """Why this offer is not an exact answer to the request. Empty when it is."""
    reasons: list[str] = []
    if size and size not in (offer.tire_sizes or []):
        listed = ", ".join(offer.tire_sizes or []) or "no size listed"
        reasons.append(f"Offer is {listed}, not {size}.")
    if lead.tire_type in ("winter", "all_season", "summer", "performance"):
        if offer.tire_type != lead.tire_type:
            reasons.append(f"Offer is {str(offer.tire_type).replace('_', ' ')}.")
    return reasons


def _booked_today_map(session: Session, shop_ids: set, now: datetime,
                      tz_name: str = "America/Toronto") -> dict[str, int]:
    """Booked and already-completed visits per shop for today's local date, in one query."""
    if not shop_ids:
        return {}
    import quotes as quote_rules
    zone = quote_rules._tz(tz_name)
    local_day = now.astimezone(zone).date()
    # Convert both midnights independently. Adding exactly 24 hours to a UTC instant is wrong on a
    # daylight-saving day (23 or 25 hours long), which can count an appointment on the wrong local day
    # and move the capacity gate by one booking.
    day_start = datetime(local_day.year, local_day.month, local_day.day, tzinfo=zone).astimezone(timezone.utc)
    next_day = local_day + timedelta(days=1)
    day_end = datetime(next_day.year, next_day.month, next_day.day, tzinfo=zone).astimezone(timezone.utc)
    rows = session.execute(
        select(Lead.assigned_shop_id, func.count(func.distinct(Lead.id)))
        .select_from(Lead)
        .join(Quote, Quote.lead_id == Lead.id)
        .where(
            Lead.assigned_shop_id.in_(shop_ids),
            Lead.status.in_(("booked", "completed")),
            Quote.shop_id == Lead.assigned_shop_id,
            Quote.status == "accepted",
            Quote.appointment_at >= day_start,
            Quote.appointment_at < day_end,
        )
        .group_by(Lead.assigned_shop_id)
    ).all()
    return {str(sid): int(cnt) for sid, cnt in rows}


def _candidate(offer: ShopOffer, lead: Lead, size: str, booked_today: int = 0) -> dict:
    diffs = _differences(offer, lead, size)
    now = _now()
    fresh = offer_rules.is_fresh(offer, now)
    stamp = offer_rules.confirmed_stamp(offer)
    if stamp is not None and stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    stale_days = 0 if fresh or stamp is None else max(0, (now - stamp).days)
    return {
        "offer_id": str(offer.id),
        "shop_id": str(offer.shop_id),
        "shop_name": offer.shop.name,
        "shop_status": offer.shop.status,
        "shop_email": bool(offer.shop.email),
        "package_type": offer.package_type,
        "package_label": PACKAGE_LABELS.get(offer.package_type, offer.package_type),
        "brand": offer.brand,
        "brand_tier": offer.brand_tier,
        "condition": offer.condition,
        "tire_type": offer.tire_type,
        "tire_sizes": list(offer.tire_sizes or []),
        "price_all_in_cents": offer.price_all_in_cents,
        "availability_note": offer.availability_note,
        "is_fresh": fresh,
        "confirmed_at": stamp.isoformat() if stamp else None,
        "stale_days": stale_days,
        "install_capacity_per_day": int(offer.shop.install_capacity_per_day or 0),
        "booked_today": int(booked_today),
        "at_capacity_today": bool(
            int(offer.shop.install_capacity_per_day or 0) > 0
            and int(booked_today) >= int(offer.shop.install_capacity_per_day or 0)
        ),
        "matches": not diffs,
        "differences": diffs,
    }


def candidates(session: Session, lead: Lead) -> dict:
    """What the operator can ask, split into exact answers and near misses.

    Ranking follows the roadmap: the shop the driver arrived from, then the shop whose offer the
    driver asked about, then cheapest. `near_misses` exist so an operator who hears "gone" already
    knows what to offer instead, instead of starting again.
    """
    package = package_for(lead)
    size = offer_rules.normalize_size(lead.tire_size or "")
    city = session.get(City, lead.requested_city_id)
    base = {"city": city.name if city else None, "package": package,
            "package_label": PACKAGE_LABELS.get(package or "", None),
            "need_label": NEED_LABELS.get(lead.need_type, lead.need_type),
            "tire_size": size or None}
    if package is None:
        base.update({
            "matches": [], "near_misses": [], "count": 0, "reason":
            "This request is not a tire purchase (changeover, repair or not sure), so there is no "
            "agreed offer to check. Answer it by phone and record what happens."
        })
        return base

    rows = _active_offers(session, lead, package)
    matches = [o for o in rows if not _differences(o, lead, size)]
    near = [o for o in rows if _differences(o, lead, size)]

    def rank(offer: ShopOffer) -> tuple:
        linked = 0 if lead.shop_link_shop_id and offer.shop_id == lead.shop_link_shop_id else 1
        selected = 0 if lead.selected_offer_id == offer.id else 1
        return (linked, selected, offer.price_all_in_cents)

    matches.sort(key=rank)
    near.sort(key=rank)
    tz_name = city.timezone if city and city.timezone else "America/Toronto"
    booked_map = _booked_today_map(session, {o.shop_id for o in rows}, _now(), tz_name=tz_name)
    base.update({
        "matches": [_candidate(o, lead, size, booked_today=booked_map.get(str(o.shop_id), 0)) for o in matches],
        "near_misses": [_candidate(o, lead, size, booked_today=booked_map.get(str(o.shop_id), 0)) for o in near],
        "count": len(matches),
    })
    if not matches and not near:
        base["reason"] = ("No shop in this city has an agreed offer for this package yet. The request "
                          "waits, and the next shop call is the way to answer it.")
    elif not matches:
        base["reason"] = ("No agreed offer matches this size exactly. The near misses below are what "
                          "to offer as alternatives when you call.")
    return base


def _assigned_offer(session: Session, lead: Lead, shop: Shop) -> Optional[ShopOffer]:
    """The set actually selected by the desk, including an offer since paused."""
    assigned = session.get(ShopOffer, lead.assigned_offer_id) if lead.assigned_offer_id else None
    return assigned if assigned is not None and assigned.shop_id == shop.id else None


def _lead_offer(session: Session, lead: Lead, shop: Shop) -> Optional[ShopOffer]:
    """The assigned offer only while its recorded price is still eligible to be asked."""
    assigned = _assigned_offer(session, lead, shop)
    package = package_for(lead)
    if assigned and package and any(o.id == assigned.id for o in _active_offers(session, lead, package)):
        return assigned
    # Historical assignments that cannot be reconstructed must be reviewed, never guessed.
    return None


def _event(session: Session, lead: Lead, event_type: str, actor: str = "operator",
           notes: Optional[str] = None, payload: Optional[dict] = None) -> None:
    session.add(LeadEvent(lead_id=lead.id, event_type=event_type, actor=actor, notes=notes,
                          payload=payload or {}))


def _asked_and_silent(lead: Lead) -> bool:
    """The shop was asked and has said nothing: no answer, no near miss, no confirmation."""
    if lead.shop_alert_sent_at is None or lead.shop_confirmed_at is not None:
        return False
    return not (lead.shop_confirmation or {}).get("outcome")


def _record_silence(session: Session, lead: Lead, previous_shop_id, actor: str = "operator",
                    reason: str = "") -> None:
    """Write down that the shop left this request unanswered before it is handed to another shop.

    Without this the silence lives only in a timestamp that the reassignment then clears, so a shop
    that ignored three requests left no record of it anywhere and its own page counted nothing. The
    event is per request and per shop, which is what the shop's response record reads.
    """
    if not _asked_and_silent(lead):
        return
    previous = session.get(Shop, previous_shop_id) if previous_shop_id else None
    desk = shop_clock.desk_minutes(lead.shop_alert_sent_at, _now())
    _event(session, lead, "shop_not_answered", actor=actor,
           notes=reason or "Moved on without an answer.",
           payload={"shop_id": str(previous_shop_id),
                    "shop_name": previous.name if previous is not None else None,
                    "desk_minutes": desk,
                    "reason": reason or None,
                    "answered": False})


def _was_marked_silent(session: Session, lead: Lead, shop_id) -> bool:
    """Whether this shop already left this request unanswered, so re-asking needs a reason."""
    if shop_id is None:
        return False
    found = session.scalar(
        select(LeadEvent.id).where(
            LeadEvent.lead_id == lead.id,
            LeadEvent.event_type == "shop_not_answered",
            LeadEvent.payload["shop_id"].astext == str(shop_id),
        ).limit(1)
    )
    return found is not None


def assign(session: Session, lead: Lead, shop_id: Optional[str] = None,
           offer_id: Optional[str] = None, actor: str = "operator",
           reason: Optional[str] = None) -> dict:
    """Choose the shop to ask. Records why, and moves a new lead to `matched`.

    A lead that already has a recorded shop answer cannot be reassigned here: undoing a confirmed
    answer is a decision, not a click, so the operator has to say what happened first.

    `reason` is the operator's own words, kept apart from the routing label derived below: it is what
    allows a shop that never answered to be asked again, so it has to survive the label being set.
    """
    written = (reason or "").strip()[:500]
    if lead.status in ("completed", "lost"):
        raise RoutingError("This lead is closed. Reopen it before asking a shop.", 409)
    if lead.status == "booked":
        raise RoutingError("This visit is already booked. Contact the driver and shop before changing it.", 409)
    if lead.shop_confirmed_at is not None:
        raise RoutingError(
            "This shop already confirmed availability. Record what happened to that answer before "
            "asking someone else.", 409)

    pool = candidates(session, lead)
    choices = pool["matches"] + pool["near_misses"]
    chosen_offer: Optional[ShopOffer] = None

    if shop_id:
        try:
            shop_uuid = uuid.UUID(str(shop_id))
        except (ValueError, AttributeError, TypeError):
            raise RoutingError("That is not a shop id.")
        shop = session.get(Shop, shop_uuid)
        if shop is None:
            raise RoutingError("Shop not found.", 404)
        if shop.city_id != lead.requested_city_id:
            raise RoutingError(f"{shop.name} does not install in {pool['city']}.", 409)
        if shop.status not in PARTNER_STATUSES:
            raise RoutingError(f"{shop.name} has not signed yet, so there is nothing to check.", 409)
        if offer_id:
            try:
                offer_uuid = uuid.UUID(str(offer_id))
            except (ValueError, AttributeError, TypeError):
                raise RoutingError("That is not an offer id.")
            chosen_offer = session.get(ShopOffer, offer_uuid)
            if chosen_offer is None or chosen_offer.shop_id != shop.id:
                raise RoutingError("That offer does not belong to this shop.", 409)
            if not any(c["offer_id"] == str(offer_uuid) for c in choices):
                raise RoutingError("That offer is not a candidate for this request.", 409)
        else:
            chosen_offer = _lead_offer(session, lead, shop)
            if chosen_offer is None:
                matching = [c for c in choices if c["shop_id"] == str(shop.id)]
                chosen_offer = session.get(ShopOffer, uuid.UUID(matching[0]["offer_id"])) if matching else None
        if chosen_offer is None or chosen_offer.status != "active":
            raise RoutingError(
                f"{shop.name} has no agreed offer to check. Import its prices first, or ask it for a "
                "price on this request.", 409)
    else:
        if not choices:
            raise RoutingError(pool.get("reason") or "No shop can be asked yet.", 409)
        pick = choices[0]
        chosen_offer = session.get(ShopOffer, uuid.UUID(pick["offer_id"]))
        shop = chosen_offer.shop

    if chosen_offer is None:  # defensive: every branch above either sets it or raises
        raise RoutingError("No agreed offer to check.", 409)

    reason = "operator_review"
    if lead.shop_link_shop_id and shop.id == lead.shop_link_shop_id:
        reason = "shop_link"
    elif lead.selected_offer_id or lead.selected_offer_snapshot:
        reason = "selected_offer"
    elif not shop_id:
        reason = "best_match"

    previous_shop_id = lead.assigned_shop_id
    previous_offer_id = lead.assigned_offer_id
    reassigned = previous_shop_id is not None and previous_shop_id != shop.id
    changed_offer = previous_shop_id is not None and previous_offer_id != chosen_offer.id
    reason = (reason or "").strip()[:500]
    if reassigned:
        _record_silence(session, lead, previous_shop_id, actor=actor, reason=written)
        if _was_marked_silent(session, lead, shop.id) and not written:
            raise RoutingError(
                f"{shop.name} was already asked about this request and never answered. Write why it "
                "should be asked again before it is assigned a second time.", 409)
    if reassigned or changed_offer:
        # Moving to another shop invalidates any previous shop's ask/answer/reply token so the old
        # shop loses reply access and the new shop receives a fresh link and clean counter state.
        lead.shop_confirmation = None
        lead.shop_alert_sent_at = None
        lead.ask_reply_token = None

    lead.assigned_shop_id = shop.id
    lead.assigned_offer_id = chosen_offer.id
    lead.routing_reason = reason
    if lead.status == "new":
        lead.status = "matched"
    payload = {
        "shop_id": str(shop.id), "shop_name": shop.name, "offer_id": str(chosen_offer.id),
        "price_all_in_cents": chosen_offer.price_all_in_cents, "reason": reason,
    }
    if reassigned:
        payload["previous_shop_id"] = str(previous_shop_id)
    if written:
        payload["written_reason"] = written
    _event(session, lead, "shop_assigned", actor=actor, payload=payload)
    session.flush()
    return {"shop_id": str(shop.id), "shop_name": shop.name, "reason": reason,
            "reason_label": ROUTING_REASONS[reason],
            "offer": _candidate(chosen_offer, lead, offer_rules.normalize_size(lead.tire_size or "")),
            "lead_status": lead.status}


def vehicle_line(lead: Lead) -> Optional[str]:
    """The car, in the words a counter person uses: year, make, model, trim.

    It exists so a shop can check fitment before it says yes. A shop that has to ask "what is it
    going on?" has already spent the tap the one-tap reply was meant to save, and a wrong size costs
    it an order it cannot return.
    """
    parts = [str(lead.vehicle_year) if lead.vehicle_year else "", lead.vehicle_make, lead.vehicle_model]
    name = " ".join(part.strip() for part in parts if part and str(part).strip())
    if not name:
        return None
    trim = (lead.vehicle_trim or "").strip()
    return f"{name} {trim}".strip()


def size_note(lead: Lead) -> str:
    """Whether the size is the driver's own typing, which is the one a shop should glance at."""
    return " (the driver typed this in - worth a glance)" if lead.tire_size_source == "manual" else ""


def all_in_text(offer: Optional[ShopOffer]) -> str:
    """What the listed price covers, in one sentence the shop can read at the counter.

    The shop's own flags decide this, so the sentence cannot contradict the listing. An active offer
    is required to carry all five inclusions, so in practice this says "the price covers everything" -
    which is exactly the sentence that stops an out-the-door argument later. A row missing a flag is
    named rather than glossed over, because silence there would be a claim we cannot stand behind.
    """
    import quotes as quote_rules

    items = quote_rules.inclusions(offer)
    if not items:
        return ""
    included = [item["label"].lower() for item in items if item["included"]]
    missing = [item["label"].lower() for item in items if not item["included"]]
    if not included:
        return ""
    if len(included) == 1:
        body = included[0]
    else:
        body = ", ".join(included[:-1]) + " and " + included[-1]
    text = f"The price covers {body} - nothing added at the counter."
    if missing:
        text += f" Not included: {', '.join(missing)}."
    return text


def shop_alert_text(lead: Lead, shop: Shop, city_name: str, offer: Optional[ShopOffer],
                    reply_links: Optional[dict] = None) -> str:
    """The message the shop receives. Everything the roadmap asks for, and nothing about the driver.

    Written as a favour between businesses, because it is one: we are asking whether a set is still
    there, not placing an order. No driver name, phone or email leaves the shop-side view.

    With `reply_links`, the three answers are a tap each. Without a public URL there are no links and
    the message still works: reply, or call. A link that cannot be built is never printed.
    """
    asking_about = (PACKAGE_PLAIN.get(offer.package_type) if offer is not None
                    else NEED_LABELS.get(lead.need_type, "a set"))
    if asking_about in ("2 tires", "4 tires"):
        asking_about = asking_about + " (no price agreed yet)"
    if offer is not None:
        # The count is in the line, not inferred: a shop reading "set" has to guess whether that means a
        # pair or four, and a guess at the counter is exactly the miscommunication this message exists to
        # prevent. `a pair (2 tires)` cannot be misread.
        set_line = (f"{PACKAGE_PLAIN.get(offer.package_type, PACKAGE_LABELS.get(offer.package_type, offer.package_type))}"
                    f" - {offer.brand} {', '.join(offer.tire_sizes or [])}, "
                    f"${offer.price_all_in_cents / 100:,.2f} all-in ({offer.condition})")
        tier_line = f"Brand tier: {str(offer.brand_tier or 'not stated').replace('_', ' ')}"
    else:
        set_line = "No agreed offer on file - please price this request"
        tier_line = "Brand tier: not stated"
    inclusion_line = all_in_text(offer)
    lines = [
        f"Hi {shop.name},",
        "",
        f"A driver near {city_name} is asking about {asking_about} we have listed with you:",
        "",
        f"- Tires: {set_line}",
        f"- {tier_line}",
    ]
    if inclusion_line:
        lines.append(f"- {inclusion_line}")
    lines += [
        f"- Vehicle: {vehicle_line(lead) or 'not given'}",
        f"- Tire size: {(lead.tire_size or 'not provided') + size_note(lead)}",
        f"- Need: {NEED_LABELS.get(lead.need_type, lead.need_type)}"
        + (f", {str(lead.tire_type).replace('_', ' ')}" if lead.tire_type else ""),
        f"- Budget: {BUDGET_LABELS.get(lead.budget or '', 'not stated')}",
        f"- Timing: {URGENCY_LABELS.get(lead.urgency or '', 'not stated')}",
        "",
    ]
    if reply_links:
        # One tap each, on a phone at the counter. The links answer this one request and nothing else,
        # and they only record an answer - they do not publish a price or message the driver.
        lines += [
            "Answer in one tap (the link is for this request only):",
            f"- Yes, still available: {reply_links['confirmed']}",
            f"- A different set instead: {reply_links['alternative']}",
            f"- Gone, I can't do this one: {reply_links['unavailable']}",
            "",
            "For a different set, the page asks what you can do instead. If you would rather talk, "
            "reply to this email or call me.",
            "",
        ]
    lines += [
        "Can you confirm three things when you get a second?",
        "1. Do you still have it, or something close?",
        "2. The all-in installed price, taxes and disposal included.",
        "3. Your best appointment time in the next few days.",
        "",
        f"Reply to this email or call me and I will pass it straight to the driver. Reply STOP and we "
        f"will stop asking.",
        "",
        "Sam",
        "Tires4Today",
    ]
    return "\n".join(lines)


def send_alert(session: Session, lead: Lead, actor: str = "operator") -> dict:
    """Ask the assigned shop. Records the attempt whether or not delivery worked."""
    if lead.assigned_shop_id is None:
        raise RoutingError("Assign a shop before asking.", 409)
    shop = session.get(Shop, lead.assigned_shop_id)
    if shop is None:
        raise RoutingError("The assigned shop no longer exists. Assign another.", 409)
    if lead.shop_confirmed_at is not None:
        raise RoutingError("This shop has already answered. Nothing more to ask.", 409)
    if not shop.email:
        raise RoutingError(
            f"Add an email address for {shop.name} before asking. A call works too - record it as "
            "\"asked by phone\".", 409)

    offer = _lead_offer(session, lead, shop)
    # Only a desk-selected offer that has since lapsed is a reason to stop: asking a shop with no
    # offer on file is the long-standing "please price this request" path, and blocking it would
    # leave the operator with no way to ask at all.
    if lead.assigned_offer_id and offer is None:
        raise RoutingError("This shop's assigned offer is no longer active. Re-assign an active "
                           "offer before asking.", 409)
    city = session.get(City, lead.requested_city_id)
    # The token is minted only when the message is actually being sent, so a lead nobody asked about
    # has no link that could answer it. Imported here to keep shop_reply → routing one-way.
    import notifications as _notifications
    import shop_reply
    token = shop_reply.issue_token(session, lead)
    links = shop_reply.links(lead, token, _notifications.public_app_url())
    body = shop_alert_text(lead, shop, city.name if city else "", offer, reply_links=links)
    subject = f"Can you still do this set? {lead.tire_size or NEED_LABELS.get(lead.need_type, '')}".strip()
    # Through the wire, not straight at the transport: the message is recorded against the shop, so
    # "we asked them on Tuesday" is answerable and a second desk run cannot double-ask.
    result = email_rules.send(session, "shop_request", shop=shop, lead_id=lead.id,
                              subject=subject, body=body)

    if result.get("status") == "suppressed":
        _event(session, lead, "shop_alert_suppressed", actor=actor, notes=result.get("error"), payload={
            "shop_id": str(shop.id), "to": result["to"]})
        session.flush()
        raise RoutingError(
            f"{shop.name} asked us not to contact this address. No request was sent.", 409)
    if result["ok"]:
        lead.shop_alert_sent_at = _now()
        _event(session, lead, "shop_alert_sent", actor=actor, payload={
            "shop_id": str(shop.id), "to": result["to"], "transport": result["transport"]})
    else:
        _event(session, lead, "shop_alert_failed", actor=actor, notes=result.get("error"), payload={
            "shop_id": str(shop.id), "to": result["to"], "transport": result["transport"]})
    session.flush()
    if not result["ok"]:
        raise RoutingError(f"The message to {shop.name} did not send: {result.get('error')}.", 502)
    return {"shop_id": str(shop.id), "shop_name": shop.name, "sent_at": lead.shop_alert_sent_at,
            "transport": result["transport"], "message": body}


def mark_asked(session: Session, lead: Lead, how: str = "phone", actor: str = "operator") -> dict:
    """The operator asked by phone or in person. Counts as asked, so an answer can be recorded."""
    if lead.assigned_shop_id is None:
        raise RoutingError("Assign a shop before recording that you asked.", 409)
    shop = session.get(Shop, lead.assigned_shop_id)
    if shop is None:
        raise RoutingError("The assigned shop no longer exists. Assign another.", 409)
    how = (how or "phone").strip()[:40]
    if lead.shop_alert_sent_at is None:
        lead.shop_alert_sent_at = _now()
    _event(session, lead, "shop_asked_by_operator", actor=actor, notes=f"Asked by {how}.",
           payload={"how": how, "shop_id": str(shop.id), "shop_name": shop.name})
    session.flush()
    return {"asked_at": lead.shop_alert_sent_at, "how": how}


def _price_cents(value) -> Optional[int]:
    if value in (None, ""):
        return None
    try:
        cents = int(value)
    except (TypeError, ValueError):
        raise RoutingError("Price must be a whole number of cents.")
    if not (0 < cents <= MAX_PRICE_CENTS):
        raise RoutingError("Price must be between $0.01 and $10,000.")
    return cents


def _appointment(value, tz_name: str = "UTC") -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            raise RoutingError("Appointment time must be a date and time, like 2026-12-11T09:30.")
    if parsed.tzinfo is None:
        try:
            zone = ZoneInfo(tz_name or "UTC")
        except ZoneInfoNotFoundError:
            raise RoutingError("The city's time zone is invalid. Ask the desk to correct it.", 422)
        # A local clock time can be missing or repeated at a DST transition. Never guess which
        # instant the operator meant; ask for an unambiguous time instead.
        candidates = []
        for fold in (0, 1):
            candidate = parsed.replace(tzinfo=zone, fold=fold)
            if candidate.astimezone(timezone.utc).astimezone(zone).replace(tzinfo=None) == parsed:
                candidates.append(candidate)
        offsets = {candidate.utcoffset() for candidate in candidates}
        if len(offsets) != 1:
            raise RoutingError("That local time is missing or ambiguous due to daylight saving. Pick another time.", 422)
        parsed = candidates[0]
    return parsed


def record_answer(session: Session, lead: Lead, body: dict, actor: str = "operator",
                  via: Optional[str] = None) -> dict:
    """Record what the shop said. This is the gate: no answer means no quote and no booking.

    `actor` is the authenticated operator/agent name (for audit events) or `shop` when it came
    from the shop's own reply link; `via` distinguishes `operator` vs `shop` on the driver-facing
    confirmation card so internal account names are never leaked to drivers.
    """
    outcome = str((body or {}).get("outcome") or "").strip().lower()
    if outcome not in OUTCOMES:
        raise RoutingError("Outcome must be one of: " + ", ".join(OUTCOMES) + ".")
    if lead.assigned_shop_id is None:
        raise RoutingError("Assign a shop before recording an answer.", 409)
    shop = session.get(Shop, lead.assigned_shop_id)
    if shop is None:
        raise RoutingError("The assigned shop no longer exists.", 409)
    if lead.shop_confirmed_at is not None:
        raise RoutingError("Availability is already confirmed for this lead.", 409)
    prior = (lead.shop_confirmation or {}).get("outcome")
    if prior and outcome != prior and body.get("previous_outcome") != prior:
        raise RoutingError("The recorded answer changed. Review it before recording a different answer.", 409)
    if lead.shop_alert_sent_at is None:
        raise RoutingError(
            f"Ask {shop.name} first. Send the request or record that you asked by phone.", 409)

    note = (str(body.get("note") or "").strip())[:500]
    raw_reason = str(body.get("reason_code") or "").strip().lower()
    if raw_reason and raw_reason not in REASON_CODES:
        raise RoutingError("Reason code must be one of: " + ", ".join(REASON_CODES) + ".")
    reason_code = raw_reason or None
    price = _price_cents(body.get("price_all_in_cents"))
    city = session.get(City, lead.requested_city_id)
    appointment = _appointment(body.get("appointment_at"), city.timezone if city else "America/Toronto")

    if outcome == "confirmed" and price is None:
        raise RoutingError("A confirmed availability needs the all-in installed price the shop quoted.")
    if outcome == "alternative" and not note:
        raise RoutingError("Say what the shop offered instead, so the driver gets a real option.")

    resolved_via = via or ("shop" if actor == "shop" else "operator")
    payload = {"shop_id": str(shop.id), "shop_name": shop.name, "outcome": outcome,
               "price_all_in_cents": price,
               "appointment_at": appointment.isoformat() if appointment else None, "note": note or None,
               # The window the shop named, if it named one. The date is already resolved, so this
               # label is what both the driver and the desk read instead of a phone call.
               "window": (str(body.get("window") or "").strip() or None),
               "window_label": (str(body.get("window_label") or "").strip() or None),
               # Who answered. The driver-facing quote says the shop confirmed it; this is how the
               # page knows whether a person typed it in or the shop tapped it themselves.
               "via": resolved_via}
    if reason_code:
        payload["reason_code"] = reason_code
    if outcome == "confirmed":
        lead.shop_confirmed_at = _now()
        lead.shop_confirmation = {**payload, "confirmed_at": lead.shop_confirmed_at.isoformat()}
    else:
        # A near miss is still recorded on the lead, but it never counts as a confirmation.
        lead.shop_confirmation = {**payload, "recorded_at": _now().isoformat()}

    _event(session, lead, OUTCOME_EVENTS[outcome], actor=actor, notes=note or None, payload=payload)
    session.flush()
    return availability_state(session, lead)


def notify_unavailable(session: Session, lead: Lead) -> dict:
    """Enqueue in the answer transaction. Never send before this transaction commits."""
    from models import DriverFollowup

    task = DriverFollowup(lead_id=lead.id, shop_id=lead.assigned_shop_id,
                          was_booked=lead.status == "booked", asked_at=lead.shop_alert_sent_at)
    session.add(task)
    session.flush()
    _event(session, lead, "driver_unavailable_queued", actor="system", payload={
        "followup_id": str(task.id), "shop_id": str(lead.assigned_shop_id),
        "was_booked": task.was_booked,
    })
    return {"sent": False, "queued": True, "manual_contact_needed": True,
            "followup_id": str(task.id)}


def booking_blocked_reason(lead: Lead) -> Optional[str]:
    """Why a booking cannot be made yet, or None when one can. Never bypassed by the UI alone."""
    if lead.assigned_shop_id is None:
        return "No shop has been asked yet."
    if lead.shop_confirmed_at is None:
        return "The shop has not confirmed this set is still available."
    if lead.status in ("lost", "completed"):
        return "This lead is closed."
    return None


def serialize_events(session: Session, lead: Lead, limit: int = 20) -> list[dict]:
    rows = session.scalars(
        select(LeadEvent).where(LeadEvent.lead_id == lead.id)
        .order_by(LeadEvent.created_at.desc(), LeadEvent.id.desc()).limit(limit)
    ).all()
    return [{"type": e.event_type, "at": e.created_at.isoformat() if e.created_at else None,
             "actor": e.actor, "notes": e.notes, "payload": e.payload or {}} for e in rows]


def availability_state(session: Session, lead: Lead) -> dict:
    """Everything the operator needs on one screen, including what is missing before a booking."""
    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    city = session.get(City, lead.requested_city_id)
    blocked = booking_blocked_reason(lead)
    # Historical repairs must be able to name the set a shop actually answered, even when that offer
    # has since been paused or expired: a dead dropdown is how a verified answer stays unrecorded.
    legacy_offers = []
    if shop is not None:
        size = offer_rules.normalize_size(lead.tire_size or "")
        rows = session.scalars(
            select(ShopOffer).where(ShopOffer.shop_id == shop.id)
            .order_by(ShopOffer.created_at.desc()).limit(25)
        ).all()
        legacy_offers = [_candidate(offer, lead, size) for offer in rows]
    return {
        "lead_id": str(lead.id),
        "lead_status": lead.status,
        "timezone": city.timezone if city else "America/Toronto",
        "assigned_shop": None if shop is None else {
            "id": str(shop.id), "name": shop.name, "status": shop.status,
            "has_email": bool(shop.email),
        },
        "assigned_offer_id": str(lead.assigned_offer_id) if lead.assigned_offer_id else None,
        "routing_reason": lead.routing_reason,
        "routing_reason_label": ROUTING_REASONS.get(lead.routing_reason or "", None),
        "asked_at": lead.shop_alert_sent_at.isoformat() if lead.shop_alert_sent_at else None,
        "confirmation": lead.shop_confirmation,
        "confirmed_at": lead.shop_confirmed_at.isoformat() if lead.shop_confirmed_at else None,
        "booking_blocked": blocked,
        "can_book": blocked is None,
        "candidates": candidates(session, lead),
        "legacy_offers": legacy_offers,
        "events": serialize_events(session, lead),
    }
