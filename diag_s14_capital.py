#!/usr/bin/env python3
"""
Diagnostic for S1.4 capital allocation / Layer 6-8 pipeline.

Replicates the exact candidate the ProductionPipelineValidator constructs for
Layer 6/7/8, then prints every intermediate value so we can see precisely why:
  - Layer 6 produces low probability/confidence/brain_score
  - Layer 7 returns NEUTRAL
  - Layer 8 is not approved (and lacks capital fields)

Run:  python diag_s14_capital.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend_v2.layer4_features.feature_engine import FeatureEngine
from backend_v2.layer4_features.market_state_store import state_store
from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry
from backend_v2.layer6_probability.scoring_engine import ScoringEngine
from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine
from backend_v2.layer6_probability.brain_score_engine import BrainScoreEngine
from backend_v2.layer6_probability.probability_engine import ProbabilityEngine
from backend_v2.layer7_signals.signal_engine import SignalEngine
from backend_v2.layer7_signals.entry_signal import EntrySignal
from backend_v2.layer7_signals.exit_signal import ExitSignal
from backend_v2.layer7_signals.risk_filter import RiskFilter
from backend_v2.layer7_signals.confirmation_engine import ConfirmationEngine
from backend_v2.layer8_risk.risk_engine import RiskEngine


def build_synthetic_chain(spot: float, n_strikes: int = 12) -> list[dict]:
    strikes = []
    step = 50.0
    atm = round(spot / step) * step
    for i in range(-n_strikes // 2, n_strikes // 2 + 1):
        strike = atm + i * step
        strikes.append({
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
            },
        })
    return strikes


def generate_ticks(symbol: str, start_spot: float, n_ticks: int = 200) -> list[dict]:
    ticks = []
    for i in range(n_ticks):
        spot = start_spot + i * 0.5
        ticks.append({
            "symbol": symbol,
            "ltp": spot,
            "spot": spot,
            "max_pain": spot,
            "high": spot + 2.0,
            "low": spot - 2.0,
            "volume": 1000 + i * 10,
            "oi": 100000 + i * 100,
            "timestamp": "2026-01-01T00:00:00.000000+00:00",
        })
    return ticks


def main() -> None:
    state_store.reset()
    symbol = "NIFTY"
    spot = 1110.0
    ticks = generate_ticks(symbol, 1000.0, 200)
    for tick in ticks:
        state_store.update(
            spot=tick["spot"], max_pain=tick.get("max_pain"),
            high=tick.get("high"), low=tick.get("low"),
            volume=tick.get("volume"), oi=tick.get("oi"),
            timestamp=tick.get("timestamp"),
        )
    chain = build_synthetic_chain(spot)

    market_data = {
        "spot": spot, "pcr": 1.05, "change_pcr": {"pcr_change": 0.02},
        "max_pain": spot, "vix": 16.0, "spread": 0.5, "flow_bias": "NEUTRAL",
        "volatility_regime": "NORMAL", "magnet_score": 0.2, "drift": 0.0,
        "timestamp": "2026-01-01T00:00:00.000000+00:00",
    }
    regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL", "trend": "MOMENTUM_BULL"}
    vector = FeatureEngine.build_feature_vector(symbol, chain, market_data, regime_data, chain_aggregate=None)

    print("=== FEATURE VECTOR ===")
    print("feature_state:", vector.get("feature_state"))
    print("completeness:", vector.get("completeness_score"))
    print("has feature_metadata key:", "feature_metadata" in vector)
    ds = vector.get("derived_scores", {})
    for k, v in ds.items():
        print(f"  {k}: {v}")

    candidate = {
        "symbol": symbol,
        "scanner_score": 60.0,
        "metadata": {
            "scanner_name": "test",
            "pcr": vector.get("pcr", 1.0),
            "regime": vector.get("regime", "UNKNOWN"),
            "feature_strength": vector.get("feature_strength", 0.0),
            "gamma": vector.get("gamma", 0.0),
            "magnet_score": vector.get("magnet_strength", 0.0),
            "patterns": [],
            "risks": [],
        },
        "features": vector,
        "feature_metadata": vector.get("feature_metadata", {}),
        "underlying_metadata": {},
    }

    print("\n=== LAYER 6 ===")
    prob_registry = ProbabilityRegistry()
    confidence_engine = ConfidenceEngine()
    scoring_engine = ScoringEngine(registry=prob_registry, confidence_engine=confidence_engine)
    probability_engine = ProbabilityEngine(
        registry=prob_registry, scoring_engine=scoring_engine,
        confidence_engine=confidence_engine, brain_score_engine=BrainScoreEngine(),
    )
    prob_result = probability_engine.score_candidate(candidate)
    for k, v in prob_result.items():
        print(f"  {k}: {v}")

    probability = prob_result.get("probability", 0.0)
    confidence = prob_result.get("confidence", 0.0)
    brain_score = prob_result.get("brain_score", 0.0)

    print("\n=== LAYER 7 ===")
    signal_engine = SignalEngine(
        entry_signal=EntrySignal(), exit_signal=ExitSignal(),
        risk_filter=RiskFilter(), confirmation_engine=ConfirmationEngine(),
    )
    signal_payload = {
        **candidate, "probability": probability, "confidence": confidence,
        "brain_score": brain_score, "win_probability": probability,
    }
    signal = signal_engine.generate_signal(signal_payload)
    print("  action:", signal.action)
    print("  strength:", signal.strength)
    print("  confirmed:", getattr(signal, "confirmed", "<missing>"))
    print("  metadata:", signal.metadata)

    print("\n=== LAYER 8 ===")
    risk_engine = RiskEngine()
    risk_payload = {
        "symbol": symbol, "action": signal.action, "strength": signal.strength,
        "brain_score": brain_score,
        "metadata": {
            "pcr": vector.get("pcr", 1.0),
            "regime": vector.get("regime", "UNKNOWN"),
            "feature_strength": vector.get("feature_strength", 0.0),
            "iv": vector.get("iv_proxy", 0.0),
            "gamma": vector.get("gamma", 0.0),
            "spread_pct": vector.get("spread_pct", 0.0),
            "volume": vector.get("volume", 0.0),
            "oi": vector.get("oi", 0.0),
        },
        "timestamp": "2026-01-01T00:00:00.000000+00:00",
    }
    risk_result = risk_engine.evaluate(risk_payload)
    for k, v in risk_result.items():
        print(f"  {k}: {v}")


if __name__ == "__main__":
    main()
