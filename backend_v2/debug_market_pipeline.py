#!/usr/bin/env python3
"""
debug_market_pipeline.py

Runtime diagnostic script for backend_v2 market data pipeline.
Collects evidence from the LIVE system WITHOUT modifying any code.

Usage:
    cd c:/Users/Romala/algo_trading_v2
    python -m backend_v2.debug_market_pipeline

Requirements:
    The application must be running (Uvicorn/FastAPI).
    This script probes in-memory state via direct module introspection.

Output:
    Prints structured diagnostic report to stdout.
    Saves JSON snapshot to backend_v2/debug_reports/pipeline_snapshot.json

SECTIONS:
    1. Environment & Configuration
    2. Session & Auth
    3. KiteTicker / WebSocket
    4. Callback Registration
    5. Token Symbol Map
    6. Subscription Manager
    7. LIVE_QUOTES Cache
    8. Tick Statistics
    9. update_live_quote()
    10. Event Bus
    11. Analytics / Option Chain
    12. Dashboard API Probe
    13. Singleton Identity Verification
"""

import json
import logging
import os
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock

# =========================================================================
# CONFIG
# =========================================================================

OUTPUT_DIR = Path(__file__).resolve().parent / "debug_reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
SNAPSHOT_FILE = OUTPUT_DIR / "pipeline_snapshot.json"
REPORT_FILE = OUTPUT_DIR / "pipeline_report.txt"

logging.basicConfig(
    level=logging.WARNING,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stderr,
)
logger = logging.getLogger("debug_pipeline")

# =========================================================================
# SECTION 0 — Helpers
# =========================================================================

_section_separator = "=" * 100
_subsection_separator = "-" * 80


def _section(num: int, title: str) -> None:
    print(f"\n{_section_separator}")
    print(f"  SECTION {num}: {title}")
    print(_section_separator)


def _subsection(title: str) -> None:
    print(f"\n{_subsection_separator}")
    print(f"  {title}")
    print(_subsection_separator)


def _ok(msg: str) -> None:
    print(f"  ✅  {msg}")


def _warn(msg: str) -> None:
    print(f"  ⚠️  {msg}")


def _fail(msg: str) -> None:
    print(f"  ❌  {msg}")


def _info(msg: str) -> None:
    print(f"  ℹ️   {msg}")


def _val(name: str, value, indent: int = 4) -> None:
    print(f"{' ' * indent}{name}: {value}")


def _safe_get(obj, attr, default="<NOT_SET>"):
    """Safely get an attribute from an object without raising."""
    try:
        return getattr(obj, attr, default)
    except Exception:
        return f"<ERROR: {traceback.format_exc()[:100]}>"


def _try_import(mod_path: str, attr: str = None):
    """Try importing a module and optionally an attribute."""
    try:
        mod = __import__(mod_path, fromlist=[attr] if attr else [])
        if attr:
            return getattr(mod, attr, f"<NO_ATTR:{attr}>")
        return mod
    except Exception as e:
        return f"<IMPORT_ERROR: {e}>"


def _collect_singleton_ids():
    """Collect memory addresses of all global singletons across modules."""
    results = {}

    targets = [
        # (module_path, singleton_name, label)
        ("backend_v2.layer1_market.market_state", "LIVE_QUOTES", "market_state.LIVE_QUOTES"),
        ("backend_v2.layer1_market.market_state", "TOKEN_SYMBOL_MAP", "market_state.TOKEN_SYMBOL_MAP"),
        ("backend_v2.layer1_market.market_state", "MARKET_STATE_LOCK", "market_state.MARKET_STATE_LOCK"),
        ("backend_v2.core.event_bus", "event_bus", "event_bus.event_bus"),
        ("backend_v2.layer1_market.market_feed", "websocket_manager", "market_feed.websocket_manager"),
        ("backend_v2.layer1_market.market_feed", "LIVE_QUOTES", "market_feed.LIVE_QUOTES"),
        ("backend_v2.layer1_market.market_feed", "TOKEN_SYMBOL_MAP", "market_feed.TOKEN_SYMBOL_MAP"),
        ("backend_v2.layer1_market.market_feed", "update_live_quote", "market_feed.update_live_quote"),
        ("backend_v2.layer1_market.market_cache", "LIVE_QUOTES", "market_cache.LIVE_QUOTES"),
        ("backend_v2.layer1_market.market_cache", "market_cache", "market_cache.market_cache"),
        ("backend_v2.layer1_market.subscription_manager", "LIVE_QUOTES", "subscription_manager.LIVE_QUOTES"),
        ("backend_v2.layer1_market.subscription_manager", "event_bus", "subscription_manager.event_bus"),
        ("backend_v2.layer1_market.market_state", "update_live_quote", "market_state.update_live_quote"),
        ("backend_v2.layer1_market.tick_normalizer", "TickNormalizer", "tick_normalizer.TickNormalizer"),
        ("backend_v2.api.dashboard_router", "MARKET_STATE_QUOTES", "dashboard_router.MARKET_STATE_QUOTES"),
        ("backend_v2.api.dashboard_router", "MARKET_STATE_LOCK", "dashboard_router.MARKET_STATE_LOCK"),
        ("backend_v2.layer3_optionchain.analytics_service", "LIVE_QUOTES", "analytics_service.LIVE_QUOTES"),
        ("backend_v2.layer3_optionchain.analytics_service", "MARKET_STATE_LOCK", "analytics_service.MARKET_STATE_LOCK"),
        ("backend_v2.layer3_optionchain.analytics_service", "event_bus", "analytics_service.event_bus"),
        ("backend_v2.layer3_optionchain.option_chain_manager", "event_bus", "option_chain_manager.event_bus"),
        ("backend_v2.layer3_optionchain.option_chain_manager", "AnalyticsService", "option_chain_manager.AnalyticsService"),
    ]

    for mod_path, attr, label in targets:
        try:
            mod = __import__(mod_path, fromlist=[attr])
            obj = getattr(mod, attr, None)
            if obj is not None:
                results[label] = id(obj)
            else:
                results[label] = "<NOT_FOUND>"
        except Exception as e:
            results[label] = f"<ERROR: {e}>"

    return results


# =========================================================================
# SECTION 1 — Environment & Configuration
# =========================================================================


def _section_1_environment():
    _section(1, "Environment & Configuration")
    
    _info(f"Python version: {sys.version}")
    _info(f"Working directory: {os.getcwd()}")
    _info(f"PID: {os.getpid()}")
    _info(f"Timestamp (UTC): {datetime.now(timezone.utc).isoformat()}")

    # Load config
    try:
        from backend_v2.config import settings
        _info("Settings loaded from backend_v2.config")
        _val("KITE_API_KEY", f"{settings.KITE_API_KEY[:6]}...{settings.KITE_API_KEY[-4:]}" if settings.KITE_API_KEY else None)
        _val("KITE_API_SECRET", f"{settings.KITE_API_SECRET[:4]}..." if settings.KITE_API_SECRET else None)
        _val("MARKET_MODE", settings.MARKET_MODE)
    except Exception as e:
        _fail(f"Cannot load settings: {e}")

    # Check .env
    env_path = Path(__file__).resolve().parent / ".env"
    _val(".env exists", env_path.exists())

    # Check environment variables
    for var in ["KITE_API_KEY", "KITE_API_SECRET", "MARKET_MODE"]:
        val = os.getenv(var)
        if val:
            _ok(f"{var} = {'*' * len(val)}" if var != "MARKET_MODE" else f"{var} = {val}")
        else:
            _warn(f"{var} is NOT SET")


# =========================================================================
# SECTION 2 — Session & Auth
# =========================================================================


def _section_2_session():
    _section(2, "Session & Auth")

    try:
        from backend_v2.broker.zerodha.session_manager import SessionManager as SM
        _ok("SessionManager imported")
        
        valid = SM.is_session_valid()
        _val("Session valid", valid)
        
        token = SM.get_access_token()
        if token:
            _ok(f"Access token present: {token[:8]}...{token[-4:]}")
        else:
            _fail("Access token is None/empty")
        
        expiry_info = SM.get_expiry_info()
        _val("Expiry info", json.dumps(expiry_info, indent=2) if isinstance(expiry_info, dict) else expiry_info)
        
        user_id = SM.get_user_id()
        _val("User ID", user_id)
        
        session_data = SM.load_session()
        if session_data:
            _val("Session file keys", list(session_data.keys()))
        else:
            _warn("Session file could not be loaded")
            
    except Exception as e:
        _fail(f"Session manager error: {e}")
        traceback.print_exc()

    # Try profile API
    try:
        from backend_v2.broker.zerodha.kite_client import KiteClient
        kc = KiteClient()
        profile = kc.profile()
        _ok(f"Profile API call succeeded: user_name={profile.get('user_name', profile.get('user_id', '<UNKNOWN>'))}")
    except Exception as e:
        _warn(f"Profile API call failed (expected if not authenticated): {e}")

    # Try margins API
    try:
        from backend_v2.broker.zerodha.kite_client import KiteClient
        kc = KiteClient()
        margins = kc.margins()
        _ok(f"Margins API call succeeded: {type(margins).__name__}")
    except Exception as e:
        _warn(f"Margins API call failed: {e}")


# =========================================================================
# SECTION 3 — KiteTicker / WebSocket Manager
# =========================================================================


def _section_3_kite_ticker():
    _section(3, "KiteTicker / WebSocket Manager")

    try:
        from backend_v2.layer1_market.market_feed import websocket_manager as wsm, WebsocketManager
        _ok(f"WebSocket Manager imported: id={id(wsm)}, type={type(wsm).__name__}")
        
        health = wsm.health_check()
        _val("Health", json.dumps(health, indent=2, default=str))
        
        _val("running", wsm.running)
        _val("_ticks_received", wsm._ticks_received)
        _val("_retry_count", wsm._retry_count)
        _val("_reconnect_count", wsm._reconnect_count)
        _val("_connection_state", wsm._get_connection_state().value if hasattr(wsm, '_get_connection_state') else "N/A")
        _val("_last_tick_time", wsm._last_tick_time)
        
        # Detect if start() was called
        _val("_stop_event.is_set()", wsm._stop_event.is_set())
        
        # Health monitor thread
        hm_thread = getattr(wsm, '_health_monitor_thread', None)
        if hm_thread and hm_thread.is_alive():
            _ok(f"Health monitor thread alive: name={hm_thread.name}, ident={hm_thread.ident}")
        else:
            _warn("Health monitor thread is NOT alive or not created")
        
        # Reconnect worker thread
        rw_thread = getattr(wsm, '_reconnect_worker_thread', None)
        if rw_thread and rw_thread.is_alive():
            _info(f"Reconnect worker thread alive: name={rw_thread.name}, ident={rw_thread.ident}")
        else:
            _info("Reconnect worker thread NOT alive (expected if stable)")
        
        # Ticker object
        ticker = getattr(wsm, 'ticker', None)
        if ticker is not None:
            _ok(f"KiteTicker object: {type(ticker).__name__}, id={id(ticker)}")
            # Check if callbacks are assigned
            for cb_name in ['on_ticks', 'on_connect', 'on_error', 'on_close']:
                cb = getattr(ticker, cb_name, None)
                if cb is not None:
                    _ok(f"Callback {cb_name} is ASSIGNED: {cb.__name__ if hasattr(cb, '__name__') else type(cb).__name__}")
                else:
                    _fail(f"Callback {cb_name} is NOT assigned!")
        else:
            _fail("KiteTicker object is None — was _create_ticker() called?")
        
        # Connection state machine
        _val("subscriptions count", len(getattr(wsm, 'subscriptions', set())))
        _val("buffered subscriptions count", len(getattr(wsm, '_buffered_subscriptions', set())))

    except ImportError as e:
        _fail(f"Cannot import websocket_manager: {e}")
    except Exception as e:
        _fail(f"WebSocket inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 4 — Callback Registration Verification
# =========================================================================


def _section_4_callbacks():
    _section(4, "Callback Registration")

    try:
        from backend_v2.layer1_market.market_feed import websocket_manager as wsm
        
        ticker = getattr(wsm, 'ticker', None)
        if ticker is None:
            _fail("No KiteTicker — cannot verify callbacks")
            return
        
        _subsection("KiteTicker callbacks as attributes")
        for cb_name in ['on_ticks', 'on_connect', 'on_close', 'on_error']:
            cb = getattr(ticker, cb_name, None)
            if cb is None:
                _fail(f"{cb_name}: NOT ASSIGNED")
            else:
                try:
                    cb_name_str = getattr(cb, '__name__', str(cb))
                    cb_module = getattr(cb, '__module__', '<unknown>')
                    _ok(f"{cb_name}: {cb_name_str} (module={cb_module})")
                except Exception:
                    _ok(f"{cb_name}: assigned (repr={repr(cb)[:100]})")
        
        _subsection("Wireshark: who receives TICK_UPDATE_EVENT?")
        from backend_v2.core.event_bus import event_bus
        tick_subscribers = event_bus.subscribers.get("TICK_UPDATE_EVENT", [])
        _val("TICK_UPDATE_EVENT subscribers", len(tick_subscribers))
        for i, cb in enumerate(tick_subscribers):
            try:
                _info(f"  [{i}] {getattr(cb, '__name__', str(cb))} defined at {getattr(cb, '__module__', '<unknown>')}")
            except Exception:
                _info(f"  [{i}] {repr(cb)[:120]}")
        
    except Exception as e:
        _fail(f"Callback verification error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 5 — Token Symbol Map
# =========================================================================


def _section_5_token_map():
    _section(5, "Token Symbol Map (TOKEN_SYMBOL_MAP)")

    try:
        from backend_v2.layer1_market.market_state import TOKEN_SYMBOL_MAP, MARKET_STATE_LOCK
        
        with MARKET_STATE_LOCK:
            map_size = len(TOKEN_SYMBOL_MAP)
            map_id = id(TOKEN_SYMBOL_MAP)
            
        _val("id(TOKEN_SYMBOL_MAP)", map_id)
        _val("Entries", map_size)
        
        if map_size == 0:
            _fail("TOKEN_SYMBOL_MAP is EMPTY — all ticks will be dropped!")
            return
        
        # Check mandatory index tokens
        index_tokens = {256265: "NIFTY", 260105: "BANKNIFTY", 264969: "INDIA VIX"}
        with MARKET_STATE_LOCK:
            for token, expected_symbol in index_tokens.items():
                actual = TOKEN_SYMBOL_MAP.get(token)
                if actual == expected_symbol:
                    _ok(f"Token {token} → '{actual}' (correct)")
                elif actual is None:
                    _fail(f"Token {token} → NOT FOUND in TOKEN_SYMBOL_MAP!")
                else:
                    _warn(f"Token {token} → '{actual}' (expected '{expected_symbol}')")
        
        # Sample a few option tokens (actual NFO entries)
        with MARKET_STATE_LOCK:
            option_entries = [(k, v) for k, v in list(TOKEN_SYMBOL_MAP.items())[:20] if k not in index_tokens]
        
        _val("Sample option tokens (first 20)", len(option_entries))
        for k, v in option_entries[:5]:
            _info(f"  {k}: {v}")
        
        # Check for stale/corrupt mappings
        with MARKET_STATE_LOCK:
            non_str_values = [(k, v) for k, v in TOKEN_SYMBOL_MAP.items() if not isinstance(v, str)]
        if non_str_values:
            _warn(f"TOKEN_SYMBOL_MAP has {len(non_str_values)} non-string values (first: {non_str_values[:3]})")
        else:
            _ok("All values are strings (correct)")
        
        # Count how many tokens have trading symbol starting with NIFTY/BANKNIFTY
        with MARKET_STATE_LOCK:
            nifty_opts = sum(1 for v in TOKEN_SYMBOL_MAP.values() if isinstance(v, str) and v.startswith("NIFTY"))
            banknifty_opts = sum(1 for v in TOKEN_SYMBOL_MAP.values() if isinstance(v, str) and v.startswith("BANKNIFTY"))
        _val("NIFTY option tokens", nifty_opts)
        _val("BANKNIFTY option tokens", banknifty_opts)
        
    except Exception as e:
        _fail(f"Token map inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 6 — Subscription Manager
# =========================================================================


def _section_6_subscription_manager():
    _section(6, "Subscription Manager")

    try:
        from backend_v2.layer1_market.subscription_manager import DynamicSubscriptionManager
        from backend_v2.core.dependency_container import DependencyContainer
        
        dc = DependencyContainer()
        sm = dc.resolve("subscription_manager")
        
        if sm is None:
            _fail("subscription_manager NOT in DependencyContainer")
            # Try direct import
            from backend_v2.layer1_market.market_feed import websocket_manager as wsm
            _info(f"Trying to create DynamicSubscriptionManager from imported websocket_manager (id={id(wsm)})")
            sm = DynamicSubscriptionManager(wsm)
        
        _val("id(subscription_manager)", id(sm))
        _val("is_running", getattr(sm, '_running', 'N/A'))
        _val("managed_tokens count", len(getattr(sm, 'managed_tokens', set())))
        _val("last_atm_strikes", getattr(sm, 'last_atm_strikes', {}))
        _val("_last_spot_prices", getattr(sm, '_last_spot_prices', {}))
        
        if hasattr(sm, 'indices'):
            _val("indices", sm.indices)
        
        # Check ws_manager
        ws_mgr = getattr(sm, 'ws_manager', None)
        if ws_mgr:
            _val("ws_manager type", type(ws_mgr).__name__)
        else:
            _fail("ws_manager is None!")
        
        # Compute what tokens the manager thinks are needed
        try:
            required = sm._compute_required_tokens()
            _val("_compute_required_tokens() result count", len(required))
            if required:
                _info(f"Sample required tokens: {list(required)[:5]}")
        except Exception as e:
            _warn(f"_compute_required_tokens() failed: {e}")
        
        # Check subscriptions from ws_manager
        if ws_mgr:
            _val("ws_manager.subscriptions count", len(getattr(ws_mgr, 'subscriptions', set())))
            _val("ws_manager._buffered_subscriptions count", len(getattr(ws_mgr, '_buffered_subscriptions', set())))
        
        # Check monitor task/thread
        _val("_monitor_task", getattr(sm, '_monitor_task', None))
        mt = getattr(sm, '_monitor_thread', None)
        if mt and mt.is_alive():
            _ok(f"Monitor thread alive: name={mt.name}")
        else:
            _warn("Monitor thread NOT alive or None")
        
        # Event bus subscription
        from backend_v2.core.event_bus import event_bus
        tick_subscribers = event_bus.subscribers.get("TICK_UPDATE_EVENT", [])
        sm_handlers = [cb for cb in tick_subscribers if 'subscription_manager' in str(getattr(cb, '__module__', ''))]
        _val("Subscription Manager TICK_UPDATE_EVENT handlers", len(sm_handlers))
        
    except Exception as e:
        _fail(f"Subscription manager inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 7 — LIVE_QUOTES Cache
# =========================================================================


def _section_7_live_quotes():
    _section(7, "LIVE_QUOTES Cache")

    try:
        from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
        
        with MARKET_STATE_LOCK:
            count = len(LIVE_QUOTES)
            all_keys = list(LIVE_QUOTES.keys())
            snapshot = dict(LIVE_QUOTES)
            quotes_id = id(LIVE_QUOTES)
        
        _val("id(LIVE_QUOTES)", quotes_id)
        _val("Total entries", count)
        
        if count == 0:
            _fail("LIVE_QUOTES is EMPTY — no market data flowing!")
            return
        
        # Check index quotes
        index_keys = ["NIFTY", "BANKNIFTY", "INDIA VIX"]
        index_tokens = [256265, 260105, 264969]
        
        for key in index_keys + [str(t) for t in index_tokens] + index_tokens:
            with MARKET_STATE_LOCK:
                val = LIVE_QUOTES.get(key)
            if val is not None:
                ltp = val.get("ltp") if isinstance(val, dict) else val
                _ok(f"Index '{key}' found — ltp={ltp}")
            else:
                _fail(f"Index '{key}' NOT FOUND in LIVE_QUOTES")
        
        with MARKET_STATE_LOCK:
            nifty_raw = LIVE_QUOTES.get("NIFTY", {})
        if nifty_raw:
            _val("NIFTY quote keys", list(nifty_raw.keys()) if isinstance(nifty_raw, dict) else "non-dict")
            _val("NIFTY ltp", nifty_raw.get("ltp"))
            _val("NIFTY timestamp", nifty_raw.get("timestamp"))
        
        # Check option entries
        with MARKET_STATE_LOCK:
            option_keys = [k for k in LIVE_QUOTES.keys() if isinstance(k, int) or (isinstance(k, str) and any(k.startswith(p) for p in ['NIFTY', 'BANKNIFTY', '256', '260']))]
            option_count = len(option_keys)
        
        _val("Option-like entries", option_count)
        
        if option_count > 0:
            # Get timestamps for freshness check
            timestamps = []
            with MARKET_STATE_LOCK:
                for k in option_keys[:50]:
                    v = LIVE_QUOTES.get(k)
                    if isinstance(v, dict):
                        ts = v.get("timestamp") or v.get("received_timestamp")
                        if ts:
                            timestamps.append((k, ts))
            if timestamps:
                timestamps.sort(key=lambda x: x[1])
                _info(f"Oldest quote: {timestamps[0]}")
                _info(f"Newest quote: {timestamps[-1]}")
                
                # Check staleness
                now = time.time()
                fresh_count = sum(1 for _, ts in timestamps if isinstance(ts, (int, float)) and now - ts < 60)
                _val("Quotes < 60s old", fresh_count)
                _val("Quotes >= 60s old (stale)", len(timestamps) - fresh_count)
        
        # All unique keys for diagnosis
        with MARKET_STATE_LOCK:
            numeric_keys = [k for k in LIVE_QUOTES.keys() if isinstance(k, int)]
            str_keys = [k for k in LIVE_QUOTES.keys() if isinstance(k, str)]
        _val("Numeric (token) keys", len(numeric_keys))
        _val("String (symbol) keys", len(str_keys))
        
        # Sample entries
        with MARKET_STATE_LOCK:
            sample_entries = [(k, LIVE_QUOTES[k]) for k in list(LIVE_QUOTES.keys())[:5]]
        _val("Sample entries (first 5)", [(k, dict(v) if isinstance(v, dict) else v) for k, v in sample_entries])
        
    except Exception as e:
        _fail(f"LIVE_QUOTES inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 8 — Tick Statistics
# =========================================================================


def _section_8_tick_statistics():
    _section(8, "Tick Statistics")

    try:
        from backend_v2.layer1_market.market_feed import websocket_manager as wsm
        from backend_v2.layer1_market.market_state import _INVALID_TICK_COUNTERS, MARKET_STATE_LOCK
        
        _val("WebSocket ticks_received", wsm._ticks_received)
        _val("WebSocket retry_count", wsm._retry_count)
        _val("WebSocket last_tick_time", wsm._last_tick_time)
        
        if wsm._last_tick_time:
            seconds_since_last_tick = time.time() - wsm._last_tick_time
            _val("Seconds since last tick", round(seconds_since_last_tick, 2))
            if seconds_since_last_tick > 60:
                _fail(f"No ticks for {seconds_since_last_tick:.0f}s — data flow may be stalled!")
            else:
                _ok("Ticks arriving within last 60s")
        
        # Invalid tick counters
        with MARKET_STATE_LOCK:
            counters = dict(_INVALID_TICK_COUNTERS)
        
        _val("Total tick attempts", counters.get("total_tick_count", "N/A"))
        _val("Invalid ticks", counters.get("invalid_tick_count", "N/A"))
        _val("Invalid ltp", counters.get("invalid_ltp_count", "N/A"))
        _val("Invalid symbol", counters.get("invalid_symbol_count", "N/A"))
        _val("Invalid token", counters.get("invalid_token_count", "N/A"))
        
        total = counters.get("total_tick_count", 0)
        invalid = counters.get("invalid_tick_count", 0)
        if total > 0:
            ratio = invalid / total * 100
            _val("Invalid ratio", f"{ratio:.1f}%")
            if ratio > 30:
                _fail(f"Abnormally high invalid tick rate: {ratio:.1f}%")
            else:
                _ok(f"Invalid tick ratio: {ratio:.1f}%")
        
        # Tick rate
        if wsm._ticks_received > 0 and wsm._last_tick_time:
            uptime = time.time() - (wsm._last_tick_time - 60)
            rate = wsm._ticks_received / max(uptime, 1)
            _val("Ticks/sec (approx)", round(rate, 1))
        
    except Exception as e:
        _fail(f"Tick statistics error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 9 — update_live_quote()
# =========================================================================


def _section_9_update_live_quote():
    _section(9, "update_live_quote()")

    try:
        from backend_v2.layer1_market.market_state import (
            update_live_quote,
            validate_tick,
            _INVALID_TICK_COUNTERS,
            _INVALID_TICK_LAST_LOG_TS,
            MARKET_STATE_LOCK,
        )
        
        _val("update_live_quote imported", id(update_live_quote))
        
        # Test validation with a sample tick
        sample_valid = {
            "ltp": 25000.5,
            "volume": 1000,
            "oi": 50000,
            "change_oi": 100,
            "timestamp": time.time(),
            "event_timestamp": time.time(),
            "received_timestamp": time.time(),
        }
        is_valid, reason = validate_tick(sample_valid)
        _val("validate_tick() on valid sample", f"valid={is_valid}, reason={reason}")
        
        sample_invalid = {"ltp": 0, "timestamp": time.time()}
        is_valid2, reason2 = validate_tick(sample_invalid)
        _val("validate_tick() on zero-ltp sample", f"valid={is_valid2}, reason={reason2}")
        
        # Check if update_live_quote is rejecting
        with MARKET_STATE_LOCK:
            last_log = _INVALID_TICK_LAST_LOG_TS
        if last_log:
            seconds_since_reject = time.time() - last_log
            _val("Seconds since last rejection log", round(seconds_since_reject, 2))
        
        # Test direct call to update_live_quote
        result = update_live_quote("_DEBUG_TEST", sample_valid, token=999999999)
        if result is not None:
            _ok("update_live_quote() accepted valid test tick")
            # Clean up
            from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
            with MARKET_STATE_LOCK:
                LIVE_QUOTES.pop("_DEBUG_TEST", None)
                LIVE_QUOTES.pop(999999999, None)
        else:
            _warn("update_live_quote() rejected valid test tick")
        
    except Exception as e:
        _fail(f"update_live_quote inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 10 — Event Bus
# =========================================================================


def _section_10_event_bus():
    _section(10, "Event Bus")

    try:
        from backend_v2.core.event_bus import event_bus
        
        health = event_bus.health_check()
        _val("Health", json.dumps(health, indent=2, default=str))
        
        _val("Event types subscribed", list(event_bus.subscribers.keys()))
        
        for evt_type, callbacks in event_bus.subscribers.items():
            _info(f"[{evt_type}] {len(callbacks)} callback(s):")
            for cb in callbacks:
                try:
                    _info(f"    -> {getattr(cb, '__name__', str(cb))} ({getattr(cb, '__module__', '?')})")
                except Exception:
                    _info(f"    -> {repr(cb)[:100]}")
        
        # Check event routing
        _val("processed_events", event_bus._processed_events)
        _val("dropped_events", event_bus._dropped_events)
        _val("last_published_event", event_bus._last_published_event)
        _val("last_published_timestamp", event_bus._last_published_timestamp)
        
        # Check if loop is set
        loop = event_bus.get_loop()
        _val("EventBus loop", loop)
        if loop and loop.is_running():
            _ok("EventBus loop is running")
        else:
            _warn("EventBus loop is NOT running or not set")
        
    except Exception as e:
        _fail(f"EventBus inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 11 — Analytics / Option Chain
# =========================================================================


def _section_11_analytics():
    _section(11, "Analytics / Option Chain")

    try:
        from backend_v2.layer3_optionchain.option_chain_manager import OptionChainManager
        from backend_v2.core.dependency_container import DependencyContainer
        
        dc = DependencyContainer()
        ocm = dc.resolve("option_chain_manager")
        
        if ocm is None:
            _fail("option_chain_manager NOT in DependencyContainer")
            return
        
        _val("id(option_chain_manager)", id(ocm))
        
        # Check analytics service
        analytics = getattr(ocm, 'analytics_service', None)
        if analytics is None:
            _fail("analytics_service is None!")
            return
        
        _val("id(analytics_service)", id(analytics))
        _val("option_chain_cache keys", list(getattr(analytics, 'option_chain_cache', {}).keys()))
        _val("chain_analytics_cache keys", list(getattr(analytics, 'chain_analytics_cache', {}).keys()))
        
        # Check PCR / Max Pain / Cache
        for symbol in ["NIFTY", "BANKNIFTY"]:
            cache_entry = analytics.option_chain_cache.get(symbol)
            if cache_entry:
                _ok(f"Option chain cache entry for {symbol}: keys={list(cache_entry.keys())[:10]}")
                pcr = cache_entry.get("pcr")
                max_pain = cache_entry.get("max_pain")
                spot = cache_entry.get("spot")
                chain = cache_entry.get("chain", [])
                _val(f"{symbol} PCR", pcr)
                _val(f"{symbol} Max Pain", max_pain)
                _val(f"{symbol} Spot", spot)
                _val(f"{symbol} Chain rows", len(chain) if chain else 0)
                if chain:
                    sample = chain[0] if len(chain) > 0 else {}
                    _info(f"Sample chain row: {sample}")
            else:
                _warn(f"No option chain cache entry for {symbol}")
        
        # Check analytics cache
        for symbol in ["NIFTY", "BANKNIFTY"]:
            ac = analytics.chain_analytics_cache.get(symbol)
            if ac:
                _ok(f"Analytics cache for {symbol}: {json.dumps(ac, default=str)[:200]}")
            else:
                _warn(f"No analytics cache for {symbol}")
        
        # Check latest_snapshot
        ls = getattr(analytics, 'latest_snapshot', None)
        if ls:
            _ok(f"latest_snapshot keys: {list(ls.keys())[:10]}")
        else:
            _warn("latest_snapshot is None")
        
        # Check expiry cache
        _val("expiry_cache", getattr(analytics, 'expiry_cache', {}))
        
        # Check that OptionChainManager is subscribed to events
        from backend_v2.core.event_bus import event_bus
        tick_handlers = event_bus.subscribers.get("TICK_UPDATE_EVENT", [])
        ocm_handlers = [cb for cb in tick_handlers if hasattr(cb, '__self__') and isinstance(getattr(cb, '__self__', None), OptionChainManager)]
        _val("OCM TICK_UPDATE_EVENT handlers", len(ocm_handlers))
        
        # Test _build_chain_from_live_quotes
        try:
            chain = analytics._build_chain_from_live_quotes("NIFTY")
            _val("NIFTY chain from live quotes", f"{len(chain)} rows" if chain else "EMPTY!")
            if chain:
                sample = chain[0]
                _info(f"First row: {json.dumps(sample, default=str)[:200]}")
            else:
                _fail("_build_chain_from_live_quotes returned empty chain for NIFTY")
        except Exception as e:
            _warn(f"_build_chain_from_live_quotes(NIFTY) failed: {e}")
        
    except Exception as e:
        _fail(f"Analytics inspection error: {e}")
        traceback.print_exc()


# =========================================================================
# SECTION 12 — Dashboard API Probe
# =========================================================================


def _section_12_dashboard_probe():
    _section(12, "Dashboard API Probe")

    try:
        import httpx
        
        base_url = "http://127.0.0.1:8099"
        
        _subsection("GET /api/v1/dashboard/header")
        try:
            resp = httpx.get(f"{base_url}/api/v1/dashboard/header", timeout=5)
            _val("Status", resp.status_code)
            if resp.status_code == 200:
                data = resp.json()
                _val("nifty", data.get("nifty"))
                _val("bankNifty", data.get("bankNifty"))
                _val("indiaVix", data.get("indiaVix"))
                _val("marketStatus", data.get("marketStatus"))
                _val("capital", data.get("capital"))
                _val("dailyPnL", data.get("dailyPnL"))
                _val("data_status", data.get("data_status"))
                _val("brokerStatus", data.get("brokerStatus"))
                _val("latencyMs", data.get("latencyMs"))
            else:
                _fail(f"Dashboard header returned {resp.status_code}")
        except Exception as e:
            _warn(f"Cannot reach /api/v1/dashboard/header: {e}")
        
        _subsection("GET /api/v1/dashboard/analytics")
        try:
            resp = httpx.get(f"{base_url}/api/v1/dashboard/analytics", timeout=5)
            _val("Status", resp.status_code)
            if resp.status_code == 200:
                data = resp.json()
                _info(f"Response: {json.dumps(data, default=str)[:500]}")
            else:
                _fail(f"Dashboard analytics returned {resp.status_code}")
        except Exception as e:
            _warn(f"Cannot reach /api/v1/dashboard/analytics: {e}")
        
        _subsection("GET /api/v1/option-chain/analytics")
        try:
            resp = httpx.get(f"{base_url}/api/v1/option-chain/analytics", timeout=5)
            _val("Status", resp.status_code)
            if resp.status_code == 200:
                data = resp.json()
                nifty = data.get("nifty", {})
                bnifty = data.get("banknifty", {})
                _val("NIFTY PCR", nifty.get("pcr"))
                _val("NIFTY Max Pain", nifty.get("max_pain"))
                _val("NIFTY Spot", nifty.get("spot"))
                _val("NIFTY Chain fresh", nifty.get("chain_fresh"))
                _val("BANKNIFTY PCR", bnifty.get("pcr"))
                _val("BANKNIFTY Max Pain", bnifty.get("max_pain"))
            else:
                _fail(f"Option-chain analytics returned {resp.status_code}")
        except Exception as e:
            _warn(f"Cannot reach /api/v1/option-chain/analytics: {e}")
        
        _subsection("GET /api/v1/broker/connection-status")
        try:
            resp = httpx.get(f"{base_url}/api/v1/broker/connection-status", timeout=5)
            _val("Status", resp.status_code)
            if resp.status_code == 200:
                data = resp.json()
                broker = data.get("broker", {})
                session = data.get("session", {})
                _val("broker.connected", broker.get("connected"))
                _val("broker.status", broker.get("status"))
                _val("session.valid", session.get("valid"))
            else:
                _fail(f"Broker status returned {resp.status_code}")
        except Exception as e:
            _warn(f"Cannot reach /api/v1/broker/connection-status: {e}")
        
        _subsection("GET /health")
        try:
            resp = httpx.get(f"{base_url}/health", timeout=5)
            _val("Status", resp.status_code)
            if resp.status_code == 200:
                data = resp.json()
                _info(f"Health: {json.dumps(data, default=str)[:300]}")
            else:
                _fail(f"Health returned {resp.status_code}")
        except Exception as e:
            _warn(f"Cannot reach /health: {e}")
        
    except ImportError:
        _warn("httpx not installed — skipping API probes")
    except Exception as e:
        _warn(f"Dashboard probe error: {e}")


# =========================================================================
# SECTION 13 — Singleton Identity Verification
# =========================================================================


def _section_13_singletons():
    _section(13, "Singleton Identity Verification")

    _info("Checking that all modules reference the SAME singleton instances")

    ids = _collect_singleton_ids()
    
    _subsection("Singleton IDs across modules")
    for label, obj_id in sorted(ids.items()):
        _val(label, obj_id)
    
    # Group by value to find duplicates/mismatches
    from collections import Counter
    value_counts = Counter(ids.values())
    
    _subsection("Singleton Consistency Check")
    for obj_id, count in value_counts.most_common():
        items = [label for label, lid in ids.items() if lid == obj_id]
        if count > 1 and len(items) > 1:
            _ok(f"id={obj_id} appears {count}x — SINGLETON INTACT across: {items[:3]}...")
        elif count == 1:
            _warn(f"id={obj_id} appears only ONCE — possible instance duplication: {items}")
    
    # Check LIVE_QUOTES consistency
    live_quotes_ids = {k: v for k, v in ids.items() if 'LIVE_QUOTES' in k}
    if len(set(live_quotes_ids.values())) > 1:
        _fail("LIVE_QUOTES has DIFFERENT ids across modules — DUPLICATE INSTANCES!")
        for label, lid in live_quotes_ids.items():
            _fail(f"  {label}: id={lid}")
    else:
        _ok("LIVE_QUOTES is same instance across all importing modules")
    
    # Check TOKEN_SYMBOL_MAP consistency
    tsm_ids = {k: v for k, v in ids.items() if 'TOKEN_SYMBOL_MAP' in k}
    if len(set(tsm_ids.values())) > 1:
        _fail("TOKEN_SYMBOL_MAP has DIFFERENT ids — DUPLICATE INSTANCES!")
    else:
        _ok("TOKEN_SYMBOL_MAP is same instance across modules")
    
    # Check event_bus consistency
    eb_ids = {k: v for k, v in ids.items() if 'event_bus' in k}
    if len(set(eb_ids.values())) > 1:
        _fail("event_bus has DIFFERENT ids — DUPLICATE INSTANCES!")
    else:
        _ok("event_bus is same instance across modules")
    
    # Check update_live_quote consistency
    ulq_ids = {k: v for k, v in ids.items() if 'update_live_quote' in k}
    if len(set(ulq_ids.values())) > 1:
        _warn("update_live_quote has DIFFERENT ids across modules")
    else:
        _ok("update_live_quote is same function across modules")


# =========================================================================
# MAIN
# =========================================================================


def save_snapshot():
    """Collect and save a JSON snapshot of key diagnostic data."""
    snapshot = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pid": os.getpid(),
        "python_version": sys.version,
    }
    
    try:
        from backend_v2.layer1_market.market_state import (
            LIVE_QUOTES, TOKEN_SYMBOL_MAP, MARKET_STATE_LOCK,
            _INVALID_TICK_COUNTERS,
        )
        from backend_v2.core.event_bus import event_bus
        
        with MARKET_STATE_LOCK:
            snapshot["live_quotes_count"] = len(LIVE_QUOTES)
            snapshot["token_symbol_map_count"] = len(TOKEN_SYMBOL_MAP)
            snapshot["live_quotes_id"] = id(LIVE_QUOTES)
            snapshot["token_symbol_map_id"] = id(TOKEN_SYMBOL_MAP)
            
            index_tokens = {256265: "NIFTY", 260105: "BANKNIFTY", 264969: "INDIA VIX"}
            for token, sym in index_tokens.items():
                q = LIVE_QUOTES.get(token) or LIVE_QUOTES.get(sym)
                if q and isinstance(q, dict):
                    snapshot[f"index_{sym}"] = {"ltp": q.get("ltp"), "ts": q.get("timestamp")}
                else:
                    snapshot[f"index_{sym}"] = None
        
        with MARKET_STATE_LOCK:
            snapshot["invalid_tick_counters"] = dict(_INVALID_TICK_COUNTERS)
        
        health = event_bus.health_check()
        snapshot["event_bus"] = {
            "id": id(event_bus),
            "processed": health.get("processed_events"),
            "dropped": health.get("dropped_events"),
            "events": health.get("event_types"),
        }
        
    except Exception as e:
        snapshot["error"] = str(e)
    
    try:
        from backend_v2.core.dependency_container import DependencyContainer
        dc = DependencyContainer()
        snapshot["dependency_container_resolved"] = list(dc._instances.keys())
        snapshot["dependency_container_id"] = id(dc)
    except Exception as e:
        snapshot["dependency_container_error"] = str(e)
    
    try:
        from backend_v2.core.registry import ServiceRegistry
        sr = ServiceRegistry()
        snapshot["service_registry_resolved"] = list(sr._services.keys())
        snapshot["service_registry_id"] = id(sr)
    except Exception as e:
        snapshot["service_registry_error"] = str(e)
    
    try:
        from backend_v2.layer1_market.market_feed import websocket_manager
        snapshot["websocket_manager"] = {
            "id": id(websocket_manager),
            "ticks_received": websocket_manager._ticks_received,
            "retry_count": websocket_manager._retry_count,
            "running": websocket_manager.running,
            "subscriptions": len(websocket_manager.subscriptions),
            "connection_state": websocket_manager._get_connection_state().value if hasattr(websocket_manager, '_get_connection_state') else "N/A",
            "last_tick_time": websocket_manager._last_tick_time,
        }
    except Exception as e:
        snapshot["websocket_manager_error"] = str(e)
    
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(SNAPSHOT_FILE, "w") as f:
        json.dump(snapshot, f, indent=2, default=str)
    print(f"\n💾 Snapshot saved to {SNAPSHOT_FILE}")


def main():
    print(_section_separator)
    print("  MARKET DATA PIPELINE DEBUG DIAGNOSTIC")
    print(f"  Started at: {datetime.now(timezone.utc).isoformat()}")
    print(f"  PID: {os.getpid()}")
    print(f"  CWD: {os.getcwd()}")
    print(_section_separator)
    
    _section_1_environment()
    _section_2_session()
    _section_3_kite_ticker()
    _section_4_callbacks()
    _section_5_token_map()
    _section_6_subscription_manager()
    _section_7_live_quotes()
    _section_8_tick_statistics()
    _section_9_update_live_quote()
    _section_10_event_bus()
    _section_11_analytics()
    _section_12_dashboard_probe()
    _section_13_singletons()
    
    save_snapshot()
    
    print(f"\n{_section_separator}")
    print("  DIAGNOSTIC COMPLETE")
    print(f"  Report saved to: {REPORT_FILE}")
    print(f"  Snapshot saved to: {SNAPSHOT_FILE}")
    print(f"  PID: {os.getpid()}")
    print(f"  Completed at: {datetime.now(timezone.utc).isoformat()}")
    print(_section_separator)


if __name__ == "__main__":
    main()

