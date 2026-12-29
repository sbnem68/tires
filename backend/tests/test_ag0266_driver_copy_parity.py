"""AG-0266 regression test: driver quote emails use clear Canadian installed phrasing and honest confirmations."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import notifications  # noqa: E402


def test_driver_quote_email_uses_installed_language_and_honest_confirmation(monkeypatch):
    monkeypatch.setattr(notifications, "public_app_url", lambda: "https://tires4today.ca")
    now = datetime(2026, 12, 29, 15, 0, tzinfo=timezone.utc)
    lead = SimpleNamespace(first_name="Alex", vehicle_year=2020, vehicle_make="Honda",
                           vehicle_model="Civic", vehicle_trim=None)
    quote = SimpleNamespace(
        price_all_in_cents=62000,
        tire_count=4,
        brand="Michelin",
        tire_size="205/55R16",
        condition="new",
        appointment_at=now + timedelta(days=1),
        expires_at=now + timedelta(days=3),
        public_token="tok-ag0266",
    )
    body = notifications.driver_quote_text(
        lead,
        quote,
        "Verified Partner · Ottawa (K1G)",
        "Ottawa",
        checked={"confirmed_at": now.isoformat()},
        identity_hidden=True,
    )
    assert "$620.00 all-in, installed" in body
    assert "Offered install time:" in body
    assert "Confirmed by the shop at" in body
    assert "fitted" not in body
    assert "with the set in hand" not in body
