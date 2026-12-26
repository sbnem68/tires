"""A photograph must be answered as a photograph, and said so unambiguously.

The site serves `public/examples/` from the same process as the API, and the image it runs on has
no `/etc/mime.types` while its Python has no WebP entry: every `.webp` went out as `text/plain`.
That only worked because no `X-Content-Type-Options` was sent, so the browser was free to sniff an
image out of a text response. These tests hold both halves: the type is stated by us, and `nosniff`
now tells every browser to believe it. If the type table ever regresses, this fails loudly here
instead of quietly on the live site.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from server import media_type_for, mount_site


@pytest.fixture()
def site(tmp_path):
    examples = tmp_path / "examples" / "225-55r17-turanza"
    examples.mkdir(parents=True)
    (tmp_path / "index.html").write_text("<!doctype html><div id=root></div>", encoding="utf-8")
    (examples / "1.webp").write_bytes(b"RIFF\x00\x00\x00\x00WEBPVP8 ")
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "logo.svg").write_text("<svg xmlns='http://www.w3.org/2000/svg'/>", encoding="utf-8")
    (tmp_path / "backup.bin").write_bytes(b"\x00\x01\x02")
    app = FastAPI()
    mount_site(app, str(tmp_path))
    return TestClient(app)


def test_a_photograph_is_served_as_an_image(site):
    """The regression that reached the live site: WebP answered as text."""
    response = site.get("/examples/225-55r17-turanza/1.webp")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/webp"


def test_the_browser_is_told_not_to_sniff(site):
    """`nosniff` is only safe once the type is right, so it is asserted alongside it."""
    response = site.get("/examples/225-55r17-turanza/1.webp")
    assert response.headers["x-content-type-options"] == "nosniff"


def test_the_page_and_a_plain_file_keep_their_own_types(site):
    assert site.get("/").headers["content-type"].startswith("text/html")
    assert site.get("/notes.txt").headers["content-type"].startswith("text/plain")


def test_an_svg_is_not_served_as_text(site):
    """A sniffed SVG is a script vector; stated as `image/svg+xml` with `nosniff` it is not."""
    response = site.get("/logo.svg")
    assert response.headers["content-type"] == "image/svg+xml"
    assert response.headers["x-content-type-options"] == "nosniff"


def test_an_unknown_extension_is_a_download_rather_than_a_guess(site):
    response = site.get("/backup.bin")
    assert response.headers["content-type"] == "application/octet-stream"


def test_the_type_table_does_not_depend_on_the_hosts_mime_file():
    """The whole point: these answers must not move with `/etc/mime.types` on the image."""
    assert media_type_for("/x/1.webp") == "image/webp"
    assert media_type_for("/x/1.WEBP") == "image/webp"
    assert media_type_for("/x/app.js") == "text/javascript; charset=utf-8"
    assert media_type_for("/x/font.woff2") == "font/woff2"
    assert media_type_for("/x/mystery.qqq") == "application/octet-stream"
