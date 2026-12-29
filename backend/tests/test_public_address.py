"""Does the address every link is built from get corrected when it stops answering?

One stored value builds every link the product sends, and nothing used to act on the fact that it had
stopped answering: links kept pointing at a Railway host that returned its own 404, and the only way out
was an owner noticing and retyping it. `public_address` watches that value, and these tests hold the
behaviour that makes watching it safe: nothing is trusted before it is measured, a replacement must be an
address the product just served a page on and must pass the same health check, the reading that builds a
link never probes and never raises, a value a person saved is never overwritten, and nothing is written at
all where the deployment has not allowed it.

No network and no threads: the probe, the saved value, the observations and the write are all injected.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import public_address  # noqa: E402

DEAD = "https://t4.up.railway.app"
LIVE = "https://tires4today.ca"


def answer(reachable, detail=""):
    return {"url": "", "configured": True, "reachable": reachable,
            "status": 200 if reachable else 404, "detail": detail or "measured", "checked_at": ""}


def prober(*, live=(), seen=None):
    """A probe that says yes for the addresses in `live` and no for the rest."""
    def probe(url):
        if seen is not None:
            seen.append(url)
        return answer(url in live, "Nothing is there: the host answered 404.")
    return probe


def recorder(writes):
    """A write that records the value and reports success, the way the real one does."""
    def write(value):
        writes.append(value)
        return True
    return write


def run(monkeypatch, *, configured, live=(), observed=None, enabled=True, now=None, write=None, seen=None):
    monkeypatch.setenv("PUBLIC_APP_URL_REPAIR", "on" if enabled else "off")
    monkeypatch.setenv("PUBLIC_APP_TRUSTED_ORIGINS", LIVE)
    return public_address.assess(
        probe_fn=prober(live=live, seen=seen),
        configured_fn=lambda: configured,
        observed_fn=lambda: observed,
        write_fn=write or (lambda value: True),
        now=now,
    )


@pytest.fixture(autouse=True)
def _fresh_measurements():
    public_address.reset()
    yield
    public_address.reset()


# --------------------------------------------------------------------------- what a host must look like
def test_a_public_host_becomes_the_origin_a_link_can_be_built_from():
    assert public_address.public_origin("https", "tires4today.ca") == "https://tires4today.ca"
    assert public_address.public_origin("HTTPS", "Tires4Today.CA") == "https://tires4today.ca"


def test_a_port_is_dropped_rather_than_carried_into_a_link():
    assert public_address.public_origin("https", "tires4today.ca:443") == "https://tires4today.ca"


def test_the_network_talking_to_itself_is_not_a_public_address():
    # Every one of these answers inside the container and nowhere else, so a link built from one is a
    # link that works for the server and for nobody who clicks it.
    for scheme, host in (("https", "localhost"), ("https", "127.0.0.1"), ("https", "10.0.0.5"),
                         ("https", "[::1]"), ("https", "tires4today"), ("https", "api.internal"),
                         ("https", "cache.railway.internal"), ("https", "box.local"),
                         ("ftp", "tires4today.ca"), ("", "tires4today.ca")):
        assert public_address.public_origin(scheme, host) is None, (scheme, host)


def test_a_request_with_no_host_header_teaches_nothing(monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL_REPAIR", "off")
    assert public_address.note_request("https", None) is None
    assert public_address.observed_origin() is None


# --------------------------------------------------------------------------- the cheap answer
def test_a_link_is_built_from_the_saved_address_before_anything_is_measured():
    # The reading runs on the path that sends a driver's confirmation. Before the watcher has measured
    # anything it must be exactly what it always was, or a new behaviour has been smuggled into the
    # hottest path in the product.
    assert public_address.effective(DEAD) == DEAD


def test_a_link_stops_being_built_from_an_address_proven_not_to_answer(monkeypatch):
    run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE)
    assert public_address.effective(DEAD) == LIVE


def test_a_link_keeps_its_saved_address_when_that_address_answers(monkeypatch):
    run(monkeypatch, configured=LIVE, live=(LIVE,), observed=LIVE)
    assert public_address.effective(LIVE) == LIVE


def test_a_link_keeps_its_saved_address_when_nothing_better_is_proven(monkeypatch):
    # The measured failure is real, but no replacement has been proven. Saying "no address" instead
    # would turn a link that is wrong into a link that is nothing at all.
    run(monkeypatch, configured=DEAD, live=(), observed=None)
    assert public_address.effective(DEAD) == DEAD


def test_a_measurement_about_an_address_nobody_asks_about_changes_nothing(monkeypatch):
    # Someone saved a new address after the measurement was taken. The verdict describes a value that is
    # no longer in question, and applying it would ignore what the person just typed.
    run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE)
    assert public_address.effective("https://example.com") == "https://example.com"


def test_an_old_measurement_is_not_acted_on_forever(monkeypatch):
    run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE, now=0.0)
    assert public_address.effective(DEAD, now=public_address.VERDICT_SECONDS + 1) == DEAD


def test_the_reading_never_probes(monkeypatch):
    # `effective()` is called while building a link. A probe there would be an outbound request on the
    # way to a driver's confirmation, so the reading must not call one at all.
    seen = []
    run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE, seen=seen)
    seen.clear()
    public_address.effective(DEAD)
    assert seen == []


# --------------------------------------------------------------------------- the repair
def test_the_stored_address_is_corrected_when_a_replacement_is_proven(monkeypatch):
    writes = []
    verdict = run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE, write=recorder(writes))
    assert writes == [LIVE]
    assert verdict["repaired"] is True
    assert verdict["working"] == LIVE


def test_nothing_is_written_when_the_saved_address_answers(monkeypatch):
    writes = []
    run(monkeypatch, configured=LIVE, live=(LIVE,), observed=LIVE, write=recorder(writes))
    assert writes == []


def test_nothing_is_written_on_a_guess_when_no_replacement_answers(monkeypatch):
    # This is the shape of a container that cannot reach its own public address: the saved value fails
    # its check and so would every candidate, so the honest outcome is no write rather than a guess.
    writes = []
    verdict = run(monkeypatch, configured=DEAD, live=(), observed=LIVE, write=recorder(writes))
    assert writes == []
    assert verdict["working"] is None
    assert verdict["repaired"] is False


def test_an_address_is_never_replaced_by_itself(monkeypatch):
    writes = []
    run(monkeypatch, configured=DEAD, live=(DEAD,), observed=DEAD, write=recorder(writes))
    assert writes == []


def test_nothing_is_written_where_the_deployment_has_not_allowed_it(monkeypatch):
    # The watcher may describe a wrong address anywhere, but writing a setting is a decision that belongs
    # to the deployment. Unset in the image? Then the product says so and touches nothing.
    writes = []
    run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE, enabled=False, write=recorder(writes))
    assert writes == []
    assert public_address.effective(DEAD) == LIVE  # the reading still stops using the dead host


def test_a_repair_that_cannot_be_saved_is_reported_rather_than_retried_every_cycle(monkeypatch):
    attempts = []

    def failing(value):
        attempts.append(value)
        return False

    for moment in (0.0, 1.0, public_address.INTERVAL_SECONDS):
        run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE, write=failing, now=moment)
    assert attempts == [LIVE]


# --------------------------------------------------------------------------- what a page view teaches
def test_a_page_view_records_the_address_that_worked(monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL_REPAIR", "off")
    public_address.note_request("https", "tires4today.ca")
    assert public_address.observed_origin() == LIVE


def test_only_a_recent_page_view_is_evidence_of_a_working_address(monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL_REPAIR", "off")
    public_address.note_request("https", "tires4today.ca", now=0.0)
    assert public_address.observed_origin(now=public_address.OBSERVATION_SECONDS + 1) is None


def test_the_address_seen_most_recently_is_the_one_offered(monkeypatch):
    # Both domains serve this app, so either would do - but the one a person just used is the one whose
    # certificate and redirects are known to work for them today.
    monkeypatch.setenv("PUBLIC_APP_URL_REPAIR", "off")
    public_address.note_request("https", "tires4today.ca", now=1.0)
    public_address.note_request("https", "tires4today.com", now=2.0)
    assert public_address.observed_origin(now=3.0) == "https://tires4today.com"


# --------------------------------------------------------------------------- the wiring
def test_the_address_every_link_reads_is_the_repaired_one(monkeypatch):
    import email_settings
    import notifications

    monkeypatch.setattr(email_settings, "value",
                        lambda name, default="": DEAD if name == "public_app_url" else default)
    run(monkeypatch, configured=DEAD, live=(LIVE,), observed=LIVE)
    assert notifications.public_app_url() == LIVE


def test_a_dashboard_link_is_built_from_that_one_function(monkeypatch):
    # The claim the repair rests on: the shop page link, the reply link, the quote, the dashboard and the
    # digest all come from `public_app_url()`, so a value it refuses is a host none of them can use.
    import notifications

    monkeypatch.setattr(notifications, "public_app_url", lambda: LIVE)
    assert notifications.dashboard_link(7) == f"{LIVE}/admin/leads?lead=7"


def test_unapproved_observed_origin_cannot_replace_a_failed_url(monkeypatch):
    monkeypatch.setenv("PUBLIC_APP_URL_REPAIR", "on")
    monkeypatch.setenv("PUBLIC_APP_TRUSTED_ORIGINS", LIVE)
    bad = "https://unapproved.example"
    writes = []
    verdict = public_address.assess(probe_fn=prober(live=(bad,)), configured_fn=lambda: DEAD,
        observed_fn=lambda: bad, write_fn=recorder(writes))
    assert verdict["working"] is None
    assert writes == []
    assert public_address.effective(DEAD) == DEAD


def test_http_origin_is_never_a_candidate():
    assert public_address.public_origin("http", "tires4today.ca") is None
