"""Does the address we put in every email still answer?

One stored value builds every link the product sends, and until this module existed nothing asked it a
question. A site can move to a new domain and keep mailing the old one indefinitely, because a wrong
string is indistinguishable from a right one until somebody clicks it.

These tests hold the behaviour that matters: the check reads the address's own health route rather than
trusting a 200 from anything, it says which of the several ways an address can be wrong actually
happened, it never raises because a wrong address is the case it exists to describe, and its answer is
cached so opening a settings screen is not a load test on our own host.

No database and no network: the fetch is injected.
"""
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import link_check  # noqa: E402

NOW = datetime(2026, 12, 27, 20, 0, tzinfo=timezone.utc)


def opener_returning(status, body=b"", seen=None):
    def opener(url, timeout):
        if seen is not None:
            seen.append(url)
        return status, body
    return opener


def test_a_healthy_answer_is_the_address_serving_this_app():
    result = link_check.probe("https://tires4today.ca", opener=opener_returning(200, b'{"status":"ok"}'),
                              now=NOW)
    assert result["reachable"] is True
    assert result["configured"] is True
    assert result["status"] == 200
    assert result["url"] == "https://tires4today.ca"
    assert "serves the app" in result["detail"]
    assert result["checked_at"] == NOW.isoformat()


def test_it_asks_the_health_route_and_not_merely_the_home_page():
    seen = []
    link_check.probe("https://example.test", opener=opener_returning(200, b'{"status":"ok"}', seen), now=NOW)
    assert seen == ["https://example.test/api/health"]


def test_a_trailing_slash_does_not_become_a_double_slash():
    seen = []
    result = link_check.probe("https://example.test/", opener=opener_returning(200, b'{"status":"ok"}', seen),
                              now=NOW)
    assert seen == ["https://example.test/api/health"]
    assert result["url"] == "https://example.test"


def test_a_host_that_no_longer_exists_is_described_as_nothing_being_there():
    # This is the shape of the failure that started this: a Railway host answering its own 404.
    result = link_check.probe("https://t4.up.railway.app", opener=opener_returning(404), now=NOW)
    assert result["reachable"] is False
    assert result["status"] == 404
    assert "Nothing is there" in result["detail"]


def test_a_200_from_something_else_is_not_mistaken_for_this_app():
    result = link_check.probe("https://parked.example", opener=opener_returning(200, b"<html>for sale</html>"),
                              now=NOW)
    assert result["reachable"] is False
    assert "not with this app" in result["detail"]


def test_a_json_answer_without_our_health_shape_is_also_not_this_app():
    result = link_check.probe("https://other.example", opener=opener_returning(200, b'{"service":"bitunix"}'),
                              now=NOW)
    assert result["reachable"] is False


def test_no_answer_at_all_names_the_likely_cause_rather_than_a_stack_trace():
    result = link_check.probe("https://not-yet.example", opener=opener_returning(None), now=NOW)
    assert result["reachable"] is False
    assert result["status"] is None
    assert "Did not answer" in result["detail"]
    assert "DNS" in result["detail"]


def test_an_unset_address_says_so_instead_of_inventing_one():
    result = link_check.probe("", now=NOW)
    assert result["configured"] is False
    assert result["reachable"] is False
    assert "No public app address is set" in result["detail"]


def test_an_address_without_a_scheme_is_refused_before_anything_is_fetched():
    seen = []
    result = link_check.probe("tires4today.ca", opener=opener_returning(200, b'{"status":"ok"}', seen), now=NOW)
    assert seen == []
    assert result["reachable"] is False
    assert "https://" in result["detail"]


def test_the_answer_is_cached_so_two_screens_are_not_two_requests():
    link_check.forget()
    calls = []

    def probe_fn(url):
        calls.append(url)
        return {"reachable": True}

    first = link_check.check("https://example.test", probe_fn=probe_fn, clock=lambda: 100.0)
    second = link_check.check("https://example.test", probe_fn=probe_fn, clock=lambda: 160.0)
    assert first == second
    assert calls == ["https://example.test"]


def test_asking_for_now_does_ask_again():
    link_check.forget()
    calls = []

    def probe_fn(url):
        calls.append(url)
        return {"reachable": len(calls) > 1}

    link_check.check("https://example.test", probe_fn=probe_fn, clock=lambda: 100.0)
    second = link_check.check("https://example.test", force=True, probe_fn=probe_fn, clock=lambda: 101.0)
    assert second["reachable"] is True
    assert len(calls) == 2


def test_a_cache_older_than_the_window_is_replaced():
    link_check.forget()
    calls = []

    def probe_fn(url):
        calls.append(url)
        return {"reachable": True}

    link_check.check("https://example.test", probe_fn=probe_fn, clock=lambda: 0.0)
    link_check.check("https://example.test", probe_fn=probe_fn,
                     clock=lambda: float(link_check.CACHE_SECONDS + 1))
    assert len(calls) == 2


def test_forgetting_clears_what_was_remembered():
    link_check.forget()
    link_check.check("https://example.test", probe_fn=lambda url: {"reachable": True}, clock=lambda: 5.0)
    link_check.forget()
    calls = []
    link_check.check("https://example.test", probe_fn=lambda url: calls.append(url) or {"reachable": True},
                     clock=lambda: 6.0)
    assert calls == ["https://example.test"]


def test_a_network_failure_describes_itself_instead_of_raising(monkeypatch):
    """The screen that shows this is the screen that fixes it, so a failure must not become an error."""

    def exploding(*args, **kwargs):
        raise OSError("the network is on fire")

    monkeypatch.setattr(link_check.urllib.request, "urlopen", exploding)
    result = link_check.probe("https://example.test", now=NOW)
    assert result["reachable"] is False
    assert result["status"] is None
    assert "Did not answer" in result["detail"]


def test_the_check_is_closed_to_anyone_without_an_owner_session():
    """It reports on the address the owner is the one allowed to set, so it is not a public endpoint."""
    from fastapi.testclient import TestClient

    import server

    response = TestClient(server.app).get("/api/admin/settings/links/check")
    assert response.status_code == 401


def test_the_public_config_names_the_site_its_own_address():
    """The front end's canonical comes from the same stored value, so it is published with the config.

    Asked through the route rather than the function, so a rename or an unwired router fails here.
    """
    from fastapi.testclient import TestClient

    import server

    # No address is stored in a bare test environment, and an empty answer is the honest one: a page
    # then names its own address. What is held here is that the key exists and is a string, because the
    # front end reads it on every page.
    body = TestClient(server.app).get("/api/public/config").json()
    assert isinstance(body["site_url"], str)
