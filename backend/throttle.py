"""Failed sign-in attempts, counted per caller and forgotten on the first good one.

A bearer token in front of a back office is only as good as the cost of guessing it. The tokens are
long and random, so guessing is not the real risk - but a person mistyping a pasted token is, and a
screen that answers instantly and identically forever makes a password-spray look free. This counts
failures per caller in a fixed window and asks them to wait once there have been too many.

Two deliberate limits:

- **Failures only.** A successful request clears the count, so a working shift never trips this and a
  scheduler that runs every Monday at 13:00 never trips it either. Eight mistakes in five minutes is a
  typo, a stale token, or someone trying; all three want the same answer.
- **In process memory.** This is a single-service deployment (see the `Dockerfile`), so one dict is the
  whole state and there is nothing to keep in sync. If the app is ever run with several workers, each
  would count its own share: the honest fix then is a shared store, not a bigger dict. Said here so a
  later reader does not assume more than it does.
"""
from __future__ import annotations

import threading
import time

WINDOW_SECONDS = 300
LIMIT = 8


class Attempts:
    """A fixed-window counter: `limit` failures inside `window` seconds buys a wait."""

    def __init__(self, limit: int = LIMIT, window: float = WINDOW_SECONDS, clock=time.monotonic):
        self.limit = limit
        self.window = window
        self.clock = clock
        self._hits: dict[str, list[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str) -> list[float]:
        cutoff = self.clock() - self.window
        hits = [t for t in self._hits.get(key, []) if t >= cutoff]
        if hits:
            self._hits[key] = hits
        else:
            self._hits.pop(key, None)
        return hits

    def wait_for(self, key: str) -> float:
        """Seconds this caller must wait, or 0 if they may try now."""
        with self._lock:
            hits = self._recent(key)
            if len(hits) < self.limit:
                return 0.0
            return max(0.0, self.window - (self.clock() - hits[0]))

    def fail(self, key: str) -> None:
        with self._lock:
            hits = self._recent(key)
            hits.append(self.clock())
            self._hits[key] = hits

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
# than a lead nobody can be reached at. A separate counter from `attempts` so a busy form can never
# lock the desk out, and the other way round.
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


def caller_key(headers, client) -> str:
    """Who to count this against.

    Behind Railway (and any proxy) the socket address is the proxy, so the forwarded address is the
    only useful one. The first entry is the original caller; the rest are proxies, and a caller can lie
    about the first - which is why this is a speed bump, not a wall: a forged header buys a fresh
    count, and a real token is still needed to get in.
    """
    forwarded = (headers.get("x-forwarded-for") or "").split(",")[0].strip()
    if forwarded:
        return forwarded
    return getattr(client, "host", None) or "unknown"
