"""
INDstocks order adapter.

P3-5.2B SAFETY BOUNDARY.

The official API documents:

    POST /order
    POST /order/modify
    POST /order/cancel

BUT NO LIVE ORDER REQUEST IS IMPLEMENTED IN P3-5.2B.

Reason:
Order payload translation must first be validated against
the existing Layer 9 normalized order contract.

This prevents accidental real-money execution.
"""

from __future__ import annotations

from typing import Any


class INDstocksOrders:

    def place_order(
        self,
        order: dict[str, Any],
    ) -> dict[str, Any]:

        raise NotImplementedError(
            "LIVE INDstocks order placement is intentionally "
            "blocked in P3-5.2B. "
            "Proceed through P3-5.5 controlled order-contract "
            "validation first."
        )

    def modify_order(
        self,
        order_id: str,
        segment: str,
        qty: int,
        limit_price: float,
    ) -> dict[str, Any]:

        raise NotImplementedError(
            "LIVE INDstocks order modification is blocked "
            "until P3-5.5."
        )

    def cancel_order(
        self,
        order_id: str,
        segment: str,
    ) -> dict[str, Any]:

        raise NotImplementedError(
            "LIVE INDstocks order cancellation is blocked "
            "until P3-5.5."
        )
