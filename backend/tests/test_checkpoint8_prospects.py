"""Checkpoint 8, first slice: prospect import and the onboarding order.

The rule under test: a shop list is a call list, not offer data. Importing it creates prospects only,
never shops, offers, leads or quotes, and re-importing a corrected list can never double the pipeline.
"""
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402
from db import engine, get_session  # noqa: E402
from models import City, InterestRegistration, Lead, Prospect, Quote, Shop, ShopOffer  # noqa: E402

TOKEN = os.environ.setdefault("ADMIN_TOKEN", "test-token")

SAMS_HEADER = "Shop,City,Address,Phone,Rating,Reviews,Website,Sells used tires?,Sequence stage\n"
SAMS_ROWS = (
    'Bytown Commercial Tires,Ottawa,"3165 Swansea Crescent, Ottawa, ON K1G 3W5",(613) 262-0987,5,52,'
    "https://bytowntires.com/,,1 Not called\n"
    'Noor tires,Ottawa,"2615 Blackwell St Unit 106, Ottawa, ON K1B 4E4",(613) 889-6394,5,2,'
    "https://noortires.com/,YES,1 Not called\n"
)


@pytest.fixture()
def session():
    """Savepoint, rolled back, so the preview database keeps no prospects."""
    conn = engine.connect()
    trans = conn.begin()
    s = Session(bind=conn, join_transaction_mode="create_savepoint")
    # Start from an empty pipeline whatever the developer's local database holds; the rollback restores it.
    s.execute(delete(Prospect))
    s.execute(delete(InterestRegistration))
    s.flush()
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


def post(client, body, confirm=False):
    return client.post(
        f"/api/admin/prospects/import?confirm={'true' if confirm else 'false'}",
        content=body.encode("utf-8"),
        headers={"Authorization": f"Bearer {TOKEN}"},
    )


def counts(session):
    return {model.__tablename__: session.scalar(select(func.count()).select_from(model))
            for model in (Prospect, Shop, ShopOffer, Lead, Quote)}


def test_the_master_list_previews_every_row_without_writing_anything(client, session):
    before = counts(session)
    response = post(client, SAMS_HEADER + SAMS_ROWS)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["valid_count"] == 2 and body["invalid_count"] == 0 and body["created"] == 0
    first = body["rows"][0]
    assert first["business_name"] == "Bytown Commercial Tires"
    assert first["city"] == "Ottawa"
    assert first["phone"] == "(613) 262-0987"  # normalised to the NANP shape we store
    assert first["contact_status"] == "not_contacted"
    assert counts(session) == before


def test_confirm_creates_prospects_and_nothing_else(client, session):
    before = counts(session)
    response = post(client, SAMS_HEADER + SAMS_ROWS, confirm=True)
    assert response.status_code == 200, response.text
    assert response.json()["created"] == 2

    rows = session.scalars(select(Prospect).order_by(Prospect.business_name)).all()
    assert [row.business_name for row in rows] == ["Bytown Commercial Tires", "Noor tires"]
    assert {row.import_source for row in rows} == {"Shops master list"}
    assert {row.contact_status for row in rows} == {"not_contacted"}
    ottawa = session.scalar(select(City).where(City.slug == "ottawa"))
    assert {row.city_id for row in rows} == {ottawa.id}

    after = counts(session)
    assert after["prospects"] == before["prospects"] + 2
    for model in ("shops", "shop_offers", "leads", "quotes"):
        assert after[model] == before[model], f"{model} must not change"


def test_a_facebook_only_seller_can_be_added_without_a_phone_or_website(client, session):
    """An independent seller may have only a Facebook page. That is enough to start onboarding."""
    body = (
        "Shop,City,Facebook\n"
        "Facebook Tire Seller,Ottawa,https://www.facebook.com/fbtireseller\n"
    )
    response = post(client, body, confirm=True)
    assert response.status_code == 200, response.text
    assert response.json()["created"] == 1

    row = session.scalar(select(Prospect).where(Prospect.business_name == "Facebook Tire Seller"))
    assert row.website == "https://www.facebook.com/fbtireseller"
    assert row.phone is None and row.email is None

    signed = client.post(
        f"/api/admin/prospects/{row.id}/convert",
        json={},
        headers={"Authorization": f"Bearer {TOKEN}"},
    )
    assert signed.status_code == 200, signed.text
    assert signed.json()["shop"]["status"] == "onboarding"
    assert signed.json()["shop"]["install_capacity_per_day"] == 0
    assert signed.json()["prospect"]["social_source"] == "Facebook"


def test_rating_reviews_and_the_used_tire_flag_land_in_notes(client, session):
    post(client, SAMS_HEADER + SAMS_ROWS, confirm=True)
    row = session.scalar(select(Prospect).where(Prospect.business_name == "Noor tires"))
    assert "Rating 5 (2 reviews)" in row.notes
    assert "Sells used tires" in row.notes
    assert "Listed stage" not in row.notes  # contact_status carries the stage, so notes do not repeat it


def test_importing_the_same_list_twice_creates_no_duplicates(client, session):
    post(client, SAMS_HEADER + SAMS_ROWS, confirm=True)
    second = post(client, SAMS_HEADER + SAMS_ROWS, confirm=True)
    assert second.status_code == 200
    body = second.json()
    assert body["duplicate_count"] == 2 and body["created"] == 0 and body["valid_count"] == 0


def test_a_second_list_with_the_same_phone_is_a_duplicate_even_under_a_new_name(client, session):
    post(client, SAMS_HEADER + SAMS_ROWS, confirm=True)
    renamed = (
        "Shop,City,Address,Phone,Rating,Reviews,Website,Sells used tires?,Sequence stage\n"
        'Bytown Tires (new owner),Ottawa,3165 Swansea Crescent,(613) 262-0987,4,10,,,1 Not called\n'
    )
    body = post(client, renamed, confirm=True).json()
    assert body["duplicate_count"] == 1 and body["created"] == 0


def test_an_unknown_city_is_rejected_with_the_reason_and_creates_nothing(client, session):
    rows = "Shop,City,Phone\nTest Shop,Atlantis,6135550100\n"
    before = session.scalar(select(func.count()).select_from(Prospect))
    body = post(client, rows, confirm=True).json()
    assert body["invalid_count"] == 1 and body["created"] == 0
    assert "Unknown city: Atlantis." in body["rows"][0]["errors"]
    assert session.scalar(select(func.count()).select_from(Prospect)) == before


def test_a_row_without_a_business_name_is_rejected(client):
    rows = "Shop,City\n,Ottawa\n"
    body = post(client, rows, confirm=True).json()
    assert body["invalid_count"] == 1
    assert "Business name is empty." in body["rows"][0]["errors"]


def test_a_file_without_a_city_column_is_refused_outright(client):
    response = post(client, "Shop,Phone\nA Shop,6135550100\n")
    assert response.status_code == 422
    assert "city" in response.json()["detail"]


def test_plain_header_names_import_as_well_as_the_master_list_headers(client, session):
    rows = "business_name,city,phone,status\nPlain Header Shop,Hamilton,9055550123,Contacted\n"
    body = post(client, rows, confirm=True).json()
    assert body["created"] == 1
    row = session.scalar(select(Prospect).where(Prospect.business_name == "Plain Header Shop"))
    assert row.contact_status == "contacted"


@pytest.mark.parametrize("stage,expected", [
    ("1 Not called", "not_contacted"),
    ("2 Contacted", "contacted"),
    ("3 Interested", "interested"),
    ("Interested", "interested"),
    ("Declined", "declined"),
    ("Converted - signed", "converted"),
    ("", "not_contacted"),
])
def test_call_stage_maps_to_a_known_contact_status(client, session, stage, expected):
    rows = f"Shop,City,Sequence stage\nStage Shop {stage or 'blank'},Hamilton,{stage}\n"
    body = post(client, rows, confirm=True).json()
    assert body["created"] == 1
    row = session.scalar(select(Prospect).where(Prospect.business_name == f"Stage Shop {stage or 'blank'}"))
    assert row.contact_status == expected


def test_the_import_requires_the_admin_token(client):
    body = SAMS_HEADER + SAMS_ROWS
    assert client.post("/api/admin/prospects/import", content=body.encode()).status_code == 401
    assert client.get("/api/admin/prospects").status_code == 401


def test_the_call_list_reads_back_with_its_onboarding_order(client, session):
    post(client, SAMS_HEADER + SAMS_ROWS, confirm=True)
    response = client.get("/api/admin/prospects", headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert {row["business_name"] for row in body["prospects"]} == {"Bytown Commercial Tires", "Noor tires"}
    assert body["prospects"][0]["city_status"] in {"live", "onboarding", "planned", "paused"}
    by_city = {row["city_slug"]: row for row in body["cities"]}
    assert by_city["ottawa"]["prospects"] == 2
    assert by_city["ottawa"]["priority"] == "shops_need_calls"


def test_a_city_with_drivers_waiting_and_no_prospects_is_the_most_urgent(client, session):
    """The whole point of the table: demand without shops is the top of the call list."""
    hamilton = session.scalar(select(City).where(City.slug == "hamilton"))
    session.add(InterestRegistration(city_id=hamilton.id, email="waiting@example.com",
                                      consent_given=True, consent_text="x"))
    session.flush()

    body = client.get("/api/admin/prospects", headers={"Authorization": f"Bearer {TOKEN}"}).json()
    first = body["cities"][0]
    assert first["city_slug"] == "hamilton"
    assert first["drivers_waiting"] == 1 and first["prospects"] == 0
    assert first["priority"] == "demand_needs_shops"


def test_a_city_with_prospects_and_demand_is_in_progress(client, session):
    hamilton = session.scalar(select(City).where(City.slug == "hamilton"))
    session.add(InterestRegistration(city_id=hamilton.id, email="waiting@example.com",
                                      consent_given=True, consent_text="x"))
    session.flush()
    post(client, "Shop,City,Phone\nHamilton Shop,Hamilton,9055550123\n", confirm=True)

    body = client.get("/api/admin/prospects", headers={"Authorization": f"Bearer {TOKEN}"}).json()
    row = next(item for item in body["cities"] if item["city_slug"] == "hamilton")
    assert row["prospects"] == 1 and row["drivers_waiting"] == 1
    assert row["priority"] == "in_progress"


def test_the_summary_covers_every_city_even_with_nothing_imported(client):
    body = client.get("/api/admin/prospects", headers={"Authorization": f"Bearer {TOKEN}"}).json()
    slugs = {row["city_slug"] for row in body["cities"]}
    assert {"ottawa", "toronto", "hamilton"}.issubset(slugs)
    assert all(row["priority"] in {
        "demand_needs_shops", "shops_need_calls", "in_progress", "ready", "not_started"
    } for row in body["cities"])


def test_the_list_can_be_filtered_by_city_and_status(client, session):
    post(client, "Shop,City,Phone,Status\nFiltered Shop,Toronto,4165550123,Interested\n"
                "Other Shop,Ottawa,6135550199,\n", confirm=True)
    headers = {"Authorization": f"Bearer {TOKEN}"}
    by_city = client.get("/api/admin/prospects?city=toronto", headers=headers).json()
    assert by_city["count"] == 1 and by_city["prospects"][0]["business_name"] == "Filtered Shop"
    by_status = client.get("/api/admin/prospects?status=interested", headers=headers).json()
    assert [row["business_name"] for row in by_status["prospects"]] == ["Filtered Shop"]
    assert client.get("/api/admin/prospects?city=atlantis", headers=headers).status_code == 404


def test_a_contacted_prospect_is_counted_as_worked(client, session):
    post(client, "Shop,City\nCalled Shop,Ottawa\nHot Shop,Ottawa\n", confirm=True)
    called = session.scalar(select(Prospect).where(Prospect.business_name == "Called Shop"))
    called.contact_status = "contacted"
    session.flush()
    row = next(item for item in client.get("/api/admin/prospects",
                                           headers={"Authorization": f"Bearer {TOKEN}"}).json()["cities"]
               if item["city_slug"] == "ottawa")
    assert row["contacted"] == 1 and row["prospects"] == 2


def patch(client, prospect_id, body):
    return client.patch(f"/api/admin/prospects/{prospect_id}", json=body,
                        headers={"Authorization": f"Bearer {TOKEN}"})


def one(session, name):
    return session.scalar(select(Prospect).where(Prospect.business_name == name))


def test_recording_a_call_sets_the_status_and_a_contact_time(client, session):
    post(client, "Shop,City\nCall Me,Ottawa\n", confirm=True)
    row = one(session, "Call Me")
    assert row.last_contacted_at is None

    response = patch(client, row.id, {"contact_status": "contacted", "notes": "Wants a callback Tuesday"})
    assert response.status_code == 200, response.text
    assert response.json()["contact_status"] == "contacted"
    session.refresh(row)
    assert row.contact_status == "contacted"
    assert row.last_contacted_at is not None
    assert row.notes == "Wants a callback Tuesday"


def test_a_status_the_list_cannot_produce_is_refused(client, session):
    post(client, "Shop,City\nOdd Shop,Ottawa\n", confirm=True)
    row = one(session, "Odd Shop")
    assert patch(client, row.id, {"contact_status": "vibes"}).status_code == 422


def test_a_prospect_cannot_be_called_converted_without_a_shop(client, session):
    post(client, "Shop,City\nLabel Only,Ottawa\n", confirm=True)
    row = one(session, "Label Only")
    response = patch(client, row.id, {"contact_status": "converted"})
    assert response.status_code == 422
    assert "mark the shop as signed" in response.json()["detail"].lower()
    session.refresh(row)
    assert row.contact_status == "not_contacted"


def test_recorded_work_cannot_be_reset_to_not_called(client, session):
    post(client, "Shop,City\nWorked Shop,Ottawa\n", confirm=True)
    row = one(session, "Worked Shop")
    patch(client, row.id, {"contact_status": "declined"})
    assert patch(client, row.id, {"contact_status": "not_contacted"}).status_code == 422


def test_converting_creates_an_onboarding_shop_and_links_the_prospect(client, session):
    post(client, 'Shop,City,Phone,Address\nSigned Shop,Ottawa,6135550111,"1 Main St, Ottawa"\n',
         confirm=True)
    row = one(session, "Signed Shop")
    response = client.post(f"/api/admin/prospects/{row.id}/convert", json={"email": "shop@example.com"},
                           headers={"Authorization": f"Bearer {TOKEN}"})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["shop"]["status"] == "onboarding"  # never active, never live
    assert body["shop"]["city"] == "Ottawa"
    assert body["prospect"]["contact_status"] == "converted"

    shop = session.scalar(select(Shop).where(Shop.slug == body["shop"]["slug"]))
    assert shop.is_demo is False
    assert shop.email == "shop@example.com"
    assert shop.phone == "(613) 555-0111"
    assert shop.approved_at is not None
    session.refresh(row)
    assert row.converted_shop_id == shop.id


def test_conversion_publishes_nothing_and_creates_no_leads_or_offers(client, session):
    post(client, "Shop,City\nQuiet Shop,Ottawa\n", confirm=True)
    row = one(session, "Quiet Shop")
    before = counts(session)
    client.post(f"/api/admin/prospects/{row.id}/convert", json={},
                headers={"Authorization": f"Bearer {TOKEN}"})
    after = counts(session)
    assert after["shops"] == before["shops"] + 1
    for model in ("shop_offers", "leads", "quotes"):
        assert after[model] == before[model], f"{model} must not change"

    public = client.get("/api/public/offers?city=ottawa&need=buy_4&size=205/55R16")
    assert public.status_code == 200
    assert all(offer.get("shop") != "Quiet Shop" for offer in public.json().get("offers", []))


def test_a_shop_cannot_be_signed_twice(client, session):
    post(client, "Shop,City\nTwice Shop,Ottawa\n", confirm=True)
    row = one(session, "Twice Shop")
    headers = {"Authorization": f"Bearer {TOKEN}"}
    assert client.post(f"/api/admin/prospects/{row.id}/convert", json={}, headers=headers).status_code == 200
    second = client.post(f"/api/admin/prospects/{row.id}/convert", json={}, headers=headers)
    assert second.status_code == 422
    assert "already signed" in second.json()["detail"].lower()


def test_status_and_conversion_need_the_admin_token(client, session):
    post(client, "Shop,City\nGuarded Shop,Ottawa\n", confirm=True)
    row = one(session, "Guarded Shop")
    assert client.patch(f"/api/admin/prospects/{row.id}", json={"contact_status": "contacted"}).status_code == 401
    assert client.post(f"/api/admin/prospects/{row.id}/convert", json={}).status_code == 401


def test_an_unknown_prospect_is_a_clean_404(client):
    headers = {"Authorization": f"Bearer {TOKEN}"}
    missing = "00000000-0000-0000-0000-000000000000"
    assert client.patch(f"/api/admin/prospects/{missing}", json={}, headers=headers).status_code == 404
    assert client.post(f"/api/admin/prospects/{missing}/convert", json={}, headers=headers).status_code == 404


def test_signing_a_shop_moves_its_city_off_the_top_of_the_call_order(client, session):
    hamilton = session.scalar(select(City).where(City.slug == "hamilton"))
    session.add(InterestRegistration(city_id=hamilton.id, email="waiting@example.com",
                                     consent_given=True, consent_text="x"))
    session.flush()
    post(client, "Shop,City\nHamilton First,Hamilton\n", confirm=True)
    row = one(session, "Hamilton First")
    headers = {"Authorization": f"Bearer {TOKEN}"}
    assert client.post(f"/api/admin/prospects/{row.id}/convert", json={}, headers=headers).status_code == 200

    cities = client.get("/api/admin/prospects", headers=headers).json()["cities"]
    hamilton_row = next(item for item in cities if item["city_slug"] == "hamilton")
    assert hamilton_row["converted"] == 1
    assert hamilton_row["priority"] == "ready"


def test_search_finds_a_prospect_beyond_the_first_page_and_pages_are_stable(client, session):
    city = session.scalar(select(City).where(City.slug == "hamilton"))
    session.add_all([Prospect(city_id=city.id, business_name=f"AAA Search Test {i:03}",
                              contact_status="not_contacted") for i in range(205)])
    session.add(Prospect(city_id=city.id, business_name="ZZZ Unique Search Target",
                         contact_status="not_contacted"))
    session.flush()
    headers = {"Authorization": f"Bearer {TOKEN}"}
    found = client.get("/api/admin/prospects", params={"search": "Unique Search Target"}, headers=headers)
    assert found.status_code == 200, found.text
    assert found.json()["total"] == 1
    assert found.json()["prospects"][0]["business_name"] == "ZZZ Unique Search Target"
    second = client.get("/api/admin/prospects", params={"limit": 200, "offset": 200}, headers=headers)
    assert second.json()["total"] == 206
    assert second.json()["count"] == 6
    assert any(r["business_name"] == "ZZZ Unique Search Target" for r in second.json()["prospects"])
    literal = client.get("/api/admin/prospects", params={"search": "%"}, headers=headers)
    assert literal.json()["total"] == 0
