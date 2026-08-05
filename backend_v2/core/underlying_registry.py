"""UnderlyingRegistry — Dynamic, self‑building registry for all supported underlyings.

This is the heart of the system. It owns the complete list of underlyings
(indices, stocks, ETFs, etc.) that the platform can trade options on.

The registry is initialised from:
    1. Bootstrap config (UNDERLYING_CONFIG) – static indices with trading parameters.
    2. Auto‑discovery from InstrumentService – dynamic instrument facts (token, strike step, lot size).

Static config fields (window, refresh_threshold, enabled, supported_expiries) take
precedence over any discovered values. Discovery only fills missing dynamic fields.

All layers (SubscriptionManager, AnalyticsService, OptionChainService, etc.)
should use this registry instead of hardcoding symbol lists.
"""

from __future__ import annotations

import logging
from typing import Any, Iterator, Optional

import pandas as pd

from backend_v2.data.instrument_service import InstrumentService

logger = logging.getLogger(__name__)


def _get_underlying_config() -> dict[str, dict[str, Any]]:
    """Lazily import UNDERLYING_CONFIG from Layer 1."""
    from backend_v2.layer1_market.market_state import UNDERLYING_CONFIG
    return UNDERLYING_CONFIG


class UnknownUnderlyingError(ValueError):
    """Raised when an unknown symbol or token is requested."""
    pass


class UnderlyingRegistry:
    """
    Dynamic registry for all supported underlyings.

    The registry merges static configuration (trading parameters) with
    dynamic discovery (instrument facts from CSV). Static fields win.

    All metadata fields are accessible through the public getters.
    """

    # ── Internal state ──────────────────────────────────────────────
    _registry: dict[str, dict[str, Any]] = {}          # symbol → merged metadata
    _token_map: dict[int, str] = {}                    # token → symbol
    _exchange_map: dict[str, str] = {}                 # exchange_symbol → canonical
    _initialized: bool = False

    # ── Initialisation and reload ──────────────────────────────────

    @classmethod
    def initialize(cls, discover_from_csv: bool = True) -> None:
        """
        Build the registry from bootstrap config and (optionally) CSV discovery.

        Static config fields take precedence over discovered ones.
        """
        if cls._initialized:
            logger.warning("UnderlyingRegistry already initialised; call reload() to refresh.")
            return

        cls._registry.clear()
        cls._token_map.clear()
        cls._exchange_map.clear()

        # 1. Bootstrap from static config (includes trading parameters)
        underlying_config = _get_underlying_config()
        for symbol, cfg in underlying_config.items():
            cls._register_internal(symbol, cfg, is_static=True)

        logger.info("Bootstrapped %d underlyings from UNDERLYING_CONFIG", len(underlying_config))

        # 2. Auto‑discovery from CSV (fills in dynamic fields, does NOT overwrite static ones)
        if discover_from_csv:
            discovered = cls._discover_from_csv()
            for symbol, metadata in discovered.items():
                # If symbol already exists, merge (static wins)
                if symbol in cls._registry:
                    # Only add fields not already present (static fields remain)
                    for key, value in metadata.items():
                        if key not in cls._registry[symbol]:
                            cls._registry[symbol][key] = value
                    # Ensure maps are updated if token changed (but token should be static)
                else:
                    cls._register_internal(symbol, metadata, is_static=False)

            logger.info("Discovered %d additional underlyings from CSV", len(discovered))

        cls._initialized = True

    @classmethod
    def reload(cls) -> None:
        """Re‑initialise the registry (clear and reload from bootstrap + CSV)."""
        cls._registry.clear()
        cls._token_map.clear()
        cls._exchange_map.clear()
        cls._initialized = False
        cls.initialize(discover_from_csv=True)

    # ── Internal registration ──────────────────────────────────────

    @classmethod
    def _register_internal(cls, symbol: str, metadata: dict[str, Any], is_static: bool = False) -> None:
        """
        Internal registration. Updates token and exchange maps.

        Args:
            symbol: Canonical symbol.
            metadata: Full metadata dict.
            is_static: If True, this metadata is from static config and should be
                       considered authoritative for overlapping fields.
        """
        # Store metadata; for static, we may want to flag it (but not needed now)
        cls._registry[symbol] = metadata

        # Update token map if token is present and is an integer (not option token)
        token = metadata.get("token")
        if token is not None:
            try:
                token_int = int(token)
                cls._token_map[token_int] = symbol
            except (ValueError, TypeError):
                pass

        # Update exchange map
        if "exchange_symbol" in metadata:
            cls._exchange_map[metadata["exchange_symbol"]] = symbol

        # Ensure required fields (fallback defaults for non‑static)
        defaults = {
            "type": "INDEX",
            "option_segment": "NFO-OPT",
            "futures_segment": "NFO-FUT",
            "lot_size": 0,
            "supported_expiries": 8,
            "enabled": True,
            "window": 30,
            "refresh_threshold": 100,
        }
        for key, default in defaults.items():
            if key not in metadata:
                metadata[key] = default

    @classmethod
    def _discover_from_csv(cls) -> dict[str, dict[str, Any]]:
        """
        Scan the instrument catalog for optionable underlyings and return
        dynamic metadata for each.

        For each underlying, it resolves the correct spot/equity token
        (not an option token), computes strike step from option strikes,
        and extracts exchange, segment, lot size, etc.

        Returns:
            dict: symbol → metadata (only dynamic fields, e.g., token, exchange, strike_step, lot_size)
        """
        df = InstrumentService.load_instruments()
        if df.empty:
            logger.warning("InstrumentService returned empty DataFrame; no discovery.")
            return {}

        # Filter for option contracts (CE/PE) – these tell us which underlyings are optionable
        opt_df = df[df["instrument_type"].isin(["CE", "PE"])].copy()
        if opt_df.empty:
            return {}

        discovered = {}
        # Group by underlying name and segment (e.g., "RELIANCE" in "NFO-OPT")
        groups = opt_df.groupby(["name", "segment"])

        for (name, segment), group in groups:
            # Skip if already in registry (bootstrap takes precedence)
            if name in discovered or name in cls._registry:
                continue

            # ── Resolve the underlying (spot) token ──────────────────────
            # We search for a row with the same name that represents the underlying instrument.
            # Common segments: "EQ", "INDICES", "NSE", "INDEX", "EQUITY".
            # Common instrument types: "EQ", "INDEX".
            underlying_df = df[df["name"] == name]
            spot_token = None
            spot_row = None

            # Try segments in order of preference
            preferred_segments = ["INDICES", "EQ", "NSE", "INDEX", "EQUITY"]
            for seg in preferred_segments:
                match = underlying_df[underlying_df["segment"] == seg]
                if not match.empty:
                    spot_row = match.iloc[0]
                    spot_token = spot_row["instrument_token"]
                    break

            # If still not found, try by instrument_type
            if spot_token is None and "instrument_type" in underlying_df.columns:
                for inst_type in ["INDEX", "EQ"]:
                    match = underlying_df[underlying_df["instrument_type"] == inst_type]
                    if not match.empty:
                        spot_row = match.iloc[0]
                        spot_token = spot_row["instrument_token"]
                        break

            # If still not found, try by tradingsymbol pattern (e.g., "RELIANCE-EQ", "NIFTY-INDEX")
            if spot_token is None and "tradingsymbol" in underlying_df.columns:
                # Filter rows where tradingsymbol starts with name and does NOT contain "CE" or "PE" (options)
                for _, row in underlying_df.iterrows():
                    ts = row.get("tradingsymbol", "")
                    if ts.startswith(name) and not ("CE" in ts or "PE" in ts):
                        spot_token = row["instrument_token"]
                        spot_row = row
                        break

            if spot_token is None:
                # Final fallback: use the first option token (warning already emitted)
                spot_token = group.iloc[0]["instrument_token"]
                logger.warning(
                    "No spot (EQ/INDICES/INDEX) token found for %s; using option token as fallback.",
                    name
                )

            # ── Determine exchange ──────────────────────────────────────
            exchange = spot_row.get("exchange", "NSE") if spot_row is not None else "NSE"

            # ── Determine instrument type ──────────────────────────────
            # Check if there is an INDICES segment entry
            is_index = not underlying_df[underlying_df["segment"] == "INDICES"].empty
            instrument_type = "INDEX" if is_index else "STOCK"

            # ── Compute strike step from unique strikes ────────────────
            strikes = group["strike"].unique()
            strikes.sort()
            if len(strikes) > 1:
                # Find the most common difference between consecutive strikes
                diffs = strikes[1:] - strikes[:-1]
                from collections import Counter
                diff_counts = Counter(diffs)
                strike_step = diff_counts.most_common(1)[0][0]
                strike_step = int(round(strike_step))  # ensure integer
            else:
                strike_step = 50  # fallback

            # ── Extract lot size if available ──────────────────────────
            lot_size = 0
            if spot_row is not None and "lot_size" in spot_row:
                lot_size = spot_row["lot_size"]
            elif "lot_size" in group.columns:
                lot_size = group["lot_size"].iloc[0]

            # ── Determine expiry type (WEEKLY/MONTHLY) ──────────────────
            unique_expiries = group["expiry"].unique()
            expiry_type = "WEEKLY" if len(unique_expiries) > 2 else "MONTHLY"

            # ── Build dynamic metadata ──────────────────────────────────
            metadata = {
                "token": spot_token,
                "exchange": exchange,
                "segment": segment,
                "type": instrument_type,
                "exchange_symbol": spot_row.get("tradingsymbol", name) if spot_row is not None else name,
                "strike_step": strike_step,
                "lot_size": lot_size,
                "expiry_type": expiry_type,
                "supported_expiries": 8,
                "underlying_token": spot_token,
                "option_segment": segment,
                "futures_segment": "NFO-FUT",
            }

            # Add any extra fields from the spot row that might be useful
            if spot_row is not None:
                for col in ["exchange", "segment", "instrument_type"]:
                    if col in spot_row and col not in metadata:
                        metadata[col] = spot_row[col]

            discovered[name] = metadata

        return discovered

    # ── Public registration API ─────────────────────────────────────

    @classmethod
    def register(cls, symbol: str, metadata: dict[str, Any]) -> None:
        """Register or update an underlying (static or dynamic)."""
        if not cls._initialized:
            cls._initialized = True
            cls.initialize()
        existing = cls._registry.get(symbol, {})
        cls._register_internal(symbol, metadata, is_static=False)
        logger.info("Registered underlying: %s", symbol)

    @classmethod
    def unregister(cls, symbol: str) -> bool:
        """Remove an underlying from the registry."""
        if symbol not in cls._registry:
            return False
        metadata = cls._registry[symbol]
        if "token" in metadata:
            cls._token_map.pop(metadata["token"], None)
        if "exchange_symbol" in metadata:
            cls._exchange_map.pop(metadata["exchange_symbol"], None)
        del cls._registry[symbol]
        logger.info("Unregistered underlying: %s", symbol)
        return True

    # ── Query methods ──────────────────────────────────────────────

    @classmethod
    def _ensure_initialized(cls) -> None:
        if not cls._initialized:
            cls.initialize()

    @classmethod
    def iter_underlyings(cls) -> Iterator[str]:
        """Iterate over all registered canonical symbols."""
        cls._ensure_initialized()
        yield from cls._registry.keys()

    @classmethod
    def get_supported_underlyings(cls) -> list[str]:
        """Return a list of all registered canonical symbols."""
        return list(cls.iter_underlyings())

    @classmethod
    def is_supported(cls, symbol: str) -> bool:
        """Return True if the symbol (canonical or exchange) is known."""
        cls._ensure_initialized()
        cleaned = symbol.strip().upper()
        return cleaned in cls._registry or cleaned in cls._exchange_map

    @classmethod
    def normalize_symbol(cls, symbol: str) -> Optional[str]:
        """Convert any recognised symbol to its canonical name, or None."""
        cls._ensure_initialized()
        cleaned = symbol.strip().upper()

        if cleaned in cls._registry:
            return cleaned

        canonical = cls._exchange_map.get(cleaned)
        if canonical:
            return canonical

        # Fuzzy fallback
        for exch_name, canonical_name in cls._exchange_map.items():
            if cleaned == canonical_name.upper() or cleaned == exch_name.upper():
                return canonical_name

        return None

    @classmethod
    def get_live_quote_keys(cls, symbol: str) -> list[str | int]:
        """
        Return all possible keys to search LIVE_QUOTES for a given symbol.
        Returns: canonical, exchange_symbol, token (int), token (str)
        """
        cls._ensure_initialized()
        if symbol not in cls._registry:
            raise UnknownUnderlyingError(f"Symbol '{symbol}' is not registered.")
        cfg = cls._registry[symbol]
        token = cfg.get("token")
        exchange_symbol = cfg.get("exchange_symbol", symbol)
        keys = [symbol, exchange_symbol]
        if token is not None:
            keys.extend([token, str(token)])
        seen = set()
        return [k for k in keys if k not in seen and not seen.add(k)]

    # ── Metadata accessors ──────────────────────────────────────────

    @classmethod
    def get_metadata(cls, symbol: str) -> dict[str, Any]:
        """Return the full metadata dict for a symbol."""
        cls._ensure_initialized()
        cfg = cls._registry.get(symbol)
        if cfg is None:
            raise UnknownUnderlyingError(f"Symbol '{symbol}' is not registered.")
        return cfg

    @classmethod
    def get_token(cls, symbol: str) -> int:
        """Return the instrument token for a symbol."""
        cfg = cls.get_metadata(symbol)
        token = cfg.get("token")
        if token is None:
            raise UnknownUnderlyingError(f"No token for symbol '{symbol}'.")
        return int(token)

    @classmethod
    def get_symbol_from_token(cls, token: int) -> Optional[str]:
        """Return the canonical symbol for a given token, or None."""
        cls._ensure_initialized()
        return cls._token_map.get(token)

    @classmethod
    def get_exchange_symbol(cls, symbol: str) -> str:
        """Return the broker‑side exchange symbol (tradingsymbol) for a symbol."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("exchange_symbol", symbol)

    @classmethod
    def get_strike_step(cls, symbol: str) -> int:
        """Return the strike‑price step for a symbol."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("strike_step", 50)

    @classmethod
    def get_subscription_window(cls, symbol: str) -> int:
        """Return the number of strikes to subscribe on each side of ATM."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("window", 30)

    @classmethod
    def get_atm_threshold(cls, symbol: str) -> int:
        """Return the spot‑movement threshold (points) that triggers a fast refresh."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("refresh_threshold", 100)

    @classmethod
    def get_lot_size(cls, symbol: str) -> int:
        """Return the lot size for options on this underlying."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("lot_size", 0)

    @classmethod
    def get_option_segment(cls, symbol: str) -> str:
        """Return the segment (e.g., 'NFO-OPT') for options on this underlying."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("option_segment", "NFO-OPT")

    @classmethod
    def get_futures_segment(cls, symbol: str) -> str:
        """Return the segment for futures on this underlying."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("futures_segment", "NFO-FUT")

    @classmethod
    def get_supported_expiries(cls, symbol: str) -> int:
        """Return the number of expiry cycles to consider for this underlying."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("supported_expiries", 8)

    @classmethod
    def is_enabled(cls, symbol: str) -> bool:
        """Return True if the underlying is enabled for trading/scanners."""
        cfg = cls.get_metadata(symbol)
        return cfg.get("enabled", True)


# Convenience singleton
underlying_registry = UnderlyingRegistry()