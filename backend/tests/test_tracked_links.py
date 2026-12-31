"""Tracked links, and what is allowed to leave the building in an advertisement."""
from datetime import datetime, timezone

import pytest

import links
import server  # noqa: F401
from models import City

from tests.test_shop_onboarding_self_and_photos import (  # noqa: F401
    ADMIN, client, go_live, make_offer, make_shop, session,
)


def test_link_follows_the_documented_campaign_name():
    built = links.tracked_link("https://example.test/", "hamilton", "kijiji",
                               datetime(2026, 12, 30, tzinfo=timezone.utc))
    assert built["campaign"] == "t4t-hamilton-kijiji-202612"
    assert built["url"] == ("https://example.test/hamilton?source=kijiji"
                            "&campaign=t4t-hamilton-kijiji-202612")


def test_no_shop_link_channel_exists():
    # source=shop_link waives the referral fee; a marketing builder must not be able to hand it out.
    with pytest.raises(ValueError):
        links.tracked_link("https://example.test", "hamilton", "shop_link")


def test_links_route_needs_the_admin_token_and_a_real_city(client):
    assert client.get("/api/admin/links?city=hamilton").status_code == 401
    assert client.get("/api/admin/links?city=atlantis", headers=ADMIN).status_code == 404


def test_links_carry_a_qr_for_the_printed_channel_only(client):
    body = client.get("/api/admin/links?city=hamilton", headers=ADMIN).json()
    by_channel = {item["channel"]: item for item in body["links"]}
    assert set(by_channel) == set(links.CHANNELS)
    assert "<svg" in by_channel["qr"]["qr_svg"]
    assert [c for c, item in by_channel.items() if "qr_svg" in item] == ["qr"]


def test_demo_prices_are_never_advertised_even_off_production(client, session):
    city = session.query(City).filter_by(slug="hamilton").one()
    city.public_listing_enabled = True
    go_live(session, city)
    before = client.get("/api/admin/links?city=hamilton", headers=ADMIN).json()["real_price_count"]
    shop = make_shop(session, city_slug="hamilton", name="Invented Demo Tires")
    shop.is_demo = True
    offer = make_offer(session, shop, size="235/45R18")
    offer.is_demo = True
    session.flush()

    # The wall on a staging host shows it; the advertisement must not.
    wall = client.get("/api/public/cities/hamilton/offers").json()
    assert any(o["id"] == str(offer.id) for o in wall["offers"])
    kit = client.get("/api/admin/cities/hamilton/channel-kit", headers=ADMIN).json()
    assert "235/45R18" not in str(kit)
    assert "Invented Demo Tires" not in str(kit)
    after = client.get("/api/admin/links?city=hamilton", headers=ADMIN).json()
    assert after["real_price_count"] == before
