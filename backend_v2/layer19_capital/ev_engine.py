"""EV Engine — Layer 19 SINGLE owner of expected-value computation.

The EV Engine is the first-class profitability engine for ROMALA AI. Every
downstream component (OpportunityAllocator, CapitalCompetition, CapitalEngine,
RiskEngine, ExplainabilityEngine, OpportunitiesService) consumes EV from here —
never confidence, never scanner score, never signal strength.

Formula (Companion Spec 4 — Decision Registry F_EV):

    EV = (WinProbability x AverageWin)
       - (LossProbability x AverageLoss)
       - (SlippageEstimate + FeesEstimate)

    WinProbability  = calibration-adjusted probability (0..1)
    LossProbability = 1 - WinProbability
    AverageWin      = per-unit reward (|target - entry| / entry), or historical avg_win
    AverageLoss     = per-unit risk  (|entry - stop| / entry), or historical avg_loss
    Costs           = slippage + fees (per-unit fraction)

Confidence dampening: ev *= (0.5 + confidence / 200). EV is emitted on a 0-100
percent scale (ev * 100) for backward compatibility with the frontend contract
thresholds (>5 / >8 / >10).

Decision Intelligence (single owner): Trade / Reject / Delay / Monitor.
"""

from __future__ import annotations

import math
import threading
import time
from typing import Any, Optional

from backend_v2.core.logger import get_logger
from backend_v2.core.trace_id_service import trace_id_service

from .decision_trace import DecisionState, DecisionTrace
from .ev_repository import EVRepository
from .expected_value_models import ExpectedValueResult

logger = get_logger(__name__)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _strict_positive_finite(value: Any) -> float | None:
    """Return ``value`` as a float iff it is numeric, finite and > 0.

    B5 entry-price contract: ``None`` is returned for missing, non-numeric,
    non-finite or non-positive values so a caller can treat it as invalid
    instead of silently falling back to another price source.
    """
    if value is None:
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(parsed) or parsed <= 0:
        return None
    return parsed


class EVEngine:
    """Compute and reason about expected value. Single Layer 19 owner."""

    def __init__(
        self,
        repository: EVRepository | None = None,
        min_ev: float = 1.0,
        min_decision_score: float = 50.0,
        default_slippage_pct: float = 0.05,
        default_fees_pct: float = 0.03,
    ) -> None:
        self._lock = threading.RLock()
        self.repository = repository or EVRepository()
        self.min_ev = min_ev                # 0-100 scale threshold
        self.min_decision_score = min_decision_score
        self.default_slippage_pct = default_slippage_pct
        self.default_fees_pct = default_fees_pct

    # ------------------------------------------------------------------
    # Core EV computation — single source of truth
    # ------------------------------------------------------------------
    def compute_ev(
        self,
        payload: dict[str, Any] | None,
        decision_artifact_id: str | None = None,
        entry_price: float | None = None,
    ) -> ExpectedValueResult:
        """Compute EV for a single opportunity. Returns the typed result.

        If `decision_artifact_id` is provided, it is used as the DecisionTrace
        trace_id (canonical identity). Otherwise, a fallback is derived from
        opportunity_id or timestamp (backward compatible).

        B5 entry-price contract: when `entry_price` is supplied explicitly
        (the strategy-defined live entry), it is the ONLY price accepted for
        the EV entry term. ltp/spot/entry are never allowed to substitute for
        it. A missing/non-numeric/non-finite/<=0 `entry_price` yields
        ``INSUFFICIENT_DATA`` with NO DecisionTrace (no artifact, no EV
        decision). When `entry_price` is not supplied (legacy callers), the
        historical fallback chain is preserved for backward compatibility.

        Never fabricates: unavailable authoritative inputs yield ``None``
        numeric fields and ``calculation_status=INSUFFICIENT_DATA``.
        """
        with self._lock:
            if not payload or not isinstance(payload, dict):
                return ExpectedValueResult(
                    calculation_status="INSUFFICIENT_DATA",
                    decision="MONITOR",
                    reasoning={"reason": "missing or invalid payload"},
                )

            probability = _safe_float(payload.get("probability"))
            confidence = _safe_float(payload.get("confidence"))

            # ---- B5: explicit strategy entry price ----
            # When the caller passes entry_price explicitly, it is the ONLY
            # entry source. ltp / spot / entry must never become entry_price.
            if entry_price is not None:
                entry = _strict_positive_finite(entry_price)
                if entry is None:
                    return ExpectedValueResult(
                        calculation_status="INSUFFICIENT_DATA",
                        decision="MONITOR",
                        reasoning={
                            "reason": "entry_price must be a finite positive number",
                            "entry_price_rejected": True,
                        },
                    )
            else:
                # Legacy backward-compatible fallback chain (non-B5 callers).
                entry = _safe_float(
                    payload.get("entry")
                    or payload.get("entry_price")
                    or payload.get("spot")
                    or payload.get("ltp")
                )

            target = _safe_float(payload.get("target") or payload.get("target1"))
            stop_loss = _safe_float(payload.get("stop_loss") or payload.get("stopLoss") or payload.get("stoploss"))

            # Historical performance (Learning/Analytics) — optional override.
            avg_win_hist = _safe_float(payload.get("average_win"))
            avg_loss_hist = _safe_float(payload.get("average_loss"))
            slippage = _safe_float(payload.get("slippage_estimate") or payload.get("slippage"))
            fees = _safe_float(payload.get("fees") or payload.get("fees_estimate"))

            # Costs default to configured estimates when not provided.
            slippage = slippage if payload.get("slippage_estimate") is not None or payload.get("slippage") is not None else _safe_float(self.default_slippage_pct) / 100.0
            fees = fees if payload.get("fees") is not None or payload.get("fees_estimate") is not None else _safe_float(self.default_fees_pct) / 100.0

            symbol = payload.get("symbol") or "UNKNOWN"
            opp_id = payload.get("opportunity_id") or payload.get("candidate_id") or payload.get("id")

            # --- Guards: probability + entry are required for meaningful EV ---
            if probability <= 0 or entry <= 0:
                return ExpectedValueResult(
                    opportunity_id=opp_id,
                    symbol=symbol,
                    calculation_status="INSUFFICIENT_DATA",
                    decision="MONITOR",
                    reasoning={
                        "reason": "probability and entry required for EV",
                        "probability_available": probability > 0,
                        "entry_available": entry > 0,
                    },
                )

            win_probability = min(max(probability / 100.0, 0.0), 1.0)
            loss_probability = 1.0 - win_probability

            # Reward / risk — per-unit, from targets or historical averages.
            if entry > 0 and target > 0:
                average_win = abs(target - entry) / entry
            elif avg_win_hist > 0:
                average_win = avg_win_hist
            else:
                average_win = 0.0

            if entry > 0 and stop_loss > 0:
                average_loss = abs(entry - stop_loss) / entry
            elif avg_loss_hist > 0:
                average_loss = avg_loss_hist
            else:
                average_loss = 0.0

            # --- Expected value (risk-neutral expectancy) ---
            ev_decimal = (
                (win_probability * average_win)
                - (loss_probability * average_loss)
                - (slippage + fees)
            )

            # Confidence dampening keeps EV comparable across the universe.
            dampening = 0.5 + confidence / 200.0
            ev_decimal *= dampening

            # Emit on 0-100 percent scale (backward compatible with frontend).
            ev = round(ev_decimal * 100.0, 2)

            # --- Decision intelligence (single owner) ---
            decision, decision_score, reasoning = self._decide(
                ev=ev,
                probability=probability,
                confidence=confidence,
                risk=payload.get("risk"),
                approved=payload.get("approved", True),
                rejected=payload.get("rejected", False),
            )

            # Canonical decision contract: derive the API-facing decision_state
            # from the legacy internal decision.
            decision_state = DecisionState.from_legacy(decision).value

            # ---- B5: Use explicit decision_artifact_id if provided ----
            if decision_artifact_id:
                trace_id = decision_artifact_id
            else:
                # Fallback for backward compatibility (derived from opp_id or timestamp)
                trace_id = str(opp_id) if opp_id else f"ev_{int(time.time() * 1000)}"

            # Phase 2C (B1): explicit reference to the live lifecycle trace.
            lifecycle_trace_id = trace_id_service.current_id

            decision_trace = DecisionTrace(
                trace_id=trace_id,
                opportunity_id=str(opp_id) if opp_id else None,
                symbol=symbol,
                strategy=payload.get("strategy") or payload.get("strategy_name"),
                confidence=confidence if confidence else None,
                reasoning=reasoning,
                decision_state=decision_state,
                decision_version="ev_f1",
                probability=probability,
                expected_value=ev,
                risk_score=(payload.get("risk_score") if payload.get("risk_score") is not None else None),
                capital_score=(payload.get("capital_score") if payload.get("capital_score") is not None else None),
                allocation_rank=(payload.get("allocation_rank") if payload.get("allocation_rank") is not None else None),
                rejection_reason=reasoning.get("reason") if decision_state == "REJECT" else None,
                selected_features=tuple(payload.get("selected_features") or ()),
                model_version="ev_f1",
                lifecycle_trace_id=lifecycle_trace_id,
            )

            result = ExpectedValueResult(
                ev=ev,
                ev_decimal=round(ev_decimal, 4),
                expected_value=ev,
                win_probability=round(win_probability, 4),
                loss_probability=round(loss_probability, 4),
                average_win=round(average_win, 4),
                average_loss=round(average_loss, 4),
                slippage_estimate=round(slippage, 4),
                fees_estimate=round(fees, 4),
                confidence_dampening=round(dampening, 4),
                decision_score=decision_score,
                decision=decision,
                decision_state=decision_state,
                decision_trace=decision_trace,
                reasoning=reasoning,
                opportunity_id=opp_id,
                symbol=symbol,
                calculation_status="SUCCESS",
            )

            # Persist for calibration / learning (append-only).
            try:
                self.repository.save(result.to_dict())
            except Exception:  # noqa: BLE001
                logger.exception("EVEngine failed to persist EV record")

            return result

    # ------------------------------------------------------------------
    # Decision intelligence
    # ------------------------------------------------------------------
    def _decide(
        self,
        ev: float,
        probability: float,
        confidence: float,
        risk: Any,
        approved: bool,
        rejected: bool,
    ) -> tuple[str, float, dict[str, Any]]:
        """Produce Trade / Reject / Delay / Monitor + reasoning.

        Decision score is a 0-100 composite of EV, probability, confidence and
        risk. Returns (decision, score, reasoning).
        """
        # Risk gate: never trade a blocked/rejected/high-risk opportunity.
        if rejected or approved is False:
            return (
                "REJECT",
                0.0,
                {"reason": "risk rejected or blocked", "risk": risk, "ev": ev},
            )
        if str(risk).upper() == "HIGH":
            return (
                "REJECT",
                0.0,
                {"reason": "high risk", "risk": risk, "ev": ev},
            )

        # EV gate (primary input).
        if ev < 0:
            return (
                "REJECT",
                0.0,
                {"reason": "negative expected value", "ev": ev, "probability": probability},
            )

        # Composite decision score (0-100).
        ev_component = min(max(ev, 0.0), 100.0)
        prob_component = min(max(probability, 0.0), 100.0)
        conf_component = min(max(confidence, 0.0), 100.0)
        decision_score = round(
            0.5 * ev_component + 0.25 * prob_component + 0.25 * conf_component, 2
        )

        if ev < self.min_ev or decision_score < self.min_decision_score:
            return (
                "DELAY",
                decision_score,
                {
                    "reason": "EV or decision score below threshold",
                    "ev": ev,
                    "min_ev": self.min_ev,
                    "decision_score": decision_score,
                    "min_decision_score": self.min_decision_score,
                },
            )

        return (
            "TRADE",
            decision_score,
            {
                "reason": "positive EV, probability and confidence",
                "ev": ev,
                "probability": probability,
                "confidence": confidence,
                "decision_score": decision_score,
            },
        )

    # ------------------------------------------------------------------
    # Batch helpers (used by OpportunityAllocator / CapitalCompetition)
    # ------------------------------------------------------------------
    def enrich(
        self,
        item: dict[str, Any],
        decision_artifact_id: str | None = None,
        entry_price: float | None = None,
    ) -> dict[str, Any]:
        """Enrich an opportunity dict with authoritative EV fields.

        Writes ``expected_value``, ``expectedValue``, ``ev``, ``decision``,
        ``decision_score`` and ``reasoning``. This is the ONLY place in the
        platform that computes EV for an opportunity.

        If `decision_artifact_id` is provided, it will be used as the
        DecisionTrace identity. If `entry_price` is provided, it is the ONLY
        entry price accepted (B5 explicit strategy entry contract).
        """
        result = self.compute_ev(
            item,
            decision_artifact_id=decision_artifact_id,
            entry_price=entry_price,
        )
        enriched = dict(item)
        enriched["expected_value"] = result.ev
        enriched["expectedValue"] = result.ev
        enriched["ev"] = result.ev
        enriched["decision"] = result.decision
        enriched["decision_state"] = result.decision_state
        enriched["decision_score"] = result.decision_score
        enriched["ev_reasoning"] = result.reasoning
        enriched["ev_detail"] = result.to_dict()
        enriched["decision_artifact_id"] = decision_artifact_id or result.decision_trace.trace_id if result.decision_trace else None
        return enriched

    def history_stats(self) -> dict[str, Any]:
        """Delegate to the repository for calibration stats (aggregation only)."""
        return self.repository.history_stats()