"""The day-before reminder: one email per appointment, its clock, and what the desk reads back.

The rules this module implements come from `docs/LAUNCH_DECISIONS.md` section 11.1 and the build item's
own wording. Where the two differ, the build item wins and the difference is named here:

- **When.** 10:00 local the day before. An appointment before 10:00 is reminded at 16:00 two days
  before. A Monday appointment is reminded on Saturday at 10:00, because the desk is closed on Sunday
  and the reminder goes out when someone is there to answer a reply.
- **One per appointment.** The unique `quote_id` on `appointment_reminders` is the guarantee, so a run
  that repeats or overlaps cannot send twice. Nothing here deletes or edits a sent row.
- **A skip is recorded, not silent.** Six reasons, each one a fact about the booking rather than a
  guess: `completed`, `cancelled`, `not_booked`, `past`, `no_email`, `late_booking`. A booking made
  after its reminder moment has passed gets none, because its confirmation has just gone out.
- **The desk hours are Eastern.** Every moment is computed in `America/Toronto`, so a reminder does not
  drift with the server's zone or with daylight saving.

What this module deliberately does not do: it never moves an appointment, never changes a price, never
sends a text message, and never prints a phone number in an email. "I need another time" records the
driver's answer and puts them on the desk's list; a person arranges the new time with the shop.
"""
from datetime import datetime, time, timedelta, timezone
from typing import Optional
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import notifications
from .models import (
    REMINDER_REPLIES,
    AppointmentReminder,
    City,
    Install,
    Lead,
    Quote,
    Shop,
)

DESK_TZ_NAME = "America/Toronto"
DESK_TZ = ZoneInfo(DESK_TZ_NAME)

# When a reminder leaves, in desk-local time.
REMIND_AT = time(10, 0)
# An appointment before the desk has been open an hour is reminded the afternoon before that, so the
# driver reads it while the desk can still answer.
BEFORE_OPEN_REMIND_AT = time(16, 0)
BEFORE_OPEN_HOUR = 10

# How far either side of now the planner looks. Past appointments are included a little so a skip is
# recorded rather than silently forgotten; the forward edge comfortably covers a Monday reminder sent
# on Saturday.
LOOK_BACK = timedelta(days=2)
LOOK_AHEAD = timedelta(days=8)

# The reasons a reminder is skipped, in the order they are tested, with the sentence the report uses.
SKIP_REASONS = {
    "completed": "the install already happened",
    "cancelled": "the appointment was cancelled",
    "not_booked": "the request was never booked",
    "past": "the appointment time has passed",
    "no_email": "the driver has no email address",
    "late_booking": "the booking was made after its reminder time, so the confirmation has just gone out",
}

# What the desk list says for a driver who has not tapped either answer.
NOT_ANSWERED = "not_answered"
NO_REMINDER = "no_reminder"


def _as_utc(moment: datetime) -> datetime:
    """Stamps are stored as UTC; a naive one is read as UTC rather than as the host's zone."""
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _desk(moment: datetime) -> datetime:
    return _as_utc(moment).astimezone(DESK_TZ)


def reminder_moment(appointment_at: datetime) -> datetime:
    """The moment this appointment's reminder is due, in UTC.

    Two rules, both from the build item: an appointment before 10:00 is reminded at 16:00 two days
    before; otherwise 10:00 the day before, except that a Monday appointment is reminded on Saturday
    because the desk is closed on Sunday.
    """
    local = _desk(appointment_at)
    day = local.date()
    if local.hour < BEFORE_OPEN_HOUR:
        target = day - timedelta(days=2)
        at = BEFORE_OPEN_REMIND_AT
    else:
        previous = day - timedelta(days=1)
        if previous.weekday() == 6:  # Sunday: the desk is closed, so Saturday carries it
            previous = day - timedelta(days=2)
        target = previous
        at = REMIND_AT
    return datetime.combine(target, at, tzinfo=DESK_TZ).astimezone(timezone.utc)


def _appointment_candidates(session: Session, now: datetime):
    """Bookings whose reminder moment is near enough to consider, with their lead, shop and city."""
    return session.execute(
        select(Quote, Lead, Shop, City)
        .join(Lead, Quote.lead_id == Lead.id)
        .join(Shop, Quote.shop_id == Shop.id)
        .join(City, Shop.city_id == City.id)
        .where(
            Quote.appointment_at.is_not(None),
            Quote.appointment_at >= now - LOOK_BACK,
            Quote.appointment_at <= now + LOOK_AHEAD,
        )
    ).all()


def _skip_reason(quote: Quote, lead: Lead, moment: datetime, now: datetime,
                 has_install: bool) -> Optional[str]:
    """Why this booking gets no reminder, or None when it should get one.

    Ordered so the most informative true reason wins: an install that already happened is not merely a
    past appointment, and a cancelled booking is not a late one.
    """
    if has_install:
        return "completed"
    if quote.status in ("declined", "expired", "superseded"):
        return "cancelled"
    if quote.status != "accepted":
        return "not_booked"
    if _as_utc(quote.appointment_at) <= now:
        return "past"
    if not lead.email:
        return "no_email"
    if quote.accepted_at is not None and _as_utc(quote.accepted_at) > moment:
        return "late_booking"
    return None


def plan(session: Session, now: datetime) -> dict:
    """What this run would send and skip, without sending anything.

    Anything already recorded is left out entirely, so a second call in the same hour is empty rather
    than a duplicate. A booking whose moment has not arrived is left out too: it is not a skip, it is
    simply not due yet.
    """
    now = _as_utc(now)
    rows = _appointment_candidates(session, now)
    seen = set(session.scalars(select(AppointmentReminder.quote_id)))
    installed = set(session.scalars(select(Install.quote_id)))

    due, skipped = [], []
    for quote, lead, shop, city in rows:
        if quote.id in seen:
            continue
        moment = reminder_moment(quote.appointment_at)
        if moment > now:
            continue
        reason = _skip_reason(quote, lead, moment, now, quote.id in installed)
        entry = {
            "quote_id": str(quote.id),
            "appointment_at": _as_utc(quote.appointment_at).isoformat(),
            "moment_at": moment.isoformat(),
            "shop_name": shop.name,
            "city_name": city.name,
            "driver": (lead.first_name or "").strip() or None,
            "has_email": bool(lead.email),
        }
        if reason is None:
            due.append(entry)
        else:
            skipped.append({**entry, "reason": reason, "reason_text": SKIP_REASONS[reason]})
    return {"due": due, "skipped": skipped}


def run(session: Session, now: datetime, confirm: bool = False) -> dict:
    """Records skips and sends the due reminders.

    Skips are recorded even on a dry run's confirmation pass because they are facts, not actions: they
    say what the clock found. A send that fails is not recorded at all, so the next hourly run tries
    again rather than the driver silently never being reminded.
    """
    now = _as_utc(now)
    planned = plan(session, now)
    result = {"dry_run": not confirm, "due": len(planned["due"]),
              "skipped": len(planned["skipped"]), "sent": [], "failed": [],
              "skip_reasons": SKIP_REASONS}
    if not confirm:
        return {**result, "plan": planned}

    for entry in planned["skipped"]:
        session.add(AppointmentReminder(
            quote_id=UUID(entry["quote_id"]), status="skipped", skip_reason=entry["reason"],
            moment_at=entry["moment_at"]))
    session.flush()

    for entry in planned["due"]:
        sent = _send_one(session, entry, now)
        if sent.get("ok"):
            result["sent"].append({**entry, "transport": sent.get("transport")})
        else:
            result["failed"].append({**entry, "error": sent.get("error")})
    session.flush()
    return result


def _send_one(session: Session, entry: dict, now: datetime) -> dict:
    quote = session.get(Quote, UUID(entry["quote_id"]))
    lead = session.get(Lead, quote.lead_id) if quote else None
    shop = session.get(Shop, quote.shop_id) if quote else None
    city = session.get(City, shop.city_id) if shop else None
    if not (quote and lead and shop):
        return {"ok": False, "error": "the booking could no longer be read"}
    sent = notifications.send_driver_reminder(
        lead, quote, shop.name, (city.name if city else ""), shop.address, quote.appointment_at,
        sent_at=now)
    if not sent.get("ok"):
        return sent
    session.add(AppointmentReminder(
        quote_id=quote.id, status="sent", moment_at=entry["moment_at"], sent_at=now,
        transport=sent.get("transport")))
    return sent


def reply_state(reminder: Optional[AppointmentReminder]) -> str:
    """What the desk says about this driver: confirmed, asked for another time, or not answered."""
    if reminder is None or reminder.status != "sent":
        return NO_REMINDER
    return reminder.reply or NOT_ANSWERED


def record_reply(session: Session, quote: Quote, answer: str, now: datetime) -> dict:
    """Records what the driver tapped. It never moves the appointment.

    Only a reminder that was actually sent can be answered, because only then does the driver hold the
    link. Answering twice with the same answer changes nothing; answering differently records the later
    answer, because the driver's latest word is the one the desk should act on.
    """
    if answer not in REMINDER_REPLIES:
        raise ValueError("That answer was not recognised.")
    reminder = session.scalar(
        select(AppointmentReminder).where(AppointmentReminder.quote_id == quote.id))
    if reminder is None or reminder.status != "sent":
        raise ValueError("There is no reminder to answer for this appointment.")
    if reminder.reply != answer:
        reminder.reply = answer
        reminder.replied_at = _as_utc(now)
    return {"reply": reminder.reply, "replied_at": (
        _as_utc(reminder.replied_at).isoformat() if reminder.replied_at else None)}


def tomorrow(session: Session, now: datetime) -> dict:
    """Tomorrow's appointments for the desk: time, shop, the driver's answer, and how to call them.

    Bookings that got no reminder are on the list and marked as such, because a driver arriving without
    a reminder is exactly the visit the desk should expect to be surprised by.
    """
    now = _as_utc(now)
    local_today = _desk(now).date()
    first = local_today + timedelta(days=1)
    starts = datetime.combine(first, time(0, 0), tzinfo=DESK_TZ).astimezone(timezone.utc)
    ends = datetime.combine(first + timedelta(days=1), time(0, 0),
                            tzinfo=DESK_TZ).astimezone(timezone.utc)
    rows = session.execute(
        select(Quote, Lead, Shop, City)
        .join(Lead, Quote.lead_id == Lead.id)
        .join(Shop, Quote.shop_id == Shop.id)
        .join(City, Shop.city_id == City.id)
        .where(Quote.appointment_at >= starts, Quote.appointment_at < ends,
               Quote.status == "accepted")
        .order_by(Quote.appointment_at)
    ).all()
    if not rows:
        return {"date": first.isoformat(), "appointments": []}
    reminders = {r.quote_id: r for r in session.scalars(
        select(AppointmentReminder).where(
            AppointmentReminder.quote_id.in_([q.id for q, *_ in rows])))}

    appointments = []
    for quote, lead, shop, city in rows:
        reminder = reminders.get(quote.id)
        local = _desk(quote.appointment_at)
        appointments.append({
            "quote_id": str(quote.id),
            "time": local.strftime("%H:%M"),
            "time_label": notifications.when_label(quote.appointment_at, DESK_TZ_NAME),
            "shop_name": shop.name,
            "city_name": city.name,
            "state": reply_state(reminder),
            "reminder_status": reminder.status if reminder else None,
            "skip_reason": reminder.skip_reason if reminder else None,
            "skip_reason_text": (SKIP_REASONS[reminder.skip_reason]
                                 if reminder and reminder.skip_reason in SKIP_REASONS else None),
            "reply": reminder.reply if reminder else None,
            "driver": (lead.first_name or "").strip() or None,
            "driver_phone": lead.phone or None,
            "driver_email": lead.email or None,
        })
    return {"date": first.isoformat(), "appointments": appointments}
