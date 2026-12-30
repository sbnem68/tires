"""What the listing actually brought the shop, counted from the events that already exist.

Why this is a product feature and not a report
----------------------------------------------
A shop's half of the deal is unpaid work: four prices kept current every week, and a reply to every
request inside a few hours. The other half is "we send you drivers". Until this module, the shop had to
take that second half on faith, and faith does not survive a renewal conversation.

So the receipt is the answer to the only question a shop owner actually asks: *what did this do for me
last week?* It is counted from `lead_events` and `installs`, never estimated, and it says plainly when
the number is zero - because a zero that the operator can then explain is worth more than a number the
shop stops believing.

What it deliberately does not contain: any driver's name, phone, email, or the fact that a driver went
somewhere else. The shop sees its own work and its own result. Nothing else.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import emails as email_rules
import offers as offer_rules
import notifications
import visits as visit_rules
from models import Install, Lead, LeadEvent, Quote, Shop

# The receipt covers the price week plus the days since, because a shop thinks in weeks and asks on a
# Monday. Seven days is what the shop can actually remember, which is what makes the number checkable.
DEFAULT_DAYS = 7

# Events that mean the shop was asked, and events that mean it answered. Counted separately because
# "we asked you six times and you answered twice" is the conversation the operator needs to have.
ASK_EVENTS = ("shop_alert_sent", "shop_asked_by_operator")
ANSWER_EVENTS = ("shop_availability_confirmed", "shop_alternative_offered",
                 "shop_availability_gone", "shop_did_not_answer")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _window(days: int, now: Optional[datetime] = None) -> tuple[datetime, datetime]:
    now = now or _now()
    return now - timedelta(days=max(1, min(days, 90))), now


def _event_lead_ids(session: Session, shop_id, event_types: tuple, since: datetime,
                    until: datetime) -> set:
    """Distinct leads this shop saw one of these events for. One query per event family."""
    rows = session.scalars(
        select(LeadEvent.lead_id)
        .where(LeadEvent.event_type.in_(event_types),
               LeadEvent.created_at >= since, LeadEvent.created_at <= until,
               LeadEvent.payload["shop_id"].astext == str(shop_id))
        .distinct()
    ).all()
    return set(rows)


def _currently_open(session: Session, shop: Shop) -> int:
    return int(session.scalar(select(func.count(Lead.id)).where(
        Lead.assigned_shop_id == shop.id,
        Lead.shop_alert_sent_at.is_not(None), Lead.shop_confirmation.is_(None),
        Lead.shop_confirmed_at.is_(None), Lead.status.notin_(("lost", "completed", "booked")),
    )) or 0)


def week_numbers(session: Session, shop: Shop, days: int = DEFAULT_DAYS,
                 now: Optional[datetime] = None) -> dict:
    """The two numbers worth putting in front of a shop mid-week: asked, answered."""
    since, until = _window(days, now)
    asked = _event_lead_ids(session, shop.id, ASK_EVENTS, since, until)
    # Only answers to something we actually asked this shop count; an answer to another shop's request
    # is a different conversation and would flatter the number.
    answered = _event_lead_ids(session, shop.id, ANSWER_EVENTS, since, until) & asked
    return {
        "days": days,
        "asked": len(asked),
        "answered": len(answered),
        "open": _currently_open(session, shop),
        "since": since.isoformat(),
    }


def shop_receipt(session: Session, shop: Shop, days: int = DEFAULT_DAYS,
                 now: Optional[datetime] = None) -> dict:
    """Everything the shop did and everything it got, for one period, plus a sentence to email."""
    now = now or _now()
    since, until = _window(days, now)

    asked = _event_lead_ids(session, shop.id, ASK_EVENTS, since, until)
    answered = _event_lead_ids(session, shop.id, ANSWER_EVENTS, since, until) & asked
    confirmed = _event_lead_ids(session, shop.id, ("shop_availability_confirmed",), since, until)
    alternatives = _event_lead_ids(session, shop.id, ("shop_alternative_offered",), since, until)
    gone = _event_lead_ids(session, shop.id, ("shop_availability_gone",), since, until)
    silent = _event_lead_ids(session, shop.id, ("shop_did_not_answer",), since, until)

    quotes = session.scalars(
        select(Quote).where(Quote.shop_id == shop.id, Quote.created_at >= since,
                            Quote.created_at <= until)
    ).all()
    booked = session.scalar(
        select(func.count(func.distinct(LeadEvent.lead_id)))
        .where(LeadEvent.event_type == "booking_confirmed",
               LeadEvent.created_at >= since, LeadEvent.created_at <= until,
               LeadEvent.payload["shop_id"].astext == str(shop.id))
    ) or 0

    installs = session.scalars(
        select(Install).where(Install.shop_id == shop.id, Install.completed_at >= since,
                              Install.completed_at <= until)
    ).all()

    # The number the receipt exists for: of the drivers we booked you, how many actually came. A shop
    # can tell a tire-kicker from a customer, and a no-show is counted out loud instead of vanishing.
    came = _event_lead_ids(session, shop.id, (visit_rules.CAME_EVENT,), since, until)
    no_shows = _event_lead_ids(session, shop.id, (visit_rules.NO_SHOW_EVENT,), since, until) - came
    visit_total = len(came) + len(no_shows)
    show_rate = round(100 * len(came) / visit_total) if visit_total else None

    owed = sum(i.referral_fee_cents for i in installs if i.payment_status != "paid")
    paid = sum(i.referral_fee_cents for i in installs if i.payment_status == "paid")

    asked_n = len(asked)
    answered_n = len(answered)
    answer_pct = round(100 * answered_n / asked_n) if asked_n else None
    # `active` is a workflow status, not a promise that the price still appears in matching. A
    # weekly receipt is exactly where a shop needs that distinction: an active price whose weekly
    # confirmation has lapsed is deliberately withheld from drivers.
    active_offers = [offer for offer in (shop.offers or []) if offer.status == "active"]
    confirmed_this_week = [
        offer for offer in active_offers
        if offer_rules.is_fresh(offer, now)
        and offer.valid_from is not None and offer.valid_from <= now
        and offer.valid_until is not None and offer.valid_until >= now
    ]

    receipt = {
        "shop_id": str(shop.id),
        "shop_name": shop.name,
        "city": shop.city.name if shop.city else None,
        "period_days": days,
        "from": since.date().isoformat(),
        "to": until.date().isoformat(),
        "listed": {
            "prices": len(active_offers),
            "confirmed_this_week": len(confirmed_this_week),
            "needs_confirmation": max(0, len(active_offers) - len(confirmed_this_week)),
            "slot_limit": shop.offer_slot_limit,
        },
        "asked": asked_n,
        "answered": answered_n,
        "answer_rate_pct": answer_pct,
        "still_open": _currently_open(session, shop),
        "outcomes": {
            "confirmed": len(confirmed),
            "alternative": len(alternatives),
            "gone": len(gone),
            "no_answer": len(silent),
        },
        "quotes": {
            "written": len(quotes),
            "accepted": len([q for q in quotes if q.status == "accepted"]),
            "sent": len([q for q in quotes if q.status in ("sent", "accepted")]),
        },
        "booked": int(booked),
        "installs": len(installs),
        # Recorded outcomes only. `null` show rate means nobody has told us yet, which is not 0%.
        "visits": {
            "recorded": visit_total,
            "came": len(came),
            "did_not_come": len(no_shows),
            "show_rate_pct": show_rate,
        },
        "referral": {"owed_cents": owed, "paid_cents": paid, "currency": "CAD"},
    }
    receipt["summary"] = summary_line(receipt)
    receipt["ask_of_the_shop"] = ask_line(receipt, shop)
    return receipt


def summary_line(receipt: dict) -> str:
    """One sentence a shop owner can read on a phone, in the order they care about."""
    asks = receipt["asked"]
    recorded = receipt["visits"]["recorded"]
    # The honest zero only applies when nothing at all was recorded. A shop whose visits were recorded
    # but who was sent no new requests still gets its own sentence, not a blank week.
    if asks == 0 and not recorded:
        return "No driver requests came your way this period. Your prices are still listed."
    installs = receipt["installs"]
    dollars = receipt["referral"]["owed_cents"] / 100
    parts = []
    if asks:
        parts += [f"We sent you {asks} request{'s' if asks != 1 else ''}",
                  f"you answered {receipt['answered']}"]
    if receipt["outcomes"]["confirmed"]:
        parts.append(f"{receipt['outcomes']['confirmed']} you still had")
    if installs:
        parts.append(f"{installs} install{'s' if installs != 1 else ''}"
                     + (f" and ${dollars:,.2f} owed to us" if dollars else ""))
    else:
        parts.append("no install recorded yet")
    no_shows = receipt["visits"]["did_not_come"]
    if no_shows:
        parts.append(f"{no_shows} booked driver{'s' if no_shows != 1 else ''} did not come")
    return ", ".join(parts) + "."


def ask_line(receipt: dict, shop: Shop) -> str:
    """The single next thing this shop should do. Never more than one, never a list."""
    if receipt["still_open"]:
        return (f"{receipt['still_open']} request{'s' if receipt['still_open'] != 1 else ''} still "
                "waiting on your answer - a one-line reply is enough.")
    if receipt["answer_rate_pct"] is not None and receipt["answer_rate_pct"] < 70:
        return "Answering requests promptly helps the desk get back to drivers sooner."
    if receipt["listed"]["prices"] == 0:
        return "You have no prices listed, so no driver can find you. Add one on your link."
    if receipt["listed"]["needs_confirmation"]:
        count = receipt["listed"]["needs_confirmation"]
        return (f"{count} price{' needs' if count == 1 else 's need'} a tap before it can match "
                "with drivers again. Confirm it or swap it for another size on your rack.")
    if receipt["asked"] == 0:
        return ("Nothing needed today. If a price has been slow, use your rack board to free its slot "
                "and drop in another size.")
    return "Nothing needed. Your active prices are confirmed for this week."


def _slots_line(shop: Shop) -> str:
    """The listing is a commercial term, so the receipt says what this shop actually bought."""
    cap = max(1, int(shop.offer_slot_limit or 4) // 2)
    if cap == 2:
        return "Your listing holds 2 pair prices and 2 sets of 4."
    return f"Your listing holds {cap} pair prices and {cap} sets of 4."


def _link_line(shop: Shop) -> str:
    """The shop's own link, from the one helper, imported here to keep the module boundary clean."""
    from intake import intake_url
    return intake_url(shop) or "(the link we last sent you)"


def _price_board_link(shop: Shop) -> str:
    """Deep-link receipts to the one surface that can confirm or replace a price.

    A GET must never confirm, pause, or replace inventory. The anchor only removes navigation work;
    the shop still explicitly chooses the price and action in its authenticated token portal.
    """
    link = _link_line(shop)
    return f"{link}#shop-rack-board" if link.startswith(("/", "http://", "https://")) else link


def receipt_text(session: Session, shop: Shop, days: int = DEFAULT_DAYS,
                 now: Optional[datetime] = None) -> dict:
    """The email the shop receives. Same numbers as the JSON, written for a counter, not a dashboard."""
    receipt = shop_receipt(session, shop, days, now)
    o = receipt["outcomes"]
    lines = [
        f"Hi {shop.name},",
        "",
        f"Here is the last {receipt['period_days']} days on Tires4Today, counted from what actually "
        "happened:",
        "",
        f"- Requests sent to you: {receipt['asked']}",
        f"- You answered: {receipt['answered']}"
        + (f" ({receipt['answer_rate_pct']}%)" if receipt["answer_rate_pct"] is not None else ""),
        f"- Prices confirmed this week: {receipt['listed']['confirmed_this_week']} "
        f"of {receipt['listed']['prices']} active",
        f"- Still had the set: {o['confirmed']}",
        f"- Offered something else: {o['alternative']}",
        f"- Gone by the time we asked: {o['gone']}",
        "",
        f"- Quotes written: {receipt['quotes']['written']} ({receipt['quotes']['accepted']} accepted)",
        f"- Appointments booked: {receipt['booked']}",
        f"- Installs recorded: {receipt['installs']}",
    ]
    v = receipt["visits"]
    if v["recorded"]:
        lines.append(f"- Of {v['recorded']} booked driver{'s' if v['recorded'] != 1 else ''} we "
                     f"checked up on, {v['came']} came and {v['did_not_come']} did not "
                     f"({v['show_rate_pct']}% came)")
    owed = receipt["referral"]["owed_cents"] / 100
    if receipt["referral"]["owed_cents"]:
        lines.append(f"- Referral owed to us: ${owed:,.2f} (${receipt['referral']['paid_cents'] / 100:,.2f} "
                     "already settled)")
    # The one nudge that used to never happen: photos are optional for visibility but decide which of two
    # identically priced cards a driver clicks. `has_photos` was already computed and then never used in a
    # follow-up, so a shop that never added one was never asked. The receipt is the message already going
    # out, so it is where the ask belongs.
    import photos as photo_rules
    active_ids = [o.id for o in (shop.offers or []) if o.status == "active"]
    if active_ids:
        counts = photo_rules.count_for_offers(session, active_ids)
        no_photo = sum(1 for oid in active_ids if counts.get(str(oid), 0) == 0)
        if no_photo:
            lines.append(f"- {no_photo} of your active price{'s have' if no_photo != 1 else ' has'} no photo "
                         "yet. A photo of the tread is what makes a driver pick your card over an identical "
                         "price with a picture - adding one is a minute on your page.")
    lines += [
        "",
        receipt["ask_of_the_shop"],
        "",
        _slots_line(shop),
        "Reply to this email if you want more slots, or open your rack board to confirm a price or "
        "swap a slow size:",
        _price_board_link(shop),
        "",
        "Sam",
        "Tires4Today",
    ]
    subject = f"Your week on Tires4Today: {receipt['asked']} request{'s' if receipt['asked'] != 1 else ''}"
    return {"shop_id": str(shop.id), "shop_name": shop.name, "shop_email": shop.email,
            "subject": subject, "text": "\n".join(lines), "receipt": receipt}


# --------------------------------------------------------------------------- the weekly run
#
# A receipt that only exists because somebody remembered to send it is a favour. The run is what makes
# it a rhythm: one call lists the shops that are due, a second call with confirmation sends them, and
# nothing is sent twice because the send stamps the shop.

DUE_AFTER_DAYS = 6  # a weekly rhythm, with a day of slack so a Monday slip is not a lost week
RUNNABLE_STATUSES = ("active",)


class ReceiptError(Exception):
    """A refusal the operator should read as a sentence, not a stack trace."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _runnable(shop: Shop, now: datetime) -> Optional[str]:
    """Why this shop is not getting a receipt, or None when it is."""
    if shop.is_demo:
        return "demo shop"
    if shop.status not in RUNNABLE_STATUSES:
        return f"status is {shop.status}"
    if not shop.email:
        return "no email address"
    if shop.receipt_sent_at is not None and (now - shop.receipt_sent_at) < timedelta(days=DUE_AFTER_DAYS):
        return "already sent this week"
    return None


def _city(session: Session, city_slug: Optional[str]):
    if not city_slug:
        return None
    from models import City
    city = session.scalar(select(City).where(City.slug == city_slug.strip().lower()))
    if city is None:
        raise ReceiptError("That city is not in the directory.", 404)
    return city


def receipts_due(session: Session, city_slug: Optional[str] = None,
                 now: Optional[datetime] = None) -> dict:
    """Who is owed a receipt this week, and who is not - with the reason, so nothing is quietly skipped."""
    now = now or _now()
    city = _city(session, city_slug)
    query = select(Shop).order_by(Shop.name)
    if city is not None:
        query = query.where(Shop.city_id == city.id)
    due, skipped = [], []
    for shop in session.scalars(query).all():
        reason = _runnable(shop, now)
        if reason is not None:
            skipped.append({"shop_id": str(shop.id), "shop_name": shop.name,
                            "city": shop.city.slug if shop.city else None, "reason": reason})
            continue
        week = week_numbers(session, shop, DEFAULT_DAYS, now)
        due.append({
            "shop_id": str(shop.id), "shop_name": shop.name,
            "city": shop.city.slug if shop.city else None,
            "shop_email": shop.email,
            "last_sent_at": shop.receipt_sent_at.isoformat() if shop.receipt_sent_at else None,
            "week": week,
            "summary": summary_line(shop_receipt(session, shop, DEFAULT_DAYS, now)),
        })
    return {
        "city": city.slug if city else None,
        "period_days": DEFAULT_DAYS,
        "run_after_days": DUE_AFTER_DAYS,
        "due_count": len(due),
        "due": due,
        "skipped": skipped,
    }


def run_receipts(session: Session, city_slug: Optional[str] = None, confirm: bool = False,
                 now: Optional[datetime] = None) -> dict:
    """Send every due receipt, or - without confirmation - show exactly what would be sent."""
    now = now or _now()
    plan = receipts_due(session, city_slug, now)
    if not confirm:
        return {**plan, "confirmed": False, "sent": [], "failed": []}

    sent, failed = [], []
    for item in plan["due"]:
        shop = session.get(Shop, item["shop_id"])
        if shop is None:  # deleted between the plan and the send; nothing to do
            continue
        message = receipt_text(session, shop, DEFAULT_DAYS, now)
        result = email_rules.send(session, "shop_receipt", shop=shop,
                                  subject=message["subject"], body=message["text"],
                                  dedupe_key=f"receipt:{shop.id}:{offer_rules.week_start(now).isoformat()}", now=now)
        if result["ok"]:
            shop.receipt_sent_at = now
            sent.append({**item, "subject": message["subject"], "transport": result["transport"]})
        else:
            failed.append({**item, "subject": message["subject"],
                           "transport": result["transport"], "error": result.get("error")})
    session.flush()
    return {**plan, "confirmed": True, "due_count": len(plan["due"]),
            "sent": sent, "failed": failed,
            "sent_count": len(sent), "failed_count": len(failed)}
