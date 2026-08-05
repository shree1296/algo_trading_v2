"""NSE market hours and holiday calendar.

Single source of truth for market-open checks.
Reuses NSE holiday schedule; no duplicate logic.
"""

from __future__ import annotations

from datetime import datetime, time, date, timedelta, timezone
from typing import Final

# NSE timings in IST (UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))

MARKET_OPEN: Final = time(9, 15)
MARKET_CLOSE: Final = time(15, 30)

# NSE holidays for 2025 (static; update annually)
NSE_HOLIDAYS_2025: Final[frozenset[str]] = frozenset({
    "2025-01-26",  # Republic Day
    "2025-02-26",  # Maha Shivaratri
    "2025-03-14",  # Holi
    "2025-03-31",  # Id-ul-Fitr
    "2025-04-10",  # Ram Navami
    "2025-04-18",  # Good Friday
    "2025-05-01",  # Maharashtra Day
    "2025-08-15",  # Independence Day
    "2025-08-27",  # Ganesh Chaturthi
    "2025-10-02",  # Mahatma Gandhi Jayanti
    "2025-10-21",  # Diwali / Laxmi Puja
    "2025-10-22",  # Diwali Balipratipada
    "2025-11-05",  # Guru Nanak Jayanti
    "2025-12-25",  # Christmas
})


def is_market_open(dt: datetime | None = None) -> bool:
    """Return True if NSE equity derivatives market is open at *dt*.

    Checks (in order):
      1. Weekend (Saturday / Sunday)
      2. NSE holiday list
      3. Time between 09:15 and 15:30 IST

    Args:
        dt: Datetime to check (default: current UTC time).

    Returns:
        True if a trade can be placed.
    """
    if dt is None:
        dt = datetime.now(IST)
    elif dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)

    # Weekend
    if dt.weekday() >= 5:  # Saturday=5, Sunday=6
        return False

    # Holiday
    date_str = dt.strftime("%Y-%m-%d")
    if date_str in NSE_HOLIDAYS_2025:
        return False

    # Trading hours
    t = dt.time()
    return MARKET_OPEN <= t <= MARKET_CLOSE


def next_market_open(ref: datetime | None = None) -> datetime:
    """Return the next datetime when the market will be open.

    Args:
        ref: Reference time (default: now).

    Returns:
        A ``datetime`` representing the next market open in IST.
    """
    if ref is None:
        ref = datetime.now(IST)
    elif ref.tzinfo is None:
        ref = ref.replace(tzinfo=IST)

    candidate = ref.replace(hour=9, minute=15, second=0, microsecond=0)

    for _ in range(14):  # at most 2 weeks ahead
        if is_market_open(candidate):
            return candidate
        candidate += timedelta(days=1)

    return candidate

