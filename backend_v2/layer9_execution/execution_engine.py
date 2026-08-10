"""Execution engine — orchestrates order building, validation, routing.

Converts a ``Signal`` (or raw dict) into an ``Execution`` outcome by:
  1. Building a normalized order payload via ``OrderBuilder``.
  2. Validating the order via ``OrderValidator``.
  3. Routing the order via ``BrokerRouter``.
  4. Measuring latency of the broker round-trip.
  5. Populating ``Execution`` with the real broker response.

If the broker rejects the order, ``Execution.status`` is ``"REJECTED"``
and ``rejection_reason`` contains the error detail.
If the broker accepts it, ``Execution.status`` is ``"SUBMITTED"``
with the real ``broker_order_id`` and ``exchange_order_id``.

No order IDs are ever fabricated by this engine (simulated IDs from
MOCK mode originate in ``BrokerRouter``, not here).
"""

from __future__ import annotations

import time
import uuid
from typing import Any

from backend_v2.core.contracts import Execution, Signal

from .order_builder import OrderBuilder
from .broker_router import BrokerRouter
from .order_validator import OrderValidator
from .slippage_engine import SlippageEngine
from .execution_monitor import ExecutionMonitor


class ExecutionEngine:
    """Convert a signal into a broker-executable order payload."""

    def __init__(
        self,
        order_builder: OrderBuilder | None = None,
        order_validator: OrderValidator | None = None,
        broker_router: BrokerRouter | None = None,
        slippage_engine: SlippageEngine | None = None,
        execution_monitor: ExecutionMonitor | None = None,
    ) -> None:
        self.order_builder = order_builder or OrderBuilder()
        self.order_validator = order_validator or OrderValidator()
        self.broker_router = broker_router or BrokerRouter()
        self.slippage_engine = slippage_engine or SlippageEngine()
        self.execution_monitor = execution_monitor or ExecutionMonitor()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def execute(
        self,
        signal: Signal | dict[str, Any],
        quantity: int | None = None,
        strike: str | None = None,
        expiry: str | None = None,
    ) -> Execution:
        """Execute a signal through the full execution pipeline.

        Args:
            signal: ``Signal`` instance or raw dict with ``symbol``, ``action``, etc.
            quantity: Override quantity (falls back to signal/metadata).
            strike: Override strike (falls back to signal/metadata).
            expiry: Override expiry (falls back to signal/metadata).

        Returns:
            ``Execution`` populated with the real broker response.
        """
        payload = self._normalize_signal(signal)
        metadata = self._extract_metadata(payload)

        # Phase 2C (B2): surface the canonical lifecycle trace_id from the
        # inbound signal payload (already propagated end-to-end from the live
        # path) so the Execution artifact itself bears the lifecycle identity.
        # Never generated here; only surfaced from the inbound signal.
        trace_id = payload.get("trace_id") if isinstance(payload, dict) else None

        # Phase 2C (B2): generate ONE canonical execution identity per
        # execution attempt at this authoritative boundary. It is distinct
        # from trace_id (lifecycle) and broker order ids. It is present even
        # for rejected executions where broker order IDs may be None.
        execution_identity = uuid.uuid4().hex

        quantity = self._resolve_quantity(payload, metadata, quantity)
        strike = self._resolve_strike(payload, metadata, strike)
        expiry = self._resolve_expiry(payload, metadata, expiry)

        # ── Reject if option strike/expiry are missing ──────────
        symbol = str(payload.get("symbol", "UNKNOWN"))
        is_option = any(ot in symbol.upper() for ot in ("CE", "PE", "CALL", "PUT"))
        if is_option and strike is None:
            return self._build_rejected(
                order={"symbol": symbol, "action": payload.get("action", "HOLD")},
                reason=f"Cannot trade {symbol}: strike is missing from payload and metadata",
                trace_id=trace_id,
                execution_identity=execution_identity,
            )
        if is_option and expiry is None:
            return self._build_rejected(
                order={"symbol": symbol, "action": payload.get("action", "HOLD")},
                reason=f"Cannot trade {symbol}: expiry is missing from payload and metadata",
                trace_id=trace_id,
                execution_identity=execution_identity,
            )

        instrument = payload.get("instrument") if isinstance(payload.get("instrument"), dict) else {}
        order = self.order_builder.build(
            payload,
            tradingsymbol=instrument.get("tradingsymbol") or metadata.get("tradingsymbol"),
            exchange=instrument.get("exchange") or metadata.get("exchange"),
            quantity=quantity,
        )

        # Enrich order dict with fields needed by OrderValidator and BrokerRouter
        # that OrderBuilder doesn't produce (expiry, strike, symbol, action).
        order.setdefault("symbol", str(payload.get("symbol", "UNKNOWN")))
        order.setdefault("action", str(payload.get("action", "HOLD")))
        if instrument:
            order.setdefault("instrument", instrument)
        if expiry is not None:
            order.setdefault("expiry", expiry)
        if strike is not None:
            order.setdefault("strike", strike)

        # --- Validation gate ---
        validation = self.order_validator.validate(order)
        if not validation["passed"]:
            return self._build_rejected(
                order=order,
                reason=validation.get("reason", "Order validation failed"),
                broker_response=validation,
                trace_id=trace_id,
                execution_identity=execution_identity,
            )

        # --- Broker round-trip with latency measurement ---
        start_time = time.monotonic()
        try:
            routed = self.broker_router.route(order)
        except Exception as exc:
            latency = time.monotonic() - start_time
            return self._build_rejected(
                order=order,
                reason=str(exc),
                latency=latency,
                broker_response={"error": str(exc)},
                trace_id=trace_id,
                execution_identity=execution_identity,
            )
        latency = time.monotonic() - start_time

        # --- Track execution outcome ---
        routed_status = routed.get("status", "ERROR")
        routed_order_id = routed.get("order_id")
        self.execution_monitor.track(
            routed_order_id, routed_status, metadata=routed
        )

        # --- Map broker response to Execution ---
        if routed_status == "NON_EXECUTED":
            return self._build_rejected(
                order=order,
                reason="hold_action",
                broker_response=routed.get("raw_response"),
                trace_id=trace_id,
                execution_identity=execution_identity,
            )

        if routed_status == "SUBMITTED":
            return self._build_submitted(
                order=order,
                broker_order_id=routed.get("order_id"),
                exchange_order_id=routed.get("exchange_order_id"),
                latency=latency,
                broker_response=routed.get("raw_response"),
                routed=routed,
                trace_id=trace_id,
                execution_identity=execution_identity,
            )

        # Any other status (ERROR, REJECTED, etc.) -> REJECTED
        return self._build_rejected(
            order=order,
            reason=self._extract_error(routed),
            latency=latency,
            broker_response=routed.get("raw_response"),
            trace_id=trace_id,
            execution_identity=execution_identity,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalize_signal(
        signal: Signal | dict[str, Any],
    ) -> dict[str, Any]:
        """Convert ``Signal`` to a plain dict for downstream use."""
        if isinstance(signal, dict):
            return signal
        return {
            "symbol": signal.symbol,
            "action": signal.action,
            "strength": signal.strength,
        }

    @staticmethod
    def _extract_metadata(payload: dict[str, Any]) -> dict[str, Any]:
        """Return the metadata dict (or empty) from the payload."""
        meta = payload.get("metadata")
        return meta if isinstance(meta, dict) else {}

    @staticmethod
    def _resolve_quantity(
        payload: dict[str, Any],
        metadata: dict[str, Any],
        override: int | None,
    ) -> int:
        if override is not None:
            return override
        qty = payload.get("quantity")
        if qty is None:
            qty = metadata.get("quantity")
        return int(qty) if qty is not None else 1

    @staticmethod
    def _resolve_strike(
        payload: dict[str, Any],
        metadata: dict[str, Any],
        override: str | None,
    ) -> str | None:
        if override is not None:
            return override
        strike = payload.get("strike") or metadata.get("strike")
        return strike if strike is not None else None

    @staticmethod
    def _resolve_expiry(
        payload: dict[str, Any],
        metadata: dict[str, Any],
        override: str | None,
    ) -> str | None:
        if override is not None:
            return override
        expiry = payload.get("expiry") or metadata.get("expiry")
        return expiry if expiry is not None else None

    # ------------------------------------------------------------------
    # Execution builders
    # ------------------------------------------------------------------

    @staticmethod
    def _build_submitted(
        order: dict[str, Any],
        broker_order_id: str | None,
        exchange_order_id: str | None,
        latency: float,
        broker_response: dict[str, Any] | None,
        routed: dict[str, Any],
        trace_id: str | None = None,
        execution_identity: str | None = None,
    ) -> Execution:
        """Build an ``Execution`` for a successfully submitted order."""
        return Execution(
            symbol=str(order.get("symbol") or "UNKNOWN"),
            action=str(order.get("action") or "HOLD"),
            quantity=int(order.get("quantity") or 0),
            order_id=broker_order_id,
            broker=routed.get("broker"),
            status="SUBMITTED",
            slippage={},
            metadata={
                "order_id": broker_order_id,
                "exchange_order_id": exchange_order_id,
                "status": "SUBMITTED",
                "broker": routed.get("broker"),
                "route": routed,
                "latency": latency,
            },
            broker_order_id=broker_order_id,
            exchange_order_id=exchange_order_id,
            rejection_reason=None,
            latency=latency,
            broker_response=broker_response,
            trace_id=trace_id,
            execution_identity=execution_identity,
        )

    @staticmethod
    def _build_rejected(
        order: dict[str, Any],
        reason: str = "unknown",
        latency: float | None = None,
        broker_response: dict[str, Any] | None = None,
        trace_id: str | None = None,
        execution_identity: str | None = None,
    ) -> Execution:
        """Build an ``Execution`` for a rejected/failed order."""
        return Execution(
            symbol=str(order.get("symbol") or "UNKNOWN"),
            action=str(order.get("action") or "HOLD"),
            quantity=int(order.get("quantity") or 0),
            order_id=None,
            broker=None,
            status="REJECTED",
            slippage={},
            metadata={
                "order_id": None,
                "exchange_order_id": None,
                "status": "REJECTED",
                "broker": None,
                "rejection_reason": reason,
                "latency": latency,
            },
            broker_order_id=None,
            exchange_order_id=None,
            rejection_reason=reason,
            latency=latency,
            broker_response=broker_response,
            trace_id=trace_id,
            execution_identity=execution_identity,
        )

    @staticmethod
    def _extract_error(routed: dict[str, Any]) -> str:
        """Extract a human-readable error from a failed broker response."""
        raw = routed.get("raw_response", {})
        if isinstance(raw, dict):
            error = raw.get("error") or raw.get("message")
            if error:
                return str(error)
        return routed.get("status", "ERROR")
