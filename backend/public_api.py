"""Public, unauthenticated read API for the landing pages (Checkpoint 1).

Only cities with public_listing_enabled are ever returned. Planning counts, prospects,
shops and offers are never exposed here. Nothing in this module writes data.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

import settings
from db import get_session
from models import City, Shop, ShopOffer

router = APIRouter(prefix="/api/public", tags=["public"])


def is_indexable(city: City) -> bool:
    """A city page may be indexed only when all three conditions hold."""
    return settings.site_indexing_enabled() and city.seo_indexable and city.launch_status == "live"


def serialize_city(city: City) -> dict:
    return {
        "slug": city.slug,
        "name": city.name,
        "province_code": city.province_code,
        "launch_status": city.launch_status,
        "default_locale": city.default_locale,
        "supported_locales": city.supported_locales,
        "subareas": [{"slug": s.slug, "name": s.name, "aliases": s.aliases} for s in city.subareas],
        "indexable": is_indexable(city),
    }


def listed_cities_query():
    return (
        select(City)
        .where(City.public_listing_enabled.is_(True))
        .options(selectinload(City.subareas))
        .order_by(City.name)
    )


@router.get("/config")
def public_config():
    return {
        "environment": settings.APP_ENV,
        # Staging-only review tools (state preview, attribution inspector).
        "preview_enabled": not settings.is_production(),
        "site_indexing_enabled": settings.site_indexing_enabled(),
    }


@router.get("/locations")
def list_locations(session: Session = Depends(get_session)):
    return {"cities": [serialize_city(c) for c in session.scalars(listed_cities_query()).all()]}


@router.get("/locations/{slug}")
def get_location(slug: str, session: Session = Depends(get_session)):
    city = session.scalars(listed_cities_query().where(City.slug == slug.lower())).one_or_none()
    if city is None:  # unlisted and unknown cities are indistinguishable to the public
        raise HTTPException(status_code=404, detail="Location not found")
    return serialize_city(city)


@router.get("/offers")
def list_offers(city: str, package: str | None = None, size: str | None = None,
                session: Session = Depends(get_session)):
    """Active offers from active shops in a live, listed city, grouped by shop (cheapest shop first).

    Demo shops and offers are hidden in production. Prices are the shop's all-in installed prices.
    """
    if package not in (None, "pair", "set_of_4"):
        raise HTTPException(status_code=422, detail="package must be pair or set_of_4")
    found = session.scalars(listed_cities_query().where(City.slug == city.lower())).one_or_none()
    if found is None:
        raise HTTPException(status_code=404, detail="Location not found")
    if found.launch_status != "live":
        return {"city": found.slug, "shops": [], "sizes": []}

    query = (
        select(ShopOffer).join(Shop)
        .where(Shop.city_id == found.id, Shop.status == "active", ShopOffer.status == "active")
        .order_by(ShopOffer.price_all_in_cents)
    )
    if settings.is_production():
        query = query.where(Shop.is_demo.is_(False), ShopOffer.is_demo.is_(False))
    offers = session.scalars(query.options(selectinload(ShopOffer.shop))).all()
    sizes = sorted({sz for o in offers for sz in o.tire_sizes})

    shops: dict = {}
    for o in offers:
        if (package and o.package_type != package) or (size and size not in o.tire_sizes):
            continue
        sh = o.shop
        entry = shops.setdefault(sh.id, {
            "slug": sh.slug, "name": sh.name, "address": sh.address, "phone": sh.phone,
            "sells_used_tires": sh.sells_used_tires, "is_demo": sh.is_demo, "offers": [],
        })
        entry["offers"].append({
            "id": str(o.id), "package": o.package_type, "tire_count": o.tire_count, "brand": o.brand,
            "tier": o.brand_tier, "tire_type": o.tire_type, "condition": o.condition,
            "sizes": o.tire_sizes, "price_cents": o.price_all_in_cents, "currency": o.currency,
            "note": o.availability_note, "is_demo": o.is_demo,
        })
    result = sorted(shops.values(), key=lambda e: e["offers"][0]["price_cents"])
    return {"city": found.slug, "shops": result, "sizes": sizes}
