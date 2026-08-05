"""
NSE/BSE trading holiday calendar.
Source: NSE circulars (published annually, no live API exists for this).
Update this list once a year — set a reminder for late December.
Reference: https://www.nseindia.com/resources/exchange-communication-holidays
"""
from datetime import date

NSE_HOLIDAYS_2026: set[date] = {
    date(2026, 1, 26),   # Republic Day
    date(2026, 3, 3),    # Holi
    date(2026, 3, 31),   # Id-Ul-Fitr
    date(2026, 4, 3),    # Good Friday
    date(2026, 4, 14),   # Dr. Ambedkar Jayanti
    date(2026, 8, 15),   # Independence Day
    date(2026, 10, 2),   # Gandhi Jayanti
    date(2026, 10, 20),  # Diwali (Laxmi Puja) — muhurat trading day, confirm exact date closer to time
    date(2026, 11, 4),   # Guru Nanak Jayanti
    date(2026, 12, 25),  # Christmas
    # NOTE: verify this list against the official NSE circular each year —
    # dates shift yearly for lunar-calendar holidays (Holi, Eid, Diwali).
}


def is_trading_holiday(d: date) -> bool:
    return d in NSE_HOLIDAYS_2026

