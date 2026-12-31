"""The queue half of a release notification: commit the intention, then deliver it.

Why this exists: booking a visit is the conversion event. The driver gets directions and the shop gets
notice that a car is coming, and both used to leave inside the request. A provider timeout at that moment
could not undo the booking, and could not be retried either - the message existed only in the log. Now the
rows are written in the same transaction as `released_at`, and this module owns delivery from there.

What this deliberately does not promise: exactly-once. A crash after the provider accepted a message but
before the row was marked complete re-sends it. That is the honest trade for never losing the directions,
and the plan says so out loud (`docs/TRANSACTIONAL_OUTBOX_PLAN.md`). "Sent" below means the provider
accepted the message, never that a person read it.

See `models.EmailOutbox`, migration `0032`, and `lead_notifications.py` for the pattern this copies.
"""
import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import emails as email_rules
import notifications
import outreach as outreach_rules
from models import EmailMessage, EmailOutbox, LeadEvent

log = logging.getLogger(__name__)

# Five retries after the first attempt: 1, 5, 15 and 60 minutes, then six hours. That is roughly seven
# hours of trying, which spans a provider outage of the kind that actually happens, and still leaves the
# desk most of a business day to ring the shop if it never lands. Then a person takes over, visibly.
BACKOFF_MINUTES = (1, 5, 15, 60, 360)
MAX_ATTEMPTS = len(BACKOFF_MINUTES) + 1  # the first try plus five retries


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _recipient(item: dict, spec: dict) -> str:
    """Who this message is for, or an empty string. Never falls back to the desk."""
    shop = item.get("shop")
    address = (item.get("to") or "").strip()
    if address:
        return address
    if shop is not None and spec.get("audience") == "shop":
        return email_rules.shop_recipient(shop) or ""
    return ""


def queue_many(session: Session, messages: list[dict], now: Optional[datetime] = None) -> list[dict]:
    """Commit 2+ messages for delivery, in the caller's transaction, and report each as `queued`.

    Every argument is already composed, so the worker needs nothing from this request. The call is
    additive to the booking: if the provider is down, the booking still commits and the queue keeps the
    message. A missing address is still recorded as `skipped` rather than queued, because retrying a
    message with no recipient can only ever fail.
    """
    moment = now or _now()
    results: list[dict] = []
    for item in messages:
        kind = item["kind"]
        spec = email_rules.KINDS.get(kind)
        if spec is None:
            raise email_rules.EmailError(f"Unknown email kind: {kind}", 500)
        shop = item.get("shop")
        shop_id = getattr(shop, "id", None)
        lead_id = item.get("lead_id")
        dedupe_key = item.get("dedupe_key")
        recipient = _recipient(item, spec)

        # The unique index on (kind, dedupe_key) makes a second tap one row. Checked here so the
        # caller gets the same "deduped" answer the direct send path gives.
        #
        # A queued row is still owed a delivery, so it blocks a second queue entry: re-activating a
        # shop must not mail it twice. A *sent* row blocks only when it actually left on a real
        # transport (or the current transport is not real), the same rule `emails.send` uses. A
        # console-held or terminally failed record therefore never permanently blocks a later real
        # send - otherwise turning on SMTP would leave every earlier console welcome undeliverable.
        existing = email_rules._existing(session, kind, dedupe_key)
        if existing is not None:
            current_transport = notifications.transport_name()
            pending = session.scalar(
                select(EmailOutbox).where(
                    EmailOutbox.email_message_id == existing.id,
                    EmailOutbox.completed_at.is_(None),
                    EmailOutbox.failed_at.is_(None),
                ).limit(1)
            )
            blocks = pending is not None or (existing.status == "sent" and (
                existing.transport in notifications.REAL_TRANSPORTS
                or current_transport not in notifications.REAL_TRANSPORTS
            ))
            if blocks:
                # The message row records the latest attempt, which may have failed; the outbox row decides
                # whether delivery is still owed. Reporting a failed attempt as terminal while its retry is
                # active would tell the desk to act on a message the queue is still working on.
                status = "queued" if pending is not None else existing.status
                results.append({"id": str(existing.id), "ok": status == "sent", "deduped": True,
                                "status": status, "transport": existing.transport,
                                "to": existing.to_address, "subject": existing.subject,
                                "kind": kind, "error": existing.error,
                                "next_attempt_at": (pending.next_attempt_at.isoformat()
                                                    if pending is not None and pending.next_attempt_at else None)})
                continue
            # The active uniqueness key moves only because a new explicit request replaces a completed
            # held or failed record. The old outbox row keeps the original key, so the history still says
            # which message it belonged to.
            existing.dedupe_key = None
            session.flush()

        message = EmailMessage(kind=kind, audience=spec["audience"], shop_id=shop_id, lead_id=lead_id,
                               to_address=recipient, subject=item["subject"], body=item["body"],
                               status="queued", dedupe_key=dedupe_key)
        session.add(message)
        session.flush()

        if not recipient:
            message.status = "skipped"
            message.error = "no email address on file"
            session.flush()
            results.append({"id": str(message.id), "ok": False, "deduped": False, "status": "skipped",
                            "transport": notifications.transport_name(), "to": "", "kind": kind,
                            "subject": item["subject"], "error": message.error})
            continue

        row = EmailOutbox(kind=kind, audience=spec["audience"], to_address=recipient,
                          subject=item["subject"], body=item["body"], dedupe_key=dedupe_key,
                          lead_id=lead_id, shop_id=shop_id, email_message_id=message.id,
                          payload={"headers": item.get("headers") or {}}, next_attempt_at=moment)
        session.add(row)
        session.flush()
        results.append({"id": str(row.id), "message_id": str(message.id), "ok": True, "deduped": False,
                        "status": "queued", "transport": notifications.transport_name(),
                        "to": recipient, "subject": item["subject"], "kind": kind, "error": None})
    return results


def queue(session: Session, **item) -> dict:
    """Commit one message for delivery. The single-message form of `queue_many`."""
    return queue_many(session, [item])[0]


def summary(session: Session, now: Optional[datetime] = None) -> dict:
    """How much mail is waiting, how much is due, and how much has been given up on.

    A scheduled drain needs to report what it found as well as what it did. `due` is what a drain will
    attempt now; `pending` counts everything still owed a delivery inside its retry budget; `gave_up`
    is the terminal set a person must act on. `oldest_due_at` is the age signal: a due row that has sat
    for hours is a worker that is not running, which is exactly the gap this schedule closes.
    """
    moment = now or _now()
    waiting = (EmailOutbox.completed_at.is_(None), EmailOutbox.failed_at.is_(None))
    due = session.scalar(
        select(func.count()).select_from(EmailOutbox).where(*waiting, EmailOutbox.next_attempt_at <= moment)
    ) or 0
    pending = session.scalar(
        select(func.count()).select_from(EmailOutbox).where(*waiting)
    ) or 0
    gave_up = session.scalar(
        select(func.count()).select_from(EmailOutbox).where(EmailOutbox.failed_at.is_not(None))
    ) or 0
    oldest = session.scalar(
        select(func.min(EmailOutbox.next_attempt_at)).where(*waiting)
    )
    return {"due": int(due), "pending": int(pending), "gave_up": int(gave_up),
            "oldest_due_at": oldest.isoformat() if oldest else None}


def due_ids(session: Session, now: Optional[datetime] = None, limit: int = 10) -> list:
    """Ids of rows that are due, oldest first. No lock: `process_one` claims a row when it takes it."""
    moment = now or _now()
    return list(session.scalars(
        select(EmailOutbox.id)
        .where(EmailOutbox.completed_at.is_(None), EmailOutbox.failed_at.is_(None),
               EmailOutbox.next_attempt_at <= moment)
        .order_by(EmailOutbox.next_attempt_at)
        .limit(limit)
    ).all())


def _terminal(session: Session, row: EmailOutbox, moment: datetime) -> None:
    """Give up on one message where a person can see it, not only in a log line.

    The desk already reads `lead_events`, so a message that never left appears against the booking it
    belonged to. A queue entry with no lead has nowhere human to land; that is logged and left failed.
    """
    row.failed_at = moment
    if row.lead_id is None:
        log.error("email outbox gave up on %s to %s with no lead to report against: %s",
                  row.kind, row.to_address, row.last_error)
        return
    session.add(LeadEvent(
        lead_id=row.lead_id, event_type="email_not_delivered", actor="email_outbox",
        notes=f"{row.kind} to {row.to_address} failed after {row.attempts} attempts",
        payload={"outbox_id": str(row.id), "kind": row.kind, "to": row.to_address,
                 "shop_id": str(row.shop_id) if row.shop_id else None,
                 "attempts": row.attempts, "last_error": row.last_error},
    ))


def process_one(session: Session, outbox_id, now: Optional[datetime] = None) -> Optional[dict]:
    """Claim one due row, send it while holding the lock, and record what happened.

    Sending inside the row lock is the phase-1 choice, taken on purpose: it makes "two workers cannot
    both send this" true by construction rather than by timing. The cost is a held lock across one
    bounded network timeout. See the plan's decision list before changing it.

    Returns None when another worker already has the row, or it is no longer due.
    """
    moment = now or _now()
    row = session.scalars(
        select(EmailOutbox)
        .where(EmailOutbox.id == outbox_id,
               EmailOutbox.completed_at.is_(None), EmailOutbox.failed_at.is_(None),
               EmailOutbox.next_attempt_at <= moment)
        .with_for_update(skip_locked=True)
    ).first()
    if row is None:
        return None

    row.attempts += 1
    message = session.get(EmailMessage, row.email_message_id) if row.email_message_id else None

    # Re-checked at send time, not only at queue time: someone may have asked us to stop in between.
    # Phase 1 kinds are transactional, so this only guards the phases that follow.
    if row.kind in email_rules.KINDS and email_rules.KINDS[row.kind].get("outreach") \
            and outreach_rules.is_suppressed(session, row.to_address):
        if message is not None:
            message.status = "suppressed"
            message.error = "address asked us to stop"
        row.completed_at = moment
        row.last_error = "suppressed"
        session.flush()
        return {"outbox_id": str(row.id), "kind": row.kind, "status": "suppressed", "ok": False}

    headers = (row.payload or {}).get("headers") or None
    result = notifications._send(row.to_address, row.subject, row.body, headers=headers)
    outcome = (email_rules._apply_transport_result(session, message, result, now=moment)
               if message is not None else
               {"status": "sent" if result.get("ok") else "failed",
                "error": result.get("error"), "transport": result.get("transport")})
    # `held` is not a failure: there is no mailbox configured, and the words are kept for the day there
    # is. Retrying it would be pointless, so it completes the queue entry exactly as `sent` does.
    if outcome["status"] in ("sent", "held"):
        row.completed_at = moment
        row.last_error = outcome.get("error")
        session.flush()
        return {"outbox_id": str(row.id), "kind": row.kind, "status": outcome["status"], "ok": True}

    row.last_error = (outcome.get("error") or "delivery failed")[:200]
    if row.attempts >= MAX_ATTEMPTS:
        _terminal(session, row, moment)
    else:
        row.next_attempt_at = moment + timedelta(minutes=BACKOFF_MINUTES[row.attempts - 1])
    session.flush()
    return {"outbox_id": str(row.id), "kind": row.kind, "status": outcome["status"], "ok": False,
            "terminal": row.failed_at is not None, "attempts": row.attempts,
            # A terminal row has no future attempt, so a leftover scheduled time must not be reported as
            # one. Callers that read this as evidence of a pending retry would be wrong after exhaustion.
            "next_attempt_at": (row.next_attempt_at.isoformat()
                                if row.failed_at is None and row.next_attempt_at else None)}


def drain(session: Session, limit: int = 10, now: Optional[datetime] = None) -> list[dict]:
    """Work every due row, committing each on its own so one bad message cannot hold up the rest.

    Safe to call from a request after the booking has committed (the fast path) and from a scheduled
    run (the guarantee). A row that raises leaves its own transaction only.
    """
    moment = now or _now()
    outcomes: list[dict] = []
    for outbox_id in due_ids(session, now=moment, limit=limit):
        try:
            outcome = process_one(session, outbox_id, now=moment)
            session.commit()
        except Exception:  # noqa: BLE001 - one message must not stop the queue
            log.exception("email outbox could not process %s", outbox_id)
            session.rollback()
            continue
        if outcome is not None:
            outcomes.append(outcome)
    return outcomes
