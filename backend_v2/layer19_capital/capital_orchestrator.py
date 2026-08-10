"""
[DEPRECATED] LEGACY / NON-LIVE / ORPHANED

CAP-003 / C2 disposition:
    This module is NOT part of the live capital ownership path. It is a thin,
    orphaned event-bridge between LiquidityFilter and ExecutionManager that is
    NOT registered in the live lifecycle and NOT wired via any initialize()
    call in the producer path. It bridges the legacy event-bus capital flow
    (LIQUIDITY_APPROVED_EVENT -> CAPITAL_ALLOCATED/CAPITAL_REJECTED_EVENT).

WARNING (CAP-003 shadow-capital hazard):
    The ``capital_manager`` property falls back to the LAYER 8 CapitalManager
    when ``container.resolve("capital_manager")`` fails. Layer 8 capital is NO
    LONGER canonical. Do NOT rely on (or re-wire) this fallback — Layer 19 is
    the SOLE capital authority.

DO NOT USE FOR LIVE CAPITAL OWNERSHIP.

CANONICAL OWNER (ENG.CAPITAL / Layer 19):
    Layer 19 = SOLE capital authority.
        backend_v2/layer19_capital/  -> CapitalEngine / CapitalManager /
                                         CapitalAllocationResult
    Capital allocation now flows through CapitalEngine.allocate() producing a
    read-only CapitalAllocationResult (not the legacy event-bus orchestration).

Retained in-tree temporarily for compatibility/audit/history. Deletion is
intentionally deferred until a later cleanup phase. Do NOT use this module
for any live capital ownership; do NOT re-wire its fallback to Layer 8.
"""

from __future__ import annotations

import logging
import time
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.bot_log_events import (
    LIQUIDITY_APPROVED_EVENT,
    CAPITAL_ALLOCATED_EVENT,
    CAPITAL_REJECTED_EVENT,
)

logger = logging.getLogger(__name__)


class CapitalOrchestrator:
    """Thin orchestrator that bridges LiquidityFilter -> CapitalManager -> ExecutionManager.

    Subscribes to LIQUIDITY_APPROVED_EVENT (NOT RISK_APPROVED_EVENT).
    Publishes CAPITAL_ALLOCATED_EVENT or CAPITAL_REJECTED_EVENT.

    CRITICAL: No capital logic here — all capital decisions delegated to CapitalManager.
    """

    def __init__(self, capital_manager: Any = None) -> None:
        self._capital_manager = capital_manager
        self._initialized = False
        self._allocated_count = 0
        self._rejected_count = 0

    @property
    def capital_manager(self) -> Any:
        """Lazy resolve CapitalManager from dependency container."""
        if self._capital_manager is None:
            try:
                from backend_v2.core import dependencies as deps
                container = deps.get_container()
                self._capital_manager = container.resolve("capital_manager")
            except Exception:
                from backend_v2.layer8_risk.capital_manager import CapitalManager
                self._capital_manager = CapitalManager()
        return self._capital_manager

    def initialize(self) -> None:
        """Subscribe to LIQUIDITY_APPROVED_EVENT."""
        if self._initialized:
            return
        event_bus.subscribe(LIQUIDITY_APPROVED_EVENT, self._on_liquidity_approved)
        self._initialized = True
        logger.info("CapitalOrchestrator initialized — subscribed to LIQUIDITY_APPROVED_EVENT")

    def _on_liquidity_approved(self, payload: Any) -> None:
        """Handle LIQUIDITY_APPROVED_EVENT — check capital allocation."""
        _t0 = time.perf_counter()

        if not isinstance(payload, dict):
            logger.warning("CapitalOrchestrator received non-dict payload")
            return

        symbol = payload.get("symbol", "UNKNOWN")
        action = payload.get("action", "BUY")
        trace_id = payload.get("trace_id")

        # Determine estimated margin from payload
        estimated_margin = float(payload.get("estimated_margin") or 0.0)
        if estimated_margin <= 0:
            cm = self.capital_manager
            estimated_margin = cm.max_capital * cm.risk_per_trade_pct

        estimated_exposure = float(payload.get("estimated_exposure") or 0.0)

        # Delegate to CapitalManager — thin call, no logic here
        capital_ok, capital_reason = self.capital_manager.can_allocate(
            estimated_margin, estimated_exposure
        )

        elapsed_ms = round((time.perf_counter() - _t0) * 1000.0, 3)

        # Common event metadata
        common = {
            "trace_id": trace_id,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.", time.gmtime()) + f"{time.time() % 1:.3f}".split(".")[1] + "Z",
            "symbol": symbol,
            "action": action,
            "correlation_id": payload.get("correlation_id"),
            "pipeline_stage": "CapitalOrchestrator",
            "latency_ms": elapsed_ms,
        }

        if capital_ok:
            self._allocated_count += 1
            allocated_payload = {
                **common,
                "allocated_capital": estimated_margin,
                "estimated_exposure": estimated_exposure,
                "available_capital": self.capital_manager.available_capital,
                "capital_check": "PASS",
            }
            # Forward upstream intelligence context
            for key in ("probability", "confidence", "brain_score", "scanner_score",
                        "instrument", "scanner", "strategy", "pattern", "regime",
                        "liquidity_checks", "approval_reason", "reasons",
                        "intelligence", "specialist_model", "scoring_models", "candidate_id",
                        "metadata", "upstream_latencies"):
                if key in payload and key not in allocated_payload:
                    allocated_payload[key] = payload[key]
            event_bus.publish_threadsafe(CAPITAL_ALLOCATED_EVENT, allocated_payload)
            logger.info("CapitalOrchestrator ALLOCATED %s for %s", estimated_margin, symbol)
        else:
            self._rejected_count += 1
            rejected_payload = {
                **common,
                "estimated_margin": estimated_margin,
                "estimated_exposure": estimated_exposure,
                "rejected_by": "CapitalOrchestrator",
                "rejection": {
                    "stage": "CapitalOrchestrator",
                    "rule": "CAPITAL_ALLOCATION",
                    "reason": capital_reason or "capital limit exceeded",
                },
                "reasons": [capital_reason or "capital limit exceeded"],
            }
            event_bus.publish_threadsafe(CAPITAL_REJECTED_EVENT, rejected_payload)
            logger.warning("CapitalOrchestrator REJECTED for %s: %s", symbol, capital_reason)
