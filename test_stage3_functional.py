"""Stage 3 functional test: chain_aggregate path produces OI-weighted flow entries."""
import sys

sys.path.insert(0, "backend_v2")

from backend_v2.layer4_features.chain_aggregate import ChainAggregator
from backend_v2.layer4_features.feature_engine import FeatureEngine
from backend_v2.layer4_features.market_state_store import state_store


def _seed_history():
    state_store.reset()
    for i in range(60):
        state_store.update(
            spot=float(20000 + i),
            max_pain=float(19950 + i),
            drift=1.0,
            high=float(20010 + i),
            low=float(19990 + i),
            volume=float(1000 + i),
            oi=float(50000 + i),
            timestamp=f"ts-{i}",
        )


def _make_chain():
    strikes = []
    for k in range(10):
        strike = 19900 + k * 100
        strikes.append(
            {
                "strike": strike,
                "CE": {
                    "oi": 1000.0,
                    "delta_oi": 100.0 if k < 5 else -50.0,
                    "iv": 18.0,
                    "delta": 0.5,
                    "gamma": 0.002,
                    "theta": -5.0,
                    "vega": 30.0,
                    "bid": 90.0,
                    "ask": 91.0,
                    "ltp": 90.5,
                    "volume": 1000.0,
                },
                "PE": {
                    "oi": 800.0,
                    "delta_oi": -40.0 if k < 5 else 60.0,
                    "iv": 19.0,
                    "delta": -0.5,
                    "gamma": 0.0018,
                    "theta": -4.0,
                    "vega": 28.0,
                    "bid": 80.0,
                    "ask": 81.0,
                    "ltp": 80.5,
                    "volume": 800.0,
                },
            }
        )
    return strikes


def main():
    _seed_history()
    chain = _make_chain()
    market_data = {"spot": 20000.0, "max_pain": 20000.0, "pcr": 1.1, "vix": 15.0}

    # 1. ChainAggregator directly
    agg = ChainAggregator.compute(chain, market_data, 20000.0)["chain_aggregate"]
    print("=== CHAIN AGGREGATE FLOW ===")
    for k in ("oi_buildup", "long_buildup", "short_buildup", "long_unwinding", "short_covering"):
        print(f"  {k}: raw={agg.get(k)}  entry={agg.get(k + '_entry')}")

    assert "long_buildup_entry" in agg, "long_buildup_entry missing"
    assert "short_covering_entry" in agg, "short_covering_entry missing"
    assert agg["long_buildup_entry"]["raw"] > 0, "long_buildup raw should be > 0"
    assert agg["long_buildup_entry"]["classification"] in ("WEAK", "MODERATE", "STRONG", "EXTREME")

    # 2. FeatureEngine with chain_aggregate passed in
    vector = FeatureEngine.build_feature_vector(
        "NIFTY25000CE",
        chain,
        market_data,
        {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL"},
        chain_aggregate=agg,
    )
    print("\n=== FEATURE VECTOR (aggregate path) ===")
    for k in ("oi_buildup", "long_buildup", "short_buildup", "long_unwinding", "short_covering"):
        print(f"  {k}: raw={vector.get(k)}  entry={vector.get(k + '_entry')}")
        assert k + "_entry" in vector, f"{k}_entry missing in vector"

    # 3. Greeks from aggregate
    print("\n=== GREEKS (aggregate) ===")
    print(f"  delta={vector.get('delta')} gamma={vector.get('gamma')} gamma_k={vector.get('gamma_k')}")
    print(f"  gamma_exposure_pct={vector.get('gamma_exposure_pct')} gamma_proxy={vector.get('gamma_proxy')}")

    # 4. ATM concentration
    print("\n=== ATM CONCENTRATION ===")
    print(f"  atm_concentration={vector.get('atm_concentration')}")
    print(f"  atm_concentration_raw={vector.get('atm_concentration_raw')}")

    # 5. Completeness
    print(f"\n=== COMPLETENESS: {vector.get('completeness_score')}% ===")

    print("\nALL STAGE 3 FUNCTIONAL ASSERTIONS PASSED")


if __name__ == "__main__":
    main()
