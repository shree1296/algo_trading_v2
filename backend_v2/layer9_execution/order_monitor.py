"""OrderMonitor — periodic broker sync for all open orders.

Every ``POLL_INTERVAL`` (default 2 s)::

    kite.orders()
        ↓
    compare with OrderRepository
        ↓
    update PositionManager
        ↓
    publish EventBus events

Detected states:

    PENDING
    OPEN
    COMPLETE
    CANCELLED
    REJECTED
    EXPIRED

Uses ``KiteClient.orders()`` in LIVE mode, mock data in MOCK mode.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.config import settings
from backend_v2.core.event_bus import event_bus
from backend_v2.storage.order_repository import OrderRepository

logger = logging.getLogger(__name__)


class OrderMonitor:
    """Background service that syncs broker order status into the local
    repository and publishes state-transition events.

    Typical usage::

        monitor = OrderMonitor(repository=repo, position_manager=pm)
        monitor.start()
        …
        monitor.stop()
    """

    POLL_INTERVAL = 2.0  # seconds between polls

    def __init__(
        self,
        repository: OrderRepository | None = None,
        position_manager: Any | None = None,
        poll_interval: float = POLL_INTERVAL,
    ) -> None:
        self.repository = repository or OrderRepository()
        self.position_manager = position_manager
        self.poll_interval = poll_interval
        self._running = False
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start the background monitoring thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="order-monitor"
        )
        self._thread.start()
        logger.info(
            "OrderMonitor: started (interval=%.1fs)", self.poll_interval
        )

    def stop(self) -> None:
        """Stop the background monitoring thread."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        logger.info("OrderMonitor: stopped")

    # ------------------------------------------------------------------
    # Poll loop
    # ------------------------------------------------------------------

    def _poll_loop(self) -> None:
        """Main loop — runs in a daemon thread."""
        while self._running:
            try:
                self._sync_orders()
            except Exception as exc:
                logger.error("OrderMonitor: poll error: %s", exc)
            time.sleep(self.poll_interval)

    # ------------------------------------------------------------------
    # Core logic
    # ------------------------------------------------------------------

    def _sync_orders(self) -> None:
        """Fetch current broker orders and reconcile with local storage."""
        broker_orders = self._fetch_orders()
        if not broker_orders:
            return

        for broker_order in broker_orders:
            broker_order_id = self._resolve_order_id(broker_order)
            if not broker_order_id:
                continue

            # Normalise broker status
            broker_status = self._normalise_status(
                broker_order.get("status", "")
            )
            broker_symbol = broker_order.get("tradingsymbol") or broker_order.get(
                "symbol", ""
            )

            # --- Compare with local repository ---
            local = self.repository.find(broker_order_id)

            if local is None:
                # New order — insert into repo
                self.repository.save(self._to_record(broker_order, broker_status))

                # Sync PositionManager for terminal states on new orders
                if self.position_manager is not None:
                    self._update_position(
                        broker_symbol, broker_order, broker_status
                    )

                self._publish_event("ORDER_SUBMITTED_EVENT", broker_order, broker_status)
                logger.info(
                    "OrderMonitor: new order %s [%s] %s",
                    broker_order_id,
                    broker_status,
                    broker_symbol,
                )
                continue

            old_status = local.get("status", "")
            if old_status == broker_status:
                continue  # no change

            # Status transition detected — update + publish
            self.repository.update(broker_order_id, {
                "status": broker_status,
                "exchange_order_id": broker_order.get("exchange_order_id")
                or broker_order.get("exchange_id"),
                "filled_quantity": broker_order.get("filled_quantity", 0),
                "pending_quantity": broker_order.get("pending_quantity", 0),
                "average_price": broker_order.get("average_price", 0.0),
                "broker_response": broker_order,
            })

            # Update PositionManager if available
            if self.position_manager is not None:
                self._update_position(
                    broker_symbol, broker_order, broker_status
                )

            # Map status to event type
            event_type = self._status_to_event(broker_status)
            self._publish_event(event_type, broker_order, broker_status)

            logger.info(
                "OrderMonitor: %s %s -> %s [%s]",
                broker_order_id,
                old_status,
                broker_status,
                broker_symbol,
            )

    def _fetch_orders(self) -> list[dict[str, Any]]:
        """Fetch current orders from the broker (or mock)."""
        market_mode = (
            settings.MARKET_MODE.upper()
            if hasattr(settings, "MARKET_MODE")
            else "MOCK"
        )
        if market_mode == "MOCK":
            return self._mock_orders()

        try:
            from backend_v2.broker.zerodha.kite_client import KiteClient

            client = KiteClient()
            return client.orders()
        except Exception as exc:
            logger.warning("OrderMonitor: fetch error: %s", exc)
            return []

    # ------------------------------------------------------------------
    # Mock data
    # ------------------------------------------------------------------

    def _mock_orders(self) -> list[dict[str, Any]]:
        """Return a static list of mock orders for testing."""
        return [
            {
                "order_id": "MOCK-ORD-001",
                "exchange_order_id": "25072210000001",
                "tradingsymbol": "NIFTY",
                "status": "COMPLETE",
                "filled_quantity": 75,
                "pending_quantity": 0,
                "average_price": 18250.0,
                "exchange": "NFO",
                "transaction_type": "BUY",
                "product": "MIS",
                "order_type": "MARKET",
                "variety": "regular",
                "quantity": 75,
                "trigger_price": 0.0,
            },
            {
                "order_id": "MOCK-ORD-002",
                "exchange_order_id": "25072210000002",
                "tradingsymbol": "BANKNIFTY",
                "status": "PENDING",
                "filled_quantity": 0,
                "pending_quantity": 50,
                "average_price": 0.0,
                "exchange": "NFO",
                "transaction_type": "BUY",
                "product": "MIS",
                "order_type": "LIMIT",
                "variety": "regular",
                "quantity": 50,
                "trigger_price": 42000.0,
            },
            {
                "order_id": "MOCK-ORD-003",
                "exchange_order_id": "25072210000003",
                "tradingsymbol": "FINNIFTY",
                "status": "REJECTED",
                "filled_quantity": 0,
                "pending_quantity": 0,
                "average_price": 0.0,
                "exchange": "NFO",
                "transaction_type": "SELL",
                "product": "MIS",
                "order_type": "MARKET",
                "variety": "regular",
                "quantity": 30,
                "trigger_price": 0.0,
            },
        ]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _resolve_order_id(order: dict[str, Any]) -> str | None:
        """Return the best available order identifier."""
        return (
            order.get("order_id")
            or order.get("broker_order_id")
            or order.get("exchange_order_id")
        )

    @staticmethod
    def _normalise_status(raw: str) -> str:
        """Normalise broker status strings to canonical values."""
        upper = raw.strip().upper()
        mapping = {
            "PENDING": "PENDING",
            "OPEN": "OPEN",
            "COMPLETE": "COMPLETE",
            "FILLED": "COMPLETE",
            "CANCELLED": "CANCELLED",
            "CANCELED": "CANCELLED",
            "REJECTED": "REJECTED",
            "EXPIRED": "EXPIRED",
            "TRIGGER_PENDING": "PENDING",
            "PARTIALLY_FILLED": "PARTIALLY_FILLED",
            "PARTIAL": "PARTIALLY_FILLED",
        }
        return mapping.get(upper, upper)

    @staticmethod
    def _status_to_event(status: str) -> str:
        """Map canonical status to EventBus event type."""
        mapping = {
            "PENDING": "ORDER_PENDING_EVENT",
            "OPEN": "ORDER_OPEN_EVENT",
            "COMPLETE": "ORDER_FILLED_EVENT",
            "CANCELLED": "ORDER_CANCELLED_EVENT",
            "REJECTED": "ORDER_REJECTED_EVENT",
            "EXPIRED": "ORDER_EXPIRED_EVENT",
            "PARTIALLY_FILLED": "ORDER_PARTIALLY_FILLED_EVENT",
        }
        return mapping.get(status, "ORDER_STATUS_CHANGED_EVENT")

    @staticmethod
    def _to_record(
        order: dict[str, Any], normalised_status: str
    ) -> dict[str, Any]:
        """Build a record dict suitable for ``OrderRepository.save()``."""
        return {
            "order_id": order.get("order_id"),
            "exchange_order_id": order.get("exchange_order_id")
            or order.get("exchange_id"),
            "symbol": order.get("tradingsymbol") or order.get("symbol"),
            "status": normalised_status,
            "filled_quantity": order.get("filled_quantity", 0),
            "pending_quantity": order.get("pending_quantity", 0),
            "average_price": order.get("average_price", 0.0),
            "exchange": order.get("exchange"),
            "broker": order.get("broker", "zerodha"),
            "transaction_type": order.get("transaction_type"),
            "product": order.get("product"),
            "order_type": order.get("order_type"),
            "variety": order.get("variety", "regular"),
            "quantity": order.get("quantity", 0),
            "trigger_price": order.get("trigger_price"),
            "tag": order.get("tag"),
            "rejection_reason": order.get("rejection_reason"),
            "broker_response": order,
        }

    def _update_position(
        self,
        symbol: str,
        broker_order: dict[str, Any],
        status: str,
    ) -> None:
        """Update PositionManager to reflect broker status.

        If the position does not yet exist it will be created via
        ``store_position()`` first, then updated.
        """
        if self.position_manager is None:
            return

        existing = self.position_manager.get_position(symbol)

        if existing is None:
            # First time we see this symbol — store a shell record
            self.position_manager.store_position(symbol, {
                "symbol": symbol,
                "status": "SUBMITTED",
                "quantity": broker_order.get("quantity", 0),
                "entry_price": 0.0,
                "filled_quantity": 0,
                "average_price": 0.0,
                "exchange_order_id": broker_order.get("exchange_order_id"),
                "entry_time": datetime.now(timezone.utc).isoformat(),
            })

        if status == "COMPLETE":
            self.position_manager.update_position(symbol, {
                "status": "OPEN",
                "entry_price": broker_order.get("average_price", 0.0),
                "filled_quantity": broker_order.get("filled_quantity", 0),
                "average_price": broker_order.get("average_price", 0.0),
                "exchange_order_id": broker_order.get("exchange_order_id"),
                "fill_time": datetime.now(timezone.utc).isoformat(),
            })
        elif status in ("REJECTED", "CANCELLED", "EXPIRED"):
            existing = self.position_manager.get_position(symbol)
            if existing and existing.get("status") != "CLOSED":
                self.position_manager.update_position(symbol, {
                    "status": status,
                    "rejection_reason": broker_order.get("rejection_reason")
                    or status,
                    "close_time": datetime.now(timezone.utc).isoformat(),
                })
        elif status == "OPEN":
            self.position_manager.update_position(symbol, {
                "status": "OPEN",
                "entry_price": broker_order.get("average_price", 0.0),
            })

    @staticmethod
    def _publish_event(
        event_type: str,
        order: dict[str, Any],
        status: str,
    ) -> None:
        """Publish a status-transition event on the EventBus."""
        event_bus.publish_threadsafe(event_type, {
            "order_id": order.get("order_id")
            or order.get("exchange_order_id"),
            "exchange_order_id": order.get("exchange_order_id"),
            "symbol": order.get("tradingsymbol") or order.get("symbol"),
            "status": status,
            "filled_quantity": order.get("filled_quantity", 0),
            "pending_quantity": order.get("pending_quantity", 0),
            "average_price": order.get("average_price", 0.0),
            "quantity": order.get("quantity", 0),
            "transaction_type": order.get("transaction_type"),
            "broker": order.get("broker", "zerodha"),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "broker_response": order,
        })
