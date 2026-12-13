"""Idempotent location-directory seed.

Safe to rerun: rows are matched on their stable slug/code.
- Planning metadata (names, tiers, priorities, counts) is refreshed from seed_data.py.
- Operational state (launch_status, public_listing_enabled, launched_at, approvals,
  verification timestamps) is NEVER touched after the first insert.
- No shops, offers, prospects, leads or installs are created here.

The default command seeds the full planning directory. Use
``python seed.py --review-cities-only`` for the restricted Replit preview dataset:
Ottawa, Toronto and Hamilton only, plus the minimum non-public parent rows required
by the schema.
"""
import argparse

from datetime import datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

import seed_data as sd
from models import City, LocationSubarea, MarketGroup, ProvinceConfig

REVIEW_CITY_SLUGS = {"ottawa", "toronto", "hamilton"}


def seed_locations(session: Session) -> dict:
    provinces = {p["code"]: p for p in sd.PROVINCES}

    for p in sd.PROVINCES:
        stmt = insert(ProvinceConfig).values(country_code="CA", **p)
        session.execute(stmt.on_conflict_do_update(
            index_elements=["code"],
            set_={"name": p["name"], "default_locale": p["default_locale"],
                  "supported_locales": p["supported_locales"], "updated_at": func.now()},
        ))

    for priority, tier, name, slug, count, province, cities in sd.MARKET_GROUPS:
        stmt = insert(MarketGroup).values(
            name=name, slug=slug, tier=tier, priority_order=priority,
            planning_prospect_count=count, count_source=sd.COUNT_SOURCE,
            notes=sd.GROUP_NOTES.get(slug),
        )
        group_id = session.execute(stmt.on_conflict_do_update(
            index_elements=["slug"],
            set_={"name": name, "tier": tier, "priority_order": priority,
                  "planning_prospect_count": count, "count_source": sd.COUNT_SOURCE,
                  "updated_at": func.now()},
        ).returning(MarketGroup.id)).scalar_one()

        cfg = provinces[province]
        for order, city_name in enumerate(cities, start=1):
            stmt = insert(City).values(
                market_group_id=group_id, name=city_name, slug=sd.slugify(city_name), sort_order=order,
                province_code=province, country_code="CA", timezone=sd.TIMEZONE,
                default_locale=cfg["default_locale"], supported_locales=cfg["supported_locales"],
                launch_status="planned", public_listing_enabled=False,
            )
            session.execute(stmt.on_conflict_do_update(
                index_elements=["slug"],
                set_={"market_group_id": group_id, "name": city_name, "sort_order": order,
                      "province_code": province, "updated_at": func.now()},
            ))

    for city_slug, names in sd.SUBAREAS.items():
        city_id = session.execute(select(City.id).where(City.slug == city_slug)).scalar_one()
        for name in names:
            stmt = insert(LocationSubarea).values(city_id=city_id, name=name, slug=sd.slugify(name), aliases=[])
            session.execute(stmt.on_conflict_do_update(
                constraint="uq_location_subareas_city_slug", set_={"name": name, "updated_at": func.now()},
            ))

    session.flush()
    return location_totals(session)


def location_totals(session: Session) -> dict:
    return {
        "market_groups": session.scalar(select(func.count()).select_from(MarketGroup)),
        "cities": session.scalar(select(func.count()).select_from(City)),
        "subareas": session.scalar(select(func.count()).select_from(LocationSubarea)),
        "planning_prospects": session.scalar(select(func.coalesce(func.sum(MarketGroup.planning_prospect_count), 0))),
    }


def seed_review_cities_only(session: Session) -> None:
    """Add only the three approved public city records and required parent rows.

    The schema requires each city to reference a province and a market group. The
    parent groups use zero as the required, non-public planning-count placeholder;
    no planning figures or other cities are seeded by this path.
    """
    existing_slugs = set(session.scalars(select(City.slug)).all())
    if existing_slugs - REVIEW_CITY_SLUGS:
        raise RuntimeError(
            "Refusing the restricted seed because other city rows already exist; "
            "no existing data was changed."
        )

    session.execute(
        insert(ProvinceConfig)
        .values(
            code="ON",
            name="Ontario",
            country_code="CA",
            default_locale="en-CA",
            supported_locales=["en-CA"],
            tax_components=[],
        )
        .on_conflict_do_nothing(index_elements=["code"])
    )

    for priority, tier, name, slug, _count, province, cities in sd.MARKET_GROUPS:
        if province != "ON":
            continue
        included_cities = [
            (order, city_name)
            for order, city_name in enumerate(cities, start=1)
            if sd.slugify(city_name) in REVIEW_CITY_SLUGS
        ]
        if not included_cities:
            continue

        existing_group = session.scalars(
            select(MarketGroup).where(MarketGroup.slug == slug)
        ).one_or_none()
        if existing_group and existing_group.planning_prospect_count != 0:
            raise RuntimeError(
                "Refusing the restricted seed because a required parent group has "
                "existing planning metadata; no existing data was changed."
            )

        session.execute(
            insert(MarketGroup)
            .values(
                name=name,
                slug=slug,
                tier=tier,
                priority_order=priority,
                planning_prospect_count=0,
                count_source=None,
                notes=None,
            )
            .on_conflict_do_nothing(index_elements=["slug"])
        )
        group_id = session.scalar(
            select(MarketGroup.id).where(MarketGroup.slug == slug)
        )

        for order, city_name in included_cities:
            city_slug = sd.slugify(city_name)
            session.execute(
                insert(City)
                .values(
                    market_group_id=group_id,
                    name=city_name,
                    slug=city_slug,
                    sort_order=order,
                    province_code="ON",
                    country_code="CA",
                    timezone=sd.TIMEZONE,
                    default_locale="en-CA",
                    supported_locales=["en-CA"],
                    launch_status="onboarding" if city_slug == "ottawa" else "planned",
                    public_listing_enabled=True,
                    seo_indexable=False,
                )
                .on_conflict_do_nothing(index_elements=["slug"])
            )

    session.flush()

    cities = session.scalars(
        select(City).where(City.slug.in_(REVIEW_CITY_SLUGS))
    ).all()
    expected_statuses = {
        "ottawa": "onboarding",
        "toronto": "planned",
        "hamilton": "planned",
    }
    if len(cities) != len(REVIEW_CITY_SLUGS) or any(
        not city.public_listing_enabled
        or city.launch_status != expected_statuses[city.slug]
        or city.seo_indexable
        for city in cities
    ):
        raise RuntimeError(
            "The restricted seed did not produce the approved review-city state; "
            "the transaction must be rolled back."
        )

    subarea_count = session.scalar(select(func.count()).select_from(LocationSubarea))
    if subarea_count:
        raise RuntimeError(
            "Refusing the restricted seed because subarea rows already exist; "
            "no existing data was changed."
        )


DEMO_SHOP = {
    "slug": "abc-auto",
    "name": "ABC Auto",
    "city_slug": "ottawa",
    "status": "active",
    "is_demo": True,
    "sells_used_tires": True,
    "install_capacity_per_day": 6,
    "top_sizes": ["205/55R16", "215/60R16", "225/65R17"],
    "notes": "Demo partner for staging and Checkpoint 5/6 tests. Never a real production partner.",
}

# (brand, brand_tier, package, tire_size, tire_type, price_cents, availability)
DEMO_OFFERS = [
    ("Toyo", "semi_known", "pair", "205/55R16", "all_season", 26000, "Same-day or next-day appointment"),
    ("Bridgestone", "well_known", "pair", "205/55R16", "all_season", 34000, "Same-day or next-day appointment"),
    ("Sumitomo", "semi_known", "set_of_4", "205/55R16", "all_season", 39000, "Same-day or next-day appointment"),
    ("Goodyear", "well_known", "set_of_4", "205/55R16", "winter", 57000, "Same-day or next-day appointment"),
]

# Checkpoint 12's second city. The prices are the ones written into the roadmap, and the size is the
# same as the Ottawa demo on purpose: with size, need and tire type held equal, the only thing that can
# separate the two result sets is the city, which is what the multi-city test is meant to prove.
TORONTO_DEMO_SHOP = {
    "slug": "toronto-tire-centre",
    "name": "Toronto Tire Centre",
    "city_slug": "toronto",
    "status": "active",
    "is_demo": True,
    "sells_used_tires": True,
    "install_capacity_per_day": 6,
    "top_sizes": ["205/55R16"],
    "notes": "Demo partner for the Checkpoint 12 multi-city test. Never a real production partner.",
}

TORONTO_DEMO_OFFERS = [
    ("Sailun", "semi_known", "pair", "205/55R16", "all_season", 24000, "Same-day or next-day appointment"),
    ("Michelin", "well_known", "pair", "205/55R16", "all_season", 36000, "Same-day or next-day appointment"),
    ("Laufenn", "semi_known", "set_of_4", "205/55R16", "all_season", 42000, "Same-day or next-day appointment"),
    ("Continental", "well_known", "set_of_4", "205/55R16", "all_season", 62000, "Same-day or next-day appointment"),
]


def _seed_demo_shop(session: Session, spec: dict, offers: list) -> dict:
    """One clearly flagged demo partner and its offers. Staging only and idempotent.

    Every row carries is_demo=True, which the public query removes in production, and the all-in check
    constraint means none of these can be active unless every component is included.
    """
    import settings

    if settings.is_production():
        raise RuntimeError("Refusing to seed demo partner data outside staging or development.")

    import intake
    from models import Shop, ShopOffer

    city = session.scalars(select(City).where(City.slug == spec["city_slug"])).one_or_none()
    if city is None:
        raise RuntimeError("The demo shop's city is not seeded; run the location seed first.")

    stmt = insert(Shop).values(city_id=city.id, **{k: v for k, v in spec.items() if k != "city_slug"})
    shop_id = session.execute(stmt.on_conflict_do_update(
        index_elements=["slug"],
        set_={"name": spec["name"], "status": spec["status"], "is_demo": True,
              "sells_used_tires": spec["sells_used_tires"],
              "install_capacity_per_day": spec["install_capacity_per_day"],
              "top_sizes": spec["top_sizes"], "notes": spec["notes"],
              "updated_at": func.now()},
    ).returning(Shop.id)).scalar_one()

    for brand, tier, package, size, tire_type, price, note in offers:
        offer = session.scalars(
            select(ShopOffer).where(
                ShopOffer.shop_id == shop_id,
                ShopOffer.package_type == package,
                ShopOffer.brand == brand,
                ShopOffer.tire_sizes.contains([size]),
            )
        ).one_or_none()
        values = {
            "package_type": package,
            "tire_count": 2 if package == "pair" else 4,
            "brand": brand,
            "brand_tier": tier,
            "tire_type": tire_type,
            "condition": "new",
            "tire_sizes": [size],
            "price_all_in_cents": price,
            "status": "active",
            "includes_tires": True,
            "includes_mounting": True,
            "includes_balancing": True,
            "includes_disposal": True,
            "includes_taxes": True,
            "availability_note": note,
            # Demo offers are valid for a bounded window; the public query never shows an expired offer.
            "valid_from": datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc),
            "valid_until": datetime.combine(datetime.now(timezone.utc).date() + timedelta(days=120), time(23, 59, 59), tzinfo=timezone.utc),
            "is_demo": True,
        }
        if offer is None:
            session.add(ShopOffer(shop_id=shop_id, **values))
        else:
            for key, value in values.items():
                setattr(offer, key, value)
    session.flush()

    # A shop's link is its own credential, and the Checkpoint 12 test needs a Toronto-specific one.
    # Minted only when absent, so re-running the seed never rotates a link someone already has.
    shop = session.get(Shop, shop_id)
    minted = False
    if not shop.intake_token:
        intake.issue_token(session, shop)
        minted = True
    session.flush()
    return {"shop": spec["slug"], "offers": len(offers), "token_minted": minted}


def seed_demo_offers(session: Session) -> dict:
    """ABC Auto in Ottawa and Toronto Tire Centre in Toronto, each with four demo offers.

    Both are staging-only, idempotent and never real partners, and each holds its own intake link so
    the multi-city test can talk to one city's shop without touching the other's.
    """
    shops = [
        _seed_demo_shop(session, DEMO_SHOP, DEMO_OFFERS),
        _seed_demo_shop(session, TORONTO_DEMO_SHOP, TORONTO_DEMO_OFFERS),
    ]
    return {"shops": shops}


# A non-demo shop that exists for one reason: so a real notification can be walked end to end to the hub.
# It starts where a real shop starts - onboarding, no email, no prices - because the first thing it is meant
# to do is open its own page and fill the lines in. Its email stays blank on purpose: a blank one is what
# makes the hub's details card the first thing that has to be used.
TEST_SHOP = {
    "slug": "test-shop-hamilton",
    "name": "Test shop (Hamilton)",
    "city_slug": "hamilton",
    "status": "onboarding",
    "is_demo": False,
    "address": "1 James St N",
    "phone": "905 555 0100",
    "sells_used_tires": True,
    "install_capacity_per_day": 4,
    "nudge_opt_in": True,
    "notes": "Walkthrough shop for the hub and the reminders. Not a partner, not demo-flagged, so the "
             "nudge rules treat it the way they treat a real shop. Safe to re-run; safe to leave.",
}


def seed_test_shop(session: Session) -> dict:
    """One non-demo staging shop with a link, idempotent, and no email until the shop gives one.

    Idempotent by slug: re-running never creates a second shop and never rotates the link, because a
    rotation would silently break the link someone had been given. Rotating is the admin route's job.
    """
    import settings

    if settings.is_production():
        raise RuntimeError("Refusing to seed a walkthrough shop outside staging or development.")

    import intake
    from models import Shop

    city = session.scalars(select(City).where(City.slug == TEST_SHOP["city_slug"])).one_or_none()
    if city is None:
        raise RuntimeError("The walkthrough shop's city is not seeded; run the location seed first.")

    values = {k: v for k, v in TEST_SHOP.items() if k != "city_slug"}
    stmt = insert(Shop).values(city_id=city.id, **values)
    shop_id = session.execute(stmt.on_conflict_do_update(
        index_elements=["slug"],
        set_={"name": values["name"], "status": values["status"], "is_demo": False,
              "address": values["address"], "phone": values["phone"],
              "sells_used_tires": values["sells_used_tires"],
              "install_capacity_per_day": values["install_capacity_per_day"],
              "nudge_opt_in": values["nudge_opt_in"], "notes": values["notes"],
              "updated_at": func.now()},
    ).returning(Shop.id)).scalar_one()

    shop = session.get(Shop, shop_id)
    minted = False
    if not shop.intake_token:
        intake.issue_token(session, shop)
        minted = True
    session.flush()
    # The link is not printed: it is the shop's whole credential, and a seed usually runs somewhere its
    # output is kept. The operator copies it from Admin -> Shops, which is where a shop gets it anyway.
    return {"shop": TEST_SHOP["slug"], "token_minted": minted}


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the location directory.")
    parser.add_argument(
        "--review-cities-only",
        action="store_true",
        help="Seed only Ottawa, Toronto and Hamilton for the Replit preview.",
    )
    parser.add_argument(
        "--with-test-shop",
        action="store_true",
        help="Also seed one non-demo walkthrough shop with its own link (staging/development only).",
    )
    parser.add_argument(
        "--with-demo-offers",
        action="store_true",
        help="Also seed ABC Auto and four clearly flagged demo offers (staging/development only).",
    )
    args = parser.parse_args()

    from db import SessionLocal

    with SessionLocal() as s:
        if args.review_cities_only:
            seed_review_cities_only(s)
        else:
            totals = seed_locations(s)
        demo = seed_demo_offers(s) if args.with_demo_offers else None
        test_shop = seed_test_shop(s) if args.with_test_shop else None
        s.commit()
    if args.review_cities_only:
        print("Restricted preview city seed complete.")
    else:
        print("Seed complete:", totals)
    if demo:
        print("Demo partner seeded:", demo)
    if test_shop:
        print("Walkthrough shop seeded:", test_shop)
        print("Its link is on Admin -> Shops; it stays blank on email until the shop fills it in there.")


if __name__ == "__main__":
    main()
