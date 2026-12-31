"""The demand this marketplace could not serve, counted where it happened.

Feature 4 of the approved Admin Desk Relay Patch. The desk already knows what each shop is missing
(`admin_api._demand`, one shop at a time) and where drivers are waiting for a shop to exist
(`interest.demand_by_city`). Neither answers the question this module answers: *where are drivers asking
for tires that nobody in their city is selling right now?* That is the signal that turns a recruiting
call into a specific one - "eleven people in Hamilton asked for 225/65R17 this month and no shop there
has a live price for it" is a sentence an operator can act on, where "Hamilton has demand" is not.

Rules, and why they are rules:

1. **Two counts, never merged.** A size can be *unpriced* (no shop in the city has a live price for it
   today) without any request having been lost, and a request can be *lost* for reasons that have
   nothing to do with supply - a driver who went elsewhere, a budget that did not fit. This module
   reports both and never adds them into a single "missed" figure, because that number would be a
   guess dressed as a measurement.
2. **"Unpriced" is measured against what a driver could actually see**, not against what shops have
   told us: an offer counts only when it is active, confirmed this week, belongs to a non-demo shop,
   and that shop passes the same visibility gate the public query applies. A price behind a closed gate
   is not a price a driver can accept.
3. **The window is stated, never implied.** Every count carries the number of days it covers, so a
   quiet month cannot be read as a market with no demand.
4. **Only the product's own demand.** Leads a shop generated from its own link (`shop_organic`) are
   excluded: that driver was already standing in a shop, so counting them as demand the marketplace
   missed would be false. Demo rows are excluded for the same reason - they are not a market.
5. **Read-only.** This module writes nothing, sends nothing and counts nothing per visitor.
6. **No contact detail.** A size and a count are all that leave this route; the lead's own panel stays
   the one place a driver is read in full.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

import offers as offer_rules
from models import City, Lead, Shop, ShopOffer

DEFAULT_DAYS = 30
MAX_DAYS = 365

# The one closed status in the lead vocabulary. A request that ended here ended without an install;
# whether that was our fault is not something the status can say, and this module does not pretend it can.
LOST = "lost"

# Every status that is still somebody's work in progress.
OPEN = ("new", "matched", "quoted", "booked", "needs_operator_review")


def _now() -> datetime:
    return datetime.now(timezone.utc)


# A request for two or four tires needs a price for that package. Changeover, repair and not-sure
# requests name no package, so any live price for the size answers them.
NEED_PACKAGE = {"buy_2": "pair", "buy_4": "set_of_4"}
PACKAGE_WORDS = {"pair": "pair", "set_of_4": "set-of-4"}


def _sentence(count: int, city: str, size: str, days: int, missing=()) -> str:
    """One plain line, in the words an operator would use on the phone.

    `missing` names the packages to ask a shop for when the size is priced for the other one.
    """
    requests = "request" if count == 1 else "requests"
    what = " or ".join(PACKAGE_WORDS[p] for p in missing)
    return (f"{count} {requests} in {city} included {size} in the last {days} days "
            f"and no shop there has a live {what + ' ' if what else ''}price for it.")


def _live_packages(session: Session, city_id, now: datetime) -> dict:
    """size -> packages a driver in this city could be shown a confirmed price for right now.

    The public search's own gates, without its card limit. Unlike the city wall, that search does not
    require launch_status == live. Demo supply is never evidence of real coverage here.
    """
    eligible = session.scalars(
        select(ShopOffer).join(Shop, Shop.id == ShopOffer.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(City.id == city_id, City.public_listing_enabled.is_(True),
               Shop.is_demo.is_(False), ShopOffer.is_demo.is_(False),
               *offer_rules.sellable_gates(now, offer_rules.freshness_cutoff(now)))
    ).all()
    live: dict = {}
    for offer in eligible:
        for size in offer.tire_sizes or []:
            live.setdefault(size, set()).add(offer.package_type)
    return live


def report(session: Session, days: int = DEFAULT_DAYS, city: Optional[City] = None,
           now: Optional[datetime] = None) -> dict:
    """Where drivers asked for a size and no live price answers, city by city.

    `days` is clamped here as well as at the route, because a caller can import this module and the
    window is part of what makes the numbers honest.
    """
    moment = now or _now()
    window = max(1, min(int(days), MAX_DAYS))
    cutoff = moment - timedelta(days=window)

    query = (
        select(Lead.requested_city_id, Lead.tire_size_normalized, Lead.need_type, Lead.status,
               func.count(Lead.id))
        .where(Lead.created_at >= cutoff, Lead.created_at < moment)
        .where(Lead.is_demo.is_(False))
        .where(Lead.lead_origin == "tires4today")
        .where(Lead.tire_size_normalized.isnot(None))
        .group_by(Lead.requested_city_id, Lead.tire_size_normalized, Lead.need_type, Lead.status)
    )
    if city is not None:
        query = query.where(Lead.requested_city_id == city.id)

    rows = session.execute(query).all()

    # Non-PII vehicle examples ("2020 Ford Explorer") per city+size so recruiting calls name real cars.
    veh_query = (
        select(Lead.requested_city_id, Lead.tire_size_normalized,
               Lead.vehicle_year, Lead.vehicle_make, Lead.vehicle_model)
        .where(Lead.created_at >= cutoff, Lead.created_at < moment)
        .where(Lead.is_demo.is_(False))
        .where(Lead.lead_origin == "tires4today")
        .where(Lead.tire_size_normalized.isnot(None))
        .order_by(Lead.created_at.desc())
        .limit(500)
    )
    if city is not None:
        veh_query = veh_query.where(Lead.requested_city_id == city.id)
    vehicle_examples: dict = {}
    for c_id, sz, yr, mk, md in session.execute(veh_query).all():
        label = " ".join(p for p in (str(yr) if yr else "", mk or "", md or "") if p).strip()
        if not label:
            continue
        bucket = vehicle_examples.setdefault((c_id, sz), [])
        if label not in bucket and len(bucket) < 4:
            bucket.append(label)

    import audience as audience_rules

    # city_id -> size -> counts. Built in Python because the shape the screen needs is per size per
    # city, and one grouped read is cheaper than a query per size.
    by_city: dict = {}
    for city_id, size, need, status, count in rows:
        needs = by_city.setdefault(city_id, {}).setdefault(size, {})
        cell = needs.setdefault(NEED_PACKAGE.get(need), {"asked": 0, "lost": 0, "open": 0, "installs": 0})
        cell["asked"] += count
        if status == LOST:
            cell["lost"] += count
        elif status == "completed":
            cell["installs"] += count
        elif status in OPEN:
            cell["open"] += count

    cities = {row.id: row for row in session.scalars(select(City)).all()}
    result = []
    for city_id, sizes in by_city.items():
        record = cities.get(city_id)
        if record is None:
            continue
        live = _live_packages(session, city_id, moment)
        # One grouped read for every size this city is missing, not a query per gap row.
        waitlist = audience_rules.opted_in_counts_for_sizes(session, city_id, sizes.keys())
        gaps = []
        for size, needs in sizes.items():
            priced = live.get(size, set())
            # Keep only the requests nothing on sale answers.
            unmet = {package: cell for package, cell in needs.items()
                     if (package not in priced if package else not priced)}
            if not unmet:
                continue
            gaps.append({
                "tire_size": size,
                **{key: sum(cell[key] for cell in unmet.values())
                   for key in ("asked", "lost", "open", "installs")},
                # Empty when the size has no live price at all.
                "missing_packages": sorted(p for p in unmet if p) if priced else [],
                "vehicles": vehicle_examples.get((city_id, size), []),
                "opted_in_waitlist": waitlist.get(size, 0),
            })
        if not gaps:
            continue
        gaps.sort(key=lambda gap: (-gap["asked"], gap["tire_size"]))
        result.append({
            "city": record.name,
            "city_slug": record.slug,
            "city_status": record.launch_status,
            **{key: sum(cell[key] for needs in sizes.values() for cell in needs.values())
               for key in ("asked", "lost", "open", "installs")},
            "priced_sizes": len(sizes) - len(gaps),
            "unpriced_sizes": len(gaps),
            "gaps": gaps,
        })

    # The city with the most drivers waiting on a size nobody sells comes first: that is the call to make.
    result.sort(key=lambda row: (-max(gap["asked"] for gap in row["gaps"]), row["city"] or ""))

    top = None
    if result:
        best = result[0]
        lead_gap = best["gaps"][0]
        top = {"city": best["city"], "tire_size": best["gaps"][0]["tire_size"],
               "drivers": best["gaps"][0]["asked"]}

    return {
        "days": window,
        "generated_at": moment.isoformat(),
        "cities": result,
        "totals": {
            "cities": len(result),
            "unpriced_sizes": sum(row["unpriced_sizes"] for row in result),
            "asked": sum(row["asked"] for row in result),
            "lost": sum(row["lost"] for row in result),
            "open": sum(row["open"] for row in result),
        },
        "top": top,
        "sentence": _sentence(top["drivers"], top["city"], top["tire_size"], window,
                              lead_gap["missing_packages"]) if top else None,
    }
