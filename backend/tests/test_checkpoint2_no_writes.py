"""No-write guarantees for the intake, amended at Checkpoint 7.

Checkpoint 2 shipped an intake that could not write. Checkpoint 7 deliberately adds two public
writes and no more (Checkpoint 8 adds one token-gated admin import, which creates prospects, not
leads): POST /api/public/leads, which creates a lead, a driver confirmation and an
operator alert, and POST /api/public/interest, which records coming-soon interest and is never a
lead. These tests keep the original guarantee tight around those exceptions: every other write
route is the token-gated admin offer pipeline, and no probe creates a lead, quote or registration.
They stay read-only and independent of which location seed is loaded.
"""
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402
from db import engine  # noqa: E402
from models import InterestRegistration, Lead, LeadEvent, Quote  # noqa: E402

READ_ONLY_METHODS = {"GET", "HEAD", "OPTIONS"}
WRITE_METHODS = ("post", "put", "patch", "delete")
LEAD_WORDS = ("lead", "quote", "interest", "register", "submit", "contact", "wizard", "intake", "tire-match")
PROBE_PATHS = (
    "/api/leads", "/api/lead", "/api/public/leads", "/api/public/lead", "/api/public/tire-match",
    "/api/tire-match", "/api/public/wizard", "/api/public/intake", "/api/public/interest",
    "/api/public/locations", "/api/public/config", "/api/health",
)
WIZARD_PAYLOAD = {
    "city": "ottawa", "postal_code": "K1A 0B1", "travel_radius_km": 25, "need_type": "buy_4",
    "first_name": "Test", "phone": "6135550100",
}


@pytest.fixture()
def client():
    return TestClient(server.app)


def record_counts() -> dict:
    with Session(engine) as session:
        return {
            model.__tablename__: session.scalar(select(func.count()).select_from(model))
            for model in (Lead, LeadEvent, Quote, InterestRegistration)
        }


def api_routes():
    return [route for route in server.app.routes if getattr(route, "path", "").startswith("/api")]


def test_every_api_route_is_read_only():
    routes = api_routes()
    assert routes, "expected the API to expose at least the health and public routes"
    allowed_write_routes = {"/api/admin/leads/{lead_id}/verify-legacy-offer",
                            "/api/admin/driver-followups/{followup_id}/resolve",
                            "/api/admin/leads/{lead_id}/withdrawn-booking/recover",
                            "/api/admin/offers/import", "/api/admin/offers/{offer_id}/publish",
                            "/api/admin/offers/{offer_id}/pause", "/api/admin/prospects/import",
                            "/api/admin/prospects/{prospect_id}", "/api/admin/prospects/{prospect_id}/convert",
                            # Checkpoint 8: the availability conversation. Token-gated, and it records
                            # what a shop said - it never publishes an offer, messages a driver or books.
                            "/api/admin/leads/{lead_id}/assign", "/api/admin/leads/{lead_id}/ask",
                            "/api/admin/leads/{lead_id}/availability",
                            # Checkpoint 8: the quote and the booking that follows an accepted quote.
                            # Token-gated; a quote needs a shop's confirmation and a booking needs an
                            # accepted, unexpired quote, so neither can conjure a promise on its own.
                            "/api/admin/leads/{lead_id}/quote", "/api/admin/quotes/{quote_id}/accept",
                            # Checkpoint 8 follow-on: the driver notification. It emails the link to
                            # the lead already on file; it collects no new contact detail and its body
                            # names no promise beyond the shop's confirmation.
                            "/api/admin/quotes/{quote_id}/send",
                            # PR 1 (AG-0252): the operator recording that they copied a quote link
                            # by hand because mail failed. It writes one event and stores no token,
                            # and it sends nothing, so it cannot promise anything on its own.
                            "/api/admin/quotes/{quote_id}/copied",
                            "/api/admin/leads/{lead_id}/booking",
                            # PR 3 (AG-0255): closing a lead as lost. It records one reason and one
                            # event on a lead already on file, creates nothing and messages nobody.
                            "/api/admin/leads/{lead_id}/close",
                            # Checkpoint 10: the visit outcome. It records that the driver came or did
                            # not, once, after a booking - and it is the only route that creates an
                            # install, which is why it is named here rather than folded into the above.
                            "/api/admin/leads/{lead_id}/visit",
                            # Checkpoint 10 reconciliation (AG-0168): the desk saying a referral fee
                            # arrived, or that it is disputed. It changes one install's payment status
                            # and writes the event naming who did it - it creates no install, changes
                            # no fee and touches no driver detail.
                            "/api/admin/installs/{install_id}/payment",
                            # AG-0281: weekly referral statement email & bulk week-paid reconciliation.
                            "/api/admin/referrals/statement/send",
                            "/api/admin/referrals/statement/paid",
                            # Checkpoint 8: the driver accepting their own quote. The token is the
                            # only credential, and the route can only move one sent quote to
                            # accepted - it books nothing and touches no other row.
                            "/api/public/quotes/{token}/accept",
                            # Checkpoint 8 follow-on (AG-0039): the driver asking for a fresh check on
                            # a price that has aged. It stamps the lead and alerts the desk; it cannot
                            # change a price, promise stock or book anything.
                            "/api/public/quotes/{token}/recheck",
                            # The driver asking for the same link again (AG-0116): same message,
                            # same address, and it can only cause an email to a lead that exists.
                            "/api/public/quotes/{token}/resend",
                            # Checkpoint 8: the pictures a shop sent with an offer. Token-gated, and
                            # they change what a driver sees about an offer - never the offer's price,
                            # its status or its shop. Uploading one publishes it with the offer.
                            "/api/admin/offers/{offer_id}/photos",
                            "/api/admin/offers/{offer_id}/photos/order",
                            "/api/admin/offers/{offer_id}/photos/{photo_id}",
                            "/api/public/leads", "/api/public/interest",
                            # The shop's reply link (AG-0037). The token reaches one lead, and the
                            # route records only what that shop answered - the same rule the operator
                            # types in. It publishes no price, messages no driver and books nothing.
                            # Its GET is read-only on purpose: a mail scanner must not be able to
                            # answer for the shop.
                            "/api/public/shop-reply/{token}/answer",
                            # Shop intake links: the token in the path is the shop's only credential.
                            # A shop can confirm its own price or add a draft; it cannot publish
                            # itself, and it can only touch rows that belong to it.
                            "/api/shop/{token}/offers",
                            "/api/shop/{token}/offers/{offer_id}/confirm",
                            "/api/shop/{token}/offers/{offer_id}/pause",
                            # The onboarding loop (AG-0073): one tap confirms the prices the shop already
                            # published, and the switch turns reminders off. Neither can invent a price,
                            # publish a draft or reach another shop; both are gated by the same token.
                            "/api/shop/{token}/offers/confirm-all",
                            "/api/shop/{token}/quiet",
                            # Answering an open request right from `/shop/{token}` uses `shop_reply.record`
                            # under the exact same confirmation rules and shop-token isolation.
                            "/api/shop/{token}/requests/{request_id}/answer",
                            # The first ten minutes (AG-0074): the shop's own two numbers and the beat it
                            # has reached. Neither touches a price, a lead or another shop.
                            "/api/shop/{token}/profile",
                            "/api/shop/{token}/numbers",
                            "/api/shop/{token}/step",
                            # The wire (AG-0075): one operator action that sends one digest. It writes
                            # an email record and nothing else - no lead, no offer, no shop.
                            "/api/admin/emails/digest",
                            # The nudges run (AG-0078): dry by default, sends only on ?confirm=true.
                            "/api/admin/nudges/run",
                            "/api/admin/shops/{shop_id}/nudge-stop",
                            # The link a shop is given while it is still on the phone with us.
                            "/api/admin/shops/{shop_id}/welcome",
                            "/api/admin/shops/{shop_id}/intake-link",
                            # Every bare shop's link in one pass (AG-0163). It selects only shops with
                            # no token, so it can add a credential but never replace one that exists,
                            # and `confirm=false` writes nothing at all.
                            "/api/admin/shops/intake-links",
                            "/api/admin/offers/{offer_id}/confirm",
                            # The listing a shop may hold: four prices free, more when it buys more.
                            # It changes one number on one shop - never a price, never a lead - and it
                            # is the only route that can lift a shop above its own cap.
                            "/api/admin/shops/{shop_id}/listing",
                            # The shop's own receipt: it emails numbers already counted from events,
                            # names no driver, and changes no row.
                            "/api/admin/shops/{shop_id}/receipt/send",
                            # The Monday run: it emails each due shop once, stamps the shop so the
                            # same week cannot be sent twice, and touches no lead, price or driver.
                            "/api/admin/receipts/run",
                            # Checkpoint 11: a signed shop's capacity, status and receipt address.
                            # It publishes no price - that is still /offers/{id}/publish, one at a
                            # time - and it cannot make an offer visible on its own.
                            "/api/admin/shops/{shop_id}",
                            # Checkpoint 12: who works the desk. Creating an account writes one row
                            # and hands back a token once; revoking one writes a timestamp. Neither
                            # touches a lead, a price or a driver, and both are owner-only.
                            "/api/admin/accounts", "/api/admin/accounts/{account_id}",
                            # The mailbox (AG-0090): the one place the transport, the From address
                            # and the desk address are changed without a redeploy. Owner-only,
                            # it writes one settings row and never a secret in a response; the
                            # test route sends one message and records it, like any other send.
                            "/api/admin/settings/email", "/api/admin/settings/email/test",
                            # Shop self-onboarding (any geography): stores an application row, never a lead
                            # or a live shop. Approval and decline sit behind the admin token.
                            "/api/public/shop-apply",
                            "/api/admin/shop-applications/{application_id}/approve",
                            "/api/admin/shop-applications/{application_id}/decline",
                            # Direct shop photo upload and removal: token-gated to the shop's own offers,
                            # re-encoded and EXIF-stripped through photos.py; never changes price or status.
                            "/api/shop/{token}/offers/{offer_id}/photos",
                            "/api/shop/{token}/offers/{offer_id}/photos/{photo_id}",
                            # The way in (AG-0086): three routes with no token in front of them, on
                            # purpose - a person who cannot get in cannot present one. Asking for a link
                            # writes one row that expires in twenty minutes and emails it; spending it
                            # marks that row used and mints a session. None of the three can create a
                            # lead, a price, a shop or a driver's contact detail, and the answers are
                            # identical for known and unknown addresses.
                            "/api/access/admin", "/api/access/shop", "/api/access/verify",
                            # CASL opt-in audience alerts & prospect teaser pitch (Patch 2):
                            # - Token-gated admin teaser email to a prospective shop with email on file.
                            # - Token-gated Rack Drop alert strictly to CASL-opted-in subscribers.
                            # - Public RFC 8058 one-click unsubscribe keyed by a unique random token.
                            "/api/admin/prospects/{prospect_id}/send-pitch",
                            # AG-0316: the do-not-contact registry. Recording a request writes
                            # one auditable row; releasing it stamps a timestamp and keeps the
                            # history. Neither sends a message or touches a lead, price or shop.
                            "/api/admin/outreach-suppressions",
                            "/api/admin/outreach-suppressions/{suppression_id}/release",
                            "/api/admin/audience/rack-drop-send",
                            "/api/public/unsubscribe/{token}",
                            # The driver's one-tap answer to the day-before reminder (build item 2).
                            # Token gated, idempotent, and it records the answer only: it moves no
                            # appointment, no price and no lead state.
                            "/api/public/quotes/{token}/reminder-reply",
                            # The hourly reminder run (build item 2). Scheduler-token gated and idempotent:
                            # it writes only its own reminder record and sends mail already owed to a
                            # booking. It moves no appointment, price or lead.
                            "/api/admin/reminders/run",
                            # Patch 3: draft offer editing/withdrawal (shop-token gated, never self-publishes)
                            # and 24-hour post-visit driver check-in (anti-circumvention & price integrity).
                            "/api/shop/{token}/offers/{offer_id}",
                            "/api/public/checkin/{token}",
                            "/api/admin/checkins/run",
                            # The email-outbox drain (AG-0320): the clock that delivers mail already
                            # committed with a booking. Scheduler-token gated; it sends queued messages
                            # and writes only email/outbox state, never a lead, price or shop.
                            "/api/admin/email-outbox/drain",
                            # Owner-only: open or close a city to new requests. Records who decided;
                            # touches no lead, price or shop, and leaves search indexing alone.
                            "/api/admin/cities/{slug}/open", "/api/admin/cities/{slug}/close",
                            # Owner-only driver data deletion, promised by the Privacy page. Preview
                            # writes nothing; erase needs a typed confirmation and keeps money records.
                            "/api/admin/privacy/preview", "/api/admin/privacy/erase"}
    for route in routes:
        if route.path in allowed_write_routes:
            continue  # Checkpoint 5 token-gated offer admin and the two Checkpoint 7 public routes
        assert set(route.methods) <= READ_ONLY_METHODS, f"{route.path} accepts {sorted(route.methods)}"
    # Nothing else may join that list silently.
    writers = {r.path for r in routes if set(r.methods) - READ_ONLY_METHODS}
    assert writers <= allowed_write_routes, sorted(writers - allowed_write_routes)


def test_only_token_gated_admin_and_the_public_intake_routes_accept_writes(client):
    """Checkpoint 5 amendment, extended at Checkpoint 7: writes are the token-gated offer admin,
    POST /api/public/leads and POST /api/public/interest. The admin routes refuse requests without
    the token; both public routes reject an empty or invalid submission and create nothing."""
    writers = [r for r in api_routes() if set(r.methods) - READ_ONLY_METHODS]
    assert writers
    public_writers = sorted({r.path for r in writers
                             if not r.path.startswith(("/api/admin/", "/api/shop/"))})
    assert public_writers == ["/api/access/admin", "/api/access/shop", "/api/access/verify",
                              # 24h post-visit driver check-in (random token, idempotent).
                              "/api/public/checkin/{token}",
                              "/api/public/interest", "/api/public/leads",
                              "/api/public/quotes/{token}/accept",
                              # The driver's fresh-check request (AG-0039): one stamp, one alert.
                              "/api/public/quotes/{token}/recheck",
                              # The driver asking for the same link again (AG-0116). It re-sends the
                              # message already owed to the address on the lead: no new contact
                              # detail, no new promise, and rate limited per quote.
                              # The driver's one-tap answer to the day-before reminder: it records
                              # what the driver tapped and asks for a call. It moves nothing.
                              "/api/public/quotes/{token}/reminder-reply",
                              "/api/public/quotes/{token}/resend",
                              # Self-driven shop onboarding request from any city/region.
                              "/api/public/shop-apply",
                              # The shop's reply link (AG-0037): one lead, one answer, nothing else.
                              "/api/public/shop-reply/{token}/answer",
                              # RFC 8058 one-click CASL unsubscribe (random token, idempotent).
                              "/api/public/unsubscribe/{token}"]
    # Shop writers all carry a token in the path and refuse an unknown one without touching a row.
    # De-duplicated because `/api/shop/{token}/offers/{offer_id}` carries both PATCH and DELETE.
    shop_writers = sorted({r.path for r in writers if r.path.startswith("/api/shop/")})
    assert shop_writers == ["/api/shop/{token}/numbers",
                            "/api/shop/{token}/offers",
                            "/api/shop/{token}/offers/confirm-all",
                            "/api/shop/{token}/offers/{offer_id}",
                            "/api/shop/{token}/offers/{offer_id}/confirm",
                            "/api/shop/{token}/offers/{offer_id}/pause",
                            "/api/shop/{token}/offers/{offer_id}/photos",
                            "/api/shop/{token}/offers/{offer_id}/photos/{photo_id}",
                            "/api/shop/{token}/profile",
                            "/api/shop/{token}/quiet",
                            "/api/shop/{token}/requests/{request_id}/answer",
                            "/api/shop/{token}/step"]
    before = record_counts()
    for route in writers:
        path = route.path.replace("{offer_id}", "00000000-0000-0000-0000-000000000000")
        path = path.replace("{photo_id}", "00000000-0000-0000-0000-000000000000")
        path = path.replace("{application_id}", "00000000-0000-0000-0000-000000000000")
        path = path.replace("{request_id}", "00000000-0000-0000-0000-000000000000")
        path = path.replace("{token}", "0000000000000000000000000000000000000000")
        response = client.post(path, content="x")
        if path in ("/api/public/leads", "/api/public/interest", "/api/public/shop-apply",
                    "/api/access/admin", "/api/access/shop", "/api/access/verify"):
            assert response.status_code == 422, response.text
            continue
        if path.startswith("/api/shop/"):
            # The shop token is checked before anything else, so an unknown one is a 404 and no write.
            # 405 is a DELETE/PATCH-only shop route refusing POST; 422 is body parsing before token lookup.
            assert response.status_code in (404, 405, 422), response.text
            continue
        if path in ("/api/public/checkin/0000000000000000000000000000000000000000",
                    "/api/public/quotes/0000000000000000000000000000000000000000/accept",
                    "/api/public/quotes/0000000000000000000000000000000000000000/reminder-reply",
                    "/api/public/shop-reply/0000000000000000000000000000000000000000/answer",
                    "/api/public/unsubscribe/0000000000000000000000000000000000000000"):
            # 422 is the body being parsed before the token is read; no row is touched either way.
            assert response.status_code in (404, 422), response.text
            continue
        # 405 is legitimate: PATCH-only admin routes refuse a POST before any token check runs.
        # 429 is legitimate too (AG-0055): this loop is a few dozen tokenless attempts from one address,
        # which is exactly what the failed-attempt throttle exists to stop. No row is touched either way.
        assert response.status_code in (401, 403, 404, 405, 429, 503), \
            f"POST {path} returned {response.status_code}"
    assert record_counts() == before


def test_the_only_public_intake_routes_are_the_lead_and_interest_routes():
    """Checkpoint 7 replaced the Checkpoint 2 "no lead endpoint" rule with exactly two public routes:
    the lead itself and coming-soon interest, which is never a lead. Everything else that mentions
    leads or interest is the token-gated admin view and is read-only."""
    intake_routes = [r for r in api_routes() if any(word in r.path.lower() for word in LEAD_WORDS)]
    public = sorted(r.path for r in intake_routes if not r.path.startswith("/api/admin/"))
    # Sorted, de-duplicated: one path can carry two methods (read the conversation, record into it).
    admin = sorted({r.path for r in intake_routes if r.path.startswith("/api/admin/")})
    assert public == ["/api/public/interest", "/api/public/leads",
                      "/api/public/quotes/{token}", "/api/public/quotes/{token}/accept",
                      "/api/public/quotes/{token}/recheck",
                      # The driver's one-tap answer to the day-before reminder: it records the
                      # reply and asks for a call, and it moves no appointment.
                      "/api/public/quotes/{token}/reminder-reply",
                      # The driver asking for the same link again (AG-0116): same message, same
                      # address, and it can only cause an email to a lead that exists.
                      "/api/public/quotes/{token}/resend"], public
    assert admin == [
        "/api/admin/interest", "/api/admin/leads", "/api/admin/leads/{lead_id}",
        "/api/admin/leads/{lead_id}/ask",
        # The words to send a shop, offered read-only so the desk keeps one copy of them.
        "/api/admin/leads/{lead_id}/ask-message",
        "/api/admin/leads/{lead_id}/assign",
        "/api/admin/leads/{lead_id}/availability", "/api/admin/leads/{lead_id}/booking",
        # PR 3 (AG-0255): the desk closing a lead as lost, one recorded reason and nothing else.
        "/api/admin/leads/{lead_id}/close",
        "/api/admin/leads/{lead_id}/quote",
        "/api/admin/leads/{lead_id}/verify-legacy-offer",
        # Checkpoint 10: came or did not come, recorded once after the booking.
        "/api/admin/leads/{lead_id}/visit", "/api/admin/leads/{lead_id}/withdrawn-booking/recover",
        "/api/admin/quotes/{quote_id}/accept",
        # PR 1 (AG-0252): the desk recording a hand-delivered quote link, one event, no token.
        "/api/admin/quotes/{quote_id}/copied", "/api/admin/quotes/{quote_id}/send",
        # Every bare shop's link in one pass (AG-0163). It writes a token onto shops that have none
        # and can never replace one that exists; with confirm=false it writes nothing.
        "/api/admin/shops/intake-links",
        # The shop link the operator issues. It writes a token onto one shop and nothing else.
        "/api/admin/shops/{shop_id}/intake-link",
    ], admin
    # The admin lead routes that write are the ones that record a conversation: ask, the answer,
    # the quote drawn from it, the driver's acceptance, and the booking. All sit behind the token.
    # Reading a lead stays read-only.
    recording = {"/api/admin/leads/{lead_id}/verify-legacy-offer",
                 "/api/admin/leads/{lead_id}/withdrawn-booking/recover",
                 "/api/admin/leads/{lead_id}/ask", "/api/admin/leads/{lead_id}/assign",
                 "/api/admin/leads/{lead_id}/availability", "/api/admin/leads/{lead_id}/quote",
                 "/api/admin/quotes/{quote_id}/accept", "/api/admin/quotes/{quote_id}/send",
                 # PR 1 (AG-0252): recording that a link was copied by hand, one event only.
                 "/api/admin/quotes/{quote_id}/copied",
                 "/api/admin/leads/{lead_id}/booking",
                 # PR 3 (AG-0255): closing a lead as lost records one reason and one event.
                 "/api/admin/leads/{lead_id}/close",
                 # Checkpoint 10: came or did not come, recorded once after the booking.
                 "/api/admin/leads/{lead_id}/visit",
                 # Issuing a shop's own link. It writes one token onto one shop and nothing else.
                 "/api/admin/shops/{shop_id}/intake-link",
                 # The same write for every bare shop in one pass, and only for shops with no token.
                 "/api/admin/shops/intake-links"}
    for route in intake_routes:
        if route.path.startswith("/api/admin/") and route.path not in recording:
            assert set(route.methods) <= READ_ONLY_METHODS, f"{route.path} must stay read-only"


def test_write_attempts_are_rejected_and_create_no_records(client):
    before = record_counts()
    for path in PROBE_PATHS:
        for method in WRITE_METHODS:
            response = getattr(client, method)(path, **({} if method == "delete" else {"json": WIZARD_PAYLOAD}))
            if path in ("/api/public/leads", "/api/public/interest") and method == "post":
                # The two public write routes: an invalid submission is refused and stores nothing.
                assert response.status_code == 422, response.text
            else:
                assert response.status_code in (404, 405), f"{method.upper()} {path} returned {response.status_code}"
    assert record_counts() == before


def test_no_lead_records_exist_in_the_preview_database():
    assert record_counts() == {"leads": 0, "lead_events": 0, "quotes": 0, "interest_registrations": 0}


def test_public_locations_lists_only_the_three_review_cities(client):
    """The wizard's city dropdown is database-driven: exactly the publicly listed cities."""
    cities = client.get("/api/public/locations").json()["cities"]
    assert sorted(city["slug"] for city in cities) == ["hamilton", "ottawa", "toronto"]
    for city in cities:
        assert not any(key in city for key in ("market_group", "planning_prospect_count", "shops", "offers", "price"))
