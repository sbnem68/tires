"""Public SEO routes (`/robots.txt`, `/sitemap.xml`) and server-side HTML metadata hydration.

Keeps three safety guarantees intact:
1. Read-only: every route here is strictly GET and never creates or mutates any record.
2. Staging/pre-launch guard: when `SITE_INDEXING_ENABLED` is false (the default before launch),
   `/robots.txt` disallows crawling, `/sitemap.xml` stays empty with `noindex`, and HTML responses
   keep `noindex, nofollow`.
3. Privacy: shop showcase metadata and Schema.org JSON-LD never expose a shop's street address,
   phone number, email address, or private `intake_token`. Those are released only after booking.
"""
from __future__ import annotations

from html import escape
import json
import re
from typing import Optional
from xml.sax.saxutils import escape as xml_escape

from fastapi import APIRouter, Depends, Response
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

import notifications
import site_domain
import offers as offer_rules
import settings
from db import get_session
from models import City, Shop

router = APIRouter(tags=["seo"])

_ROBOTS_RE = re.compile(r'<meta\b[^>]*name=["\']robots["\'][^>]*>', re.I)
_DESC_RE = re.compile(r'<meta\b[^>]*name=["\']description["\'][^>]*>', re.I)
_CANONICAL_RE = re.compile(r'<link\b[^>]*rel=["\']canonical["\'][^>]*>', re.I)
_TITLE_RE = re.compile(r"<title>.*?</title>", re.I | re.S)


def size_to_slug(size: str) -> str:
    """'205/55R16' -> '205-55r16' for clean, indexable city+size URLs."""
    return re.sub(r"[^a-z0-9]+", "-", (size or "").strip().lower()).strip("-")


def slug_to_size(slug: str) -> str:
    """'205-55r16' -> '205/55R16', or '' when malformed."""
    raw = (slug or "").strip().upper()
    if not raw:
        return ""
    m = re.match(r"^(P|LT|ST|T)?-?(\d{3})-(\d{2})([A-Z]{0,2})(\d{2})$", raw)
    if m:
        prefix, w, aspect, letter, rim = m.groups()
        candidate = f"{prefix or ''}{w}/{aspect}{letter or 'R'}{rim}"
        norm = offer_rules.normalize_size(candidate)
        if norm:
            return norm
    return offer_rules.normalize_size(raw.replace("-", "/"))


def _base_url() -> str:
    return (notifications.public_app_url() or site_domain.DEFAULT_URL).rstrip("/")


def _indexable_live_cities(session: Session) -> list[City]:
    if not settings.site_indexing_enabled():
        return []
    return list(
        session.scalars(
            select(City)
            .where(
                City.public_listing_enabled.is_(True),
                City.launch_status == "live",
                City.seo_indexable.is_(True),
            )
            .options(selectinload(City.subareas))
            .order_by(City.name)
        ).all()
    )


def _live_city_offers(session: Session, city_slug: str, shop_slug: Optional[str] = None,
                      size: Optional[str] = None) -> list:
    q = offer_rules.city_offers_query(
        city_slug, size=size, shop_slug=shop_slug, limit=offer_rules.MAX_CITY_OFFERS,
    )
    if q is None:
        return []
    rows = list(session.scalars(q).unique().all())
    if shop_slug:
        rows = [r for r in rows if r.shop and r.shop.slug == shop_slug.lower()]
    return rows


@router.get("/robots.txt", include_in_schema=False)
def robots_txt():
    if not settings.site_indexing_enabled():
        body = "User-agent: *\nDisallow: /\n"
        return Response(content=body, media_type="text/plain; charset=utf-8",
                        headers={"Cache-Control": "no-cache"})
    base = _base_url()
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /admin/",
        "Disallow: /shop/",
        "Disallow: /q/",
        "Disallow: /r/",
        "Disallow: /access",
        "Disallow: /internal/",
        "Disallow: /tire-match",
        f"Sitemap: {base}/sitemap.xml",
        "",
    ]
    return Response(content="\n".join(lines), media_type="text/plain; charset=utf-8",
                    headers={"Cache-Control": "public, max-age=3600"})


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(session: Session = Depends(get_session)):
    if not settings.site_indexing_enabled():
        empty = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>\n'
        return Response(
            content=empty,
            media_type="application/xml; charset=utf-8",
            headers={"X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-cache"},
        )

    base = _base_url()
    urls: list[tuple[str, str]] = [
        (f"{base}/", "0.9"),
        (f"{base}/for-shops", "0.8"),
    ]
    seen = {u[0] for u in urls}

    def add_url(loc: str, priority: str) -> None:
        if loc not in seen:
            seen.add(loc)
            urls.append((loc, priority))

    for city in _indexable_live_cities(session):
        add_url(f"{base}/{city.slug}", "0.9")
        city_rows = _live_city_offers(session, city.slug)
        for row in city_rows:
            # Individual shop pages (`/{city}/shops/{shop_slug}`) are unlisted $0-fee flyers for
            # shops to share with their own followers — never listed in the public sitemap, so
            # marketplace traffic cannot walk from Google straight past the Tires4Today relay.
            for sz in row.tire_sizes or []:
                slug = size_to_slug(sz)
                if slug:
                    add_url(f"{base}/{city.slug}/tires/{slug}", "0.7")

    body_lines = ['<?xml version="1.0" encoding="UTF-8"?>',
                  '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, priority in urls:
        body_lines.append(f"  <url><loc>{xml_escape(loc)}</loc><priority>{priority}</priority></url>")
    body_lines.append("</urlset>")
    return Response(
        content="\n".join(body_lines) + "\n",
        media_type="application/xml; charset=utf-8",
        headers={"Cache-Control": "public, max-age=1800"},
    )


def _format_cad(cents: int) -> str:
    dollars, rem = divmod(int(cents or 0), 100)
    return f"${dollars:,}" if rem == 0 else f"${dollars:,}.{rem:02d}"


def _shop_json_ld(shop_name: str, city: City, base: str, path: str, serialized_offers: list[dict]) -> dict:
    areas = [city.name] + [s.name for s in (city.subareas or []) if getattr(s, "name", None)]
    return {
        "@context": "https://schema.org",
        "@type": "AutoRepair",
        "name": shop_name,
        "url": f"{base}{path}",
        "areaServed": [
            {"@type": "Place", "name": f"{area}, {city.province_code}"}
            for area in areas[:12]
        ],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": f"Installed Tires at {shop_name}",
            "itemListElement": [
                {
                    "@type": "Offer",
                    "name": f"{o['package_label']} {o['tire_size']} {o['brand']} ({o['condition']})",
                    "priceCurrency": "CAD",
                    "price": f"{(o['price_all_in_cents'] or 0) / 100:.2f}",
                    "itemCondition": (
                        "https://schema.org/UsedCondition"
                        if o["condition"] == "used"
                        else "https://schema.org/NewCondition"
                    ),
                }
                for o in serialized_offers[:10]
            ],
        },
    }


def _city_json_ld(city: City, base: str, path: str, serialized_offers: list[dict],
                  active_size: str = "") -> dict:
    areas = [city.name] + [s.name for s in (city.subareas or []) if getattr(s, "name", None)]
    return {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": (
            f"{active_size} Tires Installed in {city.name}, {city.province_code}"
            if active_size
            else f"Tires Installed in {city.name}, {city.province_code}"
        ),
        "url": f"{base}{path}",
        "about": [
            {"@type": "Place", "name": f"{area}, {city.province_code}"}
            for area in areas[:12]
        ],
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": len(serialized_offers),
            "itemListElement": [
                {
                    "@type": "Offer",
                    "position": idx + 1,
                    "name": f"{o['package_label']} {o['tire_size']} {o['brand']} ({o['condition']})",
                    "priceCurrency": "CAD",
                    "price": f"{(o['price_all_in_cents'] or 0) / 100:.2f}",
                    # No seller on a blind listing: advertising "Verified Partner" as the seller
                    # is meaningless to a crawler, and naming the shop here would hand the
                    # marketplace the identity the relay exists to protect.
                }
                for idx, o in enumerate(serialized_offers[:12])
            ],
        },
    }


def metadata_for_path(session: Optional[Session], raw_path: str) -> dict:
    """Return SEO head tags & optional crawler summary for a URL path."""
    path = "/" + (raw_path or "").strip().lstrip("/")
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    base = _base_url()
    indexing_on = settings.site_indexing_enabled()
    default = {
        "title": "Tires4Today",
        "description": "Tires4Today helps drivers find all-in tire offers from local partner shops.",
        "indexable": False,
        "canonical": f"{base}{path}",
        "og_type": "website",
        "og_image": None,
        "json_ld": None,
        "noscript_html": "",
    }

    if path == "/":
        return {
            **default,
            "title": "Local tires, installed — one all-in price | Tires4Today",
            "description": "Pick your city and tire size. Local partner shops confirm real stock and one all-in installed price — tires, mounting, balancing, disposal and taxes included.",
            "indexable": indexing_on,
        }

    if path == "/for-shops":
        return {
            **default,
            "title": "For partner tire shops | Tires4Today",
            "description": "List up to 4 tire offers with real bay photos for local drivers. $0 upfront, $0 monthly fee, only pay per completed install.",
            "indexable": indexing_on,
        }

    if session is None:
        return default

    parts = [p for p in path.split("/") if p]
    if not parts:
        return default

    reserved = {"tire-match", "for-shops", "privacy", "terms", "contact", "access",
                "admin", "shop", "q", "r", "internal", "api", "static"}
    if parts[0].lower() in reserved:
        return default

    city = session.scalars(
        select(City)
        .where(City.slug == parts[0].lower(), City.public_listing_enabled.is_(True))
        .options(selectinload(City.subareas))
    ).one_or_none()
    if city is None or city.launch_status != "live":
        return default

    can_index_city = bool(indexing_on and city.seo_indexable)
    areas = ", ".join(s.name for s in (city.subareas or [])[:6] if getattr(s, "name", None))

    # 1. Private Shop Flyer (`/{city}/shops/{shop_slug}`): always noindex so marketplace searchers
    #    land on blind city+size pages instead of bypassing the relay. Still emits clean OG tags for
    #    direct social shares when the shop shares its own $0-fee link.
    if len(parts) == 3 and parts[1].lower() == "shops":
        shop_slug = parts[2].lower()
        shop = session.scalars(
            select(Shop).where(Shop.city_id == city.id, Shop.slug == shop_slug, Shop.status == "active")
        ).one_or_none()
        if shop is None or (settings.is_production() and shop.is_demo):
            return default
        rows = _live_city_offers(session, city.slug, shop_slug=shop.slug)
        serialized = [offer_rules.serialize_city_offer(r, blind=False) for r in rows]
        sizes = sorted({o["tire_size"] for o in serialized if o.get("tire_size")})
        canonical_path = f"/{city.slug}/shops/{shop.slug}"
        first_photo = next((o["photos"][0]["url"] for o in serialized if o.get("photos")), None)
        og_image = f"{base}{first_photo}" if first_photo else None
        area_phrase = f" Serving {areas}." if areas else ""
        size_phrase = f" Posted sizes: {', '.join(sizes[:4])}." if sizes else ""
        desc = (
            f"Verified all-in installed tire offers from {shop.name} in {city.name}, {city.province_code} — "
            f"tires, mounting, balancing, disposal, and taxes.{size_phrase}{area_phrase}"
        )[:300]
        summary_items = "".join(
            f"<li>{escape(o['package_label'])} {escape(o['tire_size'] or '')} {escape(o['brand'])} "
            f"({escape(o['condition'])}) — {escape(_format_cad(o['price_all_in_cents']))} all-in</li>"
            for o in serialized[:8]
        )
        noscript = (
            f"<section><h1>{escape(shop.name)} — Tires Installed in {escape(city.name)}, "
            f"{escape(city.province_code)}</h1><p>{escape(desc)}</p>"
            f"{'<ul>' + summary_items + '</ul>' if summary_items else ''}</section>"
        )
        return {
            "title": f"{shop.name} — Tires Installed in {city.name}, {city.province_code} | Tires4Today",
            "description": desc,
            "indexable": False,
            "canonical": f"{base}{canonical_path}",
            "og_type": "website",
            "og_image": og_image,
            "json_ld": _shop_json_ld(shop.name, city, base, canonical_path, serialized),
            "noscript_html": noscript,
        }

    # 2. City + Size Page: /{city}/tires/{size_slug} (strictly blind — never exposes shop names)
    if len(parts) == 3 and parts[1].lower() == "tires":
        active_size = slug_to_size(parts[2])
        if not active_size:
            return default
        rows = _live_city_offers(session, city.slug, size=active_size)
        matching = offer_rules.differentiate_public_offers(
            [offer_rules.serialize_public_offer(r, active_size, blind=True) for r in rows],
            rows,
        )
        canonical_path = f"/{city.slug}/tires/{size_to_slug(active_size)}"
        first_photo = next((o["photos"][0]["url"] for o in matching if o.get("photos")), None)
        og_image = f"{base}{first_photo}" if first_photo else None
        area_phrase = f" across {areas}" if areas else ""
        desc = (
            f"Compare {active_size} new and used tires installed all-in in {city.name}, {city.province_code}"
            f"{area_phrase} — tires, mounting, balancing, disposal, and taxes included."
        )[:300]
        noscript = (
            f"<section><h1>{escape(active_size)} Tires Installed in {escape(city.name)}, "
            f"{escape(city.province_code)}</h1><p>{escape(desc)}</p></section>"
        )
        return {
            "title": f"{active_size} Tires Installed in {city.name}, {city.province_code} | Tires4Today",
            "description": desc,
            "indexable": bool(can_index_city and matching),
            "canonical": f"{base}{canonical_path}",
            "og_type": "website",
            "og_image": og_image,
            "json_ld": _city_json_ld(city, base, canonical_path, matching, active_size=active_size),
            "noscript_html": noscript,
        }

    # 3. City Hub Page: /{city} (strictly blind — links to city+size pages, never to a shop)
    if len(parts) == 1:
        rows = _live_city_offers(session, city.slug)
        serialized = offer_rules.differentiate_public_offers(
            [offer_rules.serialize_city_offer(r, blind=True) for r in rows],
            rows,
        )
        canonical_path = f"/{city.slug}"
        first_photo = next((o["photos"][0]["url"] for o in serialized if o.get("photos")), None)
        og_image = f"{base}{first_photo}" if first_photo else None
        area_phrase = f" Serving {areas}." if areas else ""
        desc = (
            f"All-season, winter, and used tires installed in {city.name}, {city.province_code}. "
            f"Real all-in prices from verified local partner shops including mounting, balancing, disposal, and taxes."
            f"{area_phrase}"
        )[:300]
        noscript = (
            f"<section><h1>Tires Installed in {escape(city.name)}, {escape(city.province_code)}</h1>"
            f"<p>{escape(desc)}</p></section>"
        )
        return {
            "title": f"Tires Installed in {city.name}, {city.province_code} | Tires4Today",
            "description": desc,
            "indexable": can_index_city,
            "canonical": f"{base}{canonical_path}",
            "og_type": "website",
            "og_image": og_image,
            "json_ld": _city_json_ld(city, base, canonical_path, serialized),
            "noscript_html": noscript,
        }

    return default


def render_html_for_path(session: Optional[Session], raw_path: str, base_html: str) -> str:
    """Inject route-accurate SEO metadata, Open Graph tags, and JSON-LD into built `index.html`."""
    meta = metadata_for_path(session, raw_path)
    robots_val = "index, follow" if meta["indexable"] else "noindex, nofollow"

    head_tags = [
        f'<title>{escape(meta["title"])}</title>',
        f'<meta name="description" content="{escape(meta["description"])}" />',
        f'<meta name="robots" content="{robots_val}" />',
        f'<link rel="canonical" href="{escape(meta["canonical"])}" />',
        f'<meta property="og:site_name" content="Tires4Today" />',
        f'<meta property="og:type" content="{escape(meta["og_type"])}" />',
        f'<meta property="og:title" content="{escape(meta["title"])}" />',
        f'<meta property="og:description" content="{escape(meta["description"])}" />',
        f'<meta property="og:url" content="{escape(meta["canonical"])}" />',
    ]
    if meta.get("og_image"):
        head_tags.append(f'<meta property="og:image" content="{escape(meta["og_image"])}" />')
    if meta.get("json_ld"):
        ld_json = json.dumps(meta["json_ld"], ensure_ascii=False).replace("</", "<\\/")
        head_tags.append(f'<script type="application/ld+json" data-t4t-seo="true">{ld_json}</script>')

    out = _TITLE_RE.sub("", base_html)
    out = _DESC_RE.sub("", out)
    out = _ROBOTS_RE.sub("", out)
    out = _CANONICAL_RE.sub("", out)
    injection = "\n        ".join(head_tags)
    if "</head>" in out:
        out = out.replace("</head>", f"        {injection}\n    </head>", 1)

    if meta.get("noscript_html") and '<div id="root"></div>' in out:
        out = out.replace(
            '<div id="root"></div>',
            f'<div id="root"></div>\n        <noscript>{meta["noscript_html"]}</noscript>',
            1,
        )
    return out
