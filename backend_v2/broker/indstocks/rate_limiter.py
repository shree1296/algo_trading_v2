"""
INDstocks rate limiter foundation.

No broker request is performed here.
"""

from __future__ import annotations

import time
from collections import defaultdict


class RateLimitExceeded(Exception):
    pass


class RateLimiter:

    def __init__(
        self,
        min_interval_seconds: float = 0.05,
    ) -> None:

        self.min_interval_seconds = (
            min_interval_seconds
        )

        self._last_call = defaultdict(
            float
        )

    def check(
        self,
        method: str,
    ) -> None:

        now = time.monotonic()

        elapsed = (
            now
            - self._last_call[method]
        )

        if elapsed < self.min_interval_seconds:

            raise RateLimitExceeded(
                f"Rate limit guard for {method}"
            )

        self._last_call[method] = now

    def get_metrics(self) -> dict:

        return {
            "methods": len(
                self._last_call
            ),
        }
