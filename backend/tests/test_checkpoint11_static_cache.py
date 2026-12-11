"""The built site must not outlive its own bundle.

Every deploy renames `main.<hash>.js` and deletes the old one, so a browser holding yesterday's
`index.html` asks for a script that now 404s and the site looks broken until the page is loaded a
second time. These tests hold the two halves of the fix: the HTML is always revalidated, and the
hashed bundle is cached hard. Without the first, the fault returns with every deploy.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import mount_site


@pytest.fixture()
def site(tmp_path):
    (tmp_path / "static" / "js").mkdir(parents=True)
    (tmp_path / "index.html").write_text("<!doctype html><div id=root></div>", encoding="utf-8")
    (tmp_path / "static" / "js" / "main.abc123.js").write_text("console.log(1)", encoding="utf-8")
    app = FastAPI()
    mount_site(app, str(tmp_path))
    return TestClient(app)


def test_the_page_is_revalidated_on_every_load(site):
    response = site.get("/")
    assert response.status_code == 200
    assert "no-cache" in response.headers["cache-control"]


def test_a_deep_link_gets_the_page_with_the_same_policy(site):
    response = site.get("/quote/abc")
    assert response.status_code == 200
    assert "<div id=root>" in response.text
    assert "no-cache" in response.headers["cache-control"]


def test_the_hashed_bundle_is_cached_hard(site):
    response = site.get("/static/js/main.abc123.js")
    assert response.status_code == 200
    assert "immutable" in response.headers["cache-control"]
    assert "max-age=31536000" in response.headers["cache-control"]


def test_a_stale_bundle_name_stays_a_404_and_is_not_answered_with_html(site):
    """The case that made the site need two loads: the old script is gone, and the page must not
    pretend otherwise. A 404 is what tells the browser to fetch a fresh index instead."""
    response = site.get("/static/js/main.fromthepast.js")
    assert response.status_code == 404
    assert "text/html" not in response.headers.get("content-type", "")


def test_the_api_is_never_answered_with_the_page(site):
    response = site.get("/api/anything-at-all")
    assert response.status_code == 404
    assert "<div id=root>" not in response.text
