"""Verify the three production fixes end-to-end at the unit level."""

import asyncio
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from backend_v2.core.event_bus import EventBus
from backend_v2.layer4_features.feature_engine import FeatureEngine
from backend_v2.layer4_features.market_state_store import state_store
from backend_v2.layer6_probability.brain_score_engine import BrainScoreEngine


def test_event_bus_shutdown():
    print("=== TEST 1: EventBus graceful shutdown ===")
    bus = EventBus()
    calls = []

    def cb(payload=None, **kwargs):
        calls.append(payload)

    bus.subscribe("EVENT", cb)
    bus.begin_shutdown()

    # After shutdown, publish must be a no-op (no RuntimeError, no scheduling)
    bus.publish_sync("EVENT", {"x": 1})
    assert len(calls) == 0, "publish_sync should be a no-op after shutdown"
    print("  publish_sync after shutdown: no-op OK")

    # publish_threadsafe after shutdown must no-op without scheduling
    ret = bus.publish_threadsafe("EVENT", {"x": 2})
    assert ret is None, "publish_threadsafe should be a no-op after shutdown"
    print("  publish_threadsafe after shutdown: no-op OK")

    # begin_shutdown is idempotent
    bus.begin_shutdown()
    print("  begin_shutdown idempotent OK")
    print("  PASS")


def test_feature_completeness():
    print("\n=== TEST 2: Feature completeness (availability-aware) ===")
    # Simulate warm-up with sparse history
    chain = [
        {
            "strike": 24000,
            "CE": {"ltp": 120.0, "oi": 1000, "delta": 0.5, "iv": 12.0},
            "PE": {"ltp": 90.0, "oi": 800, "delta": -0.4, "iv": 11.0},
        }
    ]
    market_data = {
        "spot": 24000.0,
        "ltp": 24000.0,
        "pcr": 0.9,
        "max_pain": 24000.0,
        "vix": 12.0,
        "flow_bias": "BULLISH",
        "timestamp": "2024-01-01T09:30:00",
        "iv_proxy": 12.0,
    }
    regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL"}

    # Warm-up: add a few history points
    for i in range(6):
        state_store.update(
            spot=24000 + i,
            max_pain=24000,
            drift=0.1,
            high=24000 + i + 1,
            low=24000 + i - 1,
            volume=1000 + i * 100,
            oi=10000 + i * 100,
            timestamp=f"2024-01-01T09:{i:02d}:00",
        )

    vector = FeatureEngine.build_feature_vector(
        "NIFTY06AUG25CE", chain, market_data, regime_data
    )
    completeness = vector.get("completeness_score")
    print(f"  completeness_score = {completeness}")
    assert completeness >= 70, f"Expected completeness >= 70, got {completeness}"
    print(f"  regime = {vector.get('regime')}")
    print(f"  ltp = {vector.get('ltp')}")
    print(f"  timestamp = {vector.get('timestamp')}")
    print("  PASS")


def test_brain_score():
    print("\n=== TEST 3: Brain score reflects real market state ===")
    bse = BrainScoreEngine()
    score = bse.compute(
        {
            "scanner_score": 80,
            "metadata": {
                "pcr": 0.85,
                "regime": "BULLISH",
                "gamma": 300000,
                "magnet_score": 60,
                "feature_strength": 0.8,
                "patterns": [{"pattern": "Momentum", "confidence": 0.9}],
                "risks": [],
            },
        },
        probability=75.0,
        confidence=80.0,
    )
    print(f"  brain_score = {score}")
    assert score >= 55, f"Expected brain_score >= 55, got {score}"
    print("  PASS")


if __name__ == "__main__":
    test_event_bus_shutdown()
    test_feature_completeness()
    test_brain_score()
    print("\n=== ALL TESTS PASSED ===")
