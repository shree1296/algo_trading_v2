"""Market calendar helper for backend_v2 dashboard/readiness surfaces."""

from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from backend_v2.core.nse_holidays import is_trading_holiday


class MarketCalendar:
    """Conservative NSE weekday/session calendar used for status display."""

    timezone = ZoneInfo("Asia/Kolkata")

    def is_market_open(self, now: datetime | None = None) -> bool:
        current = now.astimezone(self.timezone) if now else datetime.now(self.timezone)
        if current.weekday() >= 5:  # Sat/Sun
            return False
        if is_trading_holiday(current.date()):  # NSE holiday
            return False
        opened = current.replace(hour=9, minute=15, second=0, microsecond=0)
        closed = current.replace(hour=15, minute=30, second=0, microsecond=0)
        return opened <= current <= closed

