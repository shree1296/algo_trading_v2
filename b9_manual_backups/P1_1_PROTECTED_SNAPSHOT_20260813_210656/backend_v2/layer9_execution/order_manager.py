"""Order manager — in-memory order ledger with search, cancel, and modify.

Provides a local cache of all orders placed through the system,
with lookup, search, and delegation to KiteClient for cancel/modify.

In MOCK mode, cancel/modify return immediately without a broker round-trip.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from backend_v2.config import settings

logger = logging.getLogger(__name__)


class OrderManager:
    """Track the lifecycle of created orders within the execution layer.

    Provides:
      - register_order()   — record a newly placed order
      - get_order()        — lookup by order_id
      - get_orders()       — list all orders (with optional filter)
      - search_orders()    — search by symbol, status, or action
      - cancel_order()     — cancel on broker + update ledger
      - modify_order()     — modify on broker + update ledger
      - order_history()    — return full history for an order_id
    """

    def __init__(self) -> None:
        self.orders: dict[str, dict[str, Any]] = {}

    # ------------------------------------------------------------------
    # Registration / Lookup
    # ------------------------------------------------------------------

    def register_order(self, order_id: str, order_data: dict[str, Any]) -> None:
        """Record an order in the local ledger.

        Args:
            order_id: Unique broker order ID.
            order_data: Dict with symbol, quantity, price, status, action,
                        broker, exchange, etc.

        Appends an initial history entry with ``event="CREATED"``.
        """
        entry = dict(order_data)
        entry.setdefault("order_id", order_id)
        entry.setdefault("status", "SUBMITTED")
        entry.setdefault("created_at", datetime.now(timezone.utc).isoformat())
        entry.setdefault("updated_at", entry["created_at"])
        entry.setdefault("history", [])
        entry["history"].append({
            "event": "CREATED",
            "status": entry["status"],
            "timestamp": entry["created_at"],
        })
        self.orders[order_id] = entry
        logger.info("OrderManager: registered order %s — %s", order_id, entry.get("symbol", "?"))

    def get_order(self, order_id: str) -> dict[str, Any] | None:
        """Return order data for a specific order_id, or None."""
        return self.orders.get(order_id)

    def get_orders(
        self,
        status: str | None = None,
        symbol: str | None = None,
        limit: int = 100,
    ) -> list[dict[str, Any]]:
        """Return a list of orders, optionally filtered by status and/or symbol."""
        result = list(self.orders.values())
        if status:
            result = [o for o in result if str(o.get("status", "")).upper() == status.upper()]
        if symbol:
            result = [o for o in result if symbol.upper() in str(o.get("symbol", "")).upper()]
        # Most recent first
        result.sort(key=lambda o: o.get("created_at", ""), reverse=True)
        return result[:limit]

    def search_orders(
        self,
        query: str,
        fields: tuple[str, ...] = ("symbol", "order_id", "broker_order_id", "tag"),
    ) -> list[dict[str, Any]]:
        """Search orders by a query string across the given fields."""
        q = query.lower()
        matches = []
        for entry in self.orders.values():
            for field in fields:
                val = str(entry.get(field, "")).lower()
                if q in val:
                    matches.append(entry)
                    break
        matches.sort(key=lambda o: o.get("created_at", ""), reverse=True)
        return matches

    def order_history(self, order_id: str) -> list[dict[str, Any]]:
        """Return the full event history for an order."""
        entry = self.orders.get(order_id)
        if entry is None:
            return []
        return list(entry.get("history", []))

    # ------------------------------------------------------------------
    # Status updates
    # ------------------------------------------------------------------

    def update_order_status(
        self,
        order_id: str,
        new_status: str,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        """Update the status of a tracked order and append a history event."""
        entry = self.orders.get(order_id)
        if entry is None:
            logger.warning("OrderManager: update_order_status — unknown order %s", order_id)
            return
        old_status = entry.get("status", "UNKNOWN")
        entry["status"] = new_status
        entry["updated_at"] = datetime.now(timezone.utc).isoformat()
        if metadata:
            entry.update(metadata)
        entry.setdefault("history", [])
        entry["history"].append({
            "event": "STATUS_CHANGE",
            "from": old_status,
            "to": new_status,
            "timestamp": entry["updated_at"],
            "metadata": metadata,
        })
        logger.info(
            "OrderManager: order %s status %s -> %s",
            order_id, old_status, new_status,
        )

    # ------------------------------------------------------------------
    # Cancel / Modify (broker-aware)
    # ------------------------------------------------------------------

    def _get_kite_client(self) -> Any | None:
        """Lazy-load KiteClient for LIVE mode cancel/modify."""
        try:
            from backend_v2.broker.zerodha.kite_client import KiteClient
            return KiteClient()
        except Exception as exc:
            logger.warning("OrderManager: KiteClient unavailable — %s", exc)
            return None

    def cancel_order(self, order_id: str, variety: str = "regular") -> dict[str, Any]:
        """Cancel an order on the broker and update the local ledger.

        In MOCK mode, returns a simulated success.
        """
        market_mode = settings.MARKET_MODE.upper() if hasattr(settings, "MARKET_MODE") else "MOCK"

        if market_mode == "MOCK":
            result = {"order_id": order_id, "status": "CANCELLED", "simulated": True}
            self.update_order_status(order_id, "CANCELLED", {"cancel_result": result})
            return result

        client = self._get_kite_client()
        if client is None:
            return {"order_id": order_id, "status": "ERROR", "error": "KiteClient unavailable"}

        try:
            raw = client.cancel_order(variety=variety, order_id=order_id)
            result = raw if isinstance(raw, dict) else {"order_id": str(raw)}
            self.update_order_status(order_id, "CANCELLED", {"cancel_result": result})
            logger.info("OrderManager: cancelled order %s — %s", order_id, result)
            return result
        except Exception as exc:
            logger.warning("OrderManager: cancel_order(%s) failed: %s", order_id, exc)
            return {"order_id": order_id, "status": "ERROR", "error": str(exc)}

    def modify_order(
        self,
        order_id: str,
        variety: str = "regular",
        quantity: int | None = None,
        price: float | None = None,
        order_type: str | None = None,
        trigger_price: float | None = None,
    ) -> dict[str, Any]:
        """Modify an existing order on the broker and update the ledger.

        In MOCK mode, returns a simulated success.
        """
        market_mode = settings.MARKET_MODE.upper() if hasattr(settings, "MARKET_MODE") else "MOCK"

        if market_mode == "MOCK":
            result = {
                "order_id": order_id,
                "status": "MODIFIED",
                "simulated": True,
                "modifications": {
                    "quantity": quantity,
                    "price": price,
                    "order_type": order_type,
                    "trigger_price": trigger_price,
                },
            }
            meta = {k: v for k, v in result["modifications"].items() if v is not None}
            self.update_order_status(order_id, "MODIFIED", {"modify_result": result})
            return result

        client = self._get_kite_client()
        if client is None:
            return {"order_id": order_id, "status": "ERROR", "error": "KiteClient unavailable"}

        kwargs: dict[str, Any] = {"variety": variety, "order_id": order_id}
        if quantity is not None:
            kwargs["quantity"] = quantity
        if price is not None:
            kwargs["price"] = price
        if order_type is not None:
            kwargs["order_type"] = order_type
        if trigger_price is not None:
            kwargs["trigger_price"] = trigger_price

        try:
            raw = client.modify_order(**kwargs)
            result = raw if isinstance(raw, dict) else {"order_id": str(raw)}
            meta = {k: v for k, v in kwargs.items() if k != "variety" and k != "order_id"}
            self.update_order_status(order_id, "MODIFIED", {"modify_result": result})
            logger.info("OrderManager: modified order %s — %s", order_id, result)
            return result
        except Exception as exc:
            logger.warning("OrderManager: modify_order(%s) failed: %s", order_id, exc)
            return {"order_id": order_id, "status": "ERROR", "error": str(exc)}
