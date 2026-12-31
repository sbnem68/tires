"""CASL-compliant driver audience profiles, rule-based vehicle segments, and Rack Drop alerts.

Guarantees:
1. Transactional lead consent (`leads.consent_given`) NEVER authorizes marketing emails. Only
   explicit, unchecked express opt-in (`email_subscriptions.opted_in = True` AND
   `unsubscribed_at IS NULL`) qualifies a subscriber for Rack Drop alerts or sponsored digests.
2. Zero raw email leakage: aggregate segment counts and Rack Drop previews never hand driver email
   addresses or phone numbers to shops or sponsors. Tires4Today remains the trusted sender.
3. One-click RFC 8058 unsubscribe: every commercial email includes a unique unsubscribe URL and
   `List-Unsubscribe` / `List-Unsubscribe-Post` headers, plus sender identity & mailing address.
4. Anti-spam cooldown: `audience_campaign_sends` ensures no driver is emailed twice for the same
   city/size Rack Drop inside `cooldown_days` (default 14 days).
"""
from __future__ import annotations

import os
import re
import secrets
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import notifications
import site_domain
import offers as offer_rules
import settings
from models import (
    AudienceCampaignSend,
    City,
    DriverVehicle,
    EmailSubscription,
    Install,
    Lead,
    Shop,
    ShopOffer,
)

DEFAULT_COOLDOWN_DAYS = 14

_EV_HYBRID_HINTS = (
    "tesla", "model 3", "model y", "model s", "model x", "cybertruck",
    "bolt", "leaf", "ioniq", "ev6", "ev9", "id.4", "id4", "mach-e", "mache",
    "polestar", "rivian", "lucid", "prius", "bz4x", "solterra", "ariya", "kona ev",
    "niro ev", "phev", "hybrid", "electric",
)
_TRUCK_VAN_HINTS = (
    "f-150", "f150", "f-250", "f250", "f-350", "f350", "silverado", "sierra",
    "ram 1500", "ram 2500", "ram 3500", "tundra", "tacoma", "colorado", "canyon",
    "ranger", "frontier", "ridgeline", "maverick", "titan", "transit", "sprinter",
    "promaster", "express", "savana", "econoline", "sienna", "odyssey", "pacifica",
    "caravan", "carnival",
)
_SUV_HINTS = (
    "explorer", "escape", "edge", "bronco", "expedition", "cr-v", "crv", "hr-v", "hrv",
    "pilot", "passport", "rav4", "highlander", "4runner", "venza", "sequoia", "corolla cross",
    "rogue", "murano", "pathfinder", "armada", "kicks", "qashqai", "cx-5", "cx5", "cx-30",
    "cx-50", "cx-9", "cx-90", "tucson", "santa fe", "palisade", "kona", "seltos", "sportage",
    "sorento", "telluride", "equinox", "traverse", "blazer", "tahoe", "suburban", "trax",
    "grand cherokee", "cherokee", "wrangler", "compass", "durango", "tiguan", "atlas", "taos",
    "outback", "forester", "crosstrek", "ascent", "rdx", "mdx", "rx350", "nx", "gx", "q5", "q7",
    "x3", "x5", "glc", "gle", "macan", "cayenne", "xc60", "xc90", "encore", "envision",
    "enclave", "acadia", "terrain", "yukon", "defender", "range rover", "suv",
)
_SEDAN_COMPACT_HINTS = (
    "civic", "accord", "fit", "corolla", "camry", "yaris", "mazda3", "mazda 3", "mazda6",
    "elantra", "sonata", "accent", "veloster", "forte", "rio", "k5", "optima", "stinger",
    "sentra", "altima", "versa", "maxima", "jetta", "golf", "gti", "passat", "malibu",
    "cruze", "impala", "spark", "impreza", "legacy", "wrx", "focus", "fusion", "fiesta",
    "mustang", "charger", "challenger", "300", "a3", "a4", "330i", "c300", "is300", "es350",
)

_RIM_RE = re.compile(r"(?:Z?R|D|B)(\d{2})(?:\.\d)?\b", re.I)
_FSA_RE = re.compile(r"^[A-Z]\d[A-Z]")


def extract_fsa(postal_code: Optional[str]) -> Optional[str]:
    """'L8E 3H1' -> 'L8E' (first 3 chars of a Canadian postal code, privacy-safe neighborhood tag)."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", postal_code or "").upper()
    if len(cleaned) >= 3 and _FSA_RE.match(cleaned[:3]):
        return cleaned[:3]
    return None


def extract_rim_size(tire_size: Optional[str]) -> Optional[int]:
    """'255/55R20' -> 20, 'LT265/70R17' -> 17, or None."""
    m = _RIM_RE.search((tire_size or "").upper())
    if not m:
        return None
    rim = int(m.group(1))
    return rim if 12 <= rim <= 26 else None


def rim_tier(rim_size: Optional[int]) -> str:
    if rim_size is None:
        return "unknown"
    if rim_size <= 16:
        return "compact_13_16"
    if rim_size == 17:
        return "mid_17"
    if rim_size in (18, 19):
        return "large_18_19"
    return "oversize_20_plus"


def classify_vehicle_class(
    make: Optional[str] = None,
    model: Optional[str] = None,
    trim: Optional[str] = None,
    tire_size: Optional[str] = None,
) -> str:
    """Rule-based Canadian vehicle class cohort (zero ML guesswork)."""
    blob = " ".join(p for p in (make or "", model or "", trim or "") if p).lower().strip()
    size_u = (tire_size or "").upper().strip()
    if size_u.startswith("LT"):
        return "light_truck_van"
    if blob:
        if any(h in blob for h in _EV_HYBRID_HINTS):
            return "ev_hybrid"
        if any(h in blob for h in _TRUCK_VAN_HINTS):
            return "light_truck_van"
        if any(h in blob for h in _SUV_HINTS):
            return "suv_crossover"
        if any(h in blob for h in _SEDAN_COMPACT_HINTS):
            return "compact_sedan"
    # Conservative rim-based fallback when vehicle name is blank or uncommon.
    rim = extract_rim_size(size_u)
    if rim and rim >= 20:
        return "suv_crossover"
    return "unknown"


def vehicle_age_band(year: Optional[int], ref_year: Optional[int] = None) -> str:
    if not year or year < 1950 or year > 2100:
        return "unknown"
    current = ref_year or datetime.now(timezone.utc).year
    age = max(0, current - year)
    if age <= 3:
        return "0_3_yrs"
    if age <= 8:
        return "4_8_yrs"
    return "9_plus_yrs"


class MailingAddressMissing(RuntimeError):
    """Raised rather than sending commercial email that would break CASL sender identification."""


def mailing_address_footer() -> str:
    """CASL sender identification footer: who is writing, and where they are.

    CASL requires a commercial email to identify the sender and give a physical mailing address.
    A footer missing the address is still a footer, so the message would go out looking compliant
    while being unlawful; this refuses instead, and refuses for the whole send rather than for one
    recipient, so a half-sent campaign cannot happen by accident.
    """
    addr = os.environ.get("TIRES4TODAY_MAILING_ADDRESS", "").strip()
    if not addr:
        raise MailingAddressMissing(
            "TIRES4TODAY_MAILING_ADDRESS is not set. CASL requires the sender's physical mailing "
            "address in every commercial email, so nothing is sent until it is configured."
        )
    reply_to = notifications.email_reply_to() or f"hello@{site_domain.mail_domain()}"
    return " · ".join(["Tires4Today", addr, f"Questions: {reply_to}"])


def unsubscribe_url(token: str) -> str:
    base = (notifications.public_app_url() or site_domain.DEFAULT_URL).rstrip("/")
    return f"{base}/api/public/unsubscribe/{token}"


def _normalize_email(email: Optional[str]) -> str:
    return (email or "").strip().lower()[:200]


def _vehicle_label(v: DriverVehicle) -> str:
    parts = [str(v.year) if v.year else "", v.make or "", v.model or ""]
    return " ".join(p for p in parts if p).strip()


def upsert_from_lead(session: Session, lead: Lead, now: Optional[datetime] = None) -> Optional[EmailSubscription]:
    """Create or update the subscriber profile & household garage entry when a lead carries an email.

    Never auto-opts a driver in: `opted_in` becomes True ONLY when `lead.marketing_opt_in` is
    explicitly True (unchecked CASL box). Re-submitting without checking the box does NOT erase an
    earlier express opt-in, and an unsubscribed address stays unsubscribed unless re-opted-in.
    """
    email = _normalize_email(lead.email)
    if not email:
        return None
    moment = now or datetime.now(timezone.utc)

    sub = session.scalar(select(EmailSubscription).where(EmailSubscription.email == email))
    if sub is None:
        sub = EmailSubscription(
            email=email,
            first_name=lead.first_name,
            city_id=lead.requested_city_id,
            postal_fsa=extract_fsa(lead.driver_postal_code),
            opted_in=bool(lead.marketing_opt_in),
            consent_text=lead.marketing_opt_in_text if lead.marketing_opt_in else None,
            consent_at=lead.marketing_opt_in_at or (moment if lead.marketing_opt_in else None),
            consent_source=lead.marketing_opt_in_source or ("tire_match_step_6" if lead.marketing_opt_in else None),
            unsubscribe_token=secrets.token_urlsafe(24),
            is_demo=bool(lead.is_demo),
        )
        session.add(sub)
        session.flush()
    else:
        if lead.first_name and not sub.first_name:
            sub.first_name = lead.first_name
        if lead.requested_city_id:
            sub.city_id = lead.requested_city_id
        fsa = extract_fsa(lead.driver_postal_code)
        if fsa:
            sub.postal_fsa = fsa
        if lead.marketing_opt_in:
            sub.opted_in = True
            sub.unsubscribed_at = None
            sub.consent_text = lead.marketing_opt_in_text or notifications.MARKETING_CONSENT_TEXT
            sub.consent_at = lead.marketing_opt_in_at or moment
            sub.consent_source = lead.marketing_opt_in_source or "tire_match_step_6"
        session.flush()

    size_norm = lead.tire_size_normalized or offer_rules.normalize_size(lead.tire_size or "") or None
    has_vehicle_data = any([
        lead.vehicle_year,
        lead.vehicle_make,
        lead.vehicle_model,
        size_norm,
    ])
    if has_vehicle_data:
        existing_vehicles = list(
            session.scalars(
                select(DriverVehicle).where(DriverVehicle.subscription_id == sub.id)
            ).all()
        )
        match = None
        for dv in existing_vehicles:
            same_size = (dv.tire_size_normalized or "") == (size_norm or "")
            same_car = (
                (dv.year or 0) == (lead.vehicle_year or 0)
                and (dv.make or "").lower() == (lead.vehicle_make or "").lower()
                and (dv.model or "").lower() == (lead.vehicle_model or "").lower()
            )
            if same_size and same_car:
                match = dv
                break
        v_class = classify_vehicle_class(lead.vehicle_make, lead.vehicle_model, lead.vehicle_trim, size_norm)
        age_band = vehicle_age_band(lead.vehicle_year, moment.year)
        rim = extract_rim_size(size_norm)
        wants_used = bool(lead.wants_used_tires)
        if match is None:
            dv = DriverVehicle(
                subscription_id=sub.id,
                lead_id=lead.id,
                year=lead.vehicle_year,
                make=lead.vehicle_make,
                model=lead.vehicle_model,
                trim=lead.vehicle_trim,
                tire_size_normalized=size_norm,
                rim_size=rim,
                vehicle_class=v_class,
                vehicle_age_band=age_band,
                tire_type=lead.tire_type if lead.tire_type and lead.tire_type != "unknown" else None,
                wants_used=wants_used,
                last_need_type=lead.need_type,
                priority=lead.priority,
                budget=lead.budget,
                last_seen_at=moment,
                is_demo=bool(lead.is_demo),
            )
            session.add(dv)
        else:
            match.lead_id = lead.id
            match.trim = lead.vehicle_trim or match.trim
            match.rim_size = rim or match.rim_size
            if v_class != "unknown":
                match.vehicle_class = v_class
            if age_band != "unknown":
                match.vehicle_age_band = age_band
            if lead.tire_type and lead.tire_type != "unknown":
                match.tire_type = lead.tire_type
            match.wants_used = wants_used or match.wants_used
            match.last_need_type = lead.need_type or match.last_need_type
            match.priority = lead.priority or match.priority
            match.budget = lead.budget or match.budget
            match.last_seen_at = moment
        session.flush()
    return sub


def unsubscribe_by_token(session: Session, token: str, now: Optional[datetime] = None) -> Optional[EmailSubscription]:
    raw = (token or "").strip()
    if not raw or len(raw) < 12:
        return None
    sub = session.scalar(select(EmailSubscription).where(EmailSubscription.unsubscribe_token == raw))
    if sub is None:
        return None
    moment = now or datetime.now(timezone.utc)
    if sub.opted_in or sub.unsubscribed_at is None:
        sub.opted_in = False
        sub.unsubscribed_at = moment
        session.flush()
    return sub


def opted_in_counts_for_sizes(session: Session, city_id: UUID, tire_sizes) -> dict[str, int]:
    """Opted-in driver counts per tire size, for a whole list of sizes in one query.

    The missed-demand report asks this of every size it lists, and running it once per row meant a
    query per size — exactly what that report's own comment says to avoid. One grouped read answers
    the lot.
    """
    wanted: dict[str, list[str]] = {}
    for size in tire_sizes:
        norm = offer_rules.normalize_size(size)
        if norm:
            wanted.setdefault(norm, []).append(size)
    counts = {size: 0 for size in tire_sizes}
    if not wanted:
        return counts
    rows = session.execute(
        select(DriverVehicle.tire_size_normalized, func.count(func.distinct(EmailSubscription.id)))
        .join(EmailSubscription, DriverVehicle.subscription_id == EmailSubscription.id)
        .where(
            EmailSubscription.city_id == city_id,
            EmailSubscription.opted_in.is_(True),
            EmailSubscription.unsubscribed_at.is_(None),
            EmailSubscription.is_demo.is_(False),
            DriverVehicle.tire_size_normalized.in_(list(wanted)),
        )
        .group_by(DriverVehicle.tire_size_normalized)
    ).all()
    by_norm = {norm: int(count or 0) for norm, count in rows}
    for norm, originals in wanted.items():
        for size in originals:
            counts[size] = by_norm.get(norm, 0)
    return counts


def segments_report(session: Session, city_slug: Optional[str] = None, days: int = 365) -> dict:
    """Aggregate, zero-PII CASL-opted-in audience cohorts for shop recruiting & sponsor pitches."""
    now = datetime.now(timezone.utc)
    window = max(1, min(int(days), 730))
    cutoff = now - timedelta(days=window)

    city_obj = None
    if city_slug:
        city_obj = session.scalar(select(City).where(City.slug == city_slug.strip().lower()))
        if city_obj is None:
            return {
                "city": None,
                "days": window,
                "generated_at": now.isoformat(),
                "totals": {"opted_in_drivers": 0, "multi_vehicle_households": 0, "vehicles": 0},
                "cohorts": {k: [] for k in (
                    "tire_size", "rim_tier", "vehicle_class", "vehicle_age_band",
                    "postal_fsa", "lifecycle", "priority", "budget",
                )},
                "sponsor_angles": [],
            }

    sub_q = select(EmailSubscription).where(
        EmailSubscription.opted_in.is_(True),
        EmailSubscription.unsubscribed_at.is_(None),
        EmailSubscription.is_demo.is_(False),
    )
    if city_obj is not None:
        sub_q = sub_q.where(EmailSubscription.city_id == city_obj.id)
    subs = list(session.scalars(sub_q).all())
    sub_ids = [s.id for s in subs]

    vehicles: list[DriverVehicle] = []
    if sub_ids:
        vehicles = list(
            session.scalars(
                select(DriverVehicle).where(
                    DriverVehicle.subscription_id.in_(sub_ids),
                    DriverVehicle.last_seen_at >= cutoff,
                )
            ).all()
        )

    lead_ids = [v.lead_id for v in vehicles if v.lead_id]
    installs_by_lead = {}
    lead_status_by_id = {}
    if lead_ids:
        for lead_id, st in session.execute(
            select(Lead.id, Lead.status).where(Lead.id.in_(lead_ids))
        ).all():
            lead_status_by_id[lead_id] = st
        for inst in session.scalars(select(Install).where(Install.lead_id.in_(lead_ids))).all():
            installs_by_lead[inst.lead_id] = inst

    sizes = Counter()
    rims = Counter()
    classes = Counter()
    ages = Counter()
    fsas = Counter()
    lifecycles = Counter()
    priorities = Counter()
    budgets = Counter()
    vehicles_per_sub = Counter()
    sub_by_id = {s.id: s for s in subs}

    for dv in vehicles:
        vehicles_per_sub[dv.subscription_id] += 1
        if dv.tire_size_normalized:
            sizes[dv.tire_size_normalized] += 1
        rims[rim_tier(dv.rim_size)] += 1
        classes[dv.vehicle_class or "unknown"] += 1
        ages[dv.vehicle_age_band or "unknown"] += 1
        fsa = sub_by_id[dv.subscription_id].postal_fsa
        if fsa:
            fsas[fsa] += 1
        if dv.priority:
            priorities[dv.priority] += 1
        if dv.budget:
            budgets[dv.budget] += 1

        inst = installs_by_lead.get(dv.lead_id) if dv.lead_id else None
        st = lead_status_by_id.get(dv.lead_id) if dv.lead_id else None
        if inst is not None:
            lifecycles["pair_buyer" if inst.package_type == "pair" else "set_buyer"] += 1
        elif st == "lost":
            lifecycles["browsing_lost"] += 1
        elif dv.last_need_type == "buy_2":
            lifecycles["pair_seeker"] += 1
        else:
            lifecycles["set_seeker"] += 1
        if dv.wants_used:
            lifecycles["used_interested"] += 1

    def _top(counter: Counter, limit: int = 12) -> list[dict]:
        return [{"key": k, "count": v} for k, v in counter.most_common(limit)]

    sponsor_angles = []
    older = ages.get("9_plus_yrs", 0)
    if older > 0:
        sponsor_angles.append({
            "segment": "9_plus_yrs",
            "audience_count": older,
            "ideal_sponsor": "Rust-proofing / undercoating & safety-inspection shops",
            "timing": "September–November (pre-winter salt)",
        })
    suvs_trucks = classes.get("suv_crossover", 0) + classes.get("light_truck_van", 0)
    if suvs_trucks > 0:
        sponsor_angles.append({
            "segment": "suv_and_truck",
            "audience_count": suvs_trucks,
            "ideal_sponsor": "Alignment, brakes, suspension, hitch & detailing bays",
            "timing": "Year-round",
        })
    pair_buyers = lifecycles.get("pair_buyer", 0) + lifecycles.get("pair_seeker", 0)
    if pair_buyers > 0:
        sponsor_angles.append({
            "segment": "pair_to_set",
            "audience_count": pair_buyers,
            "ideal_sponsor": "Partner tire shops (match the other 2 tires check-in)",
            "timing": "90–180 days after inquiry/install",
        })
    evs = classes.get("ev_hybrid", 0)
    if evs > 0:
        sponsor_angles.append({
            "segment": "ev_hybrid",
            "audience_count": evs,
            "ideal_sponsor": "Winter steel rim packages, TPMS & EV-rated tire rebates",
            "timing": "October–November & April",
        })

    return {
        "city": (
            {"slug": city_obj.slug, "name": city_obj.name, "province_code": city_obj.province_code}
            if city_obj else None
        ),
        "days": window,
        "generated_at": now.isoformat(),
        "totals": {
            "opted_in_drivers": len(subs),
            "multi_vehicle_households": sum(1 for c in vehicles_per_sub.values() if c >= 2),
            "vehicles": len(vehicles),
        },
        "cohorts": {
            "tire_size": _top(sizes, 20),
            "rim_tier": _top(rims, 10),
            "vehicle_class": _top(classes, 10),
            "vehicle_age_band": _top(ages, 10),
            "postal_fsa": _top(fsas, 15),
            "lifecycle": _top(lifecycles, 10),
            "priority": _top(priorities, 10),
            "budget": _top(budgets, 10),
        },
        "sponsor_angles": sponsor_angles,
    }


def _active_shop_offers(session: Session, shop: Shop, offer_ids: Optional[list[str]] = None) -> list[ShopOffer]:
    """Offers a driver could actually act on: live, fresh, valid, all-in, and belonging to an open shop.

    The public shop/offer routes return 404 unless the shop is active with capacity > 0 and the
    offer is valid, complete, fresh, and (in production) non-demo, so emailing a driver about any
    other row would send them to a dead page.
    """
    if (shop.status or "").strip().lower() != "active":
        return []
    if int(shop.install_capacity_per_day or 0) <= 0:
        return []
    if settings.is_production() and shop.is_demo:
        return []
    now = datetime.now(timezone.utc)
    q = select(ShopOffer).where(
        ShopOffer.shop_id == shop.id,
        ShopOffer.status == "active",
        ShopOffer.valid_from <= now,
        ShopOffer.valid_until >= now,
        ShopOffer.price_all_in_cents > 0,
        ShopOffer.brand_tier.in_(offer_rules.BRAND_TIERS),
        *(getattr(ShopOffer, f).is_(True) for f in offer_rules.INCLUDE_FIELDS),
    )
    if settings.is_production():
        q = q.where(ShopOffer.is_demo.is_(False))
    if offer_ids:
        parsed = []
        for raw in offer_ids:
            try:
                parsed.append(UUID(str(raw)))
            except ValueError:
                continue
        if parsed:
            q = q.where(ShopOffer.id.in_(parsed))
    rows = list(session.scalars(q).all())
    return [r for r in rows if offer_rules.is_fresh(r, now)]


def rack_drop_candidates(
    session: Session,
    shop: Shop,
    offer_ids: Optional[list[str]] = None,
    cooldown_days: int = DEFAULT_COOLDOWN_DAYS,
    now: Optional[datetime] = None,
) -> dict:
    """Preview CASL-opted-in local drivers matching a shop's live rack offers.

    Never exposes raw driver email addresses — returns only counts, sizes, and sample vehicle labels
    so the desk can prove real audience value without leaking PII.
    """
    moment = now or datetime.now(timezone.utc)
    offers = _active_shop_offers(session, shop, offer_ids=offer_ids)
    sizes = sorted({sz for o in offers for sz in (o.tire_sizes or []) if sz})
    if not sizes:
        return {
            "shop": {"id": str(shop.id), "name": shop.name, "slug": shop.slug},
            "offers_matched": 0,
            "sizes": [],
            "eligible_subscribers": 0,
            "sample_vehicles": [],
            "offers": [],
        }

    cooldown_cutoff = moment - timedelta(days=max(1, int(cooldown_days)))
    recent_ids = set(
        session.scalars(
            select(AudienceCampaignSend.subscription_id).where(
                AudienceCampaignSend.kind == "rack_drop",
                AudienceCampaignSend.sent_at >= cooldown_cutoff,
            )
        ).all()
    )

    rows = session.execute(
        select(EmailSubscription, DriverVehicle)
        .join(DriverVehicle, DriverVehicle.subscription_id == EmailSubscription.id)
        .where(
            EmailSubscription.city_id == shop.city_id,
            EmailSubscription.opted_in.is_(True),
            EmailSubscription.unsubscribed_at.is_(None),
            EmailSubscription.is_demo.is_(False),
            DriverVehicle.tire_size_normalized.in_(sizes),
        )
    ).all()

    eligible_subs: dict[UUID, list[DriverVehicle]] = {}
    sample_vehicles: list[str] = []
    for sub, dv in rows:
        if sub.id in recent_ids:
            continue
        eligible_subs.setdefault(sub.id, []).append(dv)
        label = _vehicle_label(dv)
        if label and label not in sample_vehicles and len(sample_vehicles) < 6:
            sample_vehicles.append(label)

    return {
        "shop": {"id": str(shop.id), "name": shop.name, "slug": shop.slug},
        "offers_matched": len(offers),
        "sizes": sizes,
        "eligible_subscribers": len(eligible_subs),
        "cooldown_days": int(cooldown_days),
        "sample_vehicles": sample_vehicles,
        "offers": [
            {
                "id": str(o.id),
                "package_label": offer_rules.PACKAGE_LABELS.get(o.package_type, o.package_type),
                "tire_size": o.tire_sizes[0] if o.tire_sizes else "",
                "brand": o.brand,
                "condition": o.condition,
                "price_all_in_cents": o.price_all_in_cents,
            }
            for o in offers
        ],
    }


def _send_with_list_unsubscribe(to_address: str, subject: str, body: str, unsub_url: str) -> dict:
    """Send commercial email through the one mail path, adding RFC 8058 one-click unsubscribe headers.

    The SMTP settings, the console outbox and the failure handling all live in `notifications._send`;
    this only supplies the two headers that make the unsubscribe link do something a mail client can
    act on without a human.
    """
    return notifications._send(
        to_address, subject, body,
        headers={
            "List-Unsubscribe": f"<{unsub_url}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        },
    )


def send_rack_drop(
    session: Session,
    shop: Shop,
    offer_ids: Optional[list[str]] = None,
    cooldown_days: int = DEFAULT_COOLDOWN_DAYS,
    now: Optional[datetime] = None,
) -> dict:
    """Send a Tires4Today-branded Rack Drop alert to CASL-opted-in drivers matching this shop's sizes."""
    moment = now or datetime.now(timezone.utc)
    city = session.get(City, shop.city_id)
    if city is None or city.launch_status != "live":
        return {"sent": 0, "skipped": 0, "failed": 0, "reason": "City is not live yet."}

    if (shop.status or "").strip().lower() != "active":
        return {"sent": 0, "skipped": 0, "failed": 0,
                "reason": f"Shop is {shop.status or 'not active'}; its public page is not live, so no alert goes out."}
    offers = _active_shop_offers(session, shop, offer_ids=offer_ids)
    sizes = sorted({sz for o in offers for sz in (o.tire_sizes or []) if sz})
    if not sizes:
        return {"sent": 0, "skipped": 0, "failed": 0, "reason": "No fresh active offers for this shop."}

    cooldown_cutoff = moment - timedelta(days=max(1, int(cooldown_days)))
    recent_ids = set(
        session.scalars(
            select(AudienceCampaignSend.subscription_id).where(
                AudienceCampaignSend.kind == "rack_drop",
                AudienceCampaignSend.sent_at >= cooldown_cutoff,
            )
        ).all()
    )
    rows = session.execute(
        select(EmailSubscription, DriverVehicle)
        .join(DriverVehicle, DriverVehicle.subscription_id == EmailSubscription.id)
        .where(
            EmailSubscription.city_id == shop.city_id,
            EmailSubscription.opted_in.is_(True),
            EmailSubscription.unsubscribed_at.is_(None),
            EmailSubscription.is_demo.is_(False),
            DriverVehicle.tire_size_normalized.in_(sizes),
        )
    ).all()

    by_sub: dict[UUID, tuple[EmailSubscription, list[DriverVehicle]]] = {}
    for sub, dv in rows:
        if sub.id in recent_ids:
            continue
        by_sub.setdefault(sub.id, (sub, []))[1].append(dv)

    # Built once, before the first message: a missing mailing address has to stop the campaign, not
    # surface halfway through it leaving some drivers emailed and others not.
    footer = mailing_address_footer()
    base = (notifications.public_app_url() or site_domain.DEFAULT_URL).rstrip("/")
    week_key = moment.strftime("%Y-W%W")
    sent = failed = skipped = 0
    for sub, vehicles in by_sub.values():
        matched_sizes = {dv.tire_size_normalized for dv in vehicles if dv.tire_size_normalized}
        matched_offers = [
            o for o in offers if any(sz in matched_sizes for sz in (o.tire_sizes or []))
        ]
        if not matched_offers:
            skipped += 1
            continue
        dedupe_key = f"rack_drop:{shop.id}:{sub.id}:{week_key}"
        if session.scalar(select(AudienceCampaignSend.id).where(AudienceCampaignSend.dedupe_key == dedupe_key)):
            skipped += 1
            continue
        shown_offers = matched_offers[:4]
        distinct_sizes: list[str] = []
        for o in shown_offers:
            sz = o.tire_sizes[0] if o.tire_sizes else ""
            if sz and sz not in distinct_sizes:
                distinct_sizes.append(sz)
        primary_size = distinct_sizes[0] if distinct_sizes else matched_offers[0].tire_sizes[0]
        size_summary = primary_size if len(distinct_sizes) <= 1 else " & ".join(distinct_sizes)
        vehicle_hint = next((_vehicle_label(dv) for dv in vehicles if _vehicle_label(dv)), "")
        greeting = f"Hi {sub.first_name}," if sub.first_name else "Hi there,"
        for_car = f" for your {vehicle_hint}" if vehicle_hint and len(distinct_sizes) <= 1 else ""
        lines = [
            greeting,
            "",
            f"A local partner shop in {city.name} just verified {size_summary} tires{for_car}:",
            "",
        ]
        import seo as seo_rules
        for o in shown_offers:
            cond = "Used" if o.condition == "used" else "New"
            pkg = offer_rules.PACKAGE_LABELS.get(o.package_type, o.package_type)
            price = f"${o.price_all_in_cents / 100:,.0f}"
            offer_link = f"{base}/tire-match?city={city.slug}&offer={o.id}&source=rack_drop"
            lines.append(f"- {pkg} {o.tire_sizes[0]} {o.brand} ({cond}) — {price} all-in installed")
            if len(shown_offers) > 1:
                lines.append(f"  Check availability: {offer_link}")
        link = f"{base}/tire-match?city={city.slug}&offer={shown_offers[0].id}&source=rack_drop"
        unsub = unsubscribe_url(sub.unsubscribe_token)
        if len(distinct_sizes) > 1:
            cta_lines = [
                f"Compare all {sz} options in {city.name}: {base}/{city.slug}/tires/{seo_rules.size_to_slug(sz)}"
                for sz in distinct_sizes
            ]
        elif len(shown_offers) > 1:
            browse_link = f"{base}/{city.slug}/tires/{seo_rules.size_to_slug(primary_size)}"
            cta_lines = [f"Compare all {primary_size} options in {city.name}: {browse_link}"]
        else:
            cta_lines = [f"Check availability on this match: {link}"]
        lines += [
            "",
            *cta_lines,
            "Shop name & street address are sent with your Arrival Code once booked. Pay at install — nothing paid online.",
            "",
            "---",
            footer,
            f"Unsubscribe in one click: {unsub}",
        ]
        subject = f"Just verified in {city.name}: {size_summary} tires{for_car}"
        import emails as email_rules

        outcome = email_rules.send(
            session,
            "driver_rack_drop",
            to=sub.email,
            shop=shop,
            subject=subject,
            body="\n".join(lines),
            dedupe_key=dedupe_key,
            headers={
                "List-Unsubscribe": f"<{unsub}>",
                "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
            },
            now=moment,
        )
        status = ("suppressed" if outcome.get("status") == "suppressed" else
                  "sent" if outcome["ok"] else
                  "held" if outcome["transport"] == "none" else "failed")
        session.add(
            AudienceCampaignSend(
                kind="rack_drop",
                city_id=city.id,
                shop_id=shop.id,
                subscription_id=sub.id,
                segment_key=f"size:{primary_size}",
                subject=subject,
                status=status,
                dedupe_key=dedupe_key,
                payload={"sizes": sorted(matched_sizes), "transport": outcome["transport"]},
                sent_at=moment,
            )
        )
        if outcome["ok"]:
            sub.last_emailed_at = moment
            sub.last_campaign_key = dedupe_key
            sent += 1
        elif status in ("held", "suppressed"):
            skipped += 1
        else:
            failed += 1
    session.flush()
    return {"sent": sent, "skipped": skipped, "failed": failed, "sizes": sizes}
