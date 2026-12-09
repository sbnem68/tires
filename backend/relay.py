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

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

import intake
import routing
from models import City, Lead, Shop, ShopOffer

# A shop that has not answered in this long is worth a second nudge. Short enough that the driver is
# still deciding, long enough not to nag a counter that is serving somebody.
CHASE_AFTER_MINUTES = 90

# How far back "given a turn" looks. A week is the price week, so the rotation resets with the prices.
ROTATION_DAYS = 7

URGENCY_ORDER = {"today": 0, "tomorrow": 1, "this_week": 2, "next_week": 3, "flexible": 4}

MAX_ITEMS = 100


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _reference(lead: Lead) -> str:
    return str(lead.id)[:8].upper()


def _minutes(moment: Optional[datetime], now: datetime) -> Optional[int]:
    if moment is None:
        return None
    return max(0, int((now - moment).total_seconds() // 60))


def recent_turns(session: Session, city_id, now: Optional[datetime] = None) -> dict:
    """How many leads each shop in this city has been asked to answer in the last week.

    Counted from the leads themselves rather than the event log: one query, no JSON parsing, and it
    cannot drift from what the operator sees.
    """
    now = now or _now()
    since = now - timedelta(days=ROTATION_DAYS)
    rows = session.execute(
        select(Lead.assigned_shop_id, func.count(Lead.id))
        .where(Lead.requested_city_id == city_id, Lead.assigned_shop_id.is_not(None),
               Lead.created_at >= since)
        .group_by(Lead.assigned_shop_id)
    ).all()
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
        return (linked, selected, turns.get(candidate["shop_id"], 0), candidate["price_all_in_cents"])

    ordered = sorted(rows, key=key)
    for index, candidate in enumerate(ordered):
        candidate["turn_count"] = turns.get(candidate["shop_id"], 0)
        candidate["first_choice"] = index == 0
    return ordered


def _lead_brief(lead: Lead, city_name: Optional[str], pool: dict, ordered: list[dict],
                now: datetime) -> dict:
    best = ordered[0] if ordered else None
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
        "recommended": (None if best else None),
        "options": [
            {
                "shop_id": candidate["shop_id"],
                "shop_name": candidate["shop_name"],
                "price_all_in_cents": candidate["price_all_in_cents"],
                "offer_id": candidate["offer_id"],
                "package_label": candidate["package_label"],
                "brand": candidate["brand"],
                "turn_count": candidate["turn_count"],
                "first_choice": candidate["first_choice"],
            }
            for candidate in ordered[:3]
        ],
        "shop_count": len(ordered),
    }


def _waiting(session: Session, city: Optional[City], now: datetime) -> tuple[list, list]:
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
    leads = list(session.scalars(q).unique().all())

    turns = recent_turns(session, city.id, now) if city is not None else {}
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


def _awaiting_shop(session: Session, city: Optional[City], now: datetime) -> list[dict]:
    """Asked, not answered. The chase list - and the reason a driver waits instead of leaving."""
    q = (
        select(Lead)
        .options(joinedload(Lead.requested_city))
        .where(Lead.assigned_shop_id.is_not(None), Lead.shop_confirmed_at.is_(None),
               Lead.status.in_(("new", "matched")))
        .order_by(Lead.shop_alert_sent_at.asc().nulls_first(), Lead.created_at)
        .limit(MAX_ITEMS)
    )
    if city is not None:
        q = q.where(Lead.requested_city_id == city.id)
    leads = list(session.scalars(q).unique().all())
    # One query for the shops rather than one per lead: at three hundred shops and a day of requests
    # that difference is the page loading or not.
    shop_ids = {lead.assigned_shop_id for lead in leads}
    shops = {shop.id: shop for shop in session.scalars(select(Shop).where(Shop.id.in_(shop_ids)))}
    out = []
    for lead in leads:
        shop = shops.get(lead.assigned_shop_id)
        waiting_minutes = _minutes(lead.shop_alert_sent_at, now)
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
            "chase": waiting_minutes is not None and waiting_minutes >= CHASE_AFTER_MINUTES,
            "tire_size": lead.tire_size,
            "need": lead.need_type,
            "why_now": ("asked, no answer yet - a call beats a second email" if waiting_minutes is not None
                        else "assigned but never asked: send the request or record the call"),
        })
    return out


def _nudge(session: Session, city: Optional[City]) -> list[dict]:
    """Shops whose prices are about to leave the site. The other half of a weekly promise."""
    report = intake.freshness_report(session, city.slug if city is not None else None)
    return report.get("shops_to_nudge", [])


def queue(session: Session, city_slug: Optional[str] = None) -> dict:
    """The whole desk in one response. `city_slug` empty means every city."""
    now = _now()
    city = session.scalar(select(City).where(City.slug == city_slug.lower())) if city_slug else None
    if city_slug and city is None:
        raise routing.RoutingError("That city is not in the directory.", 404)

    waiting, blocked = _waiting(session, city, now)
    awaiting = _awaiting_shop(session, city, now)
    nudge = _nudge(session, city)

    chases = [item for item in awaiting if item["chase"]]
    counts = {
        "waiting": len(waiting),
        "no_offer": len(blocked),
        "awaiting_shop": len(awaiting),
        "chase": len(chases),
        "nudge": len(nudge),
    }

    if chases:
        next_action = (f"Call {chases[0]['shop_name']} about {chases[0]['reference']}: "
                       f"asked {chases[0]['waiting_minutes']} minutes ago and no answer.")
    elif waiting:
        first = waiting[0]
        shop = first["recommended"]["shop_name"] if first["recommended"] else None
        next_action = (f"Ask {shop} about {first['reference']}"
                       + (f" at {first['tire_size']}" if first["tire_size"] else "")
                       + "." if shop else f"Work {first['reference']}: no agreed offer to ask about.")
    elif awaiting:
        next_action = "Everything asked is still fresh. Nothing to chase yet."
    elif nudge:
        next_action = f"Send this week's link to {nudge[0]['name']} before its prices fall off the site."
    elif blocked:
        next_action = f"No shop can answer {blocked[0]['reference']} yet. This is the next shop call."
    else:
        next_action = "Nothing waiting. That is the whole point of the queue."

    return {
        "city": city.name if city is not None else "All cities",
        "city_slug": city.slug if city is not None else None,
        "checked_at": now.isoformat(),
        "counts": counts,
        "next_action": next_action,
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
