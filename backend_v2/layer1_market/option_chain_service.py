"""Option chain service for retrieving strike and expiry information.

Provides methods to query available option chain contracts and expiries
for underlying indices (NIFTY, BANKNIFTY, FINNIFTY, etc.).

All symbol metadata (segment, supported_expiries) is obtained from
UnderlyingRegistry.  Discovery is owned by the registry, not this service.
"""

import logging
from datetime import datetime
from typing import Any

import pandas as pd

from backend_v2.core.underlying_registry import underlying_registry
from backend_v2.data.instrument_service import InstrumentService

logger = logging.getLogger(__name__)


class OptionChainService:
    """
    Manages option chain structure and strike information.
    Uses InstrumentService to load available contracts.

    The service builds chains on demand and caches them per symbol/expiry.
    """

    # Cache: {symbol: {expiry: chain_data}}
    _chain_cache: dict[str, dict[str, dict[str, Any]]] = {}
    _last_chain: dict[str, Any] = {}  # legacy, kept for compatibility

    @staticmethod
    def _get_segment(symbol: str) -> str:
        """Return the option segment for a symbol from the registry."""
        metadata = underlying_registry.get_metadata(symbol)
        option_segment = metadata.get("option_segment")
        if option_segment:
            return option_segment

        segment = metadata.get("segment", "NFO-OPT")
        # Static bootstrap metadata for indices uses the INDICES segment.
        # For option-chain lookups, we need the option segment instead.
        if segment in {"INDICES", "INDEX"}:
            return "NFO-OPT"
        return segment

    @staticmethod
    def _get_max_expiries(symbol: str) -> int:
        """Return the number of expiries to cache for a symbol."""
        metadata = underlying_registry.get_metadata(symbol)
        return metadata.get("supported_expiries", 8)

    @staticmethod
    def _resolve_expiry(symbol: str, expiry: str | None, available_expiries: list[str]) -> str | None:
        """
        Resolve the nearest (or specified) expiry from a list of available ones.
        """
        # If a specific expiry is requested and it's in the list, use it.
        if expiry is not None and expiry in available_expiries:
            return expiry

        # Otherwise pick the nearest future expiry.
        today = datetime.now().date()
        future_expiries = [
            e for e in available_expiries
            if pd.to_datetime(e).date() >= today
        ]
        if future_expiries:
            return min(future_expiries)  # earliest future expiry
        if available_expiries:
            return max(available_expiries)  # fallback to latest available
        return None

    @staticmethod
    def _build_chain_for_expiry(symbol: str, expiry: str) -> dict[str, Any] | None:
        """
        Build a single chain for a given symbol and expiry, using InstrumentService.
        Returns a dict with 'expiry' and 'data' (list of strike dicts), or None.
        """
        try:
            df = InstrumentService.load_instruments()
        except Exception as e:
            logger.error(f"Failed to load instruments for {symbol}: {e}")
            return None

        segment = OptionChainService._get_segment(symbol)
        subset = df[
            (df["name"] == symbol) &
            (df["segment"] == segment) &
            (df["expiry"] == expiry)
        ]

        if subset.empty:
            return None

        # Convert to list of dicts for faster iteration
        records = subset.to_dict("records")
        strikes: dict[float, dict[str, Any]] = {}

        for row in records:
            strike = row["strike"]
            if strike not in strikes:
                strikes[strike] = {
                    "strike": strike,
                    "expiry": expiry,
                    "ce_token": None,
                    "pe_token": None,
                    "ce_symbol": None,
                    "pe_symbol": None,
                    "ce_exchange": None,
                    "pe_exchange": None,
                    "underlying": symbol,
                    "segment": segment,
                }

            if row["instrument_type"] == "CE":
                strikes[strike]["ce_token"] = row["instrument_token"]
                strikes[strike]["ce_symbol"] = row["tradingsymbol"]
                strikes[strike]["ce_exchange"] = row.get("exchange", "NSE")
            elif row["instrument_type"] == "PE":
                strikes[strike]["pe_token"] = row["instrument_token"]
                strikes[strike]["pe_symbol"] = row["tradingsymbol"]
                strikes[strike]["pe_exchange"] = row.get("exchange", "NSE")

        sorted_data = sorted(strikes.values(), key=lambda x: x["strike"])
        return {"expiry": expiry, "data": sorted_data}

    @staticmethod
    def get_chain(symbol: str, expiry: str | None = None) -> dict[str, Any]:
        """
        Generic option chain loader for any supported underlying.

        If expiry is None, picks the nearest future expiry.
        Uses caching: the first call builds and stores the chain.
        """
        cache_by_symbol = OptionChainService._chain_cache.setdefault(symbol, {})

        # If expiry is None, resolve it first
        if expiry is None:
            # Get all available expiries for this symbol (cached in memory)
            expiries = OptionChainService.get_available_expiries(symbol)
            if not expiries:
                return {"expiry": None, "data": []}
            expiry = OptionChainService._resolve_expiry(symbol, None, expiries)
            if expiry is None:
                return {"expiry": None, "data": []}

        # Check cache
        if expiry in cache_by_symbol:
            return cache_by_symbol[expiry]

        # Build the chain
        chain_data = OptionChainService._build_chain_for_expiry(symbol, expiry)
        if chain_data is None:
            # Return empty
            return {"expiry": expiry, "data": []}

        # Store in cache
        cache_by_symbol[expiry] = chain_data
        return chain_data

    @staticmethod
    def get_available_expiries(symbol: str) -> list[str]:
        """
        Get list of available expiries for a symbol (from InstrumentService).
        Returns only future expiries (from today onwards), capped per symbol's metadata.
        """
        try:
            df = InstrumentService.load_instruments()
        except Exception as e:
            logger.error(f"Failed to load instruments for expiries ({symbol}): {e}")
            return []

        segment = OptionChainService._get_segment(symbol)
        subset = df[(df["name"] == symbol) & (df["segment"] == segment)]
        expiries = subset["expiry"].dropna().unique().tolist()

        today = datetime.now().date()
        max_expiries = OptionChainService._get_max_expiries(symbol)

        future_expiries = sorted(
            e for e in expiries
            if pd.to_datetime(e).date() >= today
        )[:max_expiries]

        return future_expiries

    @staticmethod
    def invalidate(symbol: str, expiry: str | None = None) -> None:
        """
        Invalidate the cache for a symbol, optionally for a specific expiry.
        """
        cache_by_symbol = OptionChainService._chain_cache.get(symbol)
        if cache_by_symbol is None:
            return
        if expiry is None:
            cache_by_symbol.clear()
        else:
            cache_by_symbol.pop(expiry, None)

    @staticmethod
    def invalidate_all() -> None:
        """Clear the entire chain cache."""
        OptionChainService._chain_cache.clear()

    @staticmethod
    def get_supported_symbols() -> list[str]:
        """Return the list of supported underlying symbols from the registry.

        Delegates to UnderlyingRegistry which is the single source of truth.
        """
        return underlying_registry.get_supported_underlyings()

    @staticmethod
    def _get_chain_base(symbol: str, expiry: str) -> dict[str, Any]:
        """Internal alias for get_chain, used by subscription_manager.

        Returns the chain dict for the given symbol and expiry.
        """
        return OptionChainService.get_chain(symbol, expiry)

    @staticmethod
    def preload(symbols: list[str] | None = None) -> None:
        """
        Preload chains for the given symbols (or all supported underlyings).
        Builds chains for the nearest expiry only (to keep startup fast).
        """
        if symbols is None:
            symbols = underlying_registry.get_supported_underlyings()
        for symbol in symbols:
            try:
                # This will build and cache the nearest expiry chain.
                OptionChainService.get_chain(symbol, expiry=None)
                logger.debug(f"Preloaded chain for {symbol}")
            except Exception as e:
                logger.warning(f"Failed to preload chain for {symbol}: {e}")