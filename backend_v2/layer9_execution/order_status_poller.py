"""Order status poller — periodically checks broker for order status updates.

In MOCK mode, simulates a fill after a configurable delay (default 2 seconds)
so the lifecycle can be tested end-to-end without a live broker.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any

from backend_v2.config import settings
from backend_v2.core.event_bus import event_bus

logger = logging.getLogger(__name__)


class OrderStatusPoller:
    """Background poller that checks broker order status at intervals.

    Usage::

        poller = OrderStatusPoller(tracker=order_status_tracker)
        poller.register_poll("order-123", {"symbol": "NIFTY", ...})

    In MOCK mode, the poller simulates a fill for registered orders
    after ``MOCK_FILL_DELAY`` seconds.
    """

    MOCK_FILL_DELAY = 2.0  # seconds to wait before simulating a fill
    POLL_INTERVAL = 1.0  # seconds between poll cycles

    MAX_LIVE_FAILURES = 5  # consecutive broker failures before considering order stale
    ORDER_TIMEOUT_SECONDS = 300  # 5 minutes — max time an order can stay in SUBMITTED/PENDING before timeout

    def __init__(
        self,
        tracker: Any | None = None,
        poll_interval: float = POLL_INTERVAL,
        mock_fill_delay: float = MOCK_FILL_DELAY,
        max_live_failures: int = MAX_LIVE_FAILURES,
        order_timeout_seconds: int = ORDER_TIMEOUT_SECONDS,
    ) -> None:
        self.tracker = tracker
        self.poll_interval = poll_interval
        self.mock_fill_delay = mock_fill_delay
        self.max_live_failures = max_live_failures
        self.order_timeout_seconds = order_timeout_seconds
        self._registered: dict[str, float] = {}  # order_id -> submit_time
        self._failure_counts: dict[str, int] = {}  # order_id -> consecutive failures
        self._running = False
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register_poll(self, order_id: str, order_info: dict[str, Any]) -> None:
        """Register an order for background status polling."""
        self._registered[order_id] = time.monotonic()
        logger.info("OrderStatusPoller: registered %s for polling", order_id)

    def unregister_poll(self, order_id: str) -> None:
        """Stop polling a specific order."""
        self._registered.pop(order_id, None)
        self._failure_counts.pop(order_id, None)

    def start(self) -> None:
        """Start the background polling thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="order-status-poller"
        )
        self._thread.start()
        logger.info("OrderStatusPoller: started (interval=%.1fs)", self.poll_interval)

    def stop(self) -> None:
        """Stop the background polling thread."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        logger.info("OrderStatusPoller: stopped")

    # ------------------------------------------------------------------
    # Internal poll loop
    # ------------------------------------------------------------------

    def _poll_loop(self) -> None:
        """Main polling loop — runs in a daemon thread."""
        while self._running:
            self._poll_once()
            time.sleep(self.poll_interval)

    def _poll_once(self) -> None:
        """Execute one poll cycle for all registered orders."""
        if self.tracker is None:
            return

        market_mode = (
            settings.MARKET_MODE.upper()
            if hasattr(settings, "MARKET_MODE")
            else "MOCK"
        )

        for order_id, submit_time in list(self._registered.items()):
            current_state = self.tracker.get_state(order_id)
            if current_state is None:
                continue

            # Skip orders that have reached a terminal state
            terminal_states = {"FILLED", "REJECTED", "CANCELLED"}
            if current_state.value in terminal_states:
                self.unregister_poll(order_id)
                continue

            # ── Wall-clock timeout check ──────────────────────────
            elapsed = time.monotonic() - submit_time
            if elapsed >= self.order_timeout_seconds:
                reason = (
                    f"Order {order_id} has been in state "
                    f"'{current_state.value}' for {elapsed:.0f}s "
                    f"(max {self.order_timeout_seconds}s)"
                )
                logger.error(
                    "OrderStatusPoller: %s — publishing ORDER_TIMEOUT_EVENT",
                    reason,
                )
                event_bus.publish_threadsafe(
                    "ORDER_TIMEOUT_EVENT",
                    {
                        "order_id": order_id,
                        "state": current_state.value,
                        "elapsed_seconds": elapsed,
                        "timeout_seconds": self.order_timeout_seconds,
                        "reason": reason,
                    },
                )
                # Transition the tracker to CANCELLED so downstream sees final state
                self.tracker.mark_rejected(
                    order_id,
                    reason=f"TIMEOUT after {elapsed:.0f}s in {current_state.value}",
                )
                # Also cancel the order on the broker in LIVE mode
                if market_mode != "MOCK":
                    self._cancel_order_on_broker(order_id)
                self.unregister_poll(order_id)
                continue

            if market_mode == "MOCK":
                self._mock_poll(order_id, submit_time)
            else:
                self._live_poll(order_id)

    def _cancel_order_on_broker(self, order_id: str) -> None:
        """Attempt to cancel the order on the broker after a timeout.

        Catches all exceptions so a broker cancellation failure does
        not crash the poller thread.
        """
        try:
            from backend_v2.broker.zerodha.kite_client import KiteClient

            client = KiteClient()
            result = client.cancel_order(variety="regular", order_id=order_id)
            logger.info(
                "OrderStatusPoller: cancel_order(%s) result=%s",
                order_id, result,
            )
        except Exception as exc:
            logger.warning(
                "OrderStatusPoller: cancel_order(%s) failed: %s",
                order_id, exc,
            )

    def _mock_poll(self, order_id: str, submit_time: float) -> None:
        """Simulate broker status updates for MOCK mode."""
        elapsed = time.monotonic() - submit_time
        current_state = self.tracker.get_state(order_id)

        if current_state is None:
            return

        if current_state.value == "SUBMITTED" and elapsed >= 0.1:
            # Move to PENDING shortly after submission
            self.tracker.on_status_update(
                order_id,
                {
                    "status": "PENDING",
                    "filled_quantity": 0,
                    "remaining_quantity": 0,
                    "average_price": 0.0,
                },
            )

        if current_state.value == "PENDING" and elapsed >= self.mock_fill_delay:
            # Simulate a fill — COMPLETE maps to FILLED in the tracker
            order_info = self.tracker.get_order_info(order_id) or {}
            qty = int(order_info.get("quantity", 1))
            self.tracker.on_status_update(
                order_id,
                {
                    "status": "COMPLETE",
                    "filled_quantity": qty,
                    "remaining_quantity": 0,
                    "average_price": order_info.get("price", 100.0),
                },
            )
            logger.info("OrderStatusPoller: MOCK fill for %s", order_id)

    def _live_poll(self, order_id: str) -> None:
        """Query live broker for order status and feed to tracker.

        Tracks consecutive failures per order.  After ``max_live_failures``
        consecutive broker errors the order is considered stale and an
        ``ORDER_STALE_EVENT`` is published instead of polling forever.

        In a production implementation, this would call
        ``KiteClient.order_history(order_id)`` or similar.
        """
        try:
            from backend_v2.broker.zerodha.kite_client import KiteClient

            client = KiteClient()
            history = client.order_history(order_id)
            if history and isinstance(history, list):
                latest = history[-1] if isinstance(history[-1], dict) else {}
                broker_status = {
                    "status": latest.get("status", "PENDING"),
                    "filled_quantity": latest.get("filled_quantity", 0),
                    "remaining_quantity": latest.get("remaining_quantity", 0),
                    "average_price": latest.get("average_price", 0.0),
                }
                self.tracker.on_status_update(order_id, broker_status)
                # Success — reset failure counter for this order
                self._failure_counts.pop(order_id, None)
        except Exception as exc:
            failures = self._failure_counts.get(order_id, 0) + 1
            self._failure_counts[order_id] = failures
            logger.warning(
                "OrderStatusPoller: live poll failed for %s "
                "(failure %d/%d): %s",
                order_id, failures, self.max_live_failures, exc,
            )

            if failures >= self.max_live_failures:
                logger.error(
                    "OrderStatusPoller: order %s exceeded %d consecutive "
                    "failures — publishing ORDER_STALE_EVENT",
                    order_id, self.max_live_failures,
                )
                event_bus.publish_threadsafe(
                    "ORDER_STALE_EVENT",
                    {
                        "order_id": order_id,
                        "reason": f"Broker poll failed {failures} consecutive "
                                  f"times (max={self.max_live_failures})",
                    },
                )
                self.unregister_poll(order_id)
                self._failure_counts.pop(order_id, None)
