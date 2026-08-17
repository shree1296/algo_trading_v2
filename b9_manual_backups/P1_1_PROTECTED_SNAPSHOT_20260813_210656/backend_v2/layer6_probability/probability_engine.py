from __future__ import annotations

from typing import Any

from backend_v2.core.contracts import Prediction
from backend_v2.core.event_bus import event_bus

from .confidence_engine import ConfidenceEngine
from .probability_registry import ProbabilityRegistry
from .scoring_engine import ScoringEngine
from .probability_specialists import detect_pattern_type
from .probability_enhancers import (
    RiskAdjustmentEngine,
    RegimeAnalyzer,
    PatternConfidenceBooster,
    EdgeCaseHandler,
)
from .brain_score_engine import BrainScoreEngine


class ProbabilityEngine:
    """Layer 6 probability engine that estimates probabilities from scanner candidates.

    Orchestrates:
        1. Specialist model selection (registry)
        2. Baseline scoring (ScoringEngine)
        3. Risk adjustment
        4. Regime adjustment
        5. Pattern confidence boost
        6. Edge case handling
        7. Confidence computation
        8. Brain Score computation
    """

    # ── Configuration constants ──────────────────────────────────────
    DEFAULT_RISK_DISCOUNT_FACTOR = 0.15
    REGIME_ADJUSTMENT_CAP = 0.20
    PATTERN_BOOST_MIN = 0.80
    PATTERN_BOOST_MAX = 1.20
    EDGE_ADJUSTMENT_MIN = -0.10
    EDGE_ADJUSTMENT_MAX = 0.05
    CLAMP_MIN = 0.0
    CLAMP_MAX = 100.0

    def __init__(
        self,
        registry: ProbabilityRegistry | None = None,
        scoring_engine: ScoringEngine | None = None,
        confidence_engine: ConfidenceEngine | None = None,
        brain_score_engine: BrainScoreEngine | None = None,
    ) -> None:
        if registry is None:
            raise RuntimeError(
                "ProbabilityEngine(registry=...) must be injected by LifecycleManager"
            )
        if scoring_engine is None:
            raise RuntimeError(
                "ProbabilityEngine(scoring_engine=...) must be injected by LifecycleManager"
            )
        if confidence_engine is None:
            raise RuntimeError(
                "ProbabilityEngine(confidence_engine=...) must be injected by LifecycleManager"
            )

        self.registry = registry
        self.scoring_engine = scoring_engine
        self.confidence_engine = confidence_engine
        self.brain_score_engine = brain_score_engine or BrainScoreEngine()
        self.risk_adjustment_engine = RiskAdjustmentEngine()
        self.regime_analyzer = RegimeAnalyzer()
        self.pattern_confidence_booster = PatternConfidenceBooster()
        self.edge_case_handler = EdgeCaseHandler()
        self.registry.initialize()
        self.scoring_engine.initialize()

    # ── Private orchestration helpers ───────────────────────────────

    def _apply_risk_adjustment(self, payload: dict[str, Any], base_prob: float) -> tuple[float, float]:
        """Apply risk‑adjusted discount; returns (adjusted_prob, discount_factor)."""
        adjusted, discount = self.risk_adjustment_engine.adjust_probability(payload, base_prob)
        return adjusted, discount

    def _apply_regime_adjustment(self, payload: dict[str, Any], pattern_type: str, prob: float) -> tuple[float, float]:
        """Apply regime‑aware adjustment; returns (adjusted_prob, regime_factor)."""
        regime_name, adjustment = self.regime_analyzer.analyze_and_adjust(payload, pattern_type)
        # Cap adjustment to avoid extreme swings
        adjustment = max(-self.REGIME_ADJUSTMENT_CAP, min(self.REGIME_ADJUSTMENT_CAP, adjustment))
        return prob * (1.0 + adjustment), adjustment

    def _apply_pattern_boost(self, payload: dict[str, Any], prob: float) -> tuple[float, str]:
        """Apply multi‑pattern confidence boost; returns (boosted_prob, boost_type)."""
        boost_factor, boost_type = self.pattern_confidence_booster.boost_confidence(payload)
        # Clamp boost factor to reasonable bounds
        boost_factor = max(self.PATTERN_BOOST_MIN, min(self.PATTERN_BOOST_MAX, boost_factor))
        return prob * boost_factor, boost_type

    def _apply_edge_cases(self, payload: dict[str, Any], prob: float) -> float:
        """Apply edge‑case adjustments; returns adjusted_prob."""
        adjustment = self.edge_case_handler.handle_edge_cases(payload)
        # Clamp adjustment to avoid extreme shifts
        adjustment = max(self.EDGE_ADJUSTMENT_MIN, min(self.EDGE_ADJUSTMENT_MAX, adjustment))
        return prob * (1.0 + adjustment)

    # ── Public scoring method ──────────────────────────────────────

    def score_candidate(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Score candidate with enhanced specialist models.

        Process:
            1. Detect pattern type from Layer 5 metadata
            2. Run ScoringEngine baseline (ensemble)
            3. Use specialist model for pattern‑specific probability
            4. Apply risk‑adjusted discount
            5. Apply regime‑aware adjustment
            6. Apply multi‑pattern confidence boost
            7. Apply edge case adjustments
            8. Compute final confidence
            9. Compute Brain Score for Layer 7 gate
        """
        # ── 1. Detect pattern type ──────────────────────────────────
        patterns = (payload.get("metadata") or {}).get("patterns", [])
        pattern_type = detect_pattern_type(patterns)

        # ── FIX 2: Warm‑up detection ──────────────────────────────
        feature_metadata = payload.get("feature_metadata", {})
        feature_state = feature_metadata.get("feature_state", "READY")  # default to READY
        if feature_state != "READY":
            return {
                "event_type": "PROBABILITY_UPDATED_EVENT",
                "symbol": payload.get("symbol", "UNKNOWN"),
                "probability": None,
                "win_probability": None,
                "loss_probability": None,
                "confidence": None,
                "brain_score": None,
                "status": "WARMING_UP",
                "metadata": {
                    "feature_state": feature_state,
                    "reason": "Layer4 feature history not ready",
                    "history_status": feature_metadata.get("history_status"),
                    "feature_available": feature_metadata.get("feature_available"),
                },
            }

        # ── 2. Baseline scoring ────────────────────────────────────
        scoring_result = self.scoring_engine.score(payload)

        # ── 3. Specialist model ─────────────────────────────────────
        specialist_model = self.registry.get_specialist(pattern_type)
        specialist_result = specialist_model.compute(payload, baseline=scoring_result)
        base_probability = specialist_result["probability"]

        # ── 4. Risk adjustment ─────────────────────────────────────
        adjusted_prob, risk_discount = self._apply_risk_adjustment(payload, base_probability)

        # ── 5. Regime adjustment ───────────────────────────────────
        adjusted_prob, regime_adjustment = self._apply_regime_adjustment(payload, pattern_type, adjusted_prob)

        # ── 6. Pattern boost ───────────────────────────────────────
        # Capture pre‑boost probability for accurate boost calculation
        pre_boost_prob = adjusted_prob
        adjusted_prob, boost_type = self._apply_pattern_boost(payload, adjusted_prob)
        pattern_boost_pct = (
            (adjusted_prob / pre_boost_prob - 1.0) * 100
            if pre_boost_prob > 0
            else 0.0
        )

        # ── 7. Edge cases ──────────────────────────────────────────
        adjusted_prob = self._apply_edge_cases(payload, adjusted_prob)

        # ── 8. Clamp ───────────────────────────────────────────────
        adjusted_prob = min(self.CLAMP_MAX, max(self.CLAMP_MIN, adjusted_prob))

        # ── 9. Confidence ───────────────────────────────────────────
        confidence = self.confidence_engine.compute_confidence(payload, adjusted_prob)

        # ── FIX 1: Extract availability with fallback ──────────────
        availability = feature_metadata.get(
            "feature_available",
            feature_metadata.get("_availability", {})
        )

        # ── 10. Brain Score ─────────────────────────────────────────
        brain_score = self.brain_score_engine.compute(
            payload, probability=adjusted_prob, confidence=confidence
        )

        # ── 11. Build result with upstream context ──────────────────
        symbol = payload.get("symbol") or "UNKNOWN"
        prediction = Prediction(
            symbol=symbol,
            value=adjusted_prob,
            metadata={
                "scanner_name": (payload.get("metadata") or {}).get("scanner_name", "unknown"),
                "probability": adjusted_prob,
                "confidence": confidence,
                "brain_score": brain_score,
                "pattern_type": pattern_type,
                "specialist_model": specialist_result.get("model", "baseline"),
                "specialist_weight": specialist_result.get("specialist_weight"),
                "scoring_models": scoring_result.get("models", []),
                "scoring_probability": scoring_result.get("probability", 0.0),
                "risk_discount": round(risk_discount * 100, 1),
                "regime": regime_adjustment,  # will be overwritten with regime name below
                "regime_adjustment": round(regime_adjustment * 100, 1),
                "pattern_boost_type": boost_type,
                # FIX 3: confidence_boost now reflects only pattern boost
                "confidence_boost": round(pattern_boost_pct, 1),
                # ── FIX 3: Propagate feature metadata ──────────────
                "feature_state": feature_state,
                "history_status": feature_metadata.get("history_status"),
                "feature_available": feature_metadata.get("feature_available"),
                "availability": availability,  # detailed availability for diagnostics
            },
        )

        result = {
            "symbol": prediction.symbol,
            "win_probability": round(float(adjusted_prob), 2),
            "loss_probability": round(max(0.0, 100.0 - float(adjusted_prob)), 2),
            "probability": round(float(adjusted_prob), 2),
            "confidence": round(float(confidence), 2),
            "brain_score": brain_score,
            "metadata": prediction.metadata,
            "event_type": "PROBABILITY_UPDATED_EVENT",
            # ── Model lineage for learning / calibration ────────────
            "specialist_model": specialist_result.get("model", "baseline"),
            "scoring_models": scoring_result.get("models", []),
        }

        # ── Propagate upstream context ──────────────────────────────
        for key in ("candidate_id", "trace_id"):
            if key in payload:
                result[key] = payload[key]

        # ── Preserve scanner_score for pipeline lineage comparison ───
        scanner_score = payload.get("scanner_score")
        if scanner_score is not None:
            result["scanner_score"] = scanner_score

        for key in ("underlying_metadata", "feature_metadata"):
            if key in payload:
                result[key] = payload[key]

        return result

    # ── Runtime info ────────────────────────────────────────────────
    def get_runtime(self) -> dict[str, Any]:
        """Return engine configuration (no mutable state)."""
        return {
            "engine_type": "ProbabilityEngine",
            "specialist_count": self.registry.get_count(),
            "scoring_engine_id": id(self.scoring_engine),
            "confidence_engine_id": id(self.confidence_engine),
            "brain_score_engine_id": id(self.brain_score_engine),
        }