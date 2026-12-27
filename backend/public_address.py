"""The address every link is built from, and what happens when it stops answering.

`notifications.public_app_url()` is stamped into every link the product sends: a shop's private page, a
driver's quote, the desk's dashboard, the Monday receipt, the alert that a shop applied to join. It is
one stored string, and a string does not go stale loudly. That is how the product came to mail
`https://t4.up.railway.app/shop/...` months after the app moved to `tires4today.ca`: the host answered
Railway's own 404, every link pointed at it, and the only way out was an owner pressing Save on a
settings screen with the right address typed into it.

`link_check` already asks that stored address a question and says the answer in a sentence. What was
missing is anybody acting on the answer. This module is that: it watches the address, and when the
saved one provably does not serve this app while another address provably does, it corrects the stored
value itself, in the same row the settings screen edits, so every link in the product follows without a
person having to notice, decide, and type.

Two things make that safe to do unattended:

* **Nothing is condemned on suspicion.** The saved address is only treated as broken when its own health
  route says so - the 404 a dead host returns, or a host that answers with something that is not this
  app. A slow or briefly unavailable host fails the same test as a wrong one, but see the next point.
* **A replacement must be proven, not guessed.** The address that takes its place is one the product has
  just served a real page on - the host in an inbound request, which by definition works for the person
  who used it - and it must pass the same health check before it is written. Both facts are measured on
  the same network path, so a host that cannot reach its own public address through a container's
  networking fails the replacement check too and nothing is written.

Until a replacement is proven, the worst outcome is the old behaviour: the stored value is used and a
link points where it always did. An unproven address is never invented, and a value that answers is
never touched - including one a person saved deliberately a minute ago.

Two channels, because the answer arrives at different times. `effective()` is the cheap, synchronous
answer used while building a link: it never probes and never raises, so a link is never delayed by a
question about where it should point. `assess()` is the expensive one, run on a background thread, and
it is the only thing that probes or writes.
"""
from __future__ import annotations

import logging
import os
import re
import threading
import time
from datetime import datetime, timezone
from typing import Optional

import link_check

logger = logging.getLogger("tires4today.public_address")

# Who the new value is attributed to in the settings row, so the change is not anonymous. The settings
# screen shows `updated_by`, and the honest answer is not a person's name.
REPAIR_ACTOR = "public address repair"

# How long a host we have actually served a page on stays a candidate. Long enough to cover an operator
# opening the admin a few minutes after the site was pointed at a new domain; short enough that a host
# abandoned this morning is not still being offered tonight.
OBSERVATION_SECONDS = 900.0

# How long a measurement stays usable for `effective()`. The watcher re-measures every couple of minutes,
# so this only matters when that thread has stalled or the process is young; past it, the stored value is
# trusted again rather than an old verdict being acted on forever.
VERDICT_SECONDS = 1800.0

# How often the watcher looks. Two probes every two minutes, both answered from `link_check`'s cache most
# of the time, is not load: it is the difference between a wrong address lasting minutes and lasting
# until someone complains.
INTERVAL_SECONDS = 120.0

# A page view is evidence, so a first visit after a domain change should not wait for the next interval.
# The floor keeps a busy desk from paying for one outbound request per page view.
KICK_SECONDS = 45.0

# One repair attempt per stored value per hour. If a write does not take - a database refusing it, a
# value the settings screen would reject - the watcher says so once rather than once every two minutes.
REPAIR_RETRY_SECONDS = 3600.0

# Hosts that are not the product's public name. A request on any of these is the network talking to
# itself, and a link built from one works for nobody outside the machine.
_REJECTED_SUFFIXES = (".local", ".localhost", ".internal", ".test", ".invalid", ".railway.internal")
_HOSTNAME = re.compile(r"^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$")

_lock = threading.RLock()
_seen: dict[str, float] = {}
_verdict: Optional[dict] = None
_verdict_at = 0.0
_repair_at: dict[str, float] = {}
_last_kick = 0.0
_started = False


# --------------------------------------------------------------------------- what a host must look like
def public_origin(scheme: Optional[str], host: Optional[str]) -> Optional[str]:
    """`https://example.com` from a request's scheme and Host header, or None if it is not a public name.

    A link is only worth building from a host that resolves on the open internet, so the shapes that
    cannot - loopback, a bare address, a single-label service name, a container's internal suffix - are
    refused here rather than discovered later by whoever clicks the link.
    """
    scheme = (scheme or "").strip().lower()
    if scheme not in ("http", "https"):
        return None
    name = (host or "").strip().lower()
    # A port may be present, an IPv6 literal may not: `[::1]:8080` splits to nothing useful and is not a
    # public name either way.
    name = name.split(":", 1)[0]
    if not name or len(name) > 200 or name.startswith("[") or name.endswith("]"):
        return None
    if name == "localhost" or "." not in name:
        return None
    if name.replace(".", "").isdigit():  # a bare IPv4 address, which no certificate will match
        return None
    if any(name.endswith(suffix) for suffix in _REJECTED_SUFFIXES):
        return None
    if not _HOSTNAME.match(name):
        return None
    return f"{scheme}://{name}"


def note_request(scheme: Optional[str], host: Optional[str], *, now: Optional[float] = None) -> Optional[str]:
    """Remember that this process served a page on this address.

    Called from middleware on every request, so it does no work worth measuring when the address is
    not public: the whole cost is a string test. Returns the origin it recorded, or None.
    """
    origin = public_origin(scheme, host)
    if origin is None:
        return None
    moment = time.monotonic() if now is None else now
    with _lock:
        _seen[origin] = moment
        stale = [key for key, at in _seen.items() if moment - at > OBSERVATION_SECONDS]
        for key in stale:
            _seen.pop(key, None)
    if repair_enabled():
        _kick()
    return origin


def observed_origin(*, now: Optional[float] = None,
                    max_age: float = OBSERVATION_SECONDS) -> Optional[str]:
    """The most recent public address this process has served a page on, if it is recent enough."""
    moment = time.monotonic() if now is None else now
    with _lock:
        recent = [(at, origin) for origin, at in _seen.items() if moment - at <= max_age]
    if not recent:
        return None
    return max(recent)[1]


# --------------------------------------------------------------------------- the cheap answer
def effective(stored: str, *, now: Optional[float] = None) -> str:
    """The address to build a link from, given what is stored.

    Returns the stored value and nothing else unless the watcher has measured, recently, that the stored
    value does not serve this app while a specific other address does. No probing happens here: this runs
    on the path that sends a driver's confirmation, and a question about where a link should point must
    never be slower or less reliable than the link itself.
    """
    value = str(stored or "").strip().rstrip("/")
    moment = time.monotonic() if now is None else now
    with _lock:
        verdict = _verdict
        measured_at = _verdict_at
    if not verdict or moment - measured_at > VERDICT_SECONDS:
        return value
    if str(verdict.get("configured") or "") != value:
        # The stored value changed since that measurement - someone saved it, or the repair did - so the
        # measurement describes an address that is no longer in question.
        return value
    if verdict.get("configured_ok"):
        return value
    return str(verdict.get("working") or "") or value


# --------------------------------------------------------------------------- the measurement
def repair_enabled() -> bool:
    """Whether this process may correct the stored address, not merely describe it.

    Off unless the deployment asks for it, because writing a setting is a decision and a decision should
    be visible where the deployment is configured. The image sets it; the test suite does not.
    """
    return os.environ.get("PUBLIC_APP_URL_REPAIR", "").strip().lower() in ("1", "on", "true", "yes")


def assess(*, probe_fn=None, configured_fn=None, observed_fn=None, write_fn=None,
           now: Optional[float] = None) -> dict:
    """Measure the stored address, and correct it when a proven replacement exists.

    Returns what was found, so a caller - a test, a log line, a future diagnostics screen - can say why.
    Never raises for the same reason `link_check` never does: a wrong address is the case this exists to
    describe, and an exception would turn it into an outage of the thing that fixes it.
    """
    global _verdict, _verdict_at

    probe = probe_fn or link_check.check
    moment = time.monotonic() if now is None else now
    configured = (configured_fn or _configured)()
    verdict: dict = {
        "configured": configured,
        "configured_ok": False,
        "working": None,
        "reason": "",
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "repaired": False,
    }

    if not configured:
        # No address at all. Links are relative today and nothing is being written in this case: an empty
        # field is a deliberate state the screen explains, not a broken address to replace.
        verdict["reason"] = "No public app address is saved."
    else:
        answer = probe(configured)
        if answer.get("reachable"):
            verdict["configured_ok"] = True
            verdict["reason"] = "ok"
        else:
            verdict["reason"] = str(answer.get("detail") or "The address did not answer.")

    if not verdict["configured_ok"]:
        candidate = (observed_fn or observed_origin)()
        if candidate and candidate != configured:
            answer = probe(candidate)
            if answer.get("reachable"):
                verdict["working"] = candidate
                if _may_repair(configured, moment):
                    verdict["repaired"] = bool((write_fn or _write)(candidate))

    with _lock:
        _verdict, _verdict_at = verdict, moment
    return verdict


def start() -> None:
    """Begin watching, once per process, and only where repair is allowed.

    A daemon thread rather than a request path: an outbound request on the way to a driver's confirmation
    is a latency nobody asked for. It stops with the process.
    """
    global _started
    if not repair_enabled():
        return
    with _lock:
        if _started:
            return
        _started = True
    threading.Thread(target=_watch, name="public-address", daemon=True).start()


def reset() -> None:
    """Forget everything measured. For tests, and for a save that should not be judged by an old answer."""
    global _verdict, _verdict_at, _last_kick, _started
    with _lock:
        _seen.clear()
        _repair_at.clear()
        _verdict = None
        _verdict_at = 0.0
        _last_kick = 0.0
        _started = False


# --------------------------------------------------------------------------- internals
def _configured() -> str:
    import email_settings

    return str(email_settings.value("public_app_url") or "").strip().rstrip("/")


def _may_repair(configured: str, moment: float) -> bool:
    """One attempt per value per hour: a write that cannot take should not be retried every cycle."""
    if not repair_enabled():
        return False
    with _lock:
        last = _repair_at.get(configured)
        if last is not None and moment - last < REPAIR_RETRY_SECONDS:
            return False
        _repair_at[configured] = moment
    return True


def _write(value: str) -> bool:
    """Save the proven address through the same path the settings screen uses, so it is a normal edit.

    The row is the product's own, reached through the product's own session factory; the attribution
    says a repair made it, and `link_check`'s cache is dropped so the next answer describes the address
    that is now saved rather than the one it replaced.
    """
    try:
        import email_settings
        from db import SessionLocal

        with SessionLocal() as session:
            email_settings.update(session, {"public_app_url": value}, actor=REPAIR_ACTOR)
            session.commit()
    except Exception:  # noqa: BLE001 - a repair that cannot be saved must not stop the app describing itself
        logger.exception("Could not save %s as the public app address", value)
        return False
    link_check.forget()
    logger.warning("The saved public app address did not answer; it is now %s", value)
    return True


def _kick() -> None:
    """Measure now, because a page was just served somewhere, but not more often than KICK_SECONDS."""
    global _last_kick
    moment = time.monotonic()
    with _lock:
        if moment - _last_kick < KICK_SECONDS:
            return
        if _verdict is not None and _verdict.get("configured_ok"):
            return
        _last_kick = moment
    threading.Thread(target=_watch_once, name="public-address-kick", daemon=True).start()


def _watch_once() -> None:
    try:
        assess()
    except Exception:  # noqa: BLE001 - the watcher's only job is to keep trying
        logger.exception("Could not measure the public app address")


def _watch() -> None:
    while True:
        _watch_once()
        time.sleep(INTERVAL_SECONDS)
