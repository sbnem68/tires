"""Hamilton test data: 12 partner shops from the prospect sheet, treated as onboarded, with SAMPLE offers.

Usage:  python seed_hamilton_demo.py     (staging/development only; refuses to run in production)

The sheet lists real shops but no inventory or prices, so every offer here is invented test data and
every row is flagged is_demo=True. Re-running replaces the demo offers and leaves everything else alone.
Hamilton is set to `live` so the visitor flow can be tested end to end.
"""
import random
import sys
from datetime import datetime, timezone

from sqlalchemy import delete, select, update

import settings
from db import SessionLocal
from models import City, Shop, ShopOffer
from seed_data import slugify

# name, address, postal, phone, sells_used
SHOPS = [
    ("Affordable Rims and Tires", "499 Mohawk Rd E, Hamilton, ON", "L8H 2P7", "(905) 802-8668", False),
    ("Oil and Tire Express", "221 Beach Rd, Hamilton, ON", "L8L 4A9", "(905) 545-8000", False),
    ("Cindy's Tires", "165 Queenston Rd Unit 1, Hamilton, ON", "L8K 1G7", "(905) 929-8473", False),
    ("Tirehaus Rim Repairs & Tires", "230 Pritchard Rd, Hamilton, ON", "L8W 3P7", "(905) 387-8555", False),
    ("Mountain Tire Ltd", "593 Concession St, Hamilton, ON", "L8V 1B4", "(905) 383-9611", False),
    ("Good To Go Tire", "1154 Rymal Rd E Unit 8, Hamilton, ON", "L8W 3N7", "(905) 385-8629", False),
    ("Hamilton Tires and Wheel Alignment", "1250 Barton St E, Hamilton, ON", "L8H 2V9", "(905) 547-1234", False),
    ("Gilberts Tire Sales & Service Ltd", "1019 Barton St E, Hamilton, ON", "L8L 3E2", "(905) 545-5575", False),
    ("Frank's Tire Service Of Hamilton Limited", "1890 Barton St E, Hamilton, ON", "L8H 2Y6", "(905) 547-6751", False),
    ("Used Tires Hamilton", "631 Upper James St #201, Hamilton, ON", "L9C 2Y9", "(416) 722-5745", True),
    ("Hamilton Tire Shop", "2 King St W Unit 362, Hamilton, ON", "L8P 4S0", "(905) 904-3954", False),
    ("Decent Tires", "86 Centennial Pkwy N, Hamilton, ON", "L8E 1H7", "(905) 930-7512", False),
]

# brand, tier, tire type, base price per tire (CAD, mounted + balanced + disposal + tax)
CATALOG = [
    ("Kumho", "economy", "all_season", 118), ("Nexen", "economy", "all_season", 112),
    ("General Tire", "economy", "winter", 128), ("Hankook", "mid", "all_season", 142),
    ("Cooper", "mid", "winter", 150), ("Toyo", "mid", "all_season", 156),
    ("Michelin", "premium", "all_season", 208), ("Bridgestone", "premium", "winter", 214),
    ("Continental", "premium", "summer", 205), ("Goodyear", "premium", "all_season", 196),
]
USED = [("Assorted used (5-8mm tread)", "used", "all_season", 62), ("Assorted used winter", "used", "winter", 70)]
SIZES = ["205/55R16", "215/60R16", "225/65R17", "215/55R17", "225/60R18", "195/65R15", "235/65R17", "205/60R16"]


def build_offers(shop: Shop, sells_used: bool):
    rng = random.Random(shop.slug)
    factor = rng.uniform(0.93, 1.1)
    sizes = rng.sample(SIZES, 5)
    picks = rng.sample(CATALOG, 4)
    if sells_used:
        picks = USED + picks[:2]
    for brand, tier, tire_type, base in picks:
        offer_sizes = sorted(rng.sample(sizes, rng.randint(2, 4)))
        for package, count, discount in (("pair", 2, 1.0), ("set_of_4", 4, 0.96)):
            price = round(base * factor * count * discount / 5) * 5
            yield ShopOffer(
                shop_id=shop.id, package_type=package, tire_count=count, brand=brand,
                brand_tier=None if tier == "used" else tier, tire_type=tire_type,
                condition="used" if tier == "used" else "new", tire_sizes=offer_sizes,
                price_all_in_cents=int(price) * 100, status="active", is_demo=True,
                availability_note="Sample pricing for testing",
            )


def main() -> None:
    if settings.is_production():
        print("APP_ENV is production: skipping Hamilton demo data.")
        return
    with SessionLocal() as s:
        city = s.scalars(select(City).where(City.slug == "hamilton")).one()
        now = datetime.now(timezone.utc)
        city.launch_status = "live"
        city.launch_approved_by, city.launch_approved_at, city.launched_at = "demo seed", now, now
        city.public_listing_enabled = True
        total = 0
        for name, address, postal, phone, used in SHOPS:
            slug = slugify(name)
            shop = s.scalars(select(Shop).where(Shop.slug == slug)).one_or_none()
            if shop is None:
                shop = Shop(city_id=city.id, name=name, slug=slug)
                s.add(shop)
            shop.status, shop.is_demo = "active", True
            shop.address, shop.postal_code, shop.phone, shop.sells_used_tires = address, postal, phone, used
            shop.approved_by = "demo seed"
            s.flush()
            s.execute(delete(ShopOffer).where(ShopOffer.shop_id == shop.id, ShopOffer.is_demo.is_(True)))
            offers = list(build_offers(shop, used))
            s.add_all(offers)
            total += len(offers)
        s.commit()
    print(f"Hamilton demo data: {len(SHOPS)} shops, {total} sample offers, city live.")


if __name__ == "__main__":
    sys.exit(main())
