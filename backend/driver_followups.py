"""Durable unavailable-notice outbox and independent manual-contact tasks.

Jobs are committed with the shop answer, then sent by the existing worker. The worker
uses row locks and backoff; a provider-accept/worker-commit crash can duplicate a send.
A provider accepting a message is not proof it reached the driver's inbox.
"""
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from db import SessionLocal
from models import DriverFollowup, Lead, LeadEvent

logger = logging.getLogger("tires4today.driver_followups")


def _now():
    return datetime.now(timezone.utc)


def resolve_manual(session, followup_id, actor, note):
    task = session.scalar(select(DriverFollowup).where(DriverFollowup.id == followup_id).with_for_update())
    if task is None:
        raise ValueError("That follow-up was not found.")
    if task.resolved_at is not None:
        raise ValueError("That follow-up is already resolved.")
    note = str(note or "").strip()[:500]
    if not note:
        raise ValueError("Record how and when the driver was contacted.")
    task.resolved_at = _now()
    task.resolution = "manual_contact"
    task.resolved_by = actor
    task.resolution_note = note
    session.add(LeadEvent(lead_id=task.lead_id, event_type="driver_followup_resolved", actor=actor,
                          notes=note, payload={"followup_id": str(task.id), "resolution": task.resolution}))
    session.flush()
    return {"resolved": True, "id": str(task.id)}


def process_one(session, followup_id):
    import emails
    import notifications

    now = _now()
    task = session.scalar(select(DriverFollowup).where(
        DriverFollowup.id == followup_id, DriverFollowup.resolved_at.is_(None),
        DriverFollowup.next_attempt_at <= now).with_for_update(skip_locked=True))
    if task is None:
        return False
    lead = session.get(Lead, task.lead_id, with_for_update=True)
    if lead is None:
        session.rollback()
        return False
    task.attempts += 1
    result = None
    # A delayed message must not contradict a new assignment or later answer.
    if (lead.assigned_shop_id != task.shop_id or lead.shop_alert_sent_at != task.asked_at
            or (lead.shop_confirmation or {}).get("outcome") != "unavailable"):
        task.last_error = "Request changed; contact driver manually."
    elif (lead.preferred_contact_method or "email") != "email" or not lead.email:
        task.last_error = "Driver prefers phone/text or has no email; contact manually."
    elif notifications.transport_name() not in notifications.REAL_TRANSPORTS:
        task.last_error = "Real email transport is not configured; contact manually."
    else:
        reference = str(lead.id)[:8].upper()
        subject = f"Update on your tire request {reference}"
        body = ("The tires you asked about are no longer available. "
                + ("Please do not travel for the previously offered tires until you hear from us. "
                   if task.was_booked else "")
                + "We will review other options and follow up. No alternative price or appointment is confirmed. "
                  "Reply to this message if you have questions.")
        try:
            with session.begin_nested():
                result = emails.send(session, "driver_unavailable", to=lead.email, lead_id=lead.id,
                                     subject=subject, body=body, dedupe_key=f"gone-followup-{task.id}")
        except Exception:
            logger.exception("Unavailable update failed for followup %s", task.id)
            task.last_error = "Email attempt failed; see server logs."
        if result and result.get("ok") and result.get("transport") in notifications.REAL_TRANSPORTS:
            task.resolved_at = now
            task.resolution = "provider_accepted"
            task.resolved_by = "worker"
            task.last_error = None
            session.add(LeadEvent(lead_id=lead.id, event_type="driver_unavailable_notice", actor="system",
                                 payload={"followup_id": str(task.id), "sent": True,
                                          "transport": result.get("transport"), "shop_id": str(task.shop_id),
                                          "asked_at": lead.shop_alert_sent_at.isoformat() if lead.shop_alert_sent_at else "unknown"}))
        elif result:
            task.last_error = "Provider did not accept the update; follow up manually."
    if task.resolved_at is None:
        task.next_attempt_at = now + min(timedelta(hours=6), timedelta(minutes=10) * (2 ** min(task.attempts - 1, 6)))
    session.commit()
    return True


def run_due(limit=100):
    with SessionLocal() as session:
        ids = session.scalars(select(DriverFollowup.id).where(
            DriverFollowup.resolved_at.is_(None), DriverFollowup.next_attempt_at <= _now()
        ).order_by(DriverFollowup.next_attempt_at).limit(limit)).all()
    for followup_id in ids:
        try:
            with SessionLocal() as session:
                process_one(session, followup_id)
        except Exception:
            logger.exception("Could not process unavailable update %s", followup_id)
    return len(ids)
