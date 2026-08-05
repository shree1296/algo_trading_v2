"""Lightweight latency utilities for dashboard timing.

No lifecycle, no singleton, no service — just pure functions.

Used by DashboardHeaderService to compute request timing
without inlining time.perf_counter() arithmetic.

When latency becomes an actively collected subsystem
(EventBus latency, broker latency, execution latency,
WebSocket latency), replace this module with a real
LatencyService that owns those measurements.
"""

import time
from datetime import datetime, timezone
from typing import Optional


def elapsed_ms(start_time: float) -> int:
    """Return milliseconds elapsed since *start_time* (from time.perf_counter())."""
    return int((time.perf_counter() - start_time) * 1000)


def compute_feed_age_ms(quote_timestamp: Optional[str], now: Optional[datetime] = None) -> Optional[int]:
    """Return milliseconds since the last quote timestamp, or None if unavailable."""
    if not quote_timestamp:
        return None
    try:
        ts = datetime.fromisoformat(quote_timestamp)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        reference = now or datetime.now(timezone.utc)
        return int((reference - ts).total_seconds() * 1000)
    except Exception:
        return None
