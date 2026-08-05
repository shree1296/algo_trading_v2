"""Fix market_state.py by completing the truncated content."""
from pathlib import Path

target = Path("backend_v2/layer1_market/market_state.py")

# Read current content
content = target.read_text(encoding="utf-8")

# Check if it's truncated (ends with "last_")
if content.rstrip().endswith("last_"):
    print("File is truncated. Completing...")
    
    # Remove the incomplete last line
    lines = content.splitlines(keepends=True)
    # Remove any incomplete last line
    while lines and lines[-1].rstrip().endswith("last_"):
        lines.pop()
    
    base = "".join(lines)
    
    # Append the rest of the file content
    rest = '''known_option_contract_quotes.json\"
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
        tmp = _LAST_KNOWN_QUOTES_PATH.with_suffix(".tmp")
        with MARKET_STATE_LOCK:
            d = dict(LAST_KNOWN_QUOTES)
        tmp.write_text(json.dumps(d, indent=2, default=str), encoding="utf-8")
        tmp.rename(_LAST_KNOWN_QUOTES_PATH)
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
        tmp = _LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH.with_suffix(".tmp")
        with MARKET_STATE_LOCK:
            d = dict(LAST_KNOWN_OPTION_CONTRACT_QUOTES)
        tmp.write_text(json.dumps(d, indent=2, default=str), encoding="utf-8")
        tmp.rename(_LAST_KNOWN_OPTION_CONTRACT_QUOTES_PATH)
    except OSError:
        logger.exception("Failed to persist LAST_KNOWN_OPTION_CONTRACT_QUOTES")


# ---------------------------------------------------------------------------
# Layer 1 — Live Quote Update (Core Pipeline)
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

    # ── Protect all shared-state writes under MARKET_STATE_LOCK ──────────
    with MARKET_STATE_LOCK:
        # 1. Store in LIVE_QUOTES keyed by symbol AND token
        LIVE_QUOTES[symbol] = payload
        if token is not None:
            LIVE_QUOTES[token] = payload

        # 2. Update LAST_KNOWN_QUOTES for index symbols
        if symbol in ("NIFTY", "BANKNIFTY", "INDIA VIX"):
            LAST_KNOWN_QUOTES[symbol] = dict(payload)

        # Map CSV trading symbol variants to expected display names
        if symbol == "NIFTY 50":
            LAST_KNOWN_QUOTES["NIFTY 50"] = dict(payload)
            LAST_KNOWN_QUOTES["NIFTY"] = dict(payload)
        if symbol == "NIFTY BANK":
            LAST_KNOWN_QUOTES["NIFTY BANK"] = dict(payload)
            LAST_KNOWN_QUOTES["BANKNIFTY"] = dict(payload)
        if symbol == "INDIA VIX":
            LAST_KNOWN_QUOTES["INDIA VIX"] = dict(payload)
            LAST_KNOWN_QUOTES["INDIA_VIX"] = dict(payload)

        # 3. Update LAST_KNOWN_OPTION_CONTRACT_QUOTES for option symbols
        ltp = payload.get("ltp", 0)
        if ltp and ltp > 0 and ("CE" in symbol or "PE" in symbol):
            LAST_KNOWN_OPTION_CONTRACT_QUOTES[symbol] = dict(payload)

    # 4. Trigger disk persistence (rate-limited internally) — outside lock
    #    Only persist the relevant cache based on symbol type.
    if symbol in ("NIFTY", "BANKNIFTY", "INDIA VIX", "NIFTY 50", "NIFTY BANK", "INDIA_VIX"):
        _save_last_known_quotes_to_disk()
    if ltp and ltp > 0 and ("CE" in symbol or "PE" in symbol):
        _save_last_known_option_contract_quotes_to_disk()

    return payload


# ---------------------------------------------------------------------------
# Layer 1 — Stale Quote Cleanup
# ---------------------------------------------------------------------------


def cleanup_stale_quotes(threshold_seconds: float = 60.0) -> int:
    """Remove entries from LIVE_QUOTES that haven't been updated recently.

    Preserves LAST_KNOWN_QUOTES and LAST_KNOWN_OPTION_CONTRACT_QUOTES entries
    (they are persistent fallbacks and must never be cleaned).

    Args:
        threshold_seconds: Max age in seconds before a quote is considered stale.

    Returns:
        Number of stale entries removed.
    """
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
# Layer 1 — Quote Dump (Debug / Inspection)
# ---------------------------------------------------------------------------


def dump_quotes() -> dict:
    """Return a snapshot of LIVE_QUOTES for debugging and inspection.

    Returns a dict copy so callers can inspect the cache without holding the lock.
    """
    with MARKET_STATE_LOCK:
        return {
            "count": len(LIVE_QUOTES),
            "keys": list(LIVE_QUOTES.keys()),
            "sample": {str(k): str(v) if isinstance(v, dict) else v for k, v in list(LIVE_QUOTES.items())[:10]},
        }


# ---------------------------------------------------------------------------
# Layer 1 — Token Symbol Map Initialization
# ---------------------------------------------------------------------------


def _load_instruments_csv() -> list[dict]:
    """Load instruments from the local CSV file.

    Returns a list of instrument dicts with keys: instrument_token, tradingsymbol, ...
    Returns empty list on any error.
    """
    instruments_path = Path(__file__).resolve().parents[2] / "data" / "instruments.csv"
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

    Maps instrument_token (int) -> tradingsymbol (str) for all entries.
    Called during application startup so that incoming ticks can be routed
    by token to the correct symbol.

    Returns:
        Number of entries loaded into the map.
    """
    instruments = _load_instruments_csv()
    count = 0

    with MARKET_STATE_LOCK:
        TOKEN_SYMBOL_MAP.clear()
        for inst in instruments:
            try:
                token = int(inst.get("instrument_token", 0))
                symbol = inst.get("tradingsymbol", "").strip()
                if token > 0 and symbol:
                    TOKEN_SYMBOL_MAP[token] = symbol
                    count += 1
            except (ValueError, TypeError):
                continue

    logger.info("Token symbol map initialized: %d entries", count)
    return count


# ---------------------------------------------------------------------------
# Layer 1 — Initial Load on Import (Optional)
# ---------------------------------------------------------------------------

_INIT_TOKEN_MAP_ON_IMPORT = os.getenv("INIT_TOKEN_MAP_ON_IMPORT", "1") == "1"
if _INIT_TOKEN_MAP_ON_IMPORT:
    try:
        initialize_token_symbol_map()
    except Exception:
        logger.debug("Deferred token symbol map initialization (expected if CSV not yet available)")
'''

    new_content = base + rest
    target.write_text(new_content, encoding="utf-8")
    new_lines = new_content.splitlines()
    print(f"File completed: {len(new_lines)} lines")
    
    # Verify key functions are present
    checks = [
        "def record_latency",
        "def get_latency_stats",
        "def load_last_known_quotes_from_disk",
        "def _save_last_known_quotes_to_disk",
        "def _save_last_known_option_contract_quotes_to_disk",
        "def update_live_quote",
        "def cleanup_stale_quotes",
        "def dump_quotes",
        "def initialize_token_symbol_map",
        "LAST_KNOWN_OPTION_CONTRACT_QUOTES: dict[str, dict] = {}",
    ]
    for check in checks:
        if check in new_content:
            print(f"  OK: {check}")
        else:
            print(f"  MISSING: {check}")
else:
    print(f"File has {len(content.splitlines())} lines, does not appear truncated")
