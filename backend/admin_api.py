"""Admin routes: offer pipeline (CSV preview/import, publish, pause), the lead inbox (Checkpoint 7)
and coming-soon interest with its per-city demand counts, the signal for where to onboard shops.

Protected by a bearer ADMIN_TOKEN. If ADMIN_TOKEN is not set the routes are disabled (fail closed).
Imports create drafts only; the lead routes are read-only.
"""
import hmac
import os
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from db import get_session
from models import City, InterestRegistration, Lead, ShopOffer
from sqlalchemy.orm import joinedload
import interest
import leads
import offers


def require_admin(authorization: str = Header(default="")):
    token = os.environ.get("ADMIN_TOKEN", "")
    supplied = authorization[7:] if authorization.lower().startswith("bearer ") else ""
    if not token or not supplied or not hmac.compare_digest(token, supplied):
        raise HTTPException(status_code=401, detail="Admin token required")


router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _summary(results, saved_rows=frozenset()):
    return {
        "rows": [{"row": r["row"], "shop_slug": r["values"]["shop_slug"], "shop_name": r["shop_name"],
                  "tire_size": r["values"]["tire_size"], "package_type": r["values"]["package_type"],
                  "brand": r["values"]["brand"], "status": "valid" if r["valid"] else "invalid",
                  "valid": r["valid"], "errors": r["errors"], "saved_as_draft": r["row"] in saved_rows}
                 for r in results],
        "valid_count": sum(r["valid"] for r in results),
        "invalid_count": sum(not r["valid"] for r in results),
    }


@router.post("/offers/import")
async def import_offers(request: Request, confirm: bool = Query(False), session: Session = Depends(get_session)):
    """Body is the raw CSV text. confirm=false previews; confirm=true saves valid rows as drafts."""
    content = (await request.body()).decode("utf-8-sig")
    try:
        results = offers.preview_csv(session, content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    saved = set()
    if confirm:
        offers.import_valid_rows(session, results)
        saved = {r["row"] for r in results if r["valid"]}
        session.commit()
    body = _summary(results, saved)
    body["created_drafts"] = len(saved)
    body["confirmed"] = confirm
    return body


def _get(session: Session, offer_id: UUID) -> ShopOffer:
    offer = session.get(ShopOffer, offer_id)
    if offer is None:
        raise HTTPException(status_code=404, detail="Offer not found")
    return offer


@router.get("/offers")
def list_offers(status: str = "", session: Session = Depends(get_session)):
    q = select(ShopOffer).order_by(ShopOffer.created_at.desc())
    if status:
        q = q.where(ShopOffer.status == status)
    return {"offers": [{"id": str(o.id), "shop": o.shop.name, "city": o.shop.city.name, "status": o.status,
                        "package_type": o.package_type, "tire_sizes": o.tire_sizes, "brand": o.brand,
                        "brand_tier": o.brand_tier, "condition": o.condition,
                        "price_all_in_cents": o.price_all_in_cents,
                        "valid_until": o.valid_until.date().isoformat() if o.valid_until else None,
                        "why_not_public": offers.why_not_public(session, o)}
                       for o in session.scalars(q).all()]}


@router.post("/offers/{offer_id}/publish")
def publish(offer_id: UUID, session: Session = Depends(get_session)):
    offer = _get(session, offer_id)
    reasons = offers.publish_offer(session, offer)
    if reasons:
        raise HTTPException(status_code=422, detail=reasons)
    session.commit()
    return {"id": str(offer.id), "status": offer.status}


@router.post("/offers/{offer_id}/pause")
def pause(offer_id: UUID, session: Session = Depends(get_session)):
    offer = _get(session, offer_id)
    offer.status = "inactive"
    session.commit()
    return {"id": str(offer.id), "status": offer.status}


# ---- Checkpoint 7: lead view (read-only) ----

@router.get("/leads")
def list_leads(status: str = Query("", pattern="^$|^(new|matched|quoted|booked|completed|lost|needs_operator_review)$"),
               city: str = Query("", max_length=120),
               limit: int = Query(50, ge=1, le=200),
               session: Session = Depends(get_session)):
    """Newest first. The operator alert links here; nothing on this route writes."""
    q = select(Lead).options(joinedload(Lead.requested_city)).order_by(Lead.created_at.desc()).limit(limit)
    if status:
        q = q.where(Lead.status == status)
    if city:
        q = q.join(City, City.id == Lead.requested_city_id).where(City.slug == city.lower())
    rows = session.scalars(q).unique().all()
    return {"leads": [leads.serialize_lead(lead, lead.requested_city) for lead in rows],
            "count": len(rows)}


@router.get("/leads/{lead_id}")
def get_lead(lead_id: UUID, session: Session = Depends(get_session)):
    lead = session.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return leads.serialize_lead(lead, session.get(City, lead.requested_city_id))


@router.get("/interest")
def list_interest(city: str = Query("", max_length=120),
                  limit: int = Query(50, ge=1, le=200),
                  session: Session = Depends(get_session)):
    """Registrations plus demand per city. Read-only: interest is never routed, quoted or booked."""
    q = select(InterestRegistration).order_by(InterestRegistration.created_at.desc()).limit(limit)
    if city:
        match = session.scalar(select(City).where(City.slug == city.lower()))
        if match is None:
            raise HTTPException(status_code=404, detail="City not found")
        q = q.where(InterestRegistration.city_id == match.id)
    rows = session.scalars(q).all()
    cities = {c.id: c for c in session.scalars(select(City)).all()}
    return {
        "registrations": [interest.serialize(row, cities.get(row.city_id)) for row in rows],
        "count": len(rows),
        "demand_by_city": interest.demand_by_city(session),
    }
