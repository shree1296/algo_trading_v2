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

    # Phase 2C (B2): canonical lifecycle identity surfaced additively.
    # Same semantics as ``Execution.trace_id``: the live ``trace_id_service``
    # lifecycle anchor propagated from the ExecutionManager. Optional/defaulted
    # (backward compatible). Not a new execution identity.
    trace_id: str | None = None

    # Phase 2C (B2): canonical execution identity.
    # ``ExecutionResult`` is a representation/result of an execution, NOT the
    # authority that creates the execution identity. This field MUST equal the
    # source ``Execution.execution_identity`` (never independently generated).
    # Optional/defaulted (backward compatible). Not a broker order id.
    execution_identity: str | None = None
