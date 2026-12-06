"""Hamilton demo data: generated offers respect the schema's all-in rules; non-live cities show no offers."""
import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import server  # noqa: E402
import seed_hamilton_demo as demo  # noqa: E402
from models import Shop  # noqa: E402


def make_offers(name, used):
    import uuid
    shop = Shop(id=uuid.uuid4(), name=name, slug=demo.slugify(name))
    return list(demo.build_offers(shop, used))


def test_offers_are_deterministic_all_in_and_flagged_demo():
    a, b = make_offers("Decent Tires", False), make_offers("Decent Tires", False)
    assert [(o.brand, o.price_all_in_cents) for o in a] == [(o.brand, o.price_all_in_cents) for o in b]
    for o in a:
        assert o.is_demo and o.status == "active" and o.price_all_in_cents > 0
        assert (o.package_type, o.tire_count) in (("pair", 2), ("set_of_4", 4))
        assert o.tire_sizes


def test_used_shop_gets_used_offers_and_each_package_per_brand():
    offers = make_offers("Used Tires Hamilton", True)
    assert any(o.condition == "used" for o in offers)
    assert len(offers) % 2 == 0


def test_offers_endpoint_validates_and_hides_non_live_cities():
    client = TestClient(server.app)
    assert client.get("/api/public/offers?city=nowhere").status_code == 404
    assert client.get("/api/public/offers?city=toronto&package=bogus").status_code == 422
    assert client.get("/api/public/offers?city=toronto").json()["shops"] == []
