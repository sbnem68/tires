"""Checkpoint 7: driver lead capture.

One rule shapes this module: a lead is money and trust, so it is written once, validated honestly,
and never duplicated. Capture must succeed even when an email fails; the failure is recorded on the
lead instead.

Deliberately absent (Checkpoint 8 onward): routing, shop alerts, quotes, bookings, installs.
"""
from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import attribution as attribution_rules
import emails
import notifications
import offers as offer_rules
from models import BUDGETS, CONTACT_METHODS, City, Lead, LeadEvent, LeadNotificationJob, PRIORITIES, Shop, ShopOffer, URGENCIES

logger = logging.getLogger("tires4today.leads")

NEED_LABELS = {
    "buy_2": "Buy 2 tires",
    "buy_4": "Buy 4 tires",
    "changeover": "Winter tire changeover",
    "repair": "Tire repair or inspection",
    "not_sure": "Not sure — help me choose",
}

# The wizard speaks buy_2 / buy_4; the matcher and the database speak buy_2_tires / buy_4_tires.
NEED_ALIASES = {
    "buy_2": "buy_2", "buy_4": "buy_4",
    "buy_2_tires": "buy_2", "buy_4_tires": "buy_4",
    "changeover": "changeover", "winter_changeover": "changeover",
    "repair": "repair", "repair_inspection": "repair",
    "unsure": "not_sure", "not_sure": "not_sure",
}

IDEMPOTENCY_RE = re.compile(r"^[A-Za-z0-9._:-]{8,64}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
MAX_TEXT = 1000


class LeadValidationError(ValueError):
    """A field the driver can fix. Carries every problem, not just the first."""

    def __init__(self, problems: list[dict]):
        self.problems = problems
        super().__init__("; ".join(f"{p['field']}: {p['message']}" for p in problems))


def _clean(value, limit: int = MAX_TEXT) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return value.strip()[:limit]


def normalize_phone(raw: str) -> Optional[str]:
    """E.164 for a Canadian or US number, or None.

    Accepts (613) 555-0142, 613-555-0142, 6135550142, +1 613 555 0142 and 1-613-555-0142.
    Rejects anything that is not 10 digits after the country code, and rejects area codes and
    exchanges that cannot exist (they never start with 0 or 1).
    """
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return None
    area, exchange = digits[:3], digits[3:6]
    if area[0] in "01" or exchange[0] in "01":
        return None
    return f"+1{digits}"


def format_phone(value: str) -> str:
    """"+16135550142" -> "(613) 555-0142" for display."""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return value or ""
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"


def normalize_need(value) -> Optional[str]:
    need = NEED_ALIASES.get(_clean(value, 30).lower())
    return need


def _parse_int(value, low: int, high: int) -> Optional[int]:
    if value in (None, ""):
        return None
    try:
        parsed = int(str(value).strip())
    except (TypeError, ValueError):
        return None
    return parsed if low <= parsed <= high else None


def validate(payload: dict, session: Session) -> dict:
    """Turn a request body into database-ready values, or raise LeadValidationError."""
    problems: list[dict] = []

    def bad(field: str, message: str) -> None:
        problems.append({"field": field, "message": message})

    body = payload if isinstance(payload, dict) else {}
    contact = body.get("contact") if isinstance(body.get("contact"), dict) else {}
    vehicle = body.get("vehicle") if isinstance(body.get("vehicle"), dict) else {}
    preferences = body.get("preferences") if isinstance(body.get("preferences"), dict) else {}
    attribution = attribution_rules.clean(body.get("attribution"))
    location = body.get("location") if isinstance(body.get("location"), dict) else {}

    key = _clean(body.get("idempotency_key"), 64)
    if not IDEMPOTENCY_RE.match(key):
        bad("idempotency_key", "A submission key is required so a refresh cannot send the request twice.")

    city_slug = _clean(body.get("city"), 120).lower()
    city = session.scalar(select(City).where(City.slug == city_slug)) if city_slug else None
    if not city_slug:
        bad("city", "Choose your city.")
    elif city is None or not city.public_listing_enabled:
        bad("city", "We do not take requests in that city yet.")

    need = normalize_need(body.get("need"))
    if not need:
        bad("need", "Tell us what you need so we can match the right option.")

    # Name and phone are optional one at a time. What a lead cannot be is unreachable, so the only
    # hard requirement on this step is one working channel - and email counts on its own.
    first_name = _clean(contact.get("first_name"), 80)
    if first_name and first_name.isdigit():
        bad("contact.first_name", "Enter a name, not a number.")

    phone_raw = _clean(contact.get("phone"), 40)
    phone = normalize_phone(phone_raw) if phone_raw else None
    if phone_raw and phone is None:
        bad("contact.phone", "That mobile number does not look complete. Check it, or use email only.")

    email = _clean(contact.get("email"), 200) or None
    if email and not EMAIL_RE.match(email):
        bad("contact.email", "That email address does not look right.")

    if not phone and email is None:
        bad("contact.email", "Leave an email address (or a mobile number) so we can send your options.")

    # The channel is inferred from what they gave, and only has to agree with it when they choose.
    method = _clean(contact.get("preferred_contact_method"), 10).lower()
    if not method:
        method = "email" if email else "text"
    elif method not in CONTACT_METHODS:
        bad("contact.preferred_contact_method", "Choose email, text or call.")
    elif method == "email" and not email:
        bad("contact.email", "Add an email address, or choose text or call instead.")
    elif method in ("text", "call") and not phone:
        bad("contact.phone", "Add a mobile number to be texted or called, or choose email instead.")

    if contact.get("consent") is not True:
        bad("contact.consent", "We need your agreement before we can contact you.")

    # Separate optional CASL express opt-in (NEVER required and NEVER inferred from transactional consent).
    marketing_opt_in = bool(contact.get("marketing_opt_in") is True and email is not None)

    notes = _clean(contact.get("notes"), MAX_TEXT) or None

    tire_size_raw = _clean(vehicle.get("tire_size"), 40)
    tire_size = offer_rules.normalize_size(tire_size_raw) if tire_size_raw else None
    if tire_size_raw and not tire_size:
        bad("vehicle.tire_size", "That tire size does not look right. Example: 205/55R16.")

    year = _parse_int(vehicle.get("year"), 1900, 2100)
    if vehicle.get("year") not in (None, "") and year is None:
        bad("vehicle.year", "Enter a four-digit model year.")

    priority = _clean(preferences.get("priority"), 30) or None
    if priority and priority not in PRIORITIES:
        bad("preferences.priority", "Choose one of the listed priorities.")
    budget = _clean(preferences.get("budget"), 20) or None
    if budget and budget not in BUDGETS:
        bad("preferences.budget", "Choose one of the listed budgets.")
    urgency = _clean(preferences.get("urgency"), 20) or None
    if urgency and urgency not in URGENCIES:
        bad("preferences.urgency", "Choose one of the listed timings.")

    selected_offer = None
    offer_id = _clean(body.get("selected_offer_id"), 40)
    if offer_id:
        try:
            offer_uuid = uuid.UUID(offer_id)
        except ValueError:
            bad("selected_offer_id", "That offer reference is not valid.")
            offer_uuid = None
        if offer_uuid:
            selected_offer = session.get(ShopOffer, offer_uuid)
            if selected_offer is None:
                bad("selected_offer_id", "That offer is no longer available.")
            elif city and selected_offer.shop.city_id != city.id:
                bad("selected_offer_id", "That offer is not installed in the city you chose.")

    if problems:
        raise LeadValidationError(problems)

    postal = _clean(location.get("postal_code"), 12).upper() or None
    radius_raw = _clean(location.get("radius"), 10).lower()
    radius = int(radius_raw) if radius_raw.isdigit() and int(radius_raw) in (10, 25, 50) else None

    landing_city = None
    attr_city = _clean(attribution.get("city"), 120).lower()
    if attr_city and attr_city != city.slug:
        candidate = session.scalar(select(City).where(City.slug == attr_city))
        landing_city = candidate.id if candidate else None

    snapshot = None
    if selected_offer is not None:
        # Internal operator snapshot keeps the real shop identity for /admin/leads & operator alerts.
        snapshot = offer_rules.serialize_public_offer(selected_offer, tire_size or "", blind=False, sanitize_public=False)

    return {
        "idempotency_key": key,
        "city": city,
        "landing_city_id": landing_city,
        "need": need,
        "first_name": first_name or None,
        "phone": phone,
        "email": email,
        "preferred_contact_method": method,
        "consent": True,
        "consent_text": notifications.CONSENT_TEXT,
        "marketing_opt_in": marketing_opt_in,
        "marketing_opt_in_text": notifications.MARKETING_CONSENT_TEXT if marketing_opt_in else None,
        "marketing_opt_in_source": "tire_match_step_6" if marketing_opt_in else None,
        "notes": notes,
        "vehicle": {
            "year": year,
            "make": _clean(vehicle.get("make"), 80) or None,
            "model": _clean(vehicle.get("model"), 80) or None,
            "trim": _clean(vehicle.get("trim"), 120) or None,
            "tire_size": tire_size,
            "tire_size_raw": tire_size_raw.upper() or None,
            "tire_type": _clean(vehicle.get("tire_type"), 20).lower() or None,
            "condition": _clean(vehicle.get("condition"), 20).lower() or None,
        },
        "preferences": {"priority": priority, "budget": budget, "urgency": urgency},
        "location": {"postal_code": postal, "radius": radius},
        "selected_offer": selected_offer,
        "selected_offer_snapshot": snapshot,
        "attribution": {k: _clean(attribution.get(k), 500) or None for k in (
            "source", "campaign", "shop", "package", "price",
            "utm_source", "utm_medium", "utm_campaign", "referrer_url", "landing_url",
        )},
    }


def _tire_type_for_db(value: Optional[str]) -> Optional[str]:
    allowed = ("winter", "all_season", "summer", "performance", "unknown")
    return value if value in allowed else None


def _condition_for_db(value: Optional[str]) -> Optional[str]:
    """Keep only the states the column is allowed to hold.

    `current_tire_condition` describes the tires already on the car — new, good, worn, damaged or
    unknown. "used" does not describe that; it arrives from the include-used-tires filter, which is
    a buying preference with no column of its own. Passing it through failed the
    `ck_leads_tire_condition` check constraint and turned a legitimate submission into a 500, so it
    is dropped here; the preference itself is kept in `wants_used_tires`, where it means what it says.
    """
    allowed = ("new", "good", "worn", "damaged", "unknown")
    return value if value in allowed else None


def existing_lead(session: Session, key: str) -> Optional[Lead]:
    return session.scalar(select(Lead).where(Lead.idempotency_key == key))


def create_lead(session: Session, payload: dict, now: Optional[datetime] = None) -> tuple[Lead, bool]:
    """Create the lead, or return the one this submission key already produced.

    Returns (lead, created). Validation problems raise LeadValidationError.
    """
    now = now or datetime.now(timezone.utc)
    v = validate(payload, session)

    existing = existing_lead(session, v["idempotency_key"])
    if existing is not None:
        return existing, False

    attribution = v["attribution"]
    vehicle = v["vehicle"]
    preferences = v["preferences"]
    snapshot = v["selected_offer_snapshot"]
    offer = v["selected_offer"]

    # Drivers who arrive via a shop's own customer link (`source=shop_link` + `shop=<slug>`) belong
    # to that shop and are never billed as a Tires4Today referral when installed at that shop.
    linked_shop = None
    if (attribution.get("source") or "").strip().lower() == "shop_link" and attribution.get("shop"):
        linked_shop = session.scalar(
            select(Shop).where(Shop.slug == attribution["shop"].strip().lower())
        )
    lead_origin = "shop_organic" if linked_shop is not None else "tires4today"

    lead = Lead(
        idempotency_key=v["idempotency_key"],
        status="new",
        lead_origin=lead_origin,
        shop_link_shop_id=linked_shop.id if linked_shop is not None else None,
        is_demo=bool((offer and offer.shop.is_demo) or (linked_shop and linked_shop.is_demo)),
        requested_city_id=v["city"].id,
        landing_city_id=v["landing_city_id"] or v["city"].id,
        driver_postal_code=v["location"]["postal_code"],
        travel_radius_km=v["location"]["radius"],
        need_type=v["need"],
        needs_new_tires=True if v["need"] in ("buy_2", "buy_4") else None,
        vehicle_year=vehicle["year"],
        vehicle_make=vehicle["make"],
        vehicle_model=vehicle["model"],
        vehicle_trim=vehicle["trim"],
        tire_size=vehicle["tire_size"] or (snapshot or {}).get("tire_size"),
        tire_size_normalized=offer_rules.normalize_size(vehicle["tire_size"] or "") or None,
        tire_size_source="manual" if vehicle["tire_size"] else None,
        tire_type=_tire_type_for_db(vehicle["tire_type"]),
        current_tire_condition=_condition_for_db(vehicle["condition"]),
        wants_used_tires=vehicle["condition"] == "used",
        priority=preferences["priority"],
        budget=preferences["budget"],
        urgency=preferences["urgency"],
        first_name=v["first_name"],
        phone=v["phone"],
        email=v["email"],
        preferred_contact_method=v["preferred_contact_method"],
        consent_given=True,
        consent_text=v["consent_text"],
        consent_at=now,
        marketing_opt_in=bool(v["marketing_opt_in"]),
        marketing_opt_in_text=v["marketing_opt_in_text"],
        marketing_opt_in_at=now if v["marketing_opt_in"] else None,
        marketing_opt_in_source=v["marketing_opt_in_source"],
        notes=v["notes"],
        attr_city=v["city"].slug,
        attr_source=attribution["source"],
        attr_campaign=attribution["campaign"],
        attr_shop=attribution["shop"],
        attr_package=attribution["package"],
        attr_price=attribution["price"],
        utm_source=attribution["utm_source"],
        utm_medium=attribution["utm_medium"],
        utm_campaign=attribution["utm_campaign"],
        referrer_url=attribution["referrer_url"],
        landing_url=attribution["landing_url"],
        attribution_raw={"submitted": attribution, "city": v["city"].slug,
                         "captured_at": now.isoformat()},
        selected_offer_id=offer.id if offer else None,
        selected_offer_snapshot=snapshot,
    )
    session.add(lead)
    try:
        session.flush()
    except IntegrityError:
        # Two tabs, or a retry that raced the first request: the key does its job.
        session.rollback()
        raced = existing_lead(session, v["idempotency_key"])
        if raced is None:
            raise
        return raced, False

    session.add(LeadNotificationJob(lead_id=lead.id))
    session.add(LeadEvent(
        lead_id=lead.id,
        event_type="lead_created",
        actor="driver",
        notes="Submitted from the Tire Match wizard.",
        payload={"need": lead.need_type, "city": v["city"].slug,
                 "source": lead.utm_source or lead.attr_source or "direct",
                 "offer_id": str(offer.id) if offer else None,
                 "marketing_opt_in": bool(lead.marketing_opt_in)},
    ))

    # Populate email subscriber profile & household garage (never auto-opts in).
    if lead.email:
        try:
            # A failed flush poisons the surrounding transaction unless isolated by a savepoint.
            with session.begin_nested():
                import audience as audience_rules
                audience_rules.upsert_from_lead(session, lead, now=now)
        except Exception:
            # Never let subscriber bookkeeping drop a valid driver lead. But silence here means a
            # subscriber profile can stop being written with nobody the wiser, so it is logged loudly
            # and the lead still goes through.
            logger.exception("audience upsert failed for lead %s; lead kept", lead.id)

    session.commit()
    session.refresh(lead)
    return lead, True


def _trigger_stale_offer_taps(session: Session, lead: Lead, city_name: str) -> list[dict]:
    """When a real request arrives for a size whose only matches are stale offers, nudge those shops.

    Deduped per shop per price week so a busy afternoon sends at most one reminder per shop, and
    strictly best-effort so a mail issue can never break lead creation.
    """
    package = {"buy_2": "pair", "buy_4": "set_of_4"}.get(lead.need_type)
    if not package or not lead.tire_size:
        return []
    import intake as intake_rules
    import offers as offer_rules

    now = datetime.now(timezone.utc)
    # Only nudge if no fresh public offer already matched this size in this city.
    city = session.get(City, lead.requested_city_id)
    if city is None:
        return []
    fresh_q = offer_rules.public_offers_query(city.slug, f"{lead.need_type}_tires", lead.tire_size)
    if fresh_q is not None and session.scalars(fresh_q).first() is not None:
        return []

    shops = offer_rules.stale_matching_shops(session, city.id, package, lead.tire_size, now=now)
    sent = []
    week_key = offer_rules.week_start(now).isoformat()
    for shop in shops:
        if not shop.intake_token:
            intake_rules.issue_token(session, shop, now=now)
        url = intake_rules.intake_url(shop)
        pkg_plain = offer_rules.PACKAGE_PLAIN.get(package, package)
        body = "\n".join([
            f"Hi {shop.name},",
            "",
            f"A driver in {city_name} just asked for {pkg_plain} in {lead.tire_size}.",
            "Your price for that size wasn't shown to them because it needs this week's one-tap confirmation.",
            "",
            f"Tap here to confirm your current all-in price so it goes live again:\n{url}",
            "",
            "- Tires4Today",
        ])
        result = emails.send(
            session,
            "shop_nudge",
            shop=shop,
            lead_id=lead.id,
            subject=f"Driver looking for {lead.tire_size} in {city_name} — tap to confirm your price",
            body=body,
            dedupe_key=f"demand-tap:{shop.id}:{week_key}",
            now=now,
        )
        session.add(LeadEvent(
            lead_id=lead.id,
            event_type="stale_offer_tap_sent",
            actor="system",
            notes=f"Nudged {shop.name} to confirm stale {lead.tire_size} offer",
            payload={"shop_id": str(shop.id), "email_id": result.get("id"), "status": result.get("status")},
        ))
        sent.append({"shop_id": str(shop.id), "email_id": result.get("id"), "status": result.get("status")})
    return sent


def notify(session: Session, lead: Lead, city_name: str, *, commit: bool = True) -> dict:
    """Send both messages and record the outcome. Never raises for a delivery problem."""
    need_label = NEED_LABELS.get(lead.need_type, lead.need_type)
    driver = None
    if lead.email:
        driver = emails.send(
            session,
            "driver_confirmation",
            to=lead.email,
            lead_id=lead.id,
            subject="Your Tires4Today request has been received",
            body=notifications.driver_confirmation_text(lead, city_name),
            dedupe_key=f"lead:{lead.id}:driver",
        )
    operator = emails.admin_request(session, lead, city_name, need_label)

    for event_type, result in (("driver_confirmation", driver), ("operator_alert", operator)):
        if result is None:
            session.add(LeadEvent(
                lead_id=lead.id, event_type=f"{event_type}_skipped", actor="system",
                notes="The driver did not give an email address; text confirmation is a later checkpoint.",
                payload={"transport": notifications.transport_name()},
            ))
            continue
        session.add(LeadEvent(
            lead_id=lead.id,
            event_type=f"{event_type}_{'sent' if result['ok'] else 'failed'}",
            actor="system",
            notes=result.get("error"),
            payload={"transport": result["transport"], "to": result["to"], "subject": result["subject"]},
        ))
    stale_taps = []
    try:
        with session.begin_nested():
            stale_taps = _trigger_stale_offer_taps(session, lead, city_name)
    except Exception:
        logger.exception("stale offer nudge failed for lead %s", lead.id)
        stale_taps = []
    if commit:
        session.commit()
    return {"driver_confirmation": driver, "operator_alert": operator, "stale_taps": stale_taps}


def close_lead(session: Session, lead: Lead, reason: str = "", actor: str = "operator") -> dict:
    """Dismiss or close an open/stale lead as lost with an audit event.

    Refuses completed leads (which represent a billed install). Idempotent on already-lost leads.
    """
    if lead.status == "completed":
        raise ValueError("Completed leads cannot be closed.")
    cleaned = (reason or "").strip()[:200] or "Closed by operator"
    prev = lead.status
    lead.status = "lost"
    lead.lost_reason = cleaned
    session.add(LeadEvent(
        lead_id=lead.id,
        event_type="lead_closed",
        actor=actor,
        notes=cleaned,
        payload={"previous_status": prev, "reason": cleaned},
    ))
    session.flush()
    city = session.get(City, lead.requested_city_id)
    return serialize_lead(lead, city)


def serialize_lead(lead: Lead, city: Optional[City] = None) -> dict:
    """Everything an operator needs, and nothing that leaks beyond the token-gated admin routes."""
    return {
        "id": str(lead.id),
        "created_at": lead.created_at.isoformat() if lead.created_at else None,
        "status": lead.status,
        "is_demo": lead.is_demo,
        # Set when the driver taps "check this again" on a quote that had aged. The desk sorts on it,
        # because it is the warmest signal in the funnel short of an acceptance.
        "recheck_requested_at": (lead.recheck_requested_at.isoformat()
                                 if lead.recheck_requested_at else None),
        "city": city.name if city else None,
        "city_slug": city.slug if city else None,
        "need": lead.need_type,
        "need_label": NEED_LABELS.get(lead.need_type, lead.need_type),
        "contact": {
            "first_name": lead.first_name,
            "phone": lead.phone,
            "phone_display": format_phone(lead.phone) if lead.phone else None,
            "email": lead.email,
            "preferred_contact_method": lead.preferred_contact_method,
            "consent_text": lead.consent_text,
            "consent_at": lead.consent_at.isoformat() if lead.consent_at else None,
            "marketing_opt_in": bool(getattr(lead, "marketing_opt_in", False)),
            "marketing_opt_in_at": (lead.marketing_opt_in_at.isoformat()
                                    if getattr(lead, "marketing_opt_in_at", None) else None),
            "notes": lead.notes,
        },
        "vehicle": {
            "year": lead.vehicle_year,
            "make": lead.vehicle_make,
            "model": lead.vehicle_model,
            "trim": lead.vehicle_trim,
            "summary": notifications.vehicle_summary(lead),
            "tire_size": lead.tire_size,
            "tire_type": lead.tire_type,
            "condition": lead.current_tire_condition,
        },
        "preferences": {"priority": lead.priority, "budget": lead.budget, "urgency": lead.urgency},
        "location": {"postal_code": lead.driver_postal_code, "travel_radius_km": lead.travel_radius_km},
        "attribution": {
            "city": lead.attr_city,
            "source": lead.attr_source,
            "campaign": lead.attr_campaign,
            "shop": lead.attr_shop,
            "package": lead.attr_package,
            "price": lead.attr_price,
            "utm_source": lead.utm_source,
            "utm_medium": lead.utm_medium,
            "utm_campaign": lead.utm_campaign,
            "referrer_url": lead.referrer_url,
            "landing_url": lead.landing_url,
        },
        "selected_offer": lead.selected_offer_snapshot,
    }


def confirmation_for(lead: Lead, city_name: str) -> dict:
    """The receipt the browser shows. Deliberately minimal: no other details echoed back."""
    return {
        "first_name": lead.first_name,
        "city": city_name,
        "message": notifications.driver_confirmation_text(lead, city_name),
        "reference": str(lead.id)[:8].upper(),
        "contact_method": lead.preferred_contact_method,
    }
