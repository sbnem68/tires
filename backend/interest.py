"""Checkpoint 7: coming-soon interest registration.

This is the honest alternative to a dead end. A driver in a city where tire match has not opened can
leave one way to reach them; nothing else happens.

What it deliberately is not:
- not a lead (never routed, never quoted, never counted toward bookings or installs)
- not a shop notification (no shop is contacted, ever)
- not a promise of availability

The one number it does produce is demand per city, which is what decides where shops get onboarded.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import City, InterestRegistration
import leads as lead_rules
import attribution as attribution_rules

CONSENT_TEXT = "I agree to be contacted when Tires4Today opens in my city."
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
LOCALES = ("en-CA", "fr-CA")


class InterestValidationError(ValueError):
    """Something the driver can fix, reported the same way the lead route reports problems."""

    def __init__(self, problems: list[dict]):
        self.problems = problems
        super().__init__("; ".join(f"{p['field']}: {p['message']}" for p in problems))


def _clean(value, limit: int = 200) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return value.strip()[:limit]


def validate(session: Session, body: dict) -> tuple[City, dict, list[dict]]:
    """Returns the city, the cleaned values and any problems. Raises nothing for bad input."""
    problems: list[dict] = []

    slug = _clean(body.get("city"), 120).lower()
    city = session.scalar(select(City).where(City.slug == slug)) if slug else None
    if city is None:
        problems.append({"field": "city", "message": "Choose the city you would like to hear about."})
    elif city.launch_status == "live":
        problems.append({
            "field": "city",
            "message": f"Tire match is already open in {city.name}. Start a request instead.",
        })
    elif not city.public_listing_enabled:
        problems.append({"field": "city", "message": "We are not collecting interest for that city."})

    values = {
        "firstName": _clean(body.get("first_name"), 80),
        "email": _clean(body.get("email")),
        "phone": _clean(body.get("phone"), 32),
        "locale": _clean(body.get("locale"), 10) or (city.default_locale if city else "en-CA"),
        "notes": _clean(body.get("notes"), 500),
        "consent": body.get("consent") is True,
    }

    if not values["email"] and not values["phone"]:
        problems.append({"field": "email", "message": "Leave an email or a mobile number so we can reach you."})
    if values["email"] and not EMAIL_RE.match(values["email"]):
        problems.append({"field": "email", "message": "That email address does not look right."})

    phone = ""
    if values["phone"]:
        phone = lead_rules.normalize_phone(values["phone"])
        if not phone:
            problems.append({"field": "phone", "message": "Enter a 10-digit Canadian or US mobile number."})
    if values["locale"] not in LOCALES:
        values["locale"] = "en-CA"
    if not values["consent"]:
        problems.append({"field": "consent", "message": "We need your agreement before we can contact you."})

    values["phone"] = phone
    values["email"] = values["email"].lower()
    return city, values, problems


def _existing(session: Session, city: City, values: dict) -> Optional[InterestRegistration]:
    """Same person asking twice about the same city is one registration, not two."""
    q = select(InterestRegistration).where(InterestRegistration.city_id == city.id)
    rows = session.scalars(q.order_by(InterestRegistration.created_at.desc())).all()
    for row in rows:
        if values["email"] and row.email and row.email.lower() == values["email"]:
            return row
        if values["phone"] and row.phone and row.phone == values["phone"]:
            return row
    return None


def create(session: Session, body: dict) -> tuple[InterestRegistration, bool]:
    """201 for a new registration, True; an existing one comes back with False."""
    city, values, problems = validate(session, body)
    if problems:
        raise InterestValidationError(problems)

    existing = _existing(session, city, values)
    if existing is not None:
        return existing, False

    attribution = body.get("attribution")
    registration = InterestRegistration(
        city_id=city.id,
        first_name=values["firstName"] or None,
        email=values["email"] or None,
        phone=values["phone"] or None,
        consent_given=True,
        consent_text=CONSENT_TEXT,
        locale=values["locale"],
        attribution_raw=attribution_rules.clean(attribution),
    )
    session.add(registration)
    session.commit()
    session.refresh(registration)
    return registration, True


def serialize(registration: InterestRegistration, city: Optional[City] = None) -> dict:
    return {
        "id": str(registration.id),
        "created_at": registration.created_at.isoformat() if registration.created_at else None,
        "city": city.name if city else None,
        "city_slug": city.slug if city else None,
        "city_status": city.launch_status if city else None,
        "first_name": registration.first_name,
        "email": registration.email,
        "phone": registration.phone,
        "phone_display": lead_rules.format_phone(registration.phone) if registration.phone else None,
        "locale": registration.locale,
        "consent_text": registration.consent_text,
        "attribution": registration.attribution_raw or {},
    }


def confirmation_for(registration: InterestRegistration, city: City) -> dict:
    name = f", {registration.first_name}" if registration.first_name else ""
    return {
        "city": city.name,
        "message": (
            f"Thanks{name}. We will let you know when tire match opens in {city.name}.\n\n"
            "That is the only thing we will send you, and you can ask us to stop at any time."
        ),
    }


def demand_by_city(session: Session) -> list[dict]:
    """The shop-onboarding signal: how many drivers are waiting, city by city."""
    rows = session.scalars(
        select(InterestRegistration).order_by(InterestRegistration.created_at.desc())
    ).all()
    cities = {city.id: city for city in session.scalars(select(City)).all()}
    counts: dict = {}
    for row in rows:
        counts.setdefault(row.city_id, []).append(row)
    summary = []
    for city_id, registrations in counts.items():
        city = cities.get(city_id)
        summary.append({
            "city": city.name if city else None,
            "city_slug": city.slug if city else None,
            "city_status": city.launch_status if city else None,
            "count": len(registrations),
            "latest_at": max((r.created_at for r in registrations if r.created_at), default=None),
        })
    summary.sort(key=lambda item: item["count"], reverse=True)
    for item in summary:
        if isinstance(item["latest_at"], datetime):
            item["latest_at"] = item["latest_at"].isoformat()
    return summary
