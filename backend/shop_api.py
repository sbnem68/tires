"""The shop's own routes. No login, no cookie, no session: the token in the path is the whole credential.

Prefix is /api/shop so it can never be confused with the driver routes (/api/public) or the operator
routes (/api/admin). A shop link therefore leaks exactly one shop's own prices, never a lead.
"""
from typing import Optional

from uuid import UUID

from fastapi import APIRouter, Body, Depends, File, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

import intake
import photos as photo_rules
from db import get_session

router = APIRouter(prefix="/api/shop", tags=["shop"])


def _shop(token: str, session: Session):
    try:
        return intake.shop_from_token(session, token, touch=True)
    except intake.IntakeError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)


def _fail(exc: "intake.IntakeError"):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


def _wrap(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except intake.IntakeError as exc:
        _fail(exc)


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
def profile(token: str, body: Optional[dict] = Body(default=None),
            session: Session = Depends(get_session)):
    """The four lines the shop checks on the way in. Pre-filled from the call; only edits are sent."""
    shop = _shop(token, session)
    body = body if isinstance(body, dict) else {}
    result = _wrap(intake.save_profile, session, shop, body)
    session.commit()
    return result


@router.post("/{token}/numbers")
def numbers(token: str, body: Optional[dict] = Body(default=None),
            session: Session = Depends(get_session)):
    """Beat 1: their own two numbers. Both optional; skipping costs nothing."""
    shop = _shop(token, session)
    body = body if isinstance(body, dict) else {}
    result = _wrap(intake.save_numbers, session, shop, body.get("avg_set"),
                   body.get("wanted_sets_week"))
    session.commit()
    return result


@router.post("/{token}/step")
def step(token: str, body: Optional[dict] = Body(default=None),
         session: Session = Depends(get_session)):
    """Resume where they stopped. Monotonic, so a reopened link never goes backwards."""
    shop = _shop(token, session)
    body = body if isinstance(body, dict) else {}
    result = _wrap(intake.set_step, session, shop, body.get("step", 0))
    session.commit()
    return result


@router.post("/{token}/offers", status_code=201)
def add_offer(token: str, body: dict = Body(...), session: Session = Depends(get_session)):
    shop = _shop(token, session)
    result = _wrap(intake.add_offer, session, shop, body)
    session.commit()
    return result


@router.post("/{token}/offers/{offer_id}/confirm")
def confirm_offer(token: str, offer_id: str, body: Optional[dict] = Body(default=None),
                  session: Session = Depends(get_session)):
    """'Still this price this week.' Optionally with a new price, which then needs publishing."""
    shop = _shop(token, session)
    result = _wrap(intake.confirm_offer, session, shop, offer_id, body or {})
    session.commit()
    return result


@router.post("/{token}/offers/{offer_id}/pause")
def pause_offer(token: str, offer_id: str, body: Optional[dict] = Body(default=None),
                session: Session = Depends(get_session)):
    """'Gone.' Removed from the site immediately; the shop's own history keeps the record."""
    shop = _shop(token, session)
    result = _wrap(intake.pause_offer, session, shop, offer_id, (body or {}).get("reason"))
    session.commit()
    return result


@router.post("/{token}/offers/{offer_id}/restore")
def restore_offer(token: str, offer_id: str, session: Session = Depends(get_session)):
    """'Put it back.' Undo a take-down; the price returns to whatever its confirmation supports."""
    shop = _shop(token, session)
    result = _wrap(intake.restore_offer, session, shop, offer_id)
    session.commit()
    return result


@router.post("/{token}/offers/confirm-all")
def confirm_all_offers(token: str, session: Session = Depends(get_session)):
    """The weekly ritual in one tap: every active price that needs a tap, confirmed at once."""
    shop = _shop(token, session)
    result = _wrap(intake.confirm_all, session, shop)
    session.commit()
    return result


@router.post("/{token}/quiet")
def set_quiet(token: str, body: Optional[dict] = Body(default=None),
              session: Session = Depends(get_session)):
    """The one-tap reminder switch, from the page and from every email's footer link."""
    shop = _shop(token, session)
    body = body if isinstance(body, dict) else {}
    opt_in = body.get("opt_in")
    if opt_in is None:
        opt_in = not bool(shop.nudge_opt_in)
    result = _wrap(intake.set_reminders, session, shop, bool(opt_in))
    session.commit()
    return result


# ---- The shop's own photographs (AG-0115) ----
#
# Until this existed the desk uploaded every picture on the shop's behalf, from photos the shop had to
# text or email in. The shop now takes them on its own phone, on the slot they belong to. Same rules as
# the desk's uploader in admin_api (it stays, as the backup): decoded and re-encoded with Pillow, EXIF and
# GPS stripped, 1600px long edge, 3 to 11 per set, duplicates refused. The token reaches only this
# shop's own offers, and only prices that hold a slot (active or draft).

def _photo_fail(exc: "photo_rules.PhotoError"):
    raise HTTPException(status_code=exc.status_code, detail=exc.message)


@router.get("/{token}/offers/{offer_id}/photos")
def list_photos(token: str, offer_id: str, session: Session = Depends(get_session)):
    shop = _shop(token, session)
    offer = _wrap(intake.shop_offer_for_photos, session, shop, offer_id)
    result = {"photos": photo_rules.serialize_many(photo_rules.photos_of(session, offer.id)),
              "coverage": photo_rules.coverage(session, offer)}
    session.commit()
    return result


@router.post("/{token}/offers/{offer_id}/photos", status_code=201)
async def upload_photo(token: str, offer_id: str, file: UploadFile = File(...),
                       session: Session = Depends(get_session)):
    """One picture per request, so a slow phone connection loses one photo, never the whole set."""
    shop = _shop(token, session)
    offer = _wrap(intake.shop_offer_for_photos, session, shop, offer_id)
    raw = await file.read()
    try:
        result = photo_rules.add(session, offer, raw)
    except photo_rules.PhotoError as exc:
        session.rollback()
        _photo_fail(exc)
    session.commit()
    return result


@router.delete("/{token}/offers/{offer_id}/photos/{photo_id}")
def delete_photo(token: str, offer_id: str, photo_id: str, session: Session = Depends(get_session)):
    shop = _shop(token, session)
    offer = _wrap(intake.shop_offer_for_photos, session, shop, offer_id)
    try:
        result = photo_rules.remove(session, offer, UUID(str(photo_id)))
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="That picture is not on this offer.")
    except photo_rules.PhotoError as exc:
        _photo_fail(exc)
    session.commit()
    return result


@router.get("/{token}/offers/{offer_id}/photos/{photo_id}/raw")
def photo_bytes(token: str, offer_id: str, photo_id: str, session: Session = Depends(get_session)):
    """The shop's own picture, whatever state its price is in.

    The public photo route serves a picture only while the offer is visible to drivers, which is right
    for drivers and wrong for the shop: a price waiting to publish, needing its weekly tap, or taken down
    would show the shop broken images of its own set (found by the AG-0115 browser pass). This route is
    reached only through the shop's own link and only for its own offers, and it is never cached publicly.
    """
    shop = _shop(token, session)
    offer = _wrap(intake._own_offer, session, shop, offer_id)
    try:
        pid = UUID(str(photo_id))
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Picture not found")
    photo = session.get(photo_rules.models.OfferPhoto, pid)
    if photo is None or photo.offer_id != offer.id:
        raise HTTPException(status_code=404, detail="Picture not found")
    session.commit()
    return Response(
        content=photo.data,
        media_type=photo.content_type,
        headers={
            "Cache-Control": "private, max-age=86400",
            "ETag": f'"{photo.sha256}"',
            "Content-Security-Policy": "default-src 'none'; sandbox",
            "Referrer-Policy": "no-referrer",
        },
    )
