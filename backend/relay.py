"""The operator's desk: one ordered list of what needs a person, per city.

Why this exists
---------------
Without it the operator's day is a search problem: open the leads, guess which one is oldest, guess
which shop to ask, remember which shop has not had a turn. At three shops in one city that is
tolerable; at three hundred it is the job, and it is the job that decides whether a shop renews.

So the queue is the product. It answers, in order:

1. **Which request to work next** - oldest first, but an exact match on a stocked size jumps the line,
   because that is the one that converts in one message.
2. **Which shop to ask** - the roadmap ranking (the shop the driver came from, then the shop whose
   offer was picked, then cheapest), with one correction: among equally good shops, the one that has
   been asked least recently in this city goes first. That is how several shops get a turn without
   anyone remembering to take turns.
3. **Who to chase** - a shop that was asked and has gone quiet, and a shop whose prices are about to
   fall off the site because nobody confirmed them this week.

Everything here is read-only. Asking a shop is still `routing.assign` plus `routing.send_alert`, and
that is deliberate: the queue proposes, the operator acts, and every action leaves the same audit
trail it did before.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

import intake
import routing
import shop_clock
from models import City, DriverFollowup, Install, Lead, LeadEvent, Quote, Shop, ShopOffer

# When a silent shop is worth a call is no longer a wall-clock number here: the mark is 90 desk
# minutes on a weekday and 45 on a Saturday, and it lives in `shop_clock` so the desk, the tests and
# the plan all read the same rule.

# After four hours with no shop reply, surface backup partners so the desk can rescue the driver in one click.
ESCALATE_AFTER_MINUTES = 240

# How far back "given a turn" looks. A week is the price week, so the rotation resets with the prices.
ROTATION_DAYS = 7

URGENCY_ORDER = {"today": 0, "tomorrow": 1, "this_week": 2, "next_week": 3, "flexible": 4}

# A lead that is finished with, for the purposes of "is there work to do". A recheck on a booked or lost
# lead is not work, and neither is a "gone" on one.
CLOSED_STATUSES = ("booked", "completed", "lost")

# How many alternatives a "gone" answer is worth putting in front of a person. Three is what fits on a
# desk card and what a driver can be offered in one message; more is a search, which is what the funnel
# already was.
GONE_ALTERNATIVES = 3

MAX_ITEMS = 100


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _reference(lead: Lead) -> str:
    return str(lead.id)[:8].upper()


def _minutes(moment: Optional[datetime], now: datetime) -> Optional[int]:
    if moment is None:
        return None
    return max(0, int((now - moment).total_seconds() // 60))


def _aware(value) -> Optional[datetime]:
    """A timestamp as a timezone-aware datetime, from a column or from a JSON payload.

    `shop_confirmation` is JSON, so its `recorded_at` comes back as a string. Both shapes reach the
    lists below and both mean the same moment, so the tolerance lives here rather than at every use.
    """
    if value is None:
        return None
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            return None
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def recent_turns(session: Session, city_id=None, now: Optional[datetime] = None) -> dict:
    """How many leads each shop (in this city, or across all cities) has been asked to answer in the last week.

    Counted from the leads themselves rather than the event log: one query, no JSON parsing, and it
    cannot drift from what the operator sees.
    """
    now = now or _now()
    since = now - timedelta(days=ROTATION_DAYS)
    stmt = (
        select(Lead.assigned_shop_id, func.count(Lead.id))
        .where(Lead.assigned_shop_id.is_not(None), Lead.created_at >= since)
    )
    if city_id is not None:
        stmt = stmt.where(Lead.requested_city_id == city_id)
    rows = session.execute(stmt.group_by(Lead.assigned_shop_id)).all()
    # Keyed by string because that is how `routing.candidates` reports a shop, and a UUID that does
    # not compare equal to its own string is the kind of bug that silently disables fairness.
    return {str(shop_id): count for shop_id, count in rows}


def _rank(pool: dict, lead: Lead, turns: dict) -> list[dict]:
    """Exact matches first, then the shop that has had fewest turns, then price.

    `routing.candidates` already sorts by the roadmap priority. This re-sorts within it because the
    operator's question is "who has not had a go", and a shop that never gets asked stops answering.
    """
    rows = pool.get("matches") or []
    if not rows:
        return []

    def key(candidate: dict) -> tuple:
        linked = 0 if lead.shop_link_shop_id and candidate["shop_id"] == str(lead.shop_link_shop_id) else 1
        selected = 0 if lead.selected_offer_id and candidate["offer_id"] == str(lead.selected_offer_id) else 1
        full_today = 1 if candidate.get("at_capacity_today") else 0
        return (linked, selected, full_today, turns.get(candidate["shop_id"], 0), candidate["price_all_in_cents"])

    ordered = sorted(rows, key=key)
    for index, candidate in enumerate(ordered):
        candidate["turn_count"] = turns.get(candidate["shop_id"], 0)
        candidate["first_choice"] = index == 0
    return ordered


def _rank_backups(pool: dict, turns: dict, exclude_shop_id: str) -> tuple[list[dict], bool]:
    """Order backup shops for gone/alternative/chase rescue: open bays first, fewest weekly turns, then price."""
    matches = [c for c in pool.get("matches", []) if c["shop_id"] != exclude_shop_id]
    near = [c for c in pool.get("near_misses", []) if c["shop_id"] != exclude_shop_id]
    source = matches or near
    ordered = sorted(
        source,
        key=lambda c: (
            1 if c.get("at_capacity_today") else 0,
            turns.get(c["shop_id"], 0),
            c["price_all_in_cents"],
        ),
    )
    out = []
    for candidate in ordered[:GONE_ALTERNATIVES]:
        row = dict(candidate)
        row["turn_count"] = turns.get(candidate["shop_id"], 0)
        out.append(row)
    return out, bool(matches)


def _lead_brief(lead: Lead, city_name: Optional[str], pool: dict, ordered: list[dict],
                now: datetime) -> dict:
    best = ordered[0] if ordered else None
    options = [
        {
            "shop_id": candidate["shop_id"],
            "shop_name": candidate["shop_name"],
            "price_all_in_cents": candidate["price_all_in_cents"],
            "offer_id": candidate["offer_id"],
            "package_label": candidate["package_label"],
            "brand": candidate["brand"],
            "turn_count": candidate["turn_count"],
            "first_choice": candidate["first_choice"],
            "booked_today": candidate.get("booked_today", 0),
            "install_capacity_per_day": candidate.get("install_capacity_per_day", 0),
            "at_capacity_today": bool(candidate.get("at_capacity_today")),
        }
        for candidate in ordered[:3]
    ]
    return {
        "lead_id": str(lead.id),
        "reference": _reference(lead),
        "city": city_name,
        "need": lead.need_type,
        "need_label": pool.get("need_label"),
        "tire_size": pool.get("tire_size") or lead.tire_size,
        "urgency": lead.urgency,
        "urgency_label": routing.URGENCY_LABELS.get(lead.urgency or "", None),
        "budget": lead.budget,
        "budget_label": routing.BUDGET_LABELS.get(lead.budget or "", None),
        "contact_method": lead.preferred_contact_method,
        "age_minutes": _minutes(lead.created_at, now),
        "asked_before": bool(lead.shop_alert_sent_at),
        "asked_at": lead.shop_alert_sent_at.isoformat() if lead.shop_alert_sent_at else None,
        "why_now": ("an agreed offer matches this size exactly" if best
                    else pool.get("reason") or "no agreed offer matches yet"),
        "recommended": options[0] if options else None,
        "options": options,
        "shop_count": len(ordered),
    }


def _waiting(session: Session, city: Optional[City], now: datetime,
             include_demo: bool = True) -> tuple[list, list]:
    """Leads nobody has been asked about, and leads where no agreed offer can answer."""
    q = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.status == "new", Lead.assigned_shop_id.is_(None))
        .order_by(Lead.created_at)
        .limit(MAX_ITEMS)
    )
    if city is not None:
        q = q.where(Lead.requested_city_id == city.id)
    if not include_demo:
        q = q.where(Lead.is_demo.is_(False))
    leads = list(session.scalars(q).unique().all())

    turns = recent_turns(session, city.id if city is not None else None, now)
    workable, blocked = [], []
    for lead in leads:
        pool = routing.candidates(session, lead)
        ordered = _rank(pool, lead, turns)
        brief = _lead_brief(lead, lead.requested_city.name if lead.requested_city else None,
                            pool, ordered, now)
        brief["recommended"] = brief["options"][0] if brief["options"] else None
        (workable if ordered else blocked).append(brief)

    # Oldest first, but a request that can be answered in one message jumps ahead of an older one that
    # cannot: the operator's minutes convert better on the ones with a shop to ask.
    workable.sort(key=lambda item: (
        URGENCY_ORDER.get(item["urgency"] or "", 5), -(item["age_minutes"] or 0)))
    blocked.sort(key=lambda item: -(item["age_minutes"] or 0))
    return workable, blocked


def _recheck(session: Session, city: Optional[City], now: datetime,
             include_demo: bool = True) -> list[dict]:
    """Drivers who asked us to make a price true again, and nobody has answered them yet.

    The quote page offers this tap once a price is more than a day old: the driver is telling us they
    are still interested and that the number we sent is no longer trustworthy. That is the warmest
    signal in the funnel and, until this existed, it landed in a column nobody read - the email went
    out and the request had nowhere to live.

    "Answered" means one of three things happened after the request: the shop confirmed again, a fresh
    quote went out, or the driver accepted. Anything else is still open and sorts above everything.
    """
    q = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.recheck_requested_at.is_not(None), Lead.status.notin_(CLOSED_STATUSES))
        .order_by(Lead.recheck_requested_at)
        .limit(MAX_ITEMS)
    )
    if city is not None:
        q = q.where(Lead.requested_city_id == city.id)
    if not include_demo:
        q = q.where(Lead.is_demo.is_(False))
    leads = list(session.scalars(q).unique().all())
    if not leads:
        return []

    # One query for every quote these leads have, newest last, rather than one per lead.
    quotes: dict = {}
    for quote in session.scalars(
        select(Quote).where(Quote.lead_id.in_([lead.id for lead in leads]))
        .order_by(Quote.created_at)
    ).all():
        quotes[quote.lead_id] = quote

    shops = {}
    shop_ids = {lead.assigned_shop_id for lead in leads if lead.assigned_shop_id}
    if shop_ids:
        shops = {shop.id: shop for shop in session.scalars(select(Shop).where(Shop.id.in_(shop_ids)))}

    out = []
    for lead in leads:
        requested = _aware(lead.recheck_requested_at)
        confirmed = _aware(lead.shop_confirmed_at)
        quote = quotes.get(lead.id)
        sent = _aware(quote.sent_at) if quote is not None else None
        accepted = _aware(quote.accepted_at) if quote is not None else None
        if any(moment is not None and moment > requested for moment in (confirmed, sent, accepted)):
            continue  # answered: a fresh answer, a fresh quote, or an acceptance
        shop = shops.get(lead.assigned_shop_id)
        out.append({
            "lead_id": str(lead.id),
            "reference": _reference(lead),
            "city": lead.requested_city.name if lead.requested_city else None,
            "tire_size": lead.tire_size,
            "need": lead.need_type,
            "shop_id": str(shop.id) if shop else None,
            "shop_name": shop.name if shop else None,
            "shop_phone": shop.phone if shop else None,
            "price_all_in_cents": quote.price_all_in_cents if quote is not None else None,
            "quote_status": quote.status if quote is not None else None,
            "requested_at": requested.isoformat() if requested else None,
            # Counted from the request, not from the check: how long the driver has been waiting on us
            # is the number that decides whether we deserve the second chance they just offered.
            "waiting_minutes": _minutes(requested, now),
            "why_now": ("the driver asked for a fresh check and is still waiting"
                        if _minutes(requested, now) is not None else "fresh check requested"),
        })
    return out


def _gone(session: Session, city: Optional[City], now: datetime,
          include_demo: bool = True) -> list[dict]:
    """A shop said it cannot do this one, with what to offer instead.

    The shop's "gone" answer used to record the outcome and nothing else: the lead kept its assignment,
    the chase list kept asking a shop that had already said no, and the driver's confirmation email
    promised "the closest alternatives" that no code produced. `routing.candidates` already ranks every
    active offer in the city, so the alternatives existed - they were simply never attached to the
    answer. This attaches them, excluding the shop that said no, and takes the lead off the chase list.
    """
    q = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.assigned_shop_id.is_not(None), Lead.shop_confirmed_at.is_(None),
               Lead.status.in_(("new", "matched", "booked")),
               Lead.shop_confirmation["outcome"].astext == "unavailable")
        .order_by(case((Lead.status == "booked", 0), else_=1), Lead.created_at)
        .limit(MAX_ITEMS)
    )
    if city is not None:
        q = q.where(Lead.requested_city_id == city.id)
    if not include_demo:
        q = q.where(Lead.is_demo.is_(False))
    leads = list(session.scalars(q).unique().all())
    if not leads:
        return []

    shop_ids = {lead.assigned_shop_id for lead in leads}
    shops = {shop.id: shop for shop in session.scalars(select(Shop).where(Shop.id.in_(shop_ids)))}
    turns = recent_turns(session, city.id if city is not None else None, now)
    out = []
    for lead in leads:
        shop = shops.get(lead.assigned_shop_id)
        notice = session.scalar(select(DriverFollowup).where(
            DriverFollowup.lead_id == lead.id, DriverFollowup.shop_id == lead.assigned_shop_id
        ).order_by(DriverFollowup.created_at.desc(), DriverFollowup.id.desc()).limit(1))
        pool = routing.candidates(session, lead)
        said_no = str(lead.assigned_shop_id)
        # The shop that just said no is not an alternative. Exact matches first, then near misses,
        # ordered so open-bay partners with fewer weekly turns lead the rescue list.
        ranked, exact = _rank_backups(pool, turns, said_no)
        answered_at = _aware((lead.shop_confirmation or {}).get("recorded_at"))
        out.append({
            "lead_id": str(lead.id),
            "reference": _reference(lead),
            "city": lead.requested_city.name if lead.requested_city else None,
            "tire_size": pool.get("tire_size") or lead.tire_size,
            "need": lead.need_type,
            "need_label": pool.get("need_label"),
            "gone_shop_id": said_no,
            "gone_shop_name": shop.name if shop else None,
            "answer_note": (lead.shop_confirmation or {}).get("note"),
            "answered_at": answered_at.isoformat() if answered_at else None,
            "waiting_minutes": _minutes(answered_at, now),
            "alternatives": ranked,
            "exact": exact,
            "was_booked": lead.status == "booked",
            "manual_contact_needed": not bool(notice and notice.resolved_at is not None),
            "why_now": ("the shop said gone - offer the closest thing we can actually confirm"
                        if ranked else
                        "the shop said gone and nothing else is priced: this is a shop call"),
        })
    return sorted(out, key=lambda item: not item["was_booked"])


def _alternatives(session: Session, city: Optional[City], now: datetime,
                  include_demo: bool = True) -> list[dict]:
    """A shop offered a different set instead of the exact one asked about."""
    q = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.assigned_shop_id.is_not(None), Lead.shop_confirmed_at.is_(None),
               Lead.status.in_(("new", "matched")))
        .order_by(Lead.created_at)
    )
    if city is not None:
        q = q.where(Lead.requested_city_id == city.id)
    if not include_demo:
        q = q.where(Lead.is_demo.is_(False))
    matched = [lead for lead in session.scalars(q).unique().all()
               if (lead.shop_confirmation or {}).get("outcome") == "alternative"]
    # Filter first, then trim. The old order limited the query and filtered afterwards, so an
    # alternative beyond the first hundred assigned leads disappeared with nothing on the screen to
    # say a driver was waiting. Open unconfirmed leads are bounded by how many a desk can ask, not by
    # history, so the honest order costs nothing.
    truncated = len(matched) > MAX_ITEMS
    leads = matched[:MAX_ITEMS]
    if not leads:
        return [], truncated

    shop_ids = {lead.assigned_shop_id for lead in leads}
    shops = {shop.id: shop for shop in session.scalars(select(Shop).where(Shop.id.in_(shop_ids)))}
    turns = recent_turns(session, city.id if city is not None else None, now)
    out = []
    for lead in leads:
        shop = shops.get(lead.assigned_shop_id)
        pool = routing.candidates(session, lead)
        this_shop = str(lead.assigned_shop_id)
        ranked, _ = _rank_backups(pool, turns, this_shop)
        answered_at = _aware((lead.shop_confirmation or {}).get("recorded_at"))
        out.append({
            "lead_id": str(lead.id),
            "reference": _reference(lead),
            "city": lead.requested_city.name if lead.requested_city else None,
            "tire_size": pool.get("tire_size") or lead.tire_size,
            "need": lead.need_type,
            "need_label": pool.get("need_label"),
            "shop_id": this_shop,
            "shop_name": shop.name if shop else None,
            "answer_note": (lead.shop_confirmation or {}).get("note"),
            "answered_at": answered_at.isoformat() if answered_at else None,
            "waiting_minutes": _minutes(answered_at, now),
            "alternatives": ranked,
            "why_now": "the shop offered a different set - quote the option or assign another partner",
        })
    return out[:MAX_ITEMS], truncated


def _awaiting_shop(session: Session, city: Optional[City], now: datetime,
                   skip: set = frozenset(), include_demo: bool = True) -> list[dict]:
    """Asked, not answered. The chase list - and the reason a driver waits instead of leaving."""
    q = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.assigned_shop_id.is_not(None), Lead.shop_confirmed_at.is_(None),
               Lead.status.in_(("new", "matched")))
        .order_by(Lead.shop_alert_sent_at.asc().nulls_first(), Lead.created_at)
    )
    if city is not None:
        q = q.where(Lead.requested_city_id == city.id)
    if not include_demo:
        q = q.where(Lead.is_demo.is_(False))
    # A lead whose shop already answered "gone" or "alternative" is not waiting on anybody: it left
    # this list the moment the answer came in, which stops the desk chasing a shop that answered.
    waiting_on_shop = [
        lead for lead in session.scalars(q).unique().all()
        if lead.id not in skip
        and (lead.shop_confirmation or {}).get("outcome") not in ("unavailable", "alternative")
    ]
    # The answer filter runs before the hundred-row trim on purpose. Ordered by who was asked longest
    # ago, the first hundred assigned leads can be mostly answered ones, and limiting first let a
    # genuinely waiting driver fall off the chase list with nothing on the screen to show it.
    truncated = len(waiting_on_shop) > MAX_ITEMS
    leads = waiting_on_shop[:MAX_ITEMS]
    # One query for the shops rather than one per lead: at three hundred shops and a day of requests
    # that difference is the page loading or not.
    shop_ids = {lead.assigned_shop_id for lead in leads}
    shops = {shop.id: shop for shop in session.scalars(select(Shop).where(Shop.id.in_(shop_ids)))}
    turns = recent_turns(session, city.id if city is not None else None, now) if leads else {}
    out = []
    for lead in leads:
        shop = shops.get(lead.assigned_shop_id)
        asked_at = lead.shop_alert_sent_at
        waiting_minutes = _minutes(asked_at, now)
        # The clock that decides when to chase counts desk hours, not wall hours: a request asked at
        # 16:30 on Friday has been silent for an hour of counter time on Monday morning, not sixty.
        desk = shop_clock.desk_minutes(asked_at, now) if asked_at is not None else None
        chase_after = shop_clock.chase_after_minutes(asked_at) if asked_at is not None else None
        move_on_after = shop_clock.move_on_after_minutes(asked_at) if asked_at is not None else None
        is_chase = desk is not None and chase_after is not None and desk >= chase_after
        is_escalate = waiting_minutes is not None and waiting_minutes >= ESCALATE_AFTER_MINUTES
        move_on_due = desk is not None and move_on_after is not None and desk >= move_on_after
        alternatives = []
        next_shop_note = None
        if is_chase:
            pool = routing.candidates(session, lead)
            quiet_id = str(lead.assigned_shop_id)
            alternatives, _ = _rank_backups(pool, turns, quiet_id)
            if not alternatives:
                # Said plainly, because the operator's next question is "who else can I ask".
                next_shop_note = pool.get("reason") or (
                    "No other shop in this city holds a live price for this request, so there is "
                    "nobody else to ask. Record what this shop says, or find another shop first.")
        if is_escalate:
            why_now = "4h+ with no shop answer - call or reassign to a backup partner"
        elif is_chase:
            why_now = (f"quiet for {shop_clock.plain(desk)} of desk time - "
                       + ("ask the next shop" if move_on_due else "a call beats a second email"))
        elif desk is not None:
            why_now = (f"asked {shop_clock.plain(desk)} of desk time ago - "
                       "not worth a call yet")
        else:
            why_now = "assigned but never asked: send the request or record the call"
        out.append({
            "lead_id": str(lead.id),
            "reference": _reference(lead),
            "city": lead.requested_city.name if lead.requested_city else None,
            "shop_id": str(shop.id) if shop else None,
            "shop_name": shop.name if shop else None,
            "shop_phone": shop.phone if shop else None,
            "shop_email": shop.email if shop else None,
            "asked_at": lead.shop_alert_sent_at.isoformat() if lead.shop_alert_sent_at else None,
            "waiting_minutes": waiting_minutes,
            "desk_minutes": desk,
            "chase_after_minutes": chase_after,
            "move_on_after_minutes": move_on_after,
            "move_on_due": move_on_due,
            "chase": is_chase,
            "escalate": is_escalate,
            "alternatives": alternatives,
            "next_shop_note": next_shop_note,
            "tire_size": lead.tire_size,
            "need": lead.need_type,
            "why_now": why_now,
        })
    return out[:MAX_ITEMS], truncated


def _accepted_to_book(session: Session, city: Optional[City], now: datetime,
                      include_demo: bool = False) -> list[dict]:
    """Drivers who clicked Accept on their quote and are waiting for booking & Arrival Code release."""
    query = (
        select(Lead)
        .where(
            Lead.released_at.is_(None),
            Lead.status.notin_(("completed", "lost")),
        )
        .order_by(Lead.created_at.asc())
        .limit(MAX_ITEMS)
    )
    if not include_demo:
        query = query.where(Lead.is_demo.is_(False))
    if city is not None:
        query = query.where(Lead.requested_city_id == city.id)
    leads = list(session.scalars(query).all())
    if not leads:
        return []

    cities = {c.id: c.name for c in session.scalars(select(City)).all()}
    items: list[dict] = []
    for lead in leads:
        quote = session.scalar(
            select(Quote)
            .where(Quote.lead_id == lead.id, Quote.status == "accepted")
            .order_by(Quote.accepted_at.desc().nullslast(), Quote.created_at.desc())
            .limit(1)
        )
        if quote is None:
            continue
        shop = session.get(Shop, quote.shop_id) if quote.shop_id else None
        ev = session.scalar(
            select(LeadEvent)
            .where(LeadEvent.lead_id == lead.id, LeadEvent.event_type == "quote_accepted")
            .order_by(LeadEvent.created_at.desc())
            .limit(1)
        )
        timing_note = (ev.notes if ev and ev.notes else None) or (
            (ev.payload or {}).get("preferred_timing") if ev else None
        )
        accepted_at = _aware(quote.accepted_at) or _aware(quote.created_at)
        items.append({
            "lead_id": str(lead.id),
            "quote_id": str(quote.id),
            "reference": _reference(lead),
            "city": cities.get(lead.requested_city_id),
            "shop_id": str(shop.id) if shop else None,
            "shop_name": shop.name if shop else None,
            "tire_size": quote.tire_size or lead.tire_size_normalized or lead.tire_size,
            "brand": quote.brand,
            "price_all_in_cents": quote.price_all_in_cents,
            "appointment_at": _aware(quote.appointment_at).isoformat() if quote.appointment_at else None,
            "accepted_at": accepted_at.isoformat() if accepted_at else None,
            "waiting_minutes": _minutes(accepted_at, now),
            "timing_note": timing_note,
            "why_now": "driver accepted the quote and is waiting for the shop address & Arrival Code",
        })
    items.sort(key=lambda item: -(item["waiting_minutes"] or 0))
    return items


def _phone_quotes_unsent(session: Session, city: Optional[City], now: datetime,
                         include_demo: bool = False) -> list[dict]:
    """Shop confirmed, but driver had no email (text/call) so auto-quote stayed as draft."""
    query = (
        select(Lead)
        .where(
            Lead.shop_confirmed_at.is_not(None),
            Lead.released_at.is_(None),
            Lead.status.notin_(("booked", "completed", "lost")),
        )
        .order_by(Lead.shop_confirmed_at.asc())
        .limit(MAX_ITEMS)
    )
    if not include_demo:
        query = query.where(Lead.is_demo.is_(False))
    if city is not None:
        query = query.where(Lead.requested_city_id == city.id)
    leads = list(session.scalars(query).all())
    if not leads:
        return []

    cities = {c.id: c.name for c in session.scalars(select(City)).all()}
    items: list[dict] = []
    for lead in leads:
        quote = session.scalar(
            select(Quote)
            .where(Quote.lead_id == lead.id)
            .order_by(Quote.created_at.desc())
            .limit(1)
        )
        if quote is None or quote.status != "draft":
            continue
        shop = session.get(Shop, quote.shop_id) if quote.shop_id else None
        confirmed_at = _aware(lead.shop_confirmed_at)
        items.append({
            "lead_id": str(lead.id),
            "quote_id": str(quote.id),
            "reference": _reference(lead),
            "city": cities.get(lead.requested_city_id),
            "shop_id": str(shop.id) if shop else None,
            "shop_name": shop.name if shop else None,
            "tire_size": quote.tire_size or lead.tire_size_normalized or lead.tire_size,
            "price_all_in_cents": quote.price_all_in_cents,
            "contact_method": lead.preferred_contact_method,
            "confirmed_at": confirmed_at.isoformat() if confirmed_at else None,
            "waiting_minutes": _minutes(confirmed_at, now),
            "why_now": "shop confirmed, but driver has no email — send or copy quote link by text/phone",
        })
    items.sort(key=lambda item: -(item["waiting_minutes"] or 0))
    return items


def _visits_to_reconcile(session: Session, city: Optional[City], now: datetime,
                         include_demo: bool = False) -> list[dict]:
    """Past-due booked visits without a recorded install outcome, plus post-visit check-in flags."""
    query = (
        select(Lead)
        .where(
            Lead.released_at.is_not(None),
            Lead.status.in_(("booked", "completed", "lost")),
        )
        .order_by(Lead.released_at.asc())
        .limit(MAX_ITEMS)
    )
    if not include_demo:
        query = query.where(Lead.is_demo.is_(False))
    if city is not None:
        query = query.where(Lead.requested_city_id == city.id)
    leads = list(session.scalars(query).all())
    if not leads:
        return []

    cities = {c.id: c.name for c in session.scalars(select(City)).all()}
    installed_ids = set(
        session.scalars(
            select(Install.lead_id).where(Install.lead_id.in_([l.id for l in leads]))
        ).all()
    )
    overdue_cutoff = now - timedelta(hours=12)
    items: list[dict] = []
    for lead in leads:
        quote = session.scalar(
            select(Quote)
            .where(Quote.lead_id == lead.id)
            .order_by(Quote.accepted_at.desc().nullslast(), Quote.created_at.desc())
            .limit(1)
        )
        appt = _aware(quote.appointment_at) if quote and quote.appointment_at else None
        released_at = _aware(lead.released_at)
        ref_dt = appt or (released_at + timedelta(hours=24) if released_at else None)
        has_install = lead.id in installed_ids
        checkin = (lead.checkin_response or "").strip().lower()
        discrepancy = (
            (checkin in ("installed_as_quoted", "price_changed") and lead.status in ("booked", "lost"))
            or checkin == "price_changed"
        )
        past_due_unrecorded = (
            lead.status == "booked"
            and not has_install
            and ref_dt is not None
            and ref_dt <= overdue_cutoff
        )
        if not (discrepancy or past_due_unrecorded):
            continue
        shop = session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None
        hours_overdue = int((now - ref_dt).total_seconds() // 3600) if ref_dt and ref_dt < now else 0
        items.append({
            "lead_id": str(lead.id),
            "reference": _reference(lead),
            "arrival_reference": lead.arrival_reference,
            "city": cities.get(lead.requested_city_id),
            "shop_id": str(shop.id) if shop else None,
            "shop_name": shop.name if shop else None,
            "tire_size": (quote.tire_size if quote else None) or lead.tire_size_normalized or lead.tire_size,
            "price_all_in_cents": quote.price_all_in_cents if quote else None,
            "appointment_at": appt.isoformat() if appt else None,
            "hours_overdue": hours_overdue,
            "checkin_response": checkin or None,
            "checkin_note": lead.checkin_note,
            "discrepancy": discrepancy,
            "why_now": (
                "driver check-in flagged a price change or unreported install"
                if discrepancy
                else f"booked visit passed {hours_overdue}h ago — record Came or No-show"
            ),
        })
    items.sort(key=lambda item: (0 if item["discrepancy"] else 1, -(item["hours_overdue"] or 0)))
    return items


def _nudge(session: Session, city: Optional[City]) -> list[dict]:
    """Shops whose prices are about to leave the site. The other half of a weekly promise."""
    report = intake.freshness_report(session, city.slug if city is not None else None)
    return report.get("shops_to_nudge", [])


def queue(session: Session, city_slug: Optional[str] = None,
          include_demo: Optional[bool] = None) -> dict:
    """The whole desk in one response. `city_slug` empty means every city."""
    import settings

    show_demo = (not settings.is_production()) if include_demo is None else bool(include_demo)
    now = _now()
    city = session.scalar(select(City).where(City.slug == city_slug.lower())) if city_slug else None
    if city_slug and city is None:
        raise routing.RoutingError("That city is not in the directory.", 404)

    accepted_to_book = _accepted_to_book(session, city, now, include_demo=show_demo)
    phone_quotes = _phone_quotes_unsent(session, city, now, include_demo=show_demo)
    visits_to_reconcile = _visits_to_reconcile(session, city, now, include_demo=show_demo)
    waiting, blocked = _waiting(session, city, now, include_demo=show_demo)
    recheck = _recheck(session, city, now, include_demo=show_demo)
    gone = _gone(session, city, now, include_demo=show_demo)
    alternatives, alternatives_truncated = _alternatives(session, city, now, include_demo=show_demo)
    awaiting, awaiting_truncated = _awaiting_shop(
        session, city, now,
        skip={uuid.UUID(item["lead_id"]) for item in (gone + alternatives)},
        include_demo=show_demo)
    nudge = _nudge(session, city)

    chases = [item for item in awaiting if item["chase"]]
    escalations = [item for item in chases if item.get("escalate")]
    counts = {
        "accepted_to_book": len(accepted_to_book),
        "phone_quotes": len(phone_quotes),
        "visits_to_reconcile": len(visits_to_reconcile),
        "recheck": len(recheck),
        "gone": len(gone),
        "alternatives": len(alternatives),
        "waiting": len(waiting),
        "no_offer": len(blocked),
        "awaiting_shop": len(awaiting),
        "chase": len(chases),
        "escalate": len(escalations),
        "nudge": len(nudge),
    }
    # A count is only useful if it says whether it is the whole truth. These sections are trimmed to
    # MAX_ITEMS rows; `truncated` says the screen is showing the first hundred of something larger, so
    # the desk never reads "100 waiting" as "100 is all there is".
    truncated = {"alternatives": alternatives_truncated, "awaiting_shop": awaiting_truncated}

    def _human_wait(minutes: Optional[int]) -> str:
        if minutes is None:
            return ""
        if minutes < 60:
            return f"{minutes} minute{'s' if minutes != 1 else ''}"
        hours = minutes // 60
        if hours < 24:
            return f"{hours} hour{'s' if hours != 1 else ''}"
        days = hours // 24
        return f"{days} day{'s' if days != 1 else ''}"

    # An accepted quote waiting for its shop address & Arrival Code is the single hottest item on
    # the board; after that, a fresh check, overdue shop chases, and phone-only draft quotes.
    if gone and gone[0]["was_booked"]:
        first = gone[0]
        next_action = (f"Urgently contact the driver and shop for {first['reference']}: "
                       "the booked tires are no longer available.")
    elif accepted_to_book:
        first = accepted_to_book[0]
        waited = _human_wait(first["waiting_minutes"])
        next_action = (
            f"Book & release {first['reference']} at {first['shop_name'] or 'the shop'}"
            + (f" — driver accepted {waited} ago." if waited else " — driver accepted.")
        )
    elif recheck:
        first = recheck[0]
        waited = _human_wait(first["waiting_minutes"])
        next_action = (f"Re-check {first['reference']}"
                       + (f" at {first['tire_size']}" if first["tire_size"] else "")
                       + (f" for {first['shop_name']}" if first["shop_name"] else "")
                       + (f": the driver asked {waited} ago." if waited else "."))
    elif escalations:
        first = escalations[0]
        waited = _human_wait(first["waiting_minutes"])
        backup = first["alternatives"][0]["shop_name"] if first.get("alternatives") else None
        next_action = (
            f"Call {first['shop_name']} about {first['reference']} ({waited or '4+ hours'} overdue)"
            + (f" — or reassign to {backup}." if backup else " — or assign another partner.")
        )
    elif chases:
        waited = _human_wait(chases[0]["waiting_minutes"])
        next_action = (f"Call {chases[0]['shop_name']} about {chases[0]['reference']}: "
                       f"asked {waited or 'earlier'} ago and no answer.")
    elif phone_quotes:
        first = phone_quotes[0]
        next_action = (
            f"Send quote to {first['reference']} ({first['contact_method'] or 'phone'}-only): "
            f"{first['shop_name'] or 'shop'} confirmed."
        )
    elif waiting:
        first = waiting[0]
        shop = first["recommended"]["shop_name"] if first["recommended"] else None
        next_action = (f"Ask {shop} about {first['reference']}"
                       + (f" at {first['tire_size']}" if first["tire_size"] else "")
                       + "." if shop else f"Work {first['reference']}: no agreed offer to ask about.")
    elif gone:
        first = gone[0]
        alternative = first["alternatives"][0]["shop_name"] if first["alternatives"] else None
        next_action = (f"{first['gone_shop_name'] or 'The shop'} cannot do {first['reference']}"
                       + (f". Offer {alternative}." if alternative else ". Nothing else is priced - call a shop."))
    elif alternatives:
        first = alternatives[0]
        next_action = f"{first['shop_name'] or 'The shop'} offered a different set for {first['reference']}."
    elif visits_to_reconcile:
        first = visits_to_reconcile[0]
        next_action = (
            f"Reconcile {first['reference']} at {first['shop_name'] or 'the shop'}: {first['why_now']}."
        )
    elif awaiting:
        next_action = "Everything asked is still fresh. Nothing to chase yet."
    elif nudge:
        nudge_name = nudge[0].get("shop_name") or nudge[0].get("name") or "this shop"
        next_action = f"Send this week's link to {nudge_name} before its prices fall off the site."
    elif blocked:
        next_action = f"No shop can answer {blocked[0]['reference']} yet. This is the next shop call."
    else:
        next_action = "Nothing waiting. That is the whole point of the queue."

    return {
        "city": city.name if city is not None else "All cities",
        "city_slug": city.slug if city is not None else None,
        "include_demo": show_demo,
        "checked_at": now.isoformat(),
        "counts": counts,
        "shown_limit": MAX_ITEMS,
        "truncated": truncated,
        "next_action": next_action,
        "accepted_to_book": accepted_to_book,
        "phone_quotes": phone_quotes,
        "visits_to_reconcile": visits_to_reconcile,
        "recheck": recheck,
        "gone": gone,
        "alternatives": alternatives,
        "waiting": waiting,
        "no_offer": blocked,
        "awaiting_shop": awaiting,
        "nudge": nudge,
    }


def shop_ask_text(session: Session, lead: Lead, shop_id: Optional[str] = None) -> dict:
    """The message to send a shop, ready to paste into an email or read down a phone.

    Same words as `routing.shop_alert_text`, which is what actually gets emailed: one copy in the
    product means the shop hears the same thing however it reaches them.
    """
    shop = session.get(Shop, _uuid(shop_id)) if shop_id else (
        session.get(Shop, lead.assigned_shop_id) if lead.assigned_shop_id else None)
    if shop is None:
        raise routing.RoutingError("Choose the shop to ask.", 422)
    offer = routing._lead_offer(session, lead, shop)
    city = session.get(City, lead.requested_city_id)
    return {
        "lead_id": str(lead.id),
        "reference": _reference(lead),
        "shop_id": str(shop.id),
        "shop_name": shop.name,
        "shop_email": shop.email,
        "shop_phone": shop.phone,
        "subject": f"Can you still do this set? {lead.tire_size or routing.NEED_LABELS.get(lead.need_type, '')}".strip(),
        "text": routing.shop_alert_text(lead, shop, city.name if city else "", offer),
    }


def _uuid(value):
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        raise routing.RoutingError("That is not a shop id.", 422)
