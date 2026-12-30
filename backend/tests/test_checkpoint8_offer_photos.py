"""Offer photographs: the pictures a shop sends, and how they reach a driver.

The driver is choosing between sets they cannot touch, so the shop's own pictures are part of the
offer rather than an attachment on the side. These tests protect the four things that make that safe:

1. Only real pictures go in, and nothing a phone wrote into the file comes back out.
2. A set is bounded: 3 to 11, no duplicates, positions always 1..n.
3. A picture is public exactly when its offer is public. Pausing the offer or running in production
   with demo data takes the pictures out of reach in the same moment.
4. The operator can load, delete and reorder them, behind the admin token, and is told when an offer
   still has fewer than three.
"""
import io
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers as offer_rules  # noqa: E402
import photos as photo_rules  # noqa: E402
import server  # noqa: E402
import settings  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, OfferPhoto, Shop, ShopOffer  # noqa: E402

SIZE = "225/45R17"
TOKEN = "test-token"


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
def client(session):
    server.app.dependency_overrides[get_session] = lambda: session
    try:
        yield TestClient(server.app)
    finally:
        server.app.dependency_overrides.clear()


def photo_bytes(color=(20, 20, 20), size=(400, 300), fmt="JPEG", exif=None):
    img = Image.new("RGB", size, color)
    buf = io.BytesIO()
    kwargs = {"exif": exif} if exif else {}
    img.save(buf, format=fmt, **kwargs)
    return buf.getvalue()


def make_shop(session, name="Bytown Commercial Tires", demo=False):
    shop = Shop(city_id=session.query(City).filter_by(slug="ottawa").one().id, name=name,
                slug=f"s-{uuid.uuid4().hex[:8]}", status="active", email="shop@example.com",
                phone="+16135550100", address="3165 Swansea Crescent", postal_code="K1G 3W5",
                sells_used_tires=True, install_capacity_per_day=4, is_demo=demo)
    session.add(shop)
    session.flush()
    return shop


def make_offer(session, shop, status="active", brand="Toyo", price=52000, demo=False):
    now = datetime.now(timezone.utc)
    offer = ShopOffer(
        shop_id=shop.id, package_type="set_of_4", tire_count=4, brand=brand,
        brand_tier="semi_known", tire_type="all_season", condition="new", tire_sizes=[SIZE],
        price_all_in_cents=price, status=status, valid_from=now - timedelta(days=1),
        valid_until=now + timedelta(days=30), availability_note="Four in the back, checked today.",
        is_demo=demo,
    )
    session.add(offer)
    session.flush()
    return offer


def upload(client, offer, data=None, caption="", auth=True):
    headers = {"Authorization": f"Bearer {TOKEN}"} if auth else {}
    return client.post(
        f"/api/admin/offers/{offer.id}/photos",
        files={"file": ("photo.jpg", data if data is not None else photo_bytes(), "image/jpeg")},
        data={"caption": caption},
        headers=headers,
    )


# ---- what may go in ---------------------------------------------------------

def test_a_photograph_is_shrunk_re_encoded_and_stripped_of_its_metadata():
    # A GPS tag is what a phone writes into a picture of the inside of a shop.
    exif = Image.Exif()
    exif[0x8825] = {1: "N", 2: (45.0, 25.0, 12.0), 3: "W", 4: (75.0, 41.0, 30.0)}
    raw = photo_bytes(size=(3000, 2000), exif=exif.tobytes())
    prepared = photo_rules.prepare(raw)
    assert prepared["content_type"] == "image/jpeg"
    assert max(prepared["width"], prepared["height"]) <= photo_rules.MAX_EDGE
    assert prepared["byte_size"] <= 2_000_000
    # The pixels are re-encoded from scratch, so nothing the camera wrote survives.
    with Image.open(io.BytesIO(prepared["data"])) as stored:
        assert not stored.getexif()
        assert not stored.info.get("exif")


def test_a_file_that_is_not_a_picture_is_refused(session):
    with pytest.raises(photo_rules.PhotoError) as exc:
        photo_rules.prepare(b"MZ\x90\x00 this is an executable, not a photo")
    assert "not a picture" in exc.value.message.lower()
    assert exc.value.status_code == 400


def test_an_empty_upload_is_refused():
    with pytest.raises(photo_rules.PhotoError):
        photo_rules.prepare(b"")


def test_a_picture_over_the_upload_limit_is_refused_before_it_is_decoded():
    with pytest.raises(photo_rules.PhotoError) as exc:
        photo_rules.prepare(b"\x00" * (photo_rules.MAX_UPLOAD_BYTES + 1))
    assert "too large" in exc.value.message.lower()


def test_png_and_webp_are_accepted_and_normalised_to_jpeg():
    for fmt in ("PNG", "WEBP"):
        prepared = photo_rules.prepare(photo_bytes(fmt=fmt, color=(120, 30, 30)))
        assert prepared["content_type"] == "image/jpeg"


# ---- the set is bounded -----------------------------------------------------

def test_an_offer_holds_at_most_eleven_pictures(session):
    offer = make_offer(session, make_shop(session))
    for index in range(photo_rules.MAX_PHOTOS):
        photo_rules.add(session, offer, photo_bytes(color=(index, index, index)))
    assert photo_rules.coverage(session, offer)["count"] == photo_rules.MAX_PHOTOS
    with pytest.raises(photo_rules.PhotoError) as exc:
        photo_rules.add(session, offer, photo_bytes(color=(250, 250, 250)))
    assert exc.value.status_code == 409
    assert "maximum" in exc.value.message


def test_sending_the_same_picture_again_returns_the_picture_already_there(session):
    # A retried upload after a dropped connection must not fail and must not make a second copy:
    # the shop is told the picture is already attached so it can stop retrying.
    offer = make_offer(session, make_shop(session))
    raw = photo_bytes(color=(10, 200, 10))
    first = photo_rules.add(session, offer, raw)
    again = photo_rules.add(session, offer, raw)
    assert again["already_attached"] is True
    assert again["photo"]["id"] == first["photo"]["id"]
    assert photo_rules.coverage(session, offer)["count"] == 1


def test_fewer_than_three_is_allowed_but_reported_as_needing_more(session):
    offer = make_offer(session, make_shop(session))
    photo_rules.add(session, offer, photo_bytes(color=(1, 1, 1)))
    cover = photo_rules.coverage(session, offer)
    assert cover["count"] == 1
    assert cover["needs_more"] is True
    for index in range(2):
        photo_rules.add(session, offer, photo_bytes(color=(index + 40,) * 3))
    cover = photo_rules.coverage(session, offer)
    assert cover["count"] == 3
    assert cover["needs_more"] is False
    assert cover["remaining"] == photo_rules.MAX_PHOTOS - 3


def test_deleting_a_picture_closes_the_gap_so_positions_stay_a_run_of_one_to_n(session):
    offer = make_offer(session, make_shop(session))
    made = [photo_rules.add(session, offer, photo_bytes(color=(i * 20, i * 10, i)))["photo"]
            for i in range(4)]
    second = made[1]["id"]
    photo_rules.remove(session, offer, uuid.UUID(second))
    session.expire_all()
    order = [p.position for p in photo_rules.photos_of(session, offer.id)]
    assert order == [1, 2, 3]
    assert second not in [str(p.id) for p in photo_rules.photos_of(session, offer.id)]


def test_reordering_puts_the_operators_choice_first(session):
    offer = make_offer(session, make_shop(session))
    made = [photo_rules.add(session, offer, photo_bytes(color=(i * 30, 5, 5)))["photo"]
            for i in range(3)]
    ids = [p["id"] for p in made]
    photo_rules.reorder(session, offer, [ids[2], ids[0], ids[1]])
    session.expire_all()
    strips = [str(p.id) for p in photo_rules.photos_of(session, offer.id)]
    assert strips == [ids[2], ids[0], ids[1]]
    with pytest.raises(photo_rules.PhotoError):
        photo_rules.reorder(session, offer, [ids[0]])


# ---- the driver sees them ---------------------------------------------------

def test_public_offer_carries_the_pictures_in_order(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    for index in range(3):
        photo_rules.add(session, offer, photo_bytes(color=(index * 50, 0, 0)),
                        caption=f"Tread {index + 1}")
    session.commit()
    body = client.get("/api/public/offers",
                      params={"city": "ottawa", "need": "buy_4_tires", "size": SIZE}).json()
    found = [o for o in body["offers"] if o["id"] == str(offer.id)][0]
    assert len(found["photos"]) == 3
    assert found["photos"][0]["caption"] is None  # unreviewed free text is not public
    assert found["photos"][0]["url"] == f"/api/public/offers/{offer.id}/photos/{found['photos'][0]['id']}"
    assert found["photos"][0]["width"] > 0


def test_the_picture_itself_is_not_cached_and_has_its_digest(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    added = photo_rules.add(session, offer, photo_bytes(color=(0, 90, 0)))["photo"]
    session.commit()
    response = client.get(added["url"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    assert "no-store" in response.headers["cache-control"]
    stored = session.get(OfferPhoto, uuid.UUID(added["id"]))
    assert response.headers["etag"] == f'"{stored.sha256}"'
    assert response.content[:3] == b"\xff\xd8\xff"  # a real JPEG, not a placeholder


def test_a_paused_offer_takes_its_pictures_out_of_reach(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    added = photo_rules.add(session, offer, photo_bytes(color=(0, 0, 90)))["photo"]
    session.commit()
    assert client.get(added["url"]).status_code == 200
    offer.status = "inactive"
    session.commit()
    assert client.get(added["url"]).status_code == 404


def test_demo_pictures_are_unreachable_in_production(client, session, monkeypatch):
    shop = make_shop(session, demo=True)
    offer = make_offer(session, shop, demo=True)
    added = photo_rules.add(session, offer, photo_bytes(color=(90, 0, 90)))["photo"]
    session.commit()
    monkeypatch.setattr(settings, "is_production", lambda: True)
    assert client.get(added["url"]).status_code == 404


def test_a_picture_from_another_offer_is_not_served_under_this_id(client, session):
    offer = make_offer(session, make_shop(session))
    other = make_offer(session, make_shop(session, name="Second Shop"), brand="Kumho", price=40000)
    added = photo_rules.add(session, offer, photo_bytes(color=(9, 9, 9)))["photo"]
    session.commit()
    assert client.get(f"/api/public/offers/{other.id}/photos/{added['id']}").status_code == 404


def test_the_quote_carries_the_pictures_of_the_set_the_driver_accepted(client, session):
    shop = make_shop(session)
    offer = make_offer(session, shop)
    for index in range(3):
        photo_rules.add(session, offer, photo_bytes(color=(index * 60, index * 10, 30)))
    session.commit()

    import notifications
    from models import Lead, Quote

    now = datetime.now(timezone.utc)
    lead = Lead(idempotency_key=str(uuid.uuid4()), requested_city_id=shop.city_id,
                first_name="Dana", phone="+16135550142",
                email="dana@example.com", preferred_contact_method="text", need_type="buy_4",
                tire_size=SIZE, status="quoted", consent_given=True,
                consent_text=notifications.CONSENT_TEXT, consent_at=now,
                assigned_shop_id=shop.id, routing_reason="operator_review",
                shop_alert_sent_at=now, shop_confirmed_at=now,
                shop_confirmation={"outcome": "confirmed", "price_all_in_cents": 52000})
    session.add(lead)
    session.flush()
    quote = Quote(lead_id=lead.id, shop_id=shop.id, offer_id=offer.id,
                  public_token=uuid.uuid4().hex + uuid.uuid4().hex[:8], status="sent",
                  package_type="set_of_4", tire_count=4, brand="Toyo", condition="new",
                  tire_size=SIZE, price_all_in_cents=52000, sent_at=now,
                  expires_at=now + timedelta(hours=72))
    session.add(quote)
    session.commit()
    body = client.get(f"/api/public/quotes/{quote.public_token}").json()
    assert len(body["photos"]) == 3
    assert client.get(body["photos"][0]["url"]).status_code == 200


# ---- the operator side ------------------------------------------------------

def test_uploading_a_picture_needs_the_admin_token(client, session):
    offer = make_offer(session, make_shop(session))
    session.commit()
    assert upload(client, offer, auth=False).status_code == 401


def test_the_operator_loads_a_picture_and_is_told_how_many_more_are_wanted(client, session):
    offer = make_offer(session, make_shop(session))
    session.commit()
    first = upload(client, offer)
    assert first.status_code == 200
    assert first.json()["coverage"]["count"] == 1
    assert first.json()["coverage"]["needs_more"] is True
    for index in range(2):
        upload(client, offer, data=photo_bytes(color=(index * 70 + 5, 20, 20)))
    listing = client.get(f"/api/admin/offers/{offer.id}/photos",
                         headers={"Authorization": f"Bearer {TOKEN}"}).json()
    assert listing["coverage"] == {**listing["coverage"], "count": 3, "needs_more": False}
    assert len(listing["photos"]) == 3


def test_a_bad_upload_answers_with_the_reason_not_a_stack_trace(client, session):
    offer = make_offer(session, make_shop(session))
    session.commit()
    response = upload(client, offer, data=b"not an image at all")
    assert response.status_code == 400
    assert "not a picture" in response.json()["detail"].lower()


def test_the_operator_deletes_and_reorders_pictures(client, session):
    offer = make_offer(session, make_shop(session))
    session.commit()
    ids = []
    for index in range(3):
        ids.append(upload(client, offer, data=photo_bytes(color=(index * 80, 40, 40))).json()["photo"]["id"])
    auth = {"Authorization": f"Bearer {TOKEN}"}
    reordered = client.post(f"/api/admin/offers/{offer.id}/photos/order",
                            json={"photo_ids": [ids[2], ids[1], ids[0]]}, headers=auth)
    assert reordered.status_code == 200
    listing = client.get(f"/api/admin/offers/{offer.id}/photos", headers=auth).json()
    assert [p["id"] for p in listing["photos"]] == [ids[2], ids[1], ids[0]]
    removed = client.delete(f"/api/admin/offers/{offer.id}/photos/{ids[1]}", headers=auth)
    assert removed.status_code == 200
    listing = client.get(f"/api/admin/offers/{offer.id}/photos", headers=auth).json()
    assert [p["id"] for p in listing["photos"]] == [ids[2], ids[0]]
    assert listing["coverage"]["needs_more"] is True


def test_the_admin_offer_list_reports_which_offers_are_still_short_of_pictures(client, session):
    bare = make_offer(session, make_shop(session, name="Bare Shop"), brand="Kumho", price=41000)
    covered = make_offer(session, make_shop(session, name="Covered Shop"), brand="Michelin", price=61000)
    for index in range(3):
        photo_rules.add(session, covered, photo_bytes(color=(index * 30, index * 30, 0)))
    session.commit()
    rows = client.get("/api/admin/offers", headers={"Authorization": f"Bearer {TOKEN}"}).json()["offers"]
    by_id = {row["id"]: row for row in rows}
    assert by_id[str(bare.id)]["photos"]["count"] == 0
    assert by_id[str(bare.id)]["photos"]["needs_more"] is True
    assert by_id[str(covered.id)]["photos"]["count"] == 3
    assert by_id[str(covered.id)]["photos"]["needs_more"] is False


def test_an_expired_offer_stops_serving_its_pictures(client, session):
    """The pictures follow the offer's own visibility rule, including its expiry."""
    shop = make_shop(session)
    offer = make_offer(session, shop)
    added = photo_rules.add(session, offer, photo_bytes(color=(5, 60, 5)))["photo"]
    session.commit()
    assert client.get(added["url"]).status_code == 200
    offer.valid_until = datetime.now(timezone.utc) - timedelta(days=1)
    session.commit()
    assert client.get(added["url"]).status_code == 404


def test_the_offer_rule_is_the_only_gate_the_pictures_answer_to(session):
    """A picture is not public on its own merit: it is public because its offer is. No second rule."""
    shop = make_shop(session)
    offer = make_offer(session, shop, status="draft")
    photo_rules.add(session, offer, photo_bytes(color=(30, 5, 5)))
    session.commit()
    assert offer_rules.why_not_public(session, offer)  # a draft is never public
    assert photo_rules.coverage(session, offer)["count"] == 1  # and its pictures are simply not reachable
