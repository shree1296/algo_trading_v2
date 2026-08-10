from __future__ import annotations

import time
from typing import Any

from backend_v2.core.contracts import Signal
from backend_v2.core.rejection_rules import SignalRule
from backend_v2.core.logger import get_logger

from .confirmation_engine import ConfirmationEngine
from .entry_signal import EntrySignal
from .exit_signal import ExitSignal
from .risk_filter import RiskFilter

logger = get_logger(__name__)


class SignalEngine:
    """Coordinate risk filtering, confirmation, and entry/exit decisioning.

    Entry is permitted only when ALL of the following are true:
        - win_probability/probability >= minimum_entry_probability
        - brain_score >= minimum_brain_score
        - confidence >= minimum_confidence

    If any of these conditions is not met, the engine produces an exit/neutral signal.
    All upstream context (instrument, candidate_id, trace_id, etc.) is
    propagated to the final Signal for full traceability.
    """

    def __init__(
        self,
        entry_signal: EntrySignal | None = None,
        exit_signal: ExitSignal | None = None,
        risk_filter: RiskFilter | None = None,
        confirmation_engine: ConfirmationEngine | None = None,
        minimum_entry_probability: float = 55.0,
        minimum_brain_score: float = 50.0,
        minimum_confidence: float = 50.0,
    ) -> None:
        if entry_signal is None:
            raise RuntimeError("SignalEngine requires injected EntrySignal.")
        if exit_signal is None:
            raise RuntimeError("SignalEngine requires injected ExitSignal.")
        if risk_filter is None:
            raise RuntimeError("SignalEngine requires injected RiskFilter.")
        if confirmation_engine is None:
            raise RuntimeError("SignalEngine requires injected ConfirmationEngine.")

        self.entry_signal = entry_signal
        self.exit_signal = exit_signal
        self.risk_filter = risk_filter
        self.confirmation_engine = confirmation_engine
        self.minimum_entry_probability = minimum_entry_probability
        self.minimum_brain_score = minimum_brain_score
        self.minimum_confidence = minimum_confidence

    # ── Private helpers ──────────────────────────────────────────────

    def _run_risk_filter(self, payload: dict[str, Any]) -> tuple[dict[str, Any], float]:
        """Run risk filter and return (result, latency_ms)."""
        _t0 = time.perf_counter()
        result = self.risk_filter.evaluate(payload)
        latency = round((time.perf_counter() - _t0) * 1000.0, 3)
        return result, latency

    def _run_confirmation(self, payload: dict[str, Any]) -> tuple[dict[str, Any], float]:
        """Run confirmation engine and return (result, latency_ms)."""
        _t0 = time.perf_counter()
        result = self.confirmation_engine.evaluate(payload)
        latency = round((time.perf_counter() - _t0) * 1000.0, 3)
        return result, latency

    def _generate_trade_signal(self, payload: dict[str, Any]) -> tuple[Signal, float]:
        """
        Generate entry or exit signal based on ALL three thresholds:
            - probability >= minimum_entry_probability
            - brain_score >= minimum_brain_score
            - confidence >= minimum_confidence

        If any condition fails, the engine produces an exit/neutral signal.
        """
        probability = float(payload.get("win_probability") or payload.get("probability") or 0.0)
        brain_score = float(payload.get("brain_score") or 0.0)
        confidence = float(payload.get("confidence") or 0.0)

        # Check all three thresholds
        if (
            probability >= self.minimum_entry_probability
            and brain_score >= self.minimum_brain_score
            and confidence >= self.minimum_confidence
        ):
            _t0 = time.perf_counter()
            signal = self.entry_signal.evaluate(payload)
            latency = round((time.perf_counter() - _t0) * 1000.0, 3)
            return signal, latency
        else:
            _t0 = time.perf_counter()
            signal = self.exit_signal.evaluate(payload)
            latency = round((time.perf_counter() - _t0) * 1000.0, 3)
            return signal, latency

    def _extract_context(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Extract upstream context fields for propagation."""
        context = {}
        for key in ("instrument", "candidate_id", "trace_id", "underlying_metadata", "feature_metadata"):
            if key in payload:
                context[key] = payload[key]
        return context

    def _attach_observability_metadata(
        self,
        signal: Signal,
        payload: dict[str, Any],
        confirm_result: dict[str, Any],
    ) -> None:
        """Attach pure-observability metadata to a successful signal.

        This does NOT change any trading logic, threshold, or probability.
        It only enriches the signal contract with traceability fields so the
        dashboard and downstream consumers can explain *why* a signal was
        confirmed and how it resolved conflicting signals.

        ``confirmed`` is set True only for actionable BUY/SELL signals; it
        remains False for NEUTRAL/no-trade decisions.
        """
        if getattr(signal, "action", None) not in ("BUY", "SELL"):
            return

        signal.confirmed = True
        signal.trace_id = payload.get("trace_id")
        signal.signal_version = "1.0"

        meta = signal.metadata if isinstance(signal.metadata, dict) else {}
        meta.setdefault("confirmation_reason", "; ".join(confirm_result.get("checks", [])) or "confirmed")
        meta.setdefault("conflict_resolution", "NONE")
        meta.setdefault("signal_quality", signal.strength)
        meta.setdefault("decision_trace", {
            "engine": "SignalEngine",
            "risk_filter_passed": True,
            "confirmation_passed": True,
            "entry_action": signal.action,
        })
        meta.setdefault("signal_version", "1.0")
        signal.metadata = meta

    # ── Public orchestration ─────────────────────────────────────────

    def generate_signal(self, payload: dict[str, Any]) -> Signal:
        """Generate a Signal by orchestrating risk, confirmation, and entry/exit logic.

        All upstream context is propagated to the Signal's metadata for full traceability.
        """
        symbol = payload.get("symbol") or "UNKNOWN"
        context = self._extract_context(payload)

        # ── Stage 1: Risk filter ─────────────────────────────────────
        risk_result, risk_latency = self._run_risk_filter(payload)
        if not risk_result["passed"]:
            reasons = risk_result.get("reasons", [])
            meta = {
                "rejection": {
                    "stage": "Risk Filter",
                    "rule": SignalRule.RISK_FILTER_FAILED,
                    "reason": "; ".join(reasons) if reasons else "Risk filter failed",
                },
                "risk_filter_latency_ms": risk_latency,
                **context,
            }
            return Signal(symbol=symbol, action="NEUTRAL", strength=0.0, metadata=meta)

        # ── Stage 2: Confirmation engine ─────────────────────────────
        confirm_result, confirm_latency = self._run_confirmation(payload)
        if not confirm_result["passed"]:
            meta = {
                "rejection": {
                    "stage": "Confirmation Engine",
                    "rule": SignalRule.CONFIRMATION_FAILED,
                    "reason": f"Confirmation checks failed: {confirm_result.get('checks', [])}",
                },
                "risk_filter_latency_ms": risk_latency,
                "confirmation_latency_ms": confirm_latency,
                **context,
            }
            return Signal(symbol=symbol, action="NEUTRAL", strength=0.0, metadata=meta)

        # ── Stage 3: Entry / Exit signal (using all three thresholds) ──
        signal, entry_latency = self._generate_trade_signal(payload)

        # ── Attach pure-observability metadata (confirmed + traceability) ──
        self._attach_observability_metadata(signal, payload, confirm_result)

        # ── Attach latencies and context to the Signal's metadata ────
        existing_meta = getattr(signal, "metadata", None) or {}
        if isinstance(existing_meta, dict):
            existing_meta["risk_filter_latency_ms"] = risk_latency
            existing_meta["confirmation_latency_ms"] = confirm_latency
            existing_meta["entry_evaluation_latency_ms"] = entry_latency
            # Add context if not already present
            for key, value in context.items():
                if key not in existing_meta:
                    existing_meta[key] = value

        # Return the signal (it already has its own metadata merged)
        return signal

    # ── Runtime info ────────────────────────────────────────────────

    def get_runtime(self) -> dict[str, Any]:
        """Return engine configuration and component IDs."""
        return {
            "engine_type": "SignalEngine",
            "entry_signal_id": id(self.entry_signal),
            "exit_signal_id": id(self.exit_signal),
            "risk_filter_id": id(self.risk_filter),
            "confirmation_engine_id": id(self.confirmation_engine),
            "minimum_entry_probability": self.minimum_entry_probability,
            "minimum_brain_score": self.minimum_brain_score,
            "minimum_confidence": self.minimum_confidence,
        }
