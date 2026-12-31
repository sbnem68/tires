"""Read-only channel activity from submitted lead attribution and recorded installs.

The two counts use the same UTC activity window, not the same lead cohort: requests
are grouped by creation time; installs by completion time. No click tracking is added.

Two views read the same rows: by recorded source, campaign and origin, and by the page
the driver first landed on. The arrival page is the address already stored with the
request when attribution accepted it, so the second view adds no collection, no cookie
and no visitor-level record.
"""
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote, urlsplit

from sqlalchemy import case, func, select

import seo
from models import City, Install, Lead, Shop

# The readable kinds a page can be counted under. Order is the order the desk reads them in.
PAGE_KINDS = ("size", "city", "tire_match", "shop", "other", "not_recorded")
_LABELS = {"tire_match": "Tire match", "shop": "A shop's page", "other": "Other page",
           "not_recorded": "Not recorded"}


def arrival_page(url, cities=None):
    """The page a stored arrival address points at, as `(kind, label)`.

    Only route shapes this site publishes are named; anything else is "other", never a guess.
    A shop's private link, a quote token and a reply token cannot reach here, because
    attribution drops those paths before anything is stored.
    """
    if not url or not str(url).strip():
        return ("not_recorded", _LABELS["not_recorded"])
    try:
        path = urlsplit(str(url).strip()).path
    except ValueError:
        return ("other", _LABELS["other"])
    segments = [unquote(part) for part in path.split("/") if part]
    if not segments:
        return ("other", _LABELS["other"])
    head = segments[0].strip().lower()
    if len(segments) == 1 and head == "tire-match":
        return ("tire_match", _LABELS["tire_match"])
    # A city page is only a city page when the slug is a city we serve. Anything else with one
    # segment is some other page, and saying otherwise would invent a market.
    name = (cities or {}).get(head)
    if len(segments) == 1 and name:
        return ("city", name)
    if len(segments) >= 3 and segments[1].strip().lower() == "tires":
        size = seo.slug_to_size(segments[2])
        if size:
            return ("size", f"{name or head} \u00b7 {size}")
    if len(segments) >= 3 and segments[1].strip().lower() == "shops":
        return ("shop", _LABELS["shop"])
    return ("other", _LABELS["other"])


def report(session, days=30, city_id=None, now=None):
    days = max(1, min(int(days), 365))
    end = now or datetime.now(timezone.utc)
    start = end - timedelta(days=days)

    # Keep source and campaign from the same parameter family. UTM takes precedence
    # when supplied, matching the existing lead-created event. Missing is not direct.
    utm_source = func.nullif(func.lower(func.trim(Lead.utm_source)), "")
    attr_source = func.nullif(func.lower(func.trim(Lead.attr_source)), "")
    source = func.coalesce(utm_source, attr_source)
    campaign = case(
        (utm_source.isnot(None), func.nullif(func.lower(func.trim(Lead.utm_campaign)), "")),
        (attr_source.isnot(None), func.nullif(func.lower(func.trim(Lead.attr_campaign)), "")),
        else_=None,
    )
    group = (source, campaign, Lead.lead_origin)
    lead_filters = [Lead.is_demo.is_(False)]
    if city_id is not None:
        lead_filters.append(Lead.requested_city_id == city_id)
    requests = session.execute(
        select(*group, func.count(Lead.id)).where(
            *lead_filters, Lead.created_at >= start, Lead.created_at < end
        ).group_by(*group)
    ).all()
    # An install counts only when both the install and the shop it happened at are real. A demo
    # shop's install is a rehearsal whatever its own flag says, so it is counted as left out below
    # rather than mixed into revenue-shaped numbers.
    real_install = (Install.is_demo.is_(False), Shop.is_demo.is_(False))
    installs = session.execute(
        select(*group, func.count(Install.id)).select_from(Install).join(
            Lead, Lead.id == Install.lead_id
        ).join(Shop, Shop.id == Install.shop_id).where(*lead_filters, *real_install,
                Install.completed_at >= start, Install.completed_at < end).group_by(*group)
    ).all()
    # A request that picked a demo card is flagged demo. Say how many were left out, so a real
    # driver on a host still showing demo prices does not silently vanish from the report.
    excluded = select(func.count(Lead.id)).where(
        Lead.is_demo.is_(True), Lead.created_at >= start, Lead.created_at < end)
    if city_id is not None:
        excluded = excluded.where(Lead.requested_city_id == city_id)
    # The two stored installs at demo shops are left as stored; what changes is that they are no
    # longer counted and the desk is told how many were left out.
    excluded_installs = select(func.count(Install.id)).select_from(Install).join(
        Lead, Lead.id == Install.lead_id).join(Shop, Shop.id == Install.shop_id).where(
        Shop.is_demo.is_(True), Install.completed_at >= start, Install.completed_at < end)
    if city_id is not None:
        excluded_installs = excluded_installs.where(Lead.requested_city_id == city_id)
    rows = {}
    for index, results in enumerate((requests, installs)):
        for source_value, campaign_value, origin, number in results:
            key = (source_value, campaign_value, origin)
            row = rows.setdefault(key, {"source": source_value, "campaign": campaign_value,
                                        "origin": origin, "requests": 0, "installs": 0})
            row[("requests", "installs")[index]] = int(number)
    arrival_rows, size_page_total = _arrival_counts(session, lead_filters, real_install, start, end)
    return {
        "window": {"from": start.isoformat(), "to": end.isoformat(), "days": days,
                   "timezone": "UTC", "city_id": str(city_id) if city_id else None},
        "demo_requests_excluded": int(session.scalar(excluded) or 0),
        "demo_installs_excluded": int(session.scalar(excluded_installs) or 0),
        "definition": "Requests created and installs completed during the window, attributed to the recorded lead source; not a lead cohort or causal attribution.",
        "rows": sorted(rows.values(), key=lambda r: (-r["requests"], r["source"] or "", r["campaign"] or "", r["origin"])),
        "arrival_rows": arrival_rows,
        "arrival_size_page_total": size_page_total,
        "arrival_definition": "The same requests and installs grouped by the page the driver first landed on, from the arrival address already stored with the request. One rolled-up line covers all size pages; it is a total, not another row. Nothing here is a route the driver took, a session, or proof that the page caused the install.",
    }


def _arrival_counts(session, lead_filters, real_install, start, end):
    """Requests and installs per arrival page, plus the rolled-up size-page total.

    Same window, city and demo rule as the source view, so the detail rows add up to the same
    totals. A request with no recorded arrival is counted as "not recorded", never dropped.
    """
    cities = {slug: name for slug, name in session.execute(
        select(City.slug, City.name)).all() if slug}
    arrivals = session.execute(
        select(Lead.landing_url, func.count(Lead.id)).where(
            *lead_filters, Lead.created_at >= start, Lead.created_at < end
        ).group_by(Lead.landing_url)
    ).all()
    arrival_installs = session.execute(
        select(Lead.landing_url, func.count(Install.id)).select_from(Install).join(
            Lead, Lead.id == Install.lead_id).join(Shop, Shop.id == Install.shop_id).where(
            *lead_filters, *real_install,
            Install.completed_at >= start, Install.completed_at < end).group_by(Lead.landing_url)
    ).all()
    rows = {}
    for index, results in enumerate((arrivals, arrival_installs)):
        for url, number in results:
            kind, label = arrival_page(url, cities)
            key = (kind, label)
            row = rows.setdefault(key, {"kind": kind, "label": label, "requests": 0, "installs": 0})
            row[("requests", "installs")[index]] = int(number)
    ordered = sorted(rows.values(), key=lambda r: (
        -r["requests"], PAGE_KINDS.index(r["kind"]), r["label"]))
    total = {"requests": sum(r["requests"] for r in ordered if r["kind"] == "size"),
             "installs": sum(r["installs"] for r in ordered if r["kind"] == "size")}
    return ordered, total
