"""Live check of the four-slot shop page against a hosted database, leaving it exactly as it was.

Why this exists (AG-0115): the hosted Supabase project is the database the live staging site reads,
and the walkthrough shop there (`test-shop-hamilton`) goes live for real Hamilton drivers the moment it
holds a confirmed price. A walk that saved a test price would put it in front of drivers. So this script
runs the whole shop flow - read the page, fill a slot, attach three photos, read the demand line - inside
one transaction and ROLLS IT BACK, every time, success or failure. Nothing is committed.

It proves the new code against the hosted schema, constraints and data: no migration is needed for this
slice, the queries run, the photo pipeline stores what the check constraints allow.

Usage (the URL is read from the environment and never printed):

    cd backend && SUPABASE_POOLER_URL=... python ../scripts/live_check_shop_slots.py [shop-slug]

It refuses to run if the hosted database is not at the migration head this code expects.
"""
import io
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

url = os.environ.get("SUPABASE_POOLER_URL", "").strip()
if not url:
    sys.exit("SUPABASE_POOLER_URL is not set.")
# db.py reads DATABASE_URL at import, so point it at the pooler for this process only.
os.environ["DATABASE_URL"] = url
os.environ.setdefault("APP_ENV", "staging")

from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

import db  # noqa: E402
import intake  # noqa: E402
import photos as photo_rules  # noqa: E402
from models import Shop  # noqa: E402

EXPECTED_HEAD = "0019"
slug = sys.argv[1] if len(sys.argv) > 1 else "test-shop-hamilton"


def png(color):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (64, 48), color).save(buf, format="PNG")
    return buf.getvalue()


def main() -> int:
    host = urlsplit(url.replace("postgresql+psycopg", "postgresql")).hostname
    print(f"host: {host}")
    conn = db.engine.connect()
    trans = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint")
    ok = True
    try:
        head = session.execute(text("select version_num from alembic_version")).scalar()
        print(f"migration head: {head}")
        if head != EXPECTED_HEAD:
            print(f"REFUSED: expected {EXPECTED_HEAD}; this check does not run against another schema")
            return 2
        shop = session.query(Shop).filter_by(slug=slug).one_or_none()
        if shop is None:
            print(f"REFUSED: no shop with slug {slug}")
            return 2
        print(f"shop: {shop.name} ({shop.status}, demo={shop.is_demo}, has link={bool(shop.intake_token)})")

        view = intake.shop_view(session, shop)
        for key in ("photos", "photo_rules", "demand", "well_known_brands", "capacity", "profile"):
            present = key in view
            ok &= present
            print(f"  view.{key}: {'present' if present else 'MISSING'}")
        print(f"  demand lines (real leads, last 7 days): {len(view['demand'])}")
        for line in view["demand"]:
            print(f"    - {line['line']}")
        print(f"  slots: {view['capacity']['used']} of {view['capacity']['limit']} used")

        # The four-field slot, exactly as the page sends it (no brand tier: the server derives it).
        added = intake.add_offer(session, shop, {
            "package_type": "pair", "tire_size": "205/55R16", "brand": "Nokian",
            "condition": "new", "tire_type": "winter", "price_all_in": "420",
        })
        offer = added["offer"]
        print(f"  slot save: ok, state={offer['state']}, tier={offer['brand_tier']} ({added['message']})")
        ok &= offer["brand_tier"] == "well_known"

        stored = intake.shop_offer_for_photos(session, shop, offer["id"])
        for i, color in enumerate([(20, 20, 20), (90, 60, 30), (30, 70, 110)]):
            photo_rules.add(session, stored, png(color))
        coverage = photo_rules.coverage(session, stored)
        print(f"  photos: {coverage['count']} stored, needs_more={coverage['needs_more']}")
        ok &= coverage["count"] == 3

        session.expire(shop)  # the page reads fresh on every request; the script must too
        after = intake.shop_view(session, shop)
        print(f"  page after: {len(after['photos'].get(offer['id'], []))} photos on the new slot, "
              f"{after['capacity']['used']} of {after['capacity']['limit']} used")
    except Exception as exc:  # report, then fall through to the rollback
        ok = False
        print(f"ERROR: {type(exc).__name__}: {exc}")
    finally:
        session.close()
        trans.rollback()
        conn.close()
        print("rolled back: nothing was written to the hosted database")
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
