"""The shop's own routes. No login, no cookie, no session: the token in the path is the whole credential.

Prefix is /api/shop so it can never be confused with the driver routes (/api/public) or the operator
routes (/api/admin). A shop link therefore leaks exactly one shop's own prices, never a lead.
"""
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

import intake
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
