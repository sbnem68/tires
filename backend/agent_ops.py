"""AI & automation readiness layer for Tires4Today Admin.

Why this module exists
----------------------
Human operators work from `/admin/desk`, `/admin/prospects`, and `/admin/shops`. When external AI
agents or workflow automations are connected (using a revocable `agent` role account in
`admin_users`), scraping half a dozen UI endpoints leads to guesswork and duplicate calls.

This module provides **read-only, bounded, strictly grounded** composition endpoints under
`/api/admin/agent/*` so agents can scale operations without inventing prices, leaking PII, or
bypassing the confirmation and booking gates:

1. **Earned Automation Readiness (`shop_readiness`)**: Measurable rungs (`0: manual` -> `1: drafted`
   -> `2: auto_ask` -> `3: auto_relay`) calculated solely from live shop gates, fresh active offers,
   90-day ask/answer history, and recorded installs.
2. **Unified Briefing (`briefing`)**: Combines `desk.today()`, `email_settings` delivery health,
   pending `/for-shops` applications, `missed_demand` supply gaps, and machine-readable safety rails.
3. **Request Decision Packet (`request_packet`)**: Combines a request's availability state, quote
   state, and candidate shops enriched with their automation readiness rung.
4. **PII-Free Event Feed (`activity_feed`)**: Cursor-pollable stream of recent `LeadEvent` and
   `ShopApplication` transitions (stripping raw email addresses/phone numbers).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

import desk as desk_rules
import email_settings
import intake
import missed_demand
import offers as offer_rules
import public_api
import quotes as quote_rules
import receipt as receipt_rules
import routing
import scheduler_clock
import shop_apply
from models import City, EmailMessage, EmailSettings, Install, Lead, LeadEvent, Shop, ShopApplication, ShopOffer

AUTOMATION_RUNGS = ("manual", "drafted", "auto_ask", "auto_relay")
SYSTEM_RUNGS = ("R0", "R1", "R2", "R3", "R4")
SYSTEM_RUNG_NAMES = {
    "R0": "Nothing live",
    "R1": "A price exists",
    "R2": "A request can be served",
    "R3": "A request can be answered without a person",
    "R4": "Conversion sustains itself",
}
RUNG_LABELS = {
    "manual": "Rung 0 — Manual desk handling",
    "drafted": "Rung 1 — Ready for agent-drafted outreach",
    "auto_ask": "Rung 2 — Earned auto-ask eligibility",
    "auto_relay": "Rung 3 — Earned auto-relay partner",
}

SAFE_EVENT_PAYLOAD_KEYS = (
    "shop_id",
    "shop_name",
    "offer_id",
    "price_all_in_cents",
    "reason",
    "how",
    "outcome",
    "reason_code",
    "window",
    "window_label",
    "quote_id",
    "transport",
    "delivered",
    "arrival_reference",
    "lead_status",
)

SAFETY_RAILS = {
    "confirmation_gate_required": True,
    "booking_requires_accepted_quote": True,
    "never_invent_prices": True,
    "never_expose_driver_pii_to_shops": True,
    "never_expose_shop_street_before_booking": True,
    "agent_cannot_manage_accounts_or_email_settings": True,
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _aware(value: Optional[datetime]) -> Optional[datetime]:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def shop_readiness(session: Session, shop: Shop, now: Optional[datetime] = None) -> dict:
    """Compute a shop's Earned Automation Ladder rung from verifiable DB history."""
    moment = now or _now()
    since_90d = moment - timedelta(days=90)

    shop_active = shop.status == "active"
    has_address = bool(shop.address and str(shop.address).strip())
    has_email = bool(shop.email and str(shop.email).strip())
    has_capacity = bool(shop.install_capacity_per_day and shop.install_capacity_per_day > 0)

    active_offers = session.scalars(
        select(ShopOffer).where(ShopOffer.shop_id == shop.id, ShopOffer.status == "active")
    ).all()
    fresh_offers = sum(
        1 for o in active_offers
        if offer_rules.is_fresh(o, moment) and (o.valid_until is None or _aware(o.valid_until) >= moment)
    )

    asked = receipt_rules._event_lead_ids(session, shop.id, receipt_rules.ASK_EVENTS, since_90d, moment)
    answered = receipt_rules._event_lead_ids(session, shop.id, receipt_rules.ANSWER_EVENTS, since_90d, moment) & asked
    asks_n = len(asked)
    answered_n = len(answered)
    answer_rate_pct = round(100 * answered_n / asks_n) if asks_n else None

    stale_cutoff = moment - timedelta(hours=24)
    open_leads = session.scalars(
        select(Lead).where(
            Lead.assigned_shop_id == shop.id,
            Lead.shop_alert_sent_at.is_not(None),
            Lead.shop_confirmed_at.is_(None),
            Lead.shop_confirmation.is_(None),
            Lead.status.notin_(("booked", "completed", "lost")),
        )
    ).all()
    stale_open = sum(
        1 for lead in open_leads
        if lead.shop_alert_sent_at is not None and _aware(lead.shop_alert_sent_at) <= stale_cutoff
    )

    installs = int(session.scalar(select(func.count(Install.id)).where(Install.shop_id == shop.id)) or 0)

    base_ready = shop_active and has_address and has_email and has_capacity and fresh_offers > 0
    if not base_ready:
        rung = 0
    elif asks_n >= 5 and (answer_rate_pct or 0) >= 85 and stale_open == 0 and installs >= 1:
        rung = 3
    elif asks_n >= 3 and (answer_rate_pct or 0) >= 70 and stale_open == 0:
        rung = 2
    else:
        rung = 1

    missing_next: list[str] = []
    if rung == 0:
        if not shop_active:
            missing_next.append(f"shop status is {shop.status} (needs active)")
        if not has_address:
            missing_next.append("shop street address")
        if not has_email:
            missing_next.append("shop email address")
        if not has_capacity:
            missing_next.append("install_capacity_per_day > 0")
        if fresh_offers == 0:
            missing_next.append("at least 1 fresh confirmed active offer")
    elif rung == 1:
        if asks_n < 3:
            missing_next.append(f"{3 - asks_n} more completed ask/answer cycles (currently {asks_n}/3)")
        if answer_rate_pct is not None and answer_rate_pct < 70:
            missing_next.append(f"answer rate >= 70% (currently {answer_rate_pct}%)")
        if stale_open > 0:
            missing_next.append(f"clear {stale_open} unanswered ask(s) older than 24h")
    elif rung == 2:
        if asks_n < 5:
            missing_next.append(f"{5 - asks_n} more ask cycles (currently {asks_n}/5)")
        if (answer_rate_pct or 0) < 85:
            missing_next.append(f"answer rate >= 85% (currently {answer_rate_pct or 0}%)")
        if installs < 1:
            missing_next.append("at least 1 completed install")

    rung_key = AUTOMATION_RUNGS[rung]
    return {
        "shop_id": str(shop.id),
        "shop_name": shop.name,
        "rung": rung,
        "rung_key": rung_key,
        "rung_label": RUNG_LABELS[rung_key],
        "eligible_for_auto_ask": rung >= 2,
        "eligible_for_auto_relay": rung >= 3,
        "metrics": {
            "fresh_offers": fresh_offers,
            "asks_90d": asks_n,
            "answered_90d": answered_n,
            "answer_rate_pct": answer_rate_pct,
            "open_requests": len(open_leads),
            "stale_open_asks_24h": stale_open,
            "installs_total": installs,
        },
        "gates": {
            "shop_active": shop_active,
            "has_address": has_address,
            "has_email": has_email,
            "has_capacity": has_capacity,
            "has_fresh_offer": fresh_offers > 0,
            "reminders_opted_in": bool(shop.nudge_opt_in),
        },
        "next_rung_requires": missing_next,
    }


def _email_health(session: Session, moment: datetime) -> dict:
    row = session.get(EmailSettings, 1)
    settings_view = email_settings.serialize(row, session=session)
    since_24h = moment - timedelta(hours=24)
    rows = session.execute(
        select(EmailMessage.status, func.count(EmailMessage.id))
        .where(EmailMessage.created_at >= since_24h)
        .group_by(EmailMessage.status)
    ).all()
    counts = {status: int(count) for status, count in rows}
    # `email_settings.serialize` answers flat: `transport` is the effective transport and `delivers`
    # is whether it can actually put a message on the wire. There is no nested "effective" object.
    transport = settings_view.get("transport")
    configured = bool(settings_view.get("configured"))
    can_deliver = bool(settings_view.get("delivers"))
    last_test_ok = settings_view.get("last_test_ok")
    last_test_error = settings_view.get("last_test_error")
    if can_deliver:
        reason = None
    elif configured and last_test_ok is False:
        reason = f"email transport {transport} failed last send ({last_test_error or 'error'})"
    elif configured:
        reason = f"email transport {transport} is configured but not yet verified by a successful send"
    else:
        reason = f"email transport is {transport} and cannot deliver"
    return {
        "transport": transport,
        "configured": configured,
        "can_deliver": can_deliver,
        "last_test_ok": last_test_ok,
        "last_test_error": last_test_error,
        "reason": reason,
        "last_24h": {
            "sent": counts.get("sent", 0),
            "held": counts.get("held", 0),
            "failed": counts.get("failed", 0),
            "skipped": counts.get("skipped", 0),
        },
    }


def _system_predicate(key: str, holds: Optional[bool], detail: str, source: str) -> dict:
    """One machine-checkable condition behind a system rung.

    `holds` is `True`, `False`, or `None` for "nothing records this". `None` is not a soft yes: a rung
    that cannot be proved has not been earned, so an unknown blocks the rung exactly as a false does.
    It only reports differently, because the work to close it is different - one is a build, the other
    is a build that measures something nobody writes down yet.
    """
    return {"key": key, "holds": holds, "detail": detail, "source": source}


def system_readiness(session: Session, now: Optional[datetime] = None) -> dict:
    """The business-level readiness rung, earned from rows rather than judged.

    The per-shop ladder (`shop_readiness`) answers "can this shop be automated". This answers "can this
    business take a request", and it answers with the lowest rung whose predicates all hold - never an
    average, because a business cannot half-accept a request and an average hides the zero that decides
    the output.

    Every predicate is a read over something that already exists, and each names its source so the
    number can be checked rather than trusted. Where nothing records the fact, the predicate says so
    instead of guessing, and the rung above stays unearned until it is proved.
    """
    moment = now or _now()
    window_30d = moment - timedelta(days=30)

    shops = list(session.scalars(select(Shop).where(Shop.is_demo.is_(False))).all())
    cities = {city.id: city for city in session.scalars(select(City)).all()}

    # Every real price the business currently stands behind, keyed by the shop that holds it.
    fresh_by_shop: dict = {}
    active_offers = session.execute(
        select(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .where(Shop.is_demo.is_(False), ShopOffer.status == "active")
    ).scalars().all()
    for offer in active_offers:
        if offer_rules.is_fresh(offer, moment) and (
            offer.valid_until is None or _aware(offer.valid_until) >= moment
        ):
            fresh_by_shop.setdefault(offer.shop_id, []).append(offer)

    def gates(shop: Shop) -> dict:
        # Deliberately narrower than the per-shop ladder's base gate: R1 asks whether a price exists at
        # a shop that could serve it, and a shop's email address only becomes load-bearing at R3, where
        # the request has to be answered without a person.
        return {
            "active": shop.status == "active",
            "addressed": bool(shop.address and str(shop.address).strip()),
            "has_capacity": bool(shop.install_capacity_per_day and shop.install_capacity_per_day > 0),
            "has_fresh_offer": shop.id in fresh_by_shop,
        }

    priced_shops = [shop for shop in shops if all(gates(shop).values())]

    # When no shop can price, the useful question is which single conversation is closest to changing
    # that, so the shop missing the fewest gates is named with what it is missing.
    closest_shop = None
    if shops and not priced_shops:
        def _closeness(shop: Shop):
            held = gates(shop)
            return (
                -sum(1 for value in held.values() if value),
                -len(fresh_by_shop.get(shop.id, [])),
                shop.name or "",
            )

        nearest = sorted(shops, key=_closeness)[0]
        held = gates(nearest)
        closest_shop = {
            "shop_id": str(nearest.id),
            "shop_name": nearest.name,
            "shop_status": nearest.status,
            "gates": held,
            "missing": [key for key, value in held.items() if not value],
        }

    live_cities = [city for city in cities.values() if city.launch_status == "live"]
    indexable_cities = [city for city in live_cities if public_api.is_indexable(city)]

    # Coverage, read the way `missed_demand` reads it: the requests ask for a size in a city, and the
    # price either answers that pair or does not. The report exposes only the unmet side, so the
    # answered side is counted here from the same two tables rather than inferred from its totals.
    asked_rows = session.execute(
        select(Lead.requested_city_id, Lead.tire_size_normalized, func.count(Lead.id))
        .where(
            Lead.created_at >= window_30d,
            Lead.created_at < moment,
            Lead.is_demo.is_(False),
            Lead.lead_origin == "tires4today",
            Lead.tire_size_normalized.isnot(None),
        )
        .group_by(Lead.requested_city_id, Lead.tire_size_normalized)
    ).all()
    sizes_by_city: dict = {}
    for shop in priced_shops:
        for offer in fresh_by_shop.get(shop.id, []):
            sizes_by_city.setdefault(shop.city_id, set()).update(offer.tire_sizes or [])
    asked_total = sum(count for _, _, count in asked_rows)
    asked_covered = sum(
        count for city_id, size, count in asked_rows if size in sizes_by_city.get(city_id, set())
    )
    covered_pct = round(100 * asked_covered / asked_total) if asked_total else None

    lead_window = (
        Lead.created_at >= window_30d,
        Lead.created_at < moment,
        Lead.is_demo.is_(False),
    )
    leads_30d = int(session.scalar(select(func.count(Lead.id)).where(*lead_window)) or 0)
    sourced_leads = int(session.scalar(
        select(func.count(Lead.id)).where(
            *lead_window,
            or_(
                func.coalesce(Lead.attr_source, "") != "",
                func.coalesce(Lead.utm_source, "") != "",
            ),
        )
    ) or 0)

    # Revenue truth: a demo install is excluded by design, and a waived founding fee is still a fee
    # recorded, so both are counted and named rather than collapsed into one number.
    fee_installs = int(session.scalar(
        select(func.count(Install.id)).where(
            Install.is_demo.is_(False), Install.referral_fee_cents > 0)
    ) or 0)
    non_demo_installs = int(session.scalar(
        select(func.count(Install.id)).where(Install.is_demo.is_(False))
    ) or 0)
    founding_free = int(session.scalar(
        select(func.count(Install.id)).where(
            Install.is_demo.is_(False), Install.founding_free_install.is_(True))
    ) or 0)
    sourced_installs = int(session.scalar(
        select(func.count(Install.id))
        .join(Lead, Lead.id == Install.lead_id)
        .where(
            Install.is_demo.is_(False),
            or_(
                func.coalesce(Lead.attr_source, "") != "",
                func.coalesce(Lead.utm_source, "") != "",
            ),
        )
    ) or 0)

    # The per-shop ladder is computed only where a price exists, because every other shop returns rung
    # 0 by construction - which keeps this readout to the shops where the answer can differ.
    ladder_rung2 = sum(
        1 for shop in priced_shops if shop_readiness(session, shop, moment)["rung"] >= 2
    )

    health = _email_health(session, moment)
    clock = scheduler_clock.health(session, moment)

    r1_predicates = [
        _system_predicate(
            "a_real_shop_holds_a_fresh_price",
            bool(priced_shops),
            (
                f"{len(priced_shops)} of {len(shops)} real shops are active, addressed, have capacity "
                "and hold a fresh active offer"
            ),
            "shop_readiness base gates, offers.is_fresh",
        ),
    ]
    r2_predicates = [
        _system_predicate(
            "a_city_is_live_and_indexable",
            bool(indexable_cities),
            (
                f"{len(indexable_cities)} of {len(live_cities)} live cities may be indexed"
                if live_cities else "no city is live"
            ),
            "public_api.is_indexable (site indexing flag, seo_indexable, launch_status)",
        ),
        _system_predicate(
            "an_asked_size_is_priced",
            asked_covered > 0 if asked_total else False,
            (
                f"{asked_covered} of {asked_total} requests in 30 days asked for a size a live price "
                "answers" if asked_total else "no request in 30 days to answer"
            ),
            "leads requested sizes against fresh non-demo offers",
        ),
    ]
    r3_predicates = [
        _system_predicate(
            "mail_delivers",
            bool(health["can_deliver"]),
            health["reason"] or f"email transport {health['transport']} can deliver",
            "email settings and the last send result",
        ),
        _system_predicate(
            "the_clocks_run_often_enough_to_make_the_chase_real",
            clock["holds"],
            clock["reason"] or (
                f"{clock['runs_24h']} scheduled runs in 24 hours, longest gap "
                f"{clock['longest_gap_minutes']} minutes against a "
                f"{clock['required_gap_minutes']}-minute mark"
            ),
            "scheduler_runs heartbeat (AG-0355), read against shop_clock's chase mark",
        ),
    ]
    r4_predicates = [
        _system_predicate(
            "three_shops_reach_ladder_rung_2",
            ladder_rung2 >= 3,
            f"{ladder_rung2} real shops are at per-shop rung 2 or above",
            "agent_ops.shop_readiness",
        ),
        _system_predicate(
            "sourced_requests_produce_installs",
            sourced_installs > 0,
            f"{sourced_installs} installs came from a request carrying a source",
            "leads.attr_source / leads.utm_source joined to installs",
        ),
    ]

    ladder = [
        {"rung": "R1", "name": SYSTEM_RUNG_NAMES["R1"], "predicates": r1_predicates},
        {"rung": "R2", "name": SYSTEM_RUNG_NAMES["R2"], "predicates": r2_predicates},
        {"rung": "R3", "name": SYSTEM_RUNG_NAMES["R3"], "predicates": r3_predicates},
        {"rung": "R4", "name": SYSTEM_RUNG_NAMES["R4"], "predicates": r4_predicates},
    ]

    # Every rung is reported with what blocks it, but the earned rung only advances while the rungs
    # below it are earned: a business cannot serve a request before a price exists to serve it with.
    earned = "R0"
    next_rung = None
    climbing = True
    for step in ladder:
        blocked = [p for p in step["predicates"] if p["holds"] is not True]
        step["earned"] = not blocked
        step["blocked_by"] = [p["key"] for p in blocked]
        if climbing and not blocked:
            earned = step["rung"]
        else:
            climbing = False
            if next_rung is None:
                next_rung = {
                    "rung": step["rung"],
                    "name": step["name"],
                    "requires": [
                        {"key": p["key"], "detail": p["detail"], "source": p["source"],
                         "state": "unknown" if p["holds"] is None else "missing"}
                        for p in blocked
                    ],
                }

    watch = [
        {
            "number": "real_fresh_offers",
            "label": "Real fresh offers",
            "value": sum(len(fresh_by_shop.get(shop.id, [])) for shop in priced_shops),
            "available": True,
            "source": "agent_ops.shop_readiness, offers.is_fresh",
            "note": (
                f"{len(fresh_by_shop)} real shops hold a fresh price at all; "
                f"{len(priced_shops)} of them pass every serving gate"
            ),
        },
        {
            "number": "asked_sizes_priced_pct",
            "label": "Share of asked requests a live price answers",
            "value": covered_pct,
            "available": covered_pct is not None,
            "source": "missed_demand's inputs: leads against fresh non-demo offers",
            "note": (
                f"{asked_covered} of {asked_total} requests in 30 days" if asked_total
                else "no request in 30 days, so there is nothing to divide by"
            ),
        },
        {
            "number": "answer_rate_inside_desk_clock",
            "label": "Answer rate inside the desk clock",
            "value": None,
            "available": False,
            "source": "shop_clock.desk_minutes, not yet paired per ask",
            "note": (
                "not built in this readout: pairing each ask with its answer across desk minutes is "
                "its own slice, and a remembered number is not a watch"
            ),
        },
        {
            "number": "requests_carrying_a_source",
            "label": "Requests carrying a source",
            "value": sourced_leads,
            "available": True,
            "source": "leads.attr_source, leads.utm_source",
            "note": f"{sourced_leads} of {leads_30d} requests in 30 days name where they came from",
        },
        {
            "number": "installs_with_a_fee",
            "label": "Installs with a fee recorded",
            "value": fee_installs,
            "available": True,
            "source": "installs.referral_fee_cents, demo excluded",
            "note": (
                f"{non_demo_installs} non-demo installs, {founding_free} of them founding-free, "
                f"{fee_installs} with a fee above zero"
            ),
        },
    ]

    return {
        "generated_at": moment.isoformat(),
        "rung": earned,
        "rung_name": SYSTEM_RUNG_NAMES[earned],
        "rungs": ladder,
        "next_rung": next_rung,
        "closest_shop": closest_shop,
        "clocks": clock,
        "watch": watch,
        "counts": {
            "real_shops": len(shops),
            "priced_shops": len(priced_shops),
            "fresh_offers": sum(len(rows) for rows in fresh_by_shop.values()),
            "live_cities": len(live_cities),
            "indexable_cities": len(indexable_cities),
            "shops_at_ladder_rung_2": ladder_rung2,
        },
        "note": (
            "The rung is the lowest one whose predicates all hold, not an average. An unknown "
            "predicate is reported as unknown and blocks the rung it belongs to."
        ),
    }


def briefing(session: Session, city_slug: Optional[str] = None, now: Optional[datetime] = None) -> dict:
    """Single structured briefing for an AI supervisor or operator."""
    moment = now or _now()
    day = desk_rules.today(session, city_slug)
    health = _email_health(session, moment)
    pending_apps = shop_apply.list_applications(session, status="pending", limit=50)
    city_obj = None
    if city_slug:
        city_obj = session.scalar(select(City).where(City.slug == city_slug.strip().lower()))
    demand = missed_demand.report(session, days=30, city=city_obj, now=moment)
    freshness = intake.freshness_report(session, city_slug)
    draft_q = (
        select(ShopOffer)
        .join(Shop, Shop.id == ShopOffer.shop_id)
        .where(
            ShopOffer.status == "draft",
            Shop.is_demo.is_(False),
            Shop.status.in_(("active", "onboarding")),
        )
        .order_by(ShopOffer.updated_at.desc())
        .limit(50)
    )
    if city_obj is not None:
        draft_q = draft_q.where(Shop.city_id == city_obj.id)
    draft_rows = list(session.scalars(draft_q).all())
    pending_draft_offers = [
        {
            "offer_id": str(o.id),
            "shop_id": str(o.shop_id),
            "shop_name": o.shop.name if o.shop else None,
            "shop_status": o.shop.status if o.shop else None,
            "tire_size": (o.tire_sizes or [""])[0],
            "brand": o.brand,
            "price_all_in_cents": o.price_all_in_cents,
        }
        for o in draft_rows
    ]

    # Precompute readiness only for shops referenced in the current desk work items.
    referenced_ids: set[uuid.UUID] = set()
    for item in day.get("waiting", []):
        rec = item.get("recommended") or {}
        if rec.get("shop_id"):
            try:
                referenced_ids.add(uuid.UUID(str(rec["shop_id"])))
            except ValueError:
                pass
    readiness_by_shop: dict[str, dict] = {}
    if referenced_ids:
        for shop in session.scalars(select(Shop).where(Shop.id.in_(referenced_ids))).all():
            readiness_by_shop[str(shop.id)] = shop_readiness(session, shop, moment)

    action_items: list[dict] = []
    for item in day.get("accepted_to_book", []):
        action_items.append({
            "priority": 0,
            "kind": "book_and_release",
            "lead_id": item["lead_id"],
            "reference": item["reference"],
            "city": item.get("city"),
            "tire_size": item.get("tire_size"),
            "shop_name": item.get("shop_name"),
            "waiting_minutes": item.get("waiting_minutes"),
            "recommended_action": "Book appointment and release Arrival Code to driver",
            "recommended_method": "POST",
            "recommended_endpoint": f"/api/admin/leads/{item['lead_id']}/booking",
            "automation_eligible": False,
        })
    for item in day.get("phone_quotes", []):
        action_items.append({
            "priority": 1,
            "kind": "send_phone_quote",
            "lead_id": item["lead_id"],
            "reference": item["reference"],
            "city": item.get("city"),
            "tire_size": item.get("tire_size"),
            "shop_name": item.get("shop_name"),
            "waiting_minutes": item.get("waiting_minutes"),
            "recommended_action": "Copy quote link and send to phone/text-only driver",
            "recommended_method": "POST",
            "recommended_endpoint": f"/api/admin/quotes/{item['quote_id']}/copied",
            "automation_eligible": False,
        })
    for item in day.get("recheck", []):
        action_items.append({
            "priority": 1,
            "kind": "recheck",
            "lead_id": item["lead_id"],
            "reference": item["reference"],
            "city": item.get("city"),
            "tire_size": item.get("tire_size"),
            "waiting_minutes": item.get("waiting_minutes"),
            "recommended_action": "Confirm fresh availability with shop and issue updated quote",
            "recommended_method": "POST",
            "recommended_endpoint": f"/api/admin/leads/{item['lead_id']}/ask",
            "automation_eligible": False,
        })
    for item in day.get("chase", []):
        action_items.append({
            "priority": 2,
            "kind": "chase_shop",
            "lead_id": item["lead_id"],
            "reference": item["reference"],
            "city": item.get("city"),
            "tire_size": item.get("tire_size"),
            "waiting_minutes": item.get("waiting_minutes"),
            "shop_name": item.get("shop_name"),
            "recommended_action": "Follow up by phone with assigned shop and record availability",
            "recommended_method": "POST",
            "recommended_endpoint": f"/api/admin/leads/{item['lead_id']}/availability",
            "automation_eligible": False,
        })
    for item in day.get("waiting", []):
        rec = item.get("recommended") or {}
        sid = str(rec.get("shop_id") or "")
        ready = readiness_by_shop.get(sid)
        auto_ok = bool(ready and ready["eligible_for_auto_ask"] and health["can_deliver"])
        action_items.append({
            "priority": 3,
            "kind": "ask_shop",
            "lead_id": item["lead_id"],
            "reference": item["reference"],
            "city": item.get("city"),
            "tire_size": item.get("tire_size"),
            "recommended_shop_id": sid or None,
            "recommended_shop_name": rec.get("shop_name"),
            "shop_automation_rung": ready["rung"] if ready else 0,
            "recommended_action": "Assign recommended shop and send availability check",
            "recommended_method": "POST",
            "recommended_endpoint": f"/api/admin/leads/{item['lead_id']}/assign",
            "follow_up_endpoint": f"/api/admin/leads/{item['lead_id']}/ask",
            "automation_eligible": auto_ok,
        })
    for item in day.get("gone", []):
        alts = item.get("alternatives") or []
        action_items.append({
            "priority": 4,
            "kind": "offer_alternative" if alts else "source_supply",
            "lead_id": item["lead_id"],
            "reference": item["reference"],
            "city": item.get("city"),
            "tire_size": item.get("tire_size"),
            "alternatives_count": len(alts),
            "recommended_action": (
                f"Reassign to closest alternative ({alts[0]['shop_name']})"
                if alts else "No other priced offer in city; call local shops to quote size"
            ),
            "recommended_method": "POST" if alts else "GET",
            "recommended_endpoint": (
                f"/api/admin/leads/{item['lead_id']}/assign"
                if alts else "/api/admin/prospects"
            ),
            "automation_eligible": False,
        })
    for app in pending_apps:
        action_items.append({
            "priority": 5,
            "kind": "review_shop_application",
            "application_id": app["id"],
            "reference": app["reference"],
            "business_name": app["business_name"],
            "city": app["city_name"],
            "region": app["region"],
            "city_matched": app["city_matched"],
            "recommended_action": "Review shop application and approve to mint onboarding link",
            "recommended_method": "POST",
            "recommended_endpoint": f"/api/admin/shop-applications/{app['id']}/approve",
            "automation_eligible": False,
        })

    return {
        "generated_at": moment.isoformat(),
        "city": day["city"],
        "city_slug": day["city_slug"],
        "headline": day["headline"],
        "email_transport": health,
        "counts": {
            **day["counts"],
            "pending_shop_applications": len(pending_apps),
            "pending_draft_offers": len(pending_draft_offers),
            "unpriced_supply_gaps": demand["totals"]["unpriced_sizes"],
        },
        "action_items": action_items,
        "pending_shop_applications": pending_apps,
        "pending_draft_offers": pending_draft_offers[:10],
        "missed_demand_top": demand["top"],
        "missed_demand_sentence": demand["sentence"],
        "stale_offers": {
            "window_days": freshness["window_days"],
            "shops_to_nudge_count": len(freshness["shops_to_nudge"]),
            "shops_to_nudge": freshness["shops_to_nudge"][:10],
        },
        "rails": SAFETY_RAILS,
    }


def request_packet(session: Session, lead: Lead, now: Optional[datetime] = None) -> dict:
    """Complete operational context for one driver request, enriched with candidate shop readiness."""
    moment = now or _now()
    city = session.get(City, lead.requested_city_id)
    avail = routing.availability_state(session, lead)
    quote_state = quote_rules.state(session, lead)

    cand_pool = avail.get("candidates") or {}
    shop_ids: set[uuid.UUID] = set()
    for row in (cand_pool.get("matches") or []) + (cand_pool.get("near_misses") or []):
        try:
            shop_ids.add(uuid.UUID(str(row["shop_id"])))
        except (KeyError, ValueError):
            pass
    if lead.assigned_shop_id:
        shop_ids.add(lead.assigned_shop_id)

    readiness_map: dict[str, dict] = {}
    if shop_ids:
        for shop in session.scalars(select(Shop).where(Shop.id.in_(shop_ids))).all():
            r = shop_readiness(session, shop, moment)
            readiness_map[str(shop.id)] = {
                "rung": r["rung"],
                "rung_key": r["rung_key"],
                "answer_rate_pct": r["metrics"]["answer_rate_pct"],
                "eligible_for_auto_ask": r["eligible_for_auto_ask"],
            }

    for bucket in ("matches", "near_misses"):
        for row in cand_pool.get(bucket) or []:
            row["automation"] = readiness_map.get(str(row["shop_id"]))

    return {
        "request": {
            "id": str(lead.id),
            "reference": str(lead.id)[:8].upper(),
            "status": lead.status,
            "lead_origin": lead.lead_origin,
            "city": city.name if city else None,
            "city_slug": city.slug if city else None,
            "need_type": lead.need_type,
            "tire_size": lead.tire_size_normalized or lead.tire_size,
            "tire_type": lead.tire_type,
            "budget": lead.budget,
            "urgency": lead.urgency,
            "vehicle": routing.vehicle_line(lead),
            "preferred_contact_method": lead.preferred_contact_method,
            "has_email": bool(lead.email),
            "has_phone": bool(lead.phone),
            "created_at": lead.created_at.isoformat() if lead.created_at else None,
            "released_at": lead.released_at.isoformat() if lead.released_at else None,
            "arrival_reference": lead.arrival_reference,
        },
        "availability": avail,
        "quote": quote_state,
        "assigned_shop_readiness": (
            readiness_map.get(str(lead.assigned_shop_id)) if lead.assigned_shop_id else None
        ),
        "rails": SAFETY_RAILS,
    }


def _safe_payload(raw: Optional[dict]) -> dict:
    if not isinstance(raw, dict):
        return {}
    return {k: raw[k] for k in SAFE_EVENT_PAYLOAD_KEYS if k in raw and raw[k] is not None}


def activity_feed(session: Session, since: Optional[datetime] = None, limit: int = 50) -> dict:
    """Chronological PII-free operational event stream for agent polling."""
    cap = max(1, min(int(limit), 200))
    ev_q = select(LeadEvent).order_by(LeadEvent.created_at.desc(), LeadEvent.id.desc()).limit(cap)
    app_q = select(ShopApplication).order_by(ShopApplication.updated_at.desc()).limit(min(cap, 50))
    if since is not None:
        ev_q = ev_q.where(LeadEvent.created_at >= since)
        app_q = app_q.where(ShopApplication.updated_at >= since)

    events = []
    for ev in session.scalars(ev_q).all():
        events.append({
            "kind": "lead_event",
            "id": str(ev.id),
            "lead_id": str(ev.lead_id),
            "lead_reference": str(ev.lead_id)[:8].upper(),
            "event_type": ev.event_type,
            "actor": ev.actor,
            "at": ev.created_at.isoformat() if ev.created_at else None,
            "payload": _safe_payload(ev.payload),
        })
    for app in session.scalars(app_q).all():
        events.append({
            "kind": "shop_application",
            "id": str(app.id),
            "reference": str(app.id)[:8].upper(),
            "business_name": app.business_name,
            "city_name": app.city_name,
            "status": app.status,
            "converted_shop_id": str(app.converted_shop_id) if app.converted_shop_id else None,
            "at": app.updated_at.isoformat() if app.updated_at else None,
        })

    events.sort(key=lambda item: item.get("at") or "", reverse=True)
    trimmed = events[:cap]
    return {
        "events": trimmed,
        "count": len(trimmed),
        "next_cursor": trimmed[0]["at"] if trimmed else (since.isoformat() if since else None),
    }
