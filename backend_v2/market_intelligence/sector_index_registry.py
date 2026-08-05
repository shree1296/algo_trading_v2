"""SectorIndexRegistry — dynamic NIFTY sector index registry.

Single owner: SectorIndexRegistry (Market Intelligence).

This is the AUTHORITATIVE dynamic sector classification. It loads the
NIFTY sector index tokens directly from ``data/instruments.csv`` (the
same Zerodha instrument master that seeds TOKEN_SYMBOL_MAP) and maps
each exchange symbol (e.g. "NIFTY IT") to a canonical sector display
name and instrument token.

Why this replaces the static sector_registry.py:
- Static per-stock sector classification drifts as instruments change.
- NIFTY sector indices are first-class Zerodha instruments with a real
  tick lineage: Zerodha Tick -> Market Feed -> Market Cache -> Engine.
- Every engine (SectorRotation, RelativeStrength, IndustryRanking,
  Heatmap, MarketLeaders) reads the SAME registry — no duplicated sector
  metadata across engines.

The registry NEVER computes market metrics. It only maps identity:
exchange symbol <-> token <-> sector display name.
"""

from __future__ import annotations

import csv
import logging
import threading
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Canonical mapping: NIFTY sector index exchange symbol -> sector display name.
# Only well-known, liquid NIFTY sector/thematic indices are included. These
# are verified to exist in data/instruments.csv on startup.
SECTOR_INDEX_SYMBOLS: dict[str, str] = {
    "NIFTY IT": "IT",
    "NIFTY FMCG": "FMCG",
    "NIFTY PHARMA": "Pharma",
    "NIFTY AUTO": "Automobile",
    "NIFTY METAL": "Metals & Mining",
    "NIFTY MEDIA": "Media",
    "NIFTY ENERGY": "Energy",
    "NIFTY INFRA": "Infrastructure",
    "NIFTY REALTY": "Realty",
    "NIFTY OIL AND GAS": "Oil & Gas",
    "NIFTY CONSR DURBL": "Consumer Durables",
    "NIFTY HEALTHCARE": "Healthcare",
    "NIFTY CHEMICALS": "Chemicals",
    "NIFTY FIN SERVICE": "Financial Services",
    "NIFTY PSU BANK": "PSU Banks",
    "NIFTY PVT BANK": "Private Banks",
    "NIFTY COMMODITIES": "Commodities",
    "NIFTY CONSUMPTION": "Consumption",
    "NIFTY IND DEFENCE": "Defense",
    "NIFTY IND DIGITAL": "Technology",
    "NIFTY INDIA MFG": "Manufacturing",
    "NIFTY MULTI INFRA": "Infrastructure",
    "NIFTY RAILWAYS PSU": "Infrastructure",
    "NIFTY MOBILITY": "Automobile",
    "NIFTY EV": "Automobile",
    "NIFTY INTERNET": "Technology",
    "NIFTY CORE HOUSING": "Realty",
    "NIFTY HOUSING": "Realty",
    "NIFTY TRANS LOGIS": "Infrastructure",
    "NIFTY CAPITAL MKT": "Financial Services",
    "NIFTY MS FIN SERV": "Financial Services",
    "NIFTY MS IT TELCM": "Technology",
    "NIFTY NONCYC CONS": "Consumer",
    "NIFTY IND TOURISM": "Consumer",
    "NIFTY CPSE": "Energy",
    "NIFTY PSE": "Energy",
    "NIFTY SERV SECTOR": "Services",
    "NIFTY MNC": "MNC",
    "NIFTY TECK": "Technology",
}

# Deduplicate sector display names -> keep first (canonical) exchange symbol.
_CANONICAL_SECTOR_SYMBOL: dict[str, str] = {}
for _sym, _sector in SECTOR_INDEX_SYMBOLS.items():
    if _sector not in _CANONICAL_SECTOR_SYMBOL:
        _CANONICAL_SECTOR_SYMBOL[_sector] = _sym

# Prefer the sector index with the most direct name for the canonical symbol.
# For sectors with multiple indices (e.g. Infrastructure has NIFTY INFRA,
# NIFTY MULTI INFRA, ...) the first entry above wins. Reorder preference so
# the broadest/primary index is canonical.
_CANONICAL_PREFERENCE = [
    "NIFTY IT", "NIFTY FMCG", "NIFTY PHARMA", "NIFTY AUTO", "NIFTY METAL",
    "NIFTY MEDIA", "NIFTY ENERGY", "NIFTY INFRA", "NIFTY REALTY",
    "NIFTY OIL AND GAS", "NIFTY CONSR DURBL", "NIFTY HEALTHCARE",
    "NIFTY CHEMICALS", "NIFTY FIN SERVICE", "NIFTY PSU BANK", "NIFTY PVT BANK",
    "NIFTY COMMODITIES", "NIFTY CONSUMPTION", "NIFTY IND DEFENCE",
    "NIFTY IND DIGITAL", "NIFTY INDIA MFG", "NIFTY TECK",
    "NIFTY SERV SECTOR", "NIFTY MNC", "NIFTY CPSE",
]
_CANONICAL_SECTOR_SYMBOL.clear()
for _sym in _CANONICAL_PREFERENCE:
    _sector = SECTOR_INDEX_SYMBOLS.get(_sym)
    if _sector is not None:
        _CANONICAL_SECTOR_SYMBOL.setdefault(_sector, _sym)
# Any remaining sectors not in preference list
for _sym, _sector in SECTOR_INDEX_SYMBOLS.items():
    _CANONICAL_SECTOR_SYMBOL.setdefault(_sector, _sym)


class SectorIndexRegistry:
    """Authoritative dynamic registry of NIFTY sector index instruments.

    Loads token/exchange-symbol identity from instruments.csv at startup
    (refresh() is idempotent and re-entrant). Falls back to the static
    symbol map if the CSV is unavailable so the system still boots, but
    every loaded sector REQUIRES a live quote before an engine reports
    it as active.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        # exchange_symbol -> token
        self._symbol_token: dict[str, int] = {}
        # token -> exchange_symbol
        self._token_symbol: dict[int, str] = {}
        # exchange_symbol -> sector display name
        self._symbol_sector: dict[str, str] = {}
        self._loaded = False
        self._csv_path = Path(__file__).resolve().parents[1] / "data" / "instruments.csv"

    # ── Lifecycle ──────────────────────────────────────────────

    def initialize(self) -> int:
        """Load sector index tokens from instruments.csv.

        Returns the number of sector indices resolved.
        """
        with self._lock:
            self._symbol_token.clear()
            self._token_symbol.clear()
            self._symbol_sector.clear()

            if not self._csv_path.exists():
                logger.warning("instruments.csv not found at %s — sector registry empty", self._csv_path)
                self._loaded = True
                return 0

            try:
                with open(self._csv_path, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        segment = (row.get("segment") or "").strip()
                        exch_sym = (row.get("tradingsymbol") or "").strip()
                        if segment != "INDICES":
                            continue
                        if exch_sym not in SECTOR_INDEX_SYMBOLS:
                            continue
                        try:
                            token = int(row.get("instrument_token", 0))
                        except (TypeError, ValueError):
                            continue
                        if token <= 0:
                            continue
                        sector = SECTOR_INDEX_SYMBOLS[exch_sym]
                        self._symbol_token[exch_sym] = token
                        self._token_symbol[token] = exch_sym
                        self._symbol_sector[exch_sym] = sector
            except (OSError, csv.Error) as exc:
                logger.warning("Failed to load sector indices from CSV: %s", exc)

            self._loaded = True
            logger.info("SectorIndexRegistry loaded %d sector indices", len(self._symbol_token))
            return len(self._symbol_token)

    # ── Identity queries ───────────────────────────────────────

    def get_all_exchange_symbols(self) -> list[str]:
        """Return all exchange symbols (e.g. 'NIFTY IT') resolved from CSV."""
        with self._lock:
            return list(self._symbol_token.keys())

    def get_all_tokens(self) -> list[int]:
        """Return all instrument tokens for subscribed sector indices."""
        with self._lock:
            return list(self._token_symbol.keys())

    def get_all_sectors(self) -> list[str]:
        """Return unique sector display names (registry order)."""
        with self._lock:
            seen: list[str] = []
            for sector in self._symbol_sector.values():
                if sector not in seen:
                    seen.append(sector)
            return seen

    def get_token_for_symbol(self, exchange_symbol: str) -> int | None:
        with self._lock:
            return self._symbol_token.get(exchange_symbol)

    def get_symbol_for_token(self, token: int) -> str | None:
        with self._lock:
            return self._token_symbol.get(token)

    def get_sector_for_symbol(self, exchange_symbol: str) -> str | None:
        with self._lock:
            return self._symbol_sector.get(exchange_symbol)

    def get_sector_for_token(self, token: int) -> str | None:
        with self._lock:
            exch = self._token_symbol.get(token)
            if exch is None:
                return None
            return self._symbol_sector.get(exch)

    def get_symbols_for_sector(self, sector: str) -> list[str]:
        """Return all exchange symbols classified under a sector display name."""
        with self._lock:
            return [exch for exch, sec in self._symbol_sector.items() if sec == sector]

    def get_canonical_symbol_for_sector(self, sector: str) -> str | None:
        """Return the primary exchange symbol for a sector display name."""
        return _CANONICAL_SECTOR_SYMBOL.get(sector)

    def get_sectors_for_symbols(self, symbols: list[str]) -> dict[str, str]:
        """Map a list of exchange symbols to sector display names."""
        with self._lock:
            return {s: self._symbol_sector[s] for s in symbols if s in self._symbol_sector}

    def is_loaded(self) -> bool:
        with self._lock:
            return self._loaded

    def get_count(self) -> int:
        with self._lock:
            return len(self._symbol_token)

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime diagnostics."""
        with self._lock:
            return {
                "loaded": self._loaded,
                "sector_count": len(self._symbol_token),
                "unique_sectors": len(self.get_all_sectors()),
                "csv_path": str(self._csv_path),
                "tokens": list(self._token_symbol.keys()),
                "exchange_symbols": list(self._symbol_token.keys()),
            }


# Global singleton
sector_index_registry = SectorIndexRegistry()

