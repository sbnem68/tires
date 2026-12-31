"""The money a shop owes us, and whether it arrived.

A completed install is the only thing that creates a referral fee (Checkpoint 10): "came" writes an
`Install` at the shop's own agreed term, and the shop's weekly receipt already reports what is owed and
what is paid. What was missing was the desk's half - a place to see every referral, filter it, and say
that the money arrived or that it is disputed.

Three rules keep this honest:

- Only an install counts. A request, a quote, a booking or a tentative appointment is not money, so
  nothing else appears here.
- Demo rows are excluded from the totals unless someone asks for them by name, because a demo install
  must never look like revenue.
- The fee is the shop's own term recorded at install time. Nothing here recalculates it, so a later
  change to a shop's terms cannot rewrite money that was already owed.

The status values are the database's own: pending, paid, disputed. A change writes a `lead_events` row
with the person who made it, so "who marked this paid" is answerable rather than assumed.
"""
import os
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import offers as offer_rules
from models import City, Install, Lead, LeadEvent, Shop

STATUSES = ("pending", "paid", "disputed")
STATUS_LABELS = {"pending": "Pending", "paid": "Paid", "disputed": "Disputed"}
PAYMENT_EVENT = "referral_payment"
MAX_LIMIT = 500
DEFAULT_LIMIT = 200


class ReferralError(Exception):
    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _money(cents: Optional[int]) -> str:
    return f"${(cents or 0) / 100:,.2f}"


def _package(package_type: str) -> tuple[str, int]:
    """The label a person reads and the tire count that goes with it."""
    label = offer_rules.PACKAGE_LABELS.get(package_type, package_type)
    return label, 2 if package_type == "pair" else 4


def serialize(session: Session, install: Install, shop: Optional[Shop] = None,
              city: Optional[City] = None) -> dict:
    """One referral, with no driver contact detail anywhere in it.

    The shop, the set, the fee and the status are the operator's business. The driver's name, phone and
    email are not needed to collect a referral fee, so this payload does not carry them and no screen
    built on it can leak them.
    """
    shop = shop if shop is not None else session.get(Shop, install.shop_id)
    city = city if city is not None else (session.get(City, shop.city_id) if shop else None)
    label, tires = _package(install.package_type)
    return {
        "id": str(install.id),
        "shop": {"id": str(shop.id), "name": shop.name, "payment_email": shop.payment_email} if shop else None,
        "city": city.name if city else None,
        "package_label": label,
        "tire_count": tires,
        "tire_size": install.tire_size,
        "install_value_cents": install.install_value_cents,
        "install_value_display": _money(install.install_value_cents),
        "referral_fee_cents": install.referral_fee_cents,
        "referral_fee_display": _money(install.referral_fee_cents),
        "completed_at": install.completed_at.isoformat() if install.completed_at else None,
        "week_start": install.statement_week_start.isoformat() if install.statement_week_start else None,
        "payment_status": install.payment_status,
        "payment_label": STATUS_LABELS.get(install.payment_status, install.payment_status),
        "paid_at": install.paid_at.isoformat() if install.paid_at else None,
        "is_demo": bool(install.is_demo),
    }


def _filters(status: str = "", city: str = "", week: Optional[date] = None,
             include_demo: bool = False):
    conditions = []
    if status:
        if status not in STATUSES:
            raise ReferralError(f"status must be one of {', '.join(STATUSES)}.")
        conditions.append(Install.payment_status == status)
    if city:
        conditions.append(City.slug == city.lower())
    if week is not None:
        conditions.append(Install.statement_week_start == week)
    if not include_demo:
        # A demo shop's install is a rehearsal whatever its own flag says. Both are excluded, and
        # `summary` reports how many the newer rule left out so the desk can see the difference.
        conditions.append(Install.is_demo.is_(False))
        conditions.append(Shop.is_demo.is_(False))
    return conditions


def summary(session: Session, status: str = "", city: str = "",
            week: Optional[date] = None, include_demo: bool = False) -> dict:
    """Counts and cents per status over the same filters as the list, not just the page."""
    conditions = _filters(status=status, city=city, week=week, include_demo=include_demo)
    rows = session.execute(
        select(Install.payment_status, func.count(), func.coalesce(func.sum(Install.referral_fee_cents), 0))
        .select_from(Install)
        .join(Shop, Shop.id == Install.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(*conditions)
        .group_by(Install.payment_status)
    ).all()
    totals = {name: {"count": 0, "cents": 0} for name in STATUSES}
    for name, count, cents in rows:
        if name in totals:
            totals[name] = {"count": int(count), "cents": int(cents)}
    owed = totals["pending"]["cents"] + totals["disputed"]["cents"]
    excluded = 0 if include_demo else int(session.scalar(
        select(func.count(Install.id)).select_from(Install)
        .join(Shop, Shop.id == Install.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(*_filters(status=status, city=city, week=week, include_demo=True),
               Shop.is_demo.is_(True))) or 0)
    return {
        "currency": "CAD",
        "by_status": totals,
        # Owed is what has not arrived, disputed included: a disputed fee is still unpaid until it says
        # otherwise. Paid is separate, and the two are never added into one number.
        "owed_cents": owed,
        "owed_display": _money(owed),
        "paid_cents": totals["paid"]["cents"],
        "paid_display": _money(totals["paid"]["cents"]),
        "pending_cents": totals["pending"]["cents"],
        "pending_display": _money(totals["pending"]["cents"]),
        "disputed_cents": totals["disputed"]["cents"],
        "disputed_display": _money(totals["disputed"]["cents"]),
        "installs": sum(entry["count"] for entry in totals.values()),
        # Installs at a demo shop are left out of every number above and said so here, rather than
        # edited out of the database. Zero means there were none in these filters.
        "demo_installs_excluded": excluded,
    }


def list_installs(session: Session, status: str = "", city: str = "",
                  week: Optional[date] = None, include_demo: bool = False,
                  limit: int = DEFAULT_LIMIT) -> dict:
    """Newest install first, with the totals over the whole filtered set."""
    conditions = _filters(status=status, city=city, week=week, include_demo=include_demo)
    rows = session.scalars(
        select(Install)
        .join(Shop, Shop.id == Install.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(*conditions)
        .order_by(Install.completed_at.desc())
        .limit(max(1, min(limit, MAX_LIMIT)))
    ).all()
    shops = {s.id: s for s in session.scalars(
        select(Shop).where(Shop.id.in_({row.shop_id for row in rows} or {None}))).all()}
    cities = {c.id: c for c in session.scalars(select(City)).all()}
    installs = [serialize(session, row, shops.get(row.shop_id),
                          cities.get(shops[row.shop_id].city_id) if row.shop_id in shops else None)
                for row in rows]
    weeks = session.scalars(
        select(Install.statement_week_start)
        .join(Shop, Shop.id == Install.shop_id)
        .join(City, City.id == Shop.city_id)
        .where(*_filters(include_demo=include_demo))
        .group_by(Install.statement_week_start)
        .order_by(Install.statement_week_start.desc())
        .limit(12)
    ).all()
    city_query = (select(City.name, City.slug)
                  .join(Shop, Shop.city_id == City.id)
                  .join(Install, Install.shop_id == Shop.id))
    if not include_demo:
        city_query = city_query.where(Install.is_demo.is_(False))
    cities = session.execute(
        city_query.group_by(City.name, City.slug).order_by(City.name)
    ).all()
    return {
        "installs": installs,
        "count": len(installs),
        "summary": summary(session, status=status, city=city, week=week, include_demo=include_demo),
        "weeks": [w.isoformat() for w in weeks if w is not None],
        "cities": [{"name": name, "slug": slug} for name, slug in cities],
        "statuses": [{"value": name, "label": STATUS_LABELS[name]} for name in STATUSES],
        "include_demo": include_demo,
    }


def set_payment(session: Session, install: Install, status: str, actor: str,
                note: Optional[str] = None, now: Optional[datetime] = None) -> Install:
    """Record that a referral fee was paid, put back to pending, or disputed.

    Idempotent: setting the status it already has writes nothing and says nothing, so a double press
    cannot create a second event. Every real change is stamped with the person who made it.
    """
    if status not in STATUSES:
        raise ReferralError(f"status must be one of {', '.join(STATUSES)}.")
    if install.payment_status == status:
        return install
    previous = install.payment_status
    install.payment_status = status
    # `paid_at` means "this fee arrived", so it is set on payment and cleared when that claim is
    # withdrawn. A disputed fee is not paid, whatever it was before.
    install.paid_at = _now() if status == "paid" else None
    session.add(LeadEvent(
        lead_id=install.lead_id, event_type=PAYMENT_EVENT, actor=actor, notes=note or None,
        payload={"install_id": str(install.id), "shop_id": str(install.shop_id),
                 "from": previous, "to": status,
                 "referral_fee_cents": install.referral_fee_cents},
    ))
    session.flush()
    return install


# --------------------------------------------------------------------------- the weekly statement

DEFAULT_CLOSING = ("Thank you - this covers completed referred installs only. A request, quote or "
                   "tentative appointment is never billed.")
NO_INSTRUCTIONS = ("Payment instructions have not been configured yet. They are supplied by Sam before "
                   "any statement is sent.")


def statement_week(value) -> date:
    """Normalize a requested week to its Monday, the same boundary the receipt and the gate use."""
    if isinstance(value, date):
        day = value
    else:
        try:
            day = date.fromisoformat(str(value))
        except (TypeError, ValueError):
            raise ReferralError("week must be a date like 2026-12-07")
    return day - timedelta(days=day.weekday())


def statement(session: Session, shop_id, week_value) -> dict:
    """One shop's week: the installs, the fee for each, the total, and how to pay it.

    The statement identifies the shop and the week, lists only referred installs completed in that week,
    shows the fee recorded at install time, and ends with the approved payment instructions. Demo
    installs are excluded by name, because a statement is a bill and a demo is not work. Nothing is
    written: generating a statement cannot mark anything paid.
    """
    week = statement_week(week_value)
    shop = session.get(Shop, shop_id) if shop_id else None
    if shop is None:
        raise ReferralError("No such shop", status_code=404)
    city = session.get(City, shop.city_id)

    rows = session.scalars(
        select(Install)
        .where(
            Install.shop_id == shop.id,
            Install.statement_week_start == week,
            Install.is_demo.is_(False),
        )
        .order_by(Install.completed_at, Install.id)
    ).all()

    lines = []
    total = 0
    paid = 0
    for install in rows:
        label, count = _package(install.package_type)
        fee = int(install.referral_fee_cents or 0)
        total += fee
        if install.payment_status == "paid":
            paid += fee
        release = session.scalar(select(LeadEvent).where(
            LeadEvent.lead_id == install.lead_id,
            LeadEvent.event_type == "driver_released",
            LeadEvent.payload["quote_id"].astext == str(install.quote_id),
            LeadEvent.payload["shop_id"].astext == str(shop.id),
        ).order_by(LeadEvent.created_at.desc()).limit(1))
        reference = (release.payload or {}).get("arrival_reference") if release else None
        lines.append({
            "id": str(install.id),
            "arrival_reference": reference,
            "fee_basis": "Founding waiver" if install.founding_free_install else ("No fee" if fee == 0 else "Agreed referral fee"),
            "completed_on": install.completed_at.date().isoformat() if install.completed_at else None,
            "description": f"{label} - {count} tires - {install.tire_size}",
            "fee_cents": fee,
            "fee_display": _money(fee),
            "payment_status": install.payment_status,
            "paid_at": install.paid_at.isoformat() if install.paid_at else None,
        })

    instructions = (os.environ.get("REFERRAL_PAYMENT_INSTRUCTIONS") or "").strip() or NO_INSTRUCTIONS
    closing = (os.environ.get("REFERRAL_STATEMENT_CLOSING") or "").strip() or DEFAULT_CLOSING
    week_end = week + timedelta(days=6)

    body = [
        f"Referral statement - {shop.name}",
        f"Week of {week.isoformat()} to {week_end.isoformat()}",
        "",
    ]
    if not lines:
        body.append("No completed referred installs were recorded this week.")
    for line in lines:
        reference = line["arrival_reference"] or "reference unavailable; contact the desk"
        body.append(f"{line['completed_on']}  {reference}  {line['description']}  "
                    f"{line['fee_display']}  {line['fee_basis']}  ({line['payment_status']})")
    body += [
        "",
        f"Total referral fees: {_money(total)}",
        f"Already paid: {_money(paid)}",
        f"Balance owing: {_money(total - paid)}",
        "",
        "Payment instructions:",
        instructions,
        "",
        closing,
    ]

    billing_email = (shop.payment_email or shop.email or "").strip() or None
    return {
        "shop": {"id": str(shop.id), "name": shop.name,
                 "city": city.name if city is not None else None,
                 "billing_email": billing_email},
        "week_start": week.isoformat(),
        "week_end": week_end.isoformat(),
        "installs": lines,
        "totals": {
            "count": len(lines),
            "fee_cents": total,
            "fee_display": _money(total),
            "paid_cents": paid,
            "paid_display": _money(paid),
            "owed_cents": total - paid,
            "owed_display": _money(total - paid),
        },
        "payment_instructions": instructions,
        "instructions_configured": instructions != NO_INSTRUCTIONS,
        "closing": closing,
        "text": "\n".join(body),
    }


def send_statement_email(session: Session, shop_id, week_value, actor: str = "operator") -> dict:
    """Email a shop's weekly referral statement through the verified wire (`emails.py`)."""
    import emails as email_rules

    report = statement(session, shop_id, week_value)
    if not report["instructions_configured"]:
        raise ReferralError("Payment instructions are not configured yet (REFERRAL_PAYMENT_INSTRUCTIONS).", 409)
    if report["totals"]["count"] == 0:
        raise ReferralError("No completed referred installs in that week to bill.", 409)
    shop = session.get(Shop, shop_id)
    if shop is None:
        raise ReferralError("No such shop", status_code=404)
    target = (shop.payment_email or shop.email or "").strip()
    if "@" not in target:
        raise ReferralError("This shop has no billing or contact email address on file.", 422)
    subject = f"Tires4Today weekly referral statement — week of {report['week_start']}"
    delivery = email_rules.send(
        session,
        "shop_statement",
        to=target,
        shop=shop,
        subject=subject,
        body=report["text"],
        dedupe_key=f"statement-{shop.id}-{report['week_start']}",
    )
    return {
        "statement": report,
        "delivery": delivery,
        "sent_to": target,
        "actor": actor,
    }


def mark_week_paid(session: Session, shop_id, week_value, actor: str,
                   note: Optional[str] = None) -> dict:
    """Mark every pending non-demo install in one shop-week as paid in a single audited action."""
    week = statement_week(week_value)
    shop = session.get(Shop, shop_id) if shop_id else None
    if shop is None:
        raise ReferralError("No such shop", status_code=404)
    rows = list(
        session.scalars(
            select(Install).where(
                Install.shop_id == shop.id,
                Install.statement_week_start == week,
                Install.is_demo.is_(False),
                Install.payment_status == "pending",
            )
        ).all()
    )
    updated = 0
    for install in rows:
        set_payment(session, install, "paid", actor=actor, note=note or f"Marked paid with week {week.isoformat()}")
        updated += 1
    return {
        "updated": updated,
        "shop_id": str(shop.id),
        "week_start": week.isoformat(),
        "statement": statement(session, shop.id, week),
        "summary": summary(session),
    }
