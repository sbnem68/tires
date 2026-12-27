"""Who is working the desk.

Why this exists
---------------
Everything on `/api/admin` was gated by one environment variable. That is enough to keep strangers out
and not enough for anything else: two people share one secret, revoking a lost laptop means changing it
for both, and every action in `lead_events` is attributed to the word "operator" rather than to a person.

An account here is deliberately small - a name, a role, and a token you can revoke on its own:

    owner     can create and revoke accounts, and do everything an operator can
    operator  can work the desk: offers, leads, quotes, visits, receipts
    scheduler can only start due receipt/nudge runs
    agent     AI/automation assistant with revocable token, named actor trail, and no owner rights

The token is shown once, at creation, and only its SHA-256 is stored. The last four characters are kept
so a person can recognise their own row without the token being recoverable.

The shared `ADMIN_TOKEN` is not deleted: it still works until the first live account exists, which is
how the first account gets created, and `ADMIN_ALLOW_SHARED_TOKEN=true` keeps it working after that for
a deployment that wants both. A shell escape hatch exists for the day a token is lost: run
`python -m adminauth --name "Sam" --role owner` from `backend/`.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import ADMIN_ROLES, AdminSession, AdminUser

TOKEN_BYTES = 32
LEGACY_NAME = "shared token"

# How long a session minted from an emailed link lasts. A working day, not a working month: the point of
# a link is that it can be handed out again cheaply, so nothing here needs to be long-lived.
SESSION_TTL = timedelta(hours=12)

# last_seen_at is written at most this often per account, so a busy desk does not write a row per read.
SEEN_EVERY = timedelta(minutes=10)


class AdminAuthError(Exception):
    """A refusal the operator should read as a sentence, not a stack trace."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class Who:
    """The identity behind a request. `legacy` means the shared token, which has no name."""

    name: str
    role: str
    legacy: bool = False
    user_id: Optional[str] = None
    email: Optional[str] = None

    @property
    def is_owner(self) -> bool:
        return self.role == "owner"

    @property
    def is_agent(self) -> bool:
        return self.role == "agent"


LEGACY_WHO = Who(name=LEGACY_NAME, role="owner", legacy=True)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


def create(session: Session, name: str, role: str = "operator", email: Optional[str] = None,
           created_by: Optional[str] = None) -> tuple[AdminUser, str]:
    """Create an account and return (user, token). This is the only moment the token exists in clear."""
    name = (name or "").strip()[:120]
    if not name:
        raise AdminAuthError("An account needs a name.")
    if role not in ADMIN_ROLES:
        raise AdminAuthError(f"Role must be one of: {', '.join(ADMIN_ROLES)}.")
    email = (email or "").strip() or None
    if email and ("@" not in email or " " in email or len(email) > 200):
        raise AdminAuthError("That does not look like an email address.")

    token = _new_token()
    user = AdminUser(name=name, email=email, role=role, token_hash=hash_token(token),
                     token_hint=token[-4:], created_by=(created_by or None))
    session.add(user)
    session.flush()
    return user, token


def active_owners(session: Session) -> int:
    return len(session.scalars(
        select(AdminUser).where(AdminUser.role == "owner", AdminUser.revoked_at.is_(None))
    ).all())


def authenticate(session: Session, token: str) -> Optional[AdminUser]:
    """The account this token belongs to, or None. Never reveals whether a hash exists.

    Two kinds of token are accepted and they mean the same thing to every caller: the account's own
    token, and a session minted from an emailed link. The session is checked second - an account token
    is the longer-lived credential and the common case.
    """
    if not token:
        return None
    digest = hash_token(token)
    user = session.scalar(select(AdminUser).where(AdminUser.token_hash == digest))
    if user is None or user.revoked_at is not None:
        user = _session_user(session, digest)
        if user is None:
            return None
    elif not hmac.compare_digest(user.token_hash, digest):  # defensive: the lookup already matched
        return None
    now = _now()
    if user.last_seen_at is None or (now - _as_aware(user.last_seen_at)) > SEEN_EVERY:
        user.last_seen_at = now
        session.flush()
    return user


def _session_user(session: Session, digest: str) -> Optional[AdminUser]:
    """The account behind a live session token, or None.

    Four things can make a session stop working, and all four answer the same way - "not signed in" -
    because telling them apart would tell a stranger which of the four they hit: spent, expired,
    revoked, or belonging to an account that has since been revoked.
    """
    now = _now()
    row = session.scalar(select(AdminSession).where(AdminSession.token_hash == digest))
    if row is None or row.revoked_at is not None:
        return None
    if _as_aware(row.expires_at) <= now:
        return None
    user = session.get(AdminUser, row.admin_user_id)
    if user is None or user.revoked_at is not None:
        return None
    if row.last_seen_at is None or (now - _as_aware(row.last_seen_at)) > SEEN_EVERY:
        row.last_seen_at = now
        session.flush()
    return user


def issue_session(session: Session, user: AdminUser, ttl: timedelta = SESSION_TTL,
                  via: str = "link", now: Optional[datetime] = None) -> tuple[str, AdminSession]:
    """Mint a session token for a person, and return it once. Only its hash is stored."""
    moment = now or _now()
    token = _new_token()
    row = AdminSession(admin_user_id=user.id, token_hash=hash_token(token), via=via,
                       expires_at=moment + ttl, last_seen_at=moment)
    session.add(row)
    session.flush()
    return token, row


def revoke_sessions(session: Session, user: AdminUser, now: Optional[datetime] = None) -> int:
    """End every session for an account. Called when an account is revoked."""
    moment = now or _now()
    rows = session.scalars(
        select(AdminSession).where(AdminSession.admin_user_id == user.id,
                                   AdminSession.revoked_at.is_(None))
    ).all()
    for row in rows:
        row.revoked_at = moment
    session.flush()
    return len(rows)


def _as_aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def shared_token(session: Session) -> Optional[str]:
    """The legacy token, but only while it is the only way in - or when explicitly kept on."""
    configured = os.environ.get("ADMIN_TOKEN", "")
    if not configured:
        return None
    if os.environ.get("ADMIN_ALLOW_SHARED_TOKEN", "").strip().lower() in ("1", "true", "yes"):
        return configured
    # Bootstrap window: no live owner yet, so there is no other way to create the first account.
    return configured if active_owners(session) == 0 else None


def who_from_token(session: Session, token: str) -> Optional[Who]:
    """Resolve a bearer token to a person. Accounts first, then the bootstrap shared token."""
    user = authenticate(session, token)
    if user is not None:
        return Who(name=user.name, role=user.role, legacy=False, user_id=str(user.id),
                   email=user.email)
    legacy = shared_token(session)
    if legacy and token and hmac.compare_digest(legacy, token):
        return LEGACY_WHO
    return None


def set_role(session: Session, user: AdminUser, role: str, by: Who) -> AdminUser:
    """Move an account between roles without reissuing its token.

    The two refusals are the ones that would lock the door from the inside: demoting yourself out of
    the only role that can hand out access, and demoting the last owner so nobody can. An owner may
    demote another owner while a second one exists - that is a handover, not a lockout.
    """
    if role not in ADMIN_ROLES:
        raise AdminAuthError(f"Role must be one of: {', '.join(ADMIN_ROLES)}.", 400)
    if user.revoked_at is not None:
        raise AdminAuthError("That account is revoked. Create a new one instead.", 409)
    if role == user.role:
        return user
    if user.role == "owner" and role != "owner" and active_owners(session) <= 1:
        # Only the last owner is stuck: with a second owner in place, stepping down is a handover.
        if by.user_id and str(user.id) == by.user_id:
            raise AdminAuthError("You are the last owner, so you cannot change your own role. "
                                 "Make another owner first.", 409)
        raise AdminAuthError("This is the last owner. Make another owner first.", 409)
    user.role = role
    session.flush()
    return user


def revoke(session: Session, user: AdminUser, by: Who) -> AdminUser:
    if user.revoked_at is not None:
        raise AdminAuthError("That account is already revoked.", 409)
    if by.user_id and str(user.id) == by.user_id:
        raise AdminAuthError("You cannot revoke the account you are using.", 409)
    if user.role == "owner" and active_owners(session) <= 1:
        raise AdminAuthError("This is the last owner. Promote another account first.", 409)
    user.revoked_at = _now()
    revoke_sessions(session, user, now=user.revoked_at)
    session.flush()
    return user


def serialize(user: AdminUser) -> dict:
    """Everything the screen needs, and never the token."""
    return {
        "id": str(user.id),
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "token_hint": user.token_hint,
        "created_by": user.created_by,
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "revoked_at": user.revoked_at.isoformat() if user.revoked_at else None,
        "last_seen_at": user.last_seen_at.isoformat() if user.last_seen_at else None,
        "active": user.revoked_at is None,
    }


def list_users(session: Session) -> list[dict]:
    users = session.scalars(select(AdminUser).order_by(AdminUser.created_at)).all()
    return [serialize(user) for user in users]


if __name__ == "__main__":  # pragma: no cover - the escape hatch when every token is lost
    import argparse

    from db import SessionLocal

    parser = argparse.ArgumentParser(description="Create an admin account and print its token once.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--role", default="owner", choices=list(ADMIN_ROLES))
    parser.add_argument("--email", default=None)
    args = parser.parse_args()
    with SessionLocal() as session:
        user, token = create(session, args.name, args.role, args.email, created_by="shell")
        session.commit()
        print(f"{user.name} ({user.role})")
        print(token)
