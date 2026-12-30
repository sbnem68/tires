"""Getting in without remembering anything.

Two front doors, one idea: an email address that we already know is the credential, and everything else
is a consequence of it.

    admin   ask for a link -> one-time link (20 minutes) -> a 12-hour session, named after the person
    shop    ask for a link -> the shop's own permanent page, re-sent

Why a session rather than the account token: the account token is shown once at creation and stored as a
hash, and it is meant for a person to keep. An emailed link is not - it sits in an inbox, gets forwarded,
and is opened on a phone that gets lost. So a link is spent on the spot and exchanged for something with
an ending. The account token is never in an email, and revoking the account ends every session with it.

What this module refuses to do:

- **Say whether an address is known.** Every answer to a request is identical, whether the address belongs
  to an owner, an operator, a shop, or nobody. The only variation is a global, checkable fact - whether
  this deployment has a mail server at all - because the alternative is telling a person to check an inbox
  that will stay empty forever.
- **Send a shop a new credential.** A shop's link is permanent, so a re-send re-sends that link. Making a
  new one behind an email would kill the copy already taped to the counter.
- **Let a link be used twice.** The row is spent the first time it is opened, and a spent link answers the
  same way an expired one does.
"""
from __future__ import annotations

import hashlib
from urllib.parse import urlsplit
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

import adminauth
import emails as email_rules
import notifications
import settings
from models import AccessLink, AdminUser, EmailMessage, Shop

# Twenty minutes: long enough to walk to the phone, short enough that a forwarded message is not a
# standing key. There is no "remember this link" - asking again costs one tap.
LINK_TTL = timedelta(minutes=20)

# One link per address per minute, so a second tap on the form is a no-op rather than a second email.
RESEND_GAP = timedelta(seconds=60)

# How many shop addresses one email may carry. A person with three locations is the realistic case and
# the list stays readable; beyond that the answer is a phone call.
MAX_SHOPS_PER_EMAIL = 5

TOKEN_BYTES = 24

ADMIN_SENTENCE = ("If that address belongs to a desk account, a link is on its way. It works once, for "
                  "20 minutes.")
SHOP_SENTENCE = ("If that address belongs to a shop, its page link is on its way. The link does not "
                 "expire - it is the same page every week.")
NO_TRANSPORT_SENTENCE = ("This deployment has no mail server configured yet, so nothing could be sent. "
                         "Use the token you were given, or have the deployment's owner configure mail delivery.")
PREVIEW_SENTENCE = ("This deployment is a preview: mail is written to the server log rather than "
                    "delivered, so check the log for the link.")


class AccessError(Exception):
    """A refusal a person should read as a sentence, not a stack trace."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def normalise_email(value: Optional[str]) -> Optional[str]:
    """Lower, trimmed, and only if it could plausibly be an address. Never raises: a bad address gets the
    same answer as an unknown one."""
    email = (value or "").strip().lower()
    if not email or " " in email or "@" not in email or len(email) > 200:
        return None
    local, _, domain = email.partition("@")
    if not local or "." not in domain:
        return None
    return email


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def _safe_link_base(base_url: str = "") -> str:
    """Never build production credentials from a request-controlled Host header."""
    configured = notifications.public_app_url().strip().rstrip("/")
    # Request-host fallback is only for local/preview links that cannot deliver to a real inbox.
    if not settings.is_production() and notifications.transport_name() not in notifications.REAL_TRANSPORTS:
        return configured or (base_url or "").rstrip("/")
    try:
        parsed = urlsplit(configured)
        hostname = parsed.hostname
    except ValueError:
        return ""
    if (parsed.scheme != "https" or not hostname or parsed.username or parsed.password
            or parsed.query or parsed.fragment or parsed.path not in ("", "/")):
        return ""
    return configured


def _real_delivery_possible() -> bool:
    """Whether a link could actually reach an inbox from an address this deployment can vouch for.

    A mailbox that cannot receive is worse than an honest shrug, and a link built from a request
    header is worse than no link: on a real deployment both are refused here rather than mailed.
    """
    if settings.is_production() or notifications.transport_name() in notifications.REAL_TRANSPORTS:
        return bool(_safe_link_base())
    return True


def state(session: Session) -> dict:
    """What the portal needs to be honest about before anyone types an address.

    `can_email` is false when this deployment cannot send at all. The screen says so instead of inviting
    a person to wait for a message that was never going to arrive.
    """
    transport = notifications.transport_name()
    owners = session.scalars(
        select(AdminUser).where(AdminUser.revoked_at.is_(None))
    ).all()
    return {
        # Only a real mail transport (HTTPS provider or SMTP) reaches an inbox. Console writes to the
        # log and `none` writes nowhere; both are shown as they are so the screen stays honest.
        "can_email": transport in notifications.REAL_TRANSPORTS and bool(_safe_link_base()),
        "transport": transport,
        "accounts": len(owners),
        # False until the first account exists: the bootstrap token is the only way in, and the portal
        # says so in words rather than failing silently.
        "desk_open": bool(owners),
    }


def _delivery_sentence(default: str) -> str:
    """The one place the portal is allowed to be specific, because the fact is about the deployment
    rather than about any person: a mailbox that cannot receive is worse than an honest shrug."""
    transport = notifications.transport_name()
    if not _real_delivery_possible():
        return "Sign-in links are temporarily unavailable. Please contact the desk."
    if transport in notifications.REAL_TRANSPORTS:
        return default
    if transport == "console":
        return PREVIEW_SENTENCE
    return NO_TRANSPORT_SENTENCE


# --------------------------------------------------------------------------- asking for a way in

def request_admin(session: Session, email: Optional[str], base_url: str,
                 now: Optional[datetime] = None) -> dict:
    """Create a one-time link for a desk account and email it. Always answers the same way.

    `base_url` is where the link points. It comes from the request when `PUBLIC_APP_URL` is unset, so a
    development box links to itself rather than to production.
    """
    moment = now or _now()
    address = normalise_email(email)
    answer = {"ok": True, "transport": notifications.transport_name(),
              "message": _delivery_sentence(ADMIN_SENTENCE)}
    if address is None or not _real_delivery_possible():
        return answer

    user = session.scalar(
        select(AdminUser).where(AdminUser.email.is_not(None),
                                AdminUser.revoked_at.is_(None))
        .where(func_lower(AdminUser.email) == address)
    )
    if user is None:
        return answer

    recent = session.scalar(
        select(AccessLink).where(AccessLink.purpose == "admin", AccessLink.email == address,
                                 AccessLink.used_at.is_(None),
                                 AccessLink.expires_at > moment,
                                 AccessLink.created_at > moment - RESEND_GAP)
    )
    if recent is not None:
        # A second tap within the minute: the first link is still live, so nothing new is minted.
        return answer

    token = _new_token()
    link = AccessLink(purpose="admin", email=address, admin_user_id=user.id,
                      token_hash=_hash(token), expires_at=moment + LINK_TTL)
    session.add(link)
    session.flush()

    url = link_url(base_url, token)
    body = admin_link_text(user, url, moment)
    email_rules.send(session, "admin_signin", subject="Your Tires4Today desk sign-in link",
                     body=body, to=address, dedupe_key=f"admin-signin:{link.id}", now=moment)
    return answer


def request_shop(session: Session, email: Optional[str], base_url: str,
                now: Optional[datetime] = None) -> dict:
    """Re-send the shop's own permanent link, to the address it is already on file with.

    No row is created: the link exists and always has. What the request does is prove the address can
    receive mail, which is the only thing a portal can add here.

    `Shop.is_demo.is_(False)` is unconditional across every environment so security-adjacent access
    routing never forks by `APP_ENV`. When a demo shop's address is submitted, the public response
    stays identical (zero enumeration) while the email log records a `skipped` row so operators see
    why nothing was sent instead of hitting a silent black hole.
    """
    moment = now or _now()
    address = normalise_email(email)
    answer = {"ok": True, "transport": notifications.transport_name(),
              "message": _delivery_sentence(SHOP_SENTENCE)}
    if address is None or not _real_delivery_possible():
        return answer

    shops = session.scalars(
        select(Shop).where(Shop.email.is_not(None))
        .where(func_lower(Shop.email) == address)
        .where(Shop.is_demo.is_(False))
        .where(Shop.status.in_(("active", "onboarding")))
        .order_by(Shop.created_at)
        .limit(MAX_SHOPS_PER_EMAIL)
    ).all()
    if not shops:
        demo_shop = session.scalar(
            select(Shop).where(Shop.email.is_not(None))
            .where(func_lower(Shop.email) == address)
            .where(Shop.is_demo.is_(True))
            .where(Shop.status.in_(("active", "onboarding")))
            .order_by(Shop.created_at)
            .limit(1)
        )
        if demo_shop is not None:
            skip_key = f"shop-link-demo-skip:{demo_shop.id}:{moment.strftime('%Y-%m-%dT%H:%M')}"
            existing = session.scalar(
                select(EmailMessage).where(
                    EmailMessage.kind == "shop_link",
                    EmailMessage.dedupe_key == skip_key,
                )
            )
            if existing is None:
                session.add(EmailMessage(
                    kind="shop_link",
                    audience="shop",
                    shop_id=demo_shop.id,
                    to_address=address,
                    subject="Your Tires4Today page link",
                    body=(f"Skipped /access shop link request for demo shop {demo_shop.name} "
                          f"({demo_shop.slug}). Demo shops are unconditionally excluded from /access; "
                          "use a non-demo test shop to test real shop link delivery."),
                    transport=notifications.transport_name(),
                    status="skipped",
                    error="demo shop excluded from /access",
                    dedupe_key=skip_key,
                    created_at=moment,
                ))
                session.flush()
        return answer

    body = shop_links_text(shops, base_url)
    email_rules.send(session, "shop_link", subject="Your Tires4Today page link", body=body,
                     to=address, shop=shops[0],
                     dedupe_key=f"shop-link:{address}:{moment.strftime('%Y-%m-%dT%H:%M')}", now=moment)
    return answer


# --------------------------------------------------------------------------- spending it

def confirm(session: Session, token: str, now: Optional[datetime] = None) -> dict:
    """Spend a link. An admin link becomes a session; a shop link would become its page, but shops never
    receive one of these rows - their link is the page address itself."""
    moment = now or _now()
    cleaned = (token or "").strip()
    if not cleaned:
        raise AccessError("That link is incomplete. Ask for a fresh one.", 410)

    link = session.scalar(select(AccessLink).where(AccessLink.token_hash == _hash(cleaned)).with_for_update())
    if link is None:
        # Not "used": this token was never one of ours, which is a different sentence and a more useful
        # one - a half-copied link is the usual cause, and it says so.
        raise AccessError("That link is not valid. Ask for a fresh one.", 410)
    if link.used_at is not None:
        raise AccessError("That link has already been used. Ask for a fresh one.", 410)
    if _aware(link.expires_at) <= moment:
        raise AccessError("That link has expired. Ask for a fresh one.", 410)

    link.used_at = moment
    user = session.get(AdminUser, link.admin_user_id) if link.admin_user_id else None
    if user is None or user.revoked_at is not None:
        session.flush()
        raise AccessError("That account is no longer active. Ask an owner for a new one.", 403)

    session_token, _ = adminauth.issue_session(session, user, via="link", now=moment)
    session.flush()
    return {
        "purpose": "admin",
        "token": session_token,
        "name": user.name,
        "role": user.role,
        "email": user.email,
        "expires_at": (moment + adminauth.SESSION_TTL).isoformat(),
        "redirect": "/admin/desk",
    }


# --------------------------------------------------------------------------- the words

def link_url(base_url: str, token: str) -> str:
    """The address the email points at. `PUBLIC_APP_URL` wins, because the host behind a proxy does not
    know its own public name; the request's base URL is the fallback for a development box."""
    base = _safe_link_base(base_url)
    return f"{base}/access?token={token}"


def admin_link_text(user: AdminUser, url: str, moment: datetime) -> str:
    first = (user.name or "").split(" ")[0]
    return "\n".join([
        f"Hi {first},",
        "",
        "Here is your sign-in link for the Tires4Today desk:",
        "",
        url,
        "",
        "It works once, and it stops working 20 minutes after it was sent. Opening it signs you in for "
        "the rest of the day on that device - there is no password to remember.",
        "",
        "If you did not ask for this, nothing has happened: the link only works once, and only for the "
        "first person to open it. You can ignore this message.",
        "",
        "- Tires4Today",
    ])


def shop_links_text(shops: list[Shop], base_url: str) -> str:
    """One message, one line per location. A shop with two addresses should not get two emails that look
    like a mistake."""
    lines = ["Hi,", "",
             "Here is the link to your Tires4Today page again. It does not expire, and there is no "
             "password - the link is the whole sign-in.",
             ""]
    for shop in shops:
        url = intake_link(shop, base_url)
        lines.append(f"{shop.name}:")
        lines.append(url)
        lines.append("")
    lines.extend([
        "On the page you can confirm this week's prices in one tap, change one, or add a size you "
        "stock. It takes about a minute a week.",
        "",
        "If you did not ask for this, you can ignore it - nothing has changed.",
        "",
        "- Tires4Today",
    ])
    return "\n".join(lines)


def intake_link(shop: Shop, base_url: str) -> str:
    """The shop's page address, built the same way everywhere. Kept here so the shop email and the admin
    screen cannot drift into two different URLs."""
    base = _safe_link_base(base_url)
    return f"{base}/shop/{shop.intake_token}"


# A tiny helper rather than importing `func` for one call: it keeps the two lookups above readable and
# makes it obvious that the comparison is case-insensitive on both sides.
def func_lower(column):
    from sqlalchemy import func
    return func.lower(column)


# Exposed for the API's throttle, so a burst of requests is a wait rather than a mailbox full of links.
def development_link_echo() -> bool:
    """True only on a developer's own machine. The staging host and production keep the link in the log
    and out of the response, because the response is readable by whoever typed the address."""
    return settings.APP_ENV == "development"
