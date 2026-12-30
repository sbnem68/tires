"""Who asked us to stop, why we believe them, and whether outreach may be sent.

The registry is deliberately about outreach rather than every message. A person who says stop to a
pitch has not asked to lose the directions to a booking they made or the receipt for their own listing,
and suppressing those would turn a compliance fix into a service failure. Which email kinds count as
outreach lives on `emails.KINDS` as `outreach: True`, so the boundary is reviewable in one place.

Nothing here ingests a STOP reply yet. The enforcement slice can accept an operator's recorded request
today; reply capture, alias review and counsel's channel policy remain separate work.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import OutreachSuppression

REASONS = ("stop_reply", "unsubscribe", "operator_request", "complaint", "import")
SOURCES = ("prospect_reply", "shop_reply", "driver_reply", "public_unsubscribe", "admin", "import")


class OutreachError(Exception):
    def __init__(self, message: str, status_code: int = 409):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def normalize(email: Optional[str]) -> str:
    value = (email or "").strip().lower()
    if not value or "@" not in value or len(value) > 320:
        raise OutreachError("Enter the email address that asked us to stop.", 422)
    return value


def active_for(session: Session, email: Optional[str]) -> Optional[OutreachSuppression]:
    try:
        value = normalize(email)
    except OutreachError:
        return None
    return session.scalars(
        select(OutreachSuppression).where(
            OutreachSuppression.email == value,
            OutreachSuppression.released_at.is_(None),
        )
    ).first()


def is_suppressed(session: Session, email: Optional[str]) -> bool:
    return active_for(session, email) is not None


def suppress(session: Session, email: Optional[str], *, reason: str, source: str,
             source_detail: Optional[str] = None, note: Optional[str] = None,
             actor: Optional[str] = None) -> dict:
    value = normalize(email)
    reason = (reason or "").strip()
    source = (source or "").strip()
    if reason not in REASONS:
        raise OutreachError("Choose a reason the record can explain.", 422)
    if source not in SOURCES:
        raise OutreachError("Choose where the request came from.", 422)
    existing = active_for(session, value)
    if existing is not None:
        return {**serialize(existing), "already_suppressed": True}
    row = OutreachSuppression(
        email=value, reason=reason, source=source,
        source_detail=(source_detail or "").strip()[:200] or None,
        note=(note or "").strip() or None,
        created_by=(actor or "").strip()[:120] or None,
    )
    session.add(row)
    session.flush()
    return {**serialize(row), "already_suppressed": False}


def release(session: Session, suppression_id: UUID, *, actor: Optional[str] = None,
            note: Optional[str] = None) -> dict:
    row = session.get(OutreachSuppression, suppression_id)
    if row is None:
        raise OutreachError("That suppression no longer exists.", 404)
    note = (note or "").strip()
    if not note:
        raise OutreachError("Say why this address is being released.", 422)
    if row.released_at is not None:
        return {**serialize(row), "already_released": True}
    row.released_at = datetime.now(timezone.utc)
    row.released_by = (actor or "").strip()[:120] or None
    row.release_note = note
    session.flush()
    return {**serialize(row), "already_released": False}


def listing(session: Session, include_released: bool = False, limit: int = 200) -> dict:
    query = select(OutreachSuppression).order_by(OutreachSuppression.created_at.desc()).limit(limit)
    if not include_released:
        query = query.where(OutreachSuppression.released_at.is_(None))
    rows = session.scalars(query).all()
    return {"suppressions": [serialize(row) for row in rows], "count": len(rows)}


def serialize(row: OutreachSuppression) -> dict:
    return {
        "id": str(row.id),
        "email": row.email,
        "reason": row.reason,
        "source": row.source,
        "source_detail": row.source_detail,
        "note": row.note,
        "created_by": row.created_by,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "released_at": row.released_at.isoformat() if row.released_at else None,
        "released_by": row.released_by,
        "release_note": row.release_note,
        "active": row.released_at is None,
    }
