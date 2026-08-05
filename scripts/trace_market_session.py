from __future__ import annotations

import sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend_v2.core.market_calendar import MarketCalendar
from backend_v2.core.nse_holidays import is_trading_holiday
from backend_v2.layer1_market.market_status_service import MarketStatusService

calendar = MarketCalendar()
service = MarketStatusService(market_calendar=calendar)

now = datetime.now(ZoneInfo('Asia/Kolkata'))
current = now
print('current_datetime', current.isoformat())
print('timezone', str(current.tzinfo))
print('weekday', current.weekday())
print('calendar_date', current.date().isoformat())
print('holiday_flag', is_trading_holiday(current.date()))
print('session_start', current.replace(hour=9, minute=15, second=0, microsecond=0).isoformat())
print('session_end', current.replace(hour=15, minute=30, second=0, microsecond=0).isoformat())
print('calendar_is_market_open', calendar.is_market_open(current))
print('market_status_service_status', service.get_market_status())
