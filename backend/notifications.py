"""Driver and operator notifications: the request confirmation, the operator alert, and the quote.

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
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import quote_plus
import site_domain

import settings

logger = logging.getLogger("tires4today.notifications")

# Transports that actually hand a message to an external mail provider (not console or none).
REAL_TRANSPORTS = ("smtp", "resend", "postmark")
SMTP_TIMEOUT = 6
HTTP_EMAIL_TIMEOUT = 8.0

# Messages produced by the console transport. Tests read this; production never fills it.
OUTBOX: list[dict] = []

CONSENT_TEXT = "I agree to be contacted about my tire request."
MARKETING_CONSENT_TEXT = (
    "Email me seasonal tire deals, changeover reminders, and local shop offers matched to my vehicle "
    "(unsubscribe anytime)."
)


def transport_name() -> str:
    """How a message leaves: the desk's saved choice first, then the environment.

    `email_settings` is imported here rather than at module load because it reads the database and
    `notifications` is imported by almost everything, including tests that never touch a session. An
    unsaved or unreadable row answers `auto`, which lands on exactly the old rule below.
    """
    import email_settings

    explicit = str(email_settings.value("transport") or "").strip().lower()
    if explicit in ("smtp", "resend", "postmark", "console", "none"):
        return explicit
    if os.environ.get("RESEND_API_KEY", "").strip():
        return "resend"
    if os.environ.get("POSTMARK_SERVER_TOKEN", "").strip():
        return "postmark"
    if email_settings.value("smtp_host"):
        return "smtp"
    return "console" if not settings.is_production() else "none"


def _phone_display(value: str) -> str:
    """(613) 555-0142, for the operator's eyes. Import-free so this module never imports leads."""
    digits = "".join(c for c in (value or "") if c.isdigit())
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) != 10:
        return value or ""
    return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"


def operator_email() -> str:
    """The desk's own address: the one saved on /admin/settings, then the environment, then ADMIN_EMAIL.

    Kept as a function rather than a constant because the answer changes when an owner saves the form,
    and every caller wants the current one.
    """
    import email_settings

    return (str(email_settings.value("desk_email") or "").strip()
            or os.environ.get("ADMIN_EMAIL", "").strip())


def email_from() -> str:
    import email_settings

    return str(email_settings.value("email_from") or "").strip() or f"Tires4Today <no-reply@{site_domain.DEFAULT_DOMAIN}>"


def email_reply_to() -> str:
    """Where a shop's or driver's reply actually lands.

    `EMAIL_FROM` defaults to `no-reply@` the default domain while outbound messages invite a reply, so
    without this header anyone who answers writes into a void. Falls back to the configured desk
    email when no separate reply-to address is set.
    """
    import email_settings

    explicit = str(email_settings.value("email_reply_to") or "").strip()
    return explicit or operator_email()


def public_app_url() -> str:
    """The address a link is built from - one stored value, unless that value is proven wrong.

    Every link the product sends reads this: a shop's page, a driver's quote, the dashboard, the receipt.
    The stored value is the answer until `public_address` has measured, recently, that it does not serve
    this app while a specific other address does - the address the product has just served a page on.
    Then that proven address is the answer, so a link is never knowingly built from a host that answers
    nothing, and the reading costs nothing when nothing has been measured.
    """
    import email_settings
    import public_address

    stored = str(email_settings.value("public_app_url") or "").strip().rstrip("/")
    return public_address.effective(stored)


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
    import offers as offer_rules

    named = [part for part in (vehicle_summary(lead), lead.tire_size) if part]
    # The count leads, in the same words the shop is given: the confirmation is the driver's copy of
    # what was asked for, and "a set of four (4 tires)" is the version nobody has to interpret later.
    count = {"buy_2": offer_rules.PACKAGE_PLAIN["pair"],
             "buy_4": offer_rules.PACKAGE_PLAIN["set_of_4"]}.get(lead.need_type)
    detail = ", ".join(([count] if count else []) + named + [city_name])
    greeting = f"Thanks, {lead.first_name}." if lead.first_name else "Thanks for your request."
    channel = {
        "email": "We'll email you shortly with the all-in installed options we can confirm.",
        "call": "We'll call you shortly with the all-in installed options we can confirm.",
    }.get(lead.preferred_contact_method, "We'll text you shortly with the all-in installed options we can confirm.")
    # Said before anyone has confirmed anything, and computed from a single default rather than
    # from the shop's answer, because the honest thing at this moment is a range: a shop needs time
    # to have the tires, and the driver should plan around that instead of hoping for this afternoon.
    import routing as routing_rules
    import settings

    return (
        f"{greeting} Your Tire Match request has been received.\n\n"
        f"We're checking available options for: {detail}.\n\n"
        f"{channel}"
        # The driver has just handed over contact details and been told to wait. This is the sentence
        # that says a person, not a queue, is on the other end, and roughly how long it takes.
        f"\n\n{settings.reply_promise()}"
        f"\n\n{routing_rules.notice_line()}"
        # A promise, and one that is now kept by something: `relay._gone` turns a shop's "gone" answer
        # into a desk row carrying the closest confirmable alternatives, so the sentence describes a
        # step that exists rather than a hope. "We can confirm" is the limitation, said plainly.
        f"\n\nIf the one you picked has just gone, we'll come back with the closest alternatives we "
        f"can confirm."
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
        "Lead: " + (lead.first_name or "no name given")
        + " — " + (_phone_display(lead.phone) if lead.phone else "no phone")
        + (f" — {lead.email}" if lead.email else "")
        + " — prefers " + {"call": "a call", "email": "email", "text": "a text"}.get(
            lead.preferred_contact_method, "email"),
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


def quote_link(quote) -> str:
    """The driver's quote page. The token is the credential, so this URL is never logged or stored."""
    base = public_app_url()
    path = f"/q/{quote.public_token}"
    return f"{base}{path}" if base else path


def _when(moment, tz_name: str) -> str:
    """A date a driver reads: "Friday, December 11 at 9:30 am EST".

    Times are shown in the city's own zone, never UTC and never the server's: a driver reading "9:30 am"
    has to be able to trust it. Locale-independent so it does not depend on the host's locale data.
    """
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)  # stamps are stored as UTC
    try:
        moment = moment.astimezone(ZoneInfo(tz_name or "America/Toronto"))
    except (ZoneInfoNotFoundError, ValueError):
        pass
    hour = moment.hour % 12 or 12
    suffix = "am" if moment.hour < 12 else "pm"
    label = (moment.tzname() or "").strip()
    return f"{moment:%A, %B} {moment.day} at {hour}:{moment.minute:02d} {suffix}" + (
        f" {label}" if label and label not in ("UTC", "GMT") else "")


def driver_quote_text(lead, quote, shop_name: str, city_name: str,
                      tz_name: str = "America/Toronto",
                      inclusions: Optional[list] = None, checked: Optional[dict] = None,
                      identity_hidden: bool = True) -> str:
    """The approved wording for the quote. Only what the shop confirmed, and no promise beyond it.

    Per ROADMAP section 1a the page is the offer and the shop has confirmed it: the price holds for 72
    hours, nothing is paid, and accepting tells us to expect the driver. The copy never says locked,
    reserved or booked, because the shop still fits the tires when the driver arrives.

    Under the double-blind relay, the shop's business name, street address, and phone all wait for
    the booking release message (alongside the Arrival Code). Pre-release emails carry only the
    neighborhood partner label (e.g. 'Verified Partner · Hamilton (L8E)').
    """
    price = f"${quote.price_all_in_cents / 100:,.2f}"
    vehicle = vehicle_summary(lead)
    # `shop_name` is already the blind label ("Verified Partner · Hamilton (L8E)") when identity is
    # hidden, so prefixing it again would read "A verified local partner (Verified Partner · …)".
    confirm_subject = shop_name
    release_line = (
        "The shop's name, street address, and phone are sent with your Arrival Code as soon as we "
        "book your visit. Reply to this message if you'd like a different time."
        if identity_hidden
        else "The shop's address and phone are sent as soon as we book your visit. Reply to this "
             "message if you'd like a different time."
    )
    lines = [
        f"Hi {lead.first_name or 'there'},",
        "",
        f"{confirm_subject} has confirmed this set at this price"
        + (f" for your {vehicle}" if vehicle else "") + ":",
        "",
        f"- {quote.tire_count} tires, {quote.brand}, {quote.tire_size}, {quote.condition}",
        f"- {price} all-in, installed",
    ]
    if quote.appointment_at:
        lines.append(f"- Offered install time: {_when(quote.appointment_at, tz_name)}")
    if inclusions:
        lines.append("")
        lines.append(f"What the {price} all-in price covers:")
        for item in inclusions:
            lines.append(f"- {item['label']}: " + ("yes" if item.get("included") else "not included"))
    checked_at = (checked or {}).get("confirmed_at")
    if checked_at:
        try:
            stamp = _when(datetime.fromisoformat(checked_at), tz_name)
        except ValueError:  # pragma: no cover - only a malformed stamp lands here
            stamp = ""
        if stamp:
            lines.append("")
            lines.append(f"Confirmed by the shop at {stamp}.")
    lines += [
        "",
        "Open your quote to see the set, the price and the area:",
        quote_link(quote),
        "",
        f"The price holds until {_when(quote.expires_at, tz_name)}. Accepting tells us you're coming; it "
        "isn't a payment and it isn't a checkout. You pay the shop when you're there.",
        "",
        release_line,
        "",
        "— Sam, Tires4Today",
    ]
    return "\n".join(lines)


def send_driver_quote(lead, quote, shop_name: str, city_name: str,
                      tz_name: str = "America/Toronto",
                      inclusions: Optional[list] = None, checked: Optional[dict] = None,
                      identity_hidden: bool = True) -> dict:
    """Emails the quote link. A lead with no email gets a clear refusal, not a silent no-op."""
    if not lead.email:
        return {"to": "", "subject": "", "transport": transport_name(), "ok": False,
                "error": "no email address on file"}
    body = driver_quote_text(lead, quote, shop_name, city_name, tz_name,
                             inclusions=inclusions, checked=checked,
                             identity_hidden=identity_hidden)
    subject = (
        f"Your confirmed tire quote — {quote.brand} {quote.tire_size}"
        if identity_hidden
        else f"Your quote from {shop_name} — {quote.brand} {quote.tire_size}"
    )
    return _send(lead.email, subject, body)


def driver_release_text(lead, quote, shop_name: str, city_name: str, address: Optional[str],
                        phone: Optional[str], arrival_reference: str, appointment_at,
                        counter_name: Optional[str] = None,
                        tz_name: str = "America/Toronto") -> str:
    """The one message that says where to go. Sent at booking, never before it.

    Everything the driver needs at the counter is here once: the shop, the street, the phone, who to
    ask for, the time and a short code. Until this message exists the driver has no address, which is
    the point of the release gate.
    """
    price = f"${quote.price_all_in_cents / 100:,.2f}"
    vehicle = vehicle_summary(lead)
    lines = [
        f"Hi {lead.first_name or 'there'},",
        "",
        f"Your visit is booked. Here is where to go:",
        "",
        f"- {shop_name}",
    ]
    if address:
        lines.append(f"- {address}" + (f", {city_name}" if city_name else ""))
    if phone:
        lines.append(f"- Phone: {phone}")
    if counter_name:
        lines.append(f"- Ask for {counter_name}")
    if appointment_at is not None:
        lines.append(f"- {_when(appointment_at, tz_name)}")
    lines += [
        f"- Your arrival reference: {arrival_reference}",
        "",
        f"- {quote.tire_count} tires, {quote.brand}, {quote.tire_size}, {quote.condition}, {price} all in",
    ]
    if vehicle:
        lines.append(f"- For your {vehicle}")
    if address:
        query = ", ".join(part for part in (shop_name, address, city_name) if part)
        lines += ["", f"Map: https://maps.google.com/?q={quote_plus(query)}"]
    lines += [
        "",
        f"At the counter, say you booked through Tires4Today and share your arrival reference. Pay {shop_name} when you're there - nothing has "
        "been charged and nothing is paid online.",
        "",
        "— Sam, Tires4Today",
    ]
    return "\n".join(lines)


def send_driver_release(lead, quote, shop_name: str, city_name: str, address: Optional[str],
                        phone: Optional[str], arrival_reference: str, appointment_at,
                        counter_name: Optional[str] = None,
                        tz_name: str = "America/Toronto") -> dict:
    """Emails the directions. A lead with no email is a refusal the desk can see, not a silent no-op."""
    if not lead.email:
        return {"to": "", "subject": "", "transport": transport_name(), "ok": False,
                "error": "no email address on file"}
    body = driver_release_text(lead, quote, shop_name, city_name, address, phone,
                               arrival_reference, appointment_at, counter_name, tz_name)
    subject = f"Where to go — {shop_name}, {_when(appointment_at, tz_name)}" if appointment_at \
        else f"Where to go — {shop_name}"
    return _send(lead.email, subject, body)


def when_label(moment, tz_name: str = "America/Toronto") -> str:
    """Public name for `_when`, for callers outside this module that show a time to a driver."""
    return _when(moment, tz_name)


def _clock(moment, tz_name: str) -> str:
    """Just the time a driver reads: "9:30 am", in the city's zone."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    try:
        moment = moment.astimezone(ZoneInfo(tz_name or "America/Toronto"))
    except (ZoneInfoNotFoundError, ValueError):
        pass
    hour = moment.hour % 12 or 12
    return f"{hour}:{moment.minute:02d} {'am' if moment.hour < 12 else 'pm'}"


def reminder_subject(appointment_at, sent_at, tz_name: str = "America/Toronto") -> str:
    """The subject names the day whenever the reminder is not sent the day before.

    A Monday appointment is reminded on Saturday, so "tomorrow" would be wrong by two days; the
    weekday is what the driver can check against their own week.
    """
    if appointment_at is None:
        return "Your tire installation is coming up"
    clock = _clock(appointment_at, tz_name)
    local_at = appointment_at if appointment_at.tzinfo else appointment_at.replace(tzinfo=timezone.utc)
    try:
        local_at = local_at.astimezone(ZoneInfo(tz_name or "America/Toronto"))
    except (ZoneInfoNotFoundError, ValueError):
        pass
    day_before = sent_at is not None and (
        (sent_at if sent_at.tzinfo else sent_at.replace(tzinfo=timezone.utc))
        .astimezone(ZoneInfo(tz_name or "America/Toronto")).date()
        == local_at.date() - timedelta(days=1))
    if day_before:
        return f"Your tire installation is tomorrow at {clock}"
    return f"Your tire installation is on {_when(appointment_at, tz_name).split(',')[0]} at {clock}"


def driver_reminder_text(lead, quote, shop_name: str, city_name: str, address: Optional[str],
                         appointment_at, coming_url: str, another_url: str, sent_at=None,
                         tz_name: str = "America/Toronto") -> str:
    """The day-before reminder: where to go, when, the price, and two one-tap answers.

    No phone number appears here, by the build item's rule: a driver who wants to talk replies to the
    email, which reaches the monitored mailbox. Neither link moves the appointment; the second one asks
    for a person, because a new time is agreed with the shop.
    """
    price = f"${quote.price_all_in_cents / 100:,.2f}"
    lines = [f"Hi {lead.first_name or 'there'},", ""]
    if "is tomorrow at" in reminder_subject(appointment_at, sent_at, tz_name):
        lines.append("Your tire installation is tomorrow. Here is what you booked:")
    else:
        lines.append(f"Your tire installation is on "
                     f"{_when(appointment_at, tz_name).split(',')[0]}. Here is what you booked:")
    lines.append("")
    lines.append(f"- {shop_name}")
    if address:
        lines.append(f"- {address}" + (f", {city_name}" if city_name else ""))
    if appointment_at is not None:
        lines.append(f"- {_when(appointment_at, tz_name)}")
    lines.append(
        f"- {quote.tire_count} tires, {quote.brand}, {quote.tire_size}, {quote.condition}, "
        f"{price} all in")
    lines += [
        "",
        "Will you be there? Tap one:",
        f"- I'm coming: {coming_url}",
        f"- I need another time: {another_url}",
        "",
        "If you need another time, we will call you to find one with the shop. Neither link moves your "
        "appointment on its own.",
        "",
        "Replying to this email also reaches us.",
        "",
        "— Sam, Tires4Today",
    ]
    return "\n".join(lines)


def send_driver_reminder(lead, quote, shop_name: str, city_name: str, address: Optional[str],
                         appointment_at, sent_at=None,
                         tz_name: str = "America/Toronto") -> dict:
    """Emails the day-before reminder with its two one-tap answers.

    A lead with no email is a refusal the desk can see, not a silent no-op: the caller records it as a
    skip with its reason rather than counting a send that never happened.
    """
    if not lead.email:
        return {"to": "", "subject": "", "transport": transport_name(), "ok": False,
                "error": "no email address on file"}
    link = quote_link(quote)
    body = driver_reminder_text(lead, quote, shop_name, city_name, address, appointment_at,
                                f"{link}?reply=coming", f"{link}?reply=another_time",
                                sent_at=sent_at, tz_name=tz_name)
    return _send(lead.email, reminder_subject(appointment_at, sent_at, tz_name), body)


def shop_booking_text(lead, quote, city_name: str, arrival_reference: str, appointment_at,
                      tz_name: str = "America/Toronto") -> str:
    """The shop's heads-up that a driver is coming.

    No driver name, phone or email, which is the existing rule for every shop-side message. The shop
    gets what it needs to prepare the bay: the reference, the vehicle, the set, the price and the time.
    """
    price = f"${quote.price_all_in_cents / 100:,.2f}"
    vehicle = vehicle_summary(lead)
    lines = ["A driver has booked a visit with you.", ""]
    if appointment_at is not None:
        lines.append(f"- When: {_when(appointment_at, tz_name)}")
    lines.append(f"- Arrival reference: {arrival_reference}")
    if vehicle:
        lines.append(f"- Vehicle: {vehicle}")
    lines += [
        f"- Set: {quote.tire_count} tires, {quote.brand}, {quote.tire_size}, {quote.condition}",
        f"- Price agreed: {price} all in",
        "",
        "The arrival reference helps your counter match the visit booked through Tires4Today. Payment is taken in person, as "
        "usual. We have not passed on any contact details.",
        "",
        "— Tires4Today",
    ]
    return "\n".join(lines)


def send_shop_booking(shop, lead, quote, city_name: str, arrival_reference: str, appointment_at,
                      tz_name: str = "America/Toronto") -> dict:
    """Emails the booking notice to the shop's address. No address on file is a visible refusal."""
    to_address = (shop.email or "").strip() if shop is not None else ""
    if not to_address:
        return {"to": "", "subject": "", "transport": transport_name(), "ok": False,
                "error": "no email address on file"}
    body = shop_booking_text(lead, quote, city_name, arrival_reference, appointment_at, tz_name)
    subject = f"A driver has booked — {arrival_reference}"
    return _send(to_address, subject, body)


def _send(to_address: str, subject: str, body: str,
          headers: Optional[dict[str, str]] = None) -> dict:
    """Deliver one message.

    `headers` carries anything the message type needs on top of the usual envelope — the RFC 8058
    List-Unsubscribe pair for commercial email, for instance — so every caller keeps one SMTP path
    and one set of mail settings rather than a second sender that can drift.
    """
    transport = transport_name()
    result = {"to": to_address, "subject": subject, "transport": transport, "ok": False, "error": None}

    if not to_address:
        result["error"] = "no recipient configured"
        return result

    if transport == "none":
        result["error"] = "notifications disabled (NOTIFY_TRANSPORT=none)"
        return result

    if transport == "console":
        entry = {"to": to_address, "subject": subject, "body": body}
        if headers:
            entry["headers"] = dict(headers)
        OUTBOX.append(entry)
        logger.info("notification (console) to=%s subject=%s", to_address, subject)
        result["ok"] = True
        return result

    if transport in ("resend", "postmark"):
        return _send_https_api(transport, to_address, subject, body, headers=headers)

    message = EmailMessage()
    message["From"] = email_from()
    message["To"] = to_address
    message["Subject"] = subject
    reply_to = email_reply_to()
    if reply_to:
        message["Reply-To"] = reply_to
    for header, value in (headers or {}).items():
        message[header] = value
    message.set_content(body)
    try:
        import email_settings

        host = str(email_settings.value("smtp_host") or "")
        port = email_settings.port()
        use_tls = email_settings.use_tls()
        # Port 465 speaks implicit TLS from the first byte; plain smtplib.SMTP hangs until timeout.
        if port == 465:
            ctx = smtplib.SMTP_SSL(host, port, timeout=SMTP_TIMEOUT)
        else:
            ctx = smtplib.SMTP(host, port, timeout=SMTP_TIMEOUT)
        with ctx as smtp:
            if port != 465 and use_tls:
                smtp.starttls()
            user = str(email_settings.value("smtp_user") or "")
            if user:
                smtp.login(user, str(email_settings.value("smtp_password") or ""))
            smtp.send_message(message)
        result["ok"] = True
    except Exception as exc:  # delivery problems never break lead capture
        logger.error("notification failed transport=smtp error=%s", type(exc).__name__)
        result["error"] = type(exc).__name__
    return result


def _send_https_api(transport: str, to_address: str, subject: str, body: str,
                    headers: Optional[dict[str, str]] = None) -> dict:
    """Deliver over HTTPS/443 via Resend or Postmark REST API.

    Bypasses outbound SMTP port restrictions, connects in ~200-400ms, and preserves Reply-To plus
    optional CASL headers (`List-Unsubscribe`, `List-Unsubscribe-Post`). Never raises.
    """
    import httpx
    import email_settings

    result = {"to": to_address, "subject": subject, "transport": transport, "ok": False, "error": None}
    key = email_settings.api_key(transport)
    if not key:
        result["error"] = f"{transport} API key not configured"
        return result

    reply_to = email_reply_to()
    try:
        if transport == "resend":
            payload: dict = {
                "from": email_from(),
                "to": [to_address],
                "subject": subject,
                "text": body,
            }
            if reply_to:
                payload["reply_to"] = reply_to
            if headers:
                payload["headers"] = dict(headers)
            response = httpx.post(
                "https://api.resend.com/emails",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=HTTP_EMAIL_TIMEOUT,
            )
        else:  # postmark
            payload = {
                "From": email_from(),
                "To": to_address,
                "Subject": subject,
                "TextBody": body,
                "MessageStream": "outbound",
            }
            if reply_to:
                payload["ReplyTo"] = reply_to
            if headers:
                payload["Headers"] = [{"Name": k, "Value": v} for k, v in headers.items()]
            response = httpx.post(
                "https://api.postmarkapp.com/email",
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "X-Postmark-Server-Token": key,
                },
                json=payload,
                timeout=HTTP_EMAIL_TIMEOUT,
            )

        if 200 <= response.status_code < 300:
            result["ok"] = True
        else:
            detail = ""
            try:
                data = response.json()
                detail = str(data.get("message") or data.get("Message") or data.get("error") or "")
            except Exception:
                detail = (response.text or "")[:120]
            err = f"{transport} HTTP {response.status_code}" + (f": {detail}" if detail else "")
            logger.error("notification failed transport=%s status=%s", transport, response.status_code)
            result["error"] = err[:200]
    except Exception as exc:
        logger.error("notification failed transport=%s error=%s", transport, type(exc).__name__)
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
    subject = f"New Tire Match request — {lead.first_name or 'no name given'}, {city_name}"
    return _send(operator_email(), subject, body)


def send_operator_recheck(lead, quote, shop_name: str, city_name: str,
                          tz_name: str = "America/Toronto",
                          age_hours: Optional[int] = None) -> dict:
    """Tells the desk a driver asked for a fresh check, with the one number they need to call.

    A re-check is the warmest signal the funnel produces short of an acceptance, so it goes to a person
    rather than a queue: the driver has said, in one tap, that the price was interesting and the day
    was wrong.
    """
    to = operator_email()
    checked_at = lead.shop_confirmed_at
    subject = f"Re-check asked — {lead.first_name or 'a driver'}, {quote.brand} {quote.tire_size}"
    vehicle = vehicle_summary(lead)
    lines = [
        f"{lead.first_name or 'A driver'} opened their quote and asked us to check it again.",
        "",
        f"- Set: {quote.tire_count} x {quote.brand} {quote.tire_size}"
        + (f" for their {vehicle}" if vehicle else ""),
        f"- Price we quoted: ${quote.price_all_in_cents / 100:,.2f} all in",
        f"- Shop: {shop_name}" + (f" ({city_name})" if city_name else ""),
    ]
    if checked_at is not None:
        when = _when(checked_at, tz_name)
        lines.append(f"- Last checked: {when}" + (f", {age_hours} hours ago" if age_hours else ""))
    lines += [
        "",
        "Call the shop, confirm the set and the price, then answer the availability question so the",
        "driver gets a fresh quote with a new clock on it:",
        dashboard_link(lead.id),
        "",
        "They asked from their quote page, which means they are still interested. This is the call worth",
        "making first.",
        "",
        "— Tires4Today",
    ]
    return _send(to, subject, "\n".join(lines))


def reset_outbox() -> None:
    """Test helper."""
    OUTBOX.clear()
