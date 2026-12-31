"""Public, unauthenticated API for drivers.

Checkpoint 1 read routes (locations, offers), the two public write routes added in Checkpoint 7
(POST /leads, the driver's request, and POST /interest, coming-soon interest), and the Checkpoint 8
quote routes: a read of one quote by its token, the driver accepting that quote, and the driver asking
for the same link to be emailed again. Acceptance can do exactly one thing: move one sent quote to
accepted, for the driver holding the token. The resend sends the identical message to the address the
lead already carries. Neither books anything and neither collects a new contact detail.

One more public write arrives with the shop's reply link: POST /shop-reply/{token}/answer. The token
reaches one lead, and the route can only record what that shop said about it - the same answer the
operator types in, under the same rules. It publishes no price, messages no driver and books nothing.
The GET beside it is strictly read-only, because mail scanners open links before the shop does.

Only cities with public_listing_enabled are ever returned or accepted. Planning counts, prospects and
other shops' pipelines are never exposed here.
"""
import hashlib
from datetime import datetime, timezone
from typing import Optional

from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

import settings
from db import get_session
import interest
import leads
import notifications
import site_domain
import lead_notifications
import offers
import photos as photo_rules
import quotes as quote_rules
import reminders as reminder_rules
import shop_apply
import shop_reply
import throttle
from models import City, OfferPhoto, Shop, ShopOffer

router = APIRouter(prefix="/api/public", tags=["public"])

# A driver may genuinely need their link again, but a link that leaks must not become a way to fill
# one inbox. Counted per quote, by a digest rather than the raw token, because the person retrying is
# usually on a phone that changed networks between attempts and a caller key would forget them.
quote_resends = throttle.Attempts(limit=3, window=3600)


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
    """The few facts the front end needs before it can render honestly.

    `site_url` is the address the product calls itself - the same stored value every link in every email
    is built from, so a page can name one canonical address instead of accepting whichever host the
    visitor arrived on. Empty when nobody has set it, and the page then falls back to its own address.
    """
    return {
        "environment": settings.APP_ENV,
        # Staging-only review tools (state preview, attribution inspector).
        "preview_enabled": not settings.is_production(),
        "site_indexing_enabled": settings.site_indexing_enabled(),
        "site_url": notifications.public_app_url(),
        "contact_email": site_domain.contact_email(),
    }


@router.get("/offers/{offer_id}/photos/{photo_id}")
def public_offer_photo(offer_id: UUID, photo_id: UUID, session: Session = Depends(get_session)):
    """One photograph a shop sent with an offer.

    Served only while the offer behind it is visible. New responses are not cached, so a subsequent
    request checks visibility again. This cannot revoke bytes already downloaded or previously cached.
    """
    photo = session.get(OfferPhoto, photo_id)
    if photo is None or photo.offer_id != offer_id:
        raise HTTPException(status_code=404, detail="Picture not found")
    offer = session.get(ShopOffer, offer_id)
    if offer is None or offers.why_not_public(session, offer):
        raise HTTPException(status_code=404, detail="Picture not found")
    if settings.is_production() and (offer.is_demo or offer.shop.is_demo):
        raise HTTPException(status_code=404, detail="Picture not found")
    return Response(
        content=photo.data,
        media_type=photo.content_type,
        headers={
            "Cache-Control": "no-store",
            "ETag": f'"{photo.sha256}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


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
def public_offers(
    city: str,
    need: str,
    size: str,
    condition: Optional[str] = Query(None, pattern="^(new|used)$"),
    max_price: Optional[int] = Query(None, ge=1, description="Budget in whole dollars"),
    tire_type: Optional[str] = Query(None, pattern="^(winter|all_season|summer|performance|unknown)$"),
    shop: Optional[str] = Query(None, max_length=160, description="Shop slug from a shop-specific link: listed first"),
    limit: int = Query(offers.MAX_PUBLIC_OFFERS, ge=1, le=offers.MAX_PUBLIC_OFFERS),
    session: Session = Depends(get_session),
):
    """Confirmed offers for a driver. Read-only, database-backed. Only buy_2_tires and buy_4_tires can match."""
    q = offers.public_offers_query(city, need, size, condition, max_price * 100 if max_price else None, shop, limit,
                                   tire_type=tire_type)
    if q is None:
        return {"offers": [], "unconfirmed_match_count": 0}
    raw_rows = list(session.scalars(q).unique().all())
    booked_map: dict[str, int] = {}
    if raw_rows:
        import routing as routing_rules
        city_tz = (
            raw_rows[0].shop.city.timezone
            if raw_rows[0].shop and raw_rows[0].shop.city and raw_rows[0].shop.city.timezone
            else "America/Toronto"
        )
        booked_map = routing_rules._booked_today_map(
            session, {o.shop_id for o in raw_rows}, datetime.now(timezone.utc), tz_name=city_tz,
        )
    matched = offers.differentiate_public_offers(
        [
            offers.serialize_public_offer(
                o,
                size,
                has_open_bay_today=(
                    int(o.shop.install_capacity_per_day or 0) <= 0
                    or booked_map.get(str(o.shop_id), 0) < int(o.shop.install_capacity_per_day or 0)
                ),
            )
            for o in raw_rows
        ],
        raw_rows,
    )
    unconfirmed = 0
    if not matched:
        unconfirmed = offers.unconfirmed_offers_count(
            session, city, need, size,
            condition=condition,
            max_price_cents=max_price * 100 if max_price else None,
            tire_type=tire_type,
        )
    return {"offers": matched, "unconfirmed_match_count": unconfirmed}


@router.get("/cities/{slug}/offers")
def public_city_offers(
    slug: str,
    package: Optional[str] = Query(None, pattern="^(pair|set_of_4)$"),
    condition: Optional[str] = Query(None, pattern="^(new|used)$"),
    size: Optional[str] = Query(None, max_length=40),
    tire_type: Optional[str] = Query(None, pattern="^(winter|all_season|summer|performance)$"),
    shop: Optional[str] = Query(None, max_length=160),
    limit: int = Query(offers.MAX_CITY_OFFERS, ge=1, le=offers.MAX_CITY_OFFERS),
    session: Session = Depends(get_session),
):
    """Live, weekly-confirmed rack inventory for a city's public inventory wall. Strictly read-only."""
    city = session.scalars(listed_cities_query().where(City.slug == slug.lower())).one_or_none()
    if city is None:
        raise HTTPException(status_code=404, detail="Location not found")
    if city.launch_status != "live":
        return {
            "city": serialize_city(city),
            "offers": [],
            "available_sizes": [],
            "counts": {"total": 0, "pair": 0, "set_of_4": 0, "new": 0, "used": 0},
        }
    q = offers.city_offers_query(
        city.slug,
        package_type=package,
        condition=condition,
        size=size,
        tire_type=tire_type,
        shop_slug=shop,
        limit=limit,
    )
    rows = [] if q is None else list(session.scalars(q).unique().all())
    serialized = offers.differentiate_public_offers(
        [offers.serialize_city_offer(o) for o in rows],
        rows,
    )
    sizes = sorted({o["tire_size"] for o in serialized if o.get("tire_size")})
    return {
        "city": serialize_city(city),
        "offers": serialized,
        "available_sizes": sizes,
        "counts": {
            "total": len(serialized),
            "pair": sum(1 for o in serialized if o["package_type"] == "pair"),
            "set_of_4": sum(1 for o in serialized if o["package_type"] == "set_of_4"),
            "new": sum(1 for o in serialized if o["condition"] == "new"),
            "used": sum(1 for o in serialized if o["condition"] == "used"),
        },
    }


@router.get("/cities/{slug}/shops/{shop_slug}")
def public_city_shop(
    slug: str,
    shop_slug: str,
    session: Session = Depends(get_session),
):
    """Public SEO showcase for one active partner shop in a live city.

    Strictly privacy-safe: returns shop name, slug, city/subareas, and live verified all-in offers
    with photos. Never exposes street address, phone, email, or private intake tokens before booking.
    """
    city = session.scalars(listed_cities_query().where(City.slug == slug.lower())).one_or_none()
    if city is None or city.launch_status != "live":
        raise HTTPException(status_code=404, detail="Shop not found")
    shop = session.scalars(
        select(Shop).where(
            Shop.city_id == city.id,
            Shop.slug == shop_slug.lower(),
            Shop.status == "active",
        )
    ).one_or_none()
    if shop is None or (settings.is_production() and shop.is_demo):
        raise HTTPException(status_code=404, detail="Shop not found")
    q = offers.city_offers_query(city.slug, shop_slug=shop.slug, limit=offers.MAX_CITY_OFFERS)
    rows = [] if q is None else [
        r for r in session.scalars(q).unique().all() if r.shop_id == shop.id
    ]
    serialized = [offers.serialize_city_offer(o, blind=False) for o in rows]
    sizes = sorted({o["tire_size"] for o in serialized if o.get("tire_size")})
    # An unlisted, share-only flyer: the shop's own page names the shop, so it must never be
    # indexed and must never be treated as a marketplace landing page.
    return JSONResponse(
        content={
            "city": serialize_city(city),
            "shop": {
                "name": shop.name,
                "slug": shop.slug,
                "sells_used_tires": bool(shop.sells_used_tires),
            },
            "offers": serialized,
            "available_sizes": sizes,
        },
        headers={"X-Robots-Tag": "noindex, nofollow"},
    )


def _public_guard(request: Request, scope: str) -> None:
    """A ceiling on submissions from one connection, so a script cannot fill the desk.

    Counted per form, so a burst of coming-soon interest for cities we do not serve can never block a
    driver who is actually trying to buy tires. The header tells an honest client when to come back;
    the message tells a person to phone instead, which is the right answer for a real driver anyway.
    """
    key = f"{scope}:{throttle.caller_key(request.headers, request.client)}"
    wait = throttle.public_writes.consume(key)
    if wait > 0:
        raise HTTPException(status_code=429, headers={"Retry-After": str(int(wait) + 1)},
                            detail="Too many submissions from this connection just now. "
                                   "Wait a few minutes, or call us and we will take it down by hand.")


@router.post("/leads", status_code=201)
def create_lead(request: Request, body: dict = Body(...),
                session: Session = Depends(get_session)):
    """Checkpoint 7: the driver's request.

    The driver's public write route: it creates a lead, stores attribution, and sends the driver
    confirmation and operator alert. It never creates a quote, booking or install. Submitting again
    with the same key returns the original lead (200) instead of a duplicate.

    `/api/public/shop-apply` is the only other public write: a shop asking to join. It stores an
    application for the desk to review and never creates a live shop, an offer or a lead.
    """
    _public_guard(request, "leads")
    try:
        lead, created = leads.create_lead(session, body)
    except leads.LeadValidationError as exc:
        raise HTTPException(status_code=422, detail={"problems": exc.problems})

    if created:
        # Lead and job are already durable. Delivery failure must not lose the driver submission.
        try:
            lead_notifications.process_one(session, lead.id)
        except Exception:
            session.rollback()
            lead_notifications.logger.exception("lead notification attempt failed for %s", lead.id)

    payload = {
        "lead": {"reference": str(lead.id)[:8].upper(), "status": lead.status},
        "confirmation": leads.confirmation_for(lead, lead.requested_city.name),
        "duplicate": not created,
    }
    return JSONResponse(status_code=201 if created else 200, content=payload)


@router.post("/interest", status_code=201)
def register_interest(request: Request, body: dict = Body(...),
                     session: Session = Depends(get_session)):
    """Coming-soon interest. Never a lead, never a shop notification, never a promise.

    A live city is refused with a pointer to the real request, so this can never become a shadow
    lead path. Asking twice with the same email or phone returns the original (200).
    """
    _public_guard(request, "interest")
    try:
        registration, created = interest.create(session, body)
    except interest.InterestValidationError as exc:
        raise HTTPException(status_code=422, detail={"problems": exc.problems})

    city = session.get(City, registration.city_id)
    payload = {
        "registration": {"id": str(registration.id)},
        "confirmation": interest.confirmation_for(registration, city),
        "duplicate": not created,
    }
    return JSONResponse(status_code=201 if created else 200, content=payload)


@router.get("/quotes/{token}")
def get_quote(token: str, session: Session = Depends(get_session)):
    """One quote, for the driver holding the link. The token is the only credential."""
    try:
        quote = quote_rules.by_token(session, token)
        return quote_rules.public_state(session, quote)
    except quote_rules.QuoteError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/quotes/{token}/recheck")
def recheck_quote(token: str, session: Session = Depends(get_session)):
    """The driver asking, in one tap, for an aged price to be confirmed again. Writes one stamp."""
    try:
        result = quote_rules.request_recheck(session, token)
    except quote_rules.QuoteError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    return result


@router.post("/quotes/{token}/resend")
def resend_quote(token: str, session: Session = Depends(get_session)):
    """The driver asking, from their own page, for the same quote link to be emailed again.

    It sends the identical message to the address already on the lead: no new contact detail is
    collected, no price is offered that the shop did not give, and nothing is booked. Rate limited
    per quote so a forwarded link cannot be used to hammer an inbox.
    """
    key = "quote-resend:" + hashlib.sha256((token or "").strip().encode()).hexdigest()[:24]
    wait = quote_resends.consume(key)
    if wait > 0:
        raise HTTPException(status_code=429, headers={"Retry-After": str(int(wait) + 1)},
                            detail="We have just sent that a few times. Give it a few minutes, "
                                   "then try again.")
    try:
        result = quote_rules.resend_link(session, token)
    except quote_rules.QuoteError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    return result


@router.post("/quotes/{token}/reminder-reply")
def reminder_reply(token: str, body: Optional[dict] = Body(default=None),
                   session: Session = Depends(get_session)):
    """The driver's one-tap answer to the day-before reminder. Idempotent, and it books nothing.

    The token is the same credential the driver already holds, so this collects no new contact detail.
    "I need another time" records the answer and puts the driver on the desk's list; it does not move
    the appointment, because a new time is agreed with the shop by a person.
    """
    answer = str((body or {}).get("answer") or "").strip()
    try:
        quote = quote_rules.by_token(session, token)
        result = reminder_rules.record_reply(session, quote, answer, datetime.now(timezone.utc))
    except quote_rules.QuoteError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    session.commit()
    return result


@router.post("/quotes/{token}/accept")
def accept_quote(token: str, body: Optional[dict] = Body(default=None),
                 session: Session = Depends(get_session)):
    """The driver accepting their quote. Idempotent, and it books nothing."""
    timing_note = body.get("timing_note") if isinstance(body, dict) else None
    try:
        result = quote_rules.accept_from_link(session, token, timing_note=timing_note)
    except quote_rules.QuoteError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    return result


@router.get("/shop-reply/{token}")
def get_shop_reply(token: str, session: Session = Depends(get_session)):
    """The ask as the shop sees it, behind its own link. Read-only: an inbox scanner opening this
    must not answer anything on the shop's behalf."""
    try:
        lead = shop_reply.by_token(session, token)
        return shop_reply.public_state(session, lead)
    except shop_reply.ShopReplyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.post("/shop-reply/{token}/answer")
def answer_shop_reply(token: str, body: dict = Body(...),
                      session: Session = Depends(get_session)):
    """The shop's answer: still available, a different set, or gone.

    It records what a shop said and nothing more - it publishes no price, quotes no driver and books
    nothing. Repeating the same answer is not an error; changing it is refused.
    """
    outcome = str((body or {}).get("outcome") or "").strip().lower()
    if outcome not in shop_reply.CHOICES:
        raise HTTPException(status_code=422, detail="Answer must be one of: "
                            + ", ".join(shop_reply.CHOICES) + ".")
    try:
        lead = shop_reply.by_token(session, token, for_update=True)
        result = shop_reply.record(
            session, lead, outcome,
            note=(body or {}).get("note"),
            price_all_in_cents=(body or {}).get("price_all_in_cents"),
            window=(body or {}).get("window"),
            reason_code=(body or {}).get("reason_code"),
            retract_confirmed=(body or {}).get("retract_confirmed") is True,
        )
    except shop_reply.ShopReplyError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()
    return result


@router.post("/shop-apply", status_code=201)
def apply_as_shop(request: Request, body: dict = Body(...),
                  session: Session = Depends(get_session)):
    """Self-driven shop onboarding request, open to any geographical location.

    Creates a pending ShopApplication (never a public shop or offer), notifies the desk and confirms
    by email, and returns any real unmatched local driver requests already waiting in that city.
    """
    _public_guard(request, "shop-apply")
    try:
        application, created, demand = shop_apply.submit_application(session, body)
    except shop_apply.ShopApplyValidationError as exc:
        raise HTTPException(status_code=422, detail={"problems": exc.problems})

    if created:
        shop_apply.notify(session, application, demand)
    session.commit()

    city = session.get(City, application.city_id) if application.city_id else None
    # The endpoint is unauthenticated, including on duplicate requests. Never return the
    # previously stored contact details, rack notes, private links or operator notes.
    serialized = shop_apply.serialize(application, city)
    public_fields = ("id", "reference", "business_name", "email", "city_name", "region",
                     "city_matched", "city_slug", "city_status", "status")
    payload = {
        "application": {key: serialized[key] for key in public_fields},
        "local_demand": demand,
        "duplicate": not created,
        "message": (
            f"An earlier request for {application.business_name} was approved. Check your email for the "
            "private shop link, or contact the desk if you need it again."
            if not created and application.status == "approved" else
            f"We received {application.business_name}'s onboarding request. "
            "Our desk will review it and send your private shop link."
        ),
    }
    return JSONResponse(status_code=201 if created else 200, content=payload)


@router.get("/unsubscribe/{token}", include_in_schema=False)
def unsubscribe_confirm_page(token: str, session: Session = Depends(get_session)):
    """Read-only confirmation page so inbox link scanners never unsubscribe a driver by accident."""
    from html import escape
    from fastapi.responses import HTMLResponse
    import audience as audience_rules
    from models import EmailSubscription

    raw = (token or "").strip()
    sub = session.scalar(select(EmailSubscription).where(EmailSubscription.unsubscribe_token == raw))
    if sub is None:
        return HTMLResponse(
            "<!doctype html><html><body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px'>"
            "<h1>Link not recognized</h1><p>This unsubscribe link is invalid or expired.</p></body></html>",
            status_code=404,
            headers={"X-Robots-Tag": "noindex, nofollow"},
        )
    safe_token = escape(raw)
    already = not sub.opted_in and sub.unsubscribed_at is not None
    if already:
        body = (
            "<h1>You're already unsubscribed</h1>"
            "<p>You won't receive seasonal tire deals or Rack Drop alerts from Tires4Today.</p>"
        )
    else:
        body = (
            "<h1>Unsubscribe from Tires4Today alerts?</h1>"
            "<p>Tap below to stop receiving seasonal tire deals, changeover reminders, and local shop offers. "
            "This does not cancel an active tire quote you asked for.</p>"
            f"<form method='post' action='/api/public/unsubscribe/{safe_token}?ui=1'>"
            "<button type='submit' style='background:#0c60c0;color:#fff;border:0;border-radius:10px;"
            "padding:12px 20px;font-size:16px;font-weight:600;cursor:pointer'>Unsubscribe</button></form>"
        )
    try:
        footer = escape(audience_rules.mailing_address_footer())
    except audience_rules.MailingAddressMissing:
        # No mailing address configured is a reason not to send commercial email, not a reason to
        # break the page a driver is standing on.
        footer = "Tires4Today"
    return HTMLResponse(
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='robots' content='noindex'>"
        f"<title>Unsubscribe — Tires4Today</title></head>"
        f"<body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px;line-height:1.5'>"
        f"{body}<hr style='margin:28px 0;border:0;border-top:1px solid #e2e8f0'>"
        f"<p style='font-size:12px;color:#64748b'>{footer}</p></body></html>",
        headers={"X-Robots-Tag": "noindex, nofollow"},
    )


@router.post("/unsubscribe/{token}")
def unsubscribe_execute(token: str, ui: int = Query(0), session: Session = Depends(get_session)):
    """Execute one-click CASL unsubscribe (also compatible with RFC 8058 List-Unsubscribe-Post).

    A mail client's one-click POST and a driver pressing the button on the confirmation page hit the
    same URL, so the page's form says `?ui=1` and gets a page back. Without it a driver who pressed
    Unsubscribe would be shown the JSON body meant for a mail server.
    """
    import audience as audience_rules

    sub = audience_rules.unsubscribe_by_token(session, token)
    if sub is None:
        if ui:
            from fastapi.responses import HTMLResponse
            return HTMLResponse(
                "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
                "<meta name='robots' content='noindex'><title>Link not recognized — Tires4Today</title>"
                "</head><body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px'>"
                "<h1>Link not recognized</h1><p>This unsubscribe link is invalid or expired.</p>"
                "</body></html>",
                status_code=404,
                headers={"X-Robots-Tag": "noindex, nofollow"},
            )
        raise HTTPException(status_code=404, detail="Unsubscribe link is not valid.")
    session.commit()
    if ui:
        from fastapi.responses import HTMLResponse
        return HTMLResponse(
            "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            "<meta name='robots' content='noindex'><title>Unsubscribed — Tires4Today</title>"
            "</head><body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px;"
            "line-height:1.5'><h1>You're unsubscribed</h1>"
            "<p>You won't receive seasonal tire deals or Rack Drop alerts from Tires4Today. "
            "An active tire quote you asked for is not affected.</p></body></html>",
            headers={"X-Robots-Tag": "noindex, nofollow"},
        )
    return {
        "unsubscribed": True,
        "message": "You have been unsubscribed from Tires4Today promotional and Rack Drop emails.",
    }


@router.get("/checkin/{token}", include_in_schema=False)
def checkin_confirm_page(token: str, session: Session = Depends(get_session)):
    """Scanner-safe read-only 24h post-visit check-in page with 1-tap POST buttons."""
    from html import escape
    from fastapi.responses import HTMLResponse
    import checkin as checkin_rules

    try:
        lead = checkin_rules.by_token(session, token)
    except checkin_rules.CheckinError:
        return HTMLResponse(
            "<!doctype html><html><body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px'>"
            "<h1>Check-in link not recognized</h1><p>This check-in link is invalid or expired.</p></body></html>",
            status_code=404,
            headers={"X-Robots-Tag": "noindex, nofollow"},
        )
    safe_token = escape((token or "").strip())
    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    shop_label = escape(shop.name) if shop else "the partner shop"
    if lead.checkin_responded_at and lead.checkin_response:
        label = escape(checkin_rules.CHECKIN_LABELS.get(lead.checkin_response, lead.checkin_response))
        body = (
            "<h1>Thanks — we recorded your check-in</h1>"
            f"<p>Recorded answer for your visit at <strong>{shop_label}</strong>: {label}.</p>"
        )
    else:
        btn_style = (
            "display:block;width:100%;margin-top:10px;padding:13px 16px;border-radius:10px;"
            "font-size:15px;font-weight:600;cursor:pointer;text-align:left"
        )
        body = (
            f"<h1>How was your visit at {shop_label}?</h1>"
            "<p>One tap helps us confirm the shop honoured your all-in quote and keeps our network honest.</p>"
            f"<form method='post' action='/api/public/checkin/{safe_token}'>"
            f"<button type='submit' name='response' value='installed_as_quoted' "
            f"style='{btn_style};background:#0c60c0;color:#fff;border:0'>"
            "Yes — installed at the quoted all-in price</button>"
            f"<button type='submit' name='response' value='price_changed' "
            f"style='{btn_style};background:#fff;color:#0f172a;border:1px solid #cbd5e1'>"
            "Installed, but the price changed at the counter</button>"
            f"<button type='submit' name='response' value='rescheduled' "
            f"style='{btn_style};background:#fff;color:#0f172a;border:1px solid #cbd5e1'>"
            "Rescheduled for another day</button>"
            f"<button type='submit' name='response' value='did_not_go' "
            f"style='{btn_style};background:#fff;color:#475569;border:1px solid #cbd5e1'>"
            "I didn't end up going</button>"
            "</form>"
        )
    return HTMLResponse(
        f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='robots' content='noindex'>"
        f"<title>Visit check-in — Tires4Today</title></head>"
        f"<body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px;line-height:1.5'>"
        f"{body}</body></html>",
        headers={"X-Robots-Tag": "noindex, nofollow"},
    )


@router.post("/checkin/{token}")
async def checkin_execute(token: str, request: Request, session: Session = Depends(get_session)):
    """Record a driver's 24h post-visit check-in answer (JSON or HTML form POST, idempotent)."""
    from html import escape
    from urllib.parse import parse_qs
    from fastapi.responses import HTMLResponse
    import checkin as checkin_rules

    content_type = (request.headers.get("content-type") or "").lower()
    is_form = "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type
    response_val = ""
    note_val = None
    if is_form:
        raw_body = (await request.body()).decode("utf-8", errors="ignore")
        parsed = parse_qs(raw_body, keep_blank_values=True)
        response_val = (parsed.get("response") or [""])[0]
        note_val = (parsed.get("note") or [None])[0]
    else:
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(status_code=422, detail="Expected a JSON body with 'response'.")
        if not isinstance(body, dict):
            raise HTTPException(status_code=422, detail="Expected a JSON object.")
        response_val = body.get("response") or ""
        note_val = body.get("note")

    try:
        result = checkin_rules.record_checkin(session, token, response_val, note=note_val)
    except checkin_rules.CheckinError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)
    session.commit()

    if is_form:
        label = escape(result["label"])
        return HTMLResponse(
            "<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='robots' content='noindex'>"
            "<title>Thanks — Tires4Today</title></head>"
            "<body style='font-family:system-ui;max-width:480px;margin:48px auto;padding:0 16px;line-height:1.5'>"
            f"<h1>Thanks for checking in!</h1><p>We recorded: <strong>{label}</strong>.</p>"
            "<p>— Sam, Tires4Today</p></body></html>",
            headers={"X-Robots-Tag": "noindex, nofollow"},
        )
    return result


