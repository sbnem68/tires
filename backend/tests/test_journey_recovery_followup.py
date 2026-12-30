"""Cross-flow regressions for the review-only journey-recovery follow-up."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

import driver_followups
import intake
import notifications
import quotes
import routing
from models import DriverFollowup, LeadEvent, Quote
from test_checkpoint9_shop_reply import (
    ADMIN, asked_lead, client, make_lead, make_offer, make_shop, session,
)


def test_desk_choice_survives_ask_and_auto_quote(client, session):
    shop = make_shop(session)
    original = make_offer(session, shop, cents=42000)
    original.brand_tier = "semi_known"
    session.flush()
    chosen = make_offer(session, shop, cents=59000)
    chosen.brand = "Toyo"
    lead = make_lead(session, selected_offer_id=original.id)
    routing.assign(session, lead, str(shop.id), str(chosen.id))
    routing.send_alert(session, lead)
    reply = client.get(f"/api/public/shop-reply/{lead.ask_reply_token}").json()
    assert reply["offer"]["brand"] == "Toyo"
    assert reply["offer"]["price_all_in_cents"] == 59000
    answer = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "confirmed"})
    assert answer.status_code == 200, answer.text
    quote = session.scalar(select(Quote).where(Quote.lead_id == lead.id))
    assert quote.offer_id == chosen.id
    assert quote.brand == "Toyo" and quote.price_all_in_cents == 59000
    assert lead.selected_offer_id == original.id


def test_unavailable_task_survives_reassignment_and_manual_resolution(client, session):
    shop, lead = asked_lead(session)
    answer = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "unavailable"})
    assert answer.status_code == 200
    task = session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id))
    assert task and task.resolved_at is None
    other = make_shop(session)
    offer = make_offer(session, other)
    routing.assign(session, lead, str(other.id), str(offer.id))
    session.flush()
    assert task.resolved_at is None
    from desk import today
    assert any(row["id"] == str(task.id) for row in today(session, "hamilton")["driver_followups"])
    result = client.post(f"/api/admin/driver-followups/{task.id}/resolve", headers=ADMIN,
                         json={"note": "Called driver and explained; they want another option."})
    assert result.status_code == 200, result.text
    session.refresh(task)
    assert task.resolution == "manual_contact"


def test_outbox_does_not_claim_console_delivery_and_manual_task_survives(client, session):
    shop, lead = asked_lead(session)
    client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "unavailable"})
    task = session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id))
    driver_followups.process_one(session, task.id)
    session.refresh(task)
    assert task.resolved_at is None
    assert "transport" in task.last_error.lower()


def test_shop_hub_retraction_is_explicit_and_cross_shop_isolated(client, session):
    shop, lead = asked_lead(session)
    token = intake.issue_token(session, shop)
    other_token = intake.issue_token(session, make_shop(session))
    assert client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "confirmed"}).status_code == 200
    listed = intake.retractable_requests_for_shop(session, shop)
    assert [r["id"] for r in listed] == [str(lead.id)]
    assert "driver@example.com" not in str(listed)
    path = f"/api/shop/{token}/requests/{lead.id}/answer"
    assert client.post(path, json={"outcome": "unavailable"}).status_code == 409
    foreign = client.post(f"/api/shop/{other_token}/requests/{lead.id}/answer",
                          json={"outcome": "unavailable", "retract_confirmed": True})
    assert foreign.status_code == 404
    result = client.post(path, json={"outcome": "unavailable", "retract_confirmed": True})
    assert result.status_code == 200, result.text
    session.refresh(lead)
    assert lead.shop_confirmation["outcome"] == "unavailable"


def test_booked_retraction_requires_reconciliation_and_hides_old_visit(client, session):
    shop, lead = asked_lead(session)
    url = f"/api/public/shop-reply/{lead.ask_reply_token}/answer"
    assert client.post(url, json={"outcome": "confirmed"}).status_code == 200
    quote = session.scalar(select(Quote).where(Quote.lead_id == lead.id))
    quote.status = "accepted"
    quote.accepted_at = datetime.now(timezone.utc)
    quote.appointment_at = datetime.now(timezone.utc) + timedelta(days=1)
    lead.status = "booked"
    lead.released_at = datetime.now(timezone.utc)
    lead.arrival_reference = "T4T-TEST99"
    session.flush()
    assert client.post(url, json={"outcome": "unavailable", "retract_confirmed": True}).status_code == 200
    # The withdrawn yes must stop naming this shop and stop any check-in: a retraction is not a release.
    session.refresh(lead)
    assert lead.released_at is None and lead.arrival_reference is None
    assert not any(v["lead_id"] == str(lead.id) for v in intake.upcoming_visits_for_shop(session, shop))
    recover = f"/api/admin/leads/{lead.id}/withdrawn-booking/recover"
    assert client.post(recover, headers=ADMIN, json={"driver_contacted": True}).status_code == 409
    result = client.post(recover, headers=ADMIN, json={"driver_contacted": True, "shop_contacted": True,
                          "note": "Spoke to driver and shop; old appointment will not proceed."})
    assert result.status_code == 200, result.text
    session.refresh(lead)
    assert lead.status == "matched" and lead.released_at is None and lead.arrival_reference is None
    retracted = session.scalar(select(LeadEvent).where(LeadEvent.lead_id == lead.id,
                                                       LeadEvent.event_type == "shop_availability_retracted"))
    assert retracted.payload["old_arrival_reference"] == "T4T-TEST99"
    # A later booking must not release the old quote's shop or the new arrival code through the old link.
    lead.status = "booked"
    lead.released_at = datetime.now(timezone.utc)
    lead.arrival_reference = "T4T-NEW999"
    assert quotes.public_state(session, quote)["released"] is False


def test_success_then_failed_resend_distinguishes_earlier_acceptance(session):
    shop, lead = asked_lead(session)
    routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 52000})
    quotes.create(session, lead)
    quote = session.scalar(select(Quote).where(Quote.lead_id == lead.id))
    now = datetime.now(timezone.utc)
    session.add_all([
        LeadEvent(lead_id=lead.id, event_type="quote_sent", created_at=now - timedelta(seconds=2),
                  payload={"quote_id": str(quote.id), "transport": "smtp", "delivered": True}),
        LeadEvent(lead_id=lead.id, event_type="quote_resent", created_at=now - timedelta(seconds=1),
                  payload={"quote_id": str(quote.id), "transport": "smtp", "delivered": False}),
    ])
    session.flush()
    state = quotes.email_state(session, quote, lead)
    assert state["ever_provider_accepted"] is True
    assert state["delivery_status"] == "failed" and state["emailed"] is False


def test_provider_acceptance_resolves_after_worker_runs(client, session, monkeypatch):
    import emails
    shop, lead = asked_lead(session)
    client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "unavailable"})
    task = session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id))
    sent = []
    monkeypatch.setattr(notifications, "transport_name", lambda: "smtp")
    monkeypatch.setattr(emails, "send", lambda *args, **kwargs: sent.append(kwargs) or {"ok": True, "transport": "smtp"})
    assert task.resolved_at is None and sent == []
    driver_followups.process_one(session, task.id)
    session.refresh(task)
    assert task.resolution == "provider_accepted" and len(sent) == 1
    assert "No alternative price or appointment is confirmed" in sent[0]["body"]
    assert driver_followups.process_one(session, task.id) is False
    assert len(sent) == 1


def test_a_rolled_back_answer_does_not_leave_a_sendable_job(session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    lead = make_lead(session)
    routing.assign(session, lead, str(shop.id), str(offer.id))
    session.flush()
    with session.begin_nested() as nested:
        routing.notify_unavailable(session, lead)
        assert session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id))
        nested.rollback()
    assert session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id)) is None


def test_stale_followup_is_not_automatically_sent_after_reassignment(client, session, monkeypatch):
    import emails
    shop, lead = asked_lead(session)
    client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "unavailable"})
    task = session.scalar(select(DriverFollowup).where(DriverFollowup.lead_id == lead.id))
    other = make_shop(session)
    offer = make_offer(session, other)
    routing.assign(session, lead, str(other.id), str(offer.id))
    calls = []
    monkeypatch.setattr(notifications, "transport_name", lambda: "smtp")
    monkeypatch.setattr(emails, "send", lambda *args, **kwargs: calls.append(kwargs))
    driver_followups.process_one(session, task.id)
    session.refresh(task)
    assert not calls and task.resolved_at is None
    assert "manually" in task.last_error


def test_mismatched_size_is_not_silently_turned_into_a_quote(client, session):
    shop, lead = asked_lead(session)
    offer = session.get(__import__('models').ShopOffer, lead.assigned_offer_id)
    offer.tire_sizes = ["205/55R16"]
    session.flush()
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "confirmed"})
    assert response.status_code == 200
    assert session.scalar(select(Quote).where(Quote.lead_id == lead.id)) is None


def test_legacy_offer_repair_requires_verification_and_correct_shop(client, session):
    shop, lead = asked_lead(session)
    assert client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "confirmed"}).status_code == 200
    original = lead.assigned_offer_id
    lead.assigned_offer_id = None
    other_offer = make_offer(session, make_shop(session))
    session.flush()
    url = f"/api/admin/leads/{lead.id}/verify-legacy-offer"
    assert client.post(url, headers=ADMIN, json={"offer_id": str(original)}).status_code == 422
    assert client.post(url, headers=ADMIN, json={"verified": True, "offer_id": str(other_offer.id)}).status_code == 409
    result = client.post(url, headers=ADMIN, json={"verified": True, "offer_id": str(original)})
    assert result.status_code == 200, result.text
    assert client.post(url, headers=ADMIN, json={"verified": True, "offer_id": str(original)}).status_code == 409
    assert session.scalar(select(LeadEvent).where(LeadEvent.lead_id == lead.id,
        LeadEvent.event_type == "legacy_offer_verified")) is not None


def test_a_historical_backfill_task_never_owns_the_desk_headline(session):
    from desk import today
    shop, lead = asked_lead(session)
    history = DriverFollowup(lead_id=lead.id, shop_id=lead.assigned_shop_id, was_booked=True,
                             next_attempt_at=datetime.now(timezone.utc) + timedelta(days=36500),
                             last_error="Historical update: verify driver contact manually.")
    session.add(history)
    session.flush()
    assert "withdrawn booking" not in today(session, "hamilton")["headline"].lower()
    history.next_attempt_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    session.flush()
    assert "withdrawn booking" in today(session, "hamilton")["headline"].lower()


def test_an_unparseable_listing_size_does_not_block_a_real_quote(client, session):
    shop, lead = asked_lead(session)
    offer = session.get(__import__('models').ShopOffer, lead.assigned_offer_id)
    offer.tire_sizes = ["35X12.50R20"]
    session.flush()
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer", json={"outcome": "confirmed"})
    assert response.status_code == 200, response.text
    assert session.scalar(select(Quote).where(Quote.lead_id == lead.id)) is not None
