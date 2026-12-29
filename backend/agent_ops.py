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

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

import desk as desk_rules
import email_settings
import intake
import missed_demand
import offers as offer_rules
import quotes as quote_rules
import receipt as receipt_rules
import routing
import shop_apply
from models import City, EmailMessage, EmailSettings, Install, Lead, LeadEvent, Shop, ShopApplication, ShopOffer

AUTOMATION_RUNGS = ("manual", "drafted", "auto_ask", "auto_relay")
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
