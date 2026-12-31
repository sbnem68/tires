"""The wire: every email the product composes for a shop or for the desk, in one place, with a record.

Three rules make this module worth having rather than five call sites reaching for `notifications._send`.

**One place decides who hears what.** A shop is written to about its own listing - a request it is being
asked about, its weekly numbers, the moment it starts showing. The desk is written to about work that
needs a person - a new request, and one digest a day. Nothing else. A shop never receives a message that
mentions another shop, a driver's contact details or an operator; the desk never receives a copy of what
was said to a shop, because the shop's own record is the truth about that.

**Every message is kept.** `notifications._send` returns whether a transport accepted the message and
then forgets it. A row in `email_messages` is written first, then updated with the outcome, so a shop
that says "I never got that" can be answered, and a message composed before SMTP existed is held in full
rather than lost. Nothing resends from the table - it is a record, not a queue.

**The messages that must survive a provider outage are queued.** `shop_welcome`, `shop_application_declined`
and the booking notices in `quotes` write an `email_outbox` row in the caller's transaction and let
`email_outbox` deliver it; the remaining kinds still send inline. `email_messages` stays the record of what was
said and whether it left; `email_outbox` is the queue that owns delivery from there.

**Sending twice is a bug, not a retry.** A message that passes a `dedupe_key` cannot be written twice,
which is what stops a double-tapped button from sending a shop two receipts. Messages that are
deliberately repeatable - a re-ask after a link is rotated - pass no key.

The transport itself stays in `notifications`: `smtp` when configured, `console` on a developer's machine,
`none` in production without SMTP. This module never builds an SMTP message and never reads a credential.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import logging
from datetime import datetime, timedelta, timezone
from typing import Iterable, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import notifications
import offers as offer_rules
from models import AdminUser, City, EmailMessage, Lead, Shop, ShopApplication, ShopOffer

# The one sentence both the application confirmation and the welcome email use to describe how long a
# price stays in front of drivers. It lives here as a single constant because these two messages used to
# disagree: the confirmation promised a listing that "stays fresh every day until it sells" with no
# mention of the weekly confirmation, while the code (and the welcome email) stop showing a price after
# seven unconfirmed days. Whichever message a shop believed, the other one lied. Sharing the sentence
# means they cannot drift apart again.
FRESHNESS_WEEKLY_SENTENCE = (
    "A price stays in front of local drivers every day until it sells: one tap a week confirms it is "
    "still right, and a price nobody confirms for seven days stops showing."
)

logger = logging.getLogger("tires4today.emails")


# What the product is allowed to say to whom. A kind not in here cannot be sent, which keeps the set of
# emails finite and reviewable - the alternative is a product that slowly grows a notification for every
# event, which is how shops learn to ignore the ones that matter.
KINDS: dict[str, dict] = {
    "shop_request": {
        "audience": "shop",
        "outreach": True,
        "label": "A request for this shop",
        "about": "A driver's request the shop is being asked to price.",
    },
    "shop_receipt": {
        "audience": "shop",
        "label": "The weekly numbers",
        "about": "What the listing brought the shop, counted from its own rows.",
    },
    "shop_welcome": {
        "audience": "shop",
        "label": "The link, sent after the call",
        "about": "Sent while the shop is still on the phone, so it arrives before they hang up.",
    },
    "shop_nudge": {
        "audience": "shop",
        "outreach": True,
        "label": "A reminder with one thing to do",
        "about": "Composed by `nudges.py`: no price yet, a driver waiting, or a shop gone quiet.",
    },
    "shop_went_live": {
        "audience": "shop",
        "label": "You are showing to drivers",
        "about": "The moment the listing became visible, with the link to keep it true.",
    },
    "admin_request": {
        "audience": "admin",
        "label": "A new request for the desk",
        "about": "A driver's request that needs a person to price it.",
    },
    "admin_digest": {
        "audience": "admin",
        "label": "The desk digest",
        "about": "One message a day: what needs a human, and nothing else.",
    },
    "admin_signin": {
        "audience": "admin",
        "label": "A sign-in link",
        "about": "Asked for from the access page: one use, twenty minutes, and no password to remember.",
    },
    "shop_link": {
        "audience": "shop",
        "label": "The page link, asked for again",
        "about": "A shop asking to be re-sent the link it already has. No new credential is made.",
    },
    "settings_test": {
        "audience": "admin",
        "label": "A test of the mailbox",
        "about": "Sent from /admin/settings, through the real transport, to prove the wire works.",
    },
    "shop_application_received": {
        "audience": "shop",
        "label": "Self-onboarding request received",
        "about": "Sent to a shop that requested onboarding from /for-shops.",
    },
    "shop_application_declined": {
        "audience": "shop",
        "label": "Self-onboarding request declined",
        "about": "Sent when the desk declines a /for-shops application, carrying the reason so a shop "
                 "hears an answer instead of silence.",
    },
    "shop_offer_published": {
        "audience": "shop",
        "label": "A saved price is now showing",
        "about": "Sent when the desk publishes a draft a shop added, so the 'quick check' has a visible "
                 "ending rather than an unbounded silence.",
    },
    "admin_shop_application": {
        "audience": "admin",
        "label": "New inbound shop application",
        "about": "Sent to the desk when a shop from any location asks to join via /for-shops.",
    },
    "driver_confirmation": {
        "audience": "driver",
        "label": "Request confirmation to driver",
        "about": "Sent to a driver right after they submit a Tire Match request.",
    },
    "driver_quote": {
        "audience": "driver",
        "label": "Quote link to driver",
        "about": "Sent to a driver with their confirmed all-in price and acceptance link.",
    },
    "driver_unavailable": {
        "audience": "driver",
        "label": "Availability update to driver",
        "about": "The requested tires are no longer available; the desk must follow up.",
    },
    "driver_release": {
        "audience": "driver",
        "label": "Booking directions to driver",
        "about": "Sent at booking with the shop name, street address, phone, time, and Arrival Code.",
    },
    "shop_booking": {
        "audience": "shop",
        "label": "Booked visit notice to shop",
        "about": "Sent at booking with the set, price, appointment time, and Arrival Code (zero driver PII).",
    },
    "admin_recheck": {
        "audience": "admin",
        "label": "Driver re-check alert to desk",
        "about": "Sent to the desk when a driver taps 'check this price again' on an aged quote.",
    },
    "driver_checkin": {
        "audience": "driver",
        "label": "24h post-visit check-in",
        "about": "Sent 24 hours after release so the driver can confirm the quoted price was honoured.",
    },
    "admin_checkin_alert": {
        "audience": "admin",
        "label": "Post-visit discrepancy alert to desk",
        "about": "Sent to the desk when a driver reports an unreported install or a counter price change.",
    },
    "driver_rack_drop": {
        "audience": "driver",
        "outreach": True,
        "label": "Rack Drop alert to opted-in driver",
        "about": "Sent to CASL-opted-in drivers when a local partner shop posts matching sizes.",
    },
    "prospect_pitch": {
        "audience": "shop",
        "outreach": True,
        "label": "Outreach pitch to prospective shop",
        "about": "Honest local-demand outreach sent from the prospect call list.",
    },
    "admin_quote_accepted": {
        "audience": "admin",
        "label": "Driver accepted a quote",
        "about": "Sent to the desk immediately when a driver accepts a quote on /q/{token} so booking and Arrival Code release happen fast.",
    },
    "shop_statement": {
        "audience": "shop",
        "label": "Weekly referral statement",
        "about": "Sent from /admin/referrals with the shop's completed referred installs and payment instructions.",
    },
}


class EmailError(Exception):
    """A message that could not even be composed. Raised so a caller can show the sentence."""

    def __init__(self, message: str, status_code: int = 409):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# --------------------------------------------------------------------------- who hears from us

def _clean(addresses: Iterable[Optional[str]]) -> list[str]:
    seen, out = set(), []
    for address in addresses:
        value = (address or "").strip().lower()
        if not value or "@" not in value or value in seen:
            continue
        seen.add(value)
        out.append(value)
    return out


def admin_recipients(session: Session) -> list[str]:
    """Everyone who works the desk, in one list.

    The named accounts come first because they are the real people: a `owner` or `operator` row with an
    email is somebody who signed in and can act. `OPERATOR_ALERT_EMAIL` and `ADMIN_EMAIL` remain, because
    they are what a fresh deployment has before the first account exists, and a desk alert that goes to
    nobody is worse than one that goes to the bootstrap address.

    Deliberately excluded: `scheduler` accounts, which are unattended and may not read a lead, and
    revoked accounts, whose owner has lost access.
    """
    named = session.scalars(
        select(AdminUser.email).where(
            AdminUser.revoked_at.is_(None),
            AdminUser.email.is_not(None),
            AdminUser.role != "scheduler",
        )
    ).all()
    return _clean([*named, notifications.operator_email()])


def shop_recipient(shop: Shop) -> Optional[str]:
    """A shop's own address, or None. Never a fallback to the desk: a message to a shop is to the shop."""
    address = (shop.email or "").strip()
    return address if "@" in address else None


# --------------------------------------------------------------------------- the one send

def _record(session: Session, *, kind: str, audience: str, shop_id, lead_id, to_address: str,
            subject: str, body: str, dedupe_key: Optional[str]) -> EmailMessage:
    row = EmailMessage(kind=kind, audience=audience, shop_id=shop_id, lead_id=lead_id,
                       to_address=to_address, subject=subject, body=body, status="held",
                       dedupe_key=dedupe_key)
    session.add(row)
    session.flush()
    return row


def _existing(session: Session, kind: str, dedupe_key: Optional[str]) -> Optional[EmailMessage]:
    if not dedupe_key:
        return None
    return session.scalars(
        select(EmailMessage).where(EmailMessage.kind == kind, EmailMessage.dedupe_key == dedupe_key)
    ).first()


def _apply_transport_result(session: Session, row: EmailMessage, result: dict,
                            now: Optional[datetime] = None) -> dict:
    import email_settings

    transport = result.get("transport")
    if result.get("ok"):
        row.status = "sent"
        row.sent_at = now or datetime.now(timezone.utc)
        row.error = None
    elif transport == "none":
        # Not a failure: there is no mailbox configured, so the words are kept for the day there is.
        row.status = "held"
        row.error = "no transport configured"
    else:
        row.status = "failed"
        row.error = (result.get("error") or "delivery failed")[:200]
    row.transport = transport
    session.flush()
    if transport in notifications.REAL_TRANSPORTS:
        email_settings.note_delivery_outcome(
            session, ok=bool(result.get("ok")), error=row.error, transport=transport
        )
    return {"id": str(row.id), "ok": row.status == "sent", "deduped": False, "status": row.status,
            "transport": transport, "to": row.to_address, "subject": row.subject,
            "kind": row.kind, "error": row.error}


def send(session: Session, kind: str, *, subject: str, body: str, to: Optional[str] = None,
         shop: Optional[Shop] = None, lead_id=None, dedupe_key: Optional[str] = None,
         headers: Optional[dict[str, str]] = None, now: Optional[datetime] = None) -> dict:
    """Compose nothing, deliver one message, and record what happened.

    `to` wins when given, because a digest goes to several people at once; otherwise the shop's own
    address is used. An address that is missing is recorded as `skipped` rather than raised, so a caller
    in the middle of a weekly run can keep going and the operator can see which shops have no email.
    """
    spec = KINDS.get(kind)
    if spec is None:
        raise EmailError(f"Unknown email kind: {kind}", 500)
    audience = spec["audience"]
    recipient = (to or "").strip() or (shop_recipient(shop) if (shop is not None and audience == "shop") else None)

    duplicate = _existing(session, kind, dedupe_key)
    if duplicate is not None:
        current_transport = notifications.transport_name()
        # A message that actually went out on a real transport (or on the current non-real transport)
        # is a true duplicate. A prior attempt that was held/failed/skipped, or logged only to console
        # before a real transport was turned on, must not permanently block delivery.
        blocks = duplicate.status == "sent" and (
            duplicate.transport in notifications.REAL_TRANSPORTS
            or current_transport not in notifications.REAL_TRANSPORTS
        )
        if blocks:
            return {"id": str(duplicate.id), "ok": duplicate.status == "sent", "deduped": True,
                    "status": duplicate.status, "transport": duplicate.transport,
                    "to": duplicate.to_address, "subject": duplicate.subject,
                    "kind": kind, "error": duplicate.error}
        duplicate.dedupe_key = None
        session.flush()

    if not recipient:
        row = _record(session, kind=kind, audience=audience,
                      shop_id=shop.id if shop is not None else None, lead_id=lead_id,
                      to_address="", subject=subject, body=body, dedupe_key=dedupe_key)
        row.status = "skipped"
        row.error = "no email address on file"
        session.flush()
        return {"id": str(row.id), "ok": False, "deduped": False, "status": "skipped",
                "transport": notifications.transport_name(), "to": "", "subject": subject,
                "kind": kind, "error": row.error}

    if spec.get("outreach"):
        import outreach as outreach_rules
        if outreach_rules.is_suppressed(session, recipient):
            row = _record(session, kind=kind, audience=audience,
                          shop_id=shop.id if shop is not None else None, lead_id=lead_id,
                          to_address=recipient, subject=subject, body=body, dedupe_key=dedupe_key)
            row.status = "suppressed"
            row.error = "address is on the do-not-contact list"
            session.flush()
            return {"id": str(row.id), "ok": False, "deduped": False, "status": "suppressed",
                    "transport": None, "to": recipient, "subject": subject,
                    "kind": kind, "error": row.error}

    row = _record(session, kind=kind, audience=audience,
                  shop_id=shop.id if shop is not None else None, lead_id=lead_id,
                  to_address=recipient, subject=subject, body=body, dedupe_key=dedupe_key)
    result = notifications._send(recipient, subject, body, headers=headers)
    return _apply_transport_result(session, row, result, now=now)


def send_many_concurrent(session: Session, messages: list[dict],
                         now: Optional[datetime] = None) -> list[dict]:
    """Send 2+ independent messages concurrently when on a real network transport, and record all rows.

    Used at booking release so the driver directions and shop booking notice never pay sequential
    network timeouts back to back. On non-network transports (`console`, `none`), runs inline in order
    so test outboxes remain deterministic.
    """
    if len(messages) <= 1 or notifications.transport_name() not in notifications.REAL_TRANSPORTS:
        return [send(session, **item, now=now) for item in messages]

    prepared: list[tuple[Optional[EmailMessage], Optional[dict], Optional[dict]]] = []
    for item in messages:
        kind = item["kind"]
        spec = KINDS.get(kind)
        if spec is None:
            raise EmailError(f"Unknown email kind: {kind}", 500)
        shop = item.get("shop")
        recipient = (item.get("to") or "").strip() or (shop_recipient(shop) if (shop is not None and spec["audience"] == "shop") else None)
        if not recipient:
            row = _record(
                session, kind=kind, audience=spec["audience"],
                shop_id=shop.id if shop is not None else None, lead_id=item.get("lead_id"),
                to_address="", subject=item["subject"], body=item["body"],
                dedupe_key=item.get("dedupe_key"),
            )
            row.status = "skipped"
            row.error = "no email address on file"
            session.flush()
            prepared.append((None, {
                "id": str(row.id), "ok": False, "deduped": False, "status": "skipped",
                "transport": notifications.transport_name(), "to": "", "subject": item["subject"],
                "kind": kind, "error": row.error,
            }, None))
            continue
        row = _record(
            session, kind=kind, audience=spec["audience"],
            shop_id=shop.id if shop is not None else None, lead_id=item.get("lead_id"),
            to_address=recipient, subject=item["subject"], body=item["body"],
            dedupe_key=item.get("dedupe_key"),
        )
        prepared.append((row, None, {
            "to_address": recipient,
            "subject": item["subject"],
            "body": item["body"],
            "headers": item.get("headers"),
        }))

    to_dispatch = [(idx, payload) for idx, (_row, _done, payload) in enumerate(prepared) if payload is not None]
    outcomes: dict[int, dict] = {}
    if to_dispatch:
        with ThreadPoolExecutor(max_workers=min(4, len(to_dispatch))) as pool:
            futures = {
                idx: pool.submit(
                    notifications._send,
                    payload["to_address"],
                    payload["subject"],
                    payload["body"],
                    payload.get("headers"),
                )
                for idx, payload in to_dispatch
            }
            for idx, fut in futures.items():
                outcomes[idx] = fut.result()

    results: list[dict] = []
    for idx, (row, done, _payload) in enumerate(prepared):
        if done is not None:
            results.append(done)
        else:
            assert row is not None
            results.append(_apply_transport_result(session, row, outcomes[idx], now=now))
    return results


def _money_plain(cents: int) -> str:
    """3500 -> '$35', 2000 -> '$20', 2250 -> '$22.50'."""
    dollars, rem = divmod(int(cents or 0), 100)
    return f"${dollars:,}" if rem == 0 else f"${dollars:,}.{rem:02d}"


# --------------------------------------------------------------------------- what a shop is told

def shop_welcome(session: Session, shop: Shop, now: Optional[datetime] = None,
                 rotate: bool = False, force: bool = False) -> dict:
    """The message that has to exist before any of the rest can happen.

    The desk's habit is to read the link out over the phone, or to promise to email it later. Both lose
    shops, because a hands-on owner who hangs up and means to do it tonight does not. So this is written to
    be sent *during* the call: short, addressed to the person on the phone if the desk captured a name, one
    link, and an honest estimate of what it asks of them.

    `rotate` is off by default. Re-sending the same link is safe; minting a new one while the shop is
    looking at the first is how a shop ends up on a dead page. When `rotate=True`, the new token gets its
    own dedupe key so the replacement link is always delivered instead of being swallowed by the first send.
    """
    token = shop.intake_token
    if rotate or not token:
        import intake as intake_rules
        token = intake_rules.issue_token(session, shop, now=now)
    import intake as intake_rules
    share = intake_rules.intake_url_for_token(token)
    start_link = intake_rules.intake_url_for_token(token, "/start")
    person = (shop.counter_contact_name or "").strip()
    greeting = f"Hi {person}," if person else "Hi,"
    raw_set = getattr(shop, "referral_fee_set_cents", None)
    raw_pair = getattr(shop, "referral_fee_pair_cents", None)
    fee_set = _money_plain(3500 if raw_set is None else raw_set)
    fee_pair = _money_plain(2000 if raw_pair is None else raw_pair)
    lines = [
        greeting,
        "",
        f"Here is {shop.name}'s private onboarding link:",
        "",
        start_link or share,
        "",
        f"(Your main prices page bookmark: {share})",
        "",
        "It takes about five minutes, on your phone, and you can stop and come back to it - the page "
        "remembers where you were.",
        "",
        "How it moves the 4 featured deals on your racks (2 pairs + 2 sets of 4):",
        "- Check your email, phone, address and actual daily capacity. Add anything missing.",
        "- Snap phone photos from the rack and post one all-in price (new or used). A price can show "
        "when the city is open and your shop and offer meet the visibility requirements.",
        "- You do not re-upload or delete it every day: while that pair or set is on your rack, it "
        "presents fresh to local drivers every day until it sells.",
        f"- {FRESHNESS_WEEKLY_SENTENCE}.",
        "- When it sells, one tap reloads the next set.",
        "",
        f"There is no listing fee and no monthly charge. Founding partner shops get their first 2 "
        f"completed installs at $0 fee so you see real bay revenue first. After that, our flat fee is "
        f"{fee_set} per set of four ({fee_pair} per pair), and it is only charged when a driver we bring "
        "you actually turns up and gets tires put on - so if nobody comes, you owe nothing. Drivers who "
        "come through your own shop link on your page are always $0 fee.",
        "",
        "Reply to this message if anything is unclear. A person reads it.",
        "",
        "— Tires4Today",
    ]
    key = None if force else (f"shop:{shop.id}:welcome:{token[:12]}" if rotate else f"shop:{shop.id}:welcome")
    # Queued in the caller's transaction rather than sent from inside it, the same durability booking
    # release got in phase 1. The caller commits and then tries this row immediately, so a welcome sent
    # during a phone call still leaves at once when the provider is up, and survives a provider timeout
    # when it is not instead of vanishing with the request. `id` stays the EmailMessage id because that
    # is what every caller and test already reads; `outbox_id` is the queue handle for the fast path.
    import email_outbox
    result = email_outbox.queue_many(session, [{
        "kind": "shop_welcome",
        "shop": shop,
        "subject": f"{shop.name} — your page, and one price to start",
        "body": "\n".join(lines),
        "dedupe_key": key,
    }], now=now)[0]
    if result.get("message_id"):
        result["outbox_id"] = result["id"]
        result["id"] = result["message_id"]
    # Queue admission is not acceptance. For this delivery-facing result `ok` follows the same rule the
    # route reports afterwards, so a caller that only reads `ok` cannot believe a queued welcome left.
    if result.get("status") == "queued":
        result["ok"] = False
    return result


def shop_application_received(session: Session, application, demand: Optional[dict] = None,
                              now: Optional[datetime] = None) -> dict:
    """Confirmation to a shop that self-applied from /for-shops (any geographical location)."""
    person = (application.contact_name or "").strip()
    greeting = f"Hi {person}," if person else "Hi,"
    where = ", ".join(p for p in (application.city_name, application.region) if p)
    lines = [
        greeting,
        "",
        f"We received your partner shop request for {application.business_name} ({where}).",
        "",
        "What happens next:",
        "- A person on our desk reviews your details and sends back your private shop link (no password).",
        "- From that link on your phone, you post up to 4 rack offers (2 pairs + 2 sets of 4) with phone "
        "photos and an all-in price.",
        f"- {FRESHNESS_WEEKLY_SENTENCE}",
        "- When a driver asks, we check with you first. When a set installs, one tap reloads the next one.",
        "",
        "Plain deal: $0 listing fee, $0 monthly fee, first 2 completed installs free for founding partner "
        "shops, and then a flat referral fee ($35 per set of four / $20 per pair) only when a driver we "
        "bring you actually turns up and gets tires put on. Your own shop link for your own customers is "
        "always $0 fee.",
    ]
    if demand and demand.get("sizes"):
        top_sizes = ", ".join(f"{s['tire_size']} ({s['asked']})" for s in demand["sizes"][:4])
        lines += [
            "",
            f"Local driver requests already waiting in {demand.get('city') or application.city_name} "
            f"(last {demand.get('days', 30)} days): {top_sizes}.",
        ]
    lines += [
        "",
        "Reply to this email if you want to share sizes or photos right away. A person reads it.",
        "",
        "— Tires4Today",
    ]
    return send(
        session,
        "shop_application_received",
        to=application.email,
        subject=f"Tires4Today — we received {application.business_name}'s onboarding request",
        body="\n".join(lines),
        dedupe_key=f"shop_app:{application.id}:received",
        now=now,
    )


def admin_shop_application_alert(session: Session, application,
                                 now: Optional[datetime] = None) -> list[dict]:
    """Alert every desk recipient when a shop from any geography requests self-onboarding."""
    where = ", ".join(p for p in (application.city_name, application.region) if p)
    base = notifications.public_app_url()
    link = f"{base}/admin/prospects" if base else "/admin/prospects"
    lines = [
        f"New self-onboarding shop request: {application.business_name}",
        "",
        f"- Location: {where}" + (" (matched existing city)" if application.city_id else " (new area — not yet in cities table)"),
        f"- Contact: {application.contact_name or 'not given'}",
        f"- Email: {application.email}",
        f"- Phone: {application.phone or 'not given'}",
        f"- Address: {application.address or 'not given'}",
        f"- Installs/day: {application.install_capacity_per_day if application.install_capacity_per_day is not None else 'not given'}",
        f"- Sells used tires: {'yes' if application.sells_used_tires else 'no'}",
    ]
    if application.sample_inventory:
        lines.append(f"- Pairs/sets on hand: {application.sample_inventory}")
    lines += [
        "",
        f"Review and approve in one click: {link}",
    ]
    subject = f"New shop onboarding request — {application.business_name} ({where})"
    body = "\n".join(lines)
    recipients = admin_recipients(session)
    if not recipients:
        return [send(session, "admin_shop_application", subject=subject, body=body,
                     dedupe_key=f"shop_app:{application.id}:admin", now=now)]
    return [
        send(session, "admin_shop_application", to=address, subject=subject, body=body,
             dedupe_key=f"shop_app:{application.id}:admin:{address}", now=now)
        for address in recipients
    ]


def shop_application_declined(session: Session, application, now: Optional[datetime] = None) -> dict:
    """Tell a shop the desk could not take it on, with the reason the operator already typed.

    Before this message existed, a decline produced permanent silence: the confirmation had promised a
    person would review and send a link, so no reply read as being ignored. The operator's note - the one
    piece of information that could turn a decline into a later yes - was stored where the shop could
    never see it. This sends it, and it is addressed so a shop can reply and be read.
    """
    person = (application.contact_name or "").strip()
    greeting = f"Hi {person}," if person else "Hi,"
    where = ", ".join(p for p in (application.city_name, application.region) if p)
    reason = (application.notes or "").strip()
    lines = [
        greeting,
        "",
        f"Thank you for asking about listing {application.business_name} on Tires4Today"
        + (f" ({where})" if where else "") + ".",
        "",
        "We are not able to take this one on right now.",
    ]
    if reason:
        lines += ["", f"What we saw: {reason}"]
    lines += [
        "",
        "This is not a permanent no. If something changes — a size you now stock, a detail we could not "
        "confirm, or a busier season — reply to this email and a person will look again.",
        "",
        "— Tires4Today",
    ]
    # Queued in the caller's transaction, the same durability the welcome got in phase 2. A decline is
    # the one message where silence is indistinguishable from being ignored: the confirmation promised a
    # person would review, so if the provider has a bad minute the note has to survive rather than vanish
    # with the request. `id` stays the EmailMessage id because that is what callers and tests read;
    # `outbox_id` is the queue handle the route uses for its post-commit attempt.
    import email_outbox
    result = email_outbox.queue_many(session, [{
        "kind": "shop_application_declined",
        "to": application.email,
        "subject": f"Tires4Today — about {application.business_name}'s onboarding request",
        "body": "\n".join(lines),
        "dedupe_key": f"shop_app:{application.id}:declined",
    }], now=now)[0]
    if result.get("message_id"):
        result["outbox_id"] = result["id"]
        result["id"] = result["message_id"]
    # Same rule as the welcome: a queued note is owed a delivery, not accepted by a provider.
    if result.get("status") == "queued":
        result["ok"] = False
    return result


def shop_offer_published(session: Session, offer: ShopOffer, now: Optional[datetime] = None) -> Optional[dict]:
    """A price the shop added has finished its check and is now showing.

    Only a shop's first price publishes itself; every later one is a draft the desk checks before it can
    appear. The shop's screen said "our desk checks new offers before they go live" and then said nothing
    more, so a shop that had done the work could not tell a price awaiting review from one that was
    broken. This closes that loop with the one sentence that matters: it is now showing.
    """
    shop = offer.shop or session.get(Shop, offer.shop_id)
    if shop is None:
        return None
    size = offer.tire_sizes[0] if offer.tire_sizes else "that size"
    package = offer_rules.PACKAGE_LABELS.get(offer.package_type, offer.package_type)
    import intake as intake_rules
    link = intake_rules.intake_url_for_token(shop.intake_token) if shop.intake_token else None
    lines = [
        f"Hi {shop.name},",
        "",
        f"Your price for {size} ({package}) is now showing to drivers in your city.",
        "",
        "Nothing else is needed. One tap a week confirms it is still right; a price nobody confirms for "
        "seven days stops showing.",
    ]
    if link:
        lines += ["", f"Your page: {link}"]
    lines += ["", "— Tires4Today"]
    return send(
        session,
        "shop_offer_published",
        shop=shop,
        subject=f"{shop.name}: your {size} price is now showing",
        body="\n".join(lines),
        dedupe_key=f"offer:{offer.id}:published",
        now=now,
    )


def shop_went_live(session: Session, shop: Shop, now: Optional[datetime] = None) -> Optional[dict]:
    """The one moment worth an unasked email: drivers can see the shop.

    Everything else the product tells a shop is an answer to something the shop did. This is the
    exception, and it is the message the whole onboarding argument rests on - the shop that reads "you
    are showing" on its own phone does not need to wonder whether signing was worth it.

    Sent once per shop (`dedupe_key`), because a later price change must not re-announce a listing that
    has been live for a month.
    """
    city = session.get(City, shop.city_id)
    import offers as offer_rules
    # Activation of the account is not proof that an offer is visible in an open market.
    offers = [o for o in session.scalars(select(ShopOffer).where(ShopOffer.shop_id == shop.id)).all()
              if not offer_rules.why_not_public(session, o)]
    if not city or not city.public_listing_enabled or not offers:
        return None
    import intake as intake_rules

    # The same builder every other shop link uses, so the address in this email is the one the desk
    # emails by hand - never a second way to reach the same page. A shop activated by an operator rather
    # than by its own link has no token yet, so one is minted here; an existing token is never rotated,
    # because that would break the link the shop already has open.
    token = shop.intake_token
    if not token:
        token = intake_rules.issue_token(session, shop)
    share = intake_rules.intake_url_for_token(token)
    prices = len(offers)
    lines = [
        f"{shop.name} is showing on Tires4Today.",
        "",
        f"Drivers in {city.name if city else 'your city'} can now see "
        + (f"the {'price' if prices == 1 else f'{prices} prices'} you set" if prices else "your listing")
        + ". No listing fee, no monthly charge - our fee is only charged when a driver actually turns up "
        "and gets tires put on.",
        "",
        "What keeps it live: once a week we send one email asking whether the price is still right. One "
        "tap answers it for every price you have. A price nobody has confirmed for seven days stops "
        "showing, so the tap is the whole job.",
        "",
        *(["Your page:", share, ""] if share else []),
        "Reply to this message if anything needs changing - a person reads it.",
        "",
        "— Tires4Today",
    ]
    return send(session, "shop_went_live", shop=shop,
                subject=f"{shop.name} is showing on Tires4Today",
                body="\n".join(lines), dedupe_key=f"shop:{shop.id}:live", now=now)


# --------------------------------------------------------------------------- what the desk is told

def admin_request(session: Session, lead: Lead, city_name: str, need_label: str,
                  now: Optional[datetime] = None) -> dict:
    """A new request, to every person who can price it.

    One message per recipient rather than one with several addresses in `To`, because a desk where
    everyone can see everyone else's address is a desk that forwards carelessly. The record shows each
    person the same words, so "who was told" is answerable.
    """
    body = notifications.operator_alert_text(lead, city_name, need_label)
    subject = f"New Tire Match request — {lead.first_name or 'no name given'}, {city_name}"
    recipients = admin_recipients(session)
    results = [send(session, "admin_request", to=address, lead_id=lead.id,
                    subject=subject, body=body, dedupe_key=f"lead:{lead.id}:admin:{address.lower()}", now=now)
               for address in recipients]
    if not results:
        results = [send(session, "admin_request", lead_id=lead.id,
                        subject=subject, body=body, dedupe_key=f"lead:{lead.id}:admin:default", now=now)]
    return {"ok": any(r["ok"] for r in results), "transport": results[0]["transport"],
            "to": ", ".join(r["to"] for r in results if r["to"]), "subject": subject,
            "recipients": len(results), "results": results}


def _waiting(session: Session, now: datetime, hours: int = 24) -> list[Lead]:
    """Requests that were asked of a shop and have not been answered.

    Counted from the shop's own answer (`shop_confirmed_at`) and outcome, because an already-answered
    request ("unavailable" or "alternative") or closed lead is no longer waiting on a reply.
    """
    cutoff = now - timedelta(hours=hours)
    rows = session.scalars(
        select(Lead).where(
            Lead.assigned_shop_id.is_not(None),
            Lead.shop_confirmed_at.is_(None),
            Lead.shop_alert_sent_at.is_not(None),
            Lead.shop_alert_sent_at <= cutoff,
            Lead.status.notin_(("booked", "completed", "lost")),
        ).order_by(Lead.shop_alert_sent_at)
    ).all()
    return [
        lead for lead in rows
        if (lead.shop_confirmation or {}).get("outcome") not in ("unavailable", "alternative")
    ]


def _stale_shops(session: Session, now: datetime) -> list[str]:
    """Shops whose newest confirmed price is past the freshness window: they cannot show right now.

    The whole point of the window is that a stale listing disappears rather than misleads, which means a
    shop can be perfectly healthy and invisible at the same time. That is the state a person has to be
    told about, because no screen in the shop's own link will say "you vanished".
    """
    cutoff = offer_rules.freshness_cutoff(now)
    newest = (
        select(ShopOffer.shop_id.label("shop_id"), func.max(ShopOffer.confirmed_at).label("last"))
        .where(ShopOffer.status == "active")
        .group_by(ShopOffer.shop_id)
        .subquery()
    )
    rows = session.execute(
        select(Shop.name)
        .join(newest, newest.c.shop_id == Shop.id)
        .where(Shop.status == "active", Shop.is_demo.is_(False), newest.c.last < cutoff)
        .order_by(Shop.name)
    ).all()
    return [name for (name,) in rows]


def digest_text(session: Session, now: Optional[datetime] = None) -> dict:
    """One message a day, in the order a person would act on it.

    Deliberately not a dashboard: four lines, each with the number that decides whether it is worth a
    click, and a link. A digest that summarises everything is read once and filtered forever after.
    """
    now = now or datetime.now(timezone.utc)
    waiting = _waiting(session, now)
    stale = _stale_shops(session, now)
    drafts = session.scalar(
        select(func.count()).select_from(ShopOffer).where(ShopOffer.status == "draft")
    ) or 0
    # The oldest draft, named, so a desk line is a task and not a number. A count with no name and no age
    # is the shape of a queue nobody works; the shop that has been waiting longest is the one a person
    # most needs to see.
    oldest_draft = session.scalars(
        select(ShopOffer).where(ShopOffer.status == "draft").order_by(ShopOffer.created_at.asc())
    ).first()
    # Pending self-onboarding applications were the one stage of the journey with no reminder at all:
    # the desk was alerted once at submission, and the daily digest never mentioned the queue. A missed
    # alert therefore meant a warm inbound shop waited indefinitely. This is the line that raises a hand.
    pending_apps = session.scalars(
        select(ShopApplication).where(ShopApplication.status == "pending")
        .order_by(ShopApplication.created_at.asc())
    ).all()
    live_week = session.scalars(
        select(Shop).where(Shop.went_live_at.is_not(None), Shop.is_demo.is_(False),
                           Shop.went_live_at >= now - timedelta(days=7))
    ).all()

    base = notifications.public_app_url()
    leads_link = f"{base}/admin/leads" if base else "/admin/leads"
    shops_link = f"{base}/admin/shops" if base else "/admin/shops"
    prospects_link = f"{base}/admin/prospects" if base else "/admin/prospects"

    def _age_days(moment) -> Optional[int]:
        when = moment
        if when is not None and when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return (now - when).days if when is not None else None

    lines = ["The desk today", ""]
    if pending_apps:
        oldest = pending_apps[0]
        age = _age_days(oldest.created_at)
        age_text = f", {age} day{'s' if age != 1 else ''} old" if age is not None else ""
        lines.append(f"- {len(pending_apps)} shop application"
                     f"{'s' if len(pending_apps) != 1 else ''} waiting for review. Oldest: "
                     f"{oldest.business_name}{age_text}.")
        lines.append(f"  {prospects_link}")
    if waiting:
        lines.append(f"- {len(waiting)} request{'s' if len(waiting) != 1 else ''} waiting on a shop's answer "
                     f"for more than a day. Oldest: {waiting[0].first_name or 'a driver'}, "
                     f"{waiting[0].tire_size or 'size not given'}.")
        lines.append(f"  {leads_link}")
    elif not pending_apps:
        lines.append("- Nothing is waiting on a shop.")
    if drafts:
        draft_age = _age_days(oldest_draft.created_at) if oldest_draft is not None else None
        oldest_text = ""
        if oldest_draft is not None and oldest_draft.shop is not None:
            age_clause = f", {draft_age} day{'s' if draft_age != 1 else ''} old" if draft_age is not None else ""
            oldest_text = f" Oldest: {oldest_draft.shop.name}{age_clause}."
        lines.append(f"- {drafts} price{'s' if drafts != 1 else ''} waiting for you to publish."
                     + oldest_text)
        lines.append(f"  {shops_link}")
    if stale:
        lines.append(f"- {len(stale)} live shop{'s' if len(stale) != 1 else ''} cannot show right now "
                     f"(no price confirmed in {offer_rules.FRESHNESS_WINDOW_DAYS} days): "
                     + ", ".join(stale[:3]) + ("…" if len(stale) > 3 else ""))
    if live_week:
        lines.append(f"- {len(live_week)} shop{'s' if len(live_week) != 1 else ''} started showing this "
                     "week.")
    lines += ["", "That is everything that needs a person today. The rest is running.", "",
              "— Tires4Today"]
    return {
        "subject": f"Desk digest — {now:%A, %B} {now.day}",
        "text": "\n".join(lines),
        "waiting": len(waiting), "drafts": drafts, "stale": len(stale), "went_live_week": len(live_week),
        "pending_applications": len(pending_apps),
    }


def send_digest(session: Session, now: Optional[datetime] = None, dry_run: bool = False) -> dict:
    """Compose today's digest. `dry_run` shows the words without writing a row or sending anything."""
    now = now or datetime.now(timezone.utc)
    message = digest_text(session, now)
    if dry_run:
        return {**message, "sent": False, "recipients": admin_recipients(session)}
    # The key is per person, not per day: one digest reaches every person on the desk, and a shared key
    # would let the first recipient's row block the rest. Two people, one email each, once a day.
    day = now.date().isoformat()
    recipients = admin_recipients(session)
    results = [send(session, "admin_digest", to=address, subject=message["subject"],
                    body=message["text"], dedupe_key=f"digest:{day}:{address}", now=now)
               for address in recipients]
    if not results:
        results = [send(session, "admin_digest", subject=message["subject"], body=message["text"],
                        dedupe_key=f"digest:{day}", now=now)]
    return {**message, "sent": any(r["ok"] for r in results), "deduped": any(r["deduped"] for r in results),
            "recipients": len(results), "results": results}


# --------------------------------------------------------------------------- reading the record

def serialize(row: EmailMessage) -> dict:
    return {
        "id": str(row.id),
        "kind": row.kind,
        "label": KINDS.get(row.kind, {}).get("label", row.kind),
        "audience": row.audience,
        "shop_id": str(row.shop_id) if row.shop_id else None,
        "lead_id": str(row.lead_id) if row.lead_id else None,
        "to": row.to_address,
        "subject": row.subject,
        "status": row.status,
        "transport": row.transport,
        "delivered": row.transport in notifications.REAL_TRANSPORTS and row.status == "sent",
        "error": row.error,
        "body": row.body,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "sent_at": row.sent_at.isoformat() if row.sent_at else None,
    }


def recent(session: Session, limit: int = 50, kind: Optional[str] = None,
           status: Optional[str] = None, shop_id=None, audience: Optional[str] = None,
           lead_id=None) -> dict:
    import email_settings

    query = select(EmailMessage).order_by(EmailMessage.created_at.desc()).limit(min(limit, 200))
    if kind:
        query = query.where(EmailMessage.kind == kind)
    if status:
        query = query.where(EmailMessage.status == status)
    if audience:
        query = query.where(EmailMessage.audience == audience)
    if shop_id is not None:
        query = query.where(EmailMessage.shop_id == shop_id)
    if lead_id is not None:
        query = query.where(EmailMessage.lead_id == lead_id)
    rows = session.scalars(query).all()
    return {
        "messages": [serialize(row) for row in rows],
        "kinds": [{"kind": key, **spec} for key, spec in KINDS.items()],
        # Tied to a verified real send, not merely saved settings, so the desk never reads "live"
        # while every outbound message is failing on the wire.
        "transport": notifications.transport_name(),
        "configured": email_settings.is_configured(),
        "delivers": email_settings.can_deliver(),
    }
