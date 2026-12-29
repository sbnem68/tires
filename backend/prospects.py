"""Prospect intake (Checkpoint 8): turn a real shop list into the onboarding pipeline.

Sam's master list is a call list, not offer data: a business name, a city, an address, a phone number,
a rating and a call stage. It becomes `prospects`, never `shops` and never offers, because a shop is
only real once someone has agreed to take jobs.

The import is deliberately boring and safe:
- preview first, save second (`confirm=true`)
- every row is either valid or carries the exact reasons it was rejected
- a row that already exists for that city (same name or same phone) is reported as a duplicate and
  never silently doubled, so re-importing an updated list is safe
- an unknown city keeps the row invalid instead of inventing a city

`onboarding_summary` is the point of the whole table: prospects per city beside interest demand, so
calls go where drivers are already waiting.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

import leads as lead_rules

WORKED_STATUSES = ("contacted", "interested", "declined", "converted")
from models import City, InterestRegistration, Prospect, Shop

IMPORT_SOURCE = "Shops master list"
SOCIAL_HOSTS = {"facebook.com": "Facebook", "fb.com": "Facebook", "instagram.com": "Instagram"}
STAGE_STATUSES = (
    ("not_called", "not_contacted"),
    ("not called", "not_contacted"),
    ("new", "not_contacted"),
    ("contacted", "contacted"),
    ("called", "contacted"),
    ("follow", "contacted"),
    ("interested", "interested"),
    ("yes", "interested"),
    ("declined", "declined"),
    ("no", "declined"),
    ("converted", "converted"),
    ("signed", "converted"),
)

# Header aliases, so a list exported from anywhere can be imported without being reshaped by hand.
HEADERS = {
    "business_name": ("shop", "business name", "business_name", "name", "shop name"),
    "city": ("city",),
    "address": ("address", "street"),
    "phone": ("phone", "telephone", "phone number"),
    # A Facebook page is the only public presence for some independent shops and private sellers.
    # Treat it as their link rather than a separate field: the call list and conversion already know
    # how to carry a missing website through, and a Facebook URL is useful contact context there.
    "website": ("website", "url", "site", "facebook", "facebook page", "facebook url", "fb", "instagram"),
    "rating": ("rating",),
    "reviews": ("reviews", "review count"),
    "sells_used_tires": ("sells used tires?", "sells used tires", "used tires"),
    "stage": ("sequence stage", "stage", "status"),
}
_REQUIRED = ("business_name", "city")
_SPACE = re.compile(r"\s+")


def _key(value: str) -> str:
    return _SPACE.sub(" ", (value or "").strip().lower())


def _map_row(row: dict) -> dict:
    """Header aliases -> field names. Unknown columns are ignored rather than rejected."""
    lookup = {_key(k): v for k, v in row.items() if k}
    mapped = {}
    for field, aliases in HEADERS.items():
        for alias in aliases:
            if alias in lookup:
                mapped[field] = (lookup[alias] or "").strip()
                break
        mapped.setdefault(field, "")
    return mapped


def _status_for(stage: str) -> str:
    text = _key(stage).lstrip("0123456789 .")
    for needle, status in STAGE_STATUSES:
        if text.startswith(needle):
            return status
    return "not_contacted"


def _notes_for(values: dict) -> str:
    parts = []
    if values.get("rating"):
        reviews = values.get("reviews")
        parts.append(f"Rating {values['rating']}" + (f" ({reviews} reviews)" if reviews else ""))
    if _key(values.get("sells_used_tires", "")) in {"yes", "y", "true"}:
        parts.append("Sells used tires")
    # The listed call stage is not repeated here: contact_status already carries it.
    return ". ".join(parts)


def _social_source(value: str) -> Optional[str]:
    """The public network a link points at, when the link is a profile rather than a website.

    This is a display distinction, not an import-source rewrite: a seller found on Facebook can still
    have a provenance such as a master list, while the operator sees that the page is Facebook.
    """
    text = _key(value)
    if not text:
        return None
    host = text.split("://", 1)[-1].split("/", 1)[0].split("?", 1)[0]
    host = host.removeprefix("www.")
    for domain, label in SOCIAL_HOSTS.items():
        if host == domain or host.endswith(f".{domain}"):
            return label
    return None


def _phone(value: str) -> str:
    """Normalise a NANP number when it parses; keep what the list said when it does not."""
    raw = (value or "").strip()
    if not raw:
        return ""
    normalized = lead_rules.normalize_phone(raw)
    return lead_rules.format_phone(normalized) if normalized else raw[:32]


def _city_index(session: Session) -> dict:
    index = {}
    for city in session.scalars(select(City)).all():
        index.setdefault(_key(city.name), city)
        index.setdefault(_key(city.slug), city)
    return index


def preview(session: Session, text: str) -> list[dict]:
    """Rows -> {row, values, valid, errors, duplicate}. Never writes."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames:
        raise ValueError("The file has no header row.")
    missing = [field for field in _REQUIRED
               if not any(alias in {_key(h) for h in reader.fieldnames} for alias in HEADERS[field])]
    if missing:
        raise ValueError(f"The file is missing required column(s): {', '.join(missing)}.")

    cities = _city_index(session)
    # Existing prospects per city, keyed by name and by phone, for duplicate detection.
    existing = {}
    for prospect in session.scalars(select(Prospect)).all():
        bucket = existing.setdefault(prospect.city_id, {"names": set(), "phones": set()})
        bucket["names"].add(_key(prospect.business_name))
        if prospect.phone:
            bucket["phones"].add(_key(prospect.phone))
    seen_in_file = {}

    results = []
    for number, raw in enumerate(reader, start=1):
        values = _map_row(raw)
        errors = []
        name = _key(values["business_name"])
        if not name:
            errors.append("Business name is empty.")

        city = cities.get(_key(values["city"]))
        if not values["city"]:
            errors.append("City is empty.")
        elif city is None:
            errors.append(f"Unknown city: {values['city']}.")

        digest = (city.id if city else None, name)
        duplicate = False
        if city is not None and name:
            bucket = existing.get(city.id, {"names": set(), "phones": set()})
            phone_key = _key(_phone(values["phone"]))
            if name in bucket["names"] or (phone_key and phone_key in bucket["phones"]):
                duplicate = True
            if digest in seen_in_file:
                duplicate = True
            seen_in_file[digest] = True
            if not duplicate:
                existing.setdefault(city.id, {"names": set(), "phones": set()})["names"].add(name)
                if phone_key:
                    existing[city.id]["phones"].add(phone_key)

        results.append({
            "row": number,
            "values": {
                "business_name": values["business_name"].strip(),
                "city": city.slug if city else values["city"].strip(),
                "city_name": city.name if city else "",
                "address": values["address"].strip()[:240],
                "phone": _phone(values["phone"]),
                "website": values["website"].strip()[:300],
                "contact_status": _status_for(values["stage"]),
                "notes": _notes_for(values)[:999],
            },
            "city": city,
            "valid": not errors and not duplicate,
            "duplicate": duplicate,
            "errors": errors,
        })
    return results


def save(session: Session, results: list[dict]) -> int:
    """Persist the valid, non-duplicate rows. Returns how many were created."""
    created = 0
    for result in results:
        if not result["valid"] or result["duplicate"]:
            continue
        values = result["values"]
        session.add(Prospect(
            city_id=result["city"].id,
            business_name=values["business_name"],
            address=values["address"] or None,
            phone=values["phone"] or None,
            website=values["website"] or None,
            import_source=IMPORT_SOURCE,
            contact_status=values["contact_status"],
            notes=values["notes"] or None,
        ))
        created += 1
    return created


def serialize(prospect: Prospect, city: Optional[City]) -> dict:
    return {
        "id": str(prospect.id),
        "business_name": prospect.business_name,
        "city": city.name if city else None,
        "city_slug": city.slug if city else None,
        "city_status": city.launch_status if city else None,
        "address": prospect.address,
        "phone": prospect.phone,
        "website": prospect.website,
        "social_source": _social_source(prospect.website),
        "email": prospect.email,
        "contact_status": prospect.contact_status,
        "last_contacted_at": prospect.last_contacted_at.isoformat() if prospect.last_contacted_at else None,
        "converted_shop_id": str(prospect.converted_shop_id) if prospect.converted_shop_id else None,
        "import_source": prospect.import_source,
        "notes": prospect.notes,
    }


def onboarding_summary(session: Session) -> list[dict]:
    """Prospects and drivers per city: the order in which shops should be onboarded.

    A city with demand and no prospects is the most urgent; a city with neither is simply not started.
    """
    demand = {}
    for row in session.scalars(select(InterestRegistration)).all():
        demand[row.city_id] = demand.get(row.city_id, 0) + 1
    empty = {"total": 0, "contacted": 0, "interested": 0, "converted": 0, "declined": 0}
    counts = {}
    for prospect in session.scalars(select(Prospect)).all():
        bucket = counts.setdefault(prospect.city_id, dict(empty))
        bucket["total"] += 1
        # "contacted" is worked-at-all; the status counters below are separate so neither double counts.
        if prospect.contact_status in {"contacted", "interested", "converted", "declined"}:
            bucket["contacted"] += 1
        if prospect.contact_status == "interested":
            bucket["interested"] += 1
        elif prospect.contact_status == "converted":
            bucket["converted"] += 1
        elif prospect.contact_status == "declined":
            bucket["declined"] += 1

    rows = []
    for city in session.scalars(select(City).order_by(City.name)).all():
        bucket = counts.get(city.id, dict(empty))
        waiting = demand.get(city.id, 0)
        rows.append({
            "city": city.name,
            "city_slug": city.slug,
            "city_status": city.launch_status,
            "prospects": bucket["total"],
            "contacted": bucket["contacted"],
            "interested": bucket["interested"],
            "converted": bucket["converted"],
            "declined": bucket["declined"],
            "drivers_waiting": waiting,
            "priority": _priority(bucket["total"], bucket["converted"], waiting),
        })
    rows.sort(key=lambda row: (_PRIORITY_ORDER[row["priority"]], -row["drivers_waiting"], row["city"]))
    return rows


_PRIORITY_ORDER = {
    "demand_needs_shops": 0,
    "shops_need_calls": 1,
    "in_progress": 2,
    "ready": 3,
    "not_started": 4,
}


def _priority(prospects: int, converted: int, waiting: int) -> str:
    """One label the operator can act on, never a fake score."""
    if converted:
        return "ready"
    if prospects and waiting:
        return "in_progress"
    if prospects:
        return "shops_need_calls"
    if waiting:
        return "demand_needs_shops"
    return "not_started"


class ProspectError(ValueError):
    """A refusal the operator can read and act on."""


def slug_for(session: Session, name: str) -> str:
    """A unique, readable slug. Collisions get a numeric suffix rather than failing the conversion."""
    base = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")[:140] or "shop"
    candidate, n = base, 2
    while session.scalar(select(Shop.id).where(Shop.slug == candidate)) is not None:
        candidate = f"{base}-{n}"
        n += 1
    return candidate


def update(session: Session, prospect: Prospect, payload: dict) -> Prospect:
    """Record what happened on a call. Only the two fields an operator actually owns."""
    status = (payload.get("contact_status") or "").strip()
    if status:
        if status not in ("not_contacted", "contacted", "interested", "declined", "converted"):
            raise ProspectError(f"Unknown contact status: {status}.")
        if status == "converted" and prospect.converted_shop_id is None:
            raise ProspectError("Mark the shop as signed to record a conversion; a label alone would "
                                "claim a partner that does not exist.")
        if status == "not_contacted" and prospect.contact_status in WORKED_STATUSES:
            raise ProspectError("Work already recorded on this shop cannot be reset to not called.")
        prospect.contact_status = status
        if status != "not_contacted":
            prospect.last_contacted_at = datetime.now(timezone.utc)
    if "notes" in payload:
        prospect.notes = (payload.get("notes") or "").strip()[:999] or None
    return prospect


def convert(session: Session, prospect: Prospect, payload: dict) -> Shop:
    """A called shop said yes: create the shop record so it can be onboarded.

    The shop starts as `onboarding`, never `active` and never live, because a shop with no agreed
    offers can receive nothing. Nothing is published and no driver is contacted by this.
    """
    if prospect.converted_shop_id is not None:
        raise ProspectError("This shop is already signed.")
    name = (payload.get("name") or prospect.business_name or "").strip()[:160]
    if not name:
        raise ProspectError("A shop needs a name.")
    selling_used = "sells used tires" in (prospect.notes or "").lower()
    # How many installs a day this shop can absorb. It is the gate the public results apply
    # (`Shop.install_capacity_per_day > 0`), so a shop signed without it would be invisible to every
    # driver even after its prices were published - the exact failure this default prevents.
    capacity = payload.get("installs_per_day", 4)
    try:
        capacity = int(capacity)
    except (TypeError, ValueError):
        raise ProspectError("Installs per day must be a whole number.")
    if capacity < 0 or capacity > 50:
        raise ProspectError("Installs per day must be between 0 and 50.")
    shop = Shop(
        city_id=prospect.city_id,
        name=name,
        slug=slug_for(session, name),
        status="onboarding",
        is_demo=False,
        address=prospect.address,
        phone=prospect.phone,
        email=(payload.get("email") or prospect.email or None),
        counter_contact_name=(str(payload.get("counter_contact_name") or "").strip()[:120] or None),
        sells_used_tires=bool(payload.get("sells_used_tires", selling_used)),
        install_capacity_per_day=capacity,
        notes=f"Converted from the prospect list on {datetime.now(timezone.utc).date().isoformat()}.",
        approved_by=(payload.get("approved_by") or "operator")[:120],
        approved_at=datetime.now(timezone.utc),
    )
    session.add(shop)
    session.flush()
    # The link exists the moment the shop does. Minting stays intake's job, so the rule lives in one place.
    import intake as intake_rules
    intake_rules.issue_token(session, shop)
    prospect.converted_shop_id = shop.id
    prospect.contact_status = "converted"
    prospect.last_contacted_at = datetime.now(timezone.utc)
    return shop


def build_pitch_kit(session: Session, prospect: Prospect, days: int = 30) -> dict:
    """Build honest, ready-to-use call, email, dead-stock, and DM scripts for one prospective shop.

    Every number comes directly from real non-demo local data (`missed_demand` + CASL-opted-in
    audience counts). When a city has no requests yet, the script says so plainly instead of
    inventing fake waiting drivers. Never exposes any driver's email, phone, or name.
    """
    import audience as audience_rules
    import missed_demand as missed_demand_rules
    import notifications

    city = session.get(City, prospect.city_id)
    city_name = city.name if city else "your area"
    city_slug = city.slug if city else ""
    base = (notifications.public_app_url() or "https://tires4today.ca").rstrip("/")
    for_shops_url = f"{base}/for-shops"

    md = missed_demand_rules.report(session, days=days, city=city) if city else {"cities": []}
    gaps = md["cities"][0]["gaps"] if md.get("cities") else []
    top_gaps = gaps[:3]
    total_asked = sum(g["asked"] for g in gaps)
    sizes = [g["tire_size"] for g in top_gaps]
    vehicles: list[str] = []
    for g in top_gaps:
        for v in g.get("vehicles") or []:
            if v not in vehicles and len(vehicles) < 4:
                vehicles.append(v)

    seg = audience_rules.segments_report(session, city_slug=city_slug, days=365) if city_slug else {"totals": {}}
    opted_in_total = int((seg.get("totals") or {}).get("opted_in_drivers") or 0)
    sells_used = "sells used tires" in (prospect.notes or "").lower()
    social = _social_source(prospect.website)

    size_phrase = ", ".join(sizes)
    car_phrase = f" (cars like {', '.join(vehicles[:2])})" if vehicles else ""

    if total_asked > 0:
        demand_line_call = (
            f"We've had {total_asked} local driver{'s' if total_asked != 1 else ''} in {city_name} ask for "
            f"{size_phrase}{car_phrase} in the last {days} days with no local bay posted for it yet."
        )
        email_subject = f"{total_asked} {city_name} tire request{'s' if total_asked != 1 else ''} ({sizes[0]}) — quick check"
        email_lead = (
            f"We're getting local requests in {city_name} for {size_phrase}{car_phrase}, and I don't have "
            f"a shop posted for those sizes yet."
        )
    else:
        demand_line_call = (
            f"We're opening our founding partner slots in {city_name} — we only list 2 pairs and 2 sets "
            f"per shop, with real photos, so drivers looking locally actually find your bays."
        )
        email_subject = f"Founding partner spot in {city_name} ($0 upfront, reply with 1 photo)"
        email_lead = (
            f"I'm onboarding the first few independent tire shops in {city_name} — no monthly fee, "
            f"no listing fee, and your first 2 completed installs are $0."
        )

    optin_line = (
        f" We also have {opted_in_total} local driver{'s' if opted_in_total != 1 else ''} who explicitly "
        f"opted in to email alerts when matching sizes hit a {city_name} rack."
        if opted_in_total > 0 else ""
    )

    used_angle = (
        " Even better for used racks — oddball pairs you already took off a trade-in convert fastest."
        if sells_used else ""
    )

    call_script = (
        f"Hi, it's Sam with Tires4Today in {city_name} — I'm not calling to sell ads. "
        f"{demand_line_call}{optin_line} "
        f"It's $0 upfront, $0 monthly, and your first 2 installs are completely free — after that it's "
        f"only $35 a set or $20 a pair when a driver actually installs, and $0 forever on your own link. "
        f"Mind if I text/email you? Just reply with 1 photo of a set on your rack and your all-in price, "
        f"and I'll build your page for you to preview in 2 minutes."
    )

    email_body = "\n".join([
        f"Hi {prospect.business_name} team,",
        "",
        email_lead + optin_line,
        "",
        "Founding deal: $0 upfront, $0 monthly, first 2 completed installs free, and $0 forever when "
        "you share your own shop link. After that it's $35/set or $20/pair only after a car rolls out "
        "of your bay.",
        "",
        "Don't fill out any form — just reply with 1 photo of a pair or set on your rack plus your "
        "all-in installed price (mounting, balancing, disposal, tax). I'll set up your 4-slot showcase "
        "page so you can preview it before anything goes live." + used_angle,
        "",
        f"Or preview how it works: {for_shops_url}",
        "",
        "— Sam, Tires4Today",
    ])

    dead_stock_angle = (
        f"Skip 'marketing your whole catalog.' Pick 2 oddball pairs collecting dust in the back corner "
        f"+ 2 fast-moving sets{(' (especially ' + size_phrase + ')') if size_phrase else ''}. "
        f"One sold dead-stock set usually pays for a whole month of referral fees — and if it sits, "
        f"you pay $0."
    )

    dm_script = (
        f"Hey {prospect.business_name}! Running Tires4Today locally in {city_name}. "
        + (f"Had {total_asked} drivers ask for {size_phrase}{car_phrase} recently — " if total_asked > 0 else "")
        + "send me 1 photo of a set/pair on your rack + your all-in price and I'll build you a free "
        "page to check out. $0 upfront, first 2 installs free."
    )

    return {
        "prospect": serialize(prospect, city),
        "has_real_demand": total_asked > 0,
        "social_channel": social,
        "demand_snapshot": {
            "days": days,
            "total_unpriced_requests": total_asked,
            "top_sizes": sizes,
            "sample_vehicles": vehicles,
            "opted_in_drivers": opted_in_total,
        },
        "scripts": {
            "call_script": call_script,
            "email_subject": email_subject,
            "email_body": email_body,
            "dead_stock_angle": dead_stock_angle,
            "dm_script": dm_script,
        },
        "terms_summary": "$0 upfront · $0 monthly · First 2 installs free · $35/set · $20/pair · $0 on own link",
    }


def send_pitch_email(session: Session, prospect: Prospect, days: int = 30) -> dict:
    """Send the honest 'reply with 1 photo' teaser email to a prospective shop with an email on file."""
    import notifications
    from models import EmailMessage

    to_addr = (prospect.email or "").strip()
    if not to_addr:
        raise ProspectError("This prospect has no email address saved. Copy the call script or DM instead.")
    kit = build_pitch_kit(session, prospect, days=days)
    subject = kit["scripts"]["email_subject"]
    body = kit["scripts"]["email_body"]

    # This is commercial email, so it carries the same identification a driver's alert carries: who
    # is writing, where they are, and a way to make it stop. It is raised before anything is sent.
    import audience as audience_rules
    body = "\n".join([
        body,
        "",
        "---",
        audience_rules.mailing_address_footer(),
        "Rather not hear from us again? Reply to this email with STOP and we will not contact this "
        "address again.",
    ])

    now = datetime.now(timezone.utc)
    dedupe_key = f"prospect_pitch:{prospect.id}:{now.strftime('%Y-%m-%d')}"
    previous = session.scalar(
        select(EmailMessage).where(
            EmailMessage.kind == "prospect_pitch",
            EmailMessage.dedupe_key == dedupe_key,
        )
    )
    if previous is not None:
        # The unique (kind, dedupe_key) index means a second send today used to end in a 500. One
        # pitch a day per prospect is the intent, so say so instead of colliding with the index.
        return {
            "ok": previous.status == "sent",
            "status": "already_sent_today",
            "transport": previous.transport,
            "to": previous.to_address,
            "subject": previous.subject,
            "prospect": serialize(prospect, session.get(City, prospect.city_id)),
        }

    import emails as email_rules

    outcome = email_rules.send(
        session,
        "prospect_pitch",
        to=to_addr,
        subject=subject,
        body=body,
        dedupe_key=dedupe_key,
        now=now,
    )
    status = outcome["status"]
    if prospect.contact_status == "not_contacted":
        prospect.contact_status = "contacted"
    prospect.last_contacted_at = now
    session.flush()
    return {
        "ok": outcome["ok"],
        "status": status,
        "transport": outcome["transport"],
        "to": to_addr,
        "subject": subject,
        "prospect": serialize(prospect, session.get(City, prospect.city_id)),
    }

