"""Read-only channel activity from submitted lead attribution and recorded installs.

The two counts use the same UTC activity window, not the same lead cohort: requests
are grouped by creation time; installs by completion time. No click tracking is added.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select

from models import Install, Lead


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
    installs = session.execute(
        select(*group, func.count(Install.id)).select_from(Install).join(
            Lead, Lead.id == Install.lead_id
        ).where(*lead_filters, Install.is_demo.is_(False),
                Install.completed_at >= start, Install.completed_at < end).group_by(*group)
    ).all()
    # A request that picked a demo card is flagged demo. Say how many were left out, so a real
    # driver on a host still showing demo prices does not silently vanish from the report.
    excluded = select(func.count(Lead.id)).where(
        Lead.is_demo.is_(True), Lead.created_at >= start, Lead.created_at < end)
    if city_id is not None:
        excluded = excluded.where(Lead.requested_city_id == city_id)
    rows = {}
    for index, results in enumerate((requests, installs)):
        for source_value, campaign_value, origin, number in results:
            key = (source_value, campaign_value, origin)
            row = rows.setdefault(key, {"source": source_value, "campaign": campaign_value,
                                        "origin": origin, "requests": 0, "installs": 0})
            row[("requests", "installs")[index]] = int(number)
    return {
        "window": {"from": start.isoformat(), "to": end.isoformat(), "days": days,
                   "timezone": "UTC", "city_id": str(city_id) if city_id else None},
        "demo_requests_excluded": int(session.scalar(excluded) or 0),
        "definition": "Requests created and installs completed during the window, attributed to the recorded lead source; not a lead cohort or causal attribution.",
        "rows": sorted(rows.values(), key=lambda r: (-r["requests"], r["source"] or "", r["campaign"] or "", r["origin"])),
    }
