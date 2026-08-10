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

    # Phase 2C (B2): canonical lifecycle identity surfaced additively.
    # ``trace_id`` is the live ``trace_id_service`` lifecycle anchor propagated
    # from Risk -> Allocation -> ExecutionManager -> Execution. It is NOT a new
    # execution identity: ``order_id``/``broker_order_id``/``exchange_order_id``
    # remain broker-native order identities. Optional/defaulted (backward
    # compatible) so existing consumers/tests are unaffected.
    trace_id: str | None = None

    # Phase 2C (B2): canonical execution identity.
    # ``execution_identity`` uniquely identifies THIS execution attempt. It is
    # generated ONCE at the authoritative ``ExecutionEngine.execute()`` boundary
    # and is guaranteed to be present (non-None) for every actual execution
    # attempt, INCLUDING rejected executions where broker order IDs may be None.
    #
    # Identity separation (never inferred):
    #   execution_identity = identity of this execution attempt (canonical)
    #   trace_id           = lifecycle identity (multiple executions per lifecycle)
    #   broker_order_id    = broker-native order identity (may be None on reject)
    #
    # Optional/defaulted so legacy consumers/tests are unaffected; the Execution
    # Engine always populates it. Not a broker order id, not a timestamp.
    execution_identity: str | None = None
