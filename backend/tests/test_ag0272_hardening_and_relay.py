"""AG-0272 regression tests: shop-facing hardening.

Daily install-capacity awareness and the booking guard, 4h silent-shop escalation with backup
rescue partners, multi-match Rack Drop links, upload limits and Shop.payment_email wiring.
"""
import io
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import shop_clock  # noqa: E402
import audience  # noqa: E402
import desk  # noqa: E402
import intake  # noqa: E402
import notifications  # noqa: E402
import offers as offer_rules  # noqa: E402
import photos as photo_rules  # noqa: E402
import relay  # noqa: E402
import routing  # noqa: E402
import server  # noqa: E402
import throttle  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, EmailMessage, Lead, Quote, Shop, ShopOffer  # noqa: E402

SIZE = "235/55R18"


def _appt(days_ahead: int = 1) -> str:
    """An appointment slot far enough ahead that the booking gate never calls it the past."""
    return (datetime.now(timezone.utc) + timedelta(days=days_ahead)).replace(microsecond=0).isoformat()

ADMIN = {"Authorization": "Bearer ag0268-test-token"}


@pytest.fixture()
def session():
    conn = engine.connect()
    trans = conn.begin()
    s = Session(bind=conn, join_transaction_mode="create_savepoint")
    try:
        yield s
    finally:
        s.close()
        trans.rollback()
        conn.close()


@pytest.fixture()
def client(session, monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "ag0268-test-token")
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("NOTIFY_TRANSPORT", "console")
    monkeypatch.setenv("PUBLIC_APP_URL", "https://tires4today.test")
    monkeypatch.setenv("TIRES4TODAY_MAILING_ADDRESS", "100 Main St W, Hamilton, ON L8P 1H6")
    notifications.reset_outbox()
    throttle.shop_writes.reset()
    throttle.shop_uploads.reset()
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()
        notifications.reset_outbox()
        throttle.shop_writes.reset()
        throttle.shop_uploads.reset()


def _city(session, slug="ottawa"):
    return session.query(City).filter_by(slug=slug).one()


def _make_shop(session, city_slug="ottawa", name=None, capacity=4, email="shop@example.com"):
    c = _city(session, city_slug)
    shop = Shop(
        city_id=c.id,
        name=name or f"Shop {uuid.uuid4().hex[:6]}",
        slug=f"s-{uuid.uuid4().hex[:8]}",
        status="active",
        email=email,
        phone="+16135550100",
        address="100 Bank St",
        postal_code="K1P 1J1",
        install_capacity_per_day=capacity,
        sells_used_tires=True,
        is_demo=False,
    )
    session.add(shop)
    session.flush()
    return shop


def _make_offer(session, shop, size=SIZE, cents=56000, brand="Michelin", condition="new"):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id,
        package_type="set_of_4",
        tire_count=4,
        brand=brand,
        brand_tier="well_known",
        tire_type="all_season",
        condition=condition,
        tire_sizes=[size],
        price_all_in_cents=cents,
        status="active",
        valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=6),
        confirmed_at=now,
        price_week_start=offer_rules.week_start(now),
        confirmed_via="admin",
        is_demo=False,
    )
    session.add(offer)
    session.flush()
    return offer


def _make_lead(session, city_slug="ottawa", size=SIZE, status="new"):
    now = datetime.now(timezone.utc)
    lead = Lead(
        idempotency_key=str(uuid.uuid4()),
        status=status,
        requested_city_id=_city(session, city_slug).id,
        need_type="buy_4",
        tire_size=size,
        tire_size_normalized=offer_rules.normalize_size(size),
        tire_type="all_season",
        first_name="Alex",
        phone="+16135550142",
        email="alex@example.com",
        preferred_contact_method="email",
        consent_given=True,
        consent_text="I agree to be contacted about my tire request.",
        consent_at=now,
        is_demo=False,
    )
    session.add(lead)
    session.flush()
    return lead


def _book_lead(client, session, shop, offer, appt_iso, override=False):
    lead = _make_lead(session)
    routing.assign(session, lead, str(shop.id), str(offer.id))
    routing.mark_asked(session, lead, "phone")
    routing.record_answer(
        session,
        lead,
        {"outcome": "confirmed", "price_all_in_cents": offer.price_all_in_cents, "appointment_at": appt_iso},
    )
    session.flush()
    q_res = client.post(f"/api/admin/leads/{lead.id}/quote", headers=ADMIN, json={})
    assert q_res.status_code == 200, q_res.text
    quote_id = q_res.json()["current_quote"]["id"]
    assert client.post(f"/api/admin/quotes/{quote_id}/accept", headers=ADMIN, json={}).status_code == 200
    body = {"appointment_at": appt_iso}
    if override:
        body.update({"override_capacity": True, "shop_confirmed_capacity": True,
                     "note": "Counter confirmed the additional slot."})
    return lead, client.post(f"/api/admin/leads/{lead.id}/booking", headers=ADMIN, json=body)


def test_security_headers_and_https_hsts_present_on_responses(client):
    res = client.get("/api/health", headers={"x-forwarded-proto": "https"})
    assert res.status_code == 200
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert res.headers.get("x-frame-options") == "SAMEORIGIN"
    assert "geolocation=()" in (res.headers.get("permissions-policy") or "")
    assert "max-age=31536000" in (res.headers.get("strict-transport-security") or "")
    # Default wildcard CORS must not advertise allow_credentials=True.
    if "*" in server._cors_origins:
        assert server._cors_allow_credentials is False


def test_shop_portal_write_throttle_and_oversized_upload_guard(client, session, monkeypatch):
    shop = _make_shop(session)
    offer = _make_offer(session, shop)
    token = intake.issue_token(session, shop)
    session.flush()

    tiny_limiter = throttle.Attempts(limit=2, window=600)
    monkeypatch.setattr(throttle, "shop_writes", tiny_limiter)

    assert client.post(f"/api/shop/{token}/step", json={"step": 1}).status_code == 200
    assert client.post(f"/api/shop/{token}/step", json={"step": 2}).status_code == 200
    throttled = client.post(f"/api/shop/{token}/step", json={"step": 3})
    assert throttled.status_code == 429
    assert "retry-after" in throttled.headers

    # Oversized upload fails cleanly at MAX_UPLOAD_BYTES without loading unbounded memory.
    big = io.BytesIO(b"x" * (photo_rules.MAX_UPLOAD_BYTES + 1024))
    up = client.post(
        f"/api/shop/{token}/offers/{offer.id}/photos",
        files={"file": ("huge.jpg", big, "image/jpeg")},
    )
    assert up.status_code == 400
    assert "8 MB" in up.json()["detail"]


def test_daily_capacity_guard_blocks_overbooking_until_overridden_and_deprioritizes_full_shop(client, session):
    full_shop = _make_shop(session, name="One-Bay Busy Shop", capacity=1)
    open_shop = _make_shop(session, name="Open-Bay Backup Shop", capacity=4)
    offer_full = _make_offer(session, full_shop, cents=50000)
    _make_offer(session, open_shop, cents=52000)

    appt_iso = _appt(1)
    _, first_book = _book_lead(client, session, full_shop, offer_full, appt_iso)
    assert first_book.status_code == 200, first_book.text

    # Second booking on the exact same local day is blocked with 409 unless override_capacity=true.
    lead2, second_book = _book_lead(client, session, full_shop, offer_full, appt_iso)
    assert second_book.status_code == 409
    assert "1/1 installs booked" in second_book.json()["detail"]

    incomplete = client.post(f"/api/admin/leads/{lead2.id}/booking", headers=ADMIN,
                             json={"appointment_at": appt_iso, "override_capacity": True})
    assert incomplete.status_code == 409

    override_res = client.post(
        f"/api/admin/leads/{lead2.id}/booking",
        headers=ADMIN,
        json={"appointment_at": appt_iso, "override_capacity": True,
              "shop_confirmed_capacity": True, "note": "Counter confirmed additional slot."},
    )
    assert override_res.status_code == 200, override_res.text

    # When a shop is full today, relay.queue prefers the open-bay partner even if slightly pricier.
    today_appt = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat()
    _, today_book = _book_lead(client, session, full_shop, offer_full, today_appt, override=True)
    assert today_book.status_code == 200, today_book.text
    fresh = _make_lead(session)
    session.flush()
    q = relay.queue(session, city_slug="ottawa")
    row = next(w for w in q["waiting"] if w["lead_id"] == str(fresh.id))
    assert row["recommended"]["shop_id"] == str(open_shop.id)


def test_four_hour_silent_shop_triggers_escalation_and_attaches_backup_partners(session):
    now = datetime.now(timezone.utc)
    quiet = _make_shop(session, name="Quiet Shop")
    backup = _make_shop(session, name="Ready Backup Shop")
    _make_offer(session, quiet, cents=50000)
    _make_offer(session, backup, cents=53000)

    lead = _make_lead(session)
    routing.assign(session, lead, str(quiet.id))
    routing.mark_asked(session, lead, "phone")
    lead.shop_alert_sent_at = shop_clock.shift_back(now, 300)
    session.flush()

    day = desk.today(session, city_slug="ottawa")
    assert day["counts"]["chase"] == 1
    assert day["counts"]["escalate"] == 1
    chased = next(c for c in day["chase"] if c["lead_id"] == str(lead.id))
    assert chased["escalate"] is True
    assert any(a["shop_id"] == str(backup.id) for a in chased["alternatives"])


def test_multi_match_rack_drop_links_every_offer_and_browse_page(client, session):
    ottawa = _city(session, "ottawa")
    now = datetime.now(timezone.utc)
    ottawa.public_listing_enabled = True
    ottawa.launch_status = "live"
    ottawa.launch_approved_by = "operator"
    ottawa.launch_approved_at = now
    ottawa.launched_at = now

    shop = _make_shop(session, city_slug="ottawa", name="Multi Match Tire")
    offer1 = _make_offer(session, shop, cents=52000, brand="Michelin", condition="new")
    offer2 = _make_offer(session, shop, cents=34000, brand="Goodyear", condition="used")

    lead = _make_lead(session, city_slug="ottawa")
    lead.marketing_opt_in = True
    lead.marketing_opt_in_text = notifications.MARKETING_CONSENT_TEXT
    lead.marketing_opt_in_at = now
    session.flush()
    audience.upsert_from_lead(session, lead, now=now)

    res = audience.send_rack_drop(session, shop, now=now)
    assert res["sent"] == 1
    sent_mail = session.query(EmailMessage).filter_by(kind="driver_rack_drop", shop_id=shop.id).one()
    assert f"offer={offer1.id}" in sent_mail.body
    assert f"offer={offer2.id}" in sent_mail.body
    assert "/ottawa/tires/235-55r18" in sent_mail.body
    assert shop.name not in sent_mail.body


def test_payment_email_wired_through_shop_update_and_referrals(client, session):
    shop = _make_shop(session, name="Billing Email Shop")
    offer = _make_offer(session, shop)

    bad = client.patch(f"/api/admin/shops/{shop.id}", headers=ADMIN, json={"payment_email": "not-an-email"})
    assert bad.status_code == 422

    ok = client.patch(
        f"/api/admin/shops/{shop.id}",
        headers=ADMIN,
        json={"payment_email": "ap@billing-shop.test"},
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["shop"]["payment_email"] == "ap@billing-shop.test"

    lead, book_res = _book_lead(client, session, shop, offer, _appt(2))
    assert book_res.status_code == 200
    assert client.post(f"/api/admin/leads/{lead.id}/visit", headers=ADMIN, json={"came": True, "early_override": True, "note": "Test: driver arrived early"}).status_code == 200

    refs = client.get("/api/admin/referrals", headers=ADMIN).json()["installs"]
    match = next(r for r in refs if r["shop"]["id"] == str(shop.id))
    assert match["shop"]["payment_email"] == "ap@billing-shop.test"

@pytest.mark.parametrize("capacity", [0, None])
def test_booking_unknown_or_zero_capacity_requires_recorded_shop_confirmation(client, session, capacity):
    shop = _make_shop(session, name="Capacity needs checking", capacity=capacity)
    offer = _make_offer(session, shop)
    lead, response = _book_lead(client, session, shop, offer, _appt())
    assert response.status_code == 409
    booked = client.post(f"/api/admin/leads/{lead.id}/booking", headers=ADMIN, json={
        "appointment_at": _appt(), "override_capacity": True,
        "shop_confirmed_capacity": True, "note": "Counter confirmed this specific visit",
    })
    assert booked.status_code == 200, booked.text
    from models import LeadEvent
    event = session.query(LeadEvent).filter_by(lead_id=lead.id, event_type="booking_capacity_override").one()
    assert event.payload["shop_confirmed"] is True
    assert "Counter confirmed" in event.notes


@pytest.mark.parametrize("date, start, end", [
    ((2026, 3, 8), "2026-03-08T05:00:00+00:00", "2026-03-09T04:00:00+00:00"),  # fixed date: Toronto spring DST transition
    ((2026, 11, 1), "2026-11-01T04:00:00+00:00", "2026-11-02T05:00:00+00:00"),  # fixed date: Toronto fall DST transition
])
def test_capacity_day_uses_both_local_midnights_on_dst_transition(date, start, end):
    from unittest.mock import Mock
    import quotes
    session = Mock()
    session.scalar.return_value = 0
    quotes.booked_count_for_day(session, uuid.uuid4(), datetime(*date, 16, tzinfo=timezone.utc), "America/Toronto")
    params = session.scalar.call_args.args[0].compile().params.values()
    values = {value.isoformat() for value in params if isinstance(value, datetime)}
    assert values == {start, end}


def test_closed_market_does_not_claim_offer_is_live_or_send_live_email(session, monkeypatch):
    import emails
    shop = _make_shop(session)
    offer = _make_offer(session, shop)
    city = session.get(City, shop.city_id)
    city.public_listing_enabled = False
    session.flush()
    email_send = pytest.MonkeyPatch()
    sent = []
    email_send.setattr(emails, "send", lambda *a, **k: sent.append(True))
    try:
        result = intake.serialize_offer(offer, session=session, shop=shop)
        assert "not currently showing" in result["state_label"]
        assert result["review_stage"]["key"] == "not_visible"
        assert emails.shop_went_live(session, shop) is None
        assert not sent
    finally:
        email_send.undo()


def test_city_matching_does_not_choose_an_ambiguous_name():
    from types import SimpleNamespace
    from unittest.mock import Mock
    import shop_apply
    ontario = SimpleNamespace(name="Springfield", slug="springfield-on", province_code="ON")
    ohio = SimpleNamespace(name="Springfield", slug="springfield-oh", province_code="OH")
    session = Mock()
    session.scalars.return_value.all.return_value = [ontario, ohio]
    assert shop_apply._match_city(session, "Springfield") is None
    assert shop_apply._match_city(session, "Springfield", region="Ohio") is ohio
    assert shop_apply._match_city(session, "Springfield", region="Ontario") is ontario


def test_failed_reminder_does_not_block_other_waiting_lead(monkeypatch):
    from types import SimpleNamespace
    import nudges
    first = SimpleNamespace(id=uuid.uuid4(), tire_size_normalized=SIZE, tire_size=SIZE)
    second = SimpleNamespace(id=uuid.uuid4(), tire_size_normalized=SIZE, tire_size=SIZE,
                             shop_alert_sent_at=datetime.now(timezone.utc) - timedelta(hours=5))
    attempts = [SimpleNamespace(outcome="sent", payload={"lead_id": str(first.id)}),
                SimpleNamespace(outcome="failed", payload={"lead_id": str(second.id)})]
    monkeypatch.setattr(nudges, "_waiting_leads", lambda *args: [first, second])
    monkeypatch.setattr(nudges, "_price_lapsed", lambda *args: True)
    monkeypatch.setattr(nudges, "_rows", lambda *args: attempts)
    result = nudges._request_waiting(None, None, datetime.now(timezone.utc))
    assert result["payload"]["lead_id"] == str(second.id)
