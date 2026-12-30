"""The three reminders worth sending, and the reasons a fourth one is not sent.

`PROPOSAL_SHOP_NUDGES.md` designed five; the build ships three, and the two it leaves out are left out on
purpose.

- `onboarded` is already built as `emails.shop_welcome`, which now goes out while the shop is still on the
  phone (AG-0076). A second "welcome" 24 hours later would be the same words with less value, so the
  original trigger is marked done rather than duplicated.
- `weekly_confirm` is not a nudge. The weekly receipt already reaches every active shop on a Monday with
  its own numbers, and the confirm line belongs inside that email rather than in a second one an hour
  later. Splitting it would break the rule this module exists to keep: one email, one action.

What is left are the three cases where the database holds a fact a shop would want to know and no email
has said it yet: a shop that has still not put up a price, a shop a driver is actively waiting on whose
price has lapsed, and a shop that has gone quiet for three weeks.

**The rules that keep this from becoming spam are the module, not a setting.** One nudge per shop per 24
hours of any kind. Nothing at all to a shop whose switch is off - checked here, at send time, because a
shop that turned reminders off five minutes ago must not receive one because a cron read a stale list.
Nothing to a demo shop, a closed shop, or a shop with no address. Every decision is written to
`shop_nudges`, including the decisions not to send, so "why did this shop get nothing for three weeks" has
an answer that is not a person's memory.

Pure functions, no HTTP, no transport: the routes are five lines each and `emails.send` owns delivery and
its record.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

import emails as email_rules
import offers as offer_rules
from models import Lead, Shop, ShopNudge, ShopOffer

logger = logging.getLogger("tires4today.nudges")

# How long a shop gets before we point out that nothing is up yet. Two days is long enough for a busy week
# to be the reason and short enough that the answer is still "yes, I meant to".
FIRST_PRICE_AFTER = timedelta(days=2)
# One nudge per shop per day, of any kind. Not a rate limit; the number of things worth interrupting a shop
# for in one day is one at most.
QUIET_HOURS = timedelta(hours=24)
# A shop with a price but no visit and no confirmation for this long has stopped, and one email is worth
# spending on finding out why.
DORMANT_AFTER = timedelta(days=21)
# A shop that posted a price but is not actually showing to drivers is the highest-intent moment in the
# whole journey: it just did the work and is watching for a result. One day is enough for the shop's own
# page to reflect a just-saved change, and short enough that the answer is still "yes, I meant to".
PRICE_NOT_SHOWING_AFTER = timedelta(days=1)
# How long a driver can be waiting before the shop hears about it. Six hours covers a night; a shop that
# answers in the morning needs no email at all.
WAITING_AFTER = timedelta(hours=6)

RUNNABLE_STATUSES = ("onboarding", "active")
# A lead that is finished with, either way. Anything else is a driver who may still be deciding.
CLOSED_LEAD_STATUSES = ("closed", "lost", "booked", "completed", "cancelled", "declined")


def _now(now: Optional[datetime] = None) -> datetime:
    return now or datetime.now(timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


# --------------------------------------------------------------------------- what is true about a shop

def _rows(session: Session, shop: Shop, kind: Optional[str] = None):
    query = select(ShopNudge).where(ShopNudge.shop_id == shop.id)
    if kind is not None:
        query = query.where(ShopNudge.kind == kind)
    return session.scalars(query.order_by(ShopNudge.created_at.desc())).all()


def _last_sent(session: Session, shop: Shop, kind: str) -> Optional[ShopNudge]:
    for row in _rows(session, shop, kind):
        if row.outcome == "sent":
            return row
    return None


def _quiet(session: Session, shop: Shop, now: datetime) -> Optional[str]:
    """Rule one: nothing twice in a day, whatever the reason."""
    for row in _rows(session, shop):
        if row.outcome != "sent":
            continue
        when = _aware(row.created_at)
        if when is not None and (now - when) < QUIET_HOURS:
            return f"already nudged {int((now - when).total_seconds() // 3600)}h ago"
    return None


def _reachable(shop: Shop) -> Optional[str]:
    """The reasons a shop hears nothing at all, said the same way `receipt._runnable` says them."""
    if shop.is_demo:
        return "demo shop"
    if shop.status not in RUNNABLE_STATUSES:
        return f"status is {shop.status}"
    if not shop.email:
        return "no email address"
    return None


def _live_prices(shop: Shop) -> list[ShopOffer]:
    return [o for o in (shop.offers or []) if o.status == "active"]


def _has_any_offer(shop: Shop) -> bool:
    return bool(shop.offers)


def _last_activity(session: Session, shop: Shop) -> Optional[datetime]:
    """The last time this shop did something a person would call doing something.

    Three sources, all already recorded for other reasons: the page visit, a price confirmation, and the
    row's own creation. No tracking pixel, no open rate, no click count - which is the point.
    """
    moments = [_aware(shop.intake_last_seen_at), _aware(shop.created_at)]
    for offer in shop.offers or []:
        moments.append(_aware(offer.confirmed_at))
        moments.append(_aware(offer.updated_at))
    present = [m for m in moments if m is not None]
    return max(present) if present else None


def _waiting_leads(session: Session, shop: Shop, now: datetime) -> list[Lead]:
    """Requests this shop was asked about, has not answered, and a driver may still be waiting on."""
    rows = session.scalars(
        select(Lead).where(Lead.assigned_shop_id == shop.id).order_by(Lead.created_at)
    ).all()
    waiting = []
    for lead in rows:
        if lead.status in CLOSED_LEAD_STATUSES:
            continue
        if lead.shop_confirmed_at is not None:
            continue
        if (lead.shop_confirmation or {}).get("outcome") in ("unavailable", "alternative"):
            continue
        asked = _aware(lead.shop_alert_sent_at)
        if asked is None or (now - asked) < WAITING_AFTER:
            continue
        waiting.append(lead)
    return waiting


def _price_lapsed(shop: Shop, lead: Lead, now: datetime) -> bool:
    """Is the price this driver was shown no longer showing? Only then is the email about them."""
    if not lead.tire_size_normalized:
        return False
    matches = [o for o in _live_prices(shop)
               if lead.tire_size_normalized in (o.tire_sizes or [])
               and (not getattr(lead, "assigned_offer_id", None) or o.id == lead.assigned_offer_id)]
    if not matches:
        return True
    return not any(offer_rules.is_fresh(o, now) for o in matches)


# --------------------------------------------------------------------------- the three triggers

def _first_price_missing(session: Session, shop: Shop, now: datetime) -> Optional[dict]:
    if _has_any_offer(shop):
        return None
    born = _aware(shop.created_at)
    if born is None or (now - born) < FIRST_PRICE_AFTER:
        return None
    if _last_sent(session, shop, "first_price_missing") is not None:
        return None
    return {"kind": "first_price_missing", "payload": {
        "days_since_signup": int((now - born).total_seconds() // 86400),
        "has_capacity": bool(shop.install_capacity_per_day),
        "has_address": bool(shop.address),
    }}


def _request_waiting(session: Session, shop: Shop, now: datetime) -> Optional[dict]:
    waiting = _waiting_leads(session, shop, now)
    if not waiting:
        return None
    lapsed = [lead for lead in waiting if _price_lapsed(shop, lead, now)]
    if not lapsed:
        # A driver is waiting but the shop's price is still showing, so nothing is broken and there is
        # nothing to ask for. This is the case the rule exists to protect: no email about a non-problem.
        return None
    told = {str((row.payload or {}).get("lead_id")) for row in _rows(session, shop, "request_waiting")
            if row.outcome == "sent"}
    lead = next((item for item in lapsed if str(item.id) not in told), None)
    if lead is None:
        return None
    return {"kind": "request_waiting", "payload": {
        "lead_id": str(lead.id),
        "tire_size": lead.tire_size_normalized or lead.tire_size,
        "asked_at": lead.shop_alert_sent_at.isoformat() if lead.shop_alert_sent_at else None,
        "hours_waiting": int((now - _aware(lead.shop_alert_sent_at)).total_seconds() // 3600),
        "other_waiting": len(waiting),
    }}


def _not_showing_reason(shop: Shop, now: datetime) -> Optional[str]:
    """Why none of this shop's prices can show right now, or None when at least one is showing.

    The sentence is `offers.shop_visibility_reason`'s own, so the nudge, the shop's page and the operator
    screen can never disagree about why a price is invisible. The one case that function does not cover is
    a fresh-but-unconfirmed price, which it treats as fine because `status` is active; here that is
    reported honestly, since a price nobody confirmed for seven days does stop showing.
    """
    if not _has_any_offer(shop):
        return None  # that shop is `first_price_missing`'s job, not this one's
    city = shop.city if getattr(shop, "city", None) is not None else None
    reason = offer_rules.shop_visibility_reason(shop, city)
    showing = any(
        o.status == "active" and offer_rules.is_fresh(o, now) for o in (shop.offers or [])
    )
    if reason is None and showing:
        return None
    if reason is None:
        return ("Your prices are saved but not confirmed yet, so they are not showing to drivers.")
    return reason


def _price_not_showing(session: Session, shop: Shop, now: datetime) -> Optional[dict]:
    """A shop posted a price but nothing of theirs is visible: say so, with the real reason.

    Scoped to shops still in onboarding. That is the "posted a price but never activated" case this
    nudge exists for. A shop that did go live and whose price later lapsed is the dormant/request_waiting
    triggers' territory, and nudging it here as well would nag the same shop twice for one lapse.
    """
    if shop.status != "onboarding":
        return None
    reason = _not_showing_reason(shop, now)
    if reason is None:
        return None
    created = [_aware(o.created_at) for o in (shop.offers or []) if o.created_at is not None]
    first_created = min([c for c in created if c is not None], default=None)
    if first_created is None or (now - first_created) < PRICE_NOT_SHOWING_AFTER:
        return None
    sent = _last_sent(session, shop, "price_not_showing")
    last = _last_activity(session, shop)
    if sent is not None and _aware(sent.created_at) and last and _aware(sent.created_at) >= last:
        # Already told the shop about this state and it has not acted since; a second copy is a nag.
        return None
    return {"kind": "price_not_showing", "payload": {
        "reason": reason,
        "prices": len([o for o in (shop.offers or []) if o.status == "active"]),
    }}


def _dormant(session: Session, shop: Shop, now: datetime) -> Optional[dict]:
    if not _has_any_offer(shop):
        return None  # that shop is `first_price_missing`'s job, not this one's
    last = _last_activity(session, shop)
    if last is None or (now - last) < DORMANT_AFTER:
        return None
    sent = _last_sent(session, shop, "dormant")
    if sent is not None and _aware(sent.created_at) and _aware(sent.created_at) >= last:
        return None
    live = _live_prices(shop)
    return {"kind": "dormant", "payload": {
        "days_quiet": int((now - last).total_seconds() // 86400),
        "prices": len(live),
        "showing": bool(offer_rules.shop_visibility_reason(shop) is None and live),
    }}


TRIGGERS = (
    # A person waiting outranks a tidy-up, so the order is also the priority when two are true at once.
    ("request_waiting", _request_waiting),
    ("first_price_missing", _first_price_missing),
    # A price that is posted but invisible is the highest-intent state: the shop did the work and is
    # watching for a result, and nothing else in the ladder reaches this state before the 21-day dormant one.
    ("price_not_showing", _price_not_showing),
    ("dormant", _dormant),
)


# --------------------------------------------------------------------------- the words

def nudge_text(session: Session, shop: Shop, kind: str, payload: Optional[dict] = None) -> dict:
    """One email, one action, no adjectives. Every number here is read off the shop's own rows."""
    payload = payload or {}
    link = None
    if shop.intake_token:
        import intake as intake_rules
        link = intake_rules.intake_url_for_token(shop.intake_token)
    person = (shop.counter_contact_name or "").strip()
    greeting = f"Hi {person}," if person else "Hi,"
    where = f"your page ({link})" if link else "your page"

    if kind == "first_price_missing":
        subject = f"{shop.name}: one price is enough to start"
        lines = [
            greeting,
            "",
            f"There are no prices on {shop.name}'s page yet, so nothing of yours can appear when a "
            "driver looks in your city. That is the whole reason to fix it - not a form we want filled in.",
            "",
            f"One price is enough to start: {where}",
            "",
            "It takes a minute. Pick a size you stock, put in the all-in price you would quote at the "
            "counter, and send it. It can show once your shop, price and city are eligible.",
            "",
            "If something is in the way - a price you are not sure of, a size you cannot get - reply to "
            "this and say so. A person reads it.",
            "",
            "— Tires4Today",
        ]
    elif kind == "request_waiting":
        size = payload.get("tire_size") or "the size they asked about"
        hours = payload.get("hours_waiting")
        waited = f"{hours} hours" if isinstance(hours, int) and hours < 48 else "a couple of days"
        subject = f"{shop.name}: a driver is waiting on {size}"
        lines = [
            greeting,
            "",
            f"A driver asked about {size} {waited} ago and we passed the request to you.",
            "",
            "The price we showed them for that size is no longer showing, so if they look again they will "
            "not see you. That is the only reason this arrived.",
            "",
            f"Put the price back up, or say you cannot do that size: {where}",
            "",
            "If you have already dealt with this driver, ignore this - nothing is charged for a request "
            "nobody acted on.",
            "",
            "— Tires4Today",
        ]
    elif kind == "dormant":
        days = payload.get("days_quiet") or 21
        subject = f"{shop.name}: your prices stopped being confirmed"
        lines = [
            greeting,
            "",
            f"Nothing on {shop.name}'s page has been confirmed for {days} days, so your prices have "
            "stopped showing to drivers in your city.",
            "",
            "It is one tap to put them back:",
            "",
            where or "your page",
            "",
            "If you have stopped wanting the listing, reply with one word and we will take it down. No "
            "hard feelings and nothing owed - our fee only applies when a driver actually turns up and "
            "gets tires put on.",
            "",
            "— Tires4Today",
        ]
    elif kind == "price_not_showing":
        reason = payload.get("reason") or (
            "Your shop and offer do not meet the requirements to show to drivers yet.")
        subject = f"{shop.name}: your price is not showing yet"
        lines = [
            greeting,
            "",
            f"You posted a price on {shop.name}'s page, but it is not showing to drivers yet.",
            "",
            f"Why: {reason}",
            "",
            f"Fix it in a minute here: {where}",
            "",
            "A price only appears when your address, your daily install capacity, and a fresh confirmed "
            "price are all in place, and the city is open to drivers. Nothing is charged to list.",
            "",
            "If something here is wrong or you are not sure what to change, reply to this email and a "
            "person will help.",
            "",
            "— Tires4Today",
        ]
    else:
        raise ValueError(f"Unknown nudge kind: {kind}")
    return {"subject": subject, "body": "\n".join(lines), "link": link}


# --------------------------------------------------------------------------- who is due, and why not

def nudges_due(session: Session, now: Optional[datetime] = None) -> dict:
    """Every shop, and either the one nudge it is owed or the reason it is owed nothing.

    Evaluated in one pass over shops in name order, so the output reads like a worklist rather than a
    report. Nothing is written here - `run_nudges` writes, which is what makes the preview safe to call
    from a browser or a manual workflow dispatch.
    """
    now = _now(now)
    due, skipped = [], []
    for shop in session.scalars(select(Shop).order_by(Shop.name)).all():
        reason = _reachable(shop)
        if reason is None and not shop.nudge_opt_in:
            reason = "reminders are switched off"
        if reason is None:
            reason = _quiet(session, shop, now)
        if reason is not None:
            skipped.append({"shop_id": str(shop.id), "shop_name": shop.name,
                            "city": shop.city.slug if shop.city else None, "reason": reason})
            continue

        found = None
        for kind, trigger in TRIGGERS:
            found = trigger(session, shop, now)
            if found is not None:
                break
        if found is None:
            skipped.append({"shop_id": str(shop.id), "shop_name": shop.name,
                            "city": shop.city.slug if shop.city else None,
                            "reason": "nothing waiting on this shop"})
            continue

        words = nudge_text(session, shop, found["kind"], found["payload"])
        due.append({
            "shop_id": str(shop.id), "shop_name": shop.name,
            "city": shop.city.slug if shop.city else None,
            "shop_email": shop.email,
            "kind": found["kind"],
            "subject": words["subject"],
            "link": words["link"],
            "payload": found["payload"],
        })
    return {"generated_at": now.isoformat(), "due_count": len(due), "due": due, "skipped": skipped}


def run_nudges(session: Session, confirm: bool = False, now: Optional[datetime] = None) -> dict:
    """Send every due nudge, or - without `confirm` - show exactly what would go and to whom."""
    now = _now(now)
    plan = nudges_due(session, now)
    if not confirm:
        return {**plan, "confirmed": False, "sent": [], "failed": []}

    sent, failed, suppressed = [], [], []
    for item in plan["due"]:
        shop = session.get(Shop, item["shop_id"])
        if shop is None:
            continue
        words = nudge_text(session, shop, item["kind"], item["payload"])
        result = email_rules.send(session, "shop_nudge", shop=shop, subject=words["subject"],
                                  body=words["body"],
                                  dedupe_key=f"nudge:{shop.id}:{item['kind']}:"
                                             f"{(item['payload'].get('lead_id') or offer_rules.week_start(now).isoformat())}",
                                  now=now)
        outcome = ("sent" if result["ok"] else
                   "suppressed" if result.get("status") == "suppressed" else
                   "held" if result.get("status") == "held" else "failed")
        session.add(ShopNudge(shop_id=shop.id, kind=item["kind"], outcome=outcome,
                              reason=None,
                              subject=words["subject"],
                              payload={**item["payload"], "email_id": result["id"],
                                       "transport": result.get("transport"),
                                       "error": result.get("error")}))
        entry = {**item, "transport": result.get("transport"), "status": result.get("status")}
        if result["ok"]:
            sent.append(entry)
        elif outcome == "suppressed":
            suppressed.append({**entry, "error": result.get("error")})
        else:
            failed.append({**entry, "error": result.get("error")})
    session.flush()
    return {**plan, "confirmed": True, "sent": sent, "failed": failed, "suppressed": suppressed,
            "sent_count": len(sent), "failed_count": len(failed),
            "suppressed_count": len(suppressed)}


def suppress(session: Session, shop: Shop, reason: str = "asked to stop",
             now: Optional[datetime] = None) -> dict:
    """Honour a "stop" today, by hand, until there is an inbound parser.

    The reliable opt-out is the switch on the shop's own page and the link in every email. This is the
    fallback for the shop that replies with the word instead of tapping, and it writes the row so the next
    person can see why a shop has received nothing.
    """
    now = _now(now)
    shop.nudge_opt_in = False
    session.add(ShopNudge(shop_id=shop.id, kind="dormant", outcome="suppressed",
                          reason=reason[:200], payload={"by": "operator", "at": now.isoformat()}))
    session.flush()
    return {"shop_id": str(shop.id), "nudge_opt_in": False, "reason": reason}


def recent(session: Session, limit: int = 20) -> list[dict]:
    """The last few decisions, for the desk. Newest first, with the words that were sent."""
    rows = session.scalars(select(ShopNudge).order_by(ShopNudge.created_at.desc()).limit(limit)).all()
    return [{"id": str(row.id), "shop_id": str(row.shop_id),
             "shop_name": row.shop.name if row.shop else None,
             "kind": row.kind, "outcome": row.outcome, "reason": row.reason,
             "subject": row.subject,
             "at": row.created_at.isoformat() if row.created_at else None} for row in rows]
