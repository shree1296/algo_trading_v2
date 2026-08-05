"""Token-bucket rate limiter for broker API calls.

Supports per-method rate limits with burst allowance.
Metrics exposed for observability.
"""

from __future__ import annotations

import time
from collections import defaultdict
from threading import RLock
from typing import Any


class RateLimitExceeded(Exception):
    """Raised when a request exceeds the rate limit."""


class TokenBucket:
    """Token bucket for a single method.

    Args:
        rate_per_sec: Steady-state request rate (tokens added per second).
        burst: Maximum burst size (defaults to ``rate_per_sec``).
    """

    def __init__(self, rate_per_sec: float, burst: int | None = None) -> None:
        self.rate_per_sec = rate_per_sec
        self.burst = burst or int(rate_per_sec)
        self._tokens: float = float(self.burst)
        self._last_refill: float = time.monotonic()

    def consume(self) -> bool:
        """Attempt to consume one token.

        Returns ``True`` if allowed, ``False`` if rate limited.
        """
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(float(self.burst), self._tokens + elapsed * self.rate_per_sec)
        self._last_refill = now

        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False

    def available_tokens(self) -> float:
        """Return current available token count."""
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(float(self.burst), self._tokens + elapsed * self.rate_per_sec)
        self._last_refill = now
        return self._tokens


class RateLimiter:
    """Per-method token-bucket rate limiter.

    Default limits (configurable via env vars)::

        profile       — 10 req/s
        margins       — 10 req/s
        positions     — 5  req/s
        holdings      — 5  req/s
        place_order   — 3  req/s
        modify_order  — 5  req/s
        cancel_order  — 5  req/s
        orders        — 10 req/s
        order_history — 10 req/s
        trades        — 10 req/s
        default       — 5  req/s (fallback)
    """

    _DEFAULT_LIMITS: dict[str, tuple[float, int]] = {
        "profile": (10.0, 20),
        "margins": (10.0, 20),
        "positions": (5.0, 10),
        "holdings": (5.0, 10),
        "place_order": (3.0, 5),
        "modify_order": (5.0, 10),
        "cancel_order": (5.0, 10),
        "orders": (10.0, 20),
        "order_history": (10.0, 20),
        "trades": (10.0, 20),
    }

    def __init__(self) -> None:
        self._lock = RLock()
        self._buckets: dict[str, TokenBucket] = {}
        self._rejected_count: dict[str, int] = defaultdict(int)

    def _get_bucket(self, method: str) -> TokenBucket:
        if method not in self._buckets:
            rate, burst = self._DEFAULT_LIMITS.get(method, (5.0, 10))
            # Allow env var overrides: RATE_LIMIT_{METHOD}=rate,burst
            import os
            env_key = f"RATE_LIMIT_{method.upper()}"
            env_val = os.getenv(env_key)
            if env_val:
                parts = env_val.split(",")
                try:
                    rate = float(parts[0].strip())
                    burst = int(parts[1].strip()) if len(parts) > 1 else int(rate)
                except (ValueError, IndexError):
                    pass
            self._buckets[method] = TokenBucket(rate_per_sec=rate, burst=burst)
        return self._buckets[method]

    def check(self, method: str) -> None:
        """Check if a call to *method* is allowed.

        Raises ``RateLimitExceeded`` if the rate limit is breached.
        """
        with self._lock:
            bucket = self._get_bucket(method)
            if not bucket.consume():
                self._rejected_count[method] += 1
                raise RateLimitExceeded(
                    f"Rate limit exceeded for '{method}'. "
                    f"Available tokens: {bucket.available_tokens():.2f}"
                )

    def get_metrics(self) -> dict[str, Any]:
        """Return per-method metrics for observability."""
        with self._lock:
            metrics = {}
            for method, bucket in self._buckets.items():
                metrics[method] = {
                    "rate_per_sec": bucket.rate_per_sec,
                    "burst": bucket.burst,
                    "available_tokens": round(bucket.available_tokens(), 2),
                    "rejected": self._rejected_count.get(method, 0),
                }
            return metrics
