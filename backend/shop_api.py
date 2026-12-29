"""The shop's own routes. No login, no cookie, no session: the token in the path is the whole credential.

Prefix is /api/shop so it can never be confused with the driver routes (/api/public) or the operator
routes (/api/admin). A shop link therefore leaks exactly one shop's own prices, never a lead.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, Request, Response, UploadFile
from sqlalchemy.orm import Session

import intake
import photos as photo_rules
import throttle
from db import get_session

router = APIRouter(prefix="/api/shop", tags=["shop"])


def _shop(token: str, session: Session):
    try:
        return intake.shop_from_token(session, token, touch=True)
    except intake.IntakeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


def _fail(exc: "intake.IntakeError"):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


def _limit(request: Request, shop, scope: str, counter: throttle.Attempts) -> None:
    key = f"{scope}:{shop.id}:{throttle.caller_key(request.headers, request.client)}"
    wait = counter.wait_for(key)
    if wait > 0:
        raise HTTPException(
            status_code=429,
            headers={"Retry-After": str(int(wait) + 1)},
            detail="Too many requests in a short time. Wait a few minutes and try again.",
        )
    counter.fail(key)


def _wrap(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except intake.IntakeError as exc:
        _fail(exc)
    except photo_rules.PhotoError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/{token}")
def shop_home(token: str, session: Session = Depends(get_session)):
    """One request answers the whole page: who you are, what is live, what needs a tap."""
    shop = _shop(token, session)
    view = _wrap(intake.shop_view, session, shop)
    session.commit()
    return view


@router.get("/{token}/start")
def start(token: str, session: Session = Depends(get_session)):
    """The four beats: the shop's numbers, its first price, the weekly ritual, and what arrives."""
    shop = _shop(token, session)
    view = _wrap(intake.start_view, session, shop)
    session.commit()
    return view


@router.post("/{token}/profile")
def profile(token: str, request: Request, body: Optional[dict] = Body(default=None),
            session: Session = Depends(get_session)):
    """The four lines the shop checks on the way in. Pre-filled from the call; only edits are sent."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    body = body if isinstance(body, dict) else {}
    result = _wrap(intake.save_profile, session, shop, body)
    session.commit()
    return result


@router.post("/{token}/numbers")
def numbers(token: str, request: Request, body: Optional[dict] = Body(default=None),
            session: Session = Depends(get_session)):
    """Beat 1: their own two numbers. Both optional; skipping costs nothing."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    body = body if isinstance(body, dict) else {}
    result = _wrap(intake.save_numbers, session, shop, body.get("avg_set"),
                   body.get("wanted_sets_week"))
    session.commit()
    return result


@router.post("/{token}/step")
def step(token: str, request: Request, body: Optional[dict] = Body(default=None),
         session: Session = Depends(get_session)):
    """Resume where they stopped. Monotonic, so a reopened link never goes backwards."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    body = body if isinstance(body, dict) else {}
    result = _wrap(intake.set_step, session, shop, body.get("step", 0))
    session.commit()
    return result


@router.post("/{token}/offers", status_code=201)
def add_offer(token: str, request: Request, body: dict = Body(...), session: Session = Depends(get_session)):
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.add_offer, session, shop, body)
    session.commit()
    return result


@router.patch("/{token}/offers/{offer_id}")
def update_draft_offer(token: str, offer_id: str, request: Request, body: dict = Body(...),
                       session: Session = Depends(get_session)):
    """Edit a draft (or reopen a paused offer into draft) freely while waiting for desk publish."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.update_draft_offer, session, shop, offer_id, body)
    session.commit()
    return result


@router.delete("/{token}/offers/{offer_id}")
def withdraw_draft_offer(token: str, offer_id: str, request: Request, session: Session = Depends(get_session)):
    """Withdraw an unpublished draft offer immediately and free its rack slot."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.delete_draft_offer, session, shop, offer_id)
    session.commit()
    return result


@router.get("/{token}/offers/{offer_id}/photos")
def list_offer_photos(token: str, offer_id: str, session: Session = Depends(get_session)):
    """Photos attached to one of this shop's own offers."""
    shop = _shop(token, session)
    result = _wrap(intake.list_offer_photos, session, shop, offer_id)
    session.commit()
    return result


@router.get("/{token}/offers/{offer_id}/photos/{photo_id}")
def get_offer_photo(token: str, offer_id: str, photo_id: UUID,
                    session: Session = Depends(get_session)):
    """Serve one photograph belonging to this shop's own offer, even while draft, unconfirmed, or paused.

    Read-only and strictly isolated by shop token so thumbnails on `/shop/{token}` never break when an
    offer waits for weekly confirmation or review.
    """
    shop = _shop(token, session)
    photo = _wrap(intake.get_offer_photo, session, shop, offer_id, photo_id)
    return Response(
        content=photo.data,
        media_type=photo.content_type,
        headers={
            "Cache-Control": "private, max-age=86400",
            "ETag": f'"{photo.sha256}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
        },
    )


@router.post("/{token}/offers/{offer_id}/photos", status_code=201)
async def upload_offer_photo(token: str, offer_id: str, request: Request, file: UploadFile = File(...),
                             caption: str = Form(default=""),
                             session: Session = Depends(get_session)):
    """Attach one phone photo directly from the shop's bay. Strips EXIF/GPS and resizes automatically."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_upload", throttle.shop_uploads)
    raw = await file.read(photo_rules.MAX_UPLOAD_BYTES + 1)
    result = _wrap(intake.add_offer_photo, session, shop, offer_id, raw, caption)
    session.commit()
    return result


@router.delete("/{token}/offers/{offer_id}/photos/{photo_id}")
def delete_offer_photo(token: str, offer_id: str, photo_id: UUID, request: Request,
                       session: Session = Depends(get_session)):
    """Remove one photo from one of this shop's own offers."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.remove_offer_photo, session, shop, offer_id, photo_id)
    session.commit()
    return result


@router.post("/{token}/offers/{offer_id}/confirm")
def confirm_offer(token: str, offer_id: str, request: Request, body: Optional[dict] = Body(default=None),
                  session: Session = Depends(get_session)):
    """'Still this price this week.' Optionally with a new price, which then needs publishing."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.confirm_offer, session, shop, offer_id, body or {})
    session.commit()
    return result


@router.post("/{token}/offers/{offer_id}/pause")
def pause_offer(token: str, offer_id: str, request: Request, body: Optional[dict] = Body(default=None),
                session: Session = Depends(get_session)):
    """'Gone.' Removed from the site immediately; the shop's own history keeps the record."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.pause_offer, session, shop, offer_id, (body or {}).get("reason"))
    session.commit()
    return result


@router.post("/{token}/offers/confirm-all")
def confirm_all_offers(token: str, request: Request, session: Session = Depends(get_session)):
    """The weekly ritual in one tap: every active price that needs a tap, confirmed at once."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.confirm_all, session, shop)
    session.commit()
    return result


@router.post("/{token}/quiet")
def set_quiet(token: str, request: Request, body: Optional[dict] = Body(default=None),
              session: Session = Depends(get_session)):
    """The one-tap reminder switch, from the page and from every email's footer link."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    body = body if isinstance(body, dict) else {}
    opt_in = body.get("opt_in")
    if opt_in is None:
        opt_in = not bool(shop.nudge_opt_in)
    result = _wrap(intake.set_reminders, session, shop, bool(opt_in))
    session.commit()
    return result


@router.post("/{token}/requests/{request_id}/answer")
def answer_request(token: str, request_id: str, request: Request, body: dict = Body(...),
                   session: Session = Depends(get_session)):
    """Answer an open driver inquiry assigned to this shop directly from `/shop/{token}`."""
    shop = _shop(token, session)
    _limit(request, shop, "shop_write", throttle.shop_writes)
    result = _wrap(intake.answer_shop_request, session, shop, request_id, body)
    session.commit()
    return result
