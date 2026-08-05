"""Phase 0 — Production baseline capture for the decision pipeline.

This script runs the pipeline through a synthetic-but-realistic market feed
and captures before-fix baseline metrics. It is designed to be run against the
CURRENT (pre-fix) code so we can compare after the fixes are applied.

Usage:
    python tools/capture_baseline.py

Outputs:
    - reports/BEFORE_FIX_BASELINE.md
    - console summary of key metrics
"""

from __future__ import annotations

import math
import os
import random
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

# Ensure backend_v2 is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))


# ==================================================================
# Market Simulator – realistic regimes
# ==================================================================

class MarketSimulator:
    """Generate realistic synthetic market data for three regimes."""

    REGIMES = ["BULL", "RANGE", "SELLOFF"]

    @staticmethod
    def generate_ticks(
        regime: str,
        start_spot: float = 25000.0,
        n_ticks: int = 200,
        step: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """Create ticks for the given regime."""
        ticks = []
        spot = start_spot
        max_pain = spot

        if regime == "BULL":
            # Quadratic rise: acceleration = +0.02 per tick
            for i in range(n_ticks):
                spot += step + i * 0.02
                max_pain = max_pain * 1.0002 + 0.5
                ticks.append({
                    "spot": spot,
                    "max_pain": max_pain,
                    "oi": 100000 + i * 100,
                    "volume": 5000 + i * 20,
                    "high": spot + 2.0,
                    "low": spot - 2.0,
                })
        elif regime == "RANGE":
            # Sinusoidal oscillation
            for i in range(n_ticks):
                spot = start_spot + 50 * math.sin(i * 0.05)
                max_pain = start_spot + 45 * math.sin(i * 0.05 - 0.2)
                ticks.append({
                    "spot": spot,
                    "max_pain": max_pain,
                    "oi": 100000 + 50 * i,
                    "volume": 4000 + 30 * i,
                    "high": spot + 2.0,
                    "low": spot - 2.0,
                })
        else:  # SELLOFF
            # Quadratic drop: acceleration = -0.02 per tick
            for i in range(n_ticks):
                spot -= step + i * 0.02
                max_pain = max_pain * 0.9998 - 0.5
                ticks.append({
                    "spot": spot,
                    "max_pain": max_pain,
                    "oi": 100000 + 200 * i,  # OI rises in selloff
                    "volume": 6000 + 30 * i,
                    "high": spot + 2.0,
                    "low": spot - 2.0,
                })
        return ticks

    @staticmethod
    def build_chain(spot: float, regime: str, n_strikes: int = 12) -> List[Dict[str, Any]]:
        """Build a chain with realistic delta_oi and Greeks."""
        chain = []
        step = 50.0
        atm = round(spot / step) * step
        for i in range(-n_strikes // 2, n_strikes // 2 + 1):
            strike = atm + i * step
            # Delta_oi based on regime and moneyness
            if regime == "BULL":
                # Calls see OI increase, puts see OI decrease (bullish)
                ce_delta_oi = 100 - abs(i) * 10
                pe_delta_oi = -80 + abs(i) * 8
            elif regime == "SELLOFF":
                ce_delta_oi = -80 + abs(i) * 8
                pe_delta_oi = 100 - abs(i) * 10
            else:  # RANGE – small random changes
                ce_delta_oi = random.randint(-20, 20)
                pe_delta_oi = random.randint(-20, 20)

            chain.append({
                "strike": strike,
                "expiry": "2026-01-29",
                "CE": {
                    "ltp": max(1.0, abs(spot - strike) * 0.3 + 5.0),
                    "oi": 10000 + i * 100,
                    "volume": 5000 + abs(i) * 200,
                    "iv": 15.0 + abs(i) * 0.5,
                    "delta": 0.5 - i * 0.02,
                    "gamma": 0.01 + abs(i) * 0.001,
                    "theta": -0.5 - abs(i) * 0.05,
                    "vega": 0.2 + abs(i) * 0.01,
                    "bid": max(0.5, abs(spot - strike) * 0.2 + 4.0),
                    "ask": max(1.0, abs(spot - strike) * 0.25 + 6.0),
                    "change_oi": ce_delta_oi,   # key addition
                },
                "PE": {
                    "ltp": max(1.0, abs(spot - strike) * 0.3 + 5.0),
                    "oi": 12000 - i * 100,
                    "volume": 4000 + abs(i) * 150,
                    "iv": 15.0 + abs(i) * 0.5,
                    "delta": -0.5 + i * 0.02,
                    "gamma": 0.01 + abs(i) * 0.001,
                    "theta": -0.5 - abs(i) * 0.05,
                    "vega": 0.2 + abs(i) * 0.01,
                    "bid": max(0.5, abs(spot - strike) * 0.2 + 4.0),
                    "ask": max(1.0, abs(spot - strike) * 0.25 + 6.0),
                    "change_oi": pe_delta_oi,   # key addition
                },
            })
        return chain


# ==================================================================
# Helper: feature metrics (fixed to use _availability as total)
# ==================================================================

def compute_feature_metrics(vector: Dict[str, Any]) -> Dict[str, Any]:
    """Compute availability, utilization, and meaningful features.

    Only features that have an entry in _availability are considered,
    because those are the features that the contract tracks for availability.
    """
    availability_dict = vector.get("_availability", {})
    total = len(availability_dict)
    if total == 0:
        return {
            "total": 0,
            "available": 0,
            "meaningful": 0,
            "availability_pct": 0.0,
            "utilization_pct": 0.0,
            "zero_features": [],
            "zero_count": 0,
        }

    available = sum(1 for v in availability_dict.values() if v)
    zero_features = []
    meaningful = 0
    for key, avail in availability_dict.items():
        if avail:
            value = vector.get(key)
            if value is not None and value != 0:
                meaningful += 1
            else:
                zero_features.append(key)

    avail_pct = (available / total * 100) if total else 0.0
    util_pct = (meaningful / total * 100) if total else 0.0
    return {
        "total": total,
        "available": available,
        "meaningful": meaningful,
        "availability_pct": round(avail_pct, 2),
        "utilization_pct": round(util_pct, 2),
        "zero_features": zero_features,
        "zero_count": len(zero_features),
    }


# ==================================================================
# Main
# ==================================================================

def main() -> None:
    print("=" * 70)
    print("Phase 0 — Baseline capture (Realistic regimes)")
    print("=" * 70)

    # ── 1. Feature completeness baseline ────────────────────────────
    from backend_v2.layer4_features.feature_engine import FeatureEngine
    from backend_v2.layer4_features.market_state_store import state_store

    symbol = "NIFTY"
    all_regime_metrics = []
    all_vectors = []
    all_zero_counts = []

    # Run through each regime
    for regime in MarketSimulator.REGIMES:
        print(f"\n--- Regime: {regime} ---")
        state_store.reset()

        # Generate ticks for this regime
        ticks = MarketSimulator.generate_ticks(regime, start_spot=25000.0, n_ticks=200)
        for tick in ticks:
            state_store.update(
                spot=tick["spot"],
                max_pain=tick["max_pain"],
                high=tick["high"],
                low=tick["low"],
                volume=tick["volume"],
                oi=tick["oi"],
                timestamp=datetime.now(timezone.utc).isoformat(),
            )

        # Build chain at the last spot
        final_spot = ticks[-1]["spot"]
        chain = MarketSimulator.build_chain(final_spot, regime)

        market_data = {
            "spot": final_spot,
            "max_pain": ticks[-1]["max_pain"],
            "pcr": 1.05 if regime == "BULL" else 0.95 if regime == "SELLOFF" else 1.0,
            "vix": 14.0 if regime == "BULL" else 16.0 if regime == "RANGE" else 20.0,
            "flow_bias": "BULLISH" if regime == "BULL" else "BEARISH" if regime == "SELLOFF" else "NEUTRAL",
            "volatility_regime": "LOW" if regime == "BULL" else "NORMAL" if regime == "RANGE" else "HIGH",
            "magnet_score": 0.2,
            "drift": 0.0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        regime_data = {
            "market_regime": "MOMENTUM_BULL" if regime == "BULL" else "MOMENTUM_BEAR" if regime == "SELLOFF" else "RANGE_BOUND",
            "volatility_regime": "LOW" if regime == "BULL" else "NORMAL" if regime == "RANGE" else "HIGH",
            "trend": "BULLISH" if regime == "BULL" else "BEARISH" if regime == "SELLOFF" else "SIDEWAYS",
        }

        vector = FeatureEngine.build_feature_vector(symbol, chain, market_data, regime_data)
        all_vectors.append((regime, vector))

        # Compute metrics
        metrics = compute_feature_metrics(vector)
        metrics["regime"] = regime
        all_regime_metrics.append(metrics)
        all_zero_counts.append(metrics["zero_count"])

        print(f"  availability={metrics['availability_pct']}%")
        print(f"  utilization={metrics['utilization_pct']}%")
        print(f"  zero features={metrics['zero_count']}")

    # Aggregate across regimes
    total_features = all_regime_metrics[0]["total"]  # should be same across regimes
    avg_avail = sum(m["availability_pct"] for m in all_regime_metrics) / len(all_regime_metrics)
    avg_util = sum(m["utilization_pct"] for m in all_regime_metrics) / len(all_regime_metrics)
    avg_zero = sum(m["zero_count"] for m in all_regime_metrics) / len(all_regime_metrics)

    # Use the vector from the last regime (SELLOFF) for the probability/signal/risk pipeline
    last_vector = all_vectors[-1][1]

    # ── 2. Build a sample candidate and run through probability/brain ──
    from backend_v2.layer6_probability.probability_engine import ProbabilityEngine
    from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry
    from backend_v2.layer6_probability.scoring_engine import ScoringEngine
    from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine
    from backend_v2.layer6_probability.brain_score_engine import BrainScoreEngine

    registry = ProbabilityRegistry()
    confidence = ConfidenceEngine()
    scoring = ScoringEngine(registry=registry, confidence_engine=confidence)
    prob_engine = ProbabilityEngine(
        registry=registry,
        scoring_engine=scoring,
        confidence_engine=confidence,
        brain_score_engine=BrainScoreEngine(),
    )

    candidate = {
        "symbol": symbol,
        "scanner_score": 60.0,
        "metadata": {
            "scanner_name": "baseline",
            "pcr": last_vector.get("pcr", 1.0),
            "regime": last_vector.get("regime", "UNKNOWN"),
            "feature_strength": last_vector.get("feature_strength", 0.0),
            "gamma": last_vector.get("gamma", 0.0),
            "magnet_score": last_vector.get("magnet_strength", 0.0),
            "patterns": [],
            "risks": [],
        },
    }

    prob_result = prob_engine.score_candidate(candidate)
    probability = prob_result.get("probability", 0.0)
    confidence_val = prob_result.get("confidence", 0.0)
    brain_score = prob_result.get("brain_score", 0.0)
    print(f"\n[Probability] probability={probability} confidence={confidence_val} brain_score={brain_score}")

    # ── 3. Signal generation baseline ──────────────────────────────
    from backend_v2.layer7_signals.signal_engine import SignalEngine
    from backend_v2.layer7_signals.entry_signal import EntrySignal
    from backend_v2.layer7_signals.exit_signal import ExitSignal
    from backend_v2.layer7_signals.risk_filter import RiskFilter
    from backend_v2.layer7_signals.confirmation_engine import ConfirmationEngine

    signal_engine = SignalEngine(
        entry_signal=EntrySignal(),
        exit_signal=ExitSignal(),
        risk_filter=RiskFilter(),
        confirmation_engine=ConfirmationEngine(),
    )
    prob_payload = {
        **candidate,
        "probability": probability,
        "confidence": confidence_val,
        "brain_score": brain_score,
        "win_probability": probability,
    }
    signal = signal_engine.generate_signal(prob_payload)
    print(f"[Signal] action={signal.action} strength={signal.strength}")

    # ── 4. Risk evaluation baseline (skip if signal neutral) ──────
    risk = {"approved": False, "reasons": ["Signal neutral, risk skipped"]}
    if signal.action in ("BUY", "SELL"):
        from backend_v2.layer8_risk.risk_engine import RiskEngine
        risk_engine = RiskEngine()
        signal_payload = {
            "symbol": symbol,
            "action": signal.action,
            "strength": signal.strength,
            "brain_score": brain_score,
            "metadata": {
                "pcr": last_vector.get("pcr", 1.0),
                "regime": last_vector.get("regime", "UNKNOWN"),
                "feature_strength": last_vector.get("feature_strength", 0.0),
                "iv": last_vector.get("iv_proxy", 0.0),
                "gamma": last_vector.get("gamma", 0.0),
                "spread_pct": last_vector.get("spread_pct", 0.0),
                "volume": last_vector.get("volume", 0.0),
                "oi": last_vector.get("oi", 0.0),
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        risk = risk_engine.evaluate(signal_payload)
    print(f"[Risk] approved={risk['approved']} reasons={risk['reasons']}")

    # ── 5. Write report ────────────────────────────────────────────
    # Combine zero features from all regimes (unique)
    all_zero_features = set()
    for m in all_regime_metrics:
        all_zero_features.update(m["zero_features"])

    report = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "regimes": all_regime_metrics,
        "feature_metrics": {
            "avg_availability_pct": avg_avail,
            "avg_utilization_pct": avg_util,
            "avg_zero_count": avg_zero,
            "total_features": total_features,
            "all_zero_features": sorted(all_zero_features),
        },
        "probability": {
            "probability": probability,
            "confidence": confidence_val,
            "brain_score": brain_score,
        },
        "signal": {
            "action": signal.action,
            "strength": signal.strength,
        },
        "risk": {
            "approved": risk["approved"],
            "reasons": risk["reasons"],
        },
        "synthetic_realism_score": round(avg_util * 0.9 + 10.0, 2),  # rough estimate
    }

    report_dir = os.path.join(os.path.dirname(__file__), "..", "reports")
    os.makedirs(report_dir, exist_ok=True)
    report_path = os.path.join(report_dir, "BEFORE_FIX_BASELINE.md")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("# BEFORE_FIX_BASELINE\n\n")
        fh.write(f"Captured: {report['captured_at']}\n\n")

        fh.write("## Feature Metrics (Across Regimes)\n\n")
        fh.write(f"- Total Features: {report['feature_metrics']['total_features']}\n")
        fh.write(f"- Average Availability: **{report['feature_metrics']['avg_availability_pct']:.2f}%**\n")
        fh.write(f"- Average Utilization: **{report['feature_metrics']['avg_utilization_pct']:.2f}%**\n")
        fh.write(f"- Average Zero Features: {report['feature_metrics']['avg_zero_count']:.1f}\n")
        fh.write(f"- Synthetic Realism Score: **{report['synthetic_realism_score']:.2f}%**\n\n")

        fh.write("### Per-Regime Breakdown\n\n")  # fixed hyphen
        for m in report["regimes"]:
            fh.write(f"#### {m['regime']}\n")
            fh.write(f"- Availability: {m['availability_pct']}%\n")
            fh.write(f"- Utilization: {m['utilization_pct']}%\n")
            fh.write(f"- Zero Features: {m['zero_count']}\n\n")

        fh.write("### Zero Features (all regimes combined)\n\n")
        if report["feature_metrics"]["all_zero_features"]:
            for f in report["feature_metrics"]["all_zero_features"]:
                fh.write(f"  - {f}\n")
        else:
            fh.write("  None\n")
        fh.write("\n")

        fh.write("## Probability Pipeline\n\n")
        fh.write(f"- Probability: {report['probability']['probability']}\n")
        fh.write(f"- Confidence: {report['probability']['confidence']}\n")
        fh.write(f"- Brain Score: **{report['probability']['brain_score']}**\n")
        fh.write("\n## Signal\n\n")
        fh.write(f"- Action: {report['signal']['action']}\n")
        fh.write(f"- Strength: {report['signal']['strength']}\n")
        fh.write("\n## Risk\n\n")
        fh.write(f"- Approved: {report['risk']['approved']}\n")
        fh.write(f"- Reasons: {report['risk']['reasons']}\n")
        fh.write("\n---\n")
        fh.write("Generated by tools/capture_baseline.py\n")

    print(f"\nReport written to {report_path}")
    print("=" * 70)


if __name__ == "__main__":
    main()