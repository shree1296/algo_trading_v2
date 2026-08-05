"""Native backend_v2 Instrument Service.

This module is the SINGLE owner of the instrument catalog for backend_v2.

It reads the instrument master from ``backend_v2/data/instruments.csv``
(the canonical, backend_v2-owned catalog) and provides:

- Instrument loading (CSV parsing, loaded once and cached)
- Token lookup / symbol lookup
- Strike step, lot size, expiry type, exchange
- Instrument metadata, subscription window, option chain metadata
- ATM helpers
- Token normalization
- Instrument cache (singleton, O(1) lookups)
- Refresh support (download from the native broker KiteClient)

It is fully self-contained and has NO dependency on the legacy
``backend`` package. Downstream consumers (UnderlyingRegistry,
OptionChainService, ExpiryManager, etc.) import ``InstrumentService``
from this module.
"""

from __future__ import annotations

import logging
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Iterator, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class InstrumentService:
    """Self-contained instrument catalog service for backend_v2.

    Owns ``backend_v2/data/instruments.csv``. The CSV is parsed once and
    cached in memory (singleton). All lookups are O(1) against pre-built
    maps (no per-call DataFrame scans).
    """

    # ── Canonical data location (backend_v2-owned) ──────────────────
    _DATA_DIR = Path(__file__).resolve().parent
    INSTRUMENT_FILE = _DATA_DIR / "instruments.csv"

    # ── Singleton cache ─────────────────────────────────────────────
    _cached_df: Optional[pd.DataFrame] = None
    _token_map: dict[int, dict[str, Any]] = {}
    _symbol_map: dict[str, dict[str, Any]] = {}
    _token_symbol_map: dict[int, str] = {}
    _loaded: bool = False
    _COMPUTED_COLUMNS = ("instrument_type", "day", "exchange", "segment", "name", "expiry", "strike", "lot_size", "tick_size", "instrument_token", "tradingsymbol")

    # ------------------------------------------------------------------
    # Loading / refresh
    # ------------------------------------------------------------------

    @classmethod
    def _resolve_file(cls) -> Path:
        """Return the canonical instrument CSV path (backend_v2-owned)."""
        return cls.INSTRUMENT_FILE

    @classmethod
    def clear_cache(cls) -> None:
        """Drop the in-memory cache so the next load re-reads the CSV."""
        cls._cached_df = None
        cls._token_map.clear()
        cls._symbol_map.clear()
        cls._token_symbol_map.clear()
        cls._loaded = False

    @classmethod
    def download_instruments(cls) -> dict[str, Any]:
        """Download the latest instrument master from Zerodha via the native broker.

        Uses the backend_v2 native KiteClient (``backend_v2.broker.zerodha.kite_client``).
        Writes the result to the canonical ``backend_v2/data/instruments.csv``.

        Returns a status dict.
        """
        from backend_v2.broker.zerodha.kite_client import KiteClient

        os.makedirs(cls._DATA_DIR, exist_ok=True)
        try:
            client = KiteClient()
            instruments = client.instruments()
        except Exception as exc:  # pragma: no cover - depends on broker session
            logger.error("Failed to fetch instruments from Zerodha: %s", exc)
            return {"status": "error", "message": str(exc), "count": 0}

        if not instruments:
            logger.error("Failed to fetch instruments from Zerodha (empty response).")
            return {"status": "error", "message": "Empty response from broker.", "count": 0}

        df = pd.DataFrame(instruments)
        df.to_csv(cls.INSTRUMENT_FILE, index=False)
        cls._cached_df = df
        cls._loaded = False
        cls._build_maps(df)
        logger.info("Downloaded %d instruments to %s", len(df), cls.INSTRUMENT_FILE)
        return {"status": "success", "count": len(df), "path": str(cls.INSTRUMENT_FILE)}

    @classmethod
    def load_instruments(cls) -> pd.DataFrame:
        """Return the full instrument DataFrame, loaded once and cached.

        If the CSV is missing, returns an empty DataFrame (never raises).
        """
        if cls._loaded and cls._cached_df is not None:
            return cls._cached_df

        path = cls._resolve_file()
        if not path.exists():
            logger.warning("Instruments file missing at %s; returning empty DataFrame.", path)
            cls._cached_df = pd.DataFrame()
            cls._loaded = True
            return cls._cached_df

        try:
            df = pd.read_csv(path)
        except Exception as exc:  # pragma: no cover - defensive
            logger.error("Critical error loading instruments file %s: %s", path, exc)
            cls._cached_df = pd.DataFrame()
            cls._loaded = True
            return cls._cached_df

        cls._cached_df = df
        cls._build_maps(df)
        cls._loaded = True
        logger.info("Loaded %d instruments from %s", len(df), path)
        return cls._cached_df

    @classmethod
    def _build_maps(cls, df: pd.DataFrame) -> None:
        """Build O(1) token/symbol lookup maps from the DataFrame."""
        cls._token_map.clear()
        cls._symbol_map.clear()
        cls._token_symbol_map.clear()

        required = {"instrument_token", "tradingsymbol"}
        if df.empty or not required.issubset(df.columns):
            return

        # Only index by rows that have a usable token and symbol.
        mask = df["instrument_token"].notna() & df["tradingsymbol"].notna()
        sub = df[mask]
        for _, row in sub.iterrows():
            try:
                token = int(row["instrument_token"])
            except (TypeError, ValueError):
                continue
            symbol = str(row["tradingsymbol"]).strip()
            if token <= 0 or not symbol:
                continue
            rec = row.to_dict()
            cls._token_map[token] = rec
            cls._symbol_map.setdefault(symbol, rec)
            cls._token_symbol_map[token] = symbol

    # ------------------------------------------------------------------
    # Token / symbol lookup
    # ------------------------------------------------------------------

    @classmethod
    def get_token(cls, symbol: str) -> Optional[int]:
        """Return the instrument token for a tradingsymbol (or None)."""
        cls.load_instruments()
        rec = cls._symbol_map.get(symbol)
        if rec is None:
            return None
        try:
            return int(rec["instrument_token"])
        except (TypeError, ValueError):
            return None

    @classmethod
    def get_symbol(cls, token: int) -> Optional[str]:
        """Return the tradingsymbol for a token (or None)."""
        cls.load_instruments()
        return cls._token_symbol_map.get(int(token))

    @classmethod
    def get_instrument_row(cls, token: int) -> Optional[dict[str, Any]]:
        """Return the full instrument record for a token (or None)."""
        cls.load_instruments()
        return cls._token_map.get(int(token))

    @classmethod
    def get_instrument_row_by_symbol(cls, symbol: str) -> Optional[dict[str, Any]]:
        """Return the full instrument record for a tradingsymbol (or None)."""
        cls.load_instruments()
        return cls._symbol_map.get(symbol)

    @classmethod
    def build_token_symbol_map(cls) -> dict[int, str]:
        """Build {instrument_token: tradingsymbol} mapping.

        Returns the mapping dict (cached after first load).
        """
        cls.load_instruments()
        return dict(cls._token_symbol_map)

    # ------------------------------------------------------------------
    # Metadata helpers
    # ------------------------------------------------------------------

    @classmethod
    def get_lot_size(cls, symbol: str) -> int:
        """Return the lot size for a tradingsymbol (0 if unknown)."""
        rec = cls.get_instrument_row_by_symbol(symbol)
        if rec is None:
            return 0
        try:
            return int(float(rec.get("lot_size", 0)))
        except (TypeError, ValueError):
            return 0

    @classmethod
    def get_strike_step(cls, symbol: str) -> int:
        """Return the strike step for an underlying symbol (default 50).

        Computed from the option strikes for the given underlying name.
        """
        cls.load_instruments()
        df = cls._cached_df
        if df is None or df.empty or "name" not in df.columns or "strike" not in df.columns:
            return 50
        subset = df[df["name"] == symbol]
        if subset.empty:
            return 50
        strikes = subset["strike"].dropna().unique()
        if len(strikes) < 2:
            return 50
        strikes = sorted(float(s) for s in strikes)
        diffs = [strikes[i + 1] - strikes[i] for i in range(len(strikes) - 1)]
        from collections import Counter
        diff_counts = Counter(diffs)
        step = diff_counts.most_common(1)[0][0]
        return int(round(step))

    @classmethod
    def get_expiry_type(cls, symbol: str) -> str:
        """Return 'WEEKLY' or 'MONTHLY' for an underlying based on its expiries."""
        cls.load_instruments()
        df = cls._cached_df
        if df is None or df.empty or "name" not in df.columns or "expiry" not in df.columns:
            return "MONTHLY"
        subset = df[df["name"] == symbol]
        if subset.empty:
            return "MONTHLY"
        expiries = subset["expiry"].dropna().unique()
        return "WEEKLY" if len(expiries) > 2 else "MONTHLY"

    @classmethod
    def get_exchange(cls, symbol: str) -> str:
        """Return the exchange for a symbol (default 'NSE')."""
        rec = cls.get_instrument_row_by_symbol(symbol)
        if rec is None:
            return "NSE"
        return str(rec.get("exchange", "NSE") or "NSE")

    @classmethod
    def get_available_expiries(cls, symbol: str, segment: str = "NFO-OPT") -> list[str]:
        """Return sorted available expiries for an underlying/symbol."""
        cls.load_instruments()
        df = cls._cached_df
        if df is None or df.empty or "name" not in df.columns or "expiry" not in df.columns:
            return []
        subset = df[(df["name"] == symbol) & (df.get("segment") == segment)]
        if subset.empty:
            return []
        expiries = [str(e) for e in subset["expiry"].dropna().unique() if str(e)]
        return sorted(expiries)

    @classmethod
    def get_subscription_window(cls, symbol: str) -> int:
        """Return the subscription window (number of strikes) for a symbol (default 30)."""
        rec = cls.get_instrument_row_by_symbol(symbol)
        return 30  # static default; dynamic window is owned by UnderlyingRegistry

    @classmethod
    def get_atm_threshold(cls, symbol: str) -> int:
        """Return the ATM refresh threshold (default 100)."""
        return 100

    @classmethod
    def get_option_chain_metadata(cls, symbol: str) -> dict[str, Any]:
        """Return option-chain metadata for an underlying symbol."""
        return {
            "symbol": symbol,
            "strike_step": cls.get_strike_step(symbol),
            "lot_size": cls.get_lot_size(symbol),
            "expiry_type": cls.get_expiry_type(symbol),
            "exchange": cls.get_exchange(symbol),
        }

    # ------------------------------------------------------------------
    # Normalization / support
    # ------------------------------------------------------------------

    @classmethod
    def normalize_symbol(cls, symbol: str) -> Optional[str]:
        """Normalise a symbol to a known tradingsymbol (or None)."""
        cls.load_instruments()
        if not symbol:
            return None
        cleaned = symbol.strip().upper()
        if cleaned in cls._symbol_map:
            return cleaned
        # Case-insensitive match
        for sym in cls._symbol_map:
            if sym.upper() == cleaned:
                return sym
        return None

    @classmethod
    def is_supported(cls, symbol: str) -> bool:
        """Return True if the symbol is present in the instrument catalog."""
        return cls.normalize_symbol(symbol) is not None

    @classmethod
    def iter_underlyings(cls) -> Iterator[str]:
        """Iterate over all unique underlying names in the catalog."""
        cls.load_instruments()
        df = cls._cached_df
        if df is None or df.empty or "name" not in df.columns:
            return
        yield from (str(n) for n in df["name"].dropna().unique() if str(n))

    @classmethod
    def update_registry(cls) -> None:
        """Update the global UnderlyingRegistry from the instrument catalog."""
        from backend_v2.core.underlying_registry import underlying_registry

        discovered = InstrumentDiscoveryService.discover_underlyings()
        if hasattr(underlying_registry, "update_config"):
            underlying_registry.update_config(discovered)
        logger.info("Updated UnderlyingRegistry with %d underlyings", len(discovered))

    @classmethod
    def get_instrument_count(cls) -> int:
        """Return the number of loaded instrument records."""
        cls.load_instruments()
        return int(len(cls._cached_df)) if cls._cached_df is not None else 0


class InstrumentDiscoveryService:
    """Discover optionable underlyings and their metadata from the catalog.

    Uses the native ``InstrumentService`` (backend_v2-owned). Retains the
    same public API as before for compatibility.
    """

    @staticmethod
    def discover_underlyings() -> dict[str, dict[str, Any]]:
        """Scan the instrument catalog and return metadata for optionable underlyings."""
        df = InstrumentService.load_instruments()
        if df.empty:
            logger.warning("No instruments loaded; cannot discover underlyings.")
            return {}

        opt_df = df[df["instrument_type"].isin(["CE", "PE"])].copy()
        if opt_df.empty:
            logger.warning("No option contracts found.")
            return {}

        groups = opt_df.groupby(["name", "segment"])
        underlying_config: dict[str, dict[str, Any]] = {}

        for (name, segment), group in groups:
            if name in underlying_config:
                continue

            instrument_type = (
                "INDEX" if name in ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "SENSEX", "BANKEX"]
                else "STOCK"
            )

            token = None
            index_rows = df[(df["name"] == name) & (df["segment"] == "INDICES")]
            if not index_rows.empty:
                token = index_rows.iloc[0]["instrument_token"]
            else:
                token = group.iloc[0]["instrument_token"]

            strikes = group["strike"].unique()
            if len(strikes) > 1:
                strike_step = int(min(strikes[1:] - strikes[:-1]))
            else:
                strike_step = 50

            exchange_symbol = name
            if not index_rows.empty:
                exchange_symbol = index_rows.iloc[0].get("tradingsymbol", name)

            lot_size = 0
            if not index_rows.empty and "lot_size" in index_rows.columns:
                lot_size = index_rows.iloc[0]["lot_size"]
            elif "lot_size" in group.columns:
                lot_size = group["lot_size"].iloc[0]

            underlying_config[name] = {
                "token": token,
                "exchange": "NSE" if "NFO" in segment else "BSE" if "BFO" in segment else "NSE",
                "segment": segment,
                "instrument_type": instrument_type,
                "exchange_symbol": exchange_symbol,
                "strike_step": strike_step,
                "window": 30,
                "refresh_threshold": 100,
                "supported_expiries": 8,
                "enabled": True,
                "lot_size": lot_size,
                "tick_size": 0.05,
                "expiry_type": "WEEKLY" if len(group["expiry"].unique()) > 1 else "MONTHLY",
                "underlying_token": token,
            }

        return underlying_config

    @staticmethod
    def update_registry() -> None:
        """Discover underlyings and update the global UnderlyingRegistry."""
        from backend_v2.core.underlying_registry import underlying_registry

        config = InstrumentDiscoveryService.discover_underlyings()
        if hasattr(underlying_registry, "update_config"):
            underlying_registry.update_config(config)
        logger.info("Updated UnderlyingRegistry with %d underlyings", len(config))


# Backward-compatible singleton/alias
instrument_service = InstrumentService()

__all__ = ["InstrumentService", "InstrumentDiscoveryService", "instrument_service"]
