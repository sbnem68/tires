"""Where the business is, market by market, and whether it has earned the next city.

The Location Directory Addendum asks for one admin view that keeps six things apart that are easy to
confuse: a planning prospect count (a supplied estimate), an imported prospect (a real row we have not
called), a contacted prospect, an active partner shop, a publishable offer, and a completed referred
install. A prospect count must never read as a partner count, so this module returns them as separate
numbers and the screen labels them separately.

The expansion gate is read-only and measured: at least five active partner shops and at least ten
completed referred installs in the most recent full calendar week. Demo rows never count. Nothing here
launches a city - the strongest thing a row can say is "awaiting Sam's approval", which is the addendum's
own sentence.
"""
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import offers as offer_rules
from models import (City, ExpansionOverride, Install, MarketGroup, Prospect, Shop, ShopOffer)

PARTNERS_REQUIRED = 5
INSTALLS_REQUIRED = 10


def _now() -> datetime:
    return datetime.now(timezone.utc)


def last_full_week(now: Optional[datetime] = None) -> date:
    """The Monday of the most recent completed calendar week.

    A "week" here is the same Monday the referral statement uses, so the gate and the money cannot
    disagree about which seven days are being measured.
    """
    today = (now or _now()).date()
    this_monday = today - timedelta(days=today.weekday())
    return this_monday - timedelta(days=7)


def _by_city(session: Session, statement) -> dict:
    return {city_id: value for city_id, value in session.execute(statement).all()}


def report(session: Session, now: Optional[datetime] = None) -> dict:
    """Every market group and city with its real counts, its launch state and its gate reading."""
    moment = now or _now()
    week = last_full_week(moment)

    groups = session.scalars(
        select(MarketGroup).order_by(MarketGroup.priority_order, MarketGroup.name)
    ).all()
    cities = session.scalars(select(City).order_by(City.sort_order, City.name)).all()

    prospects = _by_city(session, select(Prospect.city_id, func.count())
                         .group_by(Prospect.city_id))
    contacted = _by_city(session, select(Prospect.city_id, func.count())
                         .where(Prospect.contact_status != "not_contacted")
                         .group_by(Prospect.city_id))

    # An active partner is a real shop that can receive referrals. Demo shops never qualify, and neither
    # does a shop that is still onboarding.
    partners = _by_city(session, select(Shop.city_id, func.count())
                        .where(Shop.status == "active", Shop.is_demo.is_(False))
                        .group_by(Shop.city_id))

    # A publishable offer is one the public rule would show: real partner, live window, a price, the
    # includes a driver is promised, and confirmed inside the freshness window.
    publishable = _by_city(session, select(Shop.city_id, func.count(ShopOffer.id))
                           .select_from(ShopOffer)
                           .join(Shop, Shop.id == ShopOffer.shop_id)
                           .where(
                               Shop.status == "active",
                               Shop.is_demo.is_(False),
                               Shop.install_capacity_per_day > 0,
                               ShopOffer.status == "active",
                               ShopOffer.is_demo.is_(False),
                               ShopOffer.valid_from <= moment,
                               ShopOffer.valid_until >= moment,
                               ShopOffer.price_all_in_cents > 0,
                               ShopOffer.brand_tier.in_(offer_rules.BRAND_TIERS),
                               *(getattr(ShopOffer, f).is_(True) for f in offer_rules.INCLUDE_FIELDS),
                               func.coalesce(ShopOffer.confirmed_at, ShopOffer.created_at)
                               >= offer_rules.freshness_cutoff(moment),
                           )
                           .group_by(Shop.city_id))

    # Only completed referred installs count, and only in the measured week. A demo install is not a
    # business result, so it is excluded before anything is counted.
    installs = _by_city(session, select(Shop.city_id, func.count(Install.id))
                        .select_from(Install)
                        .join(Shop, Shop.id == Install.shop_id)
                        .where(Install.statement_week_start == week, Install.is_demo.is_(False))
                        .group_by(Shop.city_id))

    overrides = {}
    for override in session.scalars(select(ExpansionOverride)).all():
        overrides[override.city_id] = override

    by_group = {group.id: [] for group in groups}
    for city in cities:
        partner_count = int(partners.get(city.id, 0))
        install_count = int(installs.get(city.id, 0))
        override = overrides.get(city.id)
        met = partner_count >= PARTNERS_REQUIRED and install_count >= INSTALLS_REQUIRED
        if override is not None:
            readiness = "override"
            sentence = (f"Exception on record ({override.override_type.replace('_', ' ')}), approved by "
                        f"{override.approved_by}. The gate is not bypassed silently.")
        elif met:
            readiness = "met"
            sentence = "Expansion threshold met — awaiting Sam's approval."
        else:
            readiness = "not_met"
            missing_partners = max(0, PARTNERS_REQUIRED - partner_count)
            missing_installs = max(0, INSTALLS_REQUIRED - install_count)
            parts = []
            if missing_partners:
                parts.append(f"{missing_partners} more active partner{'s' if missing_partners != 1 else ''}")
            if missing_installs:
                parts.append(f"{missing_installs} more completed install{'s' if missing_installs != 1 else ''} in a full week")
            sentence = "Needs " + " and ".join(parts) + "."
        row = {
            "id": str(city.id),
            "name": city.name,
            "slug": city.slug,
            "province": city.province_code,
            "launch_status": city.launch_status,
            "public_listing_enabled": bool(city.public_listing_enabled),
            "launch_approved_by": city.launch_approved_by,
            "launch_approved_at": city.launch_approved_at.isoformat() if city.launch_approved_at else None,
            "imported_prospects": int(prospects.get(city.id, 0)),
            "contacted_prospects": int(contacted.get(city.id, 0)),
            "active_partners": partner_count,
            "publishable_offers": int(publishable.get(city.id, 0)),
            "installs_last_week": install_count,
            "expansion": {
                "status": readiness,
                "sentence": sentence,
                "partners_required": PARTNERS_REQUIRED,
                "installs_required": INSTALLS_REQUIRED,
            },
        }
        by_group.setdefault(city.market_group_id, []).append(row)

    group_rows = []
    for group in groups:
        rows = by_group.get(group.id, [])
        group_rows.append({
            "id": str(group.id),
            "name": group.name,
            "slug": group.slug,
            "tier": group.tier,
            "priority": group.priority_order,
            # Supplied planning estimate, never a count of shops that exist.
            "planning_prospect_count": group.planning_prospect_count,
            "count_source": group.count_source,
            "count_verified_at": group.count_verified_at.isoformat() if group.count_verified_at else None,
            "cities": rows,
            "totals": {
                "cities": len(rows),
                "imported_prospects": sum(row["imported_prospects"] for row in rows),
                "contacted_prospects": sum(row["contacted_prospects"] for row in rows),
                "active_partners": sum(row["active_partners"] for row in rows),
                "publishable_offers": sum(row["publishable_offers"] for row in rows),
                "installs_last_week": sum(row["installs_last_week"] for row in rows),
            },
        })

    return {
        "generated_at": moment.isoformat(),
        "measurement": {
            "week_start": week.isoformat(),
            "week_end": (week + timedelta(days=6)).isoformat(),
            "partners_required": PARTNERS_REQUIRED,
            "installs_required": INSTALLS_REQUIRED,
        },
        "groups": group_rows,
        "cities": sum((group["cities"] for group in group_rows), []),
    }
