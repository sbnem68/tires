"""Admin routes: offer pipeline (CSV preview/import, publish, pause), the lead inbox (Checkpoint 7),
coming-soon interest with its per-city demand counts, the prospect list that turns that demand into
shop onboarding, and the availability / quote / booking conversation (Checkpoint 8).

Protected by a bearer ADMIN_TOKEN. If ADMIN_TOKEN is not set the routes are disabled (fail closed).
Imports create drafts only. The lead inbox is read-only; the only lead routes that write are the ones
that record a conversation with a shop, a quote, or a booking that follows from it.
"""
import os
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, UploadFile
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from db import get_session
from models import City, EmailMessage, EmailOutbox, Install, InterestRegistration, Lead, Prospect, Shop, ShopOffer
from sqlalchemy.orm import joinedload
import adminauth
import agent_ops
import intake
import link_check
import locations as location_rules
import interest
import leads
import links as link_rules
import metrics as metrics_rules
import channels as channel_rules
import offers
import outreach as outreach_rules
import notifications
import site_domain
import missed_demand as missed_demand_rules
import pipeline as pipeline_rules
import desk as desk_rules
import city_launch
import email_outbox
import privacy
import logging

log = logging.getLogger(__name__)
import email_settings
import emails as email_rules
import relay
import photos as photo_rules
import prospects as prospect_rules
import receipt as receipt_rules
import reminders as reminder_rules
import referrals as referral_rules
import quotes as quote_rules
import routing
import shop_apply
import scheduler_clock
import shop_history
import throttle
import visits as visit_rules


# Every path an unattended `scheduler` account may reach: the Monday receipts, the daily nudges, the
# post-visit check-ins, and the email-outbox drain that is the guarantee behind a booking release. Each
# is a run the clock starts, and each is idempotent. Any other admin route is closed to it, so a
# credential that leaks can start a scheduled run and cannot read a lead, change a shop or hand out
# access. The paths are listed one by one on purpose: a scheduler token is refused by default.
SCHEDULER_PATHS = frozenset({"/api/admin/receipts/due", "/api/admin/receipts/run",
                            "/api/admin/nudges/due", "/api/admin/nudges/run",
                            "/api/admin/checkins/run",
                            "/api/admin/reminders/due", "/api/admin/reminders/run",
                            "/api/admin/email-outbox/status", "/api/admin/email-outbox/drain"})


def require_admin(request: Request, authorization: str = Header(default=""),
                  session: Session = Depends(get_session)) -> adminauth.Who:
    """Who is making this request. An account token first, then the bootstrap shared token.

    Returns the identity so a route can record the person, and so account management can require an
    owner. Nothing about which tokens exist is revealed: every refusal is the same 401.
    """
    supplied = authorization[7:] if authorization.lower().startswith("bearer ") else ""
    caller = throttle.caller_key(request.headers, request.client)
    wait = throttle.attempts.wait_for(caller)
    if wait > 0:
        # Refused before the token is even looked at: past the limit, every answer is the same wait.
        raise HTTPException(status_code=429, headers={"Retry-After": str(int(wait) + 1)},
                            detail="Too many failed sign-in attempts. Wait a few minutes and try again.")
    who = adminauth.who_from_token(session, supplied) if supplied else None
    if who is None:
        throttle.attempts.fail(caller)
        raise HTTPException(status_code=401, detail="Admin token required")
    if session.dirty:
        # `authenticate()` / `_session_user()` updates `last_seen_at` at most once per 10 minutes.
        # Commit that single timestamp now so a slow read route never holds an uncommitted row lock
        # on `admin_users` / `admin_sessions` and stalls parallel `/api/admin/*` requests.
        session.commit()
    throttle.attempts.clear(caller)
    if who.role == "scheduler" and request.url.path.rstrip("/") not in SCHEDULER_PATHS:
        # 403, not 401: the credential is real, it is simply not allowed to be here.
        raise HTTPException(status_code=403,
                            detail="This account can only start scheduled runs.")
    if who.role == "scheduler":
        # The clock proves itself here, before the run does anything, and only on a path it is allowed to
        # reach: a refused call must not be able to make a misconfigured clock look alive. One row per
        # scheduled call is what lets the readiness readout say whether the clocks ran often enough
        # instead of guessing (AG-0355). Committed now because several scheduled routes are reads that
        # never commit, and a heartbeat must not depend on the run it observed having work to do.
        scheduler_clock.record_run(session, request.url.path, account=who.name)
        session.commit()
    return who


def require_owner(who: adminauth.Who = Depends(require_admin)) -> adminauth.Who:
    """Handing out access is its own permission, not something every operator inherits."""
    if not who.is_owner:
        raise HTTPException(status_code=403,
                            detail="This account cannot manage accounts. Ask an owner.")
    return who


router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.get("/me")
def who_am_i(who: adminauth.Who = Depends(require_admin)):
    """Who this token belongs to. The sign-in screen calls this and nothing else.

    It is the only admin route that returns the caller's own identity, and it returns no token, so a
    signed-in screen can say a name without holding anything it did not already hold.
    """
    return {"name": who.name, "role": who.role, "email": who.email, "legacy": who.legacy,
            "can_manage_accounts": who.is_owner}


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
    rows = session.scalars(q).all()
    now = datetime.now(timezone.utc)
    return {"offers": [{"id": str(o.id), "shop_id": str(o.shop_id), "shop": o.shop.name, "city": o.shop.city.name, "status": o.status,
                        "package_type": o.package_type, "tire_sizes": o.tire_sizes, "brand": o.brand,
                        "brand_tier": o.brand_tier, "condition": o.condition,
                        "price_all_in_cents": o.price_all_in_cents,
                        "valid_until": o.valid_until.date().isoformat() if o.valid_until else None,
                        "confirmed_at": o.confirmed_at.isoformat() if o.confirmed_at else None,
                        "is_fresh": offers.is_fresh(o, now),
                        "photos": photo_rules.coverage(session, o),
                        "updated_at": o.updated_at.date().isoformat() if o.updated_at else None,
                        "why_not_public": offers.why_not_public(session, o)}
                       for o in rows]}


@router.post("/offers/{offer_id}/publish")
def publish(offer_id: UUID, session: Session = Depends(get_session)):
    offer = _get(session, offer_id)
    reasons = offers.publish_offer(session, offer)
    if reasons:
        raise HTTPException(status_code=422, detail=reasons)
    # A shop's later prices wait on this check. Telling the shop it is now showing closes the "quick
    # check" loop that previously ended in silence, so a published price cannot be mistaken for a broken
    # one. Deduped per offer, so a re-publish cannot re-announce it.
    email_rules.shop_offer_published(session, offer)
    session.commit()
    return {"id": str(offer.id), "status": offer.status}


@router.post("/offers/{offer_id}/pause")
def pause(offer_id: UUID, session: Session = Depends(get_session)):
    offer = _get(session, offer_id)
    offer.status = "inactive"
    session.commit()
    return {"id": str(offer.id), "status": offer.status}


# ---- Offer photographs: the pictures a shop sent with the set ----
#
# A shop sends 3 to 11 pictures; the operator loads them here. They are public once the offer is
# public, because they are what the driver is choosing between - there is no separate "publish the
# photos" step to forget. Fewer than 3 is reported back as `needs_more` rather than refused.

def _offer_or_404(session: Session, offer_id: UUID) -> ShopOffer:
    offer = session.get(ShopOffer, offer_id)
    if offer is None:
        raise HTTPException(status_code=404, detail="Offer not found")
    return offer


def _photo_error(exc: "photo_rules.PhotoError"):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/offers/{offer_id}/photos")
def list_offer_photos(offer_id: UUID, session: Session = Depends(get_session)):
    offer = _offer_or_404(session, offer_id)
    return {"photos": photo_rules.serialize_many(photo_rules.photos_of(session, offer.id)),
            "coverage": photo_rules.coverage(session, offer)}


@router.post("/offers/{offer_id}/photos")
async def upload_offer_photo(offer_id: UUID, file: UploadFile = File(...),
                             caption: str = Form(default=""),
                             session: Session = Depends(get_session)):
    """Attach one picture. The file is decoded, re-encoded without metadata and shrunk first."""
    offer = _offer_or_404(session, offer_id)
    raw = await file.read()
    try:
        result = photo_rules.add(session, offer, raw, caption)
    except photo_rules.PhotoError as exc:
        session.commit()  # nothing new was written, but the attempt belongs on the record
        _photo_error(exc)
    session.commit()
    return result


@router.delete("/offers/{offer_id}/photos/{photo_id}")
def delete_offer_photo(offer_id: UUID, photo_id: UUID, session: Session = Depends(get_session)):
    offer = _offer_or_404(session, offer_id)
    try:
        result = photo_rules.remove(session, offer, photo_id)
    except photo_rules.PhotoError as exc:
        _photo_error(exc)
    session.commit()
    return result


@router.post("/offers/{offer_id}/photos/order")
async def reorder_offer_photos(offer_id: UUID, request: Request,
                               session: Session = Depends(get_session)):
    """Set the order. Position 1 is the picture the driver sees first."""
    offer = _offer_or_404(session, offer_id)
    body = await _body(request)
    ids = body.get("photo_ids") or []
    try:
        result = photo_rules.reorder(session, offer, ids)
    except photo_rules.PhotoError as exc:
        _photo_error(exc)
    session.commit()
    return result


# ---- Checkpoint 7: lead view (read-only) ----

@router.post("/prospects/import")
async def import_prospects(request: Request, confirm: bool = Query(False),
                           session: Session = Depends(get_session)):
    """Body is the raw CSV text of a shop list. confirm=false previews; confirm=true saves new rows.

    A row that already exists for its city (same name or phone) is reported as a duplicate and skipped,
    so re-importing a corrected list is safe and never doubles the pipeline.
    """
    content = (await request.body()).decode("utf-8-sig")
    try:
        results = prospect_rules.preview(session, content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    created = 0
    if confirm:
        created = prospect_rules.save(session, results)
        session.commit()
    return {
        "confirmed": confirm,
        "created": created,
        "rows": [{"row": r["row"], "business_name": r["values"]["business_name"],
                  "city": r["values"]["city_name"] or r["values"]["city"],
                  "phone": r["values"]["phone"], "contact_status": r["values"]["contact_status"],
                  "valid": r["valid"], "duplicate": r["duplicate"], "errors": r["errors"]}
                 for r in results],
        "valid_count": sum(1 for r in results if r["valid"]),
        "duplicate_count": sum(1 for r in results if r["duplicate"]),
        "invalid_count": sum(1 for r in results if r["errors"]),
    }


@router.get("/prospects")
def list_prospects(city: str = Query("", max_length=120),
                   status: str = Query("", max_length=40),
                   limit: int = Query(200, ge=1, le=1000),
                   offset: int = Query(0, ge=0),
                   search: str = Query("", max_length=200),
                   session: Session = Depends(get_session)):
    """Search the entire call list before paging, not merely the first 200 rows."""
    q = select(Prospect)
    if city:
        match = session.scalar(select(City).where(City.slug == city.lower()))
        if match is None:
            raise HTTPException(status_code=404, detail="City not found")
        q = q.where(Prospect.city_id == match.id)
    if status:
        q = q.where(Prospect.contact_status == status)
    if search.strip():
        term = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{term}%"
        q = q.where(or_(
            Prospect.business_name.ilike(pattern, escape="\\"),
            Prospect.phone.ilike(pattern, escape="\\"),
            Prospect.address.ilike(pattern, escape="\\"),
            Prospect.notes.ilike(pattern, escape="\\"),
            Prospect.city_id.in_(select(City.id).where(City.name.ilike(pattern, escape="\\"))),
        ))
    total = session.scalar(select(func.count()).select_from(q.subquery())) or 0
    cities = {c.id: c for c in session.scalars(select(City)).all()}
    rows = session.scalars(q.order_by(Prospect.business_name, Prospect.id).offset(offset).limit(limit)).all()
    return {
        "prospects": [prospect_rules.serialize(row, cities.get(row.city_id)) for row in rows],
        "count": len(rows), "total": total, "offset": offset,
        "cities": prospect_rules.onboarding_summary(session),
    }


def _prospect(session: Session, prospect_id: UUID) -> Prospect:
    prospect = session.get(Prospect, prospect_id)
    if prospect is None:
        raise HTTPException(status_code=404, detail="Prospect not found")
    return prospect


@router.patch("/prospects/{prospect_id}")
async def update_prospect(prospect_id: UUID, request: Request,
                          session: Session = Depends(get_session)):
    """Record a call: the contact status and the operator's note. Nothing else is editable here."""
    prospect = _prospect(session, prospect_id)
    try:
        prospect_rules.update(session, prospect, await request.json())
    except prospect_rules.ProspectError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    session.commit()
    session.refresh(prospect)
    return prospect_rules.serialize(prospect, session.get(City, prospect.city_id))


@router.post("/prospects/{prospect_id}/convert")
async def convert_prospect(prospect_id: UUID, request: Request,
                           session: Session = Depends(get_session)):
    """The shop said yes: create the partner record, still `onboarding` and not public.

    This is the step that turns a call list into a partner. It publishes nothing: offers still have to
    be agreed and imported before a driver can see anything.
    """
    prospect = _prospect(session, prospect_id)
    try:
        body = await request.json()
    except Exception:
        body = {}
    try:
        shop = prospect_rules.convert(session, prospect, body if isinstance(body, dict) else {})
    except prospect_rules.ProspectError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    session.commit()
    return {"shop": {"id": str(shop.id), "name": shop.name, "slug": shop.slug, "status": shop.status,
                     "email": shop.email,
                     "counter_contact_name": shop.counter_contact_name,
                     "install_capacity_per_day": shop.install_capacity_per_day,
                     "has_intake_link": bool(shop.intake_token),
                     "intake_url": intake.intake_url(shop) if shop.intake_token else None,
                     "start_url": intake.intake_url(shop, "/start") if shop.intake_token else None,
                     "city": (session.get(City, shop.city_id).name if shop.city_id else None)},
            "prospect": prospect_rules.serialize(prospect, session.get(City, prospect.city_id))}


@router.get("/prospects/{prospect_id}/pitch-kit")
def prospect_pitch_kit(
    prospect_id: UUID,
    days: int = Query(30, ge=1, le=365),
    session: Session = Depends(get_session),
):
    """Honest, live call/email/DM/dead-stock pitch scripts for a prospective shop (zero driver PII)."""
    prospect = _prospect(session, prospect_id)
    return prospect_rules.build_pitch_kit(session, prospect, days=days)


@router.post("/prospects/{prospect_id}/send-pitch")
def send_prospect_pitch(
    prospect_id: UUID,
    days: int = Query(30, ge=1, le=365),
    session: Session = Depends(get_session),
):
    """Email the 'reply with 1 photo' teaser note to a prospective shop with an email on file."""
    import audience as audience_rules
    prospect = _prospect(session, prospect_id)
    try:
        result = prospect_rules.send_pitch_email(session, prospect, days=days)
    except prospect_rules.ProspectError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except audience_rules.MailingAddressMissing as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    session.commit()
    return result


@router.get("/outreach-suppressions")
def list_outreach_suppressions(include_released: bool = Query(False),
                               session: Session = Depends(get_session)):
    """Addresses that asked us to stop outreach, with the source of each request."""
    return outreach_rules.listing(session, include_released=include_released)


@router.post("/outreach-suppressions")
async def add_outreach_suppression(request: Request, session: Session = Depends(get_session),
                                   who: adminauth.Who = Depends(require_admin)):
    """Record a do-not-contact request a person took by phone, mail, or reply."""
    body = await _body(request)
    try:
        result = outreach_rules.suppress(
            session, body.get("email"),
            reason=str(body.get("reason") or "operator_request"),
            source=str(body.get("source") or "admin"),
            source_detail=str(body.get("source_detail") or ""),
            note=str(body.get("note") or ""),
            actor=who.name,
        )
    except outreach_rules.OutreachError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return result


@router.post("/outreach-suppressions/{suppression_id}/release")
async def release_outreach_suppression(suppression_id: UUID, request: Request,
                                       session: Session = Depends(get_session),
                                       who: adminauth.Who = Depends(require_admin)):
    """Release an address only with a recorded reason; the original request stays in the history."""
    body = await _body(request)
    try:
        result = outreach_rules.release(
            session, suppression_id, actor=who.name,
            note=str(body.get("note") or ""),
        )
    except outreach_rules.OutreachError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return result


@router.get("/audience/segments")
def audience_segments(
    city: str = Query("", max_length=120),
    days: int = Query(365, ge=1, le=730),
    session: Session = Depends(get_session),
):
    """Aggregate, zero-PII CASL-opted-in audience cohorts for shop recruiting & sponsor pitches."""
    import audience as audience_rules
    return audience_rules.segments_report(session, city_slug=city or None, days=days)


@router.get("/audience/rack-drop-preview")
def rack_drop_preview(
    shop_id: UUID,
    cooldown_days: int = Query(14, ge=1, le=90),
    session: Session = Depends(get_session),
):
    """Preview how many opted-in local drivers match one shop's fresh rack offers (no emails leaked)."""
    import audience as audience_rules
    shop = session.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status_code=404, detail="Shop not found")
    return audience_rules.rack_drop_candidates(session, shop, cooldown_days=cooldown_days)


@router.post("/audience/rack-drop-send")
async def rack_drop_send(
    request: Request,
    session: Session = Depends(get_session),
):
    """Send a Tires4Today-branded Rack Drop alert to opted-in drivers matching a shop's live sizes."""
    import audience as audience_rules
    try:
        body = await request.json()
    except Exception:
        body = {}
    shop_id_raw = (body or {}).get("shop_id")
    if not shop_id_raw:
        raise HTTPException(status_code=422, detail="shop_id is required.")
    try:
        shop = session.get(Shop, UUID(str(shop_id_raw)))
    except ValueError:
        raise HTTPException(status_code=422, detail="shop_id is not a valid UUID.")
    if shop is None:
        raise HTTPException(status_code=404, detail="Shop not found")
    offer_ids = body.get("offer_ids") if isinstance(body.get("offer_ids"), list) else None
    cooldown = int(body.get("cooldown_days") or 14)
    try:
        result = audience_rules.send_rack_drop(session, shop, offer_ids=offer_ids, cooldown_days=cooldown)
    except audience_rules.MailingAddressMissing as exc:
        # Nothing was sent: refusing loudly beats shipping commercial email with no sender address.
        raise HTTPException(status_code=409, detail=str(exc))
    session.commit()
    return result


@router.get("/leads")
def list_leads(status: str = Query("", pattern="^$|^(new|matched|quoted|booked|completed|lost|needs_operator_review)$"),
               city: str = Query("", max_length=120),
               limit: int = Query(50, ge=1, le=200),
               include_demo: Optional[bool] = Query(None),
               session: Session = Depends(get_session)):
    """Newest first. The operator alert links here; nothing on this route writes."""
    import settings

    show_demo = (not settings.is_production()) if include_demo is None else bool(include_demo)
    q = select(Lead).options(joinedload(Lead.requested_city)).order_by(Lead.created_at.desc()).limit(limit)
    if status:
        q = q.where(Lead.status == status)
    if city:
        q = q.join(City, City.id == Lead.requested_city_id).where(City.slug == city.lower())
    if not show_demo:
        q = q.where(Lead.is_demo.is_(False))
    rows = session.scalars(q).unique().all()
    return {"leads": [leads.serialize_lead(lead, lead.requested_city) for lead in rows],
            "count": len(rows), "include_demo": show_demo}


@router.post("/leads/{lead_id}/close")
async def close_lead(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                     who: adminauth.Who = Depends(require_admin)):
    """Dismiss or close an open/stale lead as lost with an explicit recorded reason."""
    lead = _lead_or_404(session, lead_id)
    body = await _body(request)
    reason = str(body.get("reason") or "").strip()
    try:
        serialized = leads.close_lead(session, lead, reason=reason, actor=who.name)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    session.commit()
    return {"lead": serialized}


@router.get("/metrics")
def conversion_metrics(days: int = Query(30, ge=1, le=365),
                       city: str = Query("", max_length=120),
                       include_demo: bool = Query(False),
                       session: Session = Depends(get_session)):
    """The funnel: requests through to fittings, counted per lead and never per row.

    Read-only, first-party, and deliberately narrow: no cookie, no pixel and no visitor-level data
    leaves this endpoint. Demo rows are excluded unless asked for by name.
    """
    city_id = None
    if city:
        match = session.scalar(select(City).where(City.slug == city.lower()))
        if match is None:
            raise HTTPException(status_code=404, detail="City not found")
        city_id = match.id
    return metrics_rules.funnel(session, days=days, city_id=city_id, include_demo=include_demo)


@router.get("/channels")
def channel_activity(days: int = Query(30, ge=1, le=365),
                     city: str = Query("", max_length=120),
                     session: Session = Depends(get_session)):
    """Aggregate request and recorded-install activity; no contact details or writes."""
    city_id = None
    if city:
        match = session.scalar(select(City).where(City.slug == city.strip().lower()))
        if match is None:
            raise HTTPException(status_code=404, detail="City not found")
        city_id = match.id
    return channel_rules.report(session, days=days, city_id=city_id)


def _real_city_offers(city_slug: str):
    """Live city-wall offers that belong to real shops, in every environment.

    `city_offers_query` hides demo rows only in production. Anything that leaves the building as an
    advertisement must hide them on staging too, or invented prices get published as real ones.
    """
    return offers.city_offers_query(city_slug, limit=offers.MAX_CITY_OFFERS).where(
        ShopOffer.is_demo.is_(False), Shop.is_demo.is_(False))


def _public_base_url() -> str:
    return (notifications.public_app_url() or site_domain.DEFAULT_URL).rstrip("/")


@router.get("/links")
def tracked_links(city: str = Query(..., min_length=1, max_length=120),
                  session: Session = Depends(get_session)):
    """Tracked links for one city, plus the QR code for the printed one. Read-only."""
    match = session.scalar(select(City).where(City.slug == city.strip().lower()))
    if match is None:
        raise HTTPException(status_code=404, detail="City not found")
    base = _public_base_url()
    now = datetime.now(timezone.utc)
    built = [link_rules.tracked_link(base, match.slug, channel, now) for channel in link_rules.CHANNELS]
    for item in built:
        if item["channel"] == "qr":
            item["qr_svg"] = link_rules.qr_svg(item["url"])
    return {
        "city": {"slug": match.slug, "name": match.name, "launch_status": match.launch_status,
                 "public_listing_enabled": match.public_listing_enabled},
        "base_url": base,
        "real_price_count": len(session.scalars(_real_city_offers(match.slug)).unique().all()),
        "links": built,
    }


@router.get("/pipeline")
def pipeline_board(city: str = Query("", max_length=120),
                   limit: int = Query(200, ge=1, le=pipeline_rules.MAX_LIMIT),
                   include_demo: Optional[bool] = Query(None),
                   session: Session = Depends(get_session)):
    """Every request in the stage it stands in, oldest first inside each stage.

    Read-only and index-only: no contact detail leaves this route, so the board can be shown on a
    second screen without putting a driver's phone number on it. The lead's own panel stays the one
    place a lead is read in full.
    """
    match = None
    if city:
        match = session.scalar(select(City).where(City.slug == city.lower()))
        if match is None:
            raise HTTPException(status_code=404, detail="City not found")
    return pipeline_rules.board(session, city=match, limit=limit, include_demo=include_demo)


@router.get("/missed-demand")
def missed_demand(days: int = Query(missed_demand_rules.DEFAULT_DAYS, ge=1,
                                   le=missed_demand_rules.MAX_DAYS),
                  city: str = Query("", max_length=120),
                  session: Session = Depends(get_session)):
    """Where drivers asked for a size and no shop in their city has a live price for it.

    Read-only and count-only: a size, a city and how many drivers asked. No contact detail leaves this
    route, so the signal can sit on a second screen. Two figures are returned and never added together -
    sizes nobody prices today, and requests that ended without an install in the window - because only
    the first is a supply gap the desk can close with a phone call.
    """
    match = None
    if city:
        match = session.scalar(select(City).where(City.slug == city.lower()))
        if match is None:
            raise HTTPException(status_code=404, detail="City not found")
    return missed_demand_rules.report(session, days=days, city=match)


@router.get("/leads/{lead_id}")
def get_lead(lead_id: UUID, session: Session = Depends(get_session)):
    lead = session.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return leads.serialize_lead(lead, session.get(City, lead.requested_city_id))


# ---- Checkpoint 8: the availability conversation (asked -> answered -> bookable) ----

def _lead_or_404(session: Session, lead_id: UUID, *, for_update: bool = False) -> Lead:
    lead = session.get(Lead, lead_id, with_for_update=for_update)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


def _routing_error(exc: "routing.RoutingError"):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


async def _body(request: Request) -> dict:
    try:
        body = await request.json()
    except Exception:
        return {}
    return body if isinstance(body, dict) else {}


@router.get("/leads/{lead_id}/availability")
def get_availability(lead_id: UUID, session: Session = Depends(get_session)):
    """What can be asked, what was asked, what the shop said, and what still blocks a booking."""
    return routing.availability_state(session, _lead_or_404(session, lead_id))


@router.post("/leads/{lead_id}/assign")
async def assign_lead(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                      who: adminauth.Who = Depends(require_admin)):
    """Choose the shop to ask. With no body, the best agreed offer in the city is chosen for you."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    body = await _body(request)
    try:
        result = routing.assign(session, lead, body.get("shop_id"), body.get("offer_id"),
                                actor=who.name, reason=body.get("reason"))
    except routing.RoutingError as exc:
        _routing_error(exc)
    session.commit()
    return result


@router.post("/leads/{lead_id}/verify-legacy-offer")
async def verify_legacy_offer(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                              who: adminauth.Who = Depends(require_admin)):
    """Repair only a missing historical assignment after an operator verifies the original set."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    body = await _body(request)
    if lead.assigned_offer_id is not None or not lead.assigned_shop_id or not lead.shop_confirmed_at:
        raise HTTPException(status_code=409, detail="This lead does not need a legacy offer repair.")
    if body.get("verified") is not True:
        raise HTTPException(status_code=422, detail="Confirm you verified the set the shop actually answered.")
    try:
        offer_id = UUID(str(body.get("offer_id") or ""))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Choose an offer.") from exc
    from models import ShopOffer
    offer = session.get(ShopOffer, offer_id)
    if offer is None or offer.shop_id != lead.assigned_shop_id:
        raise HTTPException(status_code=409, detail="That offer does not belong to the assigned shop.")
    lead.assigned_offer_id = offer.id
    routing._event(session, lead, "legacy_offer_verified", actor=who.name,
                   notes="Operator verified the originally confirmed offer; no quote was sent.",
                   payload={"offer_id": str(offer.id), "shop_id": str(lead.assigned_shop_id)})
    session.commit()
    return {"verified": True, "offer_id": str(offer.id)}


@router.post("/leads/{lead_id}/ask")
async def ask_shop(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                   who: adminauth.Who = Depends(require_admin)):
    """Send the availability request to the assigned shop, or record that it was asked by phone."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    body = await _body(request)
    try:
        if str(body.get("how") or "").lower() in ("phone", "in_person", "in person"):
            result = routing.mark_asked(session, lead, body.get("how"), actor=who.name)
        else:
            result = routing.send_alert(session, lead, actor=who.name)
    except routing.RoutingError as exc:
        session.commit()  # the failed attempt is still worth keeping on the lead
        _routing_error(exc)
    session.commit()
    return result


@router.post("/leads/{lead_id}/availability")
async def record_availability(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                              who: adminauth.Who = Depends(require_admin)):
    """Record the answer: still available, a different set, gone, or no answer yet."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    previous = (lead.shop_confirmation or {}).get("outcome")
    body = await _body(request)
    if (previous == "confirmed" and body.get("outcome") == "unavailable"
            and body.get("previous_outcome") == "confirmed" and body.get("retract_confirmed") is True):
        import shop_reply
        try:
            shop_reply.record(session, lead, "unavailable", retract_confirmed=True, actor=who.name)
        except shop_reply.ShopReplyError as exc:
            raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
        state = routing.availability_state(session, lead)
        session.commit()
        return state
    try:
        state = routing.record_answer(session, lead, body, actor=who.name, via="operator")
    except routing.RoutingError as exc:
        _routing_error(exc)
    # The answer is recorded; now let a yes draw its own quote. Never raises, and commits with the
    # answer so an operator sees one outcome, not a half-done one.
    state["auto_quote"] = quote_rules.auto_quote_after_answer(session, lead, actor=who.name)
    if (lead.shop_confirmation or {}).get("outcome") == "unavailable" and previous != "unavailable":
        state["driver_notice"] = routing.notify_unavailable(session, lead)
    session.commit()
    return state


# ---- Checkpoint 8: the quote (72 hours) and the booking that follows an accepted quote ----

def _quote_error(exc: "quote_rules.QuoteError"):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/leads/{lead_id}/quote")
def get_quote(
    lead_id: UUID,
    appointment_at: Optional[str] = Query(None, max_length=64),
    session: Session = Depends(get_session),
):
    """The quote in play, its expiry, what still blocks a booking, and optional date bay-load preview."""
    try:
        return quote_rules.state(session, _lead_or_404(session, lead_id), appointment_at=appointment_at)
    except quote_rules.QuoteError as exc:
        _quote_error(exc)


@router.post("/leads/{lead_id}/quote")
async def create_quote(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                       who: adminauth.Who = Depends(require_admin)):
    """Draw the driver-facing quote from the shop's confirmation. Needs a confirmation to exist."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    try:
        state = quote_rules.create(session, lead, await _body(request), actor=who.name)
    except quote_rules.QuoteError as exc:
        session.commit()  # a superseded or expired quote is still worth keeping
        _quote_error(exc)
    session.commit()
    return state


@router.post("/quotes/{quote_id}/send")
async def send_quote_link(quote_id: UUID, session: Session = Depends(get_session),
                          who: adminauth.Who = Depends(require_admin)):
    """Email the driver their quote link. Returns the link for the operator to read out if it fails."""
    quote = session.get(quote_rules.Quote, quote_id)
    if quote is None:
        raise HTTPException(status_code=404, detail="Quote not found")
    try:
        result = quote_rules.send_link(session, quote, actor=who.name)
    except quote_rules.QuoteError as exc:
        _quote_error(exc)
    session.commit()
    return result


@router.post("/quotes/{quote_id}/copied")
async def mark_quote_link_copied(quote_id: UUID, request: Request,
                                 session: Session = Depends(get_session),
                                 who: adminauth.Who = Depends(require_admin)):
    """Record that an operator copied a live quote link to relay manually to the driver."""
    quote = session.get(quote_rules.Quote, quote_id)
    if quote is None:
        raise HTTPException(status_code=404, detail="Quote not found")
    body = await _body(request)
    try:
        result = quote_rules.record_link_copied(
            session, quote, actor=who.name, note=body.get("note")
        )
    except quote_rules.QuoteError as exc:
        _quote_error(exc)
    session.commit()
    return result


@router.post("/quotes/{quote_id}/accept")
async def accept_quote(quote_id: UUID, request: Request, session: Session = Depends(get_session),
                       who: adminauth.Who = Depends(require_admin)):
    """Record that the driver accepted the quote, on the operator's word."""
    quote = session.get(quote_rules.Quote, quote_id)
    if quote is None:
        raise HTTPException(status_code=404, detail="Quote not found")
    lead = _lead_or_404(session, quote.lead_id, for_update=True)
    session.refresh(quote)
    try:
        state = quote_rules.accept(session, lead, quote_id, await _body(request), actor=who.name)
    except quote_rules.QuoteError as exc:
        _quote_error(exc)
    session.commit()
    return state


@router.post("/leads/{lead_id}/booking")
async def book_lead(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                    who: adminauth.Who = Depends(require_admin)):
    """Book the visit. Refused without a confirmation, and refused again without an accepted quote."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    try:
        state = quote_rules.book(session, lead, await _body(request), actor=who.name)
    except quote_rules.QuoteError as exc:
        _quote_error(exc)
    session.commit()
    # The queue is the guarantee; this is the fast path, so the driver's directions still leave during
    # the booking rather than on a schedule. A failure here leaves committed rows for the next drain and
    # must never fail a booking that has already been committed.
    try:
        email_outbox.drain(session, limit=4)
    except Exception:  # noqa: BLE001 - delivery trouble is not booking trouble
        log.exception("email outbox drain after booking failed")
        session.rollback()
    return state


@router.get("/leads/{lead_id}/visit")
def get_visit(lead_id: UUID, session: Session = Depends(get_session)):
    """Whether the visit can be recorded, and what was recorded if it already was."""
    lead = _lead_or_404(session, lead_id)
    return visit_rules.state(session, lead)


@router.post("/leads/{lead_id}/visit")
async def record_visit(lead_id: UUID, request: Request, session: Session = Depends(get_session),
                       who: adminauth.Who = Depends(require_admin)):
    """Came or did not come. The one write that turns a booking into an install or into a real no-show."""
    lead = _lead_or_404(session, lead_id, for_update=True)
    body = await _body(request)
    came = body.get("came")
    if not isinstance(came, bool):
        raise HTTPException(status_code=422, detail="Send came: true or came: false.")
    try:
        state = visit_rules.record(session, lead, came, body, actor=who.name)
    except visit_rules.VisitError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return state


@router.get("/locations")
def location_directory(session: Session = Depends(get_session)):
    """Every market group and city with real counts, its launch state, and whether it has earned the
    next city. Read-only by construction: the expansion gate is displayed, never applied, and nothing
    here can launch a city."""
    return location_rules.report(session)


@router.get("/referrals")
def list_referrals(status: str = Query("", pattern="^$|^(pending|paid|disputed)$"),
                   city: str = Query("", max_length=120),
                   week: str = Query("", max_length=10),
                   include_demo: bool = Query(False),
                   limit: int = Query(referral_rules.DEFAULT_LIMIT, ge=1,
                                      le=referral_rules.MAX_LIMIT),
                   session: Session = Depends(get_session)):
    """Every referral fee a completed install created, with what is owed and what arrived.

    Read-only and contact-free: a fee is collected because the shop agreed to it, so the driver's name
    and number are not part of this payload. Demo installs are excluded unless asked for by name,
    because a demo must never read as revenue.
    """
    week_date = None
    if week:
        try:
            week_date = date.fromisoformat(week)
        except ValueError as exc:
            raise HTTPException(status_code=422,
                                detail="week must be a date, for example 2026-12-07.") from exc
    try:
        return referral_rules.list_installs(session, status=status, city=city, week=week_date,
                                           include_demo=include_demo, limit=limit)
    except referral_rules.ReferralError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.get("/referrals/statement")
def referral_statement(shop_id: UUID = Query(...), week: str = Query(..., max_length=10),
                       session: Session = Depends(get_session)):
    """One shop's week as a statement: the referred installs, the fee for each, the total, and the
    approved payment instructions. Read-only - generating a statement never marks anything paid, and a
    missing instruction is reported as missing rather than invented."""
    try:
        return referral_rules.statement(session, shop_id, week)
    except referral_rules.ReferralError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc


@router.post("/referrals/statement/send")
async def send_referral_statement(request: Request,
                                  session: Session = Depends(get_session),
                                  who: adminauth.Who = Depends(require_admin)):
    """Email one shop's weekly referral statement through the recorded wire."""
    body = await _body(request)
    raw_shop_id = body.get("shop_id")
    week = str(body.get("week") or "").strip()[:10]
    try:
        shop_id = UUID(str(raw_shop_id))
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="shop_id must be a valid UUID.")
    try:
        result = referral_rules.send_statement_email(session, shop_id, week, actor=who.name)
    except referral_rules.ReferralError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return result


@router.post("/referrals/statement/paid")
async def mark_referral_statement_paid(request: Request,
                                       session: Session = Depends(get_session),
                                       who: adminauth.Who = Depends(require_admin)):
    """Mark every pending non-demo install in one shop-week as paid in one audited step."""
    body = await _body(request)
    raw_shop_id = body.get("shop_id")
    week = str(body.get("week") or "").strip()[:10]
    try:
        shop_id = UUID(str(raw_shop_id))
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="shop_id must be a valid UUID.")
    try:
        result = referral_rules.mark_week_paid(session, shop_id, week, actor=who.name, note=body.get("note"))
    except referral_rules.ReferralError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return result


@router.post("/installs/{install_id}/payment")
async def record_referral_payment(install_id: UUID, request: Request,
                                  session: Session = Depends(get_session),
                                  who: adminauth.Who = Depends(require_admin)):
    """Paid, pending or disputed - recorded once, with the person who said so."""
    install = session.get(Install, install_id)
    if install is None:
        raise HTTPException(status_code=404, detail="Referral not found")
    body = await _body(request)
    status = body.get("status")
    if not isinstance(status, str) or not status.strip():
        raise HTTPException(status_code=422, detail="Send status: pending, paid or disputed.")
    try:
        referral_rules.set_payment(session, install, status.strip().lower(),
                                   actor=who.name, note=body.get("note"))
    except referral_rules.ReferralError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    shop = session.get(Shop, install.shop_id)
    city = session.get(City, shop.city_id) if shop is not None else None
    return {
        "install": referral_rules.serialize(session, install, shop, city),
        "summary": referral_rules.summary(session),
    }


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


# --------------------------------------------------------------------------- accounts
# Who works the desk. Creating an account is the only way a token is ever shown, and it is shown once.

@router.get("/accounts")
def list_accounts(who: adminauth.Who = Depends(require_owner),
                  session: Session = Depends(get_session)):
    """Every account, active or revoked, with the last four characters of its token - never the token."""
    live_owners = adminauth.active_owners(session)
    return {
        "accounts": adminauth.list_users(session),
        "you": {"name": who.name, "role": who.role, "legacy": who.legacy},
        # Said out loud, because it answers the question an operator asks next: is the old secret off?
        "shared_token": {
            "configured": bool(os.environ.get("ADMIN_TOKEN", "")),
            "still_works": adminauth.shared_token(session) is not None,
        },
        "active_owners": live_owners,
        # Said here so the screen never grows an option the API would refuse.
        "roles": list(adminauth.ADMIN_ROLES),
    }


@router.post("/accounts", status_code=201)
async def create_account(request: Request, who: adminauth.Who = Depends(require_owner),
                         session: Session = Depends(get_session)):
    """Create a person, and hand back their token once. It is not stored and cannot be shown again."""
    body = await _body(request)
    try:
        user, token = adminauth.create(session, body.get("name") or "", body.get("role") or "operator",
                                       body.get("email"), created_by=who.name)
    except adminauth.AdminAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return {"account": adminauth.serialize(user), "token": token,
            "once": "This token is shown once. Give it to the person and do not keep a copy."}


@router.patch("/accounts/{account_id}")
async def change_account_role(account_id: UUID, request: Request,
                              who: adminauth.Who = Depends(require_owner),
                              session: Session = Depends(get_session)):
    """Move an account between operator, owner and scheduler without handing out a new token."""
    body = await _body(request)
    user = session.get(adminauth.AdminUser, account_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Account not found")
    try:
        adminauth.set_role(session, user, (body.get("role") or "").strip(), who)
    except adminauth.AdminAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return {"account": adminauth.serialize(user)}


@router.delete("/accounts/{account_id}")
def revoke_account(account_id: UUID, who: adminauth.Who = Depends(require_owner),
                   session: Session = Depends(get_session)):
    """Revoke one token. The person keeps their name on what they already did; they cannot do more."""
    user = session.get(adminauth.AdminUser, account_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Account not found")
    try:
        adminauth.revoke(session, user, who)
    except adminauth.AdminAuthError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    session.commit()
    return {"account": adminauth.serialize(user)}


# --------------------------------------------------------------------------- shop intake and freshness
# The operator's side of the shop link. One link per shop, issued here, rotated here. Nothing in this
# block publishes an offer: publishing still goes through /offers/{id}/publish.

def _shop_or_404(session: Session, shop_id: UUID) -> Shop:
    shop = session.get(Shop, shop_id)
    if shop is None:
        raise HTTPException(status_code=404, detail="Shop not found")
    return shop


def _intake_url(token: str) -> str:
    """Deprecated shim: the one implementation is intake.intake_url, so rotation is a single change."""
    return intake.intake_url_for_token(token)


@router.post("/shops/{shop_id}/intake-link")
def issue_intake_link(shop_id: UUID, session: Session = Depends(get_session)):
    """Give a shop its own link. Re-issuing rotates it, which is also how a leaked link is revoked."""
    shop = _shop_or_404(session, shop_id)
    token = intake.issue_token(session, shop)
    session.commit()
    return {"shop_id": str(shop.id), "shop_name": shop.name, "intake_token": token,
            "intake_url": _intake_url(token), "issued_at": shop.intake_issued_at.isoformat()}


@router.post("/shops/intake-links")
def issue_intake_links(status: str = Query("onboarding", max_length=20),
                       city: str = Query("", max_length=120),
                       limit: int = Query(500, ge=1, le=2000),
                       confirm: bool = Query(False),
                       session: Session = Depends(get_session)):
    """Give every shop that has no link one, in one pass, and never rotate a link a shop already holds.

    The supply list measured in AG-0160 is 342 onboarding shops with a phone, an address and no link, and
    the only way to give them one was a call each: one route, one shop, one POST. That is the bottleneck
    the desk cannot clear by hand, so this route exists to clear it, and it is deliberately boring:

    - it selects only shops whose `intake_token` is empty, so a shop that already has a page is never
      selected and its link is never replaced behind it;
    - `confirm=false` is a pure read, returning the same list and count without writing, which is the
      preview the operator sees before pressing anything;
    - the filter is the same one the supply list uses: `status` (default `onboarding`) and an optional
      city, capped by `limit` so one request cannot mint an unbounded number of rows.

    Re-issuing for a shop that already has a link stays where it was: `/shops/{shop_id}/intake-link`,
    one shop at a time, because rotation is a decision about that shop and not a bulk operation.
    """
    if status and status not in ("onboarding", "active", "paused", "inactive"):
        raise HTTPException(status_code=422,
                            detail="Status must be onboarding, active, paused or inactive.")

    def scoped(query):
        query = query.where(func.coalesce(Shop.intake_token, "") == "")
        if status:
            query = query.where(Shop.status == status)
        if city:
            query = query.join(City, City.id == Shop.city_id).where(City.slug == city.lower())
        return query

    eligible = session.scalar(scoped(select(func.count()).select_from(Shop))) or 0
    shops = session.scalars(
        scoped(select(Shop)).options(joinedload(Shop.city)).order_by(Shop.name).limit(limit)
    ).unique().all()
    issued = 0
    if confirm and shops:
        for shop in shops:
            intake.issue_token(session, shop)
        session.commit()
        issued = len(shops)
    rows = [{"shop_id": str(shop.id), "shop_name": shop.name,
             "city": shop.city.name if shop.city else None,
             "intake_url": intake.intake_url(shop) if shop.intake_token else None} for shop in shops]
    remaining = max(0, eligible - issued)
    return {"status": status or None, "city": city or None, "confirmed": confirm,
            "eligible": eligible, "issued": issued, "remaining": remaining,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "message": (f"Issued {issued} link{'s' if issued != 1 else ''}; {remaining} shop"
                        f"{'s' if remaining != 1 else ''} still without one."
                        if confirm else
                        f"{eligible} shop{'s' if eligible != 1 else ''} without a link. "
                        "Nothing was issued - this is the preview."),
            "shops": rows}


@router.get("/nudges/due")
def nudges_preview(session: Session = Depends(get_session)):
    """Who is owed a reminder today, and why everyone else is not. Writes nothing."""
    import nudges as nudge_rules
    return nudge_rules.nudges_due(session)


@router.post("/nudges/run")
def nudges_run(confirm: bool = Query(False), session: Session = Depends(get_session)):
    """Send the reminders. Without `confirm` this is the same read as the preview, plus a sentence."""
    import nudges as nudge_rules
    result = nudge_rules.run_nudges(session, confirm=confirm)
    if confirm:
        session.commit()
    return result


@router.get("/nudges/recent")
def nudges_recent(limit: int = Query(20, ge=1, le=100), session: Session = Depends(get_session)):
    """The last few decisions with their reasons - what the desk reads before asking why a shop went quiet."""
    import nudges as nudge_rules
    return {"nudges": nudge_rules.recent(session, limit)}


@router.post("/shops/{shop_id}/nudge-stop")
def nudge_stop(shop_id: UUID, session: Session = Depends(get_session)):
    """A shop replied "stop". Honour it now and leave the reason in the record rather than in a mailbox."""
    import nudges as nudge_rules
    shop = _shop_or_404(session, shop_id)
    result = nudge_rules.suppress(session, shop)
    session.commit()
    return result


def _deliver_queued_email(session: Session, queued: dict) -> dict:
    """Try a queued shop email now, then report the state a person can act on.

    The row is committed before this runs, so a provider timeout cannot lose it; the queue keeps it
    for the next attempt. A `queued` status here means the message is still owed a delivery and will
    be retried, not that it failed. A message that was deduped against an existing one carries no
    outbox handle and is returned unchanged - there is nothing new to attempt.

    Shared by the welcome and the decline so both routes answer the same way: what the provider
    actually did, plus whether a retry is still owed.
    """
    outbox_id = queued.get("outbox_id")
    message_id = queued.get("message_id")
    if not outbox_id or not message_id:
        return queued
    try:
        email_outbox.process_one(session, UUID(outbox_id))
        session.commit()
    except Exception:  # noqa: BLE001 - the committed row remains available to a later worker
        log.exception("queued shop email could not be attempted now; it remains queued")
        session.rollback()
        return {**queued, "ok": False, "status": "queued",
                "error": "delivery attempt could not be completed"}
    # Read both rows fresh: another worker may have completed this one between the attempt and now, and
    # a stale identity-map copy would report a status the database no longer holds.
    message = session.get(EmailMessage, UUID(message_id), populate_existing=True)
    row = session.get(EmailOutbox, UUID(outbox_id), populate_existing=True)
    if row is None or message is None:
        return {**queued, "ok": False, "status": "failed", "error": "queued message record is missing"}
    # The outbox row, not a leftover `next_attempt_at`, decides whether a retry is still owed. A previous
    # failed attempt is not terminal, and an exhausted row keeps its last scheduled time, so reading that
    # field as proof of a retry would call a message queued that will never be tried again.
    pending = row.completed_at is None and row.failed_at is None
    status = "queued" if pending else message.status
    return {**queued, "id": str(message.id), "ok": status == "sent", "status": status,
            "transport": message.transport, "to": message.to_address,
            "subject": message.subject, "error": message.error,
            "next_attempt_at": (row.next_attempt_at.isoformat()
                                if pending and row.next_attempt_at else None)}


@router.post("/shops/{shop_id}/welcome")
def send_welcome(shop_id: UUID, rotate: bool = Query(False), session: Session = Depends(get_session)):
    """Send the shop its link, while the person who said yes is still on the phone.

    The link existed before this route; what did not exist was a way to deliver it that does not depend on
    an operator remembering to copy and paste after the call. `rotate` deliberately defaults to false:
    re-sending a link is harmless, but replacing one the shop is already looking at is not.
    """
    shop = _shop_or_404(session, shop_id)
    if not shop.email:
        raise HTTPException(status_code=409,
                            detail=f"Add the email {shop.name} actually reads, then send the link.")
    result = email_rules.shop_welcome(session, shop, rotate=rotate, force=True)
    session.commit()
    # Deliver after the commit, never inside it: a provider timeout must not roll back the link the
    # shop was just promised. A message still owed a retry reports `queued`, not a false failure.
    result = _deliver_queued_email(session, result)
    if not result["ok"] and result["status"] != "queued":
        raise HTTPException(status_code=502,
                            detail=f"The link to {shop.name} did not send: {result.get('error')}.")
    return {"shop_id": str(shop.id), "shop_name": shop.name, "to": result["to"],
            "transport": result["transport"], "intake_url": _intake_url(shop.intake_token),
            "message_id": result["id"], "ok": result["ok"], "status": result["status"],
            "next_attempt_at": result.get("next_attempt_at"), "deduped": result["deduped"]}


def _demand_by_city(session: Session, city_ids: set, now: datetime, days: int = 30) -> dict:
    """Fetch 30-day open-lead size demand for all listed cities in one query.

    `list_shops` serves 300+ shops at once; running `_demand` per shop issued 300+ sequential
    round-trip queries and stalled `/admin/shops` for 30+ seconds. Grouping by `(city_id, size)`
    once keeps the exact same top-5-per-city shape in a single query.
    """
    if not city_ids:
        return {}
    rows = session.execute(
        select(Lead.requested_city_id, Lead.tire_size_normalized, func.count(Lead.id))
        .where(Lead.requested_city_id.in_(city_ids))
        .where(Lead.created_at >= now - timedelta(days=days))
        .where(Lead.status.notin_(("closed", "lost", "booked", "completed", "cancelled", "declined")))
        .where(Lead.tire_size_normalized.isnot(None))
        .group_by(Lead.requested_city_id, Lead.tire_size_normalized)
        .order_by(Lead.requested_city_id, func.count(Lead.id).desc())
    ).all()
    by_city: dict = {}
    for city_id, size, count in rows:
        bucket = by_city.setdefault(city_id, [])
        if len(bucket) < 5:
            bucket.append((size, count))
    return by_city


def _demand(session: Session, shop: Shop, now: datetime, days: int = 30,
            city_rows: Optional[list] = None) -> dict:
    """Sizes drivers in this shop's city asked for and this shop has no live price against.

    Counted from `leads`, which are rows the product writes anyway - no tracking, no estimate. It exists
    because a shop's best reason to add a fifth price is that eleven people in its own city asked for a
    size it does not list, and that is a fact the desk can say out loud only if it is counted.
    """
    live = set()
    for offer in shop.offers or []:
        if offer.status == "active" and offers.is_fresh(offer, now):
            live.update(offer.tire_sizes or [])
    if city_rows is None:
        rows = session.execute(
            select(Lead.tire_size_normalized, func.count(Lead.id))
            .where(Lead.requested_city_id == shop.city_id)
            .where(Lead.created_at >= now - timedelta(days=days))
            .where(Lead.status.notin_(("closed", "lost", "booked", "completed", "cancelled", "declined")))
            .where(Lead.tire_size_normalized.isnot(None))
            .group_by(Lead.tire_size_normalized)
            .order_by(func.count(Lead.id).desc())
            .limit(5)
        ).all()
    else:
        rows = city_rows
    wanted = [{"tire_size": size, "drivers": count} for size, count in rows if size not in live]
    top = wanted[0] if wanted else None
    return {
        "days": days,
        "sizes": wanted,
        "sentence": (f"{top['drivers']} driver{'s' if top['drivers'] != 1 else ''} in {shop.city.name if shop.city else 'this city'} "
                     f"asked for {top['tire_size']} in the last {days} days and you have no price for it."
                     if top else None),
    }


def _shop_row(session: Session, shop: Shop, now: datetime,
              city_rows: Optional[list] = None) -> dict:
    """One shop, as the operator's supply list needs it: its link, its prices, and why they show.

    `showing` is the number of prices a driver could actually see right now, which is zero whenever the
    shop gate fails - so the reason beside it is never a guess.
    """
    active = [o for o in (shop.offers or []) if o.status == "active"]
    fresh = [o for o in active if offers.is_fresh(o, now)]
    reason = offers.shop_visibility_reason(shop)
    # The publish band means a shop can change a price with no operator in the loop (AG-0073). This is the
    # short list that makes that safe to allow: anything it published itself in the last week, so a decimal
    # point in the wrong place cannot sit unnoticed.
    self_published = [o for o in (shop.offers or [])
                      if (o.confirmed_via == "intake" and o.confirmed_at is not None
                          and o.confirmed_at >= now - timedelta(days=7))]
    return {
        "went_live_at": shop.went_live_at.isoformat() if shop.went_live_at else None,
        "self_published_7d": [
            {"offer_id": str(o.id), "brand": o.brand, "tire_size": (o.tire_sizes or [None])[0],
             "price_all_in_cents": o.price_all_in_cents, "at": o.confirmed_at.isoformat()}
            for o in self_published
        ],
        "demand": _demand(session, shop, now, city_rows=city_rows),
        "id": str(shop.id), "name": shop.name, "slug": shop.slug, "status": shop.status,
        "city": shop.city.name if shop.city else None,
        "city_slug": shop.city.slug if shop.city else None,
        "email": shop.email, "payment_email": shop.payment_email, "phone": shop.phone,
        "address": shop.address,
        # The column is `counter_contact_name`; the API keeps calling it `contact_name` for the screens.
        "contact_name": shop.counter_contact_name,
        "sells_used_tires": bool(shop.sells_used_tires),
        "nudge_opt_in": bool(shop.nudge_opt_in),
        "install_capacity_per_day": shop.install_capacity_per_day,
        "offer_slot_limit": int(shop.offer_slot_limit or 4),
        "referral_fee_set_cents": int(shop.referral_fee_set_cents if shop.referral_fee_set_cents is not None else 3500),
        "referral_fee_pair_cents": int(shop.referral_fee_pair_cents if shop.referral_fee_pair_cents is not None else 2000),
        # Whether this shop is inside the founding offer, so the panel can see who pays nothing yet.
        "founding_partner": bool(shop.founding_partner),
        "active_offers": len(active), "confirmed_this_week": len(fresh),
        "stale_offers": len(active) - len(fresh),
        # What a driver can see, versus what the shop has told us. The gap is the thing to close.
        "showing": 0 if reason else len(fresh),
        "not_showing_reason": reason,
        "has_intake_link": bool(shop.intake_token),
        # The token is the shop's only credential, and the operator issued it. It is shown here so the
        # link can be sent without a second call that would rotate the token out from under the shop.
        "intake_url": _intake_url(shop.intake_token) if shop.intake_token else None,
        "start_url": f"{_intake_url(shop.intake_token)}/start" if shop.intake_token else None,
        "intake_last_seen_at": shop.intake_last_seen_at.isoformat() if shop.intake_last_seen_at else None,
    }


@router.get("/shops")
def list_shops(city: str = Query("", max_length=120), status: str = Query("", max_length=20),
               session: Session = Depends(get_session)):
    """The supply list: every partner, its link, and how much of its catalogue a driver can see.

    At 300 shops this is the only screen the operator needs to run the week: sort by stale, open the
    ones with a link missing, and send the link rather than a phone call.
    """
    q = select(Shop).options(joinedload(Shop.city), joinedload(Shop.offers)).order_by(Shop.name)
    if status:
        q = q.where(Shop.status == status)
    if city:
        q = q.join(City, City.id == Shop.city_id).where(City.slug == city.lower())
    shops = session.scalars(q).unique().all()
    now = datetime.now(timezone.utc)
    city_ids = {shop.city_id for shop in shops if shop.city_id is not None}
    demand_by_city = _demand_by_city(session, city_ids, now)
    out = [_shop_row(session, shop, now, city_rows=demand_by_city.get(shop.city_id, []))
           for shop in shops]
    return {"shops": out, "count": len(out),
            "window_days": offers.FRESHNESS_WINDOW_DAYS, "checked_at": now.isoformat()}


@router.get("/shops/{shop_id}")
def get_shop(shop_id: UUID, session: Session = Depends(get_session)):
    """One shop, with its whole history readable as one shop.

    The supply list says what is live; this says what happened. Counts are defined in
    `shop_history` beside the query that makes each one, so the screen cannot show a number whose meaning
    lives only in the operator's head. Read-only: the two things an operator may change about a shop
    (capacity and status) stay on the list, where they already have a control and a confirmation.
    """
    shop = session.scalar(
        select(Shop).options(joinedload(Shop.city), joinedload(Shop.offers)).where(Shop.id == shop_id)
    )
    if shop is None:
        raise HTTPException(status_code=404, detail="Shop not found")
    now = datetime.now(timezone.utc)
    return {
        **_shop_row(session, shop, now),
        "history": shop_history.history(session, shop, now),
        "automation": agent_ops.shop_readiness(session, shop, now),
    }


@router.patch("/shops/{shop_id}")
async def update_shop(shop_id: UUID, request: Request, session: Session = Depends(get_session)):
    """Update a signed shop's launch controls (capacity, status), referral fees, and contact details.

    Capacity is the gate the public results apply; a shop with none is invisible however many prices it
    has published. Status is the launch switch. Neither publishes an offer: publishing still goes
    through /offers/{id}/publish, one price at a time.
    """
    shop = _shop_or_404(session, shop_id)
    body = await _body(request)
    changed = []

    if "install_capacity_per_day" in body:
        raw = body.get("install_capacity_per_day")
        try:
            capacity = int(raw)
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail="Installs per day must be a whole number.")
        if capacity < 0 or capacity > 50:
            raise HTTPException(status_code=422, detail="Installs per day must be between 0 and 50.")
        shop.install_capacity_per_day = capacity
        changed.append("install_capacity_per_day")

    if "status" in body:
        status = str(body.get("status") or "").strip()
        if status not in ("onboarding", "active", "paused", "inactive"):
            raise HTTPException(status_code=422,
                                detail="Status must be onboarding, active, paused or inactive.")
        shop.status = status
        changed.append("status")

    if "email" in body:
        email = str(body.get("email") or "").strip()
        if email and ("@" not in email or " " in email or len(email) > 200):
            raise HTTPException(status_code=422, detail="That does not look like an email address.")
        shop.email = email or None
        changed.append("email")

    if "payment_email" in body:
        payment_email = str(body.get("payment_email") or "").strip()
        if payment_email and ("@" not in payment_email or " " in payment_email or len(payment_email) > 200):
            raise HTTPException(status_code=422, detail="That does not look like a payment email address.")
        shop.payment_email = payment_email or None
        changed.append("payment_email")

    if "phone" in body:
        phone = str(body.get("phone") or "").strip()
        if len(phone) > 32:
            raise HTTPException(status_code=422, detail="Phone number is too long.")
        shop.phone = phone or None
        changed.append("phone")

    if "address" in body:
        address = str(body.get("address") or "").strip()
        if len(address) > 240:
            raise HTTPException(status_code=422, detail="Address is too long.")
        shop.address = address or None
        changed.append("address")

    if "contact_name" in body:
        contact_name = str(body.get("contact_name") or "").strip()
        if len(contact_name) > 120:
            raise HTTPException(status_code=422, detail="Contact name is too long.")
        shop.counter_contact_name = contact_name or None
        changed.append("contact_name")

    if "sells_used_tires" in body:
        shop.sells_used_tires = bool(body.get("sells_used_tires"))
        changed.append("sells_used_tires")

    if "founding_partner" in body:
        shop.founding_partner = bool(body.get("founding_partner"))
        changed.append("founding_partner")

    for fee_field, label in (
        ("referral_fee_set_cents", "Set referral fee"),
        ("referral_fee_pair_cents", "Pair referral fee"),
    ):
        if fee_field in body:
            try:
                fee = int(body.get(fee_field))
            except (TypeError, ValueError):
                raise HTTPException(status_code=422, detail=f"{label} must be whole cents.")
            if fee < 0 or fee > 50000:
                raise HTTPException(status_code=422, detail=f"{label} must be between 0 and 50000 cents.")
            setattr(shop, fee_field, fee)
            changed.append(fee_field)

    if not changed:
        raise HTTPException(
            status_code=422,
            detail="Send install_capacity_per_day, status, email, payment_email, phone, address, contact_name, "
                   "sells_used_tires, founding_partner, referral_fee_set_cents or "
                   "referral_fee_pair_cents.",
        )
    session.commit()
    session.refresh(shop)
    return {"shop": _shop_row(session, shop, datetime.now(timezone.utc)), "changed": changed}


@router.post("/cities/{slug}/open")
def open_city(slug: str, session: Session = Depends(get_session),
              who: adminauth.Who = Depends(require_owner)):
    """Start taking driver requests in a city. Search indexing is left as it is."""
    return _city_decision(session, slug, True, who)


@router.post("/cities/{slug}/close")
def close_city(slug: str, session: Session = Depends(get_session),
               who: adminauth.Who = Depends(require_owner)):
    """Stop taking new requests in a city. Existing requests are not touched."""
    return _city_decision(session, slug, False, who)


def _city_decision(session: Session, slug: str, is_open: bool, who: adminauth.Who) -> dict:
    city = city_launch.set_open(session, slug, is_open, who.name)
    if city is None:
        raise HTTPException(status_code=404, detail="City not found")
    session.commit()
    return {"slug": city.slug, "launch_status": city.launch_status,
            "public_listing_enabled": city.public_listing_enabled,
            "launch_approved_by": city.launch_approved_by}


@router.post("/privacy/preview")
async def privacy_preview(request: Request, session: Session = Depends(get_session),
                          who: adminauth.Who = Depends(require_owner)):
    """What deleting a driver's data would touch. A POST so the address never lands in an access log."""
    body = await _body(request)
    try:
        return privacy.preview(session, body.get("email"), body.get("phone"))
    except privacy.ErasureError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc


@router.post("/privacy/erase")
async def privacy_erase(request: Request, session: Session = Depends(get_session),
                        who: adminauth.Who = Depends(require_owner)):
    body = await _body(request)
    if body.get("confirm") != "DELETE":
        raise HTTPException(status_code=422, detail="Type DELETE to confirm.")
    try:
        result = privacy.erase(session, who.name, body.get("email"), body.get("phone"))
    except privacy.ErasureError as exc:
        session.rollback()
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc
    session.commit()
    return result


@router.get("/cities/{slug}/channel-kit")
def city_channel_kit(slug: str, session: Session = Depends(get_session)):
    """Read-only weekly distribution kit built strictly from live, fresh offers in a city.

    Generates compliant single-account Kijiji Automotive Services copy, a Facebook local group/page
    weekly rack post, exact-size Google Search keyword seeds, and per-shop $0-fee share links.
    """
    city = session.scalar(select(City).where(City.slug == slug.lower()))
    if city is None:
        raise HTTPException(status_code=404, detail="City not found")
    rows = session.scalars(_real_city_offers(city.slug)).unique().all()
    # Two audiences, two rules. The public classified copy (Kijiji/Facebook/Google) stays blind so a
    # reader cannot phone a partner directly; each shop's own kit names that shop, because it is
    # sent to the shop to share with its own customers.
    serialized = [offers.serialize_city_offer(o) for o in rows]
    now = datetime.now(timezone.utc)
    base = _public_base_url()
    kijiji_url, facebook_url, google_url = (
        link_rules.tracked_link(base, city.slug, channel, now)["url"]
        for channel in ("kijiji", "facebook", "google"))

    def _fmt(cents: int) -> str:
        dollars, rem = divmod(int(cents or 0), 100)
        return f"${dollars:,}" if rem == 0 else f"${dollars:,}.{rem:02d}"

    offer_lines = []
    sizes = []
    by_shop: dict[str, dict] = {}
    for row, o in zip(rows, serialized):
        size = o.get("tire_size") or ""
        if size and size not in sizes:
            sizes.append(size)
        cond = "Used" if o["condition"] == "used" else "New"
        line = f"• {o['package_label']} {size} {o['brand']} ({cond}) — {_fmt(o['price_all_in_cents'])} installed all-in"
        if o.get("availability_note"):
            line += f" ({o['availability_note']})"
        offer_lines.append(line)
        shop = row.shop
        if shop is None or not shop.slug:
            continue
        bucket = by_shop.setdefault(shop.slug, {
            "shop_name": shop.name,
            "shop_slug": shop.slug,
            "driver_link": f"{base}/{city.slug}/shops/{shop.slug}?source=shop_link",
            "lines": [],
        })
        bucket["lines"].append(line)

    lowest = min((o["price_all_in_cents"] for o in serialized), default=0)
    kijiji_title = (
        f"{city.name} Tires Installed All-In from {_fmt(lowest)} — Weekly Verified Shop Racks"
        if serialized else f"{city.name} Tires Installed All-In — Local Partner Shops"
    )
    kijiji_body = "\n".join([
        f"Real tires sitting on local {city.name} auto shop racks this week — confirmed by the shop, "
        "priced all-in (tires + mounting + balancing + disposal + tax).",
        "",
        *(offer_lines[:12] or ["No live verified offers in this city yet."]),
        "",
        f"See real tread/sidewall photos & ask about a set: {kijiji_url}",
        "Availability is confirmed directly with the shop before you drive over. No online prepayment.",
    ])
    facebook_post = "\n".join([
        f"{city.name} drivers — this week's verified rack deals at local independent tire shops (all-in installed, tax included):",
        "",
        *(offer_lines[:8] or ["No live verified offers in this city yet."]),
        "",
        f"Browse photos & request a shop check: {facebook_url}",
    ])
    google_keywords = []
    for sz in sizes[:15]:
        google_keywords.extend([
            f"{sz} tires {city.name}",
            f"{sz} installed {city.name}",
            f"used {sz} tires {city.name}",
        ])

    return {
        "city": {"slug": city.slug, "name": city.name, "launch_status": city.launch_status},
        "generated_at": now.isoformat(),
        "live_offer_count": len(serialized),
        "live_sizes": sizes,
        "publication_note": ("Review the configured origin, market, offer accuracy, consent and launch "
                             "approval before publishing; links do not verify readiness or create QR codes."),
        "channels": {
            "kijiji": {"title": kijiji_title, "body": kijiji_body, "url": kijiji_url},
            "facebook": {"post": facebook_post, "url": facebook_url},
            "google": {"landing_url": google_url, "keywords": google_keywords},
        },
        "shop_kits": [
            {
                "shop_name": b["shop_name"],
                "shop_slug": b["shop_slug"],
                "driver_link": b["driver_link"],
                "post": "\n".join([
                    f"{b['shop_name']} — this week's featured tires installed all-in ({city.name}):",
                    "",
                    *b["lines"],
                    "",
                    f"Photos & quick request: {b['driver_link']}",
                ]),
            }
            for b in by_shop.values()
        ],
    }


@router.get("/offers/freshness")
def offers_freshness(city: str = Query("", max_length=120), session: Session = Depends(get_session)):
    """Per-city freshness plus the nudge list: which shops hold the most unconfirmed prices."""
    return intake.freshness_report(session, city or None)


@router.post("/offers/{offer_id}/confirm")
def confirm_offer(offer_id: UUID, session: Session = Depends(get_session)):
    """Record that the shop stood behind this price today, on the phone or by email.

    The operator is the shop's voice here. It extends nothing but the freshness window: the offer's own
    dates and status are untouched.
    """
    offer = _get(session, offer_id)
    offers.confirm(session, offer, via="admin", extend_validity=True)
    session.commit()
    return {"offer_id": str(offer.id), "confirmed_at": offer.confirmed_at.isoformat(),
            "price_week_start": offer.price_week_start.isoformat(),
            "valid_until": offer.valid_until.date().isoformat() if offer.valid_until else None,
            "why_not_public": offers.why_not_public(session, offer)}


# ---- The operator's desk: one ordered list per city, and what a shop's listing is worth ----

@router.get("/relay/queue")
def relay_queue(city: str = Query("", max_length=120),
                include_demo: Optional[bool] = Query(None),
                session: Session = Depends(get_session)):
    """Everything that needs a person, in the order it should be done.

    Read-only on purpose. Asking a shop is still POST /leads/{id}/ask, so the queue can never become a
    second, quieter way to write to a lead and its audit trail stays the only record of what happened.
    """
    try:
        return relay.queue(session, city or None, include_demo=include_demo)
    except routing.RoutingError as exc:
        _routing_error(exc)


@router.get("/leads/{lead_id}/ask-message")
def lead_ask_message(lead_id: UUID, shop_id: str = Query("", max_length=40),
                     session: Session = Depends(get_session)):
    """The exact words to send this shop, so an email, a text and a phone call say the same thing."""
    lead = _lead_or_404(session, lead_id)
    try:
        return relay.shop_ask_text(session, lead, shop_id or None)
    except routing.RoutingError as exc:
        _routing_error(exc)


@router.patch("/shops/{shop_id}/listing")
async def set_shop_listing(shop_id: UUID, request: Request, session: Session = Depends(get_session)):
    """Raise a shop's listing: four prices free, more when a shop buys more.

    Deliberately the only place the cap moves. A shop cannot buy slots from its own page, so a bigger
    listing always comes with a conversation - which is the point.
    """
    shop = _shop_or_404(session, shop_id)
    body = await _body(request)
    try:
        limit = int(body.get("offer_slot_limit"))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="offer_slot_limit must be a whole number, like 6.")
    if limit < 2 or limit % 2:
        raise HTTPException(status_code=422,
                            detail="A listing is pairs and sets of 4, so the number must be even and "
                                   "at least 2.")
    if limit > 40:
        raise HTTPException(status_code=422, detail="That is more prices than a shop can keep current.")
    session.refresh(shop, ["offers"])
    capacity = intake.slot_capacity(session, shop)
    if limit < capacity["used"]:
        raise HTTPException(
            status_code=409,
            detail=f"{shop.name} already lists {capacity['used']} prices. Take some down before "
                   "reducing the listing.",)
    shop.offer_slot_limit = limit
    session.commit()
    session.refresh(shop, ["offers"])
    return {"shop_id": str(shop.id), "shop_name": shop.name,
            "offer_slot_limit": shop.offer_slot_limit,
            "capacity": intake.slot_capacity(session, shop)}


@router.get("/emails")
def list_emails(limit: int = Query(50, ge=1, le=200), kind: str = Query("", max_length=40),
                status: str = Query("", max_length=12), audience: str = Query("", max_length=10),
                shop_id: Optional[UUID] = None, lead_id: Optional[UUID] = None,
                session: Session = Depends(get_session)):
    """What the product has written, to whom, and what the transport did with it.

    Read-only on purpose. The record exists so a person can answer "did the driver or shop get it"; a
    screen that could also resend from here would turn every email question into a second send.
    """
    return email_rules.recent(session, limit=limit, kind=kind or None, status=status or None,
                              audience=audience or None, shop_id=shop_id, lead_id=lead_id)


@router.post("/emails/digest")
def send_desk_digest(dry_run: bool = False, session: Session = Depends(get_session)):
    """One message a day for the people who work the desk, in the order they would act on it.

    `dry_run` returns the words without writing a row or sending, which is how an operator can check the
    digest reads correctly before the first one goes anywhere.
    """
    result = email_rules.send_digest(session, dry_run=dry_run)
    if not result.get("sent") and not dry_run and not result.get("deduped"):
        raise HTTPException(status_code=502,
                            detail="The digest did not send. Check the email transport settings.")
    session.commit()
    return result


@router.post("/leads/{lead_id}/withdrawn-booking/recover")
async def recover_withdrawn_booking(lead_id: UUID, request: Request,
                                    session: Session = Depends(get_session),
                                    who: adminauth.Who = Depends(require_admin)):
    lead = _lead_or_404(session, lead_id, for_update=True)
    body = await _body(request)
    if lead.status != "booked" or (lead.shop_confirmation or {}).get("outcome") != "unavailable":
        raise HTTPException(status_code=409, detail="Only a withdrawn booking can be recovered here.")
    if body.get("driver_contacted") is not True or body.get("shop_contacted") is not True:
        raise HTTPException(status_code=409, detail="Contact both the driver and shop before recovery.")
    note = str(body.get("note") or "").strip()[:500]
    if not note:
        raise HTTPException(status_code=422, detail="Record what the driver and shop agreed.")
    if lead.checkin_sent_at is not None or lead.checkin_response is not None:
        raise HTTPException(status_code=409, detail="A check-in already exists; reconcile this visit manually.")
    routing._event(session, lead, "withdrawn_booking_recovered", actor=who.name, notes=note, payload={
        "old_shop_id": str(lead.assigned_shop_id), "old_arrival_reference": lead.arrival_reference,
        "old_released_at": lead.released_at.isoformat() if lead.released_at else None,
        "withdrawn_quote_id": (lead.shop_confirmation or {}).get("withdrawn_quote_id"),
        "driver_contacted": True, "shop_contacted": True,
    })
    lead.status = "matched"
    lead.released_at = None
    lead.arrival_reference = None
    lead.checkin_token = None
    session.commit()
    return {"recovered": True, "message": "Previous booking reconciled. Select and confirm another offer."}


@router.post("/driver-followups/{followup_id}/resolve")
async def resolve_driver_followup(followup_id: UUID, request: Request,
                                  session: Session = Depends(get_session),
                                  who: adminauth.Who = Depends(require_admin)):
    import driver_followups
    body = await _body(request)
    try:
        result = driver_followups.resolve_manual(session, followup_id, who.name, body.get("note"))
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    session.commit()
    return result


@router.get("/desk")
def desk(city: str = Query("", max_length=120),
         include_demo: Optional[bool] = Query(None),
         session: Session = Depends(get_session)):
    """The operator's day in one read: what expires, what is owed, and the one thing to do first.

    Composition only - the queue keeps its ordering and the receipt keeps its numbers. Read-only, so
    the desk can never become a second way to write to a lead.
    """
    try:
        return desk_rules.today(session, city or None, include_demo=include_demo)
    except routing.RoutingError as exc:
        _routing_error(exc)
    except receipt_rules.ReceiptError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/receipts/due")
def list_receipts_due(city: str = Query("", max_length=120), session: Session = Depends(get_session)):
    """Who is owed a receipt this week, and who is not - with the reason for each skip.

    Read-only, and it sends nothing. This is the call the operator makes on a Monday morning before
    deciding whether the run should go out at all.
    """
    try:
        return receipt_rules.receipts_due(session, city or None)
    except receipt_rules.ReceiptError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/receipts/run")
async def run_receipts(city: str = Query("", max_length=120), confirm: bool = Query(False),
                       session: Session = Depends(get_session)):
    """Email every due receipt. Without `confirm=true` it is a dry run that lists the same plan.

    Sending stamps each shop, so running it twice in one week sends nothing the second time. A failed
    delivery leaves that shop due, which is the behaviour you want when the mail server hiccups.
    """
    try:
        result = receipt_rules.run_receipts(session, city or None, confirm)
    except receipt_rules.ReceiptError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    return result


@router.get("/reminders/due")
def list_reminders_due(session: Session = Depends(get_session)):
    """What the reminder run would send and skip right now, and why. Read-only.

    This is the operator's check before trusting the hourly run: a skip carries its reason, so "nobody
    was reminded" is never a mystery.
    """
    return reminder_rules.plan(session, datetime.now(timezone.utc))


@router.post("/reminders/run")
async def run_reminders(confirm: bool = Query(False), session: Session = Depends(get_session)):
    """Send every due day-before reminder. Without `confirm=true` it is a dry run of the same plan.

    One reminder per appointment is enforced by the stored row, so running this twice sends nothing the
    second time. A failed send is not recorded, which leaves the appointment due for the next hour.
    """
    result = reminder_rules.run(session, datetime.now(timezone.utc), confirm)
    session.commit()
    return result


@router.get("/reminders/tomorrow")
def tomorrows_appointments(session: Session = Depends(get_session)):
    """The desk's list for tomorrow: time, shop, the driver's answer, and how to call them.

    A booking that got no reminder is on this list and marked as such, because that is the visit most
    likely to surprise the desk.
    """
    return reminder_rules.tomorrow(session, datetime.now(timezone.utc))


@router.get("/shops/{shop_id}/receipt")
def shop_receipt(shop_id: UUID, days: int = Query(7, ge=1, le=90),
                 session: Session = Depends(get_session)):
    """What the listing brought this shop: requests, answers, quotes, installs, referral owed.

    Counted from `lead_events` and `installs`, never estimated, and it includes the zero case on
    purpose - a shop that can check the number is a shop that believes it.
    """
    shop = _shop_or_404(session, shop_id)
    return receipt_rules.shop_receipt(session, shop, days)


@router.post("/shops/{shop_id}/receipt/send")
def send_shop_receipt(shop_id: UUID, days: int = Query(7, ge=1, le=90),
                      session: Session = Depends(get_session)):
    """Email the receipt to the shop. The words are the ones the operator would have typed by hand."""
    shop = _shop_or_404(session, shop_id)
    if not shop.email:
        raise HTTPException(status_code=409,
                            detail=f"Add an email address for {shop.name} before sending a receipt.")
    message = receipt_rules.receipt_text(session, shop, days)
    # No dedupe key: a person deliberately sending this receipt again is a decision, not a double-tap.
    result = email_rules.send(session, "shop_receipt", shop=shop,
                              subject=message["subject"], body=message["text"])
    if not result["ok"]:
        session.commit()  # record failed send attempt in email_messages
        raise HTTPException(status_code=502,
                            detail=f"The receipt to {shop.name} did not send: {result.get('error')}.")
    session.commit()
    return {"shop_id": str(shop.id), "sent_at": datetime.now(timezone.utc).isoformat(),
            "transport": result["transport"], "subject": message["subject"],
            "text": message["text"], "receipt": message["receipt"]}


# ---- The wire's own settings: the mailbox the desk sends through ----

def _settings_error(exc: "email_settings.SettingsError"):
    raise HTTPException(status_code=exc.status_code,
                        detail={"message": exc.message, "field": exc.field})


@router.get("/settings/email")
def get_email_settings(who: adminauth.Who = Depends(require_owner),
                       session: Session = Depends(get_session)):
    """The saved mailbox, every effective value, and whether a message sent now would actually land.

    Owner-only because the form edits credentials and the address the whole desk is written to. The
    password itself is never in this response - only whether one is on file.
    """
    return email_settings.serialize(session.get(email_settings.EmailSettings, 1), session=session)


@router.get("/settings/email/providers")
def email_providers(who: adminauth.Who = Depends(require_owner)):
    """The mailboxes an owner can pick from instead of typing a host and port from a help page.

    Static data, no credentials: host, port, STARTTLS, what the username is meant to be, and where the
    provider documents it. `custom` is always present, so a provider that is not listed is still a
    first-class way to send - nothing in the product assumes a vendor.
    """
    return {"providers": email_settings.providers()}


@router.put("/settings/email")
async def save_email_settings(request: Request, who: adminauth.Who = Depends(require_owner),
                              session: Session = Depends(get_session)):
    """Save the form. An empty field returns that setting to the environment; a blank password keeps it."""
    body = await _body(request)
    try:
        state = email_settings.update(session, body, actor=who.name)
    except email_settings.SettingsError as exc:
        session.rollback()
        _settings_error(exc)
    session.commit()
    return state


@router.post("/settings/email/test")
async def test_email_settings(request: Request, who: adminauth.Who = Depends(require_owner),
                              session: Session = Depends(get_session)):
    """Send one real message through the same path every other message takes, and record the outcome."""
    body = await _body(request)
    try:
        result = email_settings.send_test(session, body.get("to"), actor=who.name)
    except email_settings.SettingsError as exc:
        session.commit()
        _settings_error(exc)
    session.commit()
    return result


@router.get("/settings/links/check")
def check_public_links(force: bool = Query(False), who: adminauth.Who = Depends(require_owner)):
    """Whether the address every email link is built from actually answers, in one sentence.

    The same stored value builds a shop's private page, a driver's quote, the desk's dashboard and the
    Monday receipt, so one wrong string breaks all of them at once and none of them say so. This asks the
    address itself, through its health route, which is the only question that cannot be answered by
    reading the setting back to the person who set it.

    Owner-only, because it reports on the field the owner is the one allowed to change. Cached for a few
    minutes; `force` is the button that means now. It reads the address and nothing else - no write, and
    it never raises, so a wrong address describes itself instead of erroring on the screen that fixes it.
    """
    return link_check.check(notifications.public_app_url(), force=force)


# --------------------------------------------------------------------------- self-onboarding applications

@router.get("/shop-applications")
def list_shop_applications(
    status: str = Query("", pattern="^$|^(pending|approved|declined)$"),
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    order: str = Query("newest", pattern="^(newest|oldest)$"),
    who: adminauth.Who = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Inbound self-onboarding shop requests from `/for-shops`, across any geographical location.

    `pending_count` is counted from the table, not summed from the returned page: past one page the
    old page-derived number stopped being the queue, exactly when a busy desk relies on it.
    """
    rows = shop_apply.list_applications(session, status=status or None, limit=limit, offset=offset,
                                        order=order)
    return {"applications": rows,
            "pending_count": shop_apply.count_applications(session, status="pending")}


@router.post("/shop-applications/{application_id}/approve")
async def approve_shop_application(
    application_id: UUID,
    request: Request,
    who: adminauth.Who = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Approve an inbound shop request: create the Shop, mint its link, and send welcome mail."""
    body = await _body(request)
    try:
        result = shop_apply.approve(session, application_id, body, actor=who.name)
    except shop_apply.ShopApplyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    # The approval is already durable; try the welcome now so the new shop hears from us immediately,
    # and report what actually happened rather than claiming delivery the queue has only accepted.
    welcome = result.get("welcome_email")
    if isinstance(welcome, dict):
        result["welcome_email"] = _deliver_queued_email(session, welcome)
    return result


@router.post("/shop-applications/{application_id}/decline")
async def decline_shop_application(
    application_id: UUID,
    request: Request,
    who: adminauth.Who = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Decline an inbound shop request with an optional note."""
    body = await _body(request)
    try:
        result = shop_apply.decline(session, application_id, notes=body.get("notes") or body.get("note"))
    except shop_apply.ShopApplyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    # The decline is durable before the email is attempted, and the route never turns a mail problem into
    # an error on the decline itself: the operator's decision has already happened, and a 502 here would
    # read as "the decline failed" when it did not. `declined_email.status` says `queued` when a retry is
    # owed, so the desk is told the shop has not been reached yet rather than being left to guess.
    declined = result.get("declined_email")
    if isinstance(declined, dict):
        result["declined_email"] = _deliver_queued_email(session, declined)
    return result


# --------------------------------------------------------------------------- AI / agent scaling endpoints

@router.get("/agent/system-readiness")
def agent_system_readiness(session: Session = Depends(get_session)):
    """The business-level readiness rung, earned from predicates, plus the five watch numbers.

    Read-only and computed on request. It answers "can this business take a request" with the lowest
    rung whose predicates all hold, and names what the next rung still requires - which is the point:
    a judged score cannot say that, because an average hides the zero that decides the output.
    """
    return agent_ops.system_readiness(session)


@router.get("/agent/briefing")
def agent_briefing(city: str = Query("", max_length=120),
                   session: Session = Depends(get_session)):
    """Single read-only work-packet for an AI agent or supervisor: desk queue, email health,
    pending shop applications, missed demand, stale offers, and enforceable safety rails."""
    try:
        return agent_ops.briefing(session, city or None)
    except routing.RoutingError as exc:
        _routing_error(exc)
    except receipt_rules.ReceiptError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/agent/shops/{shop_id}/readiness")
def agent_shop_readiness(shop_id: UUID, session: Session = Depends(get_session)):
    """Earned automation ladder rung (0..3) and measurable gates for one shop."""
    shop = _shop_or_404(session, shop_id)
    return agent_ops.shop_readiness(session, shop)


@router.get("/agent/requests/{request_id}/packet")
def agent_request_packet(request_id: UUID, session: Session = Depends(get_session)):
    """Full decision context for one request (availability, quote, candidate shop readiness)."""
    lead = _lead_or_404(session, request_id)
    return agent_ops.request_packet(session, lead)


@router.get("/agent/events")
def agent_activity_feed(since: str = Query("", max_length=64),
                        limit: int = Query(50, ge=1, le=200),
                        session: Session = Depends(get_session)):
    """Chronological PII-free operational event stream for external agents with cursor support."""
    since_dt = None
    if since.strip():
        try:
            since_dt = datetime.fromisoformat(since.strip().replace("Z", "+00:00"))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="since must be an ISO-8601 timestamp.") from exc
        if since_dt.tzinfo is None:
            since_dt = since_dt.replace(tzinfo=timezone.utc)
    return agent_ops.activity_feed(session, since=since_dt, limit=limit)


# --------------------------------------------------------------------------- 24h post-visit driver check-ins

@router.get("/email-outbox/status")
def email_outbox_status(session: Session = Depends(get_session)):
    """What the delivery queue is holding, so a scheduled run can report and a person can see it.

    `due` is what the next drain will attempt; `gave_up` is a message that exhausted its retries and is
    already reported against its booking, never a silent loss. This route reads only.
    """
    return email_outbox.summary(session)


@router.post("/email-outbox/drain")
def drain_email_outbox(limit: int = Query(50, ge=1, le=500),
                       session: Session = Depends(get_session)):
    """Deliver queued email that is due now. Safe to run on a clock and after a booking.

    The queue, not this call, is the guarantee: a booking already commits its messages, and this only
    makes delivery happen sooner. Each row is attempted under its own lock and committed on its own, so
    one bad recipient cannot hold up the rest. A transient failure stays pending for the next retry; a
    terminal failure is counted here in `gave_up` and already visible on the booking it belonged to.
    """
    outcomes = email_outbox.drain(session, limit=limit)
    session.commit()
    sent = sum(1 for row in outcomes if row.get("status") in ("sent", "held"))
    failed = sum(1 for row in outcomes if row.get("status") == "failed")
    gave_up = sum(1 for row in outcomes if row.get("terminal"))
    suppressed = sum(1 for row in outcomes if row.get("status") == "suppressed")
    return {"attempted": len(outcomes), "sent": sent, "failed": failed, "suppressed": suppressed,
            "gave_up": gave_up, "outcomes": outcomes,
            "queue": email_outbox.summary(session)}


@router.post("/checkins/run")
def run_driver_checkins(
    confirm: bool = Query(False, description="Dry-run preview by default; pass confirm=true to email due drivers."),
    hours_after: int = Query(24, ge=1, le=336),
    who: adminauth.Who = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Preview or send 24-hour post-visit check-in emails to drivers after booking release."""
    import checkin as checkin_rules

    result = checkin_rules.send_due_checkins(session, hours_after=hours_after, confirm=confirm)
    if confirm:
        session.commit()
    return result
