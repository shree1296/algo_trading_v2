# backend_v2/layer1_market/market_feed.py
"""WebSocket market feed manager for Zerodha KiteTicker.

Provides a reliable WebSocket connection to the broker's tick feed with:
- Explicit connection state machine
- Exponential backoff retry (single reconnect worker)
- Health monitor (detects disconnected socket, stale ticks, dead thread)
- Detailed debug endpoints
"""

import enum
import logging
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

# Ensure project root is in sys.path for direct script execution
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from kiteconnect import KiteTicker

from backend_v2.broker.zerodha.kite_client import KiteClient
from backend_v2.broker.zerodha.session_manager import SessionManager
from backend_v2.config import settings
from backend_v2.core.event_bus import event_bus
from backend_v2.layer1_market.market_state import (
    INDEX_TOKENS,
    LIVE_QUOTES,
    MARKET_STATE_LOCK,
    TOKEN_SYMBOL_MAP,
    SYMBOL_NORMALIZATION,   # <-- imported from market_state
    record_latency,
    update_live_quote,
)
from backend_v2.layer1_market.tick_normalizer import TickNormalizer
from backend_v2.utils.index_tick_logger import log_index

print("=" * 80)
print("MARKET_FEED IMPORTED")
log_index("MARKET_FEED IMPORTED")
print("=" * 80)

logger = logging.getLogger(__name__)

class ConnectionState(enum.Enum):
    """Explicit connection state machine for the WebSocket."""
    INITIALIZING = "INITIALIZING"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    DISCONNECTED = "DISCONNECTED"
    RECONNECTING = "RECONNECTING"
    FAILED = "FAILED"

# Retry / backoff defaults
_DEFAULT_MAX_RETRIES = 3
_BACKOFF_BASE_SECONDS = 5.0
_BACKOFF_MULTIPLIER = 3.0
_CONNECT_TIMEOUT_SECONDS = 30.0
_HEALTH_CHECK_INTERVAL_SECONDS = 30.0
_STALE_TICK_THRESHOLD_SECONDS = 60.0

# Tokens to subscribe immediately on connect
# Using canonical INDEX_TOKENS from market_state.py
_INDEX_TOKENS: List[int] = list(INDEX_TOKENS.keys())


def _get_sector_index_tokens() -> List[int]:
    """Return NIFTY sector index tokens from the authoritative SectorIndexRegistry.

    These tokens extend the base index subscription so SectorRotation /
    RelativeStrength / IndustryRanking / Heatmap / Leaders engines receive
    real sector index ticks through the Zerodha lineage.

    The registry is loaded lazily; a failure to load sector tokens must not
    prevent the core index feed from starting.
    """
    try:
        from backend_v2.market_intelligence.sector_index_registry import sector_index_registry

        if not sector_index_registry.is_loaded():
            sector_index_registry.initialize()
        return sector_index_registry.get_all_tokens()
    except Exception:
        logger.exception("Failed to resolve sector index tokens")
        return []


# Merge base index tokens + sector index tokens for the initial subscription.
_SECTOR_INDEX_TOKENS: List[int] = _get_sector_index_tokens()
_INDEX_TOKENS = list(dict.fromkeys([*_INDEX_TOKENS, *_SECTOR_INDEX_TOKENS]))


class WebsocketManager:
    """Manages a reliable KiteTicker WebSocket connection to the broker."""

    def __init__(self):
        print("WebsocketManager.__init__() CALLED")
        log_index("WebsocketManager.__init__() CALLED")
        # Broker state
        self.kite_client: Optional[KiteClient] = None
        self.ticker: Optional[KiteTicker] = None
        self.subscriptions: Set[int] = set()
        self._buffered_subscriptions: Set[int] = set()

        # Connection state machine
        self._connection_state: ConnectionState = ConnectionState.INITIALIZING
        self._last_connect_attempt: Optional[float] = None
        self._last_successful_connection: Optional[float] = None
        self._last_tick_time: Optional[float] = None
        self._last_error: Optional[str] = None
        self._last_error_time: Optional[float] = None
        self._retry_count: int = 0
        self._ticks_received: int = 0
        self._reconnect_count: int = 0

        # Synchronisation primitives
        self._state_lock = threading.Lock()
        self._reconnect_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._connected_event = threading.Event()
        self._subscriptions_lock = threading.Lock()

        # Thread management
        self._connect_thread: Optional[threading.Thread] = None
        self._reconnect_worker_thread: Optional[threading.Thread] = None
        self._health_monitor_thread: Optional[threading.Thread] = None
        self.running: bool = False

    @property
    def is_running(self) -> bool:
        """Return whether the WebSocket manager is currently running."""
        return self.running

    @property
    def connection_state(self) -> ConnectionState:
        """Return the current connection state of the WebSocket."""
        return self._get_connection_state()

    def _set_connection_state(self, new_state: ConnectionState) -> None:
        """Thread-safe state transition."""
        with self._state_lock:
            old_state = self._connection_state
            self._connection_state = new_state
            logger.info(
                f"Connection state transition: {old_state.value} -> {new_state.value}"
            )

    def _get_connection_state(self) -> ConnectionState:
        """Thread-safe state access."""
        with self._state_lock:
            return self._connection_state

    def health_check(self) -> dict[str, Any]:
        """Return a runtime health snapshot for the WebSocket manager."""
        now = time.time()
        last_tick_seconds = (
            now - self._last_tick_time if self._last_tick_time else _STALE_TICK_THRESHOLD_SECONDS + 1
        )
        return {
            "service": "KITE_WEBSOCKET",
            "connection": self._get_connection_state().value,
            "status": "CONNECTED" if self._get_connection_state() == ConnectionState.CONNECTED else self._get_connection_state().value,
            "running": self.running,
            "ticks_received": self._ticks_received,
            "last_tick_seconds": round(last_tick_seconds, 2),
            "reconnects": self._reconnect_count,
            "subscriptions": len(self.subscriptions),
            "last_error": self._last_error,
        }

    def _validate_session(self) -> bool:
        """Validate Kite session and profile before connecting."""
        try:
            self.kite_client = KiteClient()
            access_token = SessionManager.get_access_token()
            if not access_token:
                logger.error("❌ No access token available.")
                self._set_connection_state(ConnectionState.FAILED)
                return False

            profile = self.kite_client.get_profile()
            if not profile:
                logger.error("❌ Invalid profile. Session may be expired.")
                self._set_connection_state(ConnectionState.FAILED)
                return False
            return True
        except Exception as e:
            logger.error(f"❌ Session validation failed: {e}")
            self._set_connection_state(ConnectionState.FAILED)
            return False

    def _cleanup_ticker(self) -> None:
        """Clean up existing ticker resources."""
        if self.ticker:
            try:
                self.ticker.close()
            except Exception:
                logger.exception("Failed to close existing KiteTicker")
            finally:
                self.ticker = None

    def _create_ticker(self) -> bool:
        """Create and configure KiteTicker with callbacks as attributes."""
        try:
            self._cleanup_ticker()

            self.ticker = KiteTicker(
                api_key=settings.KITE_API_KEY,
                access_token=SessionManager.get_access_token(),
            )

            # Assign callbacks
            self.ticker.on_ticks = self._on_ticks
            log_index("Assigned self.ticker.on_ticks callback")

            self.ticker.on_connect = self._on_connect
            self.ticker.on_error = self._on_error
            self.ticker.on_close = self._on_close

            return True

        except Exception as e:
            logger.error(f"❌ KiteTicker creation failed: {e}")
            self._cleanup_ticker()
            return False

    def _connect_with_timeout(self, timeout: float = _CONNECT_TIMEOUT_SECONDS) -> bool:
        """Connect to KiteTicker with timeout using event-based synchronization."""
        if not self.ticker:
            return False

        self._set_connection_state(ConnectionState.CONNECTING)
        self._last_connect_attempt = time.time()
        self._connected_event.clear()

        try:
            self.ticker.connect(threaded=True)
            connected = self._connected_event.wait(timeout=timeout)
            if connected:
                self._set_connection_state(ConnectionState.CONNECTED)
                self._last_successful_connection = time.time()
                self._last_error = None
                return True
            else:
                logger.error(
                    f"❌ KiteTicker connection timed out after {timeout} seconds."
                )
                return False
        except Exception as e:
            logger.error(f"❌ KiteTicker connection failed: {e}")
            return False

    def _start_health_monitor(self) -> None:
        """Start the health monitor thread."""
        if self._health_monitor_thread and self._health_monitor_thread.is_alive():
            return

        def health_monitor_loop():
            while not self._stop_event.wait(_HEALTH_CHECK_INTERVAL_SECONDS):
                self._health_check_internal()

        self._health_monitor_thread = threading.Thread(
            target=health_monitor_loop, daemon=True, name="HealthMonitor"
        )
        self._health_monitor_thread.start()
        logger.info("🔍 Health monitor thread started")

    def _health_check_internal(self) -> None:
        """Internal health check logic."""
        if not self.ticker:
            return

        connected = self._get_connection_state() == ConnectionState.CONNECTED
        last_tick_seconds = (
            time.time() - self._last_tick_time
            if self._last_tick_time
            else _STALE_TICK_THRESHOLD_SECONDS + 1
        )

        if not connected or last_tick_seconds > _STALE_TICK_THRESHOLD_SECONDS:
            logger.warning(
                f"⚠️ WebSocket unhealthy: connected={connected}, last_tick_seconds={last_tick_seconds:.2f}"
            )
            self._trigger_reconnect()

    def _trigger_reconnect(self) -> None:
        """Trigger reconnection if not already reconnecting."""
        with self._reconnect_lock:
            current_state = self._get_connection_state()

            # Log warning if max retries exhausted — system will stay in FAILED state
            if self._retry_count >= _DEFAULT_MAX_RETRIES:
                logger.warning(
                    "⚠️ Reconnect max retries (%d) exhausted. WebSocket will remain in FAILED state. "
                    "Manual restart required to re-establish broker connection.",
                    _DEFAULT_MAX_RETRIES,
                )
                return

            if (
                current_state == ConnectionState.RECONNECTING
                or (self._reconnect_worker_thread and self._reconnect_worker_thread.is_alive())
            ):
                return

            self._set_connection_state(ConnectionState.RECONNECTING)
            self._retry_count += 1
            self._reconnect_count += 1
            logger.info(
                f"🔁 Reconnect attempt {self._retry_count}/{_DEFAULT_MAX_RETRIES}"
            )

            def reconnect_worker():
                backoff = _BACKOFF_BASE_SECONDS * (_BACKOFF_MULTIPLIER ** (self._retry_count - 1))
                logger.info(f"⏳ Waiting {backoff:.1f}s before reconnect...")
                if self._stop_event.wait(backoff):
                    return  # Stopped during backoff

                self._cleanup_ticker()
                if not self._create_ticker():
                    return
                if not self._connect_with_timeout():
                    self._set_connection_state(ConnectionState.FAILED)

            self._reconnect_worker_thread = threading.Thread(
                target=reconnect_worker, daemon=True, name="ReconnectWorker"
            )
            self._reconnect_worker_thread.start()

    def start(self) -> bool:
        """Start the WebSocket connection."""
        print("WebsocketManager.start() CALLED")
        log_index("WebsocketManager.start() CALLED")
        print(f"\n[DIAG:ws.start] CALLED running={self.running} api_key_set={settings.KITE_API_KEY is not None} thread={threading.current_thread().name}")
        if self.running:
            logger.warning("⚠️ WebSocket already running")
            return True

        self.running = True
        self._stop_event.clear()
        self._set_connection_state(ConnectionState.INITIALIZING)

        print(f"[DIAG:ws.start] Calling _validate_session...")
        if not self._validate_session():
            print(f"[DIAG:ws.start] FAILED at _validate_session")
            self.running = False
            return False

        print(f"[DIAG:ws.start] _validate_session OK, calling _create_ticker...")
        if not self._create_ticker():
            print(f"[DIAG:ws.start] FAILED at _create_ticker")
            self.running = False
            return False

        print(f"[DIAG:ws.start] _create_ticker OK, calling _connect_with_timeout...")
        if not self._connect_with_timeout():
            print(f"[DIAG:ws.start] FAILED at _connect_with_timeout")
            self.running = False
            self._set_connection_state(ConnectionState.FAILED)
            return False

        print(f"[DIAG:ws.start] SUCCESS! Websocket fully connected and subscribed.")
        self._start_health_monitor()
        logger.info("✅ WebSocket Manager started successfully")
        return True

    def startup(self) -> bool:
        """Async-compatible startup method (required by Layer 0)."""
        print(f"[DIAG:ws.startup] CALLED delegating to start()")
        result = self.start()
        print(f"[DIAG:ws.startup] start() returned {result}")
        return result

    def stop(self) -> None:
        """Stop the WebSocket connection and all threads."""
        logger.info("Stopping WebSocket Manager...")
        self.running = False
        self._stop_event.set()
        self._connected_event.set()  # Unblock any waiting threads

        self._cleanup_ticker()

        # Join threads safely (avoid joining current thread)
        for thread_name, thread in [
            ("connect", self._connect_thread),
            ("reconnect", self._reconnect_worker_thread),
            ("health", self._health_monitor_thread),
        ]:
            if thread and thread.is_alive() and thread is not threading.current_thread():
                thread.join(timeout=2)
                if thread.is_alive():
                    logger.warning(f"⚠️ {thread_name} thread did not stop gracefully")

        self._set_connection_state(ConnectionState.DISCONNECTED)
        logger.info("✅ WebSocket Manager stopped")

    def disconnect(self) -> None:
        """Alias for stop() - Required by Layer 0 validator."""
        self.stop()

    def connect(self) -> None:
        """Layer 0 contract: Infrastructure connect (delegates to start)."""
        if not self.running:
            self.start()

    def reconnect(self) -> None:
        """Layer 0 contract: Stop and restart the WebSocket connection."""
        logger.info("Reconnecting WebSocket Manager...")
        self.stop()
        self.start()

    def _on_connect(self, ws: Any, response: Any) -> None:
        """Callback for successful WebSocket connection."""

        log_index("WebSocket CONNECTED")

        logger.info("✅ WebSocket Connected. Syncing subscriptions...")

        self._set_connection_state(ConnectionState.CONNECTED)
        self._last_successful_connection = time.time()
        self._retry_count = 0
        self._connected_event.set()

        self.subscribe(_INDEX_TOKENS)
        log_index(f"Subscribed to {_INDEX_TOKENS}")

        logger.debug(
            "DIAGNOSTIC[_on_connect] INDEX SUBSCRIPTION SENT: %s",
            _INDEX_TOKENS,
        )

        logger.debug(
            "DIAGNOSTIC[_on_connect] Ticker connected=%s",
            getattr(self.ticker, "is_connected", lambda: "UNKNOWN")(),
        )

        if self._buffered_subscriptions:
            self.subscribe(list(self._buffered_subscriptions))
            self._buffered_subscriptions.clear()

    def _on_close(self, ws: Any, code: int, reason: str) -> None:
        """Callback for WebSocket close."""
        logger.warning(f"⚠️ WebSocket closed: {code} - {reason}")
        self._set_connection_state(ConnectionState.DISCONNECTED)
        self._connected_event.clear()  # Reset connection event
        if self.running:  # Only trigger reconnect if we're still running
            self._trigger_reconnect()

    def _on_error(self, ws: Any, code: int, reason: str) -> None:
        """Callback for WebSocket error."""
        logger.error(f"❌ WebSocket error: {code} - {reason}")
        self._last_error = f"{code} - {reason}"
        self._last_error_time = time.time()
        self._set_connection_state(ConnectionState.DISCONNECTED)
        self._connected_event.clear()  # Reset connection event
        if self.running:  # Only trigger reconnect if we're still running
            self._trigger_reconnect()

    def _on_ticks(self, ws: Any, ticks: List[Any]) -> None:
        """Callback for incoming ticks."""

        log_index("=" * 80)
        log_index(f"_on_ticks() CALLED ticks={len(ticks)}")

        now = time.time()
        self._last_tick_time = now
        self._ticks_received += len(ticks)

        for tick_data in ticks:

            raw_token = tick_data.get("instrument_token")
            if raw_token is None:
                continue

            token = int(raw_token)

            # Trace only for the canonical index tokens (defined in INDEX_TOKENS)
            trace = token in INDEX_TOKENS

            if trace:
                log_index(
                    f"INDEX_TICK token={token} "
                    f"symbol={TOKEN_SYMBOL_MAP.get(token)} "
                    f"ltp={tick_data.get('last_price')}"
                )

            # Look up raw symbol from token map, then normalise to canonical name
            raw_symbol = TOKEN_SYMBOL_MAP.get(token)
            # If CSV did not contain this token (e.g., newly added index), fallback to INDEX_TOKENS
            if raw_symbol is None:
                raw_symbol = INDEX_TOKENS.get(token)

            if not raw_symbol:
                if trace:
                    log_index(f"UNMAPPED token={token}")
                continue

            # Apply normalisation (broker symbol → canonical name)
            symbol = SYMBOL_NORMALIZATION.get(raw_symbol, raw_symbol)

            if trace:
                log_index(
                    f"NORMALIZED symbol: {raw_symbol} -> {symbol}"
                )

            with MARKET_STATE_LOCK:
                previous = LIVE_QUOTES.get(symbol) or LIVE_QUOTES.get(token)

            normalized = TickNormalizer.normalize(
                tick_data,
                previous=previous,
                received_timestamp=now,
            )

            # Store raw tick data for debugging, but avoid overwriting if already set
            normalized.setdefault("_raw", tick_data)

            record_latency(
                normalized.get("timestamp"),
                normalized.get("received_timestamp"),
            )

            if trace:
                log_index(
                    f"UPDATE_LIVE_QUOTE "
                    f"symbol={symbol} "
                    f"token={token} "
                    f"ltp={normalized.get('ltp')}"
                )

            update_live_quote(symbol, normalized, token=token)

            if trace:
                with MARKET_STATE_LOCK:
                    exists = symbol in LIVE_QUOTES

                log_index(
                    f"LIVE_QUOTES_UPDATED "
                    f"symbol={symbol} "
                    f"exists={exists}"
                )

            try:
                event_bus.publish_threadsafe(
                    "TICK_UPDATE_EVENT",
                    symbol=symbol,
                    ltp=normalized.get("ltp"),
                    volume=normalized.get("volume"),
                    oi=normalized.get("oi"),
                    timestamp=normalized.get("timestamp"),
                )
            except Exception:
                logger.exception(
                    "Failed to publish TICK_UPDATE_EVENT for %s",
                    symbol,
                )

        if len(LIVE_QUOTES) > 0 and len(LIVE_QUOTES) % 100 == 0:
            logger.debug(
                "LIVE_QUOTES Cache Size: %d tokens",
                len(LIVE_QUOTES),
            )

    def subscribe(self, tokens: List[int]) -> None:
        """Subscribe to a list of instrument tokens."""
        if not tokens:
            return

        valid_tokens = [t for t in tokens if isinstance(t, int)]
        if not valid_tokens:
            return

        # Deduplicate tokens
        unique_tokens = list(set(valid_tokens))
        with self._subscriptions_lock:
            self.subscriptions.update(unique_tokens)
            total_active = len(self.subscriptions)
        sample = unique_tokens[:10]

        if self.ticker and self._get_connection_state() == ConnectionState.CONNECTED:
            try:
                self.ticker.subscribe(unique_tokens)
                # DIAGNOSTIC: Prove subscribe() actually executed on the KiteTicker
                logger.warning(
                    "DIAGNOSTIC[subscribe] SUBSCRIBE CALLED count=%d sample=%s",
                    len(unique_tokens),
                    sample,
                )
                self.ticker.set_mode(self.ticker.MODE_FULL, unique_tokens)
                # DIAGNOSTIC: Prove set_mode() actually executed on the KiteTicker
                logger.warning(
                    "DIAGNOSTIC[subscribe] MODE_FULL applied count=%d",
                    len(unique_tokens),
                )
                logger.info(
                    "📡 Subscribed to tokens",
                    extra={
                        "subscribed_count": len(unique_tokens),
                        "total_active": total_active,
                        "sample_tokens": sample,
                    },
                )
            except Exception as e:
                logger.exception("Error while subscribing tokens: %s", e)
        else:
            self._buffered_subscriptions.update(unique_tokens)
            logger.info(
                "⌛ Buffered subscription (waiting for connect)",
                extra={
                    "buffered_count": len(unique_tokens),
                    "sample_tokens": sample,
                },
            )

    def unsubscribe(self, tokens: List[int]) -> None:
        """Unsubscribe from a list of instrument tokens."""
        if not tokens:
            return

        with self._subscriptions_lock:
            valid_tokens = [t for t in tokens if t in self.subscriptions]
            if not valid_tokens:
                return
            for t in valid_tokens:
                self.subscriptions.discard(t)

        if self.ticker and self._get_connection_state() == ConnectionState.CONNECTED:
            try:
                self.ticker.unsubscribe(valid_tokens)
                logger.info("🔕 Unsubscribed from tokens", extra={"tokens": valid_tokens})
            except Exception as e:
                logger.exception("Error while unsubscribing tokens: %s", e)

# Global singleton instance
websocket_manager = WebsocketManager()