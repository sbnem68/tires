"""Offer pipeline: CSV validation, draft import, publish rules, public visibility matrix, admin auth."""
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import offers  # noqa: E402
import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, Shop, ShopOffer  # noqa: E402

HEADER = ",".join(offers.CSV_COLUMNS)


def csv_row(slug, size="205/55R16", package="pair", brand="Toyo", tier="well_known", cond="new",
            price="260", inc="yes,yes,yes,yes,yes", vf="2020-01-01", vu="2999-01-01"):
    return f"{slug},{package},{size},{brand},{tier},{cond},all_season,{price},{inc},{vf},{vu},Next-day"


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
    monkeypatch.setenv("ADMIN_TOKEN", "secret")
    server.app.dependency_overrides[get_session] = lambda: session
    yield TestClient(server.app)
    server.app.dependency_overrides.clear()


AUTH = {"Authorization": "Bearer secret"}


def make_shop(session, status="active", capacity=5, used=True):
    city = session.query(City).filter_by(slug="hamilton").one()
    shop = Shop(city_id=city.id, name="Test Shop", slug=f"t-{uuid.uuid4().hex[:8]}", status=status,
                install_capacity_per_day=capacity, sells_used_tires=used)
    session.add(shop)
    session.flush()
    return shop


def preview(client, *rows):
    return client.post("/api/admin/offers/import", headers=AUTH, content="\n".join([HEADER, *rows]))


def active_offer(session, shop, **kw):
    now = datetime.now(timezone.utc)
    o = ShopOffer(shop_id=shop.id, package_type=kw.get("package", "pair"),
                  tire_count=2 if kw.get("package", "pair") == "pair" else 4, brand="Toyo", brand_tier=kw.get("tier", "well_known"),
                  condition=kw.get("condition", "new"), tire_sizes=["205/55R16"], price_all_in_cents=kw.get("price", 26000),
                  status=kw.get("status", "active"), valid_from=now - timedelta(days=1),
                  valid_until=kw.get("until", now + timedelta(days=5)),
                  includes_taxes=kw.get("taxes", True))
    session.add(o)
    session.flush()
    return o


def public(client, need="buy_2_tires", size="205/55R16", **extra):
    params = {"city": "hamilton", "need": need, "size": size, **extra}
    return client.get("/api/public/offers", params=params).json()["offers"]


# ---- admin auth
def test_admin_routes_require_token(client):
    assert client.post("/api/admin/offers/import", content=HEADER).status_code == 401
    assert client.post("/api/admin/offers/import", headers={"Authorization": "Bearer nope"}, content=HEADER).status_code == 401


def test_admin_disabled_when_token_unset(client, monkeypatch):
    monkeypatch.delenv("ADMIN_TOKEN")
    assert client.get("/api/admin/offers", headers=AUTH).status_code == 401


# ---- CSV validation
@pytest.mark.parametrize("kwargs,fragment", [
    ({"size": "99/5R1"}, "malformed"),
    ({"size": ""}, "Tire size is missing"),
    ({"package": "triple"}, "Package type"),
    ({"tier": "cheap"}, "Brand tier"),
    ({"brand": ""}, "Brand name"),
    ({"price": "0"}, "greater than zero"),
    ({"price": "-5"}, "greater than zero"),
    ({"price": ""}, "price"),
    ({"inc": "yes,yes,yes,no,yes"}, "include disposal"),
    ({"vf": "2030-01-01", "vu": "2029-01-01"}, "after the expiry"),
    ({"vf": "2019-01-01", "vu": "2020-01-01"}, "expired"),
    ({"vf": ""}, "valid_from"),
])
def test_invalid_rows_are_rejected(client, session, kwargs, fragment):
    shop = make_shop(session)
    body = preview(client, csv_row(shop.slug, **kwargs)).json()
    assert body["valid_count"] == 0
    assert fragment in " ".join(body["rows"][0]["errors"])


def test_a_signed_or_still_capacityless_shop_may_agree_offers(client, session):
    """Checkpoint 8: agreeing prices and being visible to drivers are two different gates.

    A shop that has signed (`onboarding`) can agree offers, and a shop whose daily capacity is not
    settled can too, because we ask it about each request instead of advertising stock. Neither can
    reach a driver: the public query still requires an `active` shop with capacity above zero.
    """
    for shop in (make_shop(session, status="onboarding"), make_shop(session, capacity=0)):
        assert preview(client, csv_row(shop.slug)).json()["valid_count"] == 1
    assert preview(client, csv_row(make_shop(session, status="paused").slug)).json()["valid_count"] == 0
    assert preview(client, csv_row("nope")).json()["rows"][0]["errors"] == ["Shop not found."]
    no_used = make_shop(session, used=False)
    assert preview(client, csv_row(no_used.slug, cond="used")).json()["valid_count"] == 0


def test_valid_row_and_duplicate_rows(client, session):
    shop = make_shop(session)
    row = csv_row(shop.slug)
    body = preview(client, row, row).json()
    assert [r["valid"] for r in body["rows"]] == [True, False]
    assert "Duplicate" in body["rows"][1]["errors"][0]


def test_import_creates_drafts_only_and_preview_writes_nothing(client, session):
    shop = make_shop(session)
    preview(client, csv_row(shop.slug))
    assert session.query(ShopOffer).filter_by(shop_id=shop.id).count() == 0
    r = client.post("/api/admin/offers/import?confirm=true", headers=AUTH,
                    content="\n".join([HEADER, csv_row(shop.slug), csv_row(shop.slug, size="bad")]))
    assert r.json()["created_drafts"] == 1
    offer = session.query(ShopOffer).filter_by(shop_id=shop.id).one()
    assert offer.status == "draft" and offer.tire_sizes == ["205/55R16"]
    assert public(client) == []  # drafts are never public


def test_publish_makes_offer_public_and_blocks_duplicates(client, session):
    shop = make_shop(session)
    for _ in range(1):
        client.post("/api/admin/offers/import?confirm=true", headers=AUTH, content="\n".join([HEADER, csv_row(shop.slug)]))
    first = session.query(ShopOffer).filter_by(shop_id=shop.id).one()
    assert client.post(f"/api/admin/offers/{first.id}/publish", headers=AUTH).status_code == 200
    assert [o["brand"] for o in public(client)] == ["Toyo"]
    # a second identical offer cannot be saved from CSV or published
    assert preview(client, csv_row(shop.slug)).json()["valid_count"] == 0
    dup = ShopOffer(shop_id=shop.id, package_type="pair", tire_count=2, brand="Toyo", brand_tier="well_known",
                    condition="new", tire_sizes=["205/55R16"], price_all_in_cents=20000, status="draft",
                    valid_from=first.valid_from, valid_until=first.valid_until)
    session.add(dup); session.flush()
    r = client.post(f"/api/admin/offers/{dup.id}/publish", headers=AUTH)
    assert r.status_code == 422 and "already exists" in " ".join(r.json()["detail"])


def test_publish_rejects_offer_missing_all_in_component_or_inactive_shop(client, session):
    shop = make_shop(session)
    bad = active_offer(session, shop, status="draft", taxes=False)
    assert client.post(f"/api/admin/offers/{bad.id}/publish", headers=AUTH).status_code == 422
    paused = make_shop(session, status="paused")
    other = active_offer(session, paused, status="draft")
    assert client.post(f"/api/admin/offers/{other.id}/publish", headers=AUTH).status_code == 422


# ---- public visibility matrix
def test_need_maps_to_package_only(client, session):
    shop = make_shop(session)
    active_offer(session, shop, package="pair")
    active_offer(session, shop, package="set_of_4", price=57000)
    assert [o["package_type"] for o in public(client, "buy_2_tires")] == ["pair"]
    assert [o["package_type"] for o in public(client, "buy_4_tires")] == ["set_of_4"]
    for need in ("winter_changeover", "repair_inspection", "unsure"):
        assert public(client, need) == []


def test_city_size_condition_and_budget_filters(client, session):
    shop = make_shop(session)
    active_offer(session, shop)
    active_offer(session, shop, condition="used", price=15000)
    assert len(public(client)) == 2
    assert [o["condition"] for o in public(client, condition="used")] == ["used"]
    assert public(client, size="225/45R17") == []
    assert public(client, size="205 55 16") != []  # size is normalised
    assert len(public(client, max_price=200)) == 1 and public(client, max_price=100) == []
    # A city with no active offers returns an empty list. Ottawa, Hamilton and Toronto all carry demo
    # partners in the review seed, so this uses Burlington, which has no partner shop.
    assert client.get("/api/public/offers", params={"city": "burlington", "need": "buy_2_tires", "size": "205/55R16"}).json()["offers"] == []


def test_tire_type_narrows_results_only_when_the_driver_names_one(client, session):
    winter_shop = make_shop(session)
    unknown_shop = make_shop(session)
    winter = active_offer(session, winter_shop, package="set_of_4", price=57000)
    winter.tire_type = "winter"
    session.flush()
    active_offer(session, unknown_shop, package="set_of_4", price=39000)  # tire_type defaults to "unknown"

    assert len(public(client, "buy_4_tires")) == 2
    assert [o["brand"] for o in public(client, "buy_4_tires", tire_type="winter")] == ["Toyo"]
    assert public(client, "buy_4_tires", tire_type="all_season") == []
    # "unknown" is the driver saying they do not know, so it must not narrow anything.
    assert len(public(client, "buy_4_tires", tire_type="unknown")) == 2
    assert client.get("/api/public/offers", params={
        "city": "hamilton", "need": "buy_4_tires", "size": "205/55R16", "tire_type": "mud"}).status_code == 422


@pytest.mark.parametrize("shop_kw,offer_kw", [
    ({"status": "onboarding"}, {}), ({"status": "paused"}, {}), ({"status": "inactive"}, {}),
    ({"capacity": 0}, {}), ({}, {"status": "draft"}), ({}, {"status": "inactive"}),
    ({}, {"until": datetime.now(timezone.utc) - timedelta(minutes=1)})
])
def test_hidden_cases(client, session, shop_kw, offer_kw):
    active_offer(session, make_shop(session, **shop_kw), **offer_kw)
    assert public(client) == []


def test_public_card_has_package_label_and_includes(client, session):
    active_offer(session, make_shop(session), package="set_of_4", price=57000)
    card = public(client, "buy_4_tires")[0]
    assert card["package_label"] == "Set of 4"
    assert card["includes"] == ["4 tires", "Mounting", "Balancing", "Disposal", "Taxes"]
    assert "contact" not in str(card).lower() and "email" not in card


def test_database_refuses_active_offer_missing_all_in_component(session):
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        active_offer(session, make_shop(session), taxes=False)


# ---- hardening: database-level duplicate protection
def test_database_blocks_duplicate_active_offers(session):
    from sqlalchemy.exc import IntegrityError
    shop = make_shop(session)
    active_offer(session, shop)
    with pytest.raises(IntegrityError) as exc:
        with session.begin_nested():
            active_offer(session, shop, price=30000)  # same shop/size/package/tier/condition
    assert "uq_shop_offers_active_combo" in str(exc.value)
    # drafts and other combinations are still allowed
    active_offer(session, shop, status="draft")
    active_offer(session, shop, condition="used")
    active_offer(session, shop, package="set_of_4")


def test_publish_survives_the_database_guard(client, session, monkeypatch):
    """If the app-level check misses a concurrent duplicate, the index still stops it (422, not 500)."""
    shop = make_shop(session)
    active_offer(session, shop)
    draft = active_offer(session, shop, status="draft")
    monkeypatch.setattr(offers, "duplicate_active_offer", lambda *a, **k: None)
    r = client.post(f"/api/admin/offers/{draft.id}/publish", headers=AUTH)
    assert r.status_code == 422
    session.refresh(draft)
    assert draft.status == "draft"


def test_republish_after_expiry_replaces_the_stale_active_row(client, session):
    shop = make_shop(session)
    old = active_offer(session, shop, until=datetime.now(timezone.utc) - timedelta(days=1))
    fresh = active_offer(session, shop, status="draft")
    assert client.post(f"/api/admin/offers/{fresh.id}/publish", headers=AUTH).status_code == 200
    session.refresh(old)
    assert old.status == "inactive"


# ---- ordering, limit, shop-first
def test_results_sorted_by_price_with_limit_and_shop_first(client, session):
    cheap, other = make_shop(session), make_shop(session)
    other.name = "Arrived From"
    for price, tier, cond in [(50000, "well_known", "new"), (40000, "semi_known", "new"), (30000, "well_known", "used")]:
        active_offer(session, cheap, price=price, condition=cond, tier=tier)
    o = active_offer(session, other, price=45000)
    session.flush()
    prices = [x["price_all_in_cents"] for x in public(client)]
    assert prices == sorted(prices)
    first = public(client, shop=other.slug)[0]
    # Even filtered to one shop, the card stays blind: a partner label, never the business name.
    assert first["shop_name"].startswith("Verified Partner") and first["price_all_in_cents"] == 45000
    assert first["shop_slug"] is None
    assert len(client.get("/api/public/offers", params={"city": "hamilton", "need": "buy_2_tires",
                                                         "size": "205/55R16", "limit": 2}).json()["offers"]) == 2


def test_every_card_has_installation_city_and_only_exact_size(client, session):
    shop = make_shop(session)
    active_offer(session, shop)
    assert public(client)[0]["city_name"] == "Hamilton"
    assert public(client, size="205/55R17") == [] and public(client, size="215/55R16") == []


# ---- CSV report fields
def test_import_report_lists_every_row_with_shop_size_package_status_error_and_saved_flag(client, session):
    shop = make_shop(session)
    good, bad = csv_row(shop.slug), csv_row(shop.slug, size="zzz", package="set_of_4")
    body = client.post("/api/admin/offers/import?confirm=true", headers=AUTH,
                       content="\n".join([HEADER, good, bad])).json()
    assert len(body["rows"]) == 2 and body["created_drafts"] == 1
    ok, nope = body["rows"]
    assert ok == {**ok, "row": 2, "shop_name": "Test Shop", "tire_size": "205/55R16", "package_type": "pair",
                  "status": "valid", "errors": [], "saved_as_draft": True}
    assert nope["row"] == 3 and nope["status"] == "invalid" and nope["saved_as_draft"] is False
    assert nope["package_type"] == "set_of_4" and "malformed" in nope["errors"][0]
    assert session.query(ShopOffer).filter_by(shop_id=shop.id, status="active").count() == 0


def test_admin_list_explains_why_not_public(client, session):
    shop = make_shop(session)
    active_offer(session, shop, status="draft")
    row = client.get("/api/admin/offers?status=draft", headers=AUTH).json()["offers"][0]
    assert row["city"] == "Hamilton" and "Offer status is draft." in row["why_not_public"]


def test_public_offers_reports_unconfirmed_match_count_when_only_stale_offers_exist(client, session):
    shop = make_shop(session)
    shop.name = "Secret Stale Tire"
    stale = active_offer(session, shop, package="set_of_4", price=54000)
    old = datetime.now(timezone.utc) - timedelta(days=14)
    stale.confirmed_at = old
    stale.created_at = old
    session.flush()

    body = client.get("/api/public/offers", params={
        "city": "hamilton", "need": "buy_4_tires", "size": "205/55R16",
    }).json()
    assert body["offers"] == []
    assert body["unconfirmed_match_count"] == 1
    # Never leaks shop identity or stale dollar price into public response.
    assert "Secret Stale Tire" not in str(body)
    assert "54000" not in str(body)

    # Once confirmed fresh, offers appear and unconfirmed_match_count drops to 0.
    stale.confirmed_at = datetime.now(timezone.utc)
    session.flush()
    fresh_body = client.get("/api/public/offers", params={
        "city": "hamilton", "need": "buy_4_tires", "size": "205/55R16",
    }).json()
    assert len(fresh_body["offers"]) == 1
    assert fresh_body["unconfirmed_match_count"] == 0


def test_same_fsa_competing_shops_get_neutral_partner_letters_without_leaking_identity(client, session):
    from models import LocationSubarea

    city = session.query(City).filter_by(slug="hamilton").one()
    sub = LocationSubarea(city_id=city.id, name="Westdale", slug=f"westdale-{uuid.uuid4().hex[:6]}")
    session.add(sub)
    session.flush()

    shop_a = make_shop(session)
    shop_a.name = "Secret Garage Alpha"
    shop_a.postal_code = "L8S 1A1"
    shop_a.subarea_id = sub.id

    shop_b = make_shop(session)
    shop_b.name = "Secret Garage Beta"
    shop_b.postal_code = "L8S 2B2"
    shop_b.subarea_id = sub.id

    active_offer(session, shop_a, package="set_of_4", price=42000)
    active_offer(session, shop_b, package="set_of_4", price=46000)
    session.flush()

    cards = public(client, "buy_4_tires")
    assert len(cards) == 2
    labels = [c["shop_name"] for c in cards]
    assert labels[0].startswith("Verified Partner A · Hamilton · Westdale (L8S)")
    assert labels[1].startswith("Verified Partner B · Hamilton · Westdale (L8S)")
    assert "Secret Garage" not in str(cards)
    assert all(c["shop_identity_hidden"] is True and c["shop_slug"] is None for c in cards)


def test_no_postal_code_competing_shops_still_get_neutral_partner_letters(client, session):
    shop_a = make_shop(session)
    shop_a.name = "Secret No Postal Alpha"
    shop_a.postal_code = None

    shop_b = make_shop(session)
    shop_b.name = "Secret No Postal Beta"
    shop_b.postal_code = None

    active_offer(session, shop_a, package="set_of_4", price=41000)
    active_offer(session, shop_b, package="set_of_4", price=45000)
    session.flush()

    cards = public(client, "buy_4_tires")
    assert len(cards) == 2
    labels = [c["shop_name"] for c in cards]
    assert labels[0].startswith("Verified Partner A · Hamilton")
    assert labels[1].startswith("Verified Partner B · Hamilton")
    assert "Secret No Postal" not in str(cards)
    assert all(c["shop_identity_hidden"] is True and c["shop_slug"] is None for c in cards)
