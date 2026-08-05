"""Stage 2 functional test: build a realistic feature vector and validate new features."""
import sys
sys.path.insert(0, '.')

from backend_v2.layer4_features.market_state_store import state_store
from backend_v2.layer4_features.feature_engine import FeatureEngine

# Seed 55 bars -> READY
state_store.reset()
state_store.seed_history(
    close=[100 + i for i in range(55)],
    high=[101 + i for i in range(55)],
    low=[99 + i for i in range(55)],
    volume=[1000 + i * 10 for i in range(55)],
    oi=[10000 + i * 100 for i in range(55)],
    max_pain=[103 + i for i in range(55)],
)

# Build a realistic option chain around spot=154 (derive from last close)
spot = state_store.close_history[-1]  # 154
chain = []
for k in range(-10, 11):
    strike = 154 + k * 5
    delta = 0.5 * (1 if k < 0 else -1 if k > 0 else 0)
    gamma = 0.002
    coi = 500 - abs(k) * 40  # more flow near ATM
    row = {
        "strike": strike,
        "ce_change_oi": coi if k <= 0 else -coi,
        "pe_change_oi": coi if k >= 0 else -coi,
        "ce": {
            "oi": 10000 + abs(k) * 500,
            "delta": delta,
            "gamma": gamma,
        },
        "pe": {
            "oi": 10000 + abs(k) * 400,
            "delta": -delta,
            "gamma": gamma,
        },
    }
    chain.append(row)

market_data = {
    "spot": spot,
    "pcr": 1.1,
    "max_pain": 154,
    "iv_proxy": 14.5,
    "spread": 0.8,
    "flow_bias": "BULLISH",
    "volatility_regime": "NORMAL",
    "ltp": 154.0,
}
regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL"}

vec = FeatureEngine.build_feature_vector("TESTCE", chain, market_data, regime_data)

print("=== FEATURE STATE ===")
print("feature_state:", vec.get("feature_state"))
print("completeness_score:", vec.get("completeness_score"))

print("\n=== OI-WEIGHTED FLOWS ===")
for k in ("oi_buildup", "long_buildup", "short_buildup", "long_unwinding", "short_covering"):
    print(f"  {k}: raw={vec.get(k)} entry={vec.get(k + '_entry')}")

print("\n=== MOMENTUM ===")
print("  price_acceleration:", vec.get("price_acceleration"))
print("  oi_acceleration:", vec.get("oi_acceleration"))
print("  volume_acceleration:", vec.get("volume_acceleration"))
print("  momentum_availability:", vec.get("momentum_availability"))

print("\n=== MARKET STRUCTURE ===")
print("  max_pain_distance:", vec.get("max_pain_distance"))
print("  max_pain_distance_pct:", vec.get("max_pain_distance_pct"))
print("  max_pain_drift:", vec.get("max_pain_drift"), "avail:", vec.get("max_pain_drift_available"))
print("  magnet_strength:", vec.get("magnet_strength"))
print("  spread_pct:", vec.get("spread_pct"))

print("\n=== GREEKS ===")
print("  delta:", vec.get("delta"), "gamma:", vec.get("gamma"))
print("  gamma_k:", vec.get("gamma_k"))
print("  gamma_exposure_pct:", vec.get("gamma_exposure_pct"))
print("  gamma_proxy:", vec.get("gamma_proxy"))

print("\n=== ATM CONCENTRATION ===")
print("  atm_concentration:", vec.get("atm_concentration"))
print("  atm_concentration_raw:", vec.get("atm_concentration_raw"))
print("  atm_concentration_normalized:", vec.get("atm_concentration_normalized"))
print("  atm_concentration_available:", vec.get("atm_concentration_available"))

print("\n=== NORMALIZATION METADATA ===")
print("  _normalization keys:", list(vec.get("_normalization", {}).keys())[:8])

print("\n=== AVAILABILITY ===")
print("  _availability keys:", len(vec.get("_availability", {})), "market_structure:", vec.get("_availability").get("market_structure"))

# Assertions
assert vec["feature_state"] == "READY"
# At least one OI flow must be non-zero (OI-weighted magnitude works)
flows = [vec[k] for k in ("long_buildup", "short_buildup", "long_unwinding", "short_covering")]
assert any(f > 0 for f in flows), "at least one OI flow should be positive"
assert vec["max_pain_drift_available"] is True
assert vec["magnet_strength"] > 0
assert vec["gamma_exposure_pct"] >= 0 and vec["gamma_exposure_pct"] <= 1
# gamma_proxy must equal genuine gamma_exposure_pct (not bollinger / not 0)
assert vec["gamma_proxy"] == vec["gamma_exposure_pct"], "gamma_proxy must be genuine"
assert vec["atm_concentration_available"] is True
assert vec["_normalization"] is not None

print("\nALL FUNCTIONAL ASSERTIONS PASSED")
