"""Tires4Today API.

Checkpoint 0: health + staging-only architecture review.
Checkpoint 1: public read-only location API (see public_api.py).
"""
import logging
import os
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session, selectinload
from starlette.middleware.cors import CORSMiddleware

import email_settings
import notifications
import email_outbox
import lead_notifications
import site_domain
import public_address
import seo
import settings
from db import engine, get_session
from models import Base, City, Install, Lead, MarketGroup, Prospect, ProvinceConfig, Quote, Shop, ShopOffer
from access_api import router as access_router
from admin_api import router as admin_router
from public_api import router as public_router
from shop_api import router as shop_router
from seed import location_totals

app = FastAPI(title="Tires4Today Tire Match API")
api = APIRouter(prefix="/api")
logger = logging.getLogger("tires4today")
logging.basicConfig(level=logging.INFO)


@lru_cache(maxsize=1)
def expected_migration_revision():
    """The image's migration head; readiness fails when the release step was skipped."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    base = Path(__file__).resolve().parent
    config = Config(str(base / "alembic.ini"))
    config.set_main_option("script_location", str(base / "alembic"))
    return ScriptDirectory.from_config(config).get_current_head()


@api.get("/health")
def health(session: Session = Depends(get_session)):
    """Liveness + database + migration check. Used by the host's health probe."""
    try:
        session.execute(text("SELECT 1"))
        revision = session.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
        expected = expected_migration_revision()
    except Exception as exc:  # report, never leak connection details
        logger.error("health check failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Database unavailable or not migrated")
    if not revision or revision != expected:
        logger.error("health check failed: database migration revision does not match this image")
        raise HTTPException(status_code=503, detail="Database migration is not current")
    return {"status": "ok", "database": "connected", "migration_revision": revision,
            "environment": settings.APP_ENV, "email": _email_readiness(),
            "email_queue": _email_queue(session)}


def _email_queue(session: Session):
    """Counts only, so an outside monitor can see mail backing up. Never fails the health check."""
    try:
        counts = email_outbox.summary(session)
        ran = lead_notifications.last_drain_at
        return {"pending": counts["pending"], "gave_up": counts["gave_up"],
                "last_run_at": ran.isoformat() if ran else None}
    except Exception as exc:
        logger.error("email queue summary failed: %s", type(exc).__name__)
        return None


def _email_readiness() -> dict:
    """Whether a message sent right now would reach an inbox, next to the database and the revision.

    The same two facts the settings screen shows, on the probe the host already calls, because "the
    database is fine and every email is being recorded and never sent" is a state that was previously
    invisible from outside. It is a transport name and a boolean: never a host, an address, or a secret.
    A configuration that cannot be read must not fail a liveness check, so it degrades to `unknown`.
    """
    try:
        return {
            "transport": notifications.transport_name(),
            "configured": email_settings.is_configured(),
            "delivers": email_settings.can_deliver(),
        }
    except Exception:  # noqa: BLE001 - a health check reports, it does not raise
        return {"transport": "unknown", "configured": False, "delivers": False}


@api.get("/system/architecture")
def architecture(session: Session = Depends(get_session)):
    """Internal review data: live schema + location directory. Not available in production."""
    if settings.is_production():
        raise HTTPException(status_code=404, detail="Not found")

    insp = inspect(engine)
    tables = []
    for name in sorted(Base.metadata.tables):
        if not insp.has_table(name):
            continue
        fks = {fk["constrained_columns"][0]: f'{fk["referred_table"]}.{fk["referred_columns"][0]}'
               for fk in insp.get_foreign_keys(name)}
        pks = set(insp.get_pk_constraint(name)["constrained_columns"])
        tables.append({
            "name": name,
            "columns": [{
                "name": c["name"], "type": str(c["type"]), "nullable": c["nullable"],
                "primary_key": c["name"] in pks, "references": fks.get(c["name"]),
            } for c in insp.get_columns(name)],
        })

    groups = session.scalars(
        select(MarketGroup).options(selectinload(MarketGroup.cities).selectinload(City.subareas))
        .order_by(MarketGroup.priority_order)
    ).all()
    provinces = session.scalars(select(ProvinceConfig).order_by(ProvinceConfig.code)).all()

    def count(model):
        return session.scalar(select(func.count()).select_from(model))

    return {
        "environment": settings.APP_ENV,
        "totals": location_totals(session),
        "record_counts": {
            "prospects": count(Prospect), "shops": count(Shop), "shop_offers": count(ShopOffer),
            "leads": count(Lead), "quotes": count(Quote), "installs": count(Install),
        },
        "provinces": [{
            "code": p.code, "name": p.name, "default_locale": p.default_locale,
            "supported_locales": p.supported_locales, "tax_components": p.tax_components,
            "tax_components_verified": p.tax_components_verified,
            "consent_wording_approved": p.consent_wording_approved_at is not None,
            "privacy_wording_approved": p.privacy_wording_approved_at is not None,
        } for p in provinces],
        "market_groups": [{
            "priority_order": g.priority_order, "tier": g.tier, "name": g.name, "slug": g.slug,
            "planning_prospect_count": g.planning_prospect_count,
            "count_verified": g.count_verified_at is not None, "notes": g.notes,
            "cities": [{
                "name": c.name, "slug": c.slug, "province_code": c.province_code, "timezone": c.timezone,
                "default_locale": c.default_locale, "supported_locales": c.supported_locales,
                "launch_status": c.launch_status, "public_listing_enabled": c.public_listing_enabled,
                "seo_indexable": c.seo_indexable,
                "subareas": [s.name for s in c.subareas],
            } for c in g.cities],
        } for g in groups],
        "tables": tables,
    }


app.include_router(api)
app.include_router(access_router)
app.include_router(public_router)
app.include_router(shop_router)
app.include_router(admin_router)
app.include_router(seo.router)

_cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()] or ["*"]
_cors_allow_credentials = "*" not in _cors_origins
app.add_middleware(
    CORSMiddleware,
    allow_credentials=_cors_allow_credentials,
    allow_origins=_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    proto = (request.headers.get("x-forwarded-proto") or request.url.scheme or "").split(",")[0].strip().lower()
    if proto == "https":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


# ---- Canonical host 301 redirect (optional, query-string preserving) ------------------------------
# Off unless CANONICAL_PUBLIC_APP_URL is set: either an explicit origin, or `auto` to follow the saved
# public app address so that switching between .com and .ca needs no redeploy. Path and query string
# are preserved so sign-in and quote links in inboxes keep working. `/api/*` is never redirected.
@app.middleware("http")
async def _canonical_host_redirect(request, call_next):
    from fastapi.responses import RedirectResponse

    setting = os.environ.get("CANONICAL_PUBLIC_APP_URL", "")
    if setting and request.method in ("GET", "HEAD") and not request.url.path.startswith("/api/"):
        incoming = (request.headers.get("host") or request.url.hostname or "").split(",")[0]
        origin = site_domain.redirect_target(setting, incoming)
        if origin:
            query = f"?{request.url.query}" if request.url.query else ""
            # A switchable target must not be cached forever by browsers, so `auto` answers 302.
            code = 302 if setting.strip().lower() == "auto" else 301
            return RedirectResponse(url=f"{origin}{request.url.path}{query}", status_code=code)
    return await call_next(request)


# ---- Knowing which address works, from the traffic that proves it ---------------------------------
# Every link the product sends is built from one stored address, and a stored address can outlive the
# host it names - which is exactly what happened here: links kept pointing at a Railway host that had
# answered its own 404 for months. A request is proof of the opposite fact. If this process just served
# a page on some address, that address works for the person who asked for it, and it is the best
# candidate for replacing one that does not. So each request's host is remembered, cheaply, and the
# background watcher in `public_address` uses it. Nothing is written and nothing is delayed here.
@app.middleware("http")
async def _remember_the_address_a_page_was_served_on(request, call_next):
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
    public_address.note_request(forwarded or request.url.scheme,
                                request.headers.get("host") or request.url.hostname)
    return await call_next(request)


# The watcher only runs where the deployment allows it to correct the stored address, and it starts with
# the app rather than on the first request so a fresh deploy measures its own address immediately.
app.add_event_handler("startup", public_address.start)
app.add_event_handler("startup", lead_notifications.start)
app.add_event_handler("shutdown", lead_notifications.stop)


# ---- Optional static frontend -------------------------------------------------------------
# A single-service deployment (the preview on Railway) sets STATIC_DIR to the built React
# bundle. The same process then answers the site and the API from one origin, so the
# browser's relative /api calls resolve with no CORS and no second host to keep in sync.
# Left unset, this does nothing: local development keeps using the dev server proxy.
#
# The cache policy is not decoration. Every deploy renames `main.<hash>.js` and deletes the old
# one, so a browser that keeps `index.html` from the previous deploy asks for a script that now
# 404s: the site appears not to load until the page is requested a second time, and every deploy
# brings the fault back. So the HTML is revalidated on every request - cheap, because its ETag
# answers 304 - while the hashed bundle is cached hard, which is safe precisely because its name
# changes with its content. A stale bundle name stays a 404 rather than being answered with HTML.
_HTML_CACHE = "no-cache, must-revalidate"
_ASSET_CACHE = "public, max-age=31536000, immutable"

# The content type of a file we serve from `STATIC_DIR` is stated here rather than left to
# `mimetypes`. The image this runs on is `python:3.12-slim`, which carries no `/etc/mime.types`,
# and the table built into that Python has no entry for WebP: every photograph under
# `public/examples/` was answered as `text/plain`. That was survivable only because the response
# carried no `X-Content-Type-Options`, leaving the browser free to sniff an image out of a text
# response - a favour no browser owes us, and one that ends the day someone sets `nosniff` on the
# host. So the types below are explicit, and `nosniff` is now sent with them: a wrong type is a
# visible fault here rather than a silent rescue. Anything unrecognised is served as a download
# (`application/octet-stream`) rather than guessed at.
_MEDIA_TYPES = {
    ".avif": "image/avif",
    ".css": "text/css; charset=utf-8",
    ".eot": "application/vnd.ms-fontobject",
    ".gif": "image/gif",
    ".htm": "text/html; charset=utf-8",
    ".html": "text/html; charset=utf-8",
    ".ico": "image/x-icon",
    ".jpeg": "image/jpeg",
    ".jpg": "image/jpeg",
    ".js": "text/javascript; charset=utf-8",
    ".json": "application/json",
    ".map": "application/json",
    ".mjs": "text/javascript; charset=utf-8",
    ".mp4": "video/mp4",
    ".otf": "font/otf",
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".svg": "image/svg+xml",
    ".ttf": "font/ttf",
    ".txt": "text/plain; charset=utf-8",
    ".webm": "video/webm",
    ".webmanifest": "application/manifest+json",
    ".webp": "image/webp",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".xml": "application/xml",
}
_NO_SNIFF = {"X-Content-Type-Options": "nosniff"}


def media_type_for(path: str) -> str:
    """The content type to answer `path` with, without asking the host what it thinks."""
    import mimetypes

    extension = os.path.splitext(path)[1].lower()
    if extension in _MEDIA_TYPES:
        return _MEDIA_TYPES[extension]
    guessed = mimetypes.guess_type(path)[0]
    return guessed or "application/octet-stream"


def mount_site(target, root: str) -> None:
    """Serve a built React bundle from `root`, with a cache policy that survives a deploy."""
    from fastapi.staticfiles import StaticFiles
    from starlette.responses import FileResponse

    asset_dir = os.path.join(root, "static")
    if os.path.isdir(asset_dir):
        target.mount("/static", StaticFiles(directory=asset_dir), name="static")

        @target.middleware("http")
        async def _hashed_assets_are_immutable(request, call_next):
            response = await call_next(request)
            if request.url.path.startswith("/static/") and "cache-control" not in response.headers:
                response.headers["cache-control"] = _ASSET_CACHE
            return response

    root_abs = os.path.abspath(root)
    index_file = os.path.join(root_abs, "index.html")

    @target.get("/{full_path:path}", include_in_schema=False)
    def serve_site(request: Request, full_path: str):
        """Serve a built file when it exists, otherwise render route-aware SEO head & hand off to React."""
        if full_path.startswith(("api/", "static/")):
            raise HTTPException(status_code=404, detail="Not found")
        if full_path:
            candidate = os.path.abspath(os.path.join(root_abs, full_path))
            if candidate.startswith(root_abs + os.sep) and os.path.isfile(candidate):
                return FileResponse(
                    candidate,
                    media_type=media_type_for(candidate),
                    headers={"Cache-Control": _HTML_CACHE, **_NO_SNIFF},
                )
        try:
            with open(index_file, "r", encoding="utf-8") as fp:
                raw_html = fp.read()
            with Session(engine) as session:
                hydrated = seo.render_html_for_path(session, request.url.path, raw_html)
            return HTMLResponse(
                content=hydrated,
                headers={"Cache-Control": _HTML_CACHE, **_NO_SNIFF},
            )
        except Exception:
            logger.warning("SEO HTML hydration failed for %s; serving static index.html", request.url.path, exc_info=True)
            return FileResponse(
                index_file,
                media_type="text/html; charset=utf-8",
                headers={"Cache-Control": _HTML_CACHE, **_NO_SNIFF},
            )


_static_root = os.environ.get("STATIC_DIR", "").strip()
if _static_root and os.path.isdir(_static_root):
    mount_site(app, _static_root)
