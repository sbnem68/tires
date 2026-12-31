"""Driver data deletion, the owner's city switch, and the retry clock."""
import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import func, select

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import city_launch  # noqa: E402
import email_outbox  # noqa: E402
import lead_notifications  # noqa: E402
import notifications  # noqa: E402
import privacy  # noqa: E402
from models import (City, EmailMessage, EmailOutbox, EmailSubscription, InterestRegistration,  # noqa: E402
                    Lead, LeadEvent, Quote)
from test_checkpoint12_admin_accounts import bearer, client, make_account  # noqa: E402,F401
from test_email_outbox import _booking, session  # noqa: E402,F401


def _address():
    return f"erase-{uuid.uuid4().hex[:8]}@example.com"


def _everything(session, email):
    lead, quote, _shop = _booking(session, driver_email=email)
    lead.status = "quoted"
    lead.notes, lead.driver_postal_code = "gate code 12", "L8P 1A1"
    lead.attribution_raw = {"utm_source": "x", "referrer": "y"}
    session.add(LeadEvent(lead_id=lead.id, event_type="note", actor="desk", notes=f"called {email}",
                          payload={"to": email, "shop": "A", "detail": f"mail {email} bounced"}))
    email_outbox.queue_many(session, [{"kind": "driver_release", "to": email,
                                       "subject": "Your visit", "body": f"Hi Driver at {email}",
                                       "lead_id": lead.id}])
    city = lead.requested_city_id
    session.add(InterestRegistration(city_id=city, email=email, consent_given=True, consent_text="ok"))
    session.add(EmailSubscription(email=email, unsubscribe_token=uuid.uuid4().hex))
    session.flush()
    return lead, quote


def test_erasing_removes_the_driver_and_keeps_the_records(session):
    email = _address()
    lead, quote = _everything(session, email)
    old_token = quote.public_token
    assert session.scalar(select(func.count()).select_from(EmailOutbox)
                          .where(EmailOutbox.lead_id == lead.id)) == 1
    result = privacy.erase(session, "Sam", email=email.upper())
    session.expire_all()

    assert result["requests"] == 1 and result["waitlist_entries"] == 1
    lead = session.get(Lead, lead.id)
    assert (lead.first_name, lead.phone, lead.notes, lead.driver_postal_code) == (None,) * 4
    assert lead.email.endswith("@erased.invalid") and lead.attribution_raw == {}
    assert lead.status == "lost" and lead.consent_given
    assert session.get(Quote, quote.id).price_all_in_cents == 64000
    assert session.get(Quote, quote.id).public_token != old_token
    assert not session.scalar(select(func.count()).select_from(EmailOutbox)
                              .where(EmailOutbox.lead_id == lead.id))
    for row in session.scalars(select(EmailMessage).where(EmailMessage.lead_id == lead.id)):
        assert email not in json.dumps([row.to_address, row.subject, row.body, row.dedupe_key])
    events = session.scalars(select(LeadEvent).where(LeadEvent.lead_id == lead.id)).all()
    assert email not in json.dumps([[e.notes, e.payload] for e in events])
    assert any(e.event_type == "personal_data_erased" and e.actor == "Sam" for e in events)
    assert privacy.preview(session, email=email)["requests"] == []


def test_a_phone_number_finds_the_request_however_it_is_typed(session):
    lead, _quote, _shop = _booking(session, driver_email=_address())
    lead.phone = "+19055550142"
    session.flush()
    found = privacy.preview(session, phone="(905) 555-0142")
    assert [r["reference"] for r in found["requests"]] == [str(lead.id)[:8].upper()]


def test_a_booked_visit_has_to_be_settled_first(session):
    email = _address()
    lead, _quote, _shop = _booking(session, driver_email=email)
    lead.status = "booked"
    session.flush()
    with pytest.raises(privacy.ErasureError) as refused:
        privacy.erase(session, "Sam", email=email)
    assert refused.value.status == 409 and lead.email == email


@pytest.mark.parametrize("email,phone", [("", ""), ("abc", ""), ("", "555"),
                                         ("a@erased.invalid", "")])
def test_a_vague_identifier_is_refused(session, email, phone):
    with pytest.raises(privacy.ErasureError):
        privacy.preview(session, email, phone)


def test_only_an_owner_can_erase_and_must_type_the_word(client, session):
    _, owner = make_account(client)
    _, operator = make_account(client, name="Chris", role="operator", as_token=owner)
    email = _address()
    _everything(session, email)
    body = {"email": email, "confirm": "DELETE"}
    assert client.post("/api/admin/privacy/erase", json=body,
                       headers=bearer(operator)).status_code == 403
    assert client.post("/api/admin/privacy/erase", json={"email": email},
                       headers=bearer(owner)).status_code == 422
    assert client.post("/api/admin/privacy/preview", json={"email": email},
                       headers=bearer(owner)).json()["waitlist_entries"] == 1
    assert client.post("/api/admin/privacy/erase", json=body, headers=bearer(owner)).status_code == 200
    assert client.post("/api/admin/privacy/erase", json=body, headers=bearer(owner)).status_code == 404


def test_an_owner_opens_and_closes_a_city(client, session):
    _, owner = make_account(client)
    _, operator = make_account(client, name="Chris", role="operator", as_token=owner)
    city = session.scalar(select(City).where(City.launch_status == "planned"))
    indexed = city.seo_indexable
    url = f"/api/admin/cities/{city.slug}"

    assert client.post(f"{url}/open", headers=bearer(operator)).status_code == 403
    opened = client.post(f"{url}/open", headers=bearer(owner)).json()
    assert (opened["launch_status"], opened["public_listing_enabled"]) == ("live", True)
    assert opened["launch_approved_by"] == "Dana" and city.launched_at
    assert city.seo_indexable == indexed

    first_launch = city.launched_at
    closed = client.post(f"{url}/close", headers=bearer(owner)).json()
    assert (closed["launch_status"], closed["public_listing_enabled"]) == ("paused", False)
    client.post(f"{url}/open", headers=bearer(owner))
    assert city.launched_at == first_launch
    assert client.post("/api/admin/cities/nowhere/open", headers=bearer(owner)).status_code == 404


def test_the_worker_retries_queued_mail_on_a_real_transport_only(session, monkeypatch):
    seen = []
    monkeypatch.setattr(email_outbox, "drain", lambda s, limit: seen.append(limit) or [])
    monkeypatch.setattr(notifications, "transport_name", lambda: "console")
    lead_notifications.drain_outbox()
    assert seen == []
    monkeypatch.setattr(notifications, "transport_name", lambda: "resend")
    lead_notifications.drain_outbox()
    assert seen == [20] and lead_notifications.last_drain_at


def test_a_failed_message_is_delivered_by_the_next_tick(session, monkeypatch):
    attempts = []

    def flaky(to, subject, body, headers=None):
        attempts.append(to)
        ok = len(attempts) > 1
        return {"to": to, "subject": subject, "transport": "resend", "ok": ok,
                "error": None if ok else "provider timeout"}

    monkeypatch.setattr(notifications, "_send", flaky)
    queued = email_outbox.queue_many(session, [{"kind": "driver_release", "to": _address(),
                                               "subject": "s", "body": "b"}])[0]
    row = session.get(EmailOutbox, uuid.UUID(queued["id"]))
    start = datetime.now(timezone.utc)
    email_outbox.process_one(session, row.id, start)
    assert row.completed_at is None and row.next_attempt_at <= start + timedelta(minutes=2)
    email_outbox.process_one(session, row.id, start + timedelta(minutes=2))
    assert row.completed_at and len(attempts) == 2


def test_health_reports_the_queue_without_addresses(client):
    queue = client.get("/api/health").json()["email_queue"]
    assert set(queue) == {"pending", "gave_up", "last_run_at"}
