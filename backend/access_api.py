"""The public door: four routes, no token in front of them, and nothing to guess.

    GET  /api/access/state    what this deployment can honestly promise
    POST /api/access/admin    an owner or operator asks for a link
    POST /api/access/shop     a shop asks for the link it already has
    POST /api/access/verify   a link is spent, and an admin gets a session token

Everything here is reachable without credentials, which is the point - a person who cannot get in cannot
use a token to say so. Three consequences shape the code.

**The answer to a request is always the same.** Whether an address is an owner, an operator, a shop, or
nobody's, the sentence is identical and the shape of the JSON is identical. The only variable is whether
this deployment has a mailbox at all, which is a fact about the deployment and not about a person.

**Requests are counted per connection.** Five link requests in a quarter of an hour is more than a person
with two devices can produce, and the ceiling means an unauthenticated endpoint cannot be used to fill a
stranger's inbox. The counter is incremented on every attempt rather than only failures, because here a
"successful" attempt is itself the cost.

**Nothing here is left uncommitted.** `db.get_session` closes the session without committing, because
every other router commits its own writes. This one did not, so a link was minted, emailed, and then
rolled back with the request: the answer said "check the log" and `access_links` stayed empty, which made
the whole portal a polite no-op in production. Each write below commits before it answers.

**Spending a link is counted per failure.** A token is 24 random bytes, so guessing is not realistic; a
person pasting a link that half-copied is. Ten bad tokens in ten minutes buys a wait, and a good token
clears it - the same shape as the admin token gate, for the same reason.
"""
from __future__ import annotations

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from sqlalchemy.orm import Session

import access
import throttle
from db import get_session

router = APIRouter(prefix="/api/access", tags=["access"])

# Link requests: generous enough for a person who mistyped their own address twice, tight enough that a
# script cannot use this route as a mail relay.
link_requests = throttle.Attempts(limit=5, window=900)

# Spent-link attempts: counted on failure only, cleared on success.
verify_attempts = throttle.Attempts(limit=10, window=600)


def _caller(request: Request, scope: str) -> str:
    return f"{scope}:{throttle.caller_key(request.headers, request.client)}"


def _guard_request(request: Request, scope: str) -> str:
    key = _caller(request, scope)
    wait = link_requests.wait_for(key)
    if wait > 0:
        raise HTTPException(
            status_code=429, headers={"Retry-After": str(int(wait) + 1)},
            detail="That is a lot of links in a short time. Wait a few minutes, or ask the desk to "
                   "send one by hand.",
        )
    link_requests.fail(key)
    return key


def _body_email(body: dict) -> str:
    value = body.get("email") if isinstance(body, dict) else None
    return value if isinstance(value, str) else ""


@router.get("/state")
def access_state(session: Session = Depends(get_session)):
    """Read-only, and safe to call from a page load: no address is asked for, no row is written."""
    return access.state(session)


@router.post("/admin")
def request_admin_link(request: Request, body: dict = Body(...),
                       session: Session = Depends(get_session)):
    """Ask for a desk sign-in link. The response is the same for every address."""
    _guard_request(request, "access-admin")
    answer = access.request_admin(session, _body_email(body), str(request.base_url))
    # The link row and the email record are the whole point of the request; without this the answer
    # above describes something that no longer exists by the time it is read.
    session.commit()
    return answer


@router.post("/shop")
def request_shop_link(request: Request, body: dict = Body(...),
                      session: Session = Depends(get_session)):
    """Ask for a shop's page link again. Nothing new is created: the link already exists."""
    _guard_request(request, "access-shop")
    answer = access.request_shop(session, _body_email(body), str(request.base_url))
    # No link is created here, but the message record is, and "was this shop sent its link, and when"
    # has to have an answer tomorrow.
    session.commit()
    return answer


@router.post("/verify")
def verify_link(request: Request, body: dict = Body(...),
                session: Session = Depends(get_session)):
    """Spend a link. An admin link comes back as a session token; a bad one costs an attempt."""
    key = _caller(request, "access-verify")
    wait = verify_attempts.wait_for(key)
    if wait > 0:
        raise HTTPException(status_code=429, headers={"Retry-After": str(int(wait) + 1)},
                            detail="Too many attempts with that link. Wait a few minutes and ask for "
                                   "a fresh one.")
    token = body.get("token") if isinstance(body, dict) else None
    try:
        result = access.confirm(session, token if isinstance(token, str) else "")
    except access.AccessError as error:
        verify_attempts.fail(key)
        # A refusal commits nothing, so the row keeps its state: still valid until it expires, still
        # refused to anyone else.
        raise HTTPException(status_code=error.status_code, detail=error.message)
    verify_attempts.clear(key)
    # The session this hands back is a row in `admin_sessions`. Uncommitted, it would be a token that
    # never existed - the person would be signed out on the next request, holding a dead string.
    session.commit()
    return result
