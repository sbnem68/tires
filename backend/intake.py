"""The shop's own side of the marketplace: one private link, no account, prices kept current by the
person who actually knows them.

Why a token and not a login
---------------------------
300 shops with passwords is 300 password resets, 300 support calls and 300 ways to lose a Tuesday. The
shop already has an email address and a browser; the only thing they need is a link that identifies
which shop they are. This is the same credential model as a driver's quote link: the token is the
secret, it is long and random, it can be rotated, and it grants exactly one shop's own data - never
another shop's, never the operator's inbox, never a driver's contact details.

The three things a shop can do
------------------------------
1. **Read** their own offers and how current each one is (`GET  /api/shop/{token}`).
2. **Confirm** a price for the week - one tap, no typing, the reason they will actually come back.
3. **Change** a price or mark a set gone, and **add** a new size they now stock.

What a shop cannot do
---------------------
Publish itself. A new offer lands as a draft and appears to drivers only through the operator's existing
publish gate, because a typo in a price is a promise we would have to honour. Confirming an *existing*
active offer is not publishing: it is the shop repeating a price the operator already approved, and that
is the action the weekly window depends on.

Every write is recorded on the offer (`confirmed_at`, `price_week_start`, `confirmed_via`) so the
operator can see, for any city, how much of what drivers are shown was actually confirmed this week.
"""
from __future__ import annotations

import secrets
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

import missed_demand
import notifications
import offers as offer_rules
import photos as photo_rules
import receipt
import shop_reply
from models import FOUNDING_FREE_INSTALLS, City, Lead, Quote, Shop, ShopOffer

TOKEN_BYTES = 24  # 32 url-safe characters
MAX_OFFERS_PER_RESPONSE = 60
# How far a shop may move its own price and still publish without an operator. A percentage alone is
# the wrong shape at both ends of a price list, so the rule is a percentage with a floor and a ceiling:
#
#   * 20% is a real repricing - a supplier increase, a seasonal markdown, matching the shop across the
#     road. Beyond a fifth, the number is usually not the same product any more.
#   * $25 is a rounding, not a repricing. A pair at $149 moving to $165 is 11% and would publish anyway,
#     but at $99 the same $16 is 16% and would otherwise be held - the floor keeps cheap listings from
#     being policed harder than expensive ones.
#   * $300 is the largest swing that is still "the same set of tires". Without a ceiling, 20% of a $2,400
#     set of four is a $480 move that publishes itself, which is more than most shops want to discover
#     they promised.
#
# A shop that moves further than this is not being punished: its change waits for one person to look at
# it, which is the difference between a decimal point and a decision.
PRICE_SELF_PUBLISH_BAND = 0.20
PRICE_SELF_PUBLISH_FLOOR_CENTS = 2500
PRICE_SELF_PUBLISH_CEILING_CENTS = 30000


def inside_publish_band(previous_cents: int, new_cents: int) -> bool:
    """Whether a shop's own price change may reach drivers without a person reading it first."""
    if previous_cents <= 0:
        return False
    delta = abs(new_cents - previous_cents)
    if delta <= PRICE_SELF_PUBLISH_FLOOR_CENTS:
        return True
    return (delta <= PRICE_SELF_PUBLISH_CEILING_CENTS
            and delta <= int(previous_cents * PRICE_SELF_PUBLISH_BAND))


# What a shop is allowed to send. Everything else about an offer is decided by the product, not typed by
# a shop on a phone: the package implies the tire count, the city comes from the shop, "all-in" is
# enforced, and the currency is CAD.
# A listing is four prices: two pairs and two sets of four. The split is even because a shop that only
# sells pairs is still a shop, and a cap of "four, however you like" would let one package starve the
# other. Raising it for one shop is a row, not a deploy.
SLOTS_PER_PACKAGE = 2

# Statuses that hold a slot. A paused price does not: taking a set down is how a shop makes room.
SLOT_HOLDING_STATUSES = ("active", "draft")


def _holds_slot(offer: ShopOffer, now: Optional[datetime] = None) -> bool:
    """Whether this offer occupies one of the shop's listing slots right now.

    An active price past its own last date is not showing and cannot be booked, so it must not hold a
    slot: a shop at its limit was being told to take something down that drivers cannot even see.
    A draft keeps its slot even when its dates have passed, because a draft is unfinished work the
    shop can still complete; quietly releasing it would throw away what they typed.
    """
    if offer.status not in SLOT_HOLDING_STATUSES:
        return False
    if offer.status == "active" and offer.valid_until is not None:
        moment = now or datetime.now(timezone.utc)
        if offer.valid_until < moment:
            return False
    return True


EDITABLE_FIELDS = (
    "package_type", "tire_size", "brand", "brand_tier", "tire_type", "condition",
    "price_all_in", "availability_note",
)


class IntakeError(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# --------------------------------------------------------------------------- tokens

def issue_token(session: Session, shop: Shop, now: Optional[datetime] = None) -> str:
    """Give the shop a link. Re-issuing rotates it: the old URL stops working, which is the point."""
    shop.intake_token = secrets.token_urlsafe(TOKEN_BYTES)
    shop.intake_issued_at = now or datetime.now(timezone.utc)
    session.flush()
    return shop.intake_token


def shop_from_token(session: Session, token: str, touch: bool = False) -> Shop:
    token = (token or "").strip()
    if len(token) < 16:
        raise IntakeError("That link is not valid.", 404)
    shop = session.scalar(select(Shop).where(Shop.intake_token == token))
    if shop is None:
        raise IntakeError("That link is not valid. Ask us for a new one.", 404)
    if touch:
        shop.intake_last_seen_at = datetime.now(timezone.utc)
    return shop


# --------------------------------------------------------------------------- reading

def shop_offers(session: Session, shop: Shop) -> list[ShopOffer]:
    return list(session.scalars(
        select(ShopOffer)
        .where(ShopOffer.shop_id == shop.id)
        .order_by(ShopOffer.package_type, ShopOffer.brand, ShopOffer.tire_sizes)
        .limit(MAX_OFFERS_PER_RESPONSE)
    ).all())


def offer_state(offer: ShopOffer, now: Optional[datetime] = None) -> str:
    """The one word a shop needs: is this price on the site right now, or does it need me?

    `live`        - visible to drivers and confirmed inside the window.
    `expiring`    - visible, but the week is nearly up; confirming keeps it up.
    `unconfirmed` - not visible because nobody has confirmed it this week.
    `draft`       - waiting for the operator to publish it.
    `paused`      - the shop or the operator took it down.
    `expired`     - past its own valid-until, so it cannot be shown.
    """
    now = now or datetime.now(timezone.utc)
    if offer.status == "draft":
        return "draft"
    if offer.status != "active":
        return "paused"
    if offer.valid_until and offer.valid_until < now:
        return "expired"
    if not offer_rules.is_fresh(offer, now):
        return "unconfirmed"
    remaining = offer_rules.FRESHNESS_WINDOW_DAYS - (now - offer_rules.confirmed_stamp(offer)).days
    return "expiring" if remaining <= 2 else "live"


STATE_COPY = {
    "live": "Showing to drivers. Confirmed this week.",
    "expiring": "Showing to drivers, but this confirmation is nearly a week old.",
    "unconfirmed": "Hidden until you confirm this price for this week.",
    "draft": "Saved — our desk checks new offers before they go live. You can keep editing or adding photos anytime.",
    "paused": "Not showing. You or we took it down.",
    "expired": "Past the last date you gave us.",
}

CLEAN_PHOTO_REMINDER = "Keep shop signs, counter phone numbers, and street addresses out of tire photos."


def _review_stage(state: str) -> dict:
    """3-stage unison progress tracker shown to the shop so publishing feels transparent."""
    if state in ("live", "expiring"):
        step, key = 3, "live"
    elif state == "draft":
        step, key = 2, "desk_check"
    elif state in ("unconfirmed", "expired"):
        step, key = 2, "needs_tap"
    else:
        step, key = 0, "paused"
    return {
        "step": step,
        "key": key,
        "steps": [
            {"num": 1, "label": "Saved", "done": step >= 1},
            {"num": 2, "label": "Desk check", "done": step >= 3, "current": step == 2},
            {"num": 3, "label": "Live to drivers", "done": step >= 3, "current": step == 3},
        ],
    }


def _driver_preview(offer: ShopOffer, photos: list[dict], shop: Optional[Shop] = None,
                    city_name: str = "") -> dict:
    """Exact blind driver card preview so shops see how their offer appears without leaking shop identity."""
    n = offer.tire_count or offer_rules.PACKAGE_TIRE_COUNT.get(offer.package_type, 4)
    owner = shop or getattr(offer, "shop", None)
    resolved_city = city_name or (
        owner.city.name if owner is not None and getattr(owner, "city", None) else ""
    )
    area = offer_rules.partner_area(owner, resolved_city)
    return {
        "shop_name": offer_rules.partner_area_label(owner, resolved_city),
        "partner_area": area,
        "shop_identity_hidden": True,
        "package_type": offer.package_type,
        "package_label": offer_rules.PACKAGE_LABELS.get(offer.package_type, offer.package_type),
        "tire_size": offer.tire_sizes[0] if offer.tire_sizes else None,
        "brand": offer.brand,
        "brand_tier": offer.brand_tier,
        "tire_type": offer.tire_type,
        "condition": offer.condition,
        "price_all_in_cents": offer.price_all_in_cents,
        "includes": [f"{n} tires", "Mounting", "Balancing", "Disposal", "Taxes"],
        "availability_note": offer_rules.public_availability_note(offer.availability_note),
        # Use shop-only image URLs for draft previews, with driver-safe captions.
        "photos": [{**photo, "caption": photo_rules.public_caption(photo.get("caption"))}
                   for photo in photos],
    }


def serialize_offer(offer: ShopOffer, session: Optional[Session] = None,
                    shop_token: Optional[str] = None, shop: Optional[Shop] = None,
                    city_name: str = "") -> dict:
    state = offer_state(offer)
    photos = (
        photo_rules.photo_strip(session, offer.id, shop_token=shop_token)
        if session is not None else []
    )
    owner = shop or (session.get(Shop, offer.shop_id) if session is not None else getattr(offer, "shop", None))
    resolved_city = city_name
    if not resolved_city and owner is not None:
        if getattr(owner, "city", None) is not None:
            resolved_city = owner.city.name
        elif session is not None and owner.city_id is not None:
            city_obj = session.get(City, owner.city_id)
            resolved_city = city_obj.name if city_obj else ""
    state_label = STATE_COPY.get(state, state)
    public_blocked = bool(session is not None and state in ("live", "expiring")
                          and offer_rules.why_not_public(session, offer))
    if public_blocked:
        state_label = "Saved; not currently showing to drivers."
    review_stage = _review_stage(state)
    if public_blocked:
        review_stage = {"step": 2, "key": "not_visible", "steps": [
            {"num": 1, "label": "Saved", "done": True},
            {"num": 2, "label": "Not yet eligible", "done": False, "current": True},
            {"num": 3, "label": "Live to drivers", "done": False, "current": False},
        ]}
    return {
        "id": str(offer.id),
        "package_type": offer.package_type,
        "package_label": offer_rules.PACKAGE_LABELS.get(offer.package_type, offer.package_type),
        "tire_size": offer.tire_sizes[0] if offer.tire_sizes else None,
        "brand": offer.brand,
        "brand_tier": offer.brand_tier,
        "tire_type": offer.tire_type,
        "condition": offer.condition,
        "price_all_in_cents": offer.price_all_in_cents,
        "availability_note": offer.availability_note,
        "state": state,
        "state_label": state_label,
        "confirmed_at": offer_rules.confirmed_stamp(offer).isoformat() if offer_rules.confirmed_stamp(offer) else None,
        "updated_at": offer.updated_at.isoformat() if getattr(offer, "updated_at", None) else None,
        "valid_until": offer.valid_until.date().isoformat() if offer.valid_until else None,
        "needs_confirmation": state in ("unconfirmed", "expiring"),
        "can_edit_draft": offer.status in ("draft", "inactive"),
        "can_withdraw_draft": offer.status == "draft",
        "review_stage": review_stage,
        "review_checks": {
            "has_price": bool(offer.price_all_in_cents and offer.price_all_in_cents > 0),
            "has_photos": len(photos) > 0,
            "photo_count": len(photos),
            "recommended_photos": 3,
            "clean_photo_reminder": CLEAN_PHOTO_REMINDER,
        },
        "driver_preview": _driver_preview(offer, photos, shop=owner, city_name=resolved_city),
        "photos": photos,
        "photo_count": len(photos),
    }


def local_demand_for_city(session: Session, city: Optional[City], days: int = 30, limit: int = 8) -> dict:
    """Real unmatched driver feelers in this shop's city from `missed_demand`.

    Never invents a count and never returns driver contact details — only tire sizes and real counts
    from the database so a shop knows what local drivers are already asking for.
    """
    if city is None:
        return {"days": days, "city": None, "total_asked": 0, "sizes": []}
    report = missed_demand.report(session, days=days, city=city)
    rows = report.get("cities") or []
    if not rows:
        return {"days": report["days"], "city": city.name, "total_asked": 0, "sizes": []}
    gaps = [
        {"tire_size": g["tire_size"], "asked": g["asked"], "open": g["open"]}
        for g in (rows[0].get("gaps") or [])[:limit]
    ]
    return {
        "days": report["days"],
        "city": city.name,
        "total_asked": sum(g["asked"] for g in gaps),
        "sizes": gaps,
    }


def matching_demand_count(session: Session, shop: Shop, tire_size: str, days: int = 30) -> int:
    """How many real non-demo Tires4Today drivers in this shop's city asked for this exact size recently."""
    if not tire_size or shop.city_id is None:
        return 0
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    count = session.scalar(
        select(func.count(Lead.id))
        .where(Lead.requested_city_id == shop.city_id)
        .where(Lead.tire_size_normalized == tire_size)
        .where(Lead.created_at >= cutoff)
        .where(Lead.is_demo.is_(False))
        .where(Lead.lead_origin == "tires4today")
        .where(Lead.status.in_(missed_demand.OPEN))
    )
    return int(count or 0)


def slot_capacity(session: Session, shop: Shop) -> dict:
    """How much of the shop's listing is used, per package, and what the next step is.

    This is the one number that makes the offer commercial rather than restrictive: four prices is
    what a driver needs to see a real choice, and it is what a shop can keep true in a minute a week.
    """
    limit = int(shop.offer_slot_limit or 4)
    per_package_cap = max(1, limit // 2)
    counts = {"pair": 0, "set_of_4": 0}
    now = datetime.now(timezone.utc)
    for offer in shop.offers if shop.offers is not None else []:
        if _holds_slot(offer, now) and offer.package_type in counts:
            counts[offer.package_type] += 1
    used = sum(counts.values())
    left = max(0, limit - used)
    packages = {
        package: {
            "used": counts[package],
            "cap": per_package_cap,
            "left": max(0, per_package_cap - counts[package]),
            "label": offer_rules.PACKAGE_LABELS.get(package, package),
        }
        for package in ("pair", "set_of_4")
    }
    return {
        "limit": limit,
        "used": used,
        "left": left,
        "per_package_cap": per_package_cap,
        "packages": packages,
        "full": left == 0,
        "upsell": (None if left > 0 else
                   f"Your listing covers {limit} prices ({per_package_cap} pairs and "
                   f"{per_package_cap} sets of 4). Reply to this email and we will add more."),
    }


def _retire_expired_active(session: Session, shop: Shop) -> None:
    """Clear the active flag from prices whose last date has passed.

    Two reasons this happens before anything else on a write: those rows cannot show or be booked,
    so leaving them active hides the real slot count from the shop, and the unique index on active
    offers would otherwise collide with a genuinely new price for the same size and package.
    """
    session.execute(
        update(ShopOffer)
        .where(
            ShopOffer.shop_id == shop.id,
            ShopOffer.status == "active",
            ShopOffer.valid_until < func.now(),
        )
        .values(status="inactive")
    )


def _check_capacity(session: Session, shop: Shop, package_type: str, ignore: Optional[ShopOffer] = None) -> None:
    """Refuse a write that would put the shop over its listing, and say what to do about it.

    A paused offer holds no slot, so a shop can always free room by taking something down. So does an
    expired one, which is why expired rows are retired before the count: a shop at its limit was being
    told to take down a price that drivers could not see. The shop row is locked for the same reason
    the booking gate locks it - two prices submitted at once must not both pass a one-slot check.
    The operator can still import whatever a shop sends by raising `offer_slot_limit` first.
    """
    session.execute(select(Shop.id).where(Shop.id == shop.id).with_for_update())
    _retire_expired_active(session, shop)
    session.refresh(shop, ["offers"])
    limit = int(shop.offer_slot_limit or 4)
    per_package_cap = max(1, limit // 2)
    now = datetime.now(timezone.utc)
    holding = [o for o in shop.offers
               if _holds_slot(o, now) and o.id != getattr(ignore, "id", None)]
    if len(holding) >= limit or sum(1 for o in holding if o.package_type == package_type) >= per_package_cap:
        label = offer_rules.PACKAGE_LABELS.get(package_type, package_type)
        raise IntakeError(
            f"Your listing already has {per_package_cap} {label.lower()} prices. "
            "Take one down, or reply to this email and we will add more slots.", 409)


def intake_url_for_token(token: str, anchor: str = "") -> str:
    """The one way to build a shop's own link, from a token or from the shop row."""
    if not token:
        return ""
    base = notifications.public_app_url()
    path = f"/shop/{token}{anchor}"
    return f"{base}{path}" if base else path


def intake_url(shop: Shop, anchor: str = "") -> str:
    """The one way to build a shop's own link. Rotation then means one thing in one place.

    The receipt, the reminders and the operator screen all call this, so a rotated token cannot leave a
    dead link in an inbox. An anchor keeps the shop on the exact card it was mailed about.
    """
    return intake_url_for_token(shop.intake_token or "", anchor)


def driver_url(shop: Shop, city: Optional[City]) -> str:
    """The shop's own public showcase & $0-fee link: shows its 4 featured rack offers first and
    carries `source=shop_link` into any Tire Match request so the shop never pays a referral fee.

    Only issued when the city's public funnel is actually open (`public_listing_enabled=True`) so an
    onboarded shop in an unlaunched/planned market is never handed a link that rejects its customers.
    """
    if not shop.slug or city is None or not city.slug or not city.public_listing_enabled:
        return ""
    base = notifications.public_app_url()
    path = f"/{city.slug}/shops/{shop.slug}?source=shop_link"
    return f"{base}{path}" if base else path


def pending_requests_for_shop(session: Session, shop: Shop, limit: int = 20) -> list[dict]:
    """Open driver inquiries currently assigned to this shop awaiting its answer on `/shop/{token}`.

    Uses `shop_reply.public_state` so this list obeys the exact same PII allow-list (never exposes
    driver name, phone, email, postal code, or `ask_reply_token`).
    """
    rows = session.scalars(
        select(Lead)
        .where(
            Lead.assigned_shop_id == shop.id,
            Lead.shop_alert_sent_at.is_not(None),
            Lead.shop_confirmed_at.is_(None),
            Lead.shop_confirmation.is_(None),
            Lead.status.notin_(("booked", "completed", "lost")),
        )
        .order_by(Lead.shop_alert_sent_at.desc())
        .limit(limit)
    ).all()
    items = []
    for lead in rows:
        state = shop_reply.public_state(session, lead)
        if state.get("can_answer"):
            items.append({
                "id": str(lead.id),
                "asked_at": lead.shop_alert_sent_at.isoformat() if lead.shop_alert_sent_at else None,
                **state,
            })
    return items


def retractable_requests_for_shop(session: Session, shop: Shop, limit: int = 20) -> list[dict]:
    rows = session.scalars(select(Lead).where(
        Lead.assigned_shop_id == shop.id, Lead.shop_alert_sent_at.is_not(None),
        Lead.shop_confirmed_at.is_not(None), Lead.status.notin_(("completed", "lost")),
    ).order_by(Lead.shop_confirmed_at.desc()).limit(limit)).all()
    return [{"id": str(lead.id), **shop_reply.public_state(session, lead)}
            for lead in rows if shop_reply.public_state(session, lead).get("can_retract")]


def upcoming_visits_for_shop(session: Session, shop: Shop, limit: int = 20,
                             now: Optional[datetime] = None) -> list[dict]:
    """Booked, released visits coming to this shop's bay, strictly PII-free.

    Email used to be the only channel telling a shop a driver had booked; if mail failed or sat
    unread, the bay had no on-page view of incoming visits. Every field here is allow-listed:
    Arrival Code, appointment time, vehicle, tire set and confirmed all-in price — NEVER driver
    name, phone, email, postal code, or quote token.
    """
    moment = now or datetime.now(timezone.utc)
    cutoff = moment - timedelta(hours=12)
    city = session.get(City, shop.city_id) if shop.city_id else None
    try:
        shop_zone = ZoneInfo((city.timezone if city and city.timezone else None) or "America/Toronto")
    except ZoneInfoNotFoundError:
        shop_zone = timezone.utc
    local_today = moment.astimezone(shop_zone).date()
    leads = session.scalars(
        select(Lead)
        .where(
            Lead.assigned_shop_id == shop.id,
            Lead.status == "booked",
            Lead.released_at.is_not(None),
        )
        .order_by(Lead.released_at.desc())
        .limit(limit * 2)
    ).all()
    if not leads:
        return []

    items = []
    for lead in leads:
        if (lead.shop_confirmation or {}).get("outcome") == "unavailable":
            continue  # withdrawn bookings are not confirmed upcoming visits
        quote = session.scalar(
            select(Quote)
            .where(Quote.lead_id == lead.id, Quote.shop_id == shop.id, Quote.status == "accepted")
            .order_by(Quote.accepted_at.desc().nullslast(), Quote.created_at.desc())
            .limit(1)
        )
        if quote is None:
            quote = session.scalar(
                select(Quote)
                .where(Quote.lead_id == lead.id, Quote.shop_id == shop.id,
                       Quote.status.in_(("sent", "draft")))
                .order_by(Quote.created_at.desc())
                .limit(1)
            )
        appt = quote.appointment_at if quote is not None else None
        if appt is not None and appt.tzinfo is None:
            appt = appt.replace(tzinfo=timezone.utc)
        if appt is not None and appt < cutoff:
            continue
        released = lead.released_at
        if released is not None and released.tzinfo is None:
            released = released.replace(tzinfo=timezone.utc)
        pkg = quote.package_type if quote is not None else None
        cents = quote.price_all_in_cents if quote is not None else None
        items.append({
            "lead_id": str(lead.id),
            "lead_reference": str(lead.id)[:8].upper(),
            "arrival_reference": lead.arrival_reference,
            "appointment_at": appt.isoformat() if appt is not None else None,
            "timezone": getattr(shop_zone, "key", "UTC"),
            "released_at": released.isoformat() if released is not None else None,
            "vehicle": notifications.vehicle_summary(lead) or None,
            "tire_size": (quote.tire_size if quote is not None else lead.tire_size) or "",
            "brand": quote.brand if quote is not None else None,
            "condition": quote.condition if quote is not None else None,
            "package_type": pkg,
            "package_label": offer_rules.PACKAGE_LABELS.get(pkg, pkg) if pkg else None,
            "tire_count": quote.tire_count if quote is not None else None,
            "price_all_in_cents": cents,
            "price_display": (f"${cents / 100:,.0f}" if cents and cents % 100 == 0
                              else (f"${cents / 100:,.2f}" if cents else None)),
            "is_today": bool(appt is not None and appt.astimezone(shop_zone).date() == local_today),
            "_sort_appt": appt or datetime.max.replace(tzinfo=timezone.utc),
        })

    items.sort(key=lambda row: (row["_sort_appt"], row["released_at"] or ""))
    for row in items:
        row.pop("_sort_appt", None)
    return items[:limit]


def needs_setup(shop: Shop, offers_count: int) -> bool:
    """Whether the shop still genuinely needs the 4-step setup banner.

    An active shop that already has an address, daily install capacity, and at least one offer on
    the board is set up — even if it was seeded or imported with `onboarding_step < 5` — so the
    page must not contradict itself by saying "You haven't finished setting up."
    """
    if int(shop.onboarding_step or 0) >= ONBOARDING_LAST_STEP:
        return False
    if (shop.status == "active"
            and bool((shop.address or "").strip())
            and int(shop.install_capacity_per_day or 0) > 0
            and offers_count > 0):
        return False
    return True


DEFAULT_FEE_SET_CENTS = 3500
DEFAULT_FEE_PAIR_CENTS = 2000


def _terms(shop: Shop, session: Optional[Session] = None) -> dict:
    """The commercial deal, always returned from the shop's own row so no screen invents a figure."""
    raw_set = getattr(shop, "referral_fee_set_cents", None)
    raw_pair = getattr(shop, "referral_fee_pair_cents", None)
    if session is not None:
        import visits
        free_left = visits.founding_free_installs_left(session, shop)
    else:
        free_left = None
    return {
        "fee_set_cents": int(DEFAULT_FEE_SET_CENTS if raw_set is None else raw_set),
        "fee_pair_cents": int(DEFAULT_FEE_PAIR_CENTS if raw_pair is None else raw_pair),
        "founding_partner": bool(getattr(shop, "founding_partner", False)),
        "founding_free_installs": FOUNDING_FREE_INSTALLS,
        "founding_free_installs_left": free_left,
        "listing_fee_cents": 0,
        "monthly_fee_cents": 0,
        "own_link_fee_cents": 0,
    }


def set_reminders(session: Session, shop: Shop, opt_in: bool) -> dict:
    """The on/off switch. Reminders only - the weekly numbers email is not marketing and stays."""
    shop.nudge_opt_in = bool(opt_in)
    session.flush()
    return {"nudge_opt_in": shop.nudge_opt_in,
            "message": ("Reminders are on. We may contact you about setup, a waiting request, or inactive prices, "
                        "at most once a day.") if shop.nudge_opt_in
                       else "Reminders are off. Your weekly numbers still arrive."}


ONBOARDING_LAST_STEP = 5


def save_numbers(session: Session, shop: Shop, avg_set=None, wanted_sets_week=None) -> dict:
    """Beat 1: the shop's own two numbers, asked before we tell it anything.

    Both are optional and skipping costs the shop nothing - the arithmetic in beat 4 simply does not
    appear. Nothing here is a projection we make; it is the shop's own figure, stored so the next
    screen can hand it back.
    """
    if avg_set not in (None, ""):
        cents = _cents(avg_set)
        if cents <= 0:
            raise IntakeError("That price does not look like a number.", 422)
        shop.avg_set_cents = cents
    if wanted_sets_week not in (None, ""):
        try:
            wanted = int(wanted_sets_week)
        except (TypeError, ValueError):
            raise IntakeError("Sets in a normal week must be a whole number.", 422)
        if wanted < 0 or wanted > 200:
            raise IntakeError("Sets in a normal week must be between 0 and 200.", 422)
        shop.wanted_sets_week = wanted
    if shop.onboarding_step < 2:
        shop.onboarding_step = 2
    session.flush()
    return {"avg_set_cents": shop.avg_set_cents, "wanted_sets_week": shop.wanted_sets_week,
            "onboarding_step": shop.onboarding_step}


def set_step(session: Session, shop: Shop, step) -> dict:
    """Resume where they stopped. Monotonic: reopening the link never sends a shop backwards."""
    try:
        wanted = int(step)
    except (TypeError, ValueError):
        raise IntakeError("Step must be a whole number.", 422)
    if wanted < 0 or wanted > ONBOARDING_LAST_STEP:
        raise IntakeError("Step must be between 0 and 5.", 422)
    if wanted > shop.onboarding_step:
        shop.onboarding_step = wanted
        session.flush()
    return {"onboarding_step": shop.onboarding_step}


# What the shop was asked on the phone, and the only things worth asking it to check. Each one changes
# something real: an address and a capacity make a listing visible, the phone is what a driver taps, and
# the email is the only way the product reaches the shop at all. Everything else (fees, slots, status) is
# our business, not theirs, and is deliberately not on this list.
PROFILE_FIELDS = ("email", "phone", "address", "contact_name", "capacity", "sells_used_tires")


def _profile(shop: Shop) -> dict:
    return {
        "email": shop.email or "",
        "phone": shop.phone or "",
        "address": shop.address or "",
        "contact_name": shop.counter_contact_name or "",
        "capacity": shop.install_capacity_per_day,
        "sells_used_tires": bool(shop.sells_used_tires),
        # The shop can start without these; it cannot be visible without them. Said as facts so the page
        # never has to guess which missing line matters.
        "has_email": bool(shop.email),
        "has_phone": bool(shop.phone),
        "has_address": bool(shop.address),
        "has_capacity": bool(shop.install_capacity_per_day and shop.install_capacity_per_day > 0),
    }


def save_profile(session: Session, shop: Shop, body: dict) -> dict:
    """The four lines a shop checks on the way in, plus who to ask for.

    Nothing here is new information to the shop - the desk captured it on the call, that is what the call
    was for. So this is a check, not a form: everything arrives pre-filled and the shop only types where
    we got it wrong. That is the difference between a shop that finishes onboarding on its phone between
    customers and one that means to do it later.

    The email is the one line worth asking outright, because the address the desk wrote down is often the
    one on the website (`info@`) rather than the one a person reads. It is the only channel the product has
    to reach the shop, so it gets a question rather than an assumption.
    """
    if "email" in body:
        email = str(body.get("email") or "").strip()
        if email and ("@" not in email or "." not in email.split("@")[-1]):
            raise IntakeError("That email address does not look right. Check it and try again.", 422)
        shop.email = email or None
    if "phone" in body:
        phone = str(body.get("phone") or "").strip()
        digits = "".join(c for c in phone if c.isdigit())
        if phone and len(digits) < 10:
            raise IntakeError("That phone number looks short. Check it and try again.", 422)
        shop.phone = phone or None
    if "address" in body:
        address = str(body.get("address") or "").strip()
        shop.address = address or None
    if "contact_name" in body:
        name = str(body.get("contact_name") or "").strip()
        if len(name) > 120:
            raise IntakeError("That name is too long.", 422)
        shop.counter_contact_name = name or None
    if "capacity" in body:
        raw = body.get("capacity")
        if raw in (None, ""):
            shop.install_capacity_per_day = None
        else:
            try:
                capacity = int(raw)
            except (TypeError, ValueError):
                raise IntakeError("Installs a day must be a whole number.", 422)
            if capacity < 0 or capacity > 50:
                raise IntakeError("Installs a day must be between 0 and 50.", 422)
            shop.install_capacity_per_day = capacity
    if "sells_used_tires" in body:
        shop.sells_used_tires = bool(body.get("sells_used_tires"))
    if shop.onboarding_step < 1:
        shop.onboarding_step = 1
    session.flush()
    # Filling in the last missing detail is often the only thing standing between a published price and a
    # driver seeing it. Making the shop wait for us to notice would be the same silent failure the capacity
    # gate used to be, so the fix takes effect here, through the same gate every other path uses.
    offer_rules.maybe_activate(session, shop)
    session.flush()
    return {"profile": _profile(shop), "onboarding_step": shop.onboarding_step,
            "visibility": {"showing": offer_rules.shop_visibility_reason(shop) is None,
                           "reason": offer_rules.shop_visibility_reason(shop)}}


def _arithmetic(shop: Shop) -> Optional[dict]:
    """The shop's own numbers, multiplied — never a projection about what we will send."""
    if not shop.avg_set_cents or shop.wanted_sets_week is None:
        return None
    monthly = shop.wanted_sets_week * 4
    return {
        "avg_set_cents": shop.avg_set_cents,
        "sets_per_week": shop.wanted_sets_week,
        "sets_per_month": monthly,
        "monthly_work_cents": shop.avg_set_cents * monthly,
        "fee_per_set_cents": shop.referral_fee_set_cents,
        "fee_if_all_came_cents": shop.referral_fee_set_cents * monthly,
        # Said in words by the page, from these numbers, so the sentence and the arithmetic cannot drift.
        "note": "Only charged when a driver actually turns up and gets tires put on.",
    }


def start_view(session: Session, shop: Shop) -> dict:
    """Everything the four beats need, in one read, so the phone makes one request per beat at most.

    The desk card is `offers.serialize_public_offer` of the shop's own offer - the same serializer the
    driver's deck uses - so a preview cannot drift from the real card the first time a shop compares
    them. `is_preview` is set so no screen mistakes it for a live driver response.
    """
    city = session.get(City, shop.city_id)
    rows = shop_offers(session, shop)
    shown = next((o for o in rows if o.status == "active"), None) or (rows[0] if rows else None)
    preview = None
    if shown is not None and shown.tire_sizes:
        preview = offer_rules.serialize_public_offer(shown, shown.tire_sizes[0])
        preview["photos"] = photo_rules.photo_strip(session, shown.id, shop_token=shop.intake_token,
                                                    public_safe=True)
        preview["is_preview"] = True
    return {
        "shop": {
            "name": shop.name,
            "city": city.name if city else None,
            "city_public": bool(city and city.public_listing_enabled),
            "status": shop.status,
            "nudge_opt_in": bool(shop.nudge_opt_in),
            "went_live_at": shop.went_live_at.isoformat() if shop.went_live_at else None,
        },
        "onboarding_step": shop.onboarding_step,
        "last_step": ONBOARDING_LAST_STEP,
        "numbers": {"avg_set_cents": shop.avg_set_cents,
                    "wanted_sets_week": shop.wanted_sets_week},
        # The check the shop does before anything else: what we wrote down on the call.
        "profile": _profile(shop),
        "arithmetic": _arithmetic(shop),
        "preview": preview,
        "capacity": slot_capacity(session, shop),
        "visibility": {
            "showing": offer_rules.shop_visibility_reason(shop, city=city) is None,
            "reason": offer_rules.shop_visibility_reason(shop, city=city),
        },
        "driver_link": driver_url(shop, city),
        "terms": _terms(shop, session),
        "local_demand": local_demand_for_city(session, city),
        "can_add": EDITABLE_FIELDS,
    }


def shop_view(session: Session, shop: Shop) -> dict:
    """Everything the shop's page needs in one response, so the phone makes one request, not five."""
    import quotes as quote_rules

    now = datetime.now(timezone.utc)
    city = session.get(City, shop.city_id)
    city_name = city.name if city else ""
    tz_name = (city.timezone if city and city.timezone else "America/Toronto")
    rows = [
        serialize_offer(o, session=session, shop_token=shop.intake_token, shop=shop, city_name=city_name)
        for o in shop_offers(session, shop)
    ]
    live = [r for r in rows if r["state"] in ("live", "expiring")]
    needing = [r for r in rows if r["needs_confirmation"]]
    vis_reason = offer_rules.shop_visibility_reason(shop, city=city)
    return {
        "shop": {
            "name": shop.name,
            "city": city.name if city else None,
            "city_slug": city.slug if city else None,
            "city_public": bool(city and city.public_listing_enabled),
            "status": shop.status,
            "address": shop.address,
            "phone": shop.phone,
            "install_capacity_per_day": shop.install_capacity_per_day,
            "sells_used_tires": shop.sells_used_tires,
            "nudge_opt_in": bool(shop.nudge_opt_in),
            "went_live_at": shop.went_live_at.isoformat() if shop.went_live_at else None,
            # 5 means the first ten minutes are done. Below that the page carries one link to them,
            # unless the shop is already active with address, capacity, and offers (`needs_setup=False`).
            "onboarding_step": shop.onboarding_step,
            "needs_setup": needs_setup(shop, len(rows)),
        },
        # The details, on the page they are about. Until this existed a shop could read why nothing was
        # showing and still have to leave the page, walk back through the four-beat wizard, and find the
        # one blank line that was holding every price back. The same dict the wizard reads, from the same
        # helper, so the two screens cannot disagree about what we hold.
        "profile": _profile(shop),
        # The one fact the page was missing: a shop could read "4 live" while every driver saw
        # nothing, because its own freshness and the public gates are different questions. Same
        # sentence the operator screen uses, from offers.shop_visibility_reason - never a second wording.
        "visibility": {
            "showing": vis_reason is None,
            "reason": vis_reason,
            "went_live_at": shop.went_live_at.isoformat() if shop.went_live_at else None,
        },
        "summary": {
            "total": len(rows),
            "live": len(live),
            "needs_confirmation": len(needing),
            "drafts": len([r for r in rows if r["state"] == "draft"]),
            "paused": len([r for r in rows if r["state"] in ("paused", "expired")]),
            "checked_at": now.isoformat(),
            "window_days": offer_rules.FRESHNESS_WINDOW_DAYS,
        },
        "offers": rows,
        "capacity": slot_capacity(session, shop),
        "bay_today": quote_rules.capacity_for_appointment(session, shop, now, tz_name),
        # What the listing did for the shop recently. Two numbers, not a dashboard: this is the reason
        # to keep answering, and the shop should not have to wait for an email to see it.
        "week": receipt.week_numbers(session, shop),
        "upcoming_visits": upcoming_visits_for_shop(session, shop, now=now),
        "pending_requests": pending_requests_for_shop(session, shop),
        "retractable_requests": retractable_requests_for_shop(session, shop),
        "driver_link": driver_url(shop, city),
        "terms": _terms(shop, session),
        "local_demand": local_demand_for_city(session, city),
        "can_add": EDITABLE_FIELDS,
    }


# --------------------------------------------------------------------------- writing

def _cents(value) -> int:
    """$260.00, 260, "260.00", "$1,240" -> integer cents. Anything else is zero and gets rejected."""
    if value in (None, ""):
        return 0
    text = str(value).replace("$", "").replace(",", "").strip()
    try:
        from decimal import Decimal, InvalidOperation
        amount = Decimal(text)
    except (InvalidOperation, ValueError):
        return 0
    if amount <= 0:
        return 0
    return int((amount * 100).to_integral_value())


def _clean(value, limit: int = 200) -> str:
    return ("" if value is None else str(value)).strip()[:limit]


def values_from_body(body: dict, existing: Optional[ShopOffer] = None) -> dict:
    """One body shape for add, edit and confirm. Missing fields keep what the offer already had."""
    body = body if isinstance(body, dict) else {}
    v = {}
    v["package_type"] = _clean(body.get("package_type"), 20).lower() or (
        existing.package_type if existing else "")
    raw_size = _clean(body.get("tire_size"), 40)
    v["tire_size"] = offer_rules.normalize_size(raw_size) if raw_size else (
        (existing.tire_sizes[0] if existing and existing.tire_sizes else ""))
    new_brand = _clean(body.get("brand"), 80)
    brand_changed = bool(new_brand and existing is not None and new_brand.lower() != (existing.brand or "").lower())
    v["brand"] = new_brand or (existing.brand if existing else "")
    explicit_tier = _clean(body.get("brand_tier"), 40).lower().replace("-", "_")
    v["brand_tier"] = (
        explicit_tier
        or (offer_rules.infer_brand_tier(v["brand"]) if brand_changed else "")
        or (existing.brand_tier if existing else "")
        or offer_rules.infer_brand_tier(v["brand"])
    )
    v["tire_type"] = _clean(body.get("tire_type"), 20).lower() or (existing.tire_type if existing else "unknown")
    v["condition"] = _clean(body.get("condition"), 10).lower() or (existing.condition if existing else "new")
    if "availability_note" in body:
        v["availability_note"] = _clean(body.get("availability_note"), 200) or None
    else:
        v["availability_note"] = existing.availability_note if existing else None
    if body.get("price_all_in") not in (None, ""):
        v["price_all_in_cents"] = _cents(body.get("price_all_in"))
    else:
        v["price_all_in_cents"] = existing.price_all_in_cents if existing else 0
    # A price agreed on the shop's own link is all-in by definition: tires, mounting, balancing,
    # disposal and taxes. The shop cannot opt out of that here, and it is the only version of the price
    # a driver should ever be shown.
    for field in offer_rules.INCLUDE_FIELDS:
        v[field] = True
    v["valid_from_date"] = offer_rules.week_start()
    v["valid_until_date"] = offer_rules.week_end().date()
    return v


def _validate(session: Session, shop: Shop, values: dict) -> None:
    reasons = offer_rules.evaluate_offer(shop, values, for_public=False)
    # evaluate_offer is the same gate the CSV import and the publish button use, so a shop simply
    # cannot save something the operator would have had to fix later.
    if reasons:
        raise IntakeError("; ".join(reasons))


def _apply(offer: ShopOffer, values: dict) -> None:
    offer.package_type = values["package_type"]
    offer.tire_count = offer_rules.PACKAGE_TIRE_COUNT[values["package_type"]]
    offer.brand = values["brand"]
    offer.brand_tier = values["brand_tier"]
    offer.tire_type = values["tire_type"] if values["tire_type"] in (
        "winter", "all_season", "summer", "performance") else "unknown"
    offer.condition = values["condition"]
    offer.tire_sizes = [values["tire_size"]]
    offer.price_all_in_cents = values["price_all_in_cents"]
    offer.availability_note = values["availability_note"]
    offer.valid_from = offer_rules.start_of_day(values["valid_from_date"])
    offer.valid_until = offer_rules.end_of_day(values["valid_until_date"])


def confirm_offer(session: Session, shop: Shop, offer_id, body: Optional[dict] = None) -> dict:
    """'Still this price.' Re-confirming an active offer is the weekly heartbeat."""
    offer = _own_offer(session, shop, offer_id)
    if offer.status == "draft":
        raise IntakeError("This price has not been published yet. We'll confirm it with you first.", 409)
    body = body if isinstance(body, dict) else {}
    price = body.get("price_all_in")
    if price not in (None, ""):
        new_cents = _cents(price)
        if new_cents <= 0:
            raise IntakeError("That price does not look like a number.", 422)
        if new_cents != offer.price_all_in_cents:
            # A price change on a live offer is the shop standing behind a new number, not a new
            # listing. Inside the self-publish band it reaches drivers immediately - without that, the
            # link in every reminder email ends in an operator queue and the loop is theatre. Outside
            # the band it holds for review, because a decimal point in the wrong place is exactly the
            # change a person should see before a driver does. A paused offer never republishes here.
            previous = offer.price_all_in_cents or 0
            was_active = offer.status == "active"
            values = values_from_body(body, offer)
            _validate(session, shop, values)
            if values["package_type"] != offer.package_type:
                _check_capacity(session, shop, values["package_type"], ignore=offer)
            _apply(offer, values)
            inside_band = was_active and inside_publish_band(previous, new_cents)
            if inside_band:
                offer.status = "active"
                offer_rules.confirm(session, offer, via="intake")
                went_live = offer_rules.maybe_activate(session, shop)
                session.flush()
                return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
                        "went_live": went_live,
                        "message": ("Price updated and showing to drivers." if not offer_rules.why_not_public(session, offer)
                                    else "Price updated and saved. Check your listing status for what is needed before it shows.")}
            offer.status = "draft"
            offer.confirmed_at = None
            offer.confirmed_via = None
            session.flush()
            return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
                    "went_live": False,
                    "message": "Price updated. That is a big change from your last price, so we will "
                               "check it before it shows."}
    offer_rules.confirm(session, offer, via="intake")
    if offer.status != "active":
        # Re-confirming a paused or expired offer never silently republishes it.
        return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
                "went_live": False,
                "message": "Saved. This set is not live yet."}
    went_live = offer_rules.maybe_activate(session, shop)
    session.flush()
    return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
            "went_live": went_live,
            "message": "Confirmed for this week."}


def confirm_all(session: Session, shop: Shop) -> dict:
    """The weekly ritual in one tap: every active price that needs a tap, confirmed at once.

    Drafts are not confirmed (they are unpublished and need a person), paused prices are not
    resurrected, and prices already inside the week are counted as skipped rather than re-stamped -
    the count the shop reads should be the work the tap actually did.
    """
    confirmed = 0
    skipped = 0
    for offer in shop_offers(session, shop):
        if offer.status != "active" or offer_state(offer) not in ("unconfirmed", "expiring"):
            skipped += 1
            continue
        offer_rules.confirm(session, offer, via="intake")
        confirmed += 1
    went_live = offer_rules.maybe_activate(session, shop)
    session.flush()
    if confirmed == 0:
        message = "Nothing needed a tap this week."
    elif confirmed == 1:
        message = "1 price confirmed for this week."
    else:
        message = f"{confirmed} prices confirmed for this week."
    if went_live:
        city = session.get(City, shop.city_id)
        if city and city.public_listing_enabled:
            message += " Your eligible prices can now show to drivers."
        else:
            message += " Your prices are saved for when your city opens."
    return {"confirmed": confirmed, "skipped": skipped, "went_live": went_live,
            "message": message}


def pause_offer(session: Session, shop: Shop, offer_id, reason: Optional[str] = None) -> dict:
    """'We don't have this any more.' Immediate, and it stays down until the shop or the operator acts."""
    offer = _own_offer(session, shop, offer_id)
    offer.status = "inactive"
    offer.availability_note = _clean(reason, 200) or offer.availability_note
    session.flush()
    affected = session.scalar(select(func.count(Lead.id)).where(
        Lead.assigned_shop_id == shop.id, Lead.assigned_offer_id == offer.id,
        Lead.status.notin_(("completed", "lost")), Lead.shop_alert_sent_at.is_not(None),
    )) or 0
    message = "Taken off the site."
    if affected:
        message += (f" {affected} existing request(s) may still depend on this set. "
                    "Review your requests and visits; contact the desk urgently if a promise has changed.")
    return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
            "affected_requests": affected, "message": message}


def update_draft_offer(session: Session, shop: Shop, offer_id, body: dict) -> dict:
    """Edit a draft offer freely while waiting for desk publish (or reopen a paused offer into draft).

    Never self-publishes — the offer stays in `draft` so the desk's publish gate remains intact,
    while removing the dead-end friction where a shop couldn't fix a typo or price before publish.
    """
    offer = _own_offer(session, shop, offer_id)
    if offer.status == "active":
        raise IntakeError(
            "This offer is already live. Use 'Change price' to update the price or 'Sold — reload' to replace it.",
            409,
        )
    values = values_from_body(body, existing=offer)
    if values.get("condition") == "used" and not shop.sells_used_tires:
        shop.sells_used_tires = True
        session.flush()
    _validate(session, shop, values)
    needs_capacity_check = (offer.status != "draft") or (values["package_type"] != offer.package_type)
    if needs_capacity_check:
        _check_capacity(session, shop, values["package_type"], ignore=offer)
    _apply(offer, values)
    offer.status = "draft"
    offer.confirmed_at = None
    offer.confirmed_via = None
    offer.updated_at = datetime.now(timezone.utc)
    session.flush()
    return {
        "offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
        "capacity": slot_capacity(session, shop),
        "message": "Draft updated — still queued for quick desk check.",
    }


def delete_draft_offer(session: Session, shop: Shop, offer_id) -> dict:
    """Withdraw an unpublished draft offer immediately and free its rack slot."""
    offer = _own_offer(session, shop, offer_id)
    if offer.status != "draft":
        raise IntakeError(
            "Only unpublished drafts can be withdrawn. Use 'We don't have this' to pause a live offer.",
            409,
        )
    deleted_id = str(offer.id)
    session.delete(offer)
    session.flush()
    session.refresh(shop, ["offers"])
    return {
        "deleted": deleted_id,
        "capacity": slot_capacity(session, shop),
        "message": "Draft withdrawn and rack slot freed.",
    }


def _repeat_offer(session: Session, shop: Shop, offer: ShopOffer) -> dict:
    """The answer to a retried save: the price already on file, not a second copy of it.

    `already_saved` lets the composer tell "we have it" from "we created it" without treating the
    retry as a failure. Photos still upload against the returned offer id, so the rest of the
    submission continues exactly as if this had been the first response.
    """
    return {
        "offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
        "went_live": offer.status == "active",
        "matching_drivers": matching_demand_count(session, shop, offer.tire_sizes[0]),
        "already_saved": True,
        "message": "That price is already saved. Nothing was submitted twice.",
    }


def add_offer(session: Session, shop: Shop, body: dict) -> dict:
    """A shop's first price goes live; every later one still waits for the operator.

    The distinction is the one the onboarding plan makes: opening a listing is the shop standing behind
    its first number, and a shop that enters it on the phone has to see it appear or the promise of
    "live in a minute" is false. A second price is an addition to a live listing, where a person
    checking it costs the shop nothing and catches the decimal point. Both paths run the same
    `_validate`, so nothing can be saved that the operator would have had to fix.
    """
    submission_key = _clean(body.get("submission_key"), 64) or None
    if submission_key:
        # The composer owns one key per submission. A retry after a lost response must land on the
        # price it already created, not create a second one the shop then has to sort out.
        repeated = session.scalar(select(ShopOffer).where(
            ShopOffer.shop_id == shop.id, ShopOffer.submission_key == submission_key))
        if repeated is not None:
            return _repeat_offer(session, shop, repeated)
    raw_condition = _clean(body.get("condition"), 10).lower()
    if raw_condition not in ("new", "used"):
        # New or used changes what the price means to a driver, so it is a question, never a default.
        raise IntakeError("Say whether these tires are new or used before saving the price.", 422)
    values = values_from_body(body)
    # A shop explicitly marking an offer as used on its own private link is telling us it stocks
    # used tires; enable the flag instead of rejecting the form behind a separate profile checkbox.
    if values.get("condition") == "used" and not shop.sells_used_tires:
        shop.sells_used_tires = True
        session.flush()
    _validate(session, shop, values)
    # This locks the shop row and retires expired prices before counting, so a slot that has lapsed
    # frees room here and two simultaneous submissions cannot both take the last one.
    _check_capacity(session, shop, values["package_type"])
    now = datetime.now(timezone.utc)
    opening = not any(_holds_slot(o, now) for o in shop_offers(session, shop))
    if opening and offer_rules.duplicate_active_offer(session, shop.id, values):
        raise IntakeError(
            "You already have an active offer for this size, package, tier and condition.", 409)
    offer = ShopOffer(
        shop_id=shop.id, package_type=values["package_type"],
        tire_count=offer_rules.PACKAGE_TIRE_COUNT[values["package_type"]],
        brand=values["brand"], brand_tier=values["brand_tier"], tire_type=values["tire_type"],
        condition=values["condition"], tire_sizes=[values["tire_size"]],
        price_all_in_cents=values["price_all_in_cents"], availability_note=values["availability_note"],
        submission_key=submission_key,
        status="active" if opening else "draft",
        valid_from=offer_rules.start_of_day(values["valid_from_date"]),
        valid_until=offer_rules.end_of_day(values["valid_until_date"]),
        **{f: True for f in offer_rules.INCLUDE_FIELDS},
    )
    session.add(offer)
    try:
        with session.begin_nested():
            session.flush()
    except IntegrityError as exc:
        if submission_key:
            # Two identical submissions raced; the loser returns the winner's price.
            repeated = session.scalar(select(ShopOffer).where(
                ShopOffer.shop_id == shop.id, ShopOffer.submission_key == submission_key))
            if repeated is not None:
                return _repeat_offer(session, shop, repeated)
        raise IntakeError(
            "You already have an active offer for this size, package, tier and condition.", 409) from exc
    matching = matching_demand_count(session, shop, values["tire_size"])
    if not opening:
        return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
                "went_live": False,
                "matching_drivers": matching,
                "message": "Added. You can keep editing or adding photos while we do a quick check."}
    offer_rules.confirm(session, offer, via="intake")
    went_live = offer_rules.maybe_activate(session, shop)
    if shop.onboarding_step < 3:
        shop.onboarding_step = 3
    session.flush()
    city = session.get(City, shop.city_id)
    city_public = bool(city and city.public_listing_enabled)
    if went_live and city_public and not offer_rules.why_not_public(session, offer):
        opening_msg = "That is your first price, and it is showing to drivers now."
    elif went_live and not city_public:
        opening_msg = (
            f"That is your first price, and it is saved. We will put it live as soon as "
            f"{city.name if city else 'your city'} opens to drivers."
        )
    else:
        opening_msg = "That is your first price, and it is saved."
    return {"offer": serialize_offer(offer, session=session, shop_token=shop.intake_token, shop=shop),
            "went_live": went_live,
            "matching_drivers": matching,
            "message": opening_msg}


def answer_shop_request(session: Session, shop: Shop, request_id, body: dict) -> dict:
    """Answer an open driver inquiry assigned to this shop via `/shop/{token}`."""
    import uuid as _uuid
    try:
        lid = _uuid.UUID(str(request_id))
    except (ValueError, AttributeError, TypeError):
        raise IntakeError("That request reference is not valid.", 404)
    lead = session.get(Lead, lid, with_for_update=True)
    if lead is None or lead.assigned_shop_id != shop.id or lead.shop_alert_sent_at is None:
        # Cross-shop isolation: never confirm whether another shop holds a request.
        raise IntakeError("That request is not on your list.", 404)
    body = body if isinstance(body, dict) else {}
    outcome = str(body.get("outcome") or "").strip().lower()
    if outcome not in shop_reply.CHOICES:
        raise IntakeError("Answer must be one of: " + ", ".join(shop_reply.CHOICES) + ".", 422)
    try:
        return shop_reply.record(
            session,
            lead,
            outcome,
            note=body.get("note"),
            price_all_in_cents=body.get("price_all_in_cents"),
            window=body.get("window"),
            reason_code=body.get("reason_code"),
            retract_confirmed=body.get("retract_confirmed") is True,
        )
    except shop_reply.ShopReplyError as exc:
        raise IntakeError(exc.message, exc.status_code) from exc


def list_offer_photos(session: Session, shop: Shop, offer_id) -> dict:
    """List photos attached to one of this shop's own offers."""
    offer = _own_offer(session, shop, offer_id)
    return {
        "photos": photo_rules.serialize_many(
            photo_rules.photos_of(session, offer.id),
            shop_token=shop.intake_token,
        ),
        "coverage": photo_rules.coverage(session, offer),
    }


def get_offer_photo(session: Session, shop: Shop, offer_id, photo_id: UUID):
    """Fetch one OfferPhoto belonging to this shop's own offer, regardless of publish/freshness state."""
    from models import OfferPhoto
    offer = _own_offer(session, shop, offer_id)
    photo = session.get(OfferPhoto, photo_id)
    if photo is None or photo.offer_id != offer.id:
        raise IntakeError("That picture is not on this offer.", 404)
    return photo


def add_offer_photo(session: Session, shop: Shop, offer_id, raw: bytes,
                    caption: Optional[str] = None) -> dict:
    """Attach one phone photo directly from the shop's private link. Strips EXIF/GPS via photos.add."""
    offer = _own_offer(session, shop, offer_id)
    return photo_rules.add(session, offer, raw, caption, shop_token=shop.intake_token)


def remove_offer_photo(session: Session, shop: Shop, offer_id, photo_id: UUID) -> dict:
    """Delete one photo from one of this shop's own offers."""
    offer = _own_offer(session, shop, offer_id)
    return photo_rules.remove(session, offer, photo_id)


def _own_offer(session: Session, shop: Shop, offer_id) -> ShopOffer:
    import uuid as _uuid
    try:
        oid = _uuid.UUID(str(offer_id))
    except (ValueError, AttributeError, TypeError):
        raise IntakeError("That offer reference is not valid.", 404)
    offer = session.get(ShopOffer, oid)
    if offer is None or offer.shop_id != shop.id:
        # Same answer for "does not exist" and "not yours": never confirm someone else's shop.
        raise IntakeError("That offer is not on your list.", 404)
    return offer


# --------------------------------------------------------------------------- operator side

def freshness_report(session: Session, city_slug: Optional[str] = None) -> dict:
    """How much of what drivers can see was confirmed this week, by city.

    This is the number that keeps the promise honest at 300 shops: one dial per city, not a manual
    audit of every offer. It also gives the operator the exact call list - the shops holding the most
    unconfirmed offers.
    """
    now = datetime.now(timezone.utc)
    q = (
        select(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .options(joinedload(ShopOffer.shop).joinedload(Shop.city))
        .where(ShopOffer.status == "active")
    )
    if city_slug:
        q = q.join(City, City.id == Shop.city_id).where(City.slug == city_slug.lower())
    rows = list(session.scalars(q).all())

    by_city: dict[str, dict] = {}
    by_shop: dict[str, dict] = {}
    for offer in rows:
        city_name = offer.shop.city.name if offer.shop and offer.shop.city else "unknown"
        bucket = by_city.setdefault(city_name, {"city": city_name, "active": 0, "fresh": 0, "stale": 0})
        bucket["active"] += 1
        fresh = offer_rules.is_fresh(offer, now)
        bucket["fresh" if fresh else "stale"] += 1
        if not fresh:
            shop_bucket = by_shop.setdefault(str(offer.shop_id), {
                "shop_id": str(offer.shop_id), "shop_name": offer.shop.name,
                "city": city_name, "has_link": bool(offer.shop.intake_token),
                "email": offer.shop.email, "stale_offers": 0,
            })
            shop_bucket["stale_offers"] += 1

    for bucket in by_city.values():
        bucket["fresh_pct"] = round(100 * bucket["fresh"] / bucket["active"]) if bucket["active"] else 0
    return {
        "checked_at": now.isoformat(),
        "window_days": offer_rules.FRESHNESS_WINDOW_DAYS,
        "cities": sorted(by_city.values(), key=lambda b: (-b["stale"], b["city"])),
        "shops_to_nudge": sorted(by_shop.values(), key=lambda b: -b["stale_offers"]),
    }
