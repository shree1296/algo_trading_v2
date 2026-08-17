"""Execution manager — subscribes to risk-approved signals, executes trades,
and drives the order lifecycle via OrderStatusTracker.

Lifecycle:
  RISK_APPROVED_EVENT
    ↓
  ExecutionEngine.execute()
    ↓
  Execution(status="SUBMITTED")
    ↓
  Position stored as "SUBMITTED"
    ↓ ORDER_SUBMITTED_EVENT published
    ↓ Order registered with OrderStatusPoller
    ↓
  OrderStatusPoller polls broker → status transitions:
    SUBMITTED → PENDING → PARTIALLY_FILLED → FILLED → OPEN
    SUBMITTED → REJECTED
    SUBMITTED → CANCELLED
    ↓
  On ORDER_FILLED_EVENT:
    - Position updated to "OPEN"
    - SL/Target/Trailing calculated
    - POSITION_OPENED_EVENT published
  On ORDER_REJECTED_EVENT:
    - Position marked "REJECTED"
  On ORDER_CANCELLED_EVENT:
    - Position marked "CLOSED"
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core import dependencies as deps
from backend_v2.core.contracts import Execution, Signal
from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger

from .execution_engine import ExecutionEngine
from .position_manager import PositionManager
from .auto_trading import AutoTradingGate
from .order_status_tracker import OrderStatusTracker
from .order_status_poller import OrderStatusPoller
from backend_v2.layer8_risk.stoploss_engine import StopLossEngine
from backend_v2.layer9_execution.position_manager import extract_instrument_from_payload
from .trailing_stop import TrailingStop

logger = get_logger(__name__)


class ExecutionManager:
    """Subscribe to signal events, execute trades, and manage order lifecycle.

    Uses ``OrderStatusTracker`` and ``OrderStatusPoller`` to track
    broker-level order states.  Positions are NOT marked OPEN until the
    broker confirms a fill.
    """

    TARGET_RR = 2.5

    def __init__(
        self,
        bus: Any = None,
        execution_engine: ExecutionEngine | None = None,
        stop_loss_engine: StopLossEngine | None = None,
        trailing_stop: TrailingStop | None = None,
        position_manager: PositionManager | None = None,
        order_status_tracker: OrderStatusTracker | None = None,
        order_status_poller: OrderStatusPoller | None = None,
    ) -> None:
        self.bus = bus or event_bus

        if execution_engine is None:
            raise RuntimeError("ExecutionEngine must be injected by LifecycleManager")

        self.execution_engine = execution_engine
        self.stop_loss_engine = stop_loss_engine or StopLossEngine()
        self.trailing_stop = trailing_stop or TrailingStop()
        self.position_manager = position_manager or PositionManager()
        self.order_status_tracker = order_status_tracker or OrderStatusTracker()
        self.order_status_poller = order_status_poller or OrderStatusPoller(
            tracker=self.order_status_tracker,
        )
        self.auto_trading_gate = AutoTradingGate(position_manager=self.position_manager)
        self._initialized = False
        self._cache: dict[str, Execution] = {}
        self._execution_built_count = 0
        self._auto_blocked_count = 0
        self._last_symbol = None
        self._last_timestamp = None
        # Map order_id -> symbol to resolve positions when the symbol is ambiguous
        self._order_symbol_map: dict[str, str] = {}

    def _trace_pipeline_event(self, stage: str, count: int, symbol: Any = None, timestamp: Any = None) -> None:
        logger.info(
            "TRACE stage=%s count=%s last_symbol=%s timestamp=%s",
            stage,
            count,
            symbol or "-",
            timestamp or datetime.now(timezone.utc).isoformat(),
        )

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def initialize(self) -> None:
        """Subscribe to events and start the status poller."""
        if self._initialized:
            return
        self.bus.subscribe("RISK_APPROVED_EVENT", self.handle_risk_approved)
        self.bus.subscribe("ORDER_FILLED_EVENT", self._on_order_filled)
        self.bus.subscribe("ORDER_REJECTED_EVENT", self._on_order_rejected)
        self.bus.subscribe("ORDER_CANCELLED_EVENT", self._on_order_cancelled)
        self.order_status_poller.start()
        self._initialized = True

    # ------------------------------------------------------------------
    # Risk-approved handler
    # ------------------------------------------------------------------

    def handle_risk_approved(self, payload: Signal | dict[str, Any]) -> None:
        """Handle a risk-approved signal: gate, execute, register for polling.

        Does NOT mark the position as OPEN — that only happens once the
        broker confirms a fill via ``ORDER_FILLED_EVENT``.
        """
        _t0 = time.perf_counter()

        if not isinstance(payload, (Signal, dict)):
            return

        # Extract side
        side = "BUY"
        if isinstance(payload, dict):
            side = payload.get("action", "BUY")
        else:
            side = getattr(payload, "action", "BUY")

        trace_id = None
        if isinstance(payload, dict):
            trace_id = payload.get("trace_id")
        else:
            trace_id = getattr(payload, "trace_id", None)

        # --- Auto-trading gate ---
        payload_dict = payload if isinstance(payload, dict) else {
            "symbol": getattr(payload, "symbol", "UNKNOWN"),
            "action": getattr(payload, "action", "NEUTRAL"),
            "probability": getattr(payload, "probability", 0),
            "confidence": getattr(payload, "confidence", 0),
            "win_probability": getattr(payload, "win_probability", 0),
            "metadata": getattr(payload, "metadata", {}),
            "reasons": getattr(payload, "reasons", []),
        }

        gate_result = self.auto_trading_gate.evaluate(payload_dict)
        if not gate_result["approved"]:
            _elapsed = round((time.perf_counter() - _t0) * 1000.0, 3)
            self._auto_blocked_count += 1
            self._trace_pipeline_event(
                "layer9.auto_trading_blocked",
                self._auto_blocked_count,
                gate_result.get("symbol", "UNKNOWN"),
            )
            gate_result["latency_ms"] = _elapsed
            gate_result["trace_id"] = trace_id
            self.bus.publish_threadsafe("AUTO_TRADING_BLOCKED_EVENT", gate_result)
            return

        # --- Execute trade via ExecutionEngine ---
        execution = self.execution_engine.execute(payload)
        # Phase 2C (B2): the canonical execution identity is generated once by
        # the ExecutionEngine at the execution-attempt boundary. It is distinct
        # from trace_id (lifecycle) and broker order ids. Forward it through
        # the position/event lifecycle so Prediction and Outcome can reference
        # the exact execution attempt.
        execution_identity = getattr(execution, "execution_identity", None)
        position_key = (
            extract_instrument_from_payload(payload_dict)
            if isinstance(payload_dict, dict)
            else execution.symbol
        )
        self._execution_built_count += 1
        self._last_symbol = getattr(execution, "symbol", None) or (
            payload.get("symbol") if isinstance(payload, dict) else None
        )
        self._last_timestamp = getattr(execution, "timestamp", None) or (
            payload.get("timestamp") if isinstance(payload, dict) else None
        )
        self._cache[position_key] = execution
        self._trace_pipeline_event(
            "layer9.execution_built",
            self._execution_built_count,
            self._last_symbol,
            self._last_timestamp,
        )

        _elapsed = round((time.perf_counter() - _t0) * 1000.0, 3)

        # --- Handle non-executed / rejected outcomes ---
        if execution.status in ("REJECTED", "NON_EXECUTED"):
            reason = execution.rejection_reason or execution.status
            self.bus.publish_threadsafe("ORDER_REJECTED_EVENT", {
                "order_id": execution.order_id,
                "symbol": execution.symbol,
                "status": "REJECTED",
                "rejection_reason": reason,
                "latency_ms": _elapsed,
                "trace_id": trace_id,
                "execution_identity": execution_identity,
                "broker_response": execution.broker_response,
            })
            return

        # --- SUBMITTED path: store as SUBMITTED (not OPEN) ---
        order_id = execution.broker_order_id or execution.order_id
        broker_order_id = execution.broker_order_id
        exchange_order_id = execution.exchange_order_id

        # Store order -> symbol mapping so that fill events can always resolve the symbol
        if order_id:
            self._order_symbol_map[order_id] = execution.symbol

        # Extract instrument from payload for complete lineage
        instrument = payload.get("instrument") if isinstance(payload, dict) else getattr(payload, "instrument", None)
        if not instrument:
            instrument = {"symbol": execution.symbol}

        # Extract intelligence context from the original payload
        if isinstance(payload, dict):
            intelligence_ctx = {
                "trace_id": trace_id,
                "execution_identity": execution_identity,
                "candidate_id": payload.get("candidate_id"),
                "decision_trace_id": payload.get("decision_trace_id"),
                "brain_score": payload.get("brain_score"),
                "scanner_score": payload.get("scanner_score"),
                "probability": payload.get("probability"),
                "confidence": payload.get("confidence"),
                "scanner": payload.get("scanner"),
                "pattern": payload.get("pattern"),
                "regime": payload.get("regime"),
                "strategy": payload.get("strategy"),
                "specialist_model": payload.get("specialist_model"),
                "scoring_models": payload.get("scoring_models"),
                "intelligence": payload.get("intelligence"),
            }
        else:
            intelligence_ctx = {
                "trace_id": trace_id,
                "execution_identity": execution_identity,
                "candidate_id": getattr(payload, "candidate_id", None),
                "decision_trace_id": getattr(payload, "decision_trace_id", None),
                "brain_score": getattr(payload, "brain_score", None),
                "scanner_score": getattr(payload, "scanner_score", None),
                "probability": getattr(payload, "probability", None),
                "confidence": getattr(payload, "confidence", None),
                "scanner": getattr(payload, "scanner", None),
                "pattern": getattr(payload, "pattern", None),
                "regime": getattr(payload, "regime", None),
                "strategy": getattr(payload, "strategy", None),
                "specialist_model": getattr(payload, "specialist_model", None),
                "scoring_models": getattr(payload, "scoring_models", None),
                "intelligence": getattr(payload, "intelligence", None),
            }

        # ── Extract risk metadata from the payload ──────────────────
        approval_reason = payload.get("approval_reason") if isinstance(payload, dict) else None
        risk_reasons = payload.get("reasons") if isinstance(payload, dict) else None
        rejected_rules = payload.get("rejected_rules") if isinstance(payload, dict) else None

        # Store initial position data as SUBMITTED (complete immutable snapshot)
        position_data = {
            "symbol": execution.symbol,
            "side": side,
            "action": getattr(execution, "action", side),
            "quantity": getattr(execution, "quantity", 0),
            "order_id": order_id,
            "broker_order_id": broker_order_id,
            "exchange_order_id": exchange_order_id,
            "broker": getattr(execution, "broker", "zerodha"),
            "entry_price": None,
            "stop_loss": None,
            "target": None,
            "trailing_sl": None,
            "rr_ratio": None,
            "status": "SUBMITTED",
            "entry_time": datetime.now(timezone.utc).isoformat(),
            "latency_ms": _elapsed,
            "trace_id": trace_id,
            "execution_identity": execution_identity,
            "average_price": 0.0,
            "filled_quantity": 0,
            "remaining_quantity": getattr(execution, "quantity", 0),
            "broker_response": execution.broker_response,
            "instrument": instrument,
            "approval_reason": approval_reason,
            "risk_reasons": risk_reasons,
            "rejected_rules": rejected_rules,
            **intelligence_ctx,
        }
        self.position_manager.store_position(position_key, position_data)

        # Register with OrderStatusTracker (publishes ORDER_SUBMITTED_EVENT)
        if order_id:
            self.order_status_tracker.register_order(
                order_id,
                {
                    "symbol": execution.symbol,
                    "quantity": getattr(execution, "quantity", 0),
                    "price": getattr(execution, "metadata", {}).get("price") or None,  # no default
                    "broker_order_id": broker_order_id,
                    "exchange_order_id": exchange_order_id,
                    "broker": getattr(execution, "broker", "zerodha"),
                    "status": "SUBMITTED",
                },
            )
            # Start polling for status updates
            self.order_status_poller.register_poll(order_id, {
                "symbol": execution.symbol,
            })

        # Also publish a generic execution-created event for compat
        self.bus.publish_threadsafe("EXECUTION_CREATED_EVENT", execution)

    # ------------------------------------------------------------------
    # Order lifecycle event handlers
    # ------------------------------------------------------------------

    def _on_order_filled(self, payload: dict[str, Any]) -> None:
        """Handle ORDER_FILLED_EVENT: promote position from SUBMITTED to OPEN.

        Idempotent — if the position is already OPEN (e.g. broker resends
        a duplicate fill event), this method returns early so SL/Target
        are not recomputed and no duplicate POSITION_OPENED_EVENT is published.
        """
        symbol = payload.get("symbol", "UNKNOWN")
        filled_qty = payload.get("filled_quantity", 0)
        avg_price = payload.get("average_price", 0.0)
        order_id = payload.get("order_id")

        # If symbol is "UNKNOWN" or not found in position_manager, try to resolve via order_id mapping
        if symbol == "UNKNOWN" or symbol not in self.position_manager._positions:
            resolved_symbol = self._order_symbol_map.get(order_id)
            if resolved_symbol:
                symbol = resolved_symbol
                logger.debug(
                    "Resolved symbol via order_id mapping: %s -> %s",
                    order_id,
                    symbol,
                )

        # Resolve side from stored position (critical for SELL positions)
        position = self.position_manager.get_position(symbol)
        side = "BUY"
        if position:
            side = position.get("side", "BUY")

        # --- Idempotency gate: skip if already OPEN ---
        if position and position.get("status") == "OPEN":
            logger.info(
                "ORDER_FILLED_EVENT ignored — position %s already OPEN (duplicate fill)",
                symbol,
            )
            return

        # Update position in PositionManager
        sl_price = self._calculate_sl(avg_price, side) if avg_price > 0 else 0.0
        target_price = self._calculate_target(avg_price, sl_price, side) if avg_price > 0 else 0.0
        trail_sl = self.trailing_stop.calculate(avg_price, avg_price, trail_pct=0.02) if avg_price > 0 else 0.0

        self.position_manager.update_position(symbol, {
            "status": "OPEN",
            "entry_price": avg_price,
            "stop_loss": sl_price,
            "target": target_price,
            "trailing_sl": trail_sl,
            "rr_ratio": self.TARGET_RR,
            "filled_quantity": filled_qty,
            "average_price": avg_price,
            "fill_time": datetime.now(timezone.utc).isoformat(),
        })

        # Stop polling this order
        if order_id:
            self.order_status_poller.unregister_poll(order_id)

        # Sync OrderStatusTracker state from FILLED -> OPEN so tracker
        # and PositionManager stay consistent.
        if order_id:
            self.order_status_tracker.on_status_update(
                order_id,
                {
                    "status": "OPEN",
                    "filled_quantity": filled_qty,
                    "remaining_quantity": 0,
                    "average_price": avg_price,
                },
            )

        self._trace_pipeline_event("layer9.position_opened", 1, symbol)

        # Forward intelligence context from stored position (ensures Layer 6-8
        # data reaches Portfolio, Outcome, Learning, AI, and Dashboard)
        position = self.position_manager.get_position(symbol)
        intelligence_ctx = {
            "trace_id": position.get("trace_id") if position else None,
            "execution_identity": position.get("execution_identity") if position else None,
            "candidate_id": position.get("candidate_id") if position else None,
            "decision_trace_id": position.get("decision_trace_id") if position else None,
            "brain_score": position.get("brain_score") if position else None,
            "scanner_score": position.get("scanner_score") if position else None,
            "probability": position.get("probability") if position else None,
            "confidence": position.get("confidence") if position else None,
            "scanner": position.get("scanner") if position else None,
            "pattern": position.get("pattern") if position else None,
            "regime": position.get("regime") if position else None,
            "strategy": position.get("strategy") if position else None,
            "specialist_model": position.get("specialist_model") if position else None,
            "scoring_models": position.get("scoring_models") if position else None,
            "intelligence": position.get("intelligence") if position else None,
            "broker": position.get("broker") if position else None,
        }

        # Extract instrument from stored position for complete lineage
        position_instrument = position.get("instrument") if position else None

        # Publish POSITION_OPENED_EVENT so downstream layers can react
        event_payload = {
            "symbol": symbol,
            "order_id": order_id,
            "entry_price": avg_price,
            "quantity": filled_qty,
            "stop_loss": sl_price,
            "target": target_price,
            "status": "OPEN",
            "instrument": position_instrument,
            "approval_reason": position.get("approval_reason") if position else None,
            "risk_reasons": position.get("risk_reasons") if position else None,
            **intelligence_ctx,
        }
        self.bus.publish_threadsafe("POSITION_OPENED_EVENT", event_payload)

    def _on_order_rejected(self, payload: dict[str, Any]) -> None:
        """Handle ORDER_REJECTED_EVENT: mark position as REJECTED."""
        symbol = payload.get("symbol", "UNKNOWN")
        order_id = payload.get("order_id")
        reason = payload.get("rejection_reason", "unknown")

        # Resolve symbol via mapping if needed
        if symbol == "UNKNOWN":
            resolved = self._order_symbol_map.get(order_id)
            if resolved:
                symbol = resolved

        self.position_manager.update_position(symbol, {
            "status": "REJECTED",
            "rejection_reason": reason,
            "close_time": datetime.now(timezone.utc).isoformat(),
        })

        if order_id:
            self.order_status_poller.unregister_poll(order_id)

        self._trace_pipeline_event("layer9.order_rejected", 1, symbol)

    def _on_order_cancelled(self, payload: dict[str, Any]) -> None:
        """Handle ORDER_CANCELLED_EVENT: mark position as CLOSED."""
        symbol = payload.get("symbol", "UNKNOWN")
        order_id = payload.get("order_id")

        # Resolve symbol via mapping if needed
        if symbol == "UNKNOWN":
            resolved = self._order_symbol_map.get(order_id)
            if resolved:
                symbol = resolved

        self.position_manager.close_position(symbol)

        if order_id:
            self.order_status_poller.unregister_poll(order_id)

        self._trace_pipeline_event("layer9.order_cancelled", 1, symbol)

    # ------------------------------------------------------------------
    # SL / Target helpers
    # ------------------------------------------------------------------

    def _calculate_sl(self, entry_price: float, side: str) -> float:
        if str(side).upper() == "SELL":
            return self.stop_loss_engine.calculate(entry_price, stop_loss_pct=0.02) + (2 * entry_price * 0.02)
        return self.stop_loss_engine.calculate(entry_price, stop_loss_pct=0.02)

    def _calculate_target(self, entry_price: float, stop_loss: float, side: str) -> float:
        risk_per_unit = abs(entry_price - stop_loss)
        if str(side).upper() == "SELL":
            return entry_price - (risk_per_unit * self.TARGET_RR)
        return entry_price + (risk_per_unit * self.TARGET_RR)

    # ------------------------------------------------------------------
    # Broker info helpers (using the BrokerAccountService)
    # ------------------------------------------------------------------

    def get_latest(self, symbol: str) -> Execution | None:
        return self._cache.get(symbol)

    def _get_broker_service(self) -> Any:
        # Kept for legacy methods that are not yet migrated (e.g., get_orders, get_funds)
        try:
            return deps.get_broker_auth_service()
        except Exception:
            return None

    def get_broker_profile(self) -> dict[str, Any]:
        """Get the broker profile via BrokerAccountService."""
        try:
            broker = deps.get_broker_account_service()
            return broker.get_profile() or {}
        except Exception:
            logger.exception("Failed to get broker profile")
            return {}

    def get_positions(self) -> list[dict[str, Any]]:
        """Get current broker positions via BrokerAccountService."""
        try:
            broker = deps.get_broker_account_service()
            return broker.get_positions() or []
        except Exception:
            logger.exception("Failed to get broker positions")
            return []

    def get_holdings(self) -> list[dict[str, Any]]:
        """Get current holdings via BrokerAccountService."""
        try:
            broker = deps.get_broker_account_service()
            return broker.get_holdings() or []
        except Exception:
            logger.exception("Failed to get broker holdings")
            return []

    def get_orders(self) -> list[dict[str, Any]]:
        """Get order history via legacy broker service (kept for compat)."""
        try:
            service = self._get_broker_service()
            if service is None:
                return []
            orders = getattr(service, "get_orders", None)
            if callable(orders):
                return orders() or []
            return []
        except Exception:
            logger.exception("Failed to get broker orders")
            return []

    def get_margins(self) -> dict[str, Any]:
        """Get margin data via BrokerAccountService."""
        try:
            broker = deps.get_broker_account_service()
            return broker.get_margins() or {}
        except Exception:
            logger.exception("Failed to get broker margins")
            return {}

    def get_funds(self) -> dict[str, Any]:
        """Get funds via legacy broker service (kept for compat)."""
        try:
            service = self._get_broker_service()
            if service is None:
                return {}
            funds = getattr(service, "get_funds", None)
            if callable(funds):
                return funds() or {}
            return {}
        except Exception:
            logger.exception("Failed to get broker funds")
            return {}

    def get_session(self) -> dict[str, Any] | None:
        """Get session via legacy broker service (kept for compat)."""
        try:
            service = self._get_broker_service()
            if service is None:
                return None
            session = getattr(service, "get_session", None)
            if callable(session):
                return session() or None
            return None
        except Exception:
            logger.exception("Failed to get broker session")
            return None

    def get_login_status(self) -> dict[str, Any]:
        try:
            session = self.get_session() or {}
            token = session.get("access_token") or session.get("token")
            return {
                "logged_in": bool(token),
                "status": "logged_in" if token else "offline",
                "mode": "live" if token else "offline",
            }
        except Exception:
            logger.exception("Failed to get login status")
            return {"logged_in": False, "status": "offline", "mode": "offline"}

    def get_token_validity(self) -> dict[str, Any]:
        try:
            session = self.get_session() or {}
            token = session.get("access_token") or session.get("token")
            return {"valid": bool(token), "token": bool(token)}
        except Exception:
            logger.exception("Failed to get token validity")
            return {"valid": False, "token": False}

    def get_broker_status(self) -> str:
        """Get broker connectivity status."""
        try:
            service = self._get_broker_service()
            kite = getattr(service, "kite", None)
            if kite is None:
                return "DISCONNECTED"
            kite.profile()
            return "CONNECTED"
        except Exception:
            logger.exception("Failed to get broker status")
            return "DISCONNECTED"

    def get_account_summary(self) -> dict[str, Any]:
        """
        Get account summary (capital, margin, daily PnL) via BrokerAccountService.

        This replaces direct Kite calls with the cached broker service.
        """
        capital = None
        available_margin = None
        daily_pnl = None

        try:
            broker = deps.get_broker_account_service()
            margins = broker.get_margins() or {}
            equity = margins.get("equity", {}) if isinstance(margins, dict) else {}
            available = equity.get("available", {}) if isinstance(equity, dict) else {}
            capital = available.get("live_balance") or available.get("cash")
            available_margin = available.get("cash")
        except Exception:
            logger.exception("Failed to get margins from BrokerAccountService")
            # Fallback to legacy method if the broker service fails
            try:
                service = self._get_broker_service()
                if service is not None:
                    kite = getattr(service, "kite", None)
                    if kite is not None:
                        margins = kite.margins()
                        equity = margins.get("equity", {}) if isinstance(margins, dict) else {}
                        available = equity.get("available", {}) if isinstance(equity, dict) else {}
                        capital = available.get("live_balance") or available.get("cash")
                        available_margin = available.get("cash")
            except Exception:
                logger.exception("Failed to get margins from legacy broker service")

        try:
            broker = deps.get_broker_account_service()
            positions_data = broker.get_positions() or {}
            day = positions_data.get("day", []) if isinstance(positions_data, dict) else []
            if isinstance(day, list):
                daily_pnl = sum(float(p.get("pnl", 0) or 0) for p in day if isinstance(p, dict))
        except Exception:
            logger.exception("Failed to get positions from BrokerAccountService")
            # Fallback to legacy method
            try:
                service = self._get_broker_service()
                if service is not None:
                    kite = getattr(service, "kite", None)
                    if kite is not None:
                        positions = kite.positions()
                        day = positions.get("day", []) if isinstance(positions, dict) else []
                        if isinstance(day, list):
                            daily_pnl = sum(float(p.get("pnl", 0) or 0) for p in day if isinstance(p, dict))
            except Exception:
                logger.exception("Failed to get positions from legacy broker service")

        return {
            "capital": capital,
            "availableMargin": available_margin,
            "dailyPnL": daily_pnl,
        }
