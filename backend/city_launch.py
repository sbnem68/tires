"""Open or close a city to driver requests: an owner's decision, never an automatic one.

A fresh production database lists no city, and the only other code that opens one is a staging scenario
that refuses to run in production. Search indexing is a separate switch and is not touched here.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import City

log = logging.getLogger("tires4today.city_launch")


def set_open(session: Session, slug: str, is_open: bool, actor: str) -> City | None:
    """The caller commits. `launch_approved_by/at` hold who made the latest open or close decision."""
    city = session.scalar(select(City).where(City.slug == slug.lower()).with_for_update())
    if city is None:
        return None
    if is_open and city.launch_status == "live" and city.public_listing_enabled:
        return city
    if not is_open and city.launch_status != "live" and not city.public_listing_enabled:
        return city
    now = datetime.now(timezone.utc)
    if is_open:
        city.launch_status, city.public_listing_enabled = "live", True
        city.launched_at = city.launched_at or now
    else:
        city.public_listing_enabled = False
        if city.launch_status == "live":
            city.launch_status = "paused"
    city.launch_approved_by, city.launch_approved_at = actor[:120], now
    session.flush()
    log.info("%s %s city %s", actor, "opened" if is_open else "closed", city.slug)
    return city
