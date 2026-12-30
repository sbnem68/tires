"""Offer rules shared by the CSV import, the publish action and the public query.

One function (`evaluate_offer`) decides whether an offer may be saved or published, and
`public_offers_query` is the only place the public visibility rules are applied.
"""
import csv
import io
import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Optional

from sqlalchemy import case, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

import photos as photo_rules
import settings
from models import City, Shop, ShopOffer

NEED_TO_PACKAGE = {"buy_2_tires": "pair", "buy_4_tires": "set_of_4"}
PACKAGE_LABELS = {"pair": "Pair", "set_of_4": "Set of 4"}
# The same two packages said the way a person would say them out loud. A shop reading "set" alone has to
# guess whether it means a pair or four; these never leave that guess open, and they are what the shop's
# message and the driver's confirmation both use.
PACKAGE_PLAIN = {"pair": "a pair (2 tires)", "set_of_4": "a set of four (4 tires)"}
PACKAGE_TIRE_COUNT = {"pair": 2, "set_of_4": 4}
BRAND_TIERS = ("semi_known", "well_known")
# Major tire brands commonly stocked in Canadian shops so counter staff never have to classify
# "well-known" vs "lesser-known" manually when posting an offer.
WELL_KNOWN_BRANDS = frozenset({
    "michelin", "bridgestone", "goodyear", "continental", "pirelli", "bfgoodrich", "bf goodrich",
    "toyo", "hankook", "firestone", "yokohama", "dunlop", "cooper", "falken", "kumho", "nokian",
    "general", "general tire", "uniroyal", "kelly", "nexen", "nitto", "hercules", "sumitomo",
})


def infer_brand_tier(brand: str, explicit: str = "") -> str:
    """Return an explicit valid tier, or infer one cleanly from the brand name."""
    cleaned = (explicit or "").strip().lower().replace("-", "_")
    if cleaned in BRAND_TIERS:
        return cleaned
    normalized = re.sub(r"\s+", " ", (brand or "").strip().lower())
    if not normalized:
        return ""
    if normalized in WELL_KNOWN_BRANDS or any(normalized.startswith(f"{b} ") for b in WELL_KNOWN_BRANDS):
        return "well_known"
    return "semi_known"
# A shop that has signed may agree prices before it launches. Agreeing an offer and being visible to
# drivers are two different gates: `for_public` below is the second one.
PARTNER_STATUSES = ("onboarding", "active")
INCLUDE_FIELDS = ("includes_tires", "includes_mounting", "includes_balancing", "includes_disposal", "includes_taxes")
CSV_COLUMNS = (
    "shop_slug", "package_type", "tire_size", "brand", "brand_tier", "condition", "tire_type",
    "price_all_in", "includes_tires", "includes_mounting", "includes_balancing", "includes_disposal",
    "includes_taxes", "valid_from", "valid_until", "availability_note",
)
_SIZE = re.compile(r"^(P|LT|ST|T)?(\d{3})[/-]?(\d{2})(?:Z?R|[/-])?(\d{2})$")
_TRUE = {"true", "yes", "y", "1"}
_FALSE = {"false", "no", "n", "0", ""}


def normalize_size(value: str) -> str:
    """225 45 17 / P255/55R20 / 225/45ZR17 -> 225/45R17 / 255/55R20; keeps LT/ST/T prefixes for load safety."""
    m = _SIZE.match(re.sub(r"\s+", "", (value or "").upper()))
    if not m:
        return ""
    prefix, w, r, rim = m.group(1) or "", int(m.group(2)), int(m.group(3)), int(m.group(4))
    if not (125 <= w <= 355 and 20 <= r <= 90 and 12 <= rim <= 26):
        return ""
    # Passenger metric 'P' matches standard rack listings without prefix; keep LT/ST/T intact.
    kept_prefix = "" if prefix in ("", "P") else prefix
    return f"{kept_prefix}{w}/{r}R{rim}"


def end_of_day(d: date) -> datetime:
    return datetime.combine(d, time(23, 59, 59), tzinfo=timezone.utc)


def start_of_day(d: date) -> datetime:
    return datetime.combine(d, time.min, tzinfo=timezone.utc)


def _parse_date(value: str) -> Optional[date]:
    try:
        return date.fromisoformat((value or "").strip())
    except ValueError:
        return None


def _parse_bool(value: str) -> Optional[bool]:
    v = (value or "").strip().lower()
    return True if v in _TRUE else False if v in _FALSE else None


def parse_row(raw: dict) -> tuple[dict, list[str]]:
    """Turn one CSV row into clean values. Returns (values, errors)."""
    errors: list[str] = []
    row = {k: (raw.get(k) or "").strip() for k in CSV_COLUMNS}
    out = {
        "shop_slug": row["shop_slug"].lower(),
        "package_type": row["package_type"].lower(),
        "tire_size": normalize_size(row["tire_size"]),
        "brand": row["brand"],
        "brand_tier": row["brand_tier"].lower().replace("-", "_"),
        "condition": (row["condition"] or "new").lower(),
        "tire_type": (row["tire_type"] or "unknown").lower(),
        "availability_note": row["availability_note"] or None,
    }
    if not row["tire_size"]:
        errors.append("Tire size is missing.")
    elif not out["tire_size"]:
        errors.append(f"Tire size '{row['tire_size']}' is malformed (use e.g. 205/55R16).")
    try:
        price = Decimal(row["price_all_in"].replace("$", "").replace(",", ""))
        out["price_all_in_cents"] = int((price * 100).to_integral_value())
    except (InvalidOperation, ValueError):
        out["price_all_in_cents"] = 0
        errors.append("All-in price is missing or not a number.")
    for field in INCLUDE_FIELDS:
        parsed = _parse_bool(row[field])
        out[field] = bool(parsed)
        if row[field] == "" or parsed is None:
            errors.append(f"{field} must be yes or no.")
    out["valid_from_date"] = _parse_date(row["valid_from"])
    out["valid_until_date"] = _parse_date(row["valid_until"])
    if out["valid_from_date"] is None:
        errors.append("valid_from must be a date like 2026-12-01.")
    if out["valid_until_date"] is None:
        errors.append("valid_until must be a date like 2026-12-31.")
    return out, errors


def evaluate_offer(shop: Optional[Shop], v: dict, today: Optional[date] = None,
                   for_public: bool = False) -> list[str]:
    """Return every reason this offer may not be saved or shown. Empty list = valid.

    A signed shop (`onboarding`) may hold agreed offers, because the operator has to have a price to
    put in front of a shop before that shop launches. `for_public=True` is the stricter question the
    public results ask, and it also requires install capacity - an offer we only ever quote after a
    shop confirms availability does not need a published daily capacity.
    """
    today = today or datetime.now(timezone.utc).date()
    reasons: list[str] = []
    if shop is None:
        return ["Shop not found."]
    if shop.status not in PARTNER_STATUSES:
        reasons.append(f"Shop has not signed yet (status: {shop.status}).")
    elif for_public and shop.status != "active":
        reasons.append(f"Shop is not active yet (status: {shop.status}).")
    if shop.city_id is None:
        reasons.append("Shop has no city.")
    if for_public and (not shop.install_capacity_per_day or shop.install_capacity_per_day <= 0):
        reasons.append("Shop has no install capacity.")
    if v.get("package_type") not in PACKAGE_TIRE_COUNT:
        reasons.append("Package type must be pair or set_of_4.")
    if not v.get("tire_size"):
        reasons.append("Tire size is missing or malformed.")
    if v.get("brand_tier") not in BRAND_TIERS:
        reasons.append("Brand tier must be semi_known or well_known.")
    if not v.get("brand"):
        reasons.append("Brand name is missing.")
    if v.get("condition") not in ("new", "used"):
        reasons.append("Condition must be new or used.")
    elif v["condition"] == "used" and not shop.sells_used_tires:
        reasons.append("Shop does not sell used tires.")
    if (v.get("price_all_in_cents") or 0) <= 0:
        reasons.append("All-in price must be greater than zero.")
    missing = [f.replace("includes_", "") for f in INCLUDE_FIELDS if not v.get(f)]
    if missing:
        reasons.append("All-in price must include " + ", ".join(missing) + ".")
    vf, vu = v.get("valid_from_date"), v.get("valid_until_date")
    if vf and vu and vf > vu:
        reasons.append("Valid-from date is after the expiry date.")
    if vu and vu < today:
        reasons.append("Offer is expired.")
    return reasons


def offer_values(offer: ShopOffer) -> dict:
    return {
        "package_type": offer.package_type,
        "tire_size": offer.tire_sizes[0] if len(offer.tire_sizes) == 1 else "",
        "brand": offer.brand,
        "brand_tier": offer.brand_tier,
        "condition": offer.condition,
        "price_all_in_cents": offer.price_all_in_cents,
        **{f: getattr(offer, f) for f in INCLUDE_FIELDS},
        "valid_from_date": offer.valid_from.date() if offer.valid_from else None,
        "valid_until_date": offer.valid_until.date() if offer.valid_until else None,
    }


def duplicate_active_offer(session: Session, shop_id, v: dict, exclude_id=None) -> Optional[ShopOffer]:
    q = select(ShopOffer).where(
        ShopOffer.shop_id == shop_id,
        ShopOffer.status == "active",
        ShopOffer.package_type == v["package_type"],
        ShopOffer.brand_tier == v["brand_tier"],
        ShopOffer.condition == v["condition"],
        ShopOffer.tire_sizes.contains([v["tire_size"]]),
        ShopOffer.valid_until >= func.now(),
    )
    if exclude_id is not None:
        q = q.where(ShopOffer.id != exclude_id)
    return session.scalars(q).first()


def preview_csv(session: Session, content: str) -> list[dict]:
    """Validate every row without writing. Each result: row number, status, errors, parsed values."""
    reader = csv.DictReader(io.StringIO(content))
    missing_cols = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
    if missing_cols:
        raise ValueError("CSV is missing columns: " + ", ".join(missing_cols))
    shops = {s.slug: s for s in session.scalars(select(Shop))}
    seen: set = set()
    results = []
    for i, raw in enumerate(reader, start=2):  # row 1 is the header
        values, errors = parse_row(raw)
        shop = shops.get(values["shop_slug"])
        size_reported = any(e.startswith("Tire size") for e in errors)
        errors += [e for e in evaluate_offer(shop, values) if not (size_reported and e.startswith("Tire size"))]
        if not errors:
            key = (shop.id, values["tire_size"], values["package_type"], values["brand_tier"], values["condition"])
            if key in seen:
                errors.append("Duplicate of an earlier row in this file.")
            elif duplicate_active_offer(session, shop.id, values):
                errors.append("A live offer already exists for this shop, size, package, tier and condition.")
            seen.add(key)
        results.append({"row": i, "valid": not errors, "errors": errors, "values": values,
                        "shop_id": shop.id if shop else None, "shop_name": shop.name if shop else None})
    return results


def import_valid_rows(session: Session, results: list[dict]) -> int:
    """Create DRAFT offers for valid rows. Nothing is published here."""
    created = 0
    for r in results:
        if not r["valid"]:
            continue
        v = r["values"]
        session.add(ShopOffer(
            shop_id=r["shop_id"], package_type=v["package_type"],
            tire_count=PACKAGE_TIRE_COUNT[v["package_type"]], brand=v["brand"], brand_tier=v["brand_tier"],
            tire_type=v["tire_type"] if v["tire_type"] in ("winter", "all_season", "summer", "performance") else "unknown",
            condition=v["condition"], tire_sizes=[v["tire_size"]], price_all_in_cents=v["price_all_in_cents"],
            availability_note=v["availability_note"], status="draft",
            valid_from=start_of_day(v["valid_from_date"]), valid_until=end_of_day(v["valid_until_date"]),
            **{f: v[f] for f in INCLUDE_FIELDS},
        ))
        created += 1
    session.flush()
    return created


def publish_offer(session: Session, offer: ShopOffer) -> list[str]:
    """Re-run every rule, then activate. Returns the failure reasons (offer unchanged if any).

    The unique index uq_shop_offers_active_combo is the final guard against two concurrent publishes.
    """
    shop = session.get(Shop, offer.shop_id)
    v = offer_values(offer)
    reasons = evaluate_offer(shop, v)
    if not reasons and duplicate_active_offer(session, offer.shop_id, v, exclude_id=offer.id):
        reasons.append("A live offer already exists for this shop, size, package, tier and condition.")
    if reasons:
        return reasons
    try:
        with session.begin_nested():
            # An older copy that is still flagged active but has expired would collide with the index.
            session.execute(update(ShopOffer).where(
                ShopOffer.shop_id == offer.shop_id, ShopOffer.id != offer.id, ShopOffer.status == "active",
                ShopOffer.package_type == v["package_type"], ShopOffer.brand_tier == v["brand_tier"],
                ShopOffer.condition == v["condition"], ShopOffer.tire_sizes.contains([v["tire_size"]]),
                ShopOffer.valid_until < func.now(),
            ).values(status="inactive"))
            offer.status = "active"
            confirm(session, offer, via="admin", extend_validity=False)
            session.flush()
    except IntegrityError:
        offer.status = "draft"
        return ["A live offer already exists for this shop, size, package, tier and condition."]
    return []


MAX_PUBLIC_OFFERS = 10

# How long a shop's word on a price is worth showing. One price week: a driver reading a card on
# Saturday is looking at a price the shop stood behind in the last seven days, never a number that has
# been drifting since the summer. Confirming is one tap on the shop's own link, so the window is short
# on purpose - it is cheap to keep true and expensive to let rot.
FRESHNESS_WINDOW_DAYS = 7


def week_start(moment: Optional[datetime] = None) -> date:
    """The Monday of the price week a moment belongs to (UTC, the storage timezone)."""
    moment = moment or datetime.now(timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return (moment.astimezone(timezone.utc).date() - timedelta(days=moment.astimezone(timezone.utc).weekday()))


def week_end(moment: Optional[datetime] = None) -> datetime:
    """End of the price week: the last second of the coming Sunday, UTC."""
    return datetime.combine(week_start(moment) + timedelta(days=6), time(23, 59, 59), tzinfo=timezone.utc)


def freshness_cutoff(now: Optional[datetime] = None) -> datetime:
    return (now or datetime.now(timezone.utc)) - timedelta(days=FRESHNESS_WINDOW_DAYS)


def confirmed_stamp(offer: ShopOffer) -> Optional[datetime]:
    """When this price was last stood behind. Never-confirmed rows fall back to when they were written."""
    return offer.confirmed_at or offer.created_at


def is_fresh(offer: ShopOffer, now: Optional[datetime] = None) -> bool:
    stamp = confirmed_stamp(offer)
    return stamp is not None and stamp >= freshness_cutoff(now)


def confirm(session: Session, offer: ShopOffer, via: str, now: Optional[datetime] = None,
            extend_validity: bool = True) -> ShopOffer:
    """The shop stands behind this price for this week.

    One call is the whole "still this price" action: it stamps the confirmation, records which price
    week it belongs to, and - when the shop has not given a longer window - pushes the offer's expiry to
    the end of the week so a Monday confirmation does not lapse on Wednesday.
    """
    now = now or datetime.now(timezone.utc)
    offer.confirmed_at = now
    offer.price_week_start = week_start(now)
    offer.confirmed_via = via
    if extend_validity:
        rolling = now + timedelta(days=FRESHNESS_WINDOW_DAYS)
        target = max(week_end(now), rolling)
        if offer.valid_until is None or offer.valid_until < target:
            offer.valid_until = target
    if offer.valid_from is None:
        offer.valid_from = start_of_day(now.date())
    session.flush()
    return offer


def freshness_payload(offer: ShopOffer, now: Optional[datetime] = None) -> dict:
    """What the card and the operator both need to know about how current this price is."""
    now = now or datetime.now(timezone.utc)
    stamp = confirmed_stamp(offer)
    return {
        "status": "confirmed_this_week" if is_fresh(offer, now) else "needs_reconfirmation",
        "confirmed_at": stamp.isoformat() if stamp else None,
        "price_week_start": week_start(now).isoformat(),
        "window_days": FRESHNESS_WINDOW_DAYS,
    }


def shop_visibility_reason(shop: Shop, city: Optional[City] = None) -> Optional[str]:
    """Why none of this shop's prices can show yet, or None when they can.

    The same gates `public_offers_query` applies to the shop and its city, said as a sentence so the
    operator screen, shop portal, and import never invent different words for the same refusal. The
    capacity gate is the one that used to fail silently: a signed shop with published prices and no
    capacity set is invisible to every driver, and nothing on any screen said why.
    """
    if not shop.install_capacity_per_day or shop.install_capacity_per_day <= 0:
        return "No installs per day is set for this shop, so no price can show yet."
    if shop.status != "active":
        return f"The shop is {shop.status}, so no price can show yet."
    if city is not None and not city.public_listing_enabled:
        return f"{city.name} is not open to public listings yet — your prices are saved and ready for launch."
    return None


def has_live_price(session: Session, shop: Shop, now: Optional[datetime] = None) -> bool:
    """Does this shop own at least one price a driver could be shown right now?

    Asked of the database, not of `shop.offers`, because the caller that matters most - a shop adding
    its first price - holds a collection that was loaded *before* the insert. Iterating that collection
    said "no live price" to the one request that had just created one, so the first price was saved,
    `maybe_activate` returned False, and the shop stayed invisible until some later write happened to
    reload it. That is the silent "I put my prices up and nothing happened" this module exists to
    prevent, so the check now reads the row it can actually see.
    """
    moment = now or datetime.now(timezone.utc)
    row = session.scalar(
        select(ShopOffer.id)
        .where(
            ShopOffer.shop_id == shop.id,
            ShopOffer.status == "active",
            ShopOffer.price_all_in_cents > 0,
            ShopOffer.valid_until >= moment,
            func.coalesce(ShopOffer.confirmed_at, ShopOffer.created_at) >= freshness_cutoff(moment),
        )
        .limit(1)
    )
    return row is not None


def maybe_activate(session: Session, shop: Shop, now: Optional[datetime] = None) -> bool:
    """A shop that has done everything right becomes visible without waiting for an operator.

    The three facts that make a listing real, and no others: one fresh confirmed price, an install
    capacity above zero, and an address. Until AG-0047 the capacity gate had no default, and until now
    nothing flipped the status at all, so a shop could hold four perfect prices and be invisible with no
    screen saying why - the first week is exactly when a new shop decides whether signing was worth it.

    Deliberate limits: only `onboarding` flips (a paused or closed shop is the operator's decision), and
    demo shops never flip, because their status belongs to the scenario script and a demo city must not
    drift into looking live. `went_live_at` is written once and never rewritten.
    """
    if shop.status != "onboarding" or shop.is_demo:
        return False
    if not shop.address or not str(shop.address).strip():
        return False
    if not shop.install_capacity_per_day or shop.install_capacity_per_day <= 0:
        return False
    if not has_live_price(session, shop, now):
        return False
    shop.status = "active"
    shop.went_live_at = now or datetime.now(timezone.utc)
    session.flush()
    # The one email a shop receives without asking for it, and the only side effect in this module.
    # It is here rather than at the four call sites because this is the single place that knows the
    # flip happened; a caller that forgot would leave the shop live and silent, which is exactly the
    # state this whole slice exists to end. The send is deduped per shop, so a later repricing that
    # happens to call this again cannot re-announce a listing that is a month old.
    import emails as email_rules
    email_rules.shop_went_live(session, shop, now=shop.went_live_at)
    return True


def public_offers_query(city_slug: str, need: str, size: str, condition: Optional[str] = None,
                        max_price_cents: Optional[int] = None, shop_slug: Optional[str] = None,
                        limit: int = MAX_PUBLIC_OFFERS, tire_type: Optional[str] = None):
    """The single public visibility rule. Returns a select of ShopOffer, or None when nothing can match."""
    package = NEED_TO_PACKAGE.get(need)
    size = normalize_size(size)
    if package is None or not size:
        return None
    now = func.now()
    fresh_since = freshness_cutoff()
    q = (
        select(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(
            City.slug == city_slug.lower(),
            City.public_listing_enabled.is_(True),
            Shop.status == "active",
            Shop.install_capacity_per_day > 0,
            ShopOffer.status == "active",
            ShopOffer.package_type == package,
            ShopOffer.tire_sizes.contains([size]),
            ShopOffer.valid_from <= now,
            ShopOffer.valid_until >= now,
            ShopOffer.price_all_in_cents > 0,
            ShopOffer.brand_tier.in_(BRAND_TIERS),
            *(getattr(ShopOffer, f).is_(True) for f in INCLUDE_FIELDS),
            # The shop has stood behind this price inside the current window.
            func.coalesce(ShopOffer.confirmed_at, ShopOffer.created_at) >= fresh_since,
        )
        .options(
            joinedload(ShopOffer.shop).joinedload(Shop.city),
            joinedload(ShopOffer.shop).joinedload(Shop.subarea),
        )
        # Exact size only (filter above). Order: the shop the driver arrived from, then lowest all-in price.
        .order_by(
            case((Shop.slug == (shop_slug or "").lower(), 0), else_=1),
            ShopOffer.price_all_in_cents,
            ShopOffer.id,
        )
        .limit(max(1, min(limit, MAX_PUBLIC_OFFERS)))
    )
    if condition in ("new", "used"):
        q = q.where(ShopOffer.condition == condition)
    # A driver who names a tire type only sees that type. "unknown" (driver unsure) and an
    # unstated type apply no filter; an offer whose own type is unknown still needs an exact match.
    if tire_type in ("winter", "all_season", "summer", "performance"):
        q = q.where(ShopOffer.tire_type == tire_type)
    if max_price_cents:
        q = q.where(ShopOffer.price_all_in_cents <= max_price_cents)
    if settings.is_production():
        q = q.where(ShopOffer.is_demo.is_(False), Shop.is_demo.is_(False))
    return q


def unconfirmed_offers_count(session: Session, city_slug: str, need: str, size: str,
                             condition: Optional[str] = None,
                             max_price_cents: Optional[int] = None,
                             tire_type: Optional[str] = None) -> int:
    """How many active, non-expired offers match this search except for the 7-day weekly tap.

    Returns ONLY an integer count — never shop names or stale prices — so the driver screen can say
    honestly that local partner shops carry the size and we are confirming today's all-in price,
    instead of falsely dead-ending with "No exact match."
    """
    package = NEED_TO_PACKAGE.get(need)
    size = normalize_size(size)
    if package is None or not size:
        return 0
    now = func.now()
    fresh_since = freshness_cutoff()
    q = (
        select(func.count(ShopOffer.id))
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(
            City.slug == city_slug.lower(),
            City.public_listing_enabled.is_(True),
            Shop.status == "active",
            Shop.install_capacity_per_day > 0,
            ShopOffer.status == "active",
            ShopOffer.package_type == package,
            ShopOffer.tire_sizes.contains([size]),
            ShopOffer.valid_from <= now,
            ShopOffer.valid_until >= now,
            ShopOffer.price_all_in_cents > 0,
            ShopOffer.brand_tier.in_(BRAND_TIERS),
            *(getattr(ShopOffer, f).is_(True) for f in INCLUDE_FIELDS),
            func.coalesce(ShopOffer.confirmed_at, ShopOffer.created_at) < fresh_since,
        )
    )
    if condition in ("new", "used"):
        q = q.where(ShopOffer.condition == condition)
    if tire_type in ("winter", "all_season", "summer", "performance"):
        q = q.where(ShopOffer.tire_type == tire_type)
    if max_price_cents:
        q = q.where(ShopOffer.price_all_in_cents <= max_price_cents)
    if settings.is_production():
        q = q.where(ShopOffer.is_demo.is_(False), Shop.is_demo.is_(False))
    return int(session.scalar(q) or 0)


def stale_matching_shops(session: Session, city_id, package: str, size: str,
                         now: Optional[datetime] = None) -> list[Shop]:
    """Active opted-in shops whose matching offer for (city, package, size) only needs its weekly tap."""
    size = normalize_size(size)
    if not package or not size:
        return []
    moment = now or datetime.now(timezone.utc)
    fresh_since = freshness_cutoff(moment)
    q = (
        select(Shop)
        .join(ShopOffer, ShopOffer.shop_id == Shop.id)
        .where(
            Shop.city_id == city_id,
            Shop.status == "active",
            Shop.install_capacity_per_day > 0,
            Shop.nudge_opt_in.is_(True),
            Shop.email.is_not(None),
            ShopOffer.status == "active",
            ShopOffer.package_type == package,
            ShopOffer.tire_sizes.contains([size]),
            ShopOffer.valid_from <= moment,
            ShopOffer.valid_until >= moment,
            ShopOffer.price_all_in_cents > 0,
            func.coalesce(ShopOffer.confirmed_at, ShopOffer.created_at) < fresh_since,
        )
        .distinct()
    )
    if settings.is_production():
        q = q.where(ShopOffer.is_demo.is_(False), Shop.is_demo.is_(False))
    return list(session.scalars(q).all())


_FSA_RE = re.compile(r"^[A-Z]\d[A-Z]")


def partner_area(shop: Optional[Shop], city_name: str = "") -> str:
    """Privacy-safe neighborhood label before booking: e.g. 'Ottawa · Kanata (K2K)' or 'Hamilton (L8E)'.

    Uses only the city name, optional LocationSubarea name, and the first 3 characters of the shop's
    Canadian postal code (FSA) — never the shop's business name, street address, full postal code,
    or phone number.
    """
    city = (city_name or (shop.city.name if shop is not None and getattr(shop, "city", None) else "") or "").strip()
    subarea_obj = getattr(shop, "subarea", None) if shop is not None else None
    subarea = (getattr(subarea_obj, "name", None) or "").strip()
    raw_postal = (getattr(shop, "postal_code", None) or "") if shop is not None else ""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", str(raw_postal)).upper()
    fsa = cleaned[:3] if len(cleaned) >= 3 and _FSA_RE.match(cleaned[:3]) else ""
    place = f"{city} · {subarea}" if (city and subarea and subarea.lower() != city.lower()) else (city or subarea)
    if place and fsa:
        return f"{place} ({fsa})"
    if place:
        return place
    return fsa or "Local area"


def blind_partner_label(area: str, slot_letter: str = "") -> str:
    """The one place the driver-facing blind label is spelled.

    `slot_letter` exists only for two partners whose areas collide; it is a neutral A/B, assigned in
    price order, so it separates them without ranking them or naming either shop.
    """
    prefix = f"Verified Partner {slot_letter}" if slot_letter else "Verified Partner"
    return f"{prefix} · {area}"


def partner_area_label(shop: Optional[Shop], city_name: str = "", slot_letter: str = "") -> str:
    """Driver-facing blind partner label before booking release."""
    return blind_partner_label(partner_area(shop, city_name), slot_letter)


def differentiate_public_offers(serialized: list[dict], raw_offers: list[ShopOffer]) -> list[dict]:
    """Ensure two distinct shops sharing the same blind area label stay visibly distinct to drivers.

    Closes the same-FSA collision recorded in `docs/SHOP_VALUE_MAP.md` §4 without ever revealing a
    shop's name, street address, or full postal code. When every distinct shop already has a unique
    blind label, nothing is changed. When 2+ distinct shops share one label (e.g. same FSA or no
    postal code), each distinct shop receives a stable neutral slot letter (`Verified Partner A · ...`,
    `Verified Partner B · ...`) in deterministic price/order sequence.
    """
    if len(serialized) <= 1 or len(serialized) != len(raw_offers):
        return serialized
    # Group distinct shop_ids by their initial blind label.
    label_to_shops: dict[str, list] = {}
    for card, raw in zip(serialized, raw_offers):
        if not card.get("shop_identity_hidden"):
            continue
        label = card.get("shop_name") or ""
        bucket = label_to_shops.setdefault(label, [])
        if raw.shop_id not in bucket:
            bucket.append(raw.shop_id)

    colliding_slots: dict[tuple[str, object], str] = {}
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for label, shop_ids in label_to_shops.items():
        if len(shop_ids) < 2:
            continue
        for idx, shop_id in enumerate(shop_ids):
            letter = letters[idx] if idx < len(letters) else str(idx + 1)
            colliding_slots[(label, shop_id)] = letter

    if not colliding_slots:
        return serialized

    out = []
    for card, raw in zip(serialized, raw_offers):
        label = card.get("shop_name") or ""
        letter = colliding_slots.get((label, raw.shop_id))
        if letter and card.get("shop_identity_hidden"):
            updated = dict(card)
            area = card.get("partner_area") or partner_area(raw.shop, card.get("city_name") or "")
            updated["shop_name"] = blind_partner_label(area, letter)
            out.append(updated)
        else:
            out.append(card)
    return out


# Shop notes are free text and can contain a name, address or contact information. Only
# the exact in-product quick-note choices are suitable for publication without human review.
PUBLIC_NOTE_CHOICES = (
    '9/32" (~90% tread)', '8/32" (~80% tread)', '7/32" (~70% tread)',
    "Mounted on rims", "Matched set", "Brand new in stock", "Same-day install", "Recent DOT",
)


def public_availability_note(note: Optional[str]) -> Optional[str]:
    approved = {choice.casefold(): choice for choice in PUBLIC_NOTE_CHOICES}
    parts = [(part or "").strip().casefold() for part in (note or "").split(",")]
    # Never copy unknown fragments. The preserved phrases are shop-provided, not a new promise.
    safe = [approved[part] for part in parts if part in approved]
    return ", ".join(safe) or None


def serialize_public_offer(offer: ShopOffer, size: str, blind: bool = True,
                           has_open_bay_today: Optional[bool] = None,
                           sanitize_public: bool = True) -> dict:
    n = offer.tire_count
    city_name = offer.shop.city.name
    area = partner_area(offer.shop, city_name)
    return {
        "id": str(offer.id),
        "package_type": offer.package_type,
        "package_label": PACKAGE_LABELS[offer.package_type],
        "brand": offer.brand,
        "brand_tier": offer.brand_tier,
        "tire_type": offer.tire_type,
        "condition": offer.condition,
        "tire_size": normalize_size(size),
        "price_all_in_cents": offer.price_all_in_cents,
        "currency": offer.currency,
        "includes": [f"{n} tires", "Mounting", "Balancing", "Disposal", "Taxes"],
        # Double-blind relay gate: public marketplace cards hide the shop's name & slug until the
        # visit is booked and released with an Arrival Code. Private shop-link flyers & internal
        # lead snapshots pass blind=False.
        "shop_name": partner_area_label(offer.shop, city_name) if blind else offer.shop.name,
        "shop_slug": None if blind else offer.shop.slug,
        "partner_area": area,
        "shop_identity_hidden": bool(blind),
        "city_name": city_name,
        "availability_note": (public_availability_note(offer.availability_note)
                              if sanitize_public else offer.availability_note),
        "valid_until": offer.valid_until.date().isoformat(),
        "confirmed_at": (confirmed_stamp(offer).isoformat() if confirmed_stamp(offer) else None),
        "freshness": freshness_payload(offer),
        # Privacy-safe capacity signal: lets "Fastest appointment" prioritize shops with open bays
        # today without revealing raw capacity counts or booking totals.
        "has_open_bay_today": True if has_open_bay_today is None else bool(has_open_bay_today),
        # The shop's own pictures of the set. This is what a driver is actually choosing between.
        "photos": photo_rules.serialize_many(offer.photos or [], public_safe=sanitize_public),
    }


MAX_CITY_OFFERS = 40


def city_offers_query(city_slug: str, package_type: Optional[str] = None,
                      condition: Optional[str] = None, size: Optional[str] = None,
                      tire_type: Optional[str] = None, shop_slug: Optional[str] = None,
                      limit: int = MAX_CITY_OFFERS):
    """All live, fresh, all-in offers across a live city for the public city inventory wall.

    Applies the exact same shop, freshness, validity, all-in, and production non-demo gates as
    `public_offers_query`, without requiring the driver to know their exact size up front.
    """
    now = func.now()
    fresh_since = freshness_cutoff()
    q = (
        select(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(
            City.slug == city_slug.lower(),
            City.public_listing_enabled.is_(True),
            City.launch_status == "live",
            Shop.status == "active",
            Shop.install_capacity_per_day > 0,
            ShopOffer.status == "active",
            ShopOffer.valid_from <= now,
            ShopOffer.valid_until >= now,
            ShopOffer.price_all_in_cents > 0,
            ShopOffer.brand_tier.in_(BRAND_TIERS),
            *(getattr(ShopOffer, f).is_(True) for f in INCLUDE_FIELDS),
            func.coalesce(ShopOffer.confirmed_at, ShopOffer.created_at) >= fresh_since,
        )
        .options(
            joinedload(ShopOffer.shop).joinedload(Shop.city),
            joinedload(ShopOffer.shop).joinedload(Shop.subarea),
            joinedload(ShopOffer.photos),
        )
        .order_by(
            case((Shop.slug == (shop_slug or "").lower(), 0), else_=1),
            ShopOffer.price_all_in_cents,
            ShopOffer.id,
        )
        .limit(max(1, min(limit, MAX_CITY_OFFERS)))
    )
    if package_type in PACKAGE_TIRE_COUNT:
        q = q.where(ShopOffer.package_type == package_type)
    if condition in ("new", "used"):
        q = q.where(ShopOffer.condition == condition)
    if size:
        normalized = normalize_size(size)
        if not normalized:
            return None
        q = q.where(ShopOffer.tire_sizes.contains([normalized]))
    if tire_type in ("winter", "all_season", "summer", "performance"):
        q = q.where(ShopOffer.tire_type == tire_type)
    if settings.is_production():
        q = q.where(ShopOffer.is_demo.is_(False), Shop.is_demo.is_(False))
    return q


def serialize_city_offer(offer: ShopOffer, blind: bool = True) -> dict:
    """Serialize one offer for the city-wide inventory wall, using its primary listed size."""
    primary_size = offer.tire_sizes[0] if offer.tire_sizes else ""
    return serialize_public_offer(offer, primary_size, blind=blind)


def why_not_public(session: Session, offer: ShopOffer) -> list[str]:
    """Reasons an offer is not visible to drivers right now (empty = visible)."""
    reasons = []
    if offer.status != "active":
        reasons.append(f"Offer status is {offer.status}.")
    shop = session.get(Shop, offer.shop_id)
    reasons += evaluate_offer(shop, offer_values(offer), for_public=True)
    if shop is not None:
        city = session.get(City, shop.city_id)
        if city is None or not city.public_listing_enabled:
            reasons.append("City is not open to public listings yet.")
    now = datetime.now(timezone.utc)
    if offer.valid_from and offer.valid_from > now:
        reasons.append("Offer has not started yet.")
    if offer.valid_until and offer.valid_until < now:
        reasons.append("Offer has expired.")
    if not is_fresh(offer, now):
        reasons.append(f"The shop has not confirmed this price in the last {FRESHNESS_WINDOW_DAYS} days.")
    return reasons
