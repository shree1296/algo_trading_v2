"""Formatting utilities for dashboard endpoints.

Separated from the router to keep formatting logic testable
and reusable across dashboard-related routes.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

# IST offset: UTC + 5 hours 30 minutes
IST = timezone(timedelta(hours=5, minutes=30))


def fmt_clock(ts: datetime) -> str:
    """Format a datetime as HH:MM:SS string in IST.

    Converts the input datetime (assumed UTC with timezone info)
    to Indian Standard Time (UTC+5:30) before formatting.
    If the datetime is naive, it's treated as UTC.
    """
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    ts_ist = ts.astimezone(IST)
    return ts_ist.strftime("%H:%M:%S")


def safe_float(x: Any) -> Optional[float]:
    """Safely convert a value to float, returning None on failure.

    Only catches conversion errors (TypeError, ValueError) to avoid
    masking unrelated programming errors.
    """
    if x is None:
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None