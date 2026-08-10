"""Risk manager — adds duplicate position conflict check before approving."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any

from backend_v2.core.contracts import Signal
from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from backend_v2.core.rejection_rules import RiskRule
from backend_v2.core.bot_log_events import RISK_ENGINE_INVOKED
from backend_v2.core import dependencies as deps

from backend_v2.layer9_execution.position_manager import extract_instrument_from_payload

from .risk_engine import RiskEngine

logger = get_logger(__name__)


class RiskManager:
    """Subscribe to signal events and publish risk approval events.

    Checks before approving:
      1. RiskEngine evaluation (signal quality + liquidity)
      2. No existing open position for the same instrument identity
         (symbol + option_type + strike + expiry — see build_instrument_key)
    """

    def __init__(self, bus: Any = None, risk_engine: RiskEngine | None = None) -> None:
        self.bus = bus or event_bus
        if risk_engine is None:
            raise RuntimeError(
                "RiskManager requires injected RiskEngine from LifecycleManager."
            )

        self.risk_engine = risk_engine
        self._initialized = False
        self._cache: dict[str, dict[str, Any]] = {}
        self._risk_evaluated_count = 0
        self._risk_approved_count = 0
        self._risk_blocked_count = 0
        self._last_symbol = None
        self._last_timestamp = None

    def _trace_pipeline_event(self, stage: str, count: int, symbol: Any = None, timestamp: Any = None) -> None:
        print(f"TRACE stage={stage} count={count} last_symbol={symbol or '-'} timestamp={timestamp or datetime.utcnow().isoformat()}")

    def _get_position_manager(self) -> Any | None:
        """Lazily resolve PositionManager from dependency container.

        PositionManager is registered during Layer 9 initialization,
        which runs before any signal can flow through the pipeline.
        """
        try:
            container = deps.get_container()
            return container.resolve("position_manager")
        except Exception:
            return None

    def _has_open_position(self, symbol: str) -> bool:
        """Check if there is already an open position for this symbol."""
        pm = self._get_position_manager()
        if pm is None:
            return False
        try:
            return pm.has_open_position(symbol)
        except Exception:
            return False

    def initialize(self) -> None:
        if self._initialized:
            return
        self.bus.subscribe("SIGNAL_GENERATED_EVENT", self.handle_signal)
        self._initialized = True

    def _extract_latencies(self, payload: Signal | dict[str, Any]) -> dict[str, float | None]:
        """Pull upstream latency metrics from the incoming payload."""
        if isinstance(payload, dict):
            return {
                "signal_latency_ms": payload.get("latency_ms"),
                "probability_latency_ms": payload.get("probability_latency_ms"),
                "risk_filter_latency_ms": payload.get("risk_filter_latency_ms"),
                "confirmation_latency_ms": payload.get("confirmation_latency_ms"),
                "entry_evaluation_latency_ms": payload.get("entry_evaluation_latency_ms"),
            }
        return {
            "signal_latency_ms": getattr(payload, "latency_ms", None),
            "probability_latency_ms": getattr(payload, "probability_latency_ms", None),
            "risk_filter_latency_ms": getattr(payload, "risk_filter_latency_ms", None),
            "confirmation_latency_ms": getattr(payload, "confirmation_latency_ms", None),
            "entry_evaluation_latency_ms": getattr(payload, "entry_evaluation_latency_ms", None),
        }

    def handle_signal(self, payload: Signal | dict[str, Any]) -> None:
        if not isinstance(payload, (Signal, dict)):
            return

        # Extract symbol and trace_id
        symbol = None
        trace_id = None
        if isinstance(payload, dict):
            symbol = payload.get("symbol", "UNKNOWN")
            trace_id = payload.get("trace_id")
        else:
            symbol = payload.symbol
            trace_id = getattr(payload, "trace_id", None)

        # ── Strict trace_id enforcement ──────────────────────────────
        # Never generate a new trace_id at Layer 8. If the upstream payload
        # is missing it, this is a pipeline integrity failure — reject.
        if not trace_id:
            logger.error(
                "Missing trace_id in SIGNAL_GENERATED_EVENT for symbol=%s — rejecting payload",
                symbol,
            )
            self.bus.publish_threadsafe("RISK_BLOCKED_EVENT", {
                "approved": False,
                "symbol": symbol,
                "action": "NEUTRAL",
                "reasons": ["missing trace_id — pipeline integrity failure"],
                "rejected_by": "RiskManager",
                "rejection": {
                    "stage": "RiskManager",
                    "reason": "missing trace_id",
                },
                "trace_id": None,
            })
            return

        self.bus.publish_threadsafe(
            RISK_ENGINE_INVOKED,
            {
                "symbol": symbol,
                "trace_id": trace_id,
                "message": f"Risk Engine started for {symbol}",
            },
        )

        # Capture upstream latencies from the incoming payload
        latencies = self._extract_latencies(payload)

        # Measure total risk layer latency
        _t0 = time.perf_counter()

        # Convert payload to dict for consistent extraction
        payload_dict: dict[str, Any] = (
            payload if isinstance(payload, dict) else {
                "symbol": payload.symbol,
                "action": payload.action,
            }
        )
        if not isinstance(payload, dict) and hasattr(payload, "metadata"):
            payload_dict["metadata"] = payload.metadata

        # Build composite instrument key (symbol + option_type + strike + expiry)
        instr_key = extract_instrument_from_payload(payload_dict)

        # Step 1: Check for duplicate position (by full instrument identity)
        if self._has_open_position(instr_key):
            self._risk_blocked_count += 1
            self._trace_pipeline_event(
                "layer8.risk_blocked_duplicate",
                self._risk_blocked_count,
                symbol,
            )
            risk_latency = round((time.perf_counter() - _t0) * 1000.0, 3)
            decision = {
                "approved": False,
                "symbol": symbol,
                "action": "NEUTRAL",
                "reasons": ["position already open for " + symbol],
                "rejected_by": "Risk Engine",
                "rejection": {
                    "stage": "Risk Engine",
                    "rule": RiskRule.DUPLICATE_POSITION,
                    "reason": f"Position already open for {symbol}",
                },
                "rejected_rules": [RiskRule.DUPLICATE_POSITION],
                "trace_id": trace_id,
                "max_risk": 0,
                "max_exposure": 0,
                "risk_latency_ms": risk_latency,
                **latencies,
            }
            for key in ("instrument", "metadata", "scanner", "scanner_score", "strategy", "pattern", "regime", "probability", "confidence", "brain_score", "intelligence"):
                if key in payload_dict:
                    decision[key] = payload_dict[key]
            self._cache[symbol] = decision
            self.bus.publish_threadsafe("RISK_BLOCKED_EVENT", decision)
            return

        # Step 2: Run risk engine evaluation
        decision = self.risk_engine.evaluate(payload)
        risk_latency = round((time.perf_counter() - _t0) * 1000.0, 3)
        self._risk_evaluated_count += 1

        self._last_symbol = decision.get("symbol")
        self._last_timestamp = decision.get("timestamp")
        self._trace_pipeline_event(
            "layer8.risk_evaluated",
            self._risk_evaluated_count,
            self._last_symbol,
            self._last_timestamp,
        )

        # Attach trace_id, rejection metadata, and full pipeline latencies to the decision
        decision["trace_id"] = trace_id
        decision["rejected_by"] = "Risk Engine"
        decision["risk_latency_ms"] = risk_latency
        for k, v in latencies.items():
            if v is not None and k not in decision:
                decision[k] = v
        for key in ("instrument", "metadata", "scanner", "scanner_score", "strategy", "pattern", "regime", "probability", "confidence", "brain_score", "intelligence"):
            if key in payload_dict and key not in decision:
                decision[key] = payload_dict[key]

        if not decision["approved"]:
            decision["rejection"] = {
                "stage": "Risk Engine",
                "rule": ";".join(decision.get("rejected_rules", [])),
                "reason": "; ".join(decision.get("reasons", [])),
            }

        self._cache[decision["symbol"]] = decision

        if decision["approved"]:
            self._risk_approved_count += 1
            self._trace_pipeline_event(
                "layer8.risk_approved",
                self._risk_approved_count,
                self._last_symbol,
                self._last_timestamp,
            )
            self.bus.publish_threadsafe("RISK_APPROVED_EVENT", decision)
        else:
            self._risk_blocked_count += 1
            self._trace_pipeline_event(
                "layer8.risk_blocked",
                self._risk_blocked_count,
                self._last_symbol,
            )
            self.bus.publish_threadsafe("RISK_BLOCKED_EVENT", decision)

    def get_latest(self, symbol: str) -> dict[str, Any] | None:
        return self._cache.get(symbol)

