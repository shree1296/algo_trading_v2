"""Central market state management and live quotes cache.

Maintains LIVE_QUOTES as the single source of truth for market data,
with tick validation, latency monitoring, and thread-safe updates.

LAYER 1 — LIVE_QUOTES (volatile, real-time cache):
  Written by market_feed WebSocket on every tick.
  Cleared by cleanup_stale_quotes() when ticks stop.
  API endpoints read from here for "live" data.

LAYER 1b — LAST_KNOWN_QUOTES (persistent, fallback cache):
  Written once when a valid tick arrives for an index.
  NEVER cleared by cleanup_stale_quotes().
  ALSO persisted to disk so it survives restarts.
  API endpoints fall back here when LIVE_QUOTES is empty.
  Ensures NIFTY/BANKNIFTY always show the last seen value
  even when market is closed or WebSocket is disconnected.

LAYER 1c — LAST_KNOWN_OPTION_CONTRACT_QUOTES (persistent fallback):
  Written when non-zero option contract data is seen.
  Persisted to disk so it survives restarts.
  Ensures option chain shows last known LTP/OI after restart.
"""

import json
import time
import os
import logging
import threading
from collections import deque
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from uuid import uuid4

logger = logging.getLogger(__name__)

# Central shared state (NO IMPORTS = SAFE)
LIVE_QUOTES = {}

# Persists the last valid NIFTY/BANKNIFTY quote even after cleanup_stale_quotes
# removes it from LIVE_QUOTES. Written by update_live_quote() for index symbols.
# API endpoints fall back here when LIVE_QUOTES returns None for an index.
LAST_KNOWN_QUOTES: dict[str, dict] = {}

# Persists the last valid option contract quotes (CE/PE LTP, OI, volume) even after
# cleanup_stale_quotes removes them from LIVE_QUOTES. Written by _build_chain_from_live_quotes()
# in analytics_service when non-zero option data is encountered.
# API endpoints fall back here when LIVE_QUOTES returns empty for option contracts.
# Keyed by trading symbol (e.g. "NIFTY2670723850CE"), stores the full canonical tick dict.
LAST_KNOWN_OPTION_CONTRACT_QUOTES: dict[str, dict] = {}

# Lock to protect concurrent access to all shared market state caches.
#
# WARNING: Writers in AnalyticsService._build_chain_from_live_quotes()
#          (in layer3_optionchain/analytics_service.py) also use this lock
#          to write LAST_KNOWN_OPTION_CONTRACT_QUOTES. Do NOT move those
#          writes outside the lock without auditing all readers.
#
# Protected caches:
#   LIVE_QUOTES                         — tick data (written by market_feed)
#   LAST_KNOWN_QUOTES                   — index quote fallback (written by update_live_quote)
#   LAST_KNOWN_OPTION_CONTRACT_QUOTES   — option contract fallback (written by update_live_quote AND _build_chain_from_live_quotes)
#   TOKEN_SYMBOL_MAP                    — token->symbol lookup
#   GLOBAL_STATE                        — volatility context
MARKET_STATE_LOCK = threading.RLock()

logger.debug(
    "[MARKET_STATE IMPORT] pid=%s id=%s",
    os.getpid(),
    id(LIVE_QUOTES),
)

TOKEN_SYMBOL_MAP = {}


# ======================================================================
# Single Source of Truth: Underlying Configuration
# ======================================================================
# All underlying-specific metadata is defined here. Everything else is derived.
# To add a new underlying (index, stock, ETF, etc.), add an entry here.
# This configuration is consumed by UnderlyingRegistry, which provides a clean API.
UNDERLYING_CONFIG = {
    "NIFTY": {
        "token": 256265,
        "exchange": "NSE",
        "segment": "INDICES",
        "instrument_type": "INDEX",
        "exchange_symbol": "NIFTY 50",
        "strike_step": 50,
        "window": 30,
        "refresh_threshold": 100,
        "supported_expiries": 8,
        "enabled": True,
        "lot_size": 0,
        "tick_size": 0.05,
        "expiry_type": "WEEKLY",
        "underlying_token": None,
    },
    "BANKNIFTY": {
        "token": 260105,
        "exchange": "NSE",
        "segment": "INDICES",
        "instrument_type": "INDEX",
        "exchange_symbol": "NIFTY BANK",
        "strike_step": 100,
        "window": 20,
        "refresh_threshold": 200,
        "supported_expiries": 8,
        "enabled": True,
        "lot_size": 0,
        "tick_size": 0.05,
        "expiry_type": "WEEKLY",
        "underlying_token": None,
    },
    "FINNIFTY": {
        "token": 257545,
        "exchange": "NSE",
        "segment": "INDICES",
        "instrument_type": "INDEX",
        "exchange_symbol": "NIFTY FIN SERVICE",
        "strike_step": 50,
        "window": 20,
        "refresh_threshold": 100,
        "supported_expiries": 8,
        "enabled": True,
        "lot_size": 0,
        "tick_size": 0.05,
        "expiry_type": "WEEKLY",
        "underlying_token": None,
    },
    "MIDCPNIFTY": {
        "token": 288009,
        "exchange": "NSE",
        "segment": "INDICES",
        "instrument_type": "INDEX",
        "exchange_symbol": "NIFTY MID SELECT",
        "strike_step": 25,
        "window": 15,
        "refresh_threshold": 75,
        "supported_expiries": 8,
        "enabled": True,
        "lot_size": 0,
        "tick_size": 0.05,
        "expiry_type": "WEEKLY",
        "underlying_token": None,
    },
    "SENSEX": {
        "token": 265,
        "exchange": "BSE",
        "segment": "INDICES",
        "instrument_type": "INDEX",
        "exchange_symbol": "SENSEX",
        "strike_step": 100,
        "window": 20,
        "refresh_threshold": 200,
        "supported_expiries": 8,
        "enabled": True,
        "lot_size": 0,
        "tick_size": 0.05,
        "expiry_type": "WEEKLY",
        "underlying_token": None,
    },
    "BANKEX": {
        "token": 274441,
        "exchange": "BSE",
        "segment": "INDICES",
        "instrument_type": "INDEX",
        "exchange_symbol": "BSE INDEX BANKEX",
        "strike_step": 100,
        "window": 20,
        "refresh_threshold": 200,
        "supported_expiries": 8,
        "enabled": True,
        "lot_size": 0,
        "tick_size": 0.05,
        "expiry_type": "WEEKLY",
        "underlying_token": None,
    },
}

# ── Derived mappings (deprecated: use UnderlyingRegistry instead) ──
# These are kept for backward compatibility only.  New code should use
# UnderlyingRegistry from backend_v2.core.underlying_registry.
INDEX_TOKENS = {cfg["token"]: name for name, cfg in UNDERLYING_CONFIG.items()}
SYMBOL_TO_TOKEN = {name: cfg["token"] for name, cfg in UNDERLYING_CONFIG.items()}
SYMBOL_NORMALIZATION = {
    cfg["exchange_symbol"]: name
    for name, cfg in UNDERLYING_CONFIG.items()
}
ATM_THRESHOLDS = {name: cfg["refresh_threshold"] for name, cfg in UNDERLYING_CONFIG.items()}
STRIKE_STEPS = {name: cfg["strike_step"] for name, cfg in UNDERLYING_CONFIG.items()}
SUBSCRIPTION_WINDOWS = {name: cfg["window"] for name, cfg in UNDERLYING_CONFIG.items()}

# Stable ordering by token (used by market_status_service)
_INDEX_SYMBOLS_SORTED = sorted(
    SYMBOL_TO_TOKEN.keys(),
    key=lambda s: SYMBOL_TO_TOKEN[s]
)

# Also export the list for convenience (deprecated: use registry.get_supported_underlyings())
INDEX_SYMBOLS = list(SYMBOL_TO_TOKEN.keys())

# Layer 2 — Global Market State (Volatility Context)
GLOBAL_STATE = {"vix": 15.0}


# ---------------------------------------------------------------------------
# Layer 1 — Tick Validation
# ---------------------------------------------------------------------------

_INVALID_TICK_LOG_INTERVAL_SECONDS = 30.0
_INVALID_TICK_WARNING_THRESHOLD = 0.30
_INVALID_TICK_LAST_SUMMARY_TS = 0.0
_INVALID_TICK_LAST_WARNING_TS = 0.0
_INVALID_TICK_LAST_LOG_TS = 0.0
_INVALID_TICK_COUNTERS = {
    "total_tick_count": 0,
    "invalid_tick_count": 0,
    "invalid_ltp_count": 0,
    "invalid_symbol_count": 0,
    "invalid_token_count": 0,
}


def _record_tick_attempt() -> None:
    """Track total tick attempts for abnormal-rate monitoring."""
    with MARKET_STATE_LOCK:
        _INVALID_TICK_COUNTERS["total_tick_count"] += 1
        _emit_invalid_tick_summary_if_due()


def _record_invalid_tick(category: str) -> None:
    """Track invalid tick reasons and emit periodic summaries."""
    with MARKET_STATE_LOCK:
        _INVALID_TICK_COUNTERS["invalid_tick_count"] += 1
        _INVALID_TICK_COUNTERS[category] += 1
        _emit_invalid_tick_summary_if_due()


def _emit_invalid_tick_summary_if_due() -> None:
    """Emit an aggregated invalid tick summary every 30 seconds."""
    global _INVALID_TICK_LAST_SUMMARY_TS, _INVALID_TICK_LAST_WARNING_TS

    now = time.time()
    if now - _INVALID_TICK_LAST_SUMMARY_TS < _INVALID_TICK_LOG_INTERVAL_SECONDS:
        return

    total = _INVALID_TICK_COUNTERS["total_tick_count"]
    invalid = _INVALID_TICK_COUNTERS["invalid_tick_count"]
    if total <= 0 or invalid <= 0:
        _INVALID_TICK_LAST_SUMMARY_TS = now
        return

    invalid_ratio = invalid / total
    logger.info(
        "Invalid tick summary: ltp<=0 : %d | invalid symbol : %d | invalid token : %d",
        _INVALID_TICK_COUNTERS["invalid_ltp_count"],
        _INVALID_TICK_COUNTERS["invalid_symbol_count"],
        _INVALID_TICK_COUNTERS["invalid_token_count"],
    )

    if invalid_ratio > _INVALID_TICK_WARNING_THRESHOLD and now - _INVALID_TICK_LAST_WARNING_TS >= _INVALID_TICK_LOG_INTERVAL_SECONDS:
        logger.warning(
            "Abnormal invalid tick rate detected: %.2f%% invalid out of %d ticks",
            invalid_ratio * 100,
            total,
        )
        _INVALID_TICK_LAST_WARNING_TS = now

    _INVALID_TICK_LAST_SUMMARY_TS = now
    _INVALID_TICK_COUNTERS.update({
        "total_tick_count": 0,
        "invalid_tick_count": 0,
        "invalid_ltp_count": 0,
        "invalid_symbol_count": 0,
        "invalid_token_count": 0,
    })


def validate_tick(payload: dict) -> Tuple[bool, Optional[str]]:
    """Validate a normalized tick dict before it enters LIVE_QUOTES.

    Returns (is_valid, reason).
    """
    if not isinstance(payload, dict):
        return False, "payload is not a dict"

    ltp = payload.get("ltp")
    if ltp is None:
        return False, "ltp is missing"
    try:
        ltp_val = float(ltp)
    except (TypeError, ValueError):
        return False, f"ltp is not numeric: {ltp!r}"
    if ltp_val <= 0:
        return False, f"ltp is non-positive: {ltp_val}"

    ts = payload.get("timestamp") or payload.get("event_timestamp") or payload.get("received_timestamp")
    if ts is None:
        return False, "timestamp is missing"

    # volume — allow 0 (e.g. index spot) but reject non-numeric
    vol = payload.get("volume", 0)
    if vol is not None:
        try:
            float(vol)
        except (TypeError, ValueError):
            return False, f"volume is not numeric: {vol!r}"

    # oi — allow 0 but reject non-numeric
    oi = payload.get("oi", 0)
    if oi is not None:
        try:
            float(oi)
        except (TypeError, ValueError):
            return False, f"oi is not numeric: {oi!r}"

    # depth structure (optional but must be dict if present)
    depth = payload.get("depth") or payload.get("market_depth")
    if depth is not None and not isinstance(depth, dict):
        return False, f"depth is not a dict: {type(depth).__name__}"

    return True, None


# ---------------------------------------------------------------------------
# Layer 1 — Latency Monitoring
# ---------------------------------------------------------------------------

_LATENCY_BUFFER: deque = deque(maxlen=1000)  # ring buffer of latency samples

# ---------------------------------------------------------------------------
# Layer 1b/1c — Disk Persistence Paths
# ---------------------------------------------------------------------------

_LAST_KNOWN_QUOTES_PATH = Path(__file__).resolve().parents[2] / "data" / "last_known_quotes.json"
_LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH = Path(__file__).resolve().parents[2] / "data" / "last_known_option_contract_quotes.json"
_LAST_KNOWN_DISK_SAVE_TS: float = 0.0
_LAST_KNOWN_DISK_SAVE_INTERVAL: float = 5.0


def record_latency(event_timestamp: Any, received_timestamp: Any) -> None:
    """Record broker latency and processing latency for a tick."""
    try:
        now = time.time()
        evt = float(event_timestamp) if event_timestamp else None
        rcv = float(received_timestamp) if received_timestamp else None

        if evt is not None and rcv is not None:
            broker_latency = rcv - evt
            processing_latency = now - rcv
            _LATENCY_BUFFER.append({
                "broker_latency": broker_latency,
                "processing_latency": processing_latency,
                "timestamp": now,
            })
    except (TypeError, ValueError):
        logger.debug("Failed to record latency: invalid timestamps")


def get_latency_stats() -> dict:
    """Return aggregate latency statistics from the ring buffer.

    Returns dict with avg/max/min broker and processing latency in seconds,
    or empty stats if no samples exist.
    """
    if not _LATENCY_BUFFER:
        return {
            "broker_latency_avg": 0.0,
            "broker_latency_max": 0.0,
            "broker_latency_min": 0.0,
            "processing_latency_avg": 0.0,
            "processing_latency_max": 0.0,
            "processing_latency_min": 0.0,
            "samples": 0,
        }

    broker_latencies = [s["broker_latency"] for s in _LATENCY_BUFFER if s.get("broker_latency") is not None]
    processing_latencies = [s["processing_latency"] for s in _LATENCY_BUFFER if s.get("processing_latency") is not None]

    return {
        "broker_latency_avg": sum(broker_latencies) / len(broker_latencies) if broker_latencies else 0.0,
        "broker_latency_max": max(broker_latencies) if broker_latencies else 0.0,
        "broker_latency_min": min(broker_latencies) if broker_latencies else 0.0,
        "processing_latency_avg": sum(processing_latencies) / len(processing_latencies) if processing_latencies else 0.0,
        "processing_latency_max": max(processing_latencies) if processing_latencies else 0.0,
        "processing_latency_min": min(processing_latencies) if processing_latencies else 0.0,
        "samples": len(_LATENCY_BUFFER),
    }


def load_last_known_quotes_from_disk() -> tuple[int, int]:
    """Restore LAST_KNOWN_QUOTES and LAST_KNOWN_OPTION_CONTRACT_QUOTES from disk.

    Called during application startup (lifespan) so that on restart,
    the dashboard immediately has the last known data instead of zeros.

    Returns (index_quotes_loaded, option_contract_quotes_loaded) count.
    """
    index_count = 0
    option_count = 0

    # 1. Load index quotes (NIFTY, BANKNIFTY, VIX)
    try:
        if _LAST_KNOWN_QUOTES_PATH.exists():
            data = json.loads(_LAST_KNOWN_QUOTES_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                with MARKET_STATE_LOCK:
                    LAST_KNOWN_QUOTES.clear()
                    for key, value in data.items():
                        if isinstance(value, dict):
                            LAST_KNOWN_QUOTES[key] = value
                    index_count = len(LAST_KNOWN_QUOTES)
                logger.info("Restored %d index quotes from disk (%s)", index_count, _LAST_KNOWN_QUOTES_PATH)
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not load last_known_quotes from disk: %s", exc)

    # 2. Load option contract quotes
    try:
        if _LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH.exists():
            data = json.loads(_LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                with MARKET_STATE_LOCK:
                    LAST_KNOWN_OPTION_CONTRACT_QUOTES.clear()
                    for key, value in data.items():
                        if isinstance(value, dict):
                            LAST_KNOWN_OPTION_CONTRACT_QUOTES[key] = value
                    option_count = len(LAST_KNOWN_OPTION_CONTRACT_QUOTES)
                logger.info("Restored %d option contract quotes from disk (%s)", option_count, _LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH)
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not load last_known_option_contract_quotes from disk: %s", exc)

    return index_count, option_count


# ---------------------------------------------------------------------------
# Layer 1b/1c — Disk Persistence (Save)
# ---------------------------------------------------------------------------


def _save_last_known_quotes_to_disk() -> None:
    """Persist LAST_KNOWN_QUOTES to disk, rate-limited to every 5 seconds."""
    global _LAST_KNOWN_DISK_SAVE_TS
    now = time.time()
    if now - _LAST_KNOWN_DISK_SAVE_TS < _LAST_KNOWN_DISK_SAVE_INTERVAL:
        return
    _LAST_KNOWN_DISK_SAVE_TS = now
    try:
        _LAST_KNOWN_QUOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Use a unique temporary file name to avoid collisions
        tmp = _LAST_KNOWN_QUOTES_PATH.with_name(
            f"{_LAST_KNOWN_QUOTES_PATH.stem}.{uuid4().hex}.tmp"
        )
        with MARKET_STATE_LOCK:
            d = dict(LAST_KNOWN_QUOTES)
        tmp.write_text(json.dumps(d, indent=2, default=str), encoding="utf-8")
        # Use os.replace() for atomic cross-platform replacement
        os.replace(tmp, _LAST_KNOWN_QUOTES_PATH)
    except OSError:
        logger.exception("Failed to persist LAST_KNOWN_QUOTES")


def _save_last_known_option_contract_quotes_to_disk() -> None:
    """Persist LAST_KNOWN_OPTION_CONTRACT_QUOTES to disk, rate-limited to every 5 seconds."""
    global _LAST_KNOWN_DISK_SAVE_TS
    now = time.time()
    if now - _LAST_KNOWN_DISK_SAVE_TS < _LAST_KNOWN_DISK_SAVE_INTERVAL:
        return
    _LAST_KNOWN_DISK_SAVE_TS = now
    try:
        _LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH.parent.mkdir(parents=True, exist_ok=True)
        # Use a unique temporary file name to avoid collisions
        tmp = _LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH.with_name(
            f"{_LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH.stem}.{uuid4().hex}.tmp"
        )
        with MARKET_STATE_LOCK:
            d = dict(LAST_KNOWN_OPTION_CONTRACT_QUOTES)
        tmp.write_text(json.dumps(d, indent=2, default=str), encoding="utf-8")
        # Use os.replace() for atomic cross-platform replacement
        os.replace(tmp, _LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH)
    except OSError:
        logger.exception("Failed to persist LAST_KNOWN_OPTION_CONTRACT_QUOTES")


# ---------------------------------------------------------------------------
# Layer 1 -- Live Quote Update (Core Pipeline)
# ---------------------------------------------------------------------------


def update_live_quote(symbol: str, payload: dict, token: Optional[int] = None) -> Optional[dict]:
    """Store a validated tick into LIVE_QUOTES and update persistent fallback caches.

    This is the single entry point for all tick data entering the system.
    Called by market_feed._on_ticks() for every normalized tick.

    Args:
        symbol: Trading symbol (e.g. "NIFTY", "BANKNIFTY", "NIFTY2670723850CE").
        payload: Normalized tick dict with ltp, volume, oi, timestamp, etc.
        token: Optional instrument token for numeric-keyed access.

    Returns:
        The stored payload dict, or None if validation failed.
    """
    # Validate the tick
    if not isinstance(payload, dict):
        _record_invalid_tick("invalid_tick_count")
        logger.warning("update_live_quote: payload is not a dict for symbol=%s", symbol)
        return None

    is_valid, reason = validate_tick(payload)
    if not is_valid:
        _record_tick_attempt()
        _record_invalid_tick("invalid_tick_count")
        if "ltp" in reason:
            _record_invalid_tick("invalid_ltp_count")
        logger.debug("update_live_quote: invalid tick for %s: %s", symbol, reason)
        return None

    _record_tick_attempt()

    now = time.time()
    payload["received_timestamp"] = payload.get("received_timestamp", now)
    payload["updated_at"] = now

    # Protect all shared-state writes under MARKET_STATE_LOCK
    with MARKET_STATE_LOCK:
        LIVE_QUOTES[symbol] = payload
        if token is not None:
            LIVE_QUOTES[token] = payload

        # Persist index quotes (any symbol listed in the canonical mapping)
        if symbol in SYMBOL_TO_TOKEN:
            LAST_KNOWN_QUOTES[symbol] = dict(payload)

        # Persist option contract quotes (non‑zero LTP and CE/PE suffix)
        ltp = payload.get("ltp", 0)
        if ltp and ltp > 0 and ("CE" in symbol or "PE" in symbol):
            LAST_KNOWN_OPTION_CONTRACT_QUOTES[symbol] = dict(payload)

    # Trigger disk persistence – only for index or option symbols
    if symbol in SYMBOL_TO_TOKEN:
        _save_last_known_quotes_to_disk()
    if ltp and ltp > 0 and ("CE" in symbol or "PE" in symbol):
        _save_last_known_option_contract_quotes_to_disk()

    return payload


# ---------------------------------------------------------------------------
# Layer 1 -- Stale Quote Cleanup
# ---------------------------------------------------------------------------


def cleanup_stale_quotes(threshold_seconds: float = 60.0) -> int:
    """Remove entries from LIVE_QUOTES that have not been updated recently."""
    now = time.time()
    removed = 0
    stale_keys = []

    with MARKET_STATE_LOCK:
        for key, quote in list(LIVE_QUOTES.items()):
            if not isinstance(quote, dict):
                stale_keys.append(key)
                continue
            ts = quote.get("timestamp") or quote.get("received_timestamp") or quote.get("updated_at")
            if ts is None:
                stale_keys.append(key)
                continue
            try:
                age = now - float(ts)
            except (TypeError, ValueError):
                stale_keys.append(key)
                continue
            if age > threshold_seconds:
                stale_keys.append(key)

        for key in stale_keys:
            del LIVE_QUOTES[key]
            removed += 1

    if removed:
        logger.info("Cleaned %d stale quotes from LIVE_QUOTES (threshold=%ss)", removed, threshold_seconds)
    return removed


# ---------------------------------------------------------------------------
# Layer 1 -- Quote Dump (Debug / Inspection)
# ---------------------------------------------------------------------------


def dump_quotes() -> dict:
    """Return a snapshot of LIVE_QUOTES for debugging and inspection."""
    with MARKET_STATE_LOCK:
        return {
            "count": len(LIVE_QUOTES),
            "keys": list(LIVE_QUOTES.keys()),
            "sample": {str(k): str(v) if isinstance(v, dict) else v for k, v in list(LIVE_QUOTES.items())[:10]},
        }


# ---------------------------------------------------------------------------
# Layer 1 -- Token Symbol Map Initialization
# ---------------------------------------------------------------------------


def _load_instruments_csv() -> list[dict]:
    """Load instruments from the local CSV file."""
    instruments_path = Path(__file__).resolve().parents[1] / "data" / "instruments.csv"
    if not instruments_path.exists():
        logger.warning("Instruments CSV not found at %s", instruments_path)
        return []

    import csv
    try:
        with open(instruments_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            instruments = list(reader)
        logger.info("Loaded %d instruments from %s", len(instruments), instruments_path)
        return instruments
    except (OSError, csv.Error) as exc:
        logger.warning("Failed to load instruments CSV: %s", exc)
        return []


def initialize_token_symbol_map() -> int:
    """Populate TOKEN_SYMBOL_MAP from the instruments CSV.

    Applies SYMBOL_NORMALIZATION so that all symbols stored in the
    map are canonical names used throughout the system.
    """
    instruments = _load_instruments_csv()
    count = 0

    with MARKET_STATE_LOCK:
        TOKEN_SYMBOL_MAP.clear()
        for inst in instruments:
            try:
                token = int(inst.get("instrument_token", 0))
                raw_symbol = inst.get("tradingsymbol", "").strip()
                if token > 0 and raw_symbol:
                    # Normalise once – all downstream consumers get canonical names
                    canonical_symbol = SYMBOL_NORMALIZATION.get(raw_symbol, raw_symbol)
                    TOKEN_SYMBOL_MAP[token] = canonical_symbol
                    count += 1
            except (ValueError, TypeError):
                continue

    logger.info("Token symbol map initialized: %d entries", count)
    return count


# ---------------------------------------------------------------------------
# Layer 1 -- Initial Load on Import (Optional)
# ---------------------------------------------------------------------------

_INIT_TOKEN_MAP_ON_IMPORT = os.getenv("INIT_TOKEN_MAP_ON_IMPORT", "1") == "1"
if _INIT_TOKEN_MAP_ON_IMPORT:
    try:
        initialize_token_symbol_map()
    except Exception:
        logger.debug("Deferred token symbol map initialization (expected if CSV not yet available)")