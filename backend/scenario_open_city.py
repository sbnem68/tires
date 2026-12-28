"""Staging scenario: open a city and give the driver two shops to choose between.

This is not a seed and not a migration. It is a small, explicit, staging-only tool for running the
driver journey end to end before any real partner has signed:

    python scenario_open_city.py --city hamilton --demo
    python scenario_open_city.py --city hamilton --shops-file shops_master.csv

What it does, in this order:

1. Refuses to run unless ``APP_ENV`` is staging or development. Demo partner data never touches
   production (`AGENTS.md`).
2. Opens the city: ``launch_status = 'live'`` and ``public_listing_enabled = True``. Indexing stays off,
   because opening a city to drivers and opening it to Google are separate decisions.
3. Turns up to N rows of Sam's master list for that city into shops with ``is_demo = True`` and
   ``status = 'active'``, plus offers at one common size, so a driver reaching the prices step sees
   real choices rather than one. Every shop quotes both a pair and a set of four, because a driver who
   asks for two tires and a driver who asks for four are two different journeys and the walkthrough has
   to be able to run both.

With ``--demo`` it uses the built-in pair instead of the private list, so the journey can be walked in
a fresh environment. Both shops and all their offers are flagged demo and are removed from every public
query in production by `offers.public_offers_query`.

It writes no prospects, no leads, no quotes and no installs, and it never messages anyone.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import offers as offer_rules
import photos as photo_rules
import settings
from models import City, Shop, ShopOffer
from prospects import HEADERS

# How many pictures each demo offer carries. Three is the floor an offer needs to look credible, and
# it is enough to prove the strip, the enlarged view and the quote page all work.
DEMO_PHOTOS = 3

# Real photographs, one folder per tire set; each folder's IMAGE_LOG.md says where they came from. An
# offer may only name a folder whose brand, size and condition match the tires in the pictures. Every
# other demo offer keeps the drawn stand-in.
PHOTO_ROOT = Path(__file__).resolve().parent / "demo_photos"

# A common pair/set size, so both shops can be compared at the same size in the wizard.
DEFAULT_SIZE = "225/65R17"
SECOND_SIZE = "205/55R16"

# Used only with --demo. Deliberately not the name of a real business: this pair exists to prove the
# journey, and calling it anything real would put a real shop's name on invented prices.
# Prices are per package, in cents, and the pair is deliberately not half the set: mounting and
# balancing are charged twice, so two tires cost more per tire than four. A driver comparing the two
# numbers is seeing the real trade-off rather than a made-up one.
DEMO_SHOPS = [
    {"name": "Demo Hamilton Tire North", "slug": "demo-hamilton-tire-north",
     "address": "100 Demo Road", "phone": "+19055550101", "sells_used_tires": False,
     "offers": [
         {"brand": "Toyo", "tier": "semi_known", "condition": "new",
          "prices": {"set_of_4": 24900, "pair": 13800}},
         {"brand": "Michelin", "tier": "well_known", "condition": "new",
          "prices": {"set_of_4": 41800, "pair": 22900}},
     ]},
    {"name": "Demo Hamilton Tire South", "slug": "demo-hamilton-tire-south",
     "address": "200 Demo Street", "phone": "+19055550102", "sells_used_tires": True,
     "offers": [
         {"brand": "Kumho", "tier": "semi_known", "condition": "new",
          "prices": {"set_of_4": 23200, "pair": 12800}},
         # The one set we hold real photographs of, so it is listed as what the pictures show:
         # EfficientGrip Performance, a used summer tire, in the single size on its sidewall.
         {"brand": "Goodyear", "tier": "well_known", "condition": "used", "tire_type": "summer",
          "sizes": ["225/55R17"], "photos": "goodyear-efficientgrip-performance-225-55r17",
          "prices": {"set_of_4": 19800, "pair": 10900}},
         # One used set, so the "Any (New / Used)" default on the tire step has something to show and
         # the used-tires labelling is exercised rather than assumed.
         {"brand": "Kumho", "tier": "semi_known", "condition": "used",
          "prices": {"set_of_4": 14800, "pair": 8200}},
     ]},
]

# The two packages a driver can be quoted, with the tire count each one covers and the small price
# step between the first size and the second.
DEMO_PACKAGES = [("set_of_4", 4, 1500), ("pair", 2, 800)]


class ScenarioError(RuntimeError):
    """A refusal the operator should read, not a stack trace."""


def _read_rows(csv_text: str, city_name: str) -> list[dict]:
    """Rows from the master list for one city, using the same header aliases as the prospect import."""
    import csv
    import io

    reader = csv.DictReader(io.StringIO(csv_text))
    aliases = {field: keys for field, keys in HEADERS.items()}
    rows = []
    for raw in reader:
        row = {}
        for field, keys in aliases.items():
            for key in keys:
                for actual, value in raw.items():
                    if actual and actual.strip().lower() == key:
                        row[field] = (value or "").strip()
                        break
                if field in row:
                    break
        if (row.get("city") or "").lower() != city_name.lower():
            continue
        if not (row.get("business_name") or ""):
            continue
        rows.append(row)
    return rows


def _slugify(name: str, city_slug: str) -> str:
    import re

    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:120]
    return f"{base}-{city_slug}"[:160]


# The approval a walkthrough records. The database refuses a live city without one, and that guard is
# kept: this label says plainly that the launch is a staging scenario, so nobody reading the row later
# mistakes it for a real launch decision.
APPROVAL_LABEL = "Staging scenario (demo walkthrough, not a production launch)"


def open_city(session: Session, city_slug: str) -> City:
    """Make the city live for drivers. Idempotent; indexing is deliberately left alone.

    `ck_cities_live_requires_approval` means a live city must name who approved it and when. The
    scenario writes its own label rather than a person's name: the row then tells the truth about
    where the launch came from.
    """
    city = session.scalars(select(City).where(City.slug == city_slug.lower())).one_or_none()
    if city is None:
        raise ScenarioError(f"No city with slug '{city_slug}'. Seed the directory first.")
    now = datetime.now(timezone.utc)
    city.launch_status = "live"
    city.public_listing_enabled = True
    city.launched_at = city.launched_at or now
    city.launch_approved_by = city.launch_approved_by or APPROVAL_LABEL
    city.launch_approved_at = city.launch_approved_at or now
    city.seo_indexable = False
    session.flush()
    return city


def _offer_values(shop_id, brand: str, tier: str, price: int, size: str,
                  package: str = "set_of_4", tire_count: int = 4,
                  condition: str = "new", tire_type: str = "all_season") -> dict:
    now = datetime.now(timezone.utc)
    today = now.date()
    return {
        "shop_id": shop_id,
        "package_type": package,
        "tire_count": tire_count,
        "brand": brand,
        "brand_tier": tier,
        "tire_type": tire_type,
        "condition": condition,
        "tire_sizes": [size],
        "price_all_in_cents": price,
        "status": "active",
        "includes_tires": True,
        "includes_mounting": True,
        "includes_balancing": True,
        "includes_disposal": True,
        "includes_taxes": True,
        "availability_note": "Scenario data for a staging walkthrough",
        "valid_from": datetime.combine(today, time.min, tzinfo=timezone.utc),
        "valid_until": datetime.combine(today + timedelta(days=120), time(23, 59, 59),
                                       tzinfo=timezone.utc),
        # Refresh weekly freshness on every staging boot so demo offers never decay into
        # "No exact match" after 7 days. Uses 'admin' (allowed by DB confirmed_via check).
        "confirmed_at": now,
        "price_week_start": offer_rules.week_start(now),
        "confirmed_via": "admin",
        "is_demo": True,
    }


def demo_photo(brand: str, size: str, index: int) -> bytes:
    """One stand-in photograph, drawn rather than downloaded.

    It has to be a real JPEG that Pillow can decode, because the same code path a shop's upload takes
    runs on these: the walkthrough then exercises the picture rules instead of bypassing them. Each one
    differs in tread pattern, colour and the words on it, so no two share a digest and the strip is
    visibly a set of three pictures rather than the same one three times.
    """
    import io
    from PIL import Image, ImageDraw, ImageFont

    width, height = 900, 675
    tread = (["#3f3f46", "#27272a", "#52525b"])[index % 3]
    img = Image.new("RGB", (width, height), "#e7e5e4")
    draw = ImageDraw.Draw(img)
    for y in range(height):  # a soft floor-to-wall gradient, so the picture is not flat white
        shade = 231 - int(30 * y / height)
        draw.line([(0, y), (width, y)], fill=(shade, shade - 2, shade - 4))

    cx, cy, outer = width // 2, 380, 220
    draw.ellipse([cx - outer, cy - outer, cx + outer, cy + outer], fill="#18181b")
    draw.ellipse([cx - outer + 60, cy - outer + 60, cx + outer - 60, cy + outer - 60], fill=tread)
    draw.ellipse([cx - 90, cy - 90, cx + 90, cy + 90], fill="#d4d4d8")
    for angle in range(0, 360, 18):  # tread blocks, rotated a little per picture
        draw.arc([cx - outer + 20, cy - outer + 20, cx + outer - 20, cy + outer - 20],
                 start=angle + index * 6, end=angle + 10 + index * 6, fill="#0a0a0a", width=9)

    def font(px):
        try:
            return ImageFont.load_default(size=px)
        except TypeError:  # older Pillow: the default bitmap font is all there is
            return ImageFont.load_default()

    draw.text((40, 40), f"{brand}  {size}", fill="#111827", font=font(46))
    draw.text((40, 96), f"Picture {index + 1} of {DEMO_PHOTOS} - staging demo", fill="#4b5563",
              font=font(28))
    draw.text((40, height - 60), "Demo picture, not a real shop's photograph", fill="#6b7280",
              font=font(24))

    out = io.BytesIO()
    img.save(out, format="JPEG", quality=88)
    return out.getvalue()


def add_demo_photos(session: Session, offer: ShopOffer, brand: str,
                    folder: Optional[str] = None) -> int:
    """Give an offer its pictures, once. Rerunning the scenario never doubles them."""
    if photo_rules.photos_of(session, offer.id):
        return 0
    if folder:
        files = sorted((PHOTO_ROOT / folder).glob("*.jpg"))
        if len(files) < photo_rules.MIN_PHOTOS:
            raise ScenarioError(f"Photo folder '{folder}' is missing or has too few pictures.")
        for path in files:
            photo_rules.add(session, offer, path.read_bytes(), caption="Photo of the actual tires")
        return len(files)
    size = offer.tire_sizes[0]
    for index in range(DEMO_PHOTOS):
        photo_rules.add(session, offer, demo_photo(brand, size, index))
    return DEMO_PHOTOS


def add_shops(session: Session, city: City, shops: list[dict], note: str) -> list[Shop]:
    """Create or refresh the shops and their offers. Matched on slug, so rerunning is safe."""
    now = datetime.now(timezone.utc)
    made = []
    for spec in shops:
        slug = spec.get("slug") or _slugify(spec["name"], city.slug)
        shop = session.scalars(select(Shop).where(Shop.slug == slug)).one_or_none()
        values = {
            "city_id": city.id,
            "name": spec["name"],
            "status": "active",
            "is_demo": True,
            "address": spec.get("address"),
            "phone": spec.get("phone"),
            "sells_used_tires": bool(spec.get("sells_used_tires")),
            "install_capacity_per_day": 4,
            "onboarding_step": 5,
            "top_sizes": [DEFAULT_SIZE, SECOND_SIZE],
            "notes": note,
        }
        if shop is None:
            shop = Shop(slug=slug, went_live_at=now, **values)
            session.add(shop)
            session.flush()
        else:
            for key, value in values.items():
                setattr(shop, key, value)
            if shop.went_live_at is None:
                shop.went_live_at = now
            session.flush()

        listed = set()
        pkg_counts = {"pair": 0, "set_of_4": 0}
        for spec_offer in spec["offers"]:
            brand, tier = spec_offer["brand"], spec_offer["tier"]
            condition = spec_offer.get("condition", "new")
            for offset, size in enumerate(spec_offer.get("sizes", (DEFAULT_SIZE, SECOND_SIZE))):
                for package, tire_count, size_step in DEMO_PACKAGES:
                    existing = session.scalars(
                        select(ShopOffer).where(
                            ShopOffer.shop_id == shop.id, ShopOffer.package_type == package,
                            ShopOffer.brand == brand, ShopOffer.condition == condition,
                            ShopOffer.tire_sizes.contains([size]),
                        )
                    ).one_or_none()
                    # The second size is priced slightly higher, because a 17-inch set never costs the same.
                    price = spec_offer["prices"][package] + offset * size_step
                    values = _offer_values(shop.id, brand, tier, price, size,
                                           package=package, tire_count=tire_count, condition=condition,
                                           tire_type=spec_offer.get("tire_type", "all_season"))
                    if existing is None:
                        offer = ShopOffer(**values)
                        session.add(offer)
                    else:
                        offer = existing
                        for key, value in values.items():
                            setattr(existing, key, value)
                    session.flush()
                    # Pictures are what the driver actually looks at, so a walkthrough without them
                    # proves the least important half of an offer. They ride on the offer, not the shop.
                    add_demo_photos(session, offer, brand, spec_offer.get("photos"))
                    listed.add(offer.id)
                    if package in pkg_counts:
                        pkg_counts[package] += 1
        # A database that ran an earlier version still holds demo offers, with drawn pictures, that
        # a photographed set has since replaced. Take those off sale; never touch a non-demo row.
        for spec_offer in spec["offers"]:
            if not spec_offer.get("photos"):
                continue
            for old in session.scalars(
                select(ShopOffer).where(
                    ShopOffer.shop_id == shop.id, ShopOffer.brand == spec_offer["brand"],
                    ShopOffer.is_demo.is_(True), ShopOffer.id.not_in(listed),
                )
            ):
                old.status = "inactive"
        # Match offer_slot_limit to the seeded active count (always even >= 4 to satisfy
        # ck_shops_offer_slots) so the shop page never contradicts itself with "10 of 4 prices used".
        required_limit = max(4, 2 * max(pkg_counts["pair"], pkg_counts["set_of_4"]))
        shop.offer_slot_limit = max(int(shop.offer_slot_limit or 4), required_limit)
        if not shop.email:
            shop.email = spec.get("email") or f"demo-{slug}@example.invalid"
        if not shop.intake_token:
            import intake as intake_rules
            intake_rules.issue_token(session, shop)
        session.flush()
        made.append(shop)
    return made


def ensure_test_shop(session: Session, city_slug: str, email: str,
                     name: Optional[str] = None) -> Shop:
    """Create or update a single non-demo staging test shop backed by a real test inbox.

    Why this exists instead of relaxing `Shop.is_demo.is_(False)` inside `access.request_shop()`:
    keeping auth logic identical between staging and production removes the risk of an env flag
    exposing demo shops in production, while letting operators walk the exact production `/access`
    code path in staging with one explicit test shop. Strictly refuses production.
    """
    if settings.is_production():
        raise ScenarioError(
            "Refusing to create a staging test shop in production. Set APP_ENV=staging."
        )
    cleaned_email = (email or "").strip().lower()
    if not cleaned_email or "@" not in cleaned_email:
        raise ScenarioError("A valid email address is required for --test-shop-email.")
    city = open_city(session, city_slug)
    slug = f"staging-test-shop-{city.slug}"
    now = datetime.now(timezone.utc)
    shop = session.scalars(select(Shop).where(Shop.slug == slug)).one_or_none()
    display_name = (name or "").strip() or f"Staging Test Tire ({city.name})"
    if shop is None:
        shop = Shop(
            city_id=city.id,
            name=display_name,
            slug=slug,
            status="active",
            is_demo=False,
            email=cleaned_email,
            address="150 Test Bay Lane",
            phone="+19055550199",
            install_capacity_per_day=4,
            sells_used_tires=True,
            onboarding_step=5,
            offer_slot_limit=4,
            approved_by=APPROVAL_LABEL,
            approved_at=now,
            went_live_at=now,
            notes="Staging non-demo test shop for verifying the production /access mail flow.",
        )
        session.add(shop)
    else:
        shop.city_id = city.id
        shop.name = display_name
        shop.status = "active"
        shop.is_demo = False
        shop.email = cleaned_email
        shop.onboarding_step = 5
        if shop.went_live_at is None:
            shop.went_live_at = now
    session.flush()
    if not shop.intake_token:
        import intake as intake_rules
        intake_rules.issue_token(session, shop)
        session.flush()
    return shop


def run(session: Session, city_slug: str, count: int, csv_text: Optional[str],
        note: str = "Staging scenario shop - not a signed partner") -> dict:
    """The whole scenario, in one call, so a test can drive it without argparse or a subprocess."""
    if settings.is_production():
        raise ScenarioError(
            "Refusing to open a city or create demo shops outside staging or development. "
            "Set APP_ENV=staging for a walkthrough."
        )
    city = open_city(session, city_slug)

    if csv_text:
        rows = _read_rows(csv_text, city.name)[:count]
        if not rows:
            raise ScenarioError(f"No rows for {city.name} in that list. Nothing was opened beyond the city.")
        shops = [{
            "name": row["business_name"],
            "address": row.get("address") or None,
            "phone": row.get("phone") or None,
            "sells_used_tires": (row.get("sells_used_tires") or "").lower() in ("yes", "true", "y", "1"),
            "offers": DEMO_SHOPS[i % len(DEMO_SHOPS)]["offers"],
        } for i, row in enumerate(rows)]
    else:
        # The built-in pair is named for the city it lands in, and so is its slug. Both have to move
        # together: the shop lookup is global on slug, so a fixed slug would make the second city's run
        # find the first city's shop and move it rather than create a second pair. Reruns still match
        # the same per-city rows.
        shops = [
            {
                **spec,
                "name": spec["name"].replace("Hamilton", city.name),
                "slug": spec["slug"].replace("hamilton", city.slug),
            }
            for spec in DEMO_SHOPS[:count]
        ]

    made = add_shops(session, city, shops, note)
    import intake as intake_rules
    return {
        "city": city.slug,
        "launch_status": city.launch_status,
        "indexable": bool(city.seo_indexable),
        "shops": [
            {
                "name": s.name,
                "slug": s.slug,
                "is_demo": s.is_demo,
                "intake_url": intake_rules.intake_url(s),
                "driver_url": intake_rules.driver_url(s, city),
            }
            for s in made
        ],
        "size": DEFAULT_SIZE,
    }


def run_all_cities(session: Session, count: int = 2, listed_only: bool = False,
                   note: str = "Staging scenario shop - not a signed partner") -> dict:
    """Open every seeded city in staging with demo test shop(s) so end-to-end wiring can be verified
    across all locations. Strictly refuses production and flags every shop and offer `is_demo=True`."""
    if settings.is_production():
        raise ScenarioError(
            "Refusing to open cities or create demo shops outside staging or development. "
            "Set APP_ENV=staging for a walkthrough."
        )
    query = select(City).order_by(City.slug)
    if listed_only:
        query = query.where(City.public_listing_enabled.is_(True))
    cities = session.scalars(query).all()
    if not cities:
        raise ScenarioError("No cities found in the database. Seed the directory first.")
    results = [run(session, city.slug, count, None, note=note) for city in cities]
    return {
        "cities_opened": len(results),
        "shops_total": sum(len(r["shops"]) for r in results),
        "results": results,
    }


def counts(session: Session, city_slug: str) -> dict:
    """What the public query can actually see, after the fact - the only number that matters."""
    city = session.scalars(select(City).where(City.slug == city_slug)).one()
    shops = session.scalar(select(func.count()).select_from(Shop).where(Shop.city_id == city.id))
    offers = session.scalar(
        select(func.count()).select_from(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .where(Shop.city_id == city.id, ShopOffer.status == "active")
    )
    return {"shops": shops, "active_offers": offers}


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Open a city (or all cities) for drivers, with shops to choose.")
    parser.add_argument("--city", help="City slug, e.g. hamilton")
    parser.add_argument("--all-cities", action="store_true",
                        help="Open every seeded city with demo test shop(s) in staging/development.")
    parser.add_argument("--listed-only", action="store_true",
                        help="With --all-cities, only open cities with public_listing_enabled=True.")
    parser.add_argument("--count", type=int, default=2, help="How many shops to make chooseable per city")
    parser.add_argument("--shops-file", help="Sam's master list CSV. Rows for the city are used.")
    parser.add_argument("--demo", action="store_true",
                        help="Use the built-in demo pair instead of the master list.")
    parser.add_argument("--test-shop-email",
                        default=os.environ.get("STAGING_TEST_SHOP_EMAIL", "").strip() or None,
                        help="Optional staging-only non-demo test shop inbox for walking /access.")
    args = parser.parse_args(argv)

    if not args.all_cities and not args.city:
        print("Pass --city <slug> or --all-cities.", file=sys.stderr)
        return 2
    if args.all_cities and args.shops_file:
        print("--all-cities uses the built-in demo shops; omit --shops-file.", file=sys.stderr)
        return 2
    if not args.all_cities and not args.demo and not args.shops_file and not args.test_shop_email:
        print("Pass --shops-file <csv> to use the master list, or --demo for the built-in pair.",
              file=sys.stderr)
        return 2

    from db import SessionLocal

    csv_text = None
    if args.shops_file:
        try:
            with open(args.shops_file, encoding="utf-8-sig") as handle:
                csv_text = handle.read()
        except OSError as exc:
            print(f"Could not read {args.shops_file}: {exc}", file=sys.stderr)
            return 2

    try:
        with SessionLocal() as session:
            if args.all_cities:
                summary = run_all_cities(session, count=args.count, listed_only=args.listed_only)
                session.commit()
                print(f"Opened {summary['cities_opened']} cities with {summary['shops_total']} demo shops:")
                for item in summary["results"]:
                    print(f"  [{item['city']}]")
                    for shop in item["shops"]:
                        print(f"    - {shop['name']} ({shop['slug']}) | hub: {shop['intake_url']} | link: {shop['driver_url']}")
                return 0
            result = None
            if args.demo or args.shops_file:
                result = run(session, args.city, args.count, csv_text)
            test_shop = None
            if args.test_shop_email:
                test_shop = ensure_test_shop(session, args.city, args.test_shop_email)
            session.commit()
            if result is not None:
                result["visible"] = counts(session, args.city)
    except ScenarioError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if result is not None:
        print(f"Opened {result['city']} (launch_status={result['launch_status']}, "
              f"indexable={result['indexable']}) with {len(result['shops'])} chooseable shops "
              f"at {result['size']}:")
        for shop in result["shops"]:
            print(f"  - {shop['name']} ({shop['slug']}), is_demo={shop['is_demo']} | hub: {shop['intake_url']}")
        print(f"Public query sees {result['visible']['shops']} shops and "
              f"{result['visible']['active_offers']} active offers.")
    if test_shop is not None:
        import intake as intake_rules
        print(f"Staging test shop ready (is_demo=False): {test_shop.name} ({test_shop.slug}) "
              f"-> {test_shop.email} | hub: {intake_rules.intake_url(test_shop)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
