"""Brain Score Engine — computations market-intelligence score (0-100) from Layer 4 evidence.

Maps to legacy ``backend/api/routes/brain_engine.py::compute_brain_score``
but adapted for the v2 Layer 6 data structures.

Plugs into :class:`ProbabilityEngine.score_candidate` after probability/confidence
computation to produce a ``brain_score`` that Layer 7 (Signal) consumes as an
additional gate.

Phase 2 (Stage 5) refactor — Brain Score is now an **evidence fusion engine only**.
It never derives indicators. Every sub-score (momentum, OI, liquidity, greeks,
market structure, PCR, regime, pattern, risk) is produced exclusively by
Layer 4's ``compute_derived_scores`` and consumed directly from ``features``.

The only remaining derivation is the smooth risk penalty from ``risk_score``
evidence, which is a fusion of Layer 4 risk signals, not an independent
indicator computation.
"""

from __future__ import annotations

from typing import Any


class BrainScoreEngine:
    """Compute a 0-100 market-intelligence score by fusing Layer 4 evidence.

    Factors (v2 with all Layer 5/6 signals wired in):
        - Probability           20
        - Scanner Score         10
        - Confidence            10
        - Feature Strength       5
        - Feature Completeness  10
        - OI Intelligence       10
        - Momentum              10
        - Market Structure       5
        - Greeks                 5
        - PCR                   10
        - Regime                15
        - Patterns              10
        - Risk (deduction)      15

    All sub-scores are consumed from the Layer 4 ``features`` dict, never
    recomputed here.
    """

    def __init__(self) -> None:
        # ── Positive component weights (sum = 100) ───────────────
        self.probability_weight = 0.20
        self.scanner_weight = 0.10
        self.confidence_weight = 0.10
        self.feature_strength_weight = 0.05
        self.feature_completeness_weight = 0.10
        self.oi_weight = 0.10
        self.momentum_weight = 0.10
        self.market_structure_weight = 0.05
        self.greeks_weight = 0.05
        self.pcr_weight = 0.10
        self.regime_weight = 0.15
        self.pattern_weight = 0.10

        # ── Risk is subtractive, not multiplicative ──────────────
        self.risk_weight = -0.15

        # ── Sum of positive weights for normalisation ────────────
        self._positive_total = sum(
            w for w in [
                self.probability_weight,
                self.scanner_weight,
                self.confidence_weight,
                self.feature_strength_weight,
                self.feature_completeness_weight,
                self.oi_weight,
                self.momentum_weight,
                self.market_structure_weight,
                self.greeks_weight,
                self.pcr_weight,
                self.regime_weight,
                self.pattern_weight,
            ]
        )

        self._last_diagnostics: dict[str, Any] = {}

    def get_last_diagnostics(self) -> dict[str, Any]:
        """Return diagnostics from the most recent compute() call."""
        return self._last_diagnostics.copy()

    @staticmethod
    def _to_100(value: Any, default: float = 0.5) -> float:
        """Normalize a Layer 4 0-1 sub-score to a 0-100 scale."""
        try:
            return min(100.0, max(0.0, float(value if value is not None else default) * 100.0))
        except (TypeError, ValueError):
            return min(100.0, max(0.0, default * 100.0))

    def compute(
        self,
        payload: dict[str, Any],
        probability: float = 0.0,
        confidence: float = 0.0,
    ) -> float:
        """Return a brain_score in [0, 100].

        Parameters
        ----------
        payload : dict
            The Layer 5 candidate payload (contains metadata, features, …).
        probability : float
            Final probability (0-100) computed by ProbabilityEngine.
        confidence : float
            Final confidence (0-100) computed by ConfidenceEngine.
        """
        # ── Read features and feature_metadata ──────────────────────
        metadata = payload.get("metadata") or {}
        features = payload.get("features") or {}
        feature_metadata = payload.get("feature_metadata") or {}

        # ── Warm-up protection ──────────────────────────────────────
        feature_state = feature_metadata.get("feature_state", "READY")
        if feature_state != "READY":
            self._last_diagnostics = {
                "status": "WARMING_UP",
                "brain_score": 0.0,
                "feature_state": feature_state,
                "feature_history": feature_metadata.get("history_status"),
                "feature_available": feature_metadata.get("feature_available"),
            }
            return 0.0

        # ── 1. Probability component ──────────────────────────────
        prob_score = min(100.0, max(0.0, float(probability)))

        # ── 2. Scanner Score ─────────────────────────────────────
        scanner_score_val = float(
            payload.get("scanner_score", payload.get("score", 0.0))
        )
        scanner_score_val = min(100.0, max(0.0, scanner_score_val))

        # ── 3. Confidence ────────────────────────────────────────
        confidence_score = min(100.0, max(0.0, float(confidence)))

        # ── 4. Feature strength (from features, fallback metadata) ──
        feature_strength_raw = float(
            features.get("feature_strength", metadata.get("feature_strength", 0.0))
        )
        feature_strength_score = min(100.0, max(0.0, feature_strength_raw * 100.0))

        # ── 5. Feature completeness ──────────────────────────────
        completeness_raw = float(features.get("completeness_score", 100.0) or 100.0)
        feature_completeness = min(100.0, max(0.0, completeness_raw))

        # ── 6-12. Layer 4 authoritative sub-scores (evidence fusion) ──
        oi_score = self._to_100(features.get("oi_score"))
        momentum_score = self._to_100(features.get("momentum_score"))
        market_structure_score = self._to_100(features.get("market_structure_score"))
        greeks_score = self._to_100(features.get("greeks_score"))
        pcr_score = self._to_100(features.get("pcr_score"))
        regime_score = self._to_100(features.get("regime_score"))
        pattern_score = self._to_100(features.get("pattern_score"), default=0.4)

        # ── 13. Risk penalty (fuse Layer 4 risk_score evidence) ──
        risk_score = self._to_100(features.get("risk_score"), default=0.2)
        risk_penalty = self._score_risks(risk_score, feature_completeness)

        # ── Weighted fusion (subtractive risk) ─────────────────────
        weighted_sum = (
            self.probability_weight * prob_score
            + self.scanner_weight * scanner_score_val
            + self.confidence_weight * confidence_score
            + self.feature_strength_weight * feature_strength_score
            + self.feature_completeness_weight * feature_completeness
            + self.oi_weight * oi_score
            + self.momentum_weight * momentum_score
            + self.market_structure_weight * market_structure_score
            + self.greeks_weight * greeks_score
            + self.pcr_weight * pcr_score
            + self.regime_weight * regime_score
            + self.pattern_weight * pattern_score
        )

        # Normalise to 0-100 scale
        normalized_score = weighted_sum / self._positive_total

        # Subtract risk penalty (deduction)
        risk_deduction = risk_penalty * abs(self.risk_weight) / 100.0
        brain_score = normalized_score - risk_deduction

        final_score = round(min(100.0, max(0.0, brain_score)), 2)

        # ── Store diagnostics (including raw components) ──────────
        self._last_diagnostics = {
            "probability": prob_score,
            "scanner": scanner_score_val,
            "confidence": confidence_score,
            "feature_strength": feature_strength_score,
            "feature_completeness": feature_completeness,
            "oi": oi_score,
            "momentum": momentum_score,
            "market_structure": market_structure_score,
            "greeks": greeks_score,
            "pcr": pcr_score,
            "regime": regime_score,
            "pattern": pattern_score,
            "risk_penalty": risk_penalty,
            "weighted_sum": weighted_sum,
            "normalized_score": normalized_score,
            "risk_deduction": risk_deduction,
            "brain_score": final_score,
            "feature_state": feature_state,
        }

        return final_score

    # ------------------------------------------------------------------
    # Risk penalty fusion (consumes Layer 4 risk_score evidence)
    # ------------------------------------------------------------------

    @staticmethod
    def _score_risks(risk_score: float, completeness: float) -> float:
        """Return penalty percentage (0-100) fusing Layer 4 ``risk_score``.

        ``risk_score`` (0-100) is produced exclusively by Layer 4
        (``compute_derived_scores``). A higher risk_score yields a larger
        penalty. A smooth completeness penalty is applied when feature
        coverage is below 95 to avoid a cliff.
        """
        penalty = float(risk_score) * 0.30  # risk_score maps to 0-30 penalty

        # Smooth completeness penalty: if completeness < 95, penalize proportionally
        if completeness < 95.0:
            penalty += (95.0 - completeness) * 0.5   # e.g., 90% -> +2.5, 80% -> +7.5

        return min(100.0, penalty)

    def get_runtime(self) -> dict[str, Any]:
        """Return engine configuration and last diagnostics."""
        return {
            "positive_weight_total": self._positive_total,
            "risk_weight": self.risk_weight,
            "diagnostics": self._last_diagnostics.copy(),
        }
