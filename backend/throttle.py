"""Rate limits for public writes and failed sign-ins.

Two jobs, deliberately separate counters: a bearer token in front of a back office is only as good as
the cost of guessing it, and a public form that can be scripted is a queue someone has to phone. A busy
form and a mistyped token never share a count, so neither can lock the other out.

Two deliberate limits, said here so a later reader does not assume more than it does:

- **In process memory.** This is a single-service deployment (see the `Dockerfile`: one uvicorn
  process), so one dict is the whole truth and there is nothing to keep in sync. If the app is ever run
  with several workers or instances, each would count its own share and the ceiling would multiply;
  the honest fix then is a shared store, not a bigger dict.
- **A speed bump, not a wall.** Public admission counts every attempt, so a script cannot fill the
  desk. Forwarded addresses are only believed where the deployment names its proxies; the rest of the
  time the best available identity is used and upstream traffic controls remain necessary.
"""
from __future__ import annotations

import ipaddress
import os
import threading
import time
from collections import OrderedDict

WINDOW_SECONDS = 300
LIMIT = 8


class Attempts:
    """A fixed-window counter: `limit` hits inside `window` seconds buys a wait."""

    def __init__(self, limit: int = LIMIT, window: float = WINDOW_SECONDS, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        # Insertion-ordered so the oldest key can be evicted: without a ceiling, a run of unique
        # callers (or forged forwards) grows this dict for the life of the process.
        self._hits: dict[str, list[float]] = OrderedDict()
        self.max_keys = 10000
        self._lock = threading.Lock()

    def _recent(self, key: str) -> list[float]:
        cutoff = self.clock() - self.window
        hits = [t for t in self._hits.get(key, []) if t >= cutoff]
        if hits:
            self._hits[key] = hits
        else:
            self._hits.pop(key, None)
        return hits

    def _record(self, key: str, hits: list[float]) -> None:
        self._hits.pop(key, None)
        self._hits[key] = hits
        while len(self._hits) > self.max_keys:
            self._hits.popitem(last=False)

    def wait_for(self, key: str) -> float:
        """Seconds this caller must wait, or 0 if they may try now. Counts nothing."""
        with self._lock:
            hits = self._recent(key)
            if len(hits) < self.limit:
                return 0.0
            return max(0.0, self.window - (self.clock() - hits[0]))

    def fail(self, key: str) -> None:
        """Record one failure. Failures only, so a working shift never trips this."""
        with self._lock:
            hits = self._recent(key)
            hits.append(self.clock())
            self._record(key, hits)

    def consume(self, key: str) -> float:
        """Atomically admit and count one public action, returning the wait when it is refused.

        The check and the count happen under one lock, so two requests arriving together cannot both
        see the last slot and both take it - which `wait_for` then `fail` allowed when they straddled
        the check, and which under-counted a refused attempt.
        """
        with self._lock:
            hits = self._recent(key)
            if len(hits) >= self.limit:
                return max(0.0, self.window - (self.clock() - hits[0]))
            hits.append(self.clock())
            self._record(key, hits)
            return 0.0

    def clear(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


# The one the API uses. Tests replace or reset it; nothing else holds state.
attempts = Attempts()

# Public writes are counted on every attempt, not only failures, because the cost here is a row that
# someone then has to phone. Twenty submissions from one connection in ten minutes is already far more
# than a person with two cars and a mother-in-law can produce; over that, the answer is a wait rather
# than a lead nobody can be reached at.
PUBLIC_LIMIT = 20
PUBLIC_WINDOW_SECONDS = 600
public_writes = Attempts(limit=PUBLIC_LIMIT, window=PUBLIC_WINDOW_SECONDS)

# Shop portal mutations and bay photo uploads get their own generous counters so normal weekly
# price updates never stall, while a runaway script or stolen link cannot flood DB photo storage.
SHOP_WRITE_LIMIT = 60
SHOP_UPLOAD_LIMIT = 30
SHOP_WINDOW_SECONDS = 600
shop_writes = Attempts(limit=SHOP_WRITE_LIMIT, window=SHOP_WINDOW_SECONDS)
shop_uploads = Attempts(limit=SHOP_UPLOAD_LIMIT, window=SHOP_WINDOW_SECONDS)


def _trusted_networks() -> list:
    networks = []
    for value in os.environ.get("TRUSTED_PROXY_CIDRS", "").split(","):
        value = value.strip()
        if not value:
            continue
        try:
            networks.append(ipaddress.ip_network(value, strict=False))
        except ValueError:
            # A typo must not silently widen trust to everything, so it is ignored rather than guessed.
            continue
    return networks


def caller_key(headers, client) -> str:
    """Who to count this against.

    Behind a proxy the socket address is the proxy, so a forwarded address is the only useful identity.
    How much of the forwarded chain to believe depends on what the deployment has declared:

    - With `TRUSTED_PROXY_CIDRS` set, only a peer inside those networks may speak for someone else, and
      the chain is walked from the trusted side inward, so a caller cannot prepend a fake address and
      buy a fresh count. Uvicorn's own proxy-header handling should be off in that mode, so `client` is
      the real socket peer.
    - With it unset, the historic behaviour is kept: the first forwarded entry is used when present.
      That keeps per-driver counting working on a host that terminates TLS for us, and keeps this a
      speed bump rather than a wall. A forged header buys a fresh count here; a real token is still
      needed to get in, and a public submission still has to be a real request.
    """
    peer = getattr(client, "host", None) or "unknown"
    networks = _trusted_networks()

    if not networks:
        forwarded = (headers.get("x-forwarded-for") or "").split(",")[0].strip()
        return forwarded or peer

    def trusted(value: str) -> bool:
        try:
            address = ipaddress.ip_address(value)
        except ValueError:
            return False
        return any(address in network for network in networks)

    if not trusted(peer):
        # The immediate peer is not one of our proxies, so its forwarding claim means nothing.
        return peer
    chain = [item.strip() for item in (headers.get("x-forwarded-for") or "").split(",") if item.strip()]
    chain.append(peer)
    if len(chain) > 32:
        # An absurd chain is a probe, not a person.
        return peer
    for hop in reversed(chain):
        try:
            ipaddress.ip_address(hop)
        except ValueError:
            return peer
        if not trusted(hop):
            return hop
    return chain[0]
