from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class ExecutionResult:
    """Execution outcome payload for the runtime and tests."""

    symbol: str
    action: str = "HOLD"
    quantity: int = 0
    status: str = "REJECTED"
    order_id: str | None = None
    reason: str | None = None
    expected_price: float | None = None
    actual_price: float | None = None
    slippage_pct: float | None = None
    spread: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
