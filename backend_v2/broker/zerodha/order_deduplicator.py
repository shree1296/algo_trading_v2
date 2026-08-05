"""Prevent duplicate order submissions caused by retries or network glitches.

Uses an in-memory sliding window keyed by
``(symbol, action, quantity, window_bucket)``.

If an identical order is already in flight within the dedup window, the
duplicate is silently blocked.

The dedup window is configurable (default ``5`` seconds).  Entries expire
after the window elapses, so the same order can be re-submitted after the
window passes (e.g. re-entry after a failed attempt).
"""

from __future__ import annotations

import time
from threading import RLock
from typing import Any

_DEFAULT_WINDOW_SECONDS = 5


class OrderDeduplicator:
    """Best-effort order deduplication using a sliding time window.

    Thread-safe.  Does **not** persist across restarts.

    Usage::

        dedup = OrderDeduplicator(window_seconds=5)
        if not dedup.is_duplicate(order_payload):
            # Submit to broker
            pass
        else:
            logger.info("Duplicate order blocked")
    """

    def __init__(self, window_seconds: float = _DEFAULT_WINDOW_SECONDS) -> None:
        self._window = window_seconds
        self._seen: dict[str, float] = {}
        self._lock = RLock()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def is_duplicate(self, payload: dict[str, Any]) -> bool:
        """Check whether *payload* is a duplicate within the sliding window.

        Returns ``True`` if an identical order was seen in the last
        ``window_seconds``, otherwise ``False``.  Non-duplicate entries
        are recorded.

        The dedup key is built from:
          - ``symbol`` or ``tradingsymbol``
          - ``transaction_type`` or ``action``
          - ``quantity``
          - time bucket (floor to integer seconds / ``window_seconds``)
        """
        key = self._build_key(payload)
        now = time.time()

        with self._lock:
            self._evict_expired(now)

            if key in self._seen:
                return True

            self._seen[key] = now
            return False

    def clear(self) -> None:
        """Clear all tracked entries."""
        with self._lock:
            self._seen.clear()

    def count(self) -> int:
        """Return the number of entries currently tracked."""
        with self._lock:
            return len(self._seen)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _build_key(self, payload: dict[str, Any]) -> str:
        """Build a deterministic dedup key from order payload."""
        symbol = payload.get("symbol") or payload.get("tradingsymbol") or "UNKNOWN"
        action = payload.get("transaction_type") or payload.get("action") or "UNKNOWN"
        quantity = payload.get("quantity", 0)
        bucket = int(time.time() / self._window)
        return f"{symbol}|{action}|{quantity}|{bucket}"

    def _evict_expired(self, now: float) -> None:
        """Remove entries older than the sliding window."""
        cutoff = now - self._window
        expired = [k for k, ts in self._seen.items() if ts < cutoff]
        for k in expired:
            del self._seen[k]
