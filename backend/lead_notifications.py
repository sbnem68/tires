"""Durable lead notification worker. Delivery is at-least-once, not exactly-once.

Postgres row locks prevent overlapping workers from sending the same job at once.
The unavoidable provider-accept/DB-commit crash window can still duplicate mail;
provider-supported idempotency is needed to remove that window.
"""
import logging
import os
import threading
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

import leads
import email_outbox
import notifications
import settings
from db import SessionLocal
from models import Lead, LeadNotificationJob

logger = logging.getLogger("tires4today.lead_notifications")
_stop = threading.Event()
_thread = None
RETRY_DELAY = timedelta(minutes=10)


def process_one(session, lead_id):
    now = datetime.now(timezone.utc)
    job = session.scalar(select(LeadNotificationJob).where(
        LeadNotificationJob.lead_id == lead_id,
        LeadNotificationJob.completed_at.is_(None),
        LeadNotificationJob.next_attempt_at <= now,
    ).with_for_update(skip_locked=True))
    if job is None:
        return False
    lead = session.get(Lead, lead_id)
    if lead is None:
        session.rollback()
        return False
    try:
        # A delivery/DB exception must not poison the outer transaction holding the job lock.
        if settings.is_production() and notifications.transport_name() not in notifications.REAL_TRANSPORTS:
            # Console output is not delivery. Do not create deduped 'sent' rows that
            # would suppress a real send after the transport is repaired.
            success = False
            error = "Real email transport is not configured."
        else:
            with session.begin_nested():
                result = leads.notify(session, lead, lead.requested_city.name, commit=False)
            driver_ok = result["driver_confirmation"] is None or result["driver_confirmation"]["ok"]
            admin_ok = all(item["ok"] for item in result["operator_alert"]["results"])
            success = driver_ok and admin_ok
            error = "One or more messages were not delivered; see email log."
    except Exception:
        logger.exception("Lead notification attempt failed for %s", lead_id)
        success = False
        error = "Notification processing failed; see server logs."
    job.attempts += 1
    if success:
        job.completed_at = now
        job.last_error = None
    else:
        # Retry promptly at first, then avoid flooding the log while mail is unconfigured.
        delay = min(timedelta(hours=6), RETRY_DELAY * (2 ** min(job.attempts - 1, 6)))
        job.next_attempt_at = now + delay
        job.last_error = error
    session.commit()
    return True


def run_due(limit=100):
    """Try a bounded batch; each job is locked and committed independently."""
    now = datetime.now(timezone.utc)
    with SessionLocal() as session:
        ids = session.scalars(select(LeadNotificationJob.lead_id).where(
            LeadNotificationJob.completed_at.is_(None), LeadNotificationJob.next_attempt_at <= now
        ).order_by(LeadNotificationJob.next_attempt_at).limit(limit)).all()
    for lead_id in ids:
        try:
            with SessionLocal() as session:
                process_one(session, lead_id)
        except Exception:
            logger.exception("Could not process lead notification job %s; will retry", lead_id)
    return len(ids)


# When the queue was last drained, for the health check. None until this process has done it once.
last_drain_at = None


def drain_outbox():
    """Retry queued mail. This is the clock: an outside scheduler has proved hours late.

    Only with a real transport. A process set to console or none would mark a queued message `held` and
    complete it, and several services can share one database.
    """
    global last_drain_at
    if notifications.transport_name() not in notifications.REAL_TRANSPORTS:
        return 0
    with SessionLocal() as session:
        outcomes = email_outbox.drain(session, limit=20)
    last_drain_at = datetime.now(timezone.utc)
    return len(outcomes)


def _followups():
    import driver_followups

    driver_followups.run_due()


def _run():
    while not _stop.is_set():
        # Each job stands alone: one failing must not stop the others until the next minute.
        for job in (run_due, _followups, drain_outbox):
            try:
                job()
            except Exception:
                logger.exception("Background job %s failed; will retry", job.__name__)
        _stop.wait(60)


def start():
    global _thread
    if os.environ.get("LEAD_NOTIFICATION_WORKER", "on").lower() not in ("on", "true", "1"):
        return
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_run, name="lead-notifications", daemon=True)
    _thread.start()


def stop():
    _stop.set()
