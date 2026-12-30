"""Driver-visible payloads, old links and referral handoff at the relay boundary."""
import io
import re
from pathlib import Path
from datetime import datetime, timedelta, timezone
from PIL import Image
from sqlalchemy import select
import intake
import notifications
import offers
import photos
import quotes
import routing
from models import Quote
from test_checkpoint9_shop_reply import asked_lead, client, make_offer, make_shop, session


def jpeg(colour):
    output = io.BytesIO()
    Image.new("RGB", (32, 32), colour).save(output, "JPEG")
    return output.getvalue()


def test_public_offer_allowlists_notes_and_captions_without_changing_shop_records(session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    offer.availability_note = '8/32" (~80% tread), Call Acme at 905-555-1212, Matched set'
    photos.add(session, offer, jpeg((5, 60, 2)), caption=" Tread depth ")
    photos.add(session, offer, jpeg((200, 10, 100)), caption="Acme Tires, 123 Main Street")
    session.flush()
    for blind in (True, False):
        result = offers.serialize_public_offer(offer, offer.tire_sizes[0], blind=blind)
        assert result["availability_note"] == '8/32" (~80% tread), Matched set'
        assert [p["caption"] for p in result["photos"]] == ["Tread depth", None]
        assert "905-555" not in str(result)
    private = offers.serialize_public_offer(offer, offer.tire_sizes[0], blind=False, sanitize_public=False)
    assert "905-555" in private["availability_note"]
    assert private["photos"][1]["caption"] == "Acme Tires, 123 Main Street"
    portal = intake.serialize_offer(offer, session=session, shop_token="shop-only")
    assert "905-555" in portal["availability_note"]
    assert portal["photos"][1]["caption"] == "Acme Tires, 123 Main Street"
    assert portal["driver_preview"]["photos"][1]["caption"] is None
    assert "905-555" not in str(portal["driver_preview"])
    assert offers.public_availability_note("Acme Tires 123 Main Street") is None
    assert offers.public_availability_note('8/32" (~80% tread) at Acme') is None


def test_public_quote_omits_private_note_and_unsafe_window_but_keeps_release_gate(client, session):
    shop, lead = asked_lead(session)
    shop.name, shop.address, shop.phone = "Unique Shop Test", "9 Private Road", "905-555-1212"
    response = client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                           json={"outcome": "confirmed", "note": "Unique Shop Test, 9 Private Road"})
    assert response.status_code == 200, response.text
    quote = session.scalar(select(Quote).where(Quote.lead_id == lead.id))
    offer = session.get(offers.ShopOffer, quote.offer_id)
    photos.add(session, offer, jpeg((40, 20, 100)), caption="Unique Shop Test 9 Private Road")
    lead.shop_confirmation = {**lead.shop_confirmation, "window_label": "Unique Shop Test 9 Private Road"}
    session.flush()
    response = client.get(f"/api/public/quotes/{quote.public_token}")
    assert response.status_code == 200
    data = response.json()
    assert data["checked"]["confirmed_at"] and data["checked"]["confirmed_by"] == "shop"
    assert "note" not in data["checked"] and data["checked"]["window"] is None
    assert data["photos"][0]["caption"] is None
    assert "Unique Shop Test" not in response.text and "9 Private Road" not in response.text
    assert data["shop"]["identity_hidden"] and not data["released"]
    quote.status = "accepted"
    lead.status = "booked"
    lead.released_at = datetime.now(timezone.utc)
    lead.arrival_reference = "T4T-TEST12"
    session.flush()
    released = client.get(f"/api/public/quotes/{quote.public_token}").json()
    assert released["shop"]["name"] == shop.name and released["shop"]["address"] == shop.address
    assert released["arrival_reference"] == "T4T-TEST12"
    assert "note" not in released["checked"]


def test_old_quote_cannot_see_new_shops_confirmation_or_be_named_by_resend(client, session, monkeypatch):
    shop, lead = asked_lead(session)
    assert client.post(f"/api/public/shop-reply/{lead.ask_reply_token}/answer",
                       json={"outcome": "confirmed"}).status_code == 200
    quote = session.scalar(select(Quote).where(Quote.lead_id == lead.id))
    other = make_shop(session)
    other_offer = make_offer(session, other)
    quote.status = "superseded"
    lead.assigned_shop_id = other.id
    lead.assigned_offer_id = other_offer.id
    lead.shop_confirmation = {"via": "shop", "note": "New shop confidential", "window_label": "New shop"}
    lead.released_at = datetime.now(timezone.utc)
    lead.status = "booked"
    session.flush()
    state = client.get(f"/api/public/quotes/{quote.public_token}").json()
    assert state["checked"] == {} and state["released"] is False
    sent = {}
    def capture(*args, **kwargs):
        sent.update(kwargs)
        return {"ok": True}
    monkeypatch.setattr("emails.send", capture)
    quotes._deliver_link(session, quote, lead)
    assert shop.name not in sent["body"]
    assert "New shop confidential" not in sent["body"]


def test_old_shop_reply_link_rejected_after_reassignment(client, session):
    shop, lead = asked_lead(session)
    old_token = lead.ask_reply_token
    assert client.post(f"/api/public/shop-reply/{old_token}/answer", json={"outcome": "unavailable"}).status_code == 200
    other = make_shop(session)
    other_offer = make_offer(session, other)
    routing.assign(session, lead, str(other.id), str(other_offer.id))
    routing.send_alert(session, lead)
    assert lead.ask_reply_token != old_token
    assert client.get(f"/api/public/shop-reply/{old_token}").status_code == 404
    assert client.post(f"/api/public/shop-reply/{old_token}/answer", json={"outcome": "confirmed"}).status_code == 404
    assert client.get(f"/api/public/shop-reply/{lead.ask_reply_token}").status_code == 200


def test_release_and_shop_messages_explain_the_referral_without_contact_details(session):
    shop, lead = asked_lead(session)
    assert routing.record_answer(session, lead, {"outcome": "confirmed", "price_all_in_cents": 52000})
    quotes.create(session, lead)
    quote = session.scalar(select(Quote).where(Quote.lead_id == lead.id))
    when = datetime.now(timezone.utc) + timedelta(days=1)
    driver = notifications.driver_release_text(lead, quote, shop.name, "Hamilton", "9 Main St", "905-555-1212", "T4T-TEST12", when)
    counter = notifications.shop_booking_text(lead, quote, "Hamilton", "T4T-TEST12", when)
    assert "booked through Tires4Today" in driver and "T4T-TEST12" in driver
    assert "booked through Tires4Today" in counter and "T4T-TEST12" in counter
    assert lead.email not in counter and lead.phone not in counter


FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "src"


def test_every_quick_note_a_shop_can_pick_survives_the_public_allowlist():
    """The allowlist is a backend copy of a frontend list, so drift silently hides a shop's words.

    A chip added to the editor but not here would be picked by a shop, saved, and then dropped from
    every driver-facing card with nothing to show the shop - the quiet loss this patch exists to
    prevent. Read the editor's own source rather than trusting a second hand-written copy.
    """
    source = (FRONTEND / "lib" / "shopListing.js").read_text(encoding="utf-8")
    block = source.split("QUICK_NOTE_CHIPS", 1)[1].split("export ", 1)[0]
    chips = [single or double for single, double in re.findall(r"'([^']*)'|\"([^\"]*)\"", block)]
    assert len(chips) >= 8, chips
    for chip in chips:
        assert offers.public_availability_note(chip) == chip, chip


def test_every_photo_angle_a_shop_can_pick_survives_the_public_allowlist():
    source = (FRONTEND / "components" / "site" / "ShopPhotoAngles.jsx").read_text(encoding="utf-8")
    labels = re.findall(r'label: "([^"]+)"', source)
    assert len(labels) == 4, labels
    for label in labels:
        assert photos.public_caption(label) == label, label
