"""A mock broker to replace networked broker interactions during tests."""

from __future__ import annotations

from typing import Any


class MockBroker:
    def __init__(self) -> None:
        self.placed_orders: list[dict[str, Any]] = []
        self.fail_next = False

    def place_order(self, order: dict[str, Any]) -> dict[str, Any]:
        if self.fail_next:
            self.fail_next = False
            raise ConnectionError("Simulated broker connection error")
        self.placed_orders.append(order)
        return {"status": "accepted", "order_id": f"MOCK-{len(self.placed_orders)}"}
