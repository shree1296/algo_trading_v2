"""Execution instruction contract for backend_v2."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class Execution:
    """Execution instruction contract."""

    symbol: str
    action: str = "hold"
    quantity: int = 0
    order_id: str | None = None
    broker: str | None = None
    status: str | None = None
    slippage: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None
    instrument: dict[str, Any] | None = None

    # Production-grade fields from BrokerRouter
    broker_order_id: str | None = None
    exchange_order_id: str | None = None
    rejection_reason: str | None = None
    latency: float | None = None
    broker_response: dict[str, Any] | None = None
