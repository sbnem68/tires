"""Self-driven shop onboarding for any geographical location.

Any independent tire shop — whether in a live city, a coming-soon city, or a city we have not
opened yet — can request onboarding directly from `/for-shops`.

Rules this module keeps:
1. **No geographic dead end.** `city_name` and `region` are always accepted as plain text. If the
   city already exists in `cities`, `city_id` is linked automatically; if it does not, the
   application still saves cleanly with `city_id = NULL` so the desk can open or assign the market.
2. **Idempotent.** Submitting the same shop name and email twice returns the existing application
   instead of doubling it in the operator queue.
3. **Zero invented demand.** When a city already exists in `cities`, the confirmation returns the
   real unmatched local driver feelers from `missed_demand.report`. When a city is new or has zero
   unmatched requests, it returns an honest empty snapshot — never a placeholder count.
4. **One-click operator approval.** Approving an application creates a real `Shop` row (still in
   `onboarding` status until the shop puts up its first price), mints its private `/shop/{token}/start`
   link, and sends `emails.shop_welcome`.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

import emails
import intake
import leads as lead_rules
import missed_demand
import prospects as prospect_rules
from models import City, InterestRegistration, MarketGroup, ProvinceConfig, Shop, ShopApplication

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
_SPACE = re.compile(r"\s+")
_SLUG_BAD = re.compile(r"[^a-z0-9]+")

# Minimal region defaults so auto-provisioned planned cities always carry a valid timezone & locale.
_REGION_DEFAULTS = {
    "ON": ("Ontario", "CA", "America/Toronto", "en-CA"),
    "QC": ("Quebec", "CA", "America/Toronto", "fr-CA"),
    "BC": ("British Columbia", "CA", "America/Vancouver", "en-CA"),
    "AB": ("Alberta", "CA", "America/Edmonton", "en-CA"),
    "MB": ("Manitoba", "CA", "America/Winnipeg", "en-CA"),
    "SK": ("Saskatchewan", "CA", "America/Regina", "en-CA"),
    "NS": ("Nova Scotia", "CA", "America/Halifax", "en-CA"),
    "NB": ("New Brunswick", "CA", "America/Moncton", "en-CA"),
    "NL": ("Newfoundland and Labrador", "CA", "America/St_Johns", "en-CA"),
    "PE": ("Prince Edward Island", "CA", "America/Halifax", "en-CA"),
    "NY": ("New York", "US", "America/New_York", "en-US"),
    "CA": ("California", "US", "America/Los_Angeles", "en-US"),
    "TX": ("Texas", "US", "America/Chicago", "en-US"),
    "FL": ("Florida", "US", "America/New_York", "en-US"),
    "IL": ("Illinois", "US", "America/Chicago", "en-US"),
    "WA": ("Washington", "US", "America/Los_Angeles", "en-US"),
    "MI": ("Michigan", "US", "America/Detroit", "en-US"),
    "OH": ("Ohio", "US", "America/New_York", "en-US"),
}
_REGION_NAME_TO_CODE = {v[0].lower(): k for k, v in _REGION_DEFAULTS.items()}


def _slugify(value: str) -> str:
    slug = _SLUG_BAD.sub("-", (value or "").strip().lower()).strip("-")
    return (slug or "market")[:100]


def _ensure_planned_city(session: Session, city_name: str, region: Optional[str]) -> City:
    """Provision a hidden (`planned`, non-public) City so any geography can be onboarded in one click.

    The new city stays invisible on `/api/public/locations` (`public_listing_enabled=False`) until
    the operator explicitly launches it, preserving the launch-gate and public-locations guarantees.
    """
    raw_region = _clean(region, 80)
    code = _REGION_NAME_TO_CODE.get(raw_region.lower()) or raw_region.upper()
    if code not in _REGION_DEFAULTS:
        raise ShopApplyError("Confirm a supported province or state before creating this market; "
                             "do not guess its time zone.", 409)
    prov_name, country, tz, locale = _REGION_DEFAULTS[code]
    province = session.get(ProvinceConfig, code)
    if province is None:
        province = ProvinceConfig(
            code=code,
            name=prov_name[:80],
            country_code=country,
            default_locale=locale,
            supported_locales=[locale],
        )
        session.add(province)
        session.flush()

    group = session.scalar(select(MarketGroup).where(MarketGroup.slug == "inbound-expansion"))
    if group is None:
        max_order = session.scalar(select(func.max(MarketGroup.priority_order))) or 0
        group = MarketGroup(
            name="Inbound expansion",
            slug="inbound-expansion",
            tier=4,
            priority_order=int(max_order) + 1,
            planning_prospect_count=0,
            notes="Auto-created for inbound shop applications from new cities.",
        )
        session.add(group)
        session.flush()

    base_slug = _slugify(city_name)
    slug = base_slug
    if session.scalar(select(City.id).where(City.slug == slug)) is not None:
        slug = _slugify(f"{city_name}-{code}")
    suffix = 2
    while session.scalar(select(City.id).where(City.slug == slug)) is not None:
        slug = f"{base_slug[:90]}-{suffix}"
        suffix += 1

    city = City(
        market_group_id=group.id,
        name=city_name[:120],
        slug=slug,
        sort_order=999,
        province_code=province.code,
        country_code=province.country_code,
        timezone=tz,
        default_locale=province.default_locale,
        supported_locales=list(province.supported_locales or [locale]),
        launch_status="planned",
        public_listing_enabled=False,
        seo_indexable=False,
    )
    session.add(city)
    session.flush()
    return city


class ShopApplyValidationError(Exception):
    def __init__(self, problems: dict[str, str]):
        super().__init__("Invalid shop application")
        self.problems = problems


class ShopApplyError(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _clean(value, limit: int = 200) -> str:
    return ("" if value is None else str(value)).strip()[:limit]


def _key(value: str) -> str:
    return _SPACE.sub(" ", (value or "").strip().lower())


def _match_city(session: Session, city_name: str, city_slug: str = "", region: str = "") -> Optional[City]:
    """Never resolve an ambiguous name to the first city in database order."""
    slug_key, name_key = _key(city_slug), _key(city_name)
    region_key = _REGION_NAME_TO_CODE.get(_key(region)) or (region or "").strip().upper()
    matches = [city for city in session.scalars(select(City)).all()
               if ((slug_key and _key(city.slug) == slug_key) or
                   (not slug_key and name_key and (_key(city.name) == name_key or _key(city.slug) == name_key)))
               and (not region_key or (city.province_code or "").upper() == region_key)]
    return matches[0] if len(matches) == 1 else None


def local_demand_snapshot(session: Session, city: Optional[City], days: int = 30) -> dict:
    """Real unmatched local driver feelers (plus coming-soon waitlist signups) for this city."""
    if city is None:
        return {
            "days": days,
            "city": None,
            "city_status": "new_area",
            "total_asked": 0,
            "waitlist_drivers": 0,
            "sizes": [],
        }
    waitlist = int(session.scalar(
        select(func.count(InterestRegistration.id)).where(InterestRegistration.city_id == city.id)
    ) or 0)
    report = missed_demand.report(session, days=days, city=city)
    rows = report.get("cities") or []
    if not rows:
        return {
            "days": report["days"],
            "city": city.name,
            "city_status": city.launch_status,
            "total_asked": 0,
            "waitlist_drivers": waitlist,
            "sizes": [],
        }
    entry = rows[0]
    gaps = [
        {"tire_size": g["tire_size"], "asked": g["asked"], "open": g["open"]}
        for g in (entry.get("gaps") or [])[:8]
    ]
    return {
        "days": report["days"],
        "city": city.name,
        "city_status": city.launch_status,
        "total_asked": sum(g["asked"] for g in gaps),
        "waitlist_drivers": waitlist,
        "sizes": gaps,
    }


def submit_application(session: Session, body: dict) -> tuple[ShopApplication, bool, dict]:
    """Validate and record a self-driven shop onboarding request. Works for any city/region."""
    body = body if isinstance(body, dict) else {}
    problems: dict[str, str] = {}

    business_name = _clean(body.get("business_name"), 200)
    if len(business_name) < 2:
        problems["business_name"] = "Enter your shop name."

    contact_name = _clean(body.get("contact_name"), 120) or None

    email = _clean(body.get("email"), 200).lower()
    if not email or not _EMAIL_RE.match(email):
        problems["email"] = "Enter a valid email address so we can send your private shop link."

    raw_phone = _clean(body.get("phone"), 32)
    phone: Optional[str] = None
    if raw_phone:
        normalized = lead_rules.normalize_phone(raw_phone)
        digits = "".join(c for c in raw_phone if c.isdigit())
        if len(digits) < 10:
            problems["phone"] = "Enter a 10-digit phone number, or leave it blank for now."
        else:
            phone = lead_rules.format_phone(normalized) if normalized else raw_phone

    city_name = _clean(body.get("city_name") or body.get("city"), 120)
    city_slug = _clean(body.get("city_slug"), 120)
    if len(city_name) < 2:
        problems["city_name"] = "Enter your city or town."

    region = _clean(body.get("region") or body.get("province"), 80) or None
    address = _clean(body.get("address"), 240) or None
    sells_used_tires = bool(body.get("sells_used_tires", False))
    sample_inventory = _clean(body.get("sample_inventory"), 800) or None

    raw_cap = body.get("install_capacity_per_day")
    capacity: Optional[int] = None
    if raw_cap not in (None, ""):
        try:
            capacity = int(raw_cap)
        except (TypeError, ValueError):
            problems["install_capacity_per_day"] = "Installs per day must be a whole number."
        else:
            if capacity < 0 or capacity > 50:
                problems["install_capacity_per_day"] = "Installs per day must be between 0 and 50."

    if problems:
        raise ShopApplyValidationError(problems)

    city = _match_city(session, city_name, city_slug, region or "")
    resolved_city_name = city.name if city else city_name
    resolved_region = region or (city.province_code if city else None)

    duplicate_query = (select(ShopApplication)
        .where(func.lower(ShopApplication.email) == email)
        .where(func.lower(ShopApplication.business_name) == business_name.lower())
        .where(func.lower(ShopApplication.city_name) == resolved_city_name.lower())
        .where(ShopApplication.status.in_(("pending", "approved"))))
    # An omitted address cannot tell a branch from a repeated submit, so it keeps the idempotent retry
    # path. A supplied address is a branch signal: a different non-empty address is a second location,
    # not a duplicate. A blank stored address still matches, because adding a detail to the same
    # application is not a new shop.
    if address:
        duplicate_query = duplicate_query.where(or_(
            func.coalesce(func.trim(ShopApplication.address), "") == "",
            func.lower(func.trim(ShopApplication.address)) == address.strip().lower(),
        ))
    if resolved_region:
        code = _REGION_NAME_TO_CODE.get(_key(resolved_region)) or resolved_region.upper()
        aliases = {_key(resolved_region), _key(code)}
        if code in _REGION_DEFAULTS:
            aliases.add(_key(_REGION_DEFAULTS[code][0]))
        duplicate_query = duplicate_query.where(func.lower(func.coalesce(ShopApplication.region, "")).in_(aliases))
    existing = session.scalar(duplicate_query.order_by(ShopApplication.created_at.desc()).limit(1))
    if existing is not None:
        matched_city = session.get(City, existing.city_id) if existing.city_id else city
        return existing, False, local_demand_snapshot(session, matched_city)

    application = ShopApplication(
        city_id=city.id if city else None,
        business_name=business_name,
        contact_name=contact_name,
        email=email,
        phone=phone,
        address=address,
        city_name=resolved_city_name,
        region=resolved_region,
        sells_used_tires=sells_used_tires,
        install_capacity_per_day=capacity,
        sample_inventory=sample_inventory,
        status="pending",
    )
    session.add(application)
    session.flush()
    return application, True, local_demand_snapshot(session, city)


def notify(session: Session, application: ShopApplication, demand: dict) -> dict:
    """Send confirmation to the shop and alert the desk. Never loses the application if mail is off."""
    shop_msg = emails.shop_application_received(session, application, demand)
    desk_msgs = emails.admin_shop_application_alert(session, application)
    return {"shop_email": shop_msg, "desk_alerts": len(desk_msgs)}


def serialize(application: ShopApplication, city: Optional[City] = None) -> dict:
    return {
        "id": str(application.id),
        "reference": str(application.id)[:8].upper(),
        "business_name": application.business_name,
        "contact_name": application.contact_name,
        "email": application.email,
        "phone": application.phone,
        "address": application.address,
        "city_name": application.city_name,
        "region": application.region,
        "city_id": str(application.city_id) if application.city_id else None,
        "city_matched": bool(application.city_id),
        "city_slug": city.slug if city else None,
        "city_status": city.launch_status if city else "new_area",
        "sells_used_tires": bool(application.sells_used_tires),
        "install_capacity_per_day": application.install_capacity_per_day,
        "sample_inventory": application.sample_inventory,
        "status": application.status,
        "converted_shop_id": str(application.converted_shop_id) if application.converted_shop_id else None,
        "notes": application.notes,
        "created_at": application.created_at.isoformat() if application.created_at else None,
    }


def list_applications(session: Session, status: Optional[str] = None, limit: int = 100,
                      offset: int = 0, order: str = "newest") -> list[dict]:
    # `offset` and `order` exist because a queue read newest-first serves the least-patient applicant
    # first and a fixed page makes the oldest applications unreachable past 200. Oldest-first is now
    # available for the desk's default view, and offset lets a caller page past the first slice.
    direction = ShopApplication.created_at.asc() if order == "oldest" else ShopApplication.created_at.desc()
    query = select(ShopApplication).order_by(direction).offset(max(0, offset)).limit(min(limit, 200))
    if status:
        query = query.where(ShopApplication.status == status)
    rows = list(session.scalars(query).all())
    cities = {c.id: c for c in session.scalars(select(City)).all()}
    return [serialize(row, cities.get(row.city_id)) for row in rows]


def count_applications(session: Session, status: Optional[str] = None) -> int:
    """The real queue size, counted from the table rather than summed from one page of results."""
    stmt = select(func.count()).select_from(ShopApplication)
    if status:
        stmt = stmt.where(ShopApplication.status == status)
    return int(session.scalar(stmt) or 0)


def approve(session: Session, application_id: UUID, body: Optional[dict] = None,
            actor: str = "operator") -> dict:
    """Turn an inbound shop application into an onboarding Shop, mint its link, and send welcome mail."""
    body = body if isinstance(body, dict) else {}
    app = session.scalar(select(ShopApplication).where(ShopApplication.id == application_id).with_for_update())
    if app is None:
        raise ShopApplyError("Shop application not found.", 404)
    if app.converted_shop_id is not None or app.status != "pending":
        raise ShopApplyError("Only a pending shop application can be approved.", 409)

    city: Optional[City] = None
    city_created = False
    requested_slug = _clean(body.get("city_slug"), 120).lower()
    if requested_slug:
        city = session.scalar(select(City).where(City.slug == requested_slug))
        if city is None:
            raise ShopApplyError(f"Unknown city slug: {requested_slug}.", 422)
    elif app.city_id:
        city = session.get(City, app.city_id)
        region_code = _REGION_NAME_TO_CODE.get(_key(app.region or "")) or (app.region or "").strip().upper()
        if city and region_code and (city.province_code or "").upper() != region_code:
            raise ShopApplyError("The stored city and region do not agree. Select the correct city explicitly.", 409)
    else:
        city = _match_city(session, app.city_name, region=app.region or "")
        same_name = [c for c in session.scalars(select(City)).all() if _key(c.name) == _key(app.city_name)]
        if city is None and same_name and not app.region:
            raise ShopApplyError("This city name needs a province or state. Select the correct city explicitly.", 409)
        if city is None and len([c for c in same_name if (c.province_code or "").upper() ==
                                  (_REGION_NAME_TO_CODE.get(_key(app.region or "")) or (app.region or "").upper())]) > 1:
            raise ShopApplyError("More than one market matches. Select the correct city explicitly.", 409)

    if city is None:
        city = _ensure_planned_city(session, app.city_name, app.region)
        city_created = True

    capacity = body.get("installs_per_day", app.install_capacity_per_day)
    if capacity is None or capacity == "":
        capacity = 0  # Unknown capacity is not permission to book bays.
    try:
        capacity = int(capacity)
    except (TypeError, ValueError):
        raise ShopApplyError("Installs per day must be a whole number.", 422)
    if capacity < 0 or capacity > 50:
        raise ShopApplyError("Installs per day must be between 0 and 50.", 422)

    notes_parts = [f"Self-onboarded from /for-shops on {datetime.now(timezone.utc).date().isoformat()}."]
    if app.sample_inventory:
        notes_parts.append(f"Initial rack notes: {app.sample_inventory}")
    shop = Shop(
        city_id=city.id,
        name=app.business_name[:160],
        slug=prospect_rules.slug_for(session, app.business_name),
        status="onboarding",
        is_demo=False,
        address=app.address,
        phone=app.phone,
        email=app.email,
        counter_contact_name=app.contact_name,
        sells_used_tires=bool(body.get("sells_used_tires", app.sells_used_tires)),
        install_capacity_per_day=capacity,
        notes=" ".join(notes_parts),
        approved_by=(actor or "operator")[:120],
        approved_at=datetime.now(timezone.utc),
    )
    session.add(shop)
    session.flush()

    token = intake.issue_token(session, shop)
    app.city_id = city.id
    app.converted_shop_id = shop.id
    app.status = "approved"
    session.flush()

    welcome = emails.shop_welcome(session, shop)
    return {
        "application": serialize(app, city),
        "city_created": city_created,
        "shop": {
            "id": str(shop.id),
            "name": shop.name,
            "slug": shop.slug,
            "city": city.name,
            "city_slug": city.slug,
            "status": shop.status,
            "intake_token": token,
            "intake_url": intake.intake_url_for_token(token),
            "start_url": intake.intake_url_for_token(token, "/start"),
        },
        "welcome_email": welcome,
    }


def decline(session: Session, application_id: UUID, notes: Optional[str] = None) -> dict:
    app = session.get(ShopApplication, application_id)
    if app is None:
        raise ShopApplyError("Shop application not found.", 404)
    if app.converted_shop_id is not None:
        raise ShopApplyError("An approved shop application cannot be declined.", 409)
    app.status = "declined"
    if notes is not None:
        app.notes = _clean(notes, 999) or None
    session.flush()
    city = session.get(City, app.city_id) if app.city_id else None
    # A decline that says nothing is a permanent loss: the confirmation promised a person would review
    # and send a link, so silence can only read as being ignored. The operator's reason was already being
    # typed and stored where the shop could never see it; this sends it.
    declined_email = emails.shop_application_declined(session, app)
    return {"application": serialize(app, city), "declined_email": declined_email}
