"""24-hour post-visit driver check-in & Phase-2 Whisper Call Bridge preview.

Why this exists
---------------
Once a visit is booked and released (`leads.released_at`), the driver walks into the shop and pays
at the counter. Relying purely on the shop to report completed installs leaves a blind spot: an
honest mistake (counter forgot to close the ticket) or quiet circumvention (marking a real install
as a no-show) looks identical from the desk.

A single friendly 1-tap check-in email 24 hours after the appointment/release closes the loop from
the driver's side:
1. If the driver confirms "Installed at the quoted all-in price" while the lead is still `booked`
   or marked `lost`, we log a `driver_reported_install_discrepancy` event and alert the operator.
2. If the driver reports "Price changed at the counter", we alert the operator immediately so the
   all-in promise stays protected.
3. Scanner-safe: GET renders a read-only confirmation page with 1-tap POST buttons; only POST
   records the driver's answer, idempotently.
"""
from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from xml.sax.saxutils import escape as xml_escape

from sqlalchemy import select
from sqlalchemy.orm import Session

import emails as email_rules
import notifications
import site_domain
from models import City, Lead, LeadEvent, Quote, Shop

logger = logging.getLogger("tires4today.checkin")

# How far back a visit can be and still be worth a follow-up. Anything older is excluded so a
# campaign run can never sweep up months of history in one go.
CHECKIN_MAX_AGE_DAYS = 14

CHECKIN_CHOICES = (
    "installed_as_quoted",
    "price_changed",
    "did_not_go",
    "rescheduled",
)

CHECKIN_LABELS = {
    "installed_as_quoted": "Yes — installed at the quoted all-in price",
    "price_changed": "Installed, but the price changed at the counter",
    "did_not_go": "I didn't end up going",
    "rescheduled": "Rescheduled for another day",
}


class CheckinError(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _aware(moment: Optional[datetime]) -> Optional[datetime]:
    if moment is None:
        return None
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=timezone.utc)


def checkin_link(token: str) -> str:
    base = (notifications.public_app_url() or site_domain.DEFAULT_URL).rstrip("/")
    return f"{base}/api/public/checkin/{token}"


def _latest_quote(session: Session, lead_id) -> Optional[Quote]:
    return session.scalar(
        select(Quote)
        .where(Quote.lead_id == lead_id)
        .order_by(Quote.accepted_at.desc().nullslast(), Quote.created_at.desc())
        .limit(1)
    )


def _reference_time(lead: Lead, quote: Optional[Quote]) -> Optional[datetime]:
    appt = _aware(quote.appointment_at) if quote and quote.appointment_at else None
    rel = _aware(lead.released_at)
    if appt and rel:
        return max(appt, rel)
    return appt or rel


def by_token(session: Session, token: str) -> Lead:
    raw = (token or "").strip()
    if len(raw) < 12:
        raise CheckinError("That check-in link is not valid.", 404)
    lead = session.scalar(select(Lead).where(Lead.checkin_token == raw))
    if lead is None:
        raise CheckinError("That check-in link is not valid.", 404)
    return lead


def checkin_email_text(lead: Lead, quote: Optional[Quote], shop_name: str, token: str) -> str:
    greeting = f"Hi {lead.first_name}," if lead.first_name else "Hi there,"
    price = f"${quote.price_all_in_cents / 100:,.2f} all-in" if quote and quote.price_all_in_cents else "the quoted price"
    set_desc = (
        f"{quote.tire_count} x {quote.brand} {quote.tire_size}"
        if quote else (lead.tire_size or "your tires")
    )
    ref = f" (Arrival code {lead.arrival_reference})" if lead.arrival_reference else ""
    link = checkin_link(token)
    return "\n".join([
        greeting,
        "",
        f"Quick 5-second check-in on your tire visit at {shop_name}{ref}:",
        f"- {set_desc} at {price}",
        "",
        "Did the install go smoothly at the all-in price we quoted? Tap one button to let us know:",
        link,
        "",
        "Your quick answer keeps our local shop partners honest and helps other drivers get real all-in pricing.",
        "",
        "— Sam, Tires4Today",
    ])


def send_due_checkins(
    session: Session,
    hours_after: int = 24,
    confirm: bool = False,
    now: Optional[datetime] = None,
) -> dict:
    """Preview (`confirm=False`) or send (`confirm=True`) 24-hour post-visit driver check-in emails."""
    moment = now or datetime.now(timezone.utc)
    hours = max(1, min(int(hours_after), 24 * 14))
    cutoff = moment - timedelta(hours=hours)
    # A visit older than this is history, not a follow-up: without a floor, the first confirmed run
    # would mail every old released lead at once with "how was your install" months later.
    stale_before = moment - timedelta(days=CHECKIN_MAX_AGE_DAYS)

    leads = list(
        session.scalars(
            select(Lead)
            .where(
                Lead.released_at.is_not(None),
                Lead.checkin_sent_at.is_(None),
                Lead.email.is_not(None),
                Lead.is_demo.is_(False),
                Lead.status.in_(("booked", "completed", "lost")),
            )
            .order_by(Lead.released_at.asc())
            .limit(100)
        ).all()
    )

    due: list[tuple[Lead, Optional[Quote], Optional[Shop], Optional[City], int]] = []
    for lead in leads:
        if not (lead.email or "").strip():
            continue
        quote = _latest_quote(session, lead.id)
        ref_dt = _reference_time(lead, quote)
        if ref_dt is None or ref_dt > cutoff or ref_dt < stale_before:
            continue
        shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
        city = session.get(City, lead.requested_city_id)
        age_hours = int((moment - ref_dt).total_seconds() // 3600)
        due.append((lead, quote, shop, city, age_hours))

    candidates = [
        {
            "lead_id": str(lead.id),
            "reference": str(lead.id)[:8].upper(),
            "arrival_reference": lead.arrival_reference,
            "status": lead.status,
            "city": city.name if city else None,
            "shop_name": shop.name if shop else None,
            "hours_since_visit": age_hours,
        }
        for lead, _q, shop, city, age_hours in due
    ]

    if not confirm:
        return {
            "confirm": False,
            "hours_after": hours,
            "due": len(candidates),
            "sent": 0,
            "failed": 0,
            "candidates": candidates,
        }

    sent = failed = 0
    for lead, quote, shop, _city, _age in due:
        if not lead.checkin_token:
            lead.checkin_token = secrets.token_urlsafe(24)
        shop_name = shop.name if shop else "the partner shop"
        subject = f"Quick check-in: how was your tire install at {shop_name}?"
        body = checkin_email_text(lead, quote, shop_name, lead.checkin_token)
        outcome = email_rules.send(
            session,
            "driver_checkin",
            to=lead.email or "",
            shop=shop,
            lead_id=lead.id,
            subject=subject,
            body=body,
        )
        if outcome.get("ok"):
            lead.checkin_sent_at = moment
            session.add(
                LeadEvent(
                    lead_id=lead.id,
                    event_type="driver_checkin_sent",
                    actor="operator",
                    payload={"transport": outcome.get("transport")},
                )
            )
            sent += 1
        else:
            failed += 1
    session.flush()
    return {
        "confirm": True,
        "hours_after": hours,
        "due": len(candidates),
        "sent": sent,
        "failed": failed,
        "candidates": candidates,
    }


def record_checkin(
    session: Session,
    token: str,
    response: str,
    note: Optional[str] = None,
    now: Optional[datetime] = None,
) -> dict:
    """Record a driver's post-visit response and flag any unreported install or price-change discrepancy."""
    lead = by_token(session, token)
    choice = str(response or "").strip().lower()
    if choice not in CHECKIN_CHOICES:
        raise CheckinError(
            "Response must be one of: " + ", ".join(CHECKIN_CHOICES) + ".",
            422,
        )
    clean_note = ("" if note is None else str(note)).strip()[:400] or None
    moment = now or datetime.now(timezone.utc)

    if lead.checkin_responded_at is not None and lead.checkin_response == choice:
        return {
            "recorded": True,
            "already_recorded": True,
            "response": lead.checkin_response,
            "label": CHECKIN_LABELS[lead.checkin_response],
            "discrepancy_flagged": False,
        }

    lead.checkin_response = choice
    lead.checkin_responded_at = moment
    if clean_note is not None:
        lead.checkin_note = clean_note

    session.add(
        LeadEvent(
            lead_id=lead.id,
            event_type="driver_checkin_recorded",
            actor="driver",
            notes=clean_note,
            payload={"response": choice},
        )
    )

    shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
    shop_name = shop.name if shop else "Unknown shop"
    discrepancy_flagged = False
    unreported_install = choice in ("installed_as_quoted", "price_changed") and lead.status in ("booked", "lost")
    if unreported_install:
        discrepancy_flagged = True
        msg = (
            f"Driver reported '{CHECKIN_LABELS[choice]}' for arrival code "
            f"{lead.arrival_reference or str(lead.id)[:8].upper()} at {shop_name}, "
            f"but lead status is still '{lead.status}'."
        )
        session.add(
            LeadEvent(
                lead_id=lead.id,
                event_type="driver_reported_install_discrepancy",
                actor="driver",
                notes=msg,
                payload={
                    "response": choice,
                    "lead_status": lead.status,
                    "shop_id": str(lead.assigned_shop_id) if lead.assigned_shop_id else None,
                    "arrival_reference": lead.arrival_reference,
                },
            )
        )
        alert_subject = f"Install discrepancy flagged — {shop_name} ({lead.arrival_reference or str(lead.id)[:8].upper()})"
        alert_body = "\n".join([
            msg,
            *(["Driver note: " + clean_note] if clean_note else []),
            "",
            f"Review & reconcile on dashboard: {notifications.dashboard_link(lead.id)}",
        ])
        recipients = email_rules.admin_recipients(session)
        if recipients:
            results = [
                email_rules.send(session, "admin_checkin_alert", to=addr, shop=shop, lead_id=lead.id,
                                 subject=alert_subject, body=alert_body)
                for addr in recipients
            ]
            outcome = {"ok": any(r["ok"] for r in results), "error": results[0].get("error")}
        else:
            outcome = email_rules.send(session, "admin_checkin_alert", shop=shop, lead_id=lead.id,
                                       subject=alert_subject, body=alert_body)
        if not outcome.get("ok"):
            # The event above is the durable record, but a silent failure here would leave a
            # price-integrity flag nobody at the desk ever saw.
            logger.warning("install discrepancy alert not delivered for lead %s: %s",
                           lead.id, outcome.get("error"))
    elif choice == "price_changed":
        discrepancy_flagged = True
        msg = (
            f"Driver reported a counter price change for arrival code "
            f"{lead.arrival_reference or str(lead.id)[:8].upper()} at {shop_name}."
        )
        session.add(
            LeadEvent(
                lead_id=lead.id,
                event_type="driver_reported_price_discrepancy",
                actor="driver",
                notes=msg,
                payload={
                    "response": choice,
                    "lead_status": lead.status,
                    "shop_id": str(lead.assigned_shop_id) if lead.assigned_shop_id else None,
                    "arrival_reference": lead.arrival_reference,
                },
            )
        )
        alert_subject = f"Counter price-change reported — {shop_name} ({lead.arrival_reference or str(lead.id)[:8].upper()})"
        alert_body = "\n".join([
            f"A driver reported that the counter price changed at {shop_name}.",
            *(["Driver note: " + clean_note] if clean_note else []),
            "",
            f"Lead dashboard: {notifications.dashboard_link(lead.id)}",
        ])
        recipients = email_rules.admin_recipients(session)
        if recipients:
            results = [
                email_rules.send(session, "admin_checkin_alert", to=addr, shop=shop, lead_id=lead.id,
                                 subject=alert_subject, body=alert_body)
                for addr in recipients
            ]
            outcome = {"ok": any(r["ok"] for r in results), "error": results[0].get("error")}
        else:
            outcome = email_rules.send(session, "admin_checkin_alert", shop=shop, lead_id=lead.id,
                                       subject=alert_subject, body=alert_body)
        if not outcome.get("ok"):
            logger.warning("price-change discrepancy alert not delivered for lead %s: %s",
                           lead.id, outcome.get("error"))

    session.flush()
    return {
        "recorded": True,
        "already_recorded": False,
        "response": choice,
        "label": CHECKIN_LABELS[choice],
        "discrepancy_flagged": discrepancy_flagged,
    }


def whisper_twiml_preview(lead: Lead, quote: Optional[Quote], shop_phone: str) -> str:
    """Phase-2 Twilio Programmable Voice whisper-bridge TwiML preview (pure helper, no live call).

    When the optional "Call via Tires4Today" button is enabled in Phase 2, Twilio dials our bridge
    number, whispers the arrival code & quoted all-in price to the shop counter BEFORE merging the
    driver onto the line, and logs the call against the lead so the shop knows unmistakably that
    the customer came through Tires4Today.
    """
    ref = lead.arrival_reference or str(lead.id)[:8].upper()
    price = f"${quote.price_all_in_cents / 100:,.0f} all-in" if quote and quote.price_all_in_cents else "quoted price"
    size = quote.tire_size if quote and quote.tire_size else (lead.tire_size or "tire inquiry")
    whisper = (
        f"Tires 4 Today verified referral call. Arrival code {ref}, "
        f"regarding {size} at {price}. Connecting the driver now."
    )
    dial_number = "".join(c for c in (shop_phone or "") if c.isdigit() or c == "+")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<Response>\n"
        f'  <Say voice="alice">{xml_escape(whisper)}</Say>\n'
        f"  <Dial>{xml_escape(dial_number)}</Dial>\n"
        "</Response>\n"
    )
