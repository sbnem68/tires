"""Checkpoint 7 notifications: the driver confirmation and the operator alert.

Email first, as approved. SMS stays pluggable for later and is not implemented here.

Transport is chosen by environment so nothing is ever sent by accident:

- ``NOTIFY_TRANSPORT=smtp``    real email through SMTP_HOST/PORT/USER/PASSWORD/EMAIL_FROM.
- ``NOTIFY_TRANSPORT=console`` log the message and keep it in ``OUTBOX`` (development, staging).
- ``NOTIFY_TRANSPORT=none``    record that it was skipped.

With no explicit setting, a configured SMTP host means smtp, staging or development means console,
and anything else (production, fail closed) means none. A delivery failure never loses the lead: the
caller records the outcome on the lead and keeps going.
"""
from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage
from typing import Optional

import settings

logger = logging.getLogger("tires4today.notifications")

# Messages produced by the console transport. Tests read this; production never fills it.
OUTBOX: list[dict] = []

CONSENT_TEXT = "I agree to be contacted about my tire request."


def transport_name() -> str:
    explicit = os.environ.get("NOTIFY_TRANSPORT", "").strip().lower()
    if explicit in ("smtp", "console", "none"):
        return explicit
    if os.environ.get("SMTP_HOST", "").strip():
        return "smtp"
    return "console" if not settings.is_production() else "none"


def operator_email() -> str:
    return os.environ.get("OPERATOR_ALERT_EMAIL", "").strip() or os.environ.get("ADMIN_EMAIL", "").strip()


def email_from() -> str:
    return os.environ.get("EMAIL_FROM", "").strip() or "Tires4Today <no-reply@tires4today.ca>"


def public_app_url() -> str:
    return os.environ.get("PUBLIC_APP_URL", "").strip().rstrip("/")


def dashboard_link(lead_id) -> str:
    base = public_app_url()
    path = f"/admin/leads?lead={lead_id}"
    return f"{base}{path}" if base else path


def vehicle_summary(lead) -> str:
    """"2018 Honda Civic" from whatever the driver gave us, never a guess. Empty when unknown."""
    parts = [str(lead.vehicle_year) if lead.vehicle_year else "", lead.vehicle_make or "",
             lead.vehicle_model or "", lead.vehicle_trim or ""]
    return " ".join(p for p in parts if p).strip()


def driver_confirmation_text(lead, city_name: str) -> str:
    """Approved copy, exactly as specified for Checkpoint 7.

    Only the parts the driver actually gave are named, so a driver who skipped the optional vehicle
    step never reads "Vehicle not provided" back at themselves.
    """
    named = [part for part in (vehicle_summary(lead), lead.tire_size) if part]
    detail = ", ".join(named + [city_name])
    return (
        f"Thanks, {lead.first_name}. Your Tire Match request has been received.\n\n"
        f"We're checking available options for: {detail}.\n\n"
        f"We'll text you shortly with the all-in installed options we can confirm."
        f"\n\nIf the one you picked has just gone, we'll send the closest alternatives."
    )


def operator_alert_text(lead, city_name: str, need_label: str) -> str:
    """Every field the roadmap requires on the operator alert."""
    snapshot = lead.selected_offer_snapshot or {}
    import offers as offer_rules

    price = ""
    if snapshot.get("price_all_in_cents"):
        price = f"${snapshot['price_all_in_cents'] / 100:,.2f} all-in"
    selected = "— no specific offer selected" if not snapshot else (
        f"{snapshot.get('package_label', '')} — {snapshot.get('brand', '')} "
        f"{snapshot.get('tire_size', '')}, {price} at {snapshot.get('shop_name', '')}"
    )
    attribution_source = " / ".join(
        p for p in [lead.utm_source or lead.attr_source or "direct", lead.utm_medium or "",
                    lead.utm_campaign or lead.attr_campaign or ""] if p
    )
    lines = [
        "New Tire Match request",
        "",
        f"Lead: {lead.first_name} — {lead.phone}"
        + (f" ({lead.email})" if lead.email else "")
        + f" — prefers { 'a call' if lead.preferred_contact_method == 'call' else 'a text'}",
        f"City: {city_name}",
        f"Vehicle: {vehicle_summary(lead) or 'not provided'}",
        f"Tire size: {lead.tire_size or 'not provided'}",
        f"Need: {need_label}",
        f"Budget: {lead.budget or 'not stated'}",
        f"Urgency: {lead.urgency or 'not stated'}",
        f"Priority: {lead.priority or 'not stated'}",
        f"Source: {attribution_source}",
        f"Selected offer: {selected}",
    ]
    if lead.notes:
        lines.append(f"Notes: {lead.notes}")
    lines += ["", f"Dashboard: {dashboard_link(lead.id)}"]
    return "\n".join(lines)


def _send(to_address: str, subject: str, body: str) -> dict:
    transport = transport_name()
    result = {"to": to_address, "subject": subject, "transport": transport, "ok": False, "error": None}

    if not to_address:
        result["error"] = "no recipient configured"
        return result

    if transport == "none":
        result["error"] = "notifications disabled (NOTIFY_TRANSPORT=none)"
        return result

    if transport == "console":
        OUTBOX.append({"to": to_address, "subject": subject, "body": body})
        logger.info("notification (console) to=%s subject=%s", to_address, subject)
        result["ok"] = True
        return result

    message = EmailMessage()
    message["From"] = email_from()
    message["To"] = to_address
    message["Subject"] = subject
    message.set_content(body)
    try:
        host = os.environ.get("SMTP_HOST", "")
        port = int(os.environ.get("SMTP_PORT", "587"))
        use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() != "false"
        with smtplib.SMTP(host, port, timeout=15) as smtp:
            if use_tls:
                smtp.starttls()
            user = os.environ.get("SMTP_USER", "")
            if user:
                smtp.login(user, os.environ.get("SMTP_PASSWORD", ""))
            smtp.send_message(message)
        result["ok"] = True
    except Exception as exc:  # delivery problems never break lead capture
        logger.error("notification failed transport=smtp error=%s", type(exc).__name__)
        result["error"] = type(exc).__name__
    return result


def send_driver_confirmation(lead, city_name: str) -> Optional[dict]:
    """The driver gets an email only when they gave one. Text confirmation is a later checkpoint."""
    if not lead.email:
        return None
    body = driver_confirmation_text(lead, city_name)
    return _send(lead.email, "Your Tires4Today request has been received", body)


def send_operator_alert(lead, city_name: str, need_label: str) -> dict:
    body = operator_alert_text(lead, city_name, need_label)
    subject = f"New Tire Match request — {lead.first_name}, {city_name}"
    return _send(operator_email(), subject, body)


def reset_outbox() -> None:
    """Test helper."""
    OUTBOX.clear()
