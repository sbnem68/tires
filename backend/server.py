"""Tires4Today API.

Checkpoint 0: health + staging-only architecture review.
Checkpoint 1: public read-only location API (see public_api.py).
"""
import logging
import os
from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from sqlalchemy import func, inspect, select, text
from sqlalchemy.orm import Session, selectinload
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware

import settings
from db import engine, get_session
from models import Base, City, Install, Lead, MarketGroup, Prospect, ProvinceConfig, Quote, Shop, ShopOffer
from admin_api import router as admin_router
from public_api import router as public_router
from seed import location_totals

app = FastAPI(title="Tires4Today Tire Match API")
api = APIRouter(prefix="/api")
logger = logging.getLogger("tires4today")
logging.basicConfig(level=logging.INFO)


@api.get("/health")
def health(session: Session = Depends(get_session)):
    """Liveness + database + migration check. Used by the host's health probe."""
    try:
        session.execute(text("SELECT 1"))
        revision = session.execute(text("SELECT version_num FROM alembic_version")).scalar_one_or_none()
    except Exception as exc:  # report, never leak connection details
        logger.error("health check failed: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Database unavailable or not migrated")
    return {"status": "ok", "database": "connected", "migration_revision": revision,
            "environment": settings.APP_ENV}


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
app.include_router(public_router)
app.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Single-service deploy: serve the built React app (frontend/build) at the domain root.
# API routes above take precedence; unknown non-API paths fall back to index.html (SPA routing).
FRONTEND_BUILD = Path(os.environ.get("FRONTEND_BUILD_DIR", Path(__file__).parent.parent / "frontend" / "build"))
if (FRONTEND_BUILD / "index.html").exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_BUILD / "static"), name="static")

    @app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (FRONTEND_BUILD / path).resolve()
        if path and candidate.is_file() and FRONTEND_BUILD.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(FRONTEND_BUILD / "index.html")
