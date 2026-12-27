"""Whether the address every link is built from actually answers.

One stored value - the public app address - is stamped into every link the product sends: a shop's
private page, a driver's quote, the desk's dashboard, the Monday receipt, the alert that a shop asked to
join. Nothing checked it. That is how a site can move to a new domain and keep mailing the old one: the
setting is a string, and a string does not go stale loudly.

So this module asks the question directly. It fetches the address's own health route, which is the one
page that proves a host is not merely answering but serving this product, and it says in a sentence
whether that came back as expected. The answer is kept for a few minutes, so opening the settings screen
twice is not two outbound requests, and `force` exists for the button that means now.

It never raises. A wrong address is exactly the case it exists to describe, and it must not turn into an
error on the screen that would fix it.

Read-only, and nothing here is a launch check: it says whether one string points at this app, not
whether the app is fit to launch.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Optional

# The page that proves the address serves this app rather than something else that happens to answer.
HEALTH_PATH = "/api/health"

# Shorter than a person's patience, long enough for a cold host behind a proxy.
TIMEOUT_SECONDS = 4.0

# Long enough that the settings screen is not a load test on our own host, short enough that a domain
# change and the person looking at it are in the same conversation.
CACHE_SECONDS = 600

_cache: dict[str, tuple[float, dict]] = {}


def _get(url: str, timeout: float) -> tuple[Optional[int], bytes]:
    """One GET, and the body if there is one. An HTTP error is a status code, not an exception: a 404
    from a host that does not know us is the answer we are looking for, not a failure of the check."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Tires4Today-link-check", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.getcode(), response.read(2048)
    except urllib.error.HTTPError as error:
        return error.code, b""
    except (urllib.error.URLError, OSError, ValueError):
        return None, b""


def _serves_this_app(body: bytes) -> bool:
    """A 200 is not enough - a parked page or another app answers too. Our health route names itself."""
    try:
        payload = json.loads(body.decode("utf-8", "replace"))
    except (ValueError, AttributeError):
        return False
    return isinstance(payload, dict) and payload.get("status") == "ok"


def _answer(url: str, configured: bool, reachable: bool, detail: str, status: Optional[int],
            moment: datetime) -> dict:
    return {
        "url": url,
        "configured": configured,
        "reachable": reachable,
        "status": status,
        "detail": detail,
        "checked_at": moment.isoformat(),
    }


def probe(base_url: str, *, timeout: float = TIMEOUT_SECONDS, opener=None,
          now: Optional[datetime] = None) -> dict:
    """Fetch the address and describe what came back, in one sentence an operator can act on."""
    moment = now or datetime.now(timezone.utc)
    url = str(base_url or "").strip().rstrip("/")
    fetch = opener or _get

    if not url:
        return _answer("", False, False,
                       "No public app address is set, so links in email have no host to point at.", None,
                       moment)
    if not url.lower().startswith(("http://", "https://")):
        return _answer(url, True, False,
                       "The address must start with https:// for the links to open anywhere.", None,
                       moment)

    status, body = fetch(f"{url}{HEALTH_PATH}", timeout)
    if status is None:
        return _answer(url, True, False,
                       "Did not answer at all. If this is a new domain, its DNS may not be set up yet.",
                       None, moment)
    if status == 200 and _serves_this_app(body):
        return _answer(url, True, True,
                       "Answered normally - this address serves the app.", 200, moment)
    if status == 200:
        return _answer(url, True, False,
                       "Answered, but not with this app. Something else is on that address.", 200,
                       moment)
    if status == 404:
        return _answer(url, True, False,
                       "Nothing is there: the host answered 404, which is what an address looks like "
                       "once the service behind it is gone.", 404, moment)
    return _answer(url, True, False, f"Answered {status}, which is not this app answering normally.",
                   status, moment)


def check(base_url: str, *, force: bool = False, probe_fn=None, clock=time.monotonic) -> dict:
    """The probe, cached for a few minutes. `force` is the button that means now."""
    run = probe_fn or probe
    key = str(base_url or "").strip().rstrip("/")
    moment = clock()
    if not force:
        held = _cache.get(key)
        if held and moment - held[0] < CACHE_SECONDS:
            return held[1]
    result = run(base_url)
    _cache[key] = (moment, result)
    return result


def forget() -> None:
    """Drop what is remembered. For tests, and for a save that should not be described by an old answer."""
    _cache.clear()
