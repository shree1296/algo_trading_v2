"""Sector registry — maps NSE symbols to sector classifications.

This is a STATIC classification used by SectorRotationEngine.
In production, this should be replaced with a dynamic data feed.

Sectors are based on NSE industry classification for common trading symbols.
"""

from __future__ import annotations

from typing import Any

# Sector classification: symbol -> sector_name
# Covers major NSE stocks tracked by the market feed
SECTOR_MAP: dict[str, str] = {
    # NIFTY 50 + major stocks mapped to sectors
    "RELIANCE": "Oil & Gas",
    "TCS": "IT",
    "HDFCBANK": "Financial Services",
    "INFY": "IT",
    "ICICIBANK": "Financial Services",
    "HINDUNILVR": "FMCG",
    "ITC": "FMCG",
    "SBIN": "Financial Services",
    "BHARTIARTL": "Telecom",
    "KOTAKBANK": "Financial Services",
    "BAJFINANCE": "Financial Services",
    "LT": "Construction",
    "WIPRO": "IT",
    "AXISBANK": "Financial Services",
    "TITAN": "Consumer Durables",
    "ASIANPAINT": "Consumer Durables",
    "MARUTI": "Automobile",
    "SUNPHARMA": "Pharma",
    "HCLTECH": "IT",
    "ULTRACEMCO": "Construction",
    "NTPC": "Power",
    "M&M": "Automobile",
    "POWERGRID": "Power",
    "TATAMOTORS": "Automobile",
    "TATASTEEL": "Metals & Mining",
    "JSWSTEEL": "Metals & Mining",
    "TECHM": "IT",
    "INDUSINDBK": "Financial Services",
    "BAJAJFINSV": "Financial Services",
    "NESTLEIND": "FMCG",
    "HDFC": "Financial Services",
    "HDFCLIFE": "Financial Services",
    "SBILIFE": "Financial Services",
    "BRITANNIA": "FMCG",
    "DRREDDY": "Pharma",
    "CIPLA": "Pharma",
    "DIVISLAB": "Pharma",
    "APOLLOHOSP": "Healthcare",
    "RELIANCE": "Oil & Gas",
    "ONGC": "Oil & Gas",
    "COALINDIA": "Metals & Mining",
    "HINDALCO": "Metals & Mining",
    "GRASIM": "Textiles",
    "ADANIPORTS": "Infrastructure",
    "EICHERMOT": "Automobile",
    "HEROMOTOCO": "Automobile",
    "BAJAJ-AUTO": "Automobile",
    "BPCL": "Oil & Gas",
    "IOC": "Oil & Gas",
    "HAL": "Defense",
    "BEL": "Defense",
    "VEDL": "Metals & Mining",
    "SHREECEM": "Construction",
    "HINDZINC": "Metals & Mining",
    "PIDILITIND": "Chemicals",
    "SRTRANSFIN": "Financial Services",
    "MARICO": "FMCG",
    "COLPAL": "Consumer Durables",
    "DABUR": "FMCG",
    "HAVELLS": "Consumer Durables",
    "TORNTPHARM": "Pharma",
    "MUTHOOTFIN": "Financial Services",
    "BANDHANBNK": "Financial Services",
    "ICICIPRULI": "Financial Services",
    "ICICIGI": "Financial Services",
    "DMART": "Retail",
    "TATACONSUM": "FMCG",
    "BERGEPAINT": "Consumer Durables",
    "BIOCON": "Pharma",
    "CADILAHC": "Pharma",
    "AUBANK": "Financial Services",
    "IDEA": "Telecom",
    "IDFCFIRSTB": "Financial Services",
    "INDIAMART": "IT",
    "LUPIN": "Pharma",
    "MCDOWELL-N": "FMCG",
    "NAUKRI": "IT",
    "PAGEIND": "Consumer Durables",
    "PEL": "Financial Services",
    "PETRONET": "Oil & Gas",
    "PIIND": "Pharma",
    "SBICARD": "Financial Services",
    "TRENT": "Retail",
    "TVSMOTOR": "Automobile",
    "UPL": "Chemicals",
    "VOLTAS": "Consumer Durables",
    "ZEEL": "Media",
    "BANKNIFTY": "Financial Services",
    "NIFTY": "Index",
    "SENSEX": "Index",
    "FINNIFTY": "Index",
    "MIDCPNIFTY": "Index",
    "BANKEX": "Index",
}

# Sector display names for sorting and presentation
SECTOR_DISPLAY_NAMES: list[str] = [
    "Financial Services",
    "IT",
    "FMCG",
    "Automobile",
    "Pharma",
    "Oil & Gas",
    "Consumer Durables",
    "Metals & Mining",
    "Construction",
    "Power",
    "Telecom",
    "Healthcare",
    "Chemicals",
    "Retail",
    "Media",
    "Textiles",
    "Infrastructure",
    "Defense",
]

# Sector -> list of symbols (reverse map)
def get_sector_symbols() -> dict[str, list[str]]:
    """Return reverse map: sector_name -> [symbol1, symbol2, ...]."""
    result: dict[str, list[str]] = {}
    for symbol, sector in SECTOR_MAP.items():
        if sector not in result:
            result[sector] = []
        result[sector].append(symbol)
    return result


def get_sector_for_symbol(symbol: str) -> str | None:
    """Get the sector for a given symbol."""
    return SECTOR_MAP.get(symbol)


def get_all_sectors() -> list[str]:
    """Get all unique sector names."""
    return sorted(set(SECTOR_MAP.values()))


def get_symbols_for_sector(sector: str) -> list[str]:
    """Get all symbols for a given sector."""
    return [sym for sym, sec in SECTOR_MAP.items() if sec == sector]
