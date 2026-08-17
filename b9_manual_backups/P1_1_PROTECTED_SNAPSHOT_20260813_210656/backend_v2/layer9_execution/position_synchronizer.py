"""PositionSynchronizer — periodic broker-to-local position reconciliation.

Every ``POLL_INTERVAL`` (default 5 s)::

    kite.positions()
        ↓
    compare with PositionManager
        ↓
    store / update / close positions
        ↓
    publish EventBus events on changes

The synchronizer treats the broker as the source of truth.
If a position exists locally but not on the broker it is marked CLOSED.
If a position exists on the broker but not locally it is stored.
Never rely solely on local memory — always reconcile with broker data.
"""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.config import settings
from backend_v2.core.event_bus import event_bus
from backend_v2.layer9_execution.position_manager import PositionManager

logger = logging.getLogger(__name__)


class PositionSynchronizer:
    """Background daemon that reconciles PositionManager with broker positions.

    Typical usage::

        sync = PositionSynchronizer(position_manager=pm)
        sync.start()
        …
        sync.stop()
    """

    POLL_INTERVAL = 5.0  # seconds between polls

    def __init__(
        self,
        position_manager: PositionManager | None = None,
        poll_interval: float = POLL_INTERVAL,
    ) -> None:
        self.position_manager = position_manager or PositionManager()
        self.poll_interval = poll_interval
        self._running = False
        self._thread: threading.Thread | None = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start the background synchronisation thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="position-sync"
        )
        self._thread.start()
        logger.info(
            "PositionSynchronizer: started (interval=%.1fs)", self.poll_interval
        )

    def stop(self) -> None:
        """Stop the background synchronisation thread."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        logger.info("PositionSynchronizer: stopped")

    # ------------------------------------------------------------------
    # Poll loop
    # ------------------------------------------------------------------

    def _poll_loop(self) -> None:
        """Main loop — runs in a daemon thread."""
        while self._running:
            try:
                self._sync_positions()
            except Exception as exc:
                logger.error("PositionSynchronizer: poll error: %s", exc)
            time.sleep(self.poll_interval)

    # ------------------------------------------------------------------
    # Core logic
    # ------------------------------------------------------------------

    def _sync_positions(self) -> None:
        """Fetch broker positions and reconcile with PositionManager.

        Reconciliation rules:

        1. Positions that exist on broker and locally → update fields
           (price, quantity, P&L, etc.) so local always reflects broker.
        2. Positions that exist on broker but NOT locally → store them.
        3. Positions that exist locally but NOT on broker → mark CLOSED.
        """
        broker_positions = self._fetch_positions()
        if broker_positions is None:
            return  # fetch failed, skip this cycle

        # Build a set of symbol names seen on the broker
        broker_symbols: set[str] = set()
        changed = False

        for bp in broker_positions:
            symbol = (bp.get("tradingsymbol") or bp.get("symbol", "")).strip().upper()
            if not symbol:
                continue
            broker_symbols.add(symbol)

            local = self.position_manager.get_position(symbol)
            if local is None:
                # New position from broker — store it
                self.position_manager.store_position(
                    symbol,
                    self._broker_to_local(symbol, bp),
                )
                logger.info(
                    "PositionSynchronizer: new position %s qty=%s price=%s",
                    symbol,
                    bp.get("quantity"),
                    bp.get("average_price"),
                )
                self._publish_event("POSITION_OPENED_EVENT", symbol, bp)
                changed = True
            else:
                # Existing position — refresh fields from broker
                old_status = str(local.get("status", ""))
                updates = self._broker_updates(symbol, bp, local)
                if updates:
                    self.position_manager.update_position(symbol, updates)
                    new_status = updates.get("status", old_status)
                    if new_status != old_status:
                        logger.info(
                            "PositionSynchronizer: %s %s -> %s",
                            symbol,
                            old_status,
                            new_status,
                        )
                        event_map = {
                            "OPEN": "POSITION_REOPENED_EVENT",
                            "CLOSED": "POSITION_CLOSED_EVENT",
                        }
                        self._publish_event(
                            event_map.get(new_status, "POSITION_UPDATED_EVENT"),
                            symbol,
                            bp,
                        )
                    changed = True

        # Detect positions that exist locally but are gone from broker
        for local_symbol in self.position_manager.get_open_symbols():
            if local_symbol not in broker_symbols:
                entry = self.position_manager.get_position(local_symbol)
                if entry and str(entry.get("status", "")).upper() != "CLOSED":
                    self.position_manager.close_position(local_symbol)
                    logger.info(
                        "PositionSynchronizer: %s closed (not on broker)",
                        local_symbol,
                    )
                    self._publish_event(
                        "POSITION_CLOSED_EVENT", local_symbol, {}
                    )
                    changed = True

        if not changed:
            logger.debug("PositionSynchronizer: no changes detected")

    # ------------------------------------------------------------------
    # Broker data source
    # ------------------------------------------------------------------

    def _fetch_positions(self) -> list[dict[str, Any]] | None:
        """Fetch current positions from the broker (or mock).

        Returns None when the fetch fails (the caller should skip the
        current cycle rather than wiping local positions).
        """
        market_mode = (
            settings.MARKET_MODE.upper()
            if hasattr(settings, "MARKET_MODE")
            else "MOCK"
        )
        if market_mode == "MOCK":
            return self._mock_positions()

        try:
            from backend_v2.broker.zerodha.kite_client import KiteClient

            client = KiteClient()
            return client.positions()
        except Exception as exc:
            logger.warning("PositionSynchronizer: fetch error: %s", exc)
            return None

    # ------------------------------------------------------------------
    # Mock data
    # ------------------------------------------------------------------

    @staticmethod
    def _mock_positions() -> list[dict[str, Any]]:
        """Return static mock positions for testing."""
        return [
            {
                "tradingsymbol": "NIFTY",
                "exchange": "NFO",
                "quantity": 75,
                "average_price": 18250.0,
                "last_price": 18300.0,
                "pnl": 3750.0,
                "buy_quantity": 75,
                "sell_quantity": 0,
                "buy_price": 18250.0,
                "sell_price": 0.0,
                "product": "MIS",
                "multiplier": 1,
                "overnight_quantity": 0,
                "close_price": 18200.0,
                "value": 1368750.0,
            },
            {
                "tradingsymbol": "BANKNIFTY",
                "exchange": "NFO",
                "quantity": 50,
                "average_price": 42000.0,
                "last_price": 41950.0,
                "pnl": -2500.0,
                "buy_quantity": 50,
                "sell_quantity": 0,
                "buy_price": 42000.0,
                "sell_price": 0.0,
                "product": "MIS",
                "multiplier": 1,
                "overnight_quantity": 0,
                "close_price": 41800.0,
                "value": 2097500.0,
            },
        ]

    # ------------------------------------------------------------------
    # Mapping helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _broker_to_local(symbol: str, bp: dict[str, Any]) -> dict[str, Any]:
        """Build a full position dict from a broker position record."""
        now = datetime.now(timezone.utc).isoformat()
        qty = int(bp.get("quantity", 0) or 0)
        avg_price = float(bp.get("average_price", 0.0) or 0.0)
        return {
            "symbol": symbol,
            "exchange": bp.get("exchange", ""),
            "status": "OPEN",
            "quantity": qty,
            "entry_price": avg_price,
            "average_price": avg_price,
            "buy_quantity": int(bp.get("buy_quantity", 0) or 0),
            "sell_quantity": int(bp.get("sell_quantity", 0) or 0),
            "buy_price": float(bp.get("buy_price", 0.0) or 0.0),
            "sell_price": float(bp.get("sell_price", 0.0) or 0.0),
            "last_price": float(bp.get("last_price", 0.0) or 0.0),
            "pnl": float(bp.get("pnl", 0.0) or 0.0),
            "value": float(bp.get("value", 0.0) or 0.0),
            "product": bp.get("product", ""),
            "multiplier": int(bp.get("multiplier", 1) or 1),
            "overnight_quantity": int(bp.get("overnight_quantity", 0) or 0),
            "close_price": float(bp.get("close_price", 0.0) or 0.0),
            "entry_time": now,
            "last_sync_time": now,
        }

    @staticmethod
    def _broker_updates(
        symbol: str,
        bp: dict[str, Any],
        local: dict[str, Any],
    ) -> dict[str, Any]:
        """Produce an update dict with fields that differ from local.

        Returns an empty dict when nothing changed (avoids unnecessary
        PositionManager writes).
        """
        updates: dict[str, Any] = {}
        now = datetime.now(timezone.utc).isoformat()

        # Always refresh live-market numbers
        for field in ("quantity", "average_price", "last_price", "pnl", "value",
                      "buy_quantity", "sell_quantity", "buy_price", "sell_price",
                      "overnight_quantity", "close_price", "product", "multiplier"):
            broker_val = bp.get(field)
            local_val = local.get(field)
            if broker_val is not None and broker_val != local_val:
                updates[field] = int(broker_val) if isinstance(local_val, int) else float(broker_val) if isinstance(local_val, float) else broker_val

        # Derived status from broker data
        qty = int(bp.get("quantity", 0) or 0)
        if qty == 0 and str(local.get("status", "")).upper() != "CLOSED":
            updates["status"] = "CLOSED"
            updates["exit_time"] = now
        elif qty != 0 and str(local.get("status", "")).upper() == "CLOSED":
            updates["status"] = "OPEN"
            updates.pop("exit_time", None)

        if updates:
            updates["last_sync_time"] = now

        return updates

    # ------------------------------------------------------------------
    # Event publishing
    # ------------------------------------------------------------------

    @staticmethod
    def _publish_event(
        event_type: str,
        symbol: str,
        broker_position: dict[str, Any],
    ) -> None:
        """Publish a position event on the EventBus."""
        event_bus.publish_threadsafe(event_type, {
            "symbol": symbol,
            "tradingsymbol": broker_position.get("tradingsymbol", symbol),
            "quantity": broker_position.get("quantity", 0),
            "average_price": broker_position.get("average_price", 0.0),
            "last_price": broker_position.get("last_price", 0.0),
            "pnl": broker_position.get("pnl", 0.0),
            "value": broker_position.get("value", 0.0),
            "product": broker_position.get("product", ""),
            "exchange": broker_position.get("exchange", ""),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
