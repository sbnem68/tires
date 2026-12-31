"""Delete a driver's personal data on request, keeping the records money depends on.

The Privacy page offers deletion, so there has to be a way to do it that is not a hand-written
migration. A lead is kept as an anonymous row (the funnel, the quote, the install and the referral fee
still add up); everything that says who the driver is goes. Copies already delivered to a shop's or the
desk's inbox, and the mail provider's own logs, are outside this product and are reported as such.
"""
from __future__ import annotations

import logging
import re
import secrets
from datetime import datetime, timezone

from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

import notifications
from models import (AdminUser, DriverFollowup, DriverVehicle, EmailMessage, EmailOutbox,
                    EmailSubscription, Install, InterestRegistration, Lead, LeadEvent,
                    LeadNotificationJob, Quote)

log = logging.getLogger("tires4today.privacy")

ERASED_DOMAIN = "erased.invalid"
ERASED = "[erased]"
# An open request is closed by the deletion. A booked one is not: a shop is expecting a car, and a
# person has to settle that first.
OPEN_STATUSES = ("new", "needs_operator_review", "matched", "quoted")
NOT_COVERED = ["Emails already delivered to shops or the desk", "The email provider's own logs",
               "Database backups until they expire"]
_DROP_KEYS = {"note", "notes", "message", "to", "email", "phone", "name", "first_name", "body", "subject"}


class ErasureError(Exception):
    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.status = status


def _identifiers(session: Session, email: str, phone: str) -> tuple[str, str]:
    email = str(email or "").strip().lower()
    digits = re.sub(r"\D", "", str(phone or ""))
    if email and ("@" not in email or len(email) < 5 or email.endswith(f"@{ERASED_DOMAIN}")):
        raise ErasureError("Enter the driver's full email address.")
    if digits and len(digits) < 10:
        raise ErasureError("Enter the full phone number, including the area code.")
    if not email and not digits:
        raise ErasureError("Enter the driver's email address or phone number.")
    if email:
        # A desk address appears in ordinary mail everywhere; erasing "it" would gut the message log.
        staff = {str(a or "").strip().lower() for a in
                 session.scalars(select(AdminUser.email).where(AdminUser.revoked_at.is_(None)))}
        staff |= {notifications.operator_email().lower(), notifications.email_reply_to().lower()}
        if email in staff:
            raise ErasureError("That is a desk address, not a driver's.", 409)
    return email, digits[-10:]


def _matches(model, email: str, digits: str):
    tests = []
    if email:
        tests.append(func.lower(model.email) == email)
    if digits:
        tests.append(func.right(func.regexp_replace(model.phone, r"\D", "", "g"), 10) == digits)
    return or_(*tests)


def _find(session: Session, email: str, digits: str, lock: bool = False):
    query = select(Lead).where(_matches(Lead, email, digits)).order_by(Lead.created_at)
    if lock:
        query = query.with_for_update()
    leads = list(session.scalars(query))
    interests = list(session.scalars(select(InterestRegistration).where(
        _matches(InterestRegistration, email, digits))))
    subscriptions = list(session.scalars(select(EmailSubscription).where(
        func.lower(EmailSubscription.email) == email))) if email else []
    return leads, interests, subscriptions


def preview(session: Session, email: str = "", phone: str = "") -> dict:
    """What a deletion would touch. Changes nothing."""
    email, digits = _identifiers(session, email, phone)
    leads, interests, subscriptions = _find(session, email, digits)
    return {
        "requests": [{"reference": str(lead.id)[:8].upper(), "status": lead.status,
                      "created_at": lead.created_at.isoformat() if lead.created_at else None}
                     for lead in leads],
        "waitlist_entries": len(interests),
        "email_subscriptions": len(subscriptions),
        "blocked_by_booking": [str(lead.id)[:8].upper() for lead in leads if lead.status == "booked"],
        "not_covered": NOT_COVERED,
    }


def _scrub(value, needles: list[str]):
    if isinstance(value, dict):
        return {k: _scrub(v, needles) for k, v in value.items() if k not in _DROP_KEYS}
    if isinstance(value, list):
        return [_scrub(v, needles) for v in value]
    if isinstance(value, str) and any(n in value.lower() for n in needles):
        return ERASED
    return value


def erase(session: Session, actor: str, email: str = "", phone: str = "") -> dict:
    """Remove the driver's identity. The caller commits."""
    email, digits = _identifiers(session, email, phone)
    leads, interests, subscriptions = _find(session, email, digits, lock=True)
    booked = [str(lead.id)[:8].upper() for lead in leads if lead.status == "booked"]
    if booked:
        raise ErasureError(f"Request {', '.join(booked)} is still booked. Tell the shop, then record "
                           "the visit or close the request, and delete after that.", 409)
    if not (leads or interests or subscriptions):
        raise ErasureError("Nothing is stored for that address or number.", 404)

    now = datetime.now(timezone.utc)
    ids = [lead.id for lead in leads]
    # Read every contact detail before any is cleared, so copies under the other one are caught too.
    needles = {email} if email else set()
    for lead in leads:
        needles.update(v.strip().lower() for v in (lead.email, lead.phone) if v and v.strip())
    needles = [n for n in needles if not n.endswith(f"@{ERASED_DOMAIN}")]
    addresses = [n for n in needles if "@" in n]

    conditions = [EmailMessage.lead_id.in_(ids)]
    conditions += [(func.lower(EmailMessage.to_address) == a) & (EmailMessage.audience == "driver")
                   for a in addresses]
    wiped = list(session.scalars(select(EmailMessage).where(or_(*conditions))))
    for message in wiped:
        message.to_address, message.subject, message.body, message.error = "", ERASED, ERASED, None
        if message.dedupe_key and any(n in message.dedupe_key.lower() for n in needles):
            message.dedupe_key = f"erased:{message.id}"
    # Mail about somebody else that merely mentions this driver (a digest) keeps everything but that.
    for needle in needles:
        for message in session.scalars(select(EmailMessage).where(
                func.lower(EmailMessage.body).contains(needle, autoescape=True))):
            message.body = re.sub(re.escape(needle), ERASED, message.body, flags=re.I)

    queued = [EmailOutbox.lead_id.in_(ids)]
    queued += [func.lower(EmailOutbox.to_address) == a for a in addresses]
    queued += [func.lower(EmailOutbox.body).contains(n, autoescape=True) for n in needles]
    session.execute(delete(EmailOutbox).where(or_(*queued)))

    for event in session.scalars(select(LeadEvent).where(LeadEvent.lead_id.in_(ids))):
        event.notes = None
        event.payload = _scrub(event.payload or {}, needles)
    for job in session.scalars(select(LeadNotificationJob).where(LeadNotificationJob.lead_id.in_(ids))):
        job.completed_at, job.last_error = job.completed_at or now, None
    for task in session.scalars(select(DriverFollowup).where(DriverFollowup.lead_id.in_(ids))):
        if task.resolved_at is None:
            task.resolved_at, task.resolution, task.resolved_by = now, "erased", actor
        task.resolution_note, task.last_error = None, None
    for quote in session.scalars(select(Quote).where(Quote.lead_id.in_(ids))):
        quote.public_token = secrets.token_urlsafe(24)  # the link in the driver's inbox stops working
    for install in session.scalars(select(Install).where(Install.lead_id.in_(ids))):
        install.notes = None
    session.execute(delete(DriverVehicle).where(DriverVehicle.lead_id.in_(ids)))

    for lead in leads:
        if lead.status in OPEN_STATUSES:
            lead.status, lead.lost_reason = "lost", "driver asked for their data to be deleted"
        elif lead.lost_reason:
            lead.lost_reason = ERASED
        lead.first_name = lead.phone = lead.driver_postal_code = lead.driver_location_text = None
        lead.email = f"erased-{lead.id.hex}@{ERASED_DOMAIN}"  # a lead must keep some contact value
        lead.preferred_contact_method = "email"
        lead.issue_description = lead.notes = lead.checkin_note = None
        lead.referrer_url = lead.landing_url = None
        lead.attribution_raw = {}
        lead.marketing_opt_in, lead.marketing_opt_in_text = False, None
        lead.ask_reply_token = lead.checkin_token = lead.recheck_requested_at = None
        lead.checkin_sent_at = lead.checkin_sent_at or now  # so no check-in is ever sent
        if lead.shop_confirmation:
            lead.shop_confirmation = _scrub(lead.shop_confirmation, needles)
        session.add(LeadEvent(lead_id=lead.id, event_type="personal_data_erased", actor=actor,
                              payload={}))

    for row in [*interests, *subscriptions]:
        session.delete(row)
    session.flush()
    log.info("personal data erased by %s: %d requests, %d waitlist, %d subscriptions", actor,
             len(leads), len(interests), len(subscriptions))
    return {"erased": True, "requests": len(leads), "waitlist_entries": len(interests),
            "email_subscriptions": len(subscriptions), "messages_blanked": len(wiped),
            "not_covered": NOT_COVERED}
