"""Dynamic subscription manager for option chain contracts.

Monitors index spot prices and manages WebSocket subscriptions
to ensure the ATM strike window is always tracked.
"""

import asyncio
import concurrent.futures
import logging
import threading
import time
from backend_v2.core.application_lifecycle import app_lifecycle
from backend_v2.core.event_bus import event_bus
from backend_v2.core.underlying_registry import underlying_registry
from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
from backend_v2.layer1_market.option_chain_service import OptionChainService

logger = logging.getLogger(__name__)

# Fast refresh throttle (seconds)
_FAST_REFRESH_THROTTLE = 5.0

# Maximum number of expiries to process per index
MAX_EXPIRIES = 8


class DynamicSubscriptionManager:
    """
    Monitors index spot prices and manages WebSocket subscriptions
    to ensure we always follow the ATM strike window.
    """

    def __init__(self, ws_manager):
        self.ws_manager = ws_manager
        self.managed_tokens = set()  # Tokens dynamically managed (options)

        # Use the canonical registry – single source of truth for underlyings
        self.underlyings = {
            symbol: underlying_registry.get_token(symbol)
            for symbol in underlying_registry.get_supported_underlyings()
        }

        # Initialise per‑underlying state dynamically
        self.last_atm_strikes = {symbol: 0 for symbol in self.underlyings}
        self._last_spot_prices = {symbol: 0.0 for symbol in self.underlyings}

        self._last_fast_refresh_time = 0.0

        self.event_bus = event_bus
        self.event_bus.subscribe("TICK_UPDATE_EVENT", self._handle_tick_update)
        self._monitor_task = None
        self._monitor_thread: threading.Thread | None = None
        self._executor: concurrent.futures.ThreadPoolExecutor | None = None
        self._running = False
        self._stop_event = asyncio.Event()

    def _handle_tick_update(self, **kwargs):
        """Handle tick update events from the event bus.

        When the underlying spot moves beyond a configured threshold,
        schedules an out-of-band subscription refresh (throttled to
        once per _FAST_REFRESH_THROTTLE seconds).
        """
        try:
            symbol = str(kwargs.get("symbol", ""))

            # The event symbol is already canonical (normalised by market_feed).
            if symbol not in self.underlyings:
                return

            ltp = kwargs.get("ltp")
            if ltp is None or not isinstance(ltp, (int, float)):
                return

            prev_spot = self._last_spot_prices.get(symbol, 0.0)
            threshold = underlying_registry.get_atm_threshold(symbol)

            # Only trigger refresh if spot moved beyond threshold
            if prev_spot == 0.0 or abs(float(ltp) - prev_spot) >= threshold:
                self._last_spot_prices[symbol] = float(ltp)
                self._maybe_schedule_fast_refresh()
        except Exception:
            logger.exception("_handle_tick_update failed for symbol=%s", kwargs.get("symbol"))

    def _maybe_schedule_fast_refresh(self):
        """Schedule a background subscription refresh if throttle allows."""
        now = time.time()
        if now - self._last_fast_refresh_time < _FAST_REFRESH_THROTTLE:
            return  # Throttled – skip

        self._last_fast_refresh_time = now

        # Run the refresh via the shared single-thread executor to avoid
        # thread explosion on repeated ATM moves / reconnects.
        if self._executor is None:
            self._executor = concurrent.futures.ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="subscription_refresh"
            )
        self._executor.submit(self._do_fast_refresh)

    def _do_fast_refresh(self):
        """Execute a subscription refresh in a background thread."""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self._update_subscriptions())
            loop.close()
        except Exception:
            logger.exception("Fast subscription refresh failed")

    async def monitor_and_update(self):
        logger.info("Starting Dynamic Subscription Manager...")
        # Initial delay to allow WebSocket to connect and receive first spot ticks
        await asyncio.sleep(5)

        while self._running and not self._stop_event.is_set() and not app_lifecycle.shutdown_event.is_set():
            try:
                await self._update_subscriptions()
            except Exception:
                logger.exception("Dynamic subscription update failed")

            # Check every 30 seconds
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=30)
            except asyncio.TimeoutError:
                continue

    async def _update_subscriptions(self):
        """Refresh subscriptions by delegating token computation to _compute_required_tokens()."""
        required_tokens = self._compute_required_tokens()

        # Calculate deltas
        to_subscribe = required_tokens - self.ws_manager.subscriptions
        to_unsubscribe = self.managed_tokens - required_tokens

        if to_subscribe:
            self.ws_manager.subscribe(list(to_subscribe))
            self.managed_tokens.update(to_subscribe)

        if to_unsubscribe:
            # Only unsubscribe tokens managed by this class
            self.ws_manager.unsubscribe(list(to_unsubscribe))
            self.managed_tokens -= to_unsubscribe

    def startup(self):
        """Start the subscription manager and schedule the monitor_and_update async task.
        Required by SchedulerRuntime._invoke for market_open phase."""
        if self._running:
            logger.warning("Subscription manager already running")
            return

        self._running = True
        self._stop_event.clear()
        logger.info("Starting Subscription Manager async monitor task...")

        # Wait for all index spot data to arrive before computing initial subscriptions.
        # This ensures we have a valid spot for every index.
        wait_start = time.time()
        wait_max = 15.0
        spots_ok = 0
        while time.time() - wait_start < wait_max:
            with MARKET_STATE_LOCK:
                # Check all underlyings: each must have a positive LTP in LIVE_QUOTES
                all_ready = True
                spot_values = {}
                for symbol, token in self.underlyings.items():
                    quote = None
                    for key in underlying_registry.get_live_quote_keys(symbol):
                        quote = LIVE_QUOTES.get(key)
                        if quote:
                            break
                    ltp = quote.get("ltp") if quote else None
                    if ltp is None or ltp <= 0:
                        all_ready = False
                        break
                    spot_values[symbol] = ltp
                if all_ready:
                    spots_ok = len(spot_values)
                    logger.info("[OK] All %d indices arrived: %s",
                                spots_ok, spot_values)
                    break
            time.sleep(0.5)

        if spots_ok < len(self.underlyings):
            logger.warning("[WARN] Indices arrived: %d/%d within %ss timeout. Will subscribe when monitor_and_update runs.",
                           spots_ok, len(self.underlyings), wait_max)

        # Immediately compute and apply an initial subscription set synchronously
        try:
            initial_tokens = self._compute_required_tokens()
            if initial_tokens:
                self.ws_manager.subscribe(list(initial_tokens))
                self.managed_tokens.update(initial_tokens)
                logger.info("[OK] Performed immediate initial option subscriptions", extra={"count": len(initial_tokens)})
            else:
                logger.warning("[WARN] Initial subscription computation returned 0 tokens. Will retry in monitor_and_update loop.")
        except Exception:
            logger.exception("Initial subscription computation failed")

        # Schedule the async monitor task
        try:
            loop = asyncio.get_running_loop()
            self._monitor_task = asyncio.create_task(self.monitor_and_update())
            logger.info("Subscription Manager async task scheduled on running loop")
        except RuntimeError:
            # No running event loop - run in a dedicated thread with its own event loop
            logger.info("No running event loop, launching subscription manager in separate thread")
            self._executor = concurrent.futures.ThreadPoolExecutor(max_workers=1, thread_name_prefix="subscription_monitor")

            def run_monitor():
                try:
                    asyncio.run(self.monitor_and_update())
                except Exception:
                    logger.exception("Subscription monitor thread encountered an error")

            self._monitor_thread = threading.Thread(target=run_monitor, daemon=True, name="SubscriptionManagerMonitorThread")
            self._monitor_thread.start()

    def _compute_required_tokens(self) -> set:
        """Synchronous computation of required option tokens across configured indices.

        This is the single source of truth for token computation. Both startup()
        and _update_subscriptions() delegate here, ensuring consistent subscription
        windows and ATM tracking.
        """
        required_tokens = set()
        try:
            # Pre‑compute supported symbols set once per call
            supported = set(OptionChainService.get_supported_symbols())

            for symbol, spot_token in self.underlyings.items():
                if symbol not in supported:
                    continue

                quote = None
                for key in underlying_registry.get_live_quote_keys(symbol):
                    quote = LIVE_QUOTES.get(key)
                    if quote:
                        break
                spot = quote.get("ltp") if quote else None
                if not spot or spot == 0:
                    continue

                window = underlying_registry.get_subscription_window(symbol)
                expiries = OptionChainService.get_available_expiries(symbol)

                for index, expiry in enumerate(expiries[:MAX_EXPIRIES]):
                    chain_base = OptionChainService._get_chain_base(symbol, expiry)
                    expiry_strikes = chain_base.get("data", [])
                    if not expiry_strikes:
                        continue

                    atm_idx = min(range(len(expiry_strikes)), key=lambda i: abs(expiry_strikes[i]["strike"] - spot))
                    atm_strike = expiry_strikes[atm_idx]["strike"]

                    # Log ATM shifts using the first (nearest) expiry as a reference
                    if index == 0 and atm_strike != self.last_atm_strikes[symbol]:
                        logger.info("ATM Shift %s: %s -> %s", symbol, self.last_atm_strikes[symbol], atm_strike)
                        self.last_atm_strikes[symbol] = atm_strike

                    start = max(0, atm_idx - window)
                    end = min(len(expiry_strikes), atm_idx + window + 1)
                    for s in expiry_strikes[start:end]:
                        if s.get("ce_token"):
                            required_tokens.add(int(s["ce_token"]))
                        if s.get("pe_token"):
                            required_tokens.add(int(s["pe_token"]))
        except Exception:
            logger.exception("Required token computation failed")
            return set()
        return required_tokens

    def start(self):
        return self.startup()

    def stop(self):
        return self.disconnect()

    def disconnect(self):
        """Stop the subscription manager and cancel the monitor task.
        Required by SchedulerRuntime._invoke for market_close phase."""
        if not self._running:
            logger.warning("Subscription manager not running")
            return

        self._running = False
        self._stop_event.set()
        logger.info("Stopping Subscription Manager...")

        if self._monitor_task and not self._monitor_task.done():
            self._monitor_task.cancel()

        if self._executor:
            self._executor.shutdown(wait=False)
            self._executor = None

        self._monitor_task = None
        self._monitor_thread = None
        logger.info("Subscription Manager stopped")