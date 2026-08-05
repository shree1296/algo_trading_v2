"""Order status tracker — drives the order lifecycle state machine.

States:
  SUBMITTED  →  PENDING  →  PARTIALLY_FILLED  →  FILLED  →  OPEN
                                                                
                   →  REJECTED                                  
                   →  CANCELLED                                 

Publishes events on every state transition so downstream layers
(ExecutionManager, PositionManager, OutcomeEvaluator) can react.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from backend_v2.core.event_bus import event_bus

logger = logging.getLogger(__name__)


class OrderState(str, Enum):
    SUBMITTED = "SUBMITTED"
    PENDING = "PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    OPEN = "OPEN"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


# Valid transitions
_VALID_TRANSITIONS: dict[OrderState, set[OrderState]] = {
    OrderState.SUBMITTED: {OrderState.PENDING, OrderState.REJECTED, OrderState.CANCELLED},
    OrderState.PENDING: {OrderState.PARTIALLY_FILLED, OrderState.FILLED, OrderState.REJECTED, OrderState.CANCELLED},
    OrderState.PARTIALLY_FILLED: {OrderState.FILLED, OrderState.CANCELLED},
    OrderState.FILLED: {OrderState.OPEN},
    OrderState.OPEN: set(),
    OrderState.REJECTED: set(),
    OrderState.CANCELLED: set(),
}


def _transition(event_type: str, order_id: str, order_info: dict[str, Any]) -> None:
    """Publish an order lifecycle event."""
    event_bus.publish_threadsafe(event_type, {
        "order_id": order_id,
        "symbol": order_info.get("symbol", "UNKNOWN"),
        "broker_order_id": order_info.get("broker_order_id"),
        "exchange_order_id": order_info.get("exchange_order_id"),
        "status": order_info.get("status"),
        "filled_quantity": order_info.get("filled_quantity", 0),
        "remaining_quantity": order_info.get("remaining_quantity", 0),
        "average_price": order_info.get("average_price", 0.0),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "broker_response": order_info.get("broker_response"),
    })


class OrderStatusTracker:
    """Track order lifecycle and publish state transition events.

    Usage::

        tracker = OrderStatusTracker()
        tracker.register_order("order-123", {"symbol": "NIFTY", ...})

        # When broker reports status update:
        tracker.on_status_update("order-123", {"status": "COMPLETE", "filled_quantity": 75})
    """

    def __init__(self) -> None:
        self._orders: dict[str, dict[str, Any]] = {}  # order_id -> order_info
        self._states: dict[str, OrderState] = {}  # order_id -> current state

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def register_order(self, order_id: str, order_info: dict[str, Any]) -> None:
        """Register a newly submitted order with initial SUBMITTED state."""
        self._orders[order_id] = order_info
        self._states[order_id] = OrderState.SUBMITTED
        _transition("ORDER_SUBMITTED_EVENT", order_id, order_info)
        logger.info("Order %s registered — state=SUBMITTED", order_id)

    def on_status_update(self, order_id: str, broker_status: dict[str, Any]) -> None:
        """Process a status update from the broker poller.

        Maps broker status strings to internal OrderState and transitions
        if the move is valid.
        """
        if order_id not in self._states:
            logger.warning("on_status_update: unknown order %s", order_id)
            return

        broker_status_str = str(broker_status.get("status", "")).upper()
        new_state = self._broker_to_state(broker_status_str, broker_status)
        if new_state is None:
            return  # Unknown / no-change status, skip

        current = self._states[order_id]
        if new_state == current:
            return  # No transition needed

        if new_state not in _VALID_TRANSITIONS.get(current, set()):
            logger.warning(
                "Invalid transition %s -> %s for order %s",
                current.value, new_state.value, order_id,
            )
            return

        self._states[order_id] = new_state
        info = self._orders.get(order_id, {})
        info.update({
            "status": new_state.value,
            "filled_quantity": broker_status.get("filled_quantity", info.get("filled_quantity", 0)),
            "remaining_quantity": broker_status.get("remaining_quantity", info.get("remaining_quantity", 0)),
            "average_price": broker_status.get("average_price", info.get("average_price", 0.0)),
            "broker_response": broker_status,
        })

        # Publish event based on new state
        event_map: dict[OrderState, str] = {
            OrderState.SUBMITTED: "ORDER_SUBMITTED_EVENT",
            OrderState.PENDING: "ORDER_PENDING_EVENT",
            OrderState.PARTIALLY_FILLED: "ORDER_PARTIALLY_FILLED_EVENT",
            OrderState.FILLED: "ORDER_FILLED_EVENT",
            OrderState.OPEN: "POSITION_OPENED_EVENT",
            OrderState.REJECTED: "ORDER_REJECTED_EVENT",
            OrderState.CANCELLED: "ORDER_CANCELLED_EVENT",
        }
        event_type = event_map.get(new_state, "ORDER_STATUS_CHANGED_EVENT")
        _transition(event_type, order_id, info)
        logger.info(
            "Order %s transitioned %s -> %s",
            order_id, current.value, new_state.value,
        )

    def get_state(self, order_id: str) -> OrderState | None:
        """Return the current state of an order, or None if unknown."""
        return self._states.get(order_id)

    def get_order_info(self, order_id: str) -> dict[str, Any] | None:
        """Return stored info for an order, or None."""
        return self._orders.get(order_id)

    def mark_rejected(self, order_id: str, reason: str = "") -> None:
        """Force-mark an order as REJECTED (used when broker returns error)."""
        current = self._states.get(order_id)
        if current is None:
            return
        self._states[order_id] = OrderState.REJECTED
        info = self._orders.get(order_id, {})
        info["rejection_reason"] = reason
        _transition("ORDER_REJECTED_EVENT", order_id, {**info, "rejection_reason": reason})
        logger.info("Order %s force-marked REJECTED: %s", order_id, reason)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _broker_to_state(
        broker_status: str,
        broker_payload: dict[str, Any],
    ) -> OrderState | None:
        """Map broker status string to internal OrderState.

        KiteConnect statuses:
          - "OPEN" / "PENDING"        → PENDING
          - "COMPLETE" / "FILLED"     → FILLED
          - "REJECTED"                → REJECTED
          - "CANCELLED"               → CANCELLED
          - "TRIGGER_PENDING"         → PENDING
          - "PARTIALLY_FILLED" / "PARTIAL" → PARTIALLY_FILLED
        """
        mapping: dict[str, OrderState] = {
            "OPEN": OrderState.PENDING,
            "PENDING": OrderState.PENDING,
            "TRIGGER_PENDING": OrderState.PENDING,
            "COMPLETE": OrderState.FILLED,
            "FILLED": OrderState.FILLED,
            "PARTIALLY_FILLED": OrderState.PARTIALLY_FILLED,
            "PARTIAL": OrderState.PARTIALLY_FILLED,
            "REJECTED": OrderState.REJECTED,
            "CANCELLED": OrderState.CANCELLED,
            "CANCELED": OrderState.CANCELLED,
        }
        return mapping.get(broker_status)
