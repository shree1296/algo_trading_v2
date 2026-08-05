from __future__ import annotations

from typing import Any


class ConfidenceEngine:
    """
    Layer 6 confidence engine.

    Confidence measures how trustworthy a prediction is.

    It combines

    • model probability
    • scanner quality
    • feature completeness
    • feature quality
    • market structure
    • OI quality
    • momentum quality
    • liquidity
    • warm-up state

    Confidence is independent from BUY/SELL logic.
    """

    def __init__(self) -> None:

        self.weights = {

            "probability": 0.30,

            "scanner": 0.15,

            "feature_strength": 0.15,

            "sentiment": 0.10,

            "market_structure": 0.10,

            "oi": 0.08,

            "momentum": 0.05,

            "liquidity": 0.04,

            "completeness": 0.03,

        }

    @staticmethod
    def _clip(value: float) -> float:

        return max(
            0.0,
            min(
                1.0,
                float(value),
            ),
        )

    def compute_confidence(
        self,
        payload: dict[str, Any],
        probability: float,
    ) -> float:

        feature_metadata = payload.get(
            "feature_metadata",
            {},
        )

        feature_state = feature_metadata.get(
            "feature_state",
            "READY",
        )

        #
        # Never generate confidence during warm-up
        #

        if feature_state != "READY":

            return 0.0

        #
        # Features
        #

        features = payload.get(
            "features",
            {},
        )

        metadata = payload.get(
            "metadata",
            {},
        )

        #
        # Probability
        #

        probability_score = self._clip(
            probability / 100.0
        )

        #
        # Scanner
        #

        scanner_score = self._clip(

            float(
                payload.get(
                    "scanner_score",
                    payload.get(
                        "score",
                        0.0,
                    ),
                )
            )
            / 100.0
        )

        #
        # Layer 4 authoritative sub-scores.
        # Layer 6 performs evidence fusion ONLY; it never re-derives
        # momentum / OI / market structure / liquidity / greeks.
        # Fallbacks preserve backward compatibility when a pre-Phase-2
        # feature vector is supplied.
        #

        feature_strength = self._clip(
            features.get(
                "feature_strength",
                metadata.get(
                    "feature_strength",
                    0.50,
                ),
            )
        )

        sentiment = self._clip(
            features.get(
                "sentiment_score",
                metadata.get(
                    "sentiment_score",
                    0.50,
                ),
            )
        )

        # Authoritative Layer 4 sub-scores (evidence fusion inputs).
        oi_quality = self._clip(
            features.get("oi_score", 0.5)
        )
        momentum = self._clip(
            features.get("momentum_score", 0.5)
        )
        market_structure = self._clip(
            features.get("market_structure_score", 0.5)
        )
        liquidity = self._clip(
            features.get("liquidity_score", 0.5)
        )

        #
        # Completeness
        #

        completeness = self._clip(

            features.get(
                "completeness_score",
                100.0,
            )

            / 100.0

        )

        #
        # Final weighted confidence (evidence fusion only)
        #

        confidence = (

            probability_score
            * self.weights["probability"]

            +

            scanner_score
            * self.weights["scanner"]

            +

            feature_strength
            * self.weights["feature_strength"]

            +

            sentiment
            * self.weights["sentiment"]

            +

            market_structure
            * self.weights["market_structure"]

            +

            oi_quality
            * self.weights["oi"]

            +

            momentum
            * self.weights["momentum"]

            +

            liquidity
            * self.weights["liquidity"]

            +

            completeness
            * self.weights["completeness"]

        )

        return round(

            confidence
            * 100.0,

            2,

        )
