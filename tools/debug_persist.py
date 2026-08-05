"""Diagnose why test_feature_service_persists_vectors fails."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from backend_v2.core.event_bus import EventBus
from backend_v2.layer4_features.feature_service import FeatureEngineeringService

sample_chain_payload = {
    "symbol": "NIFTY",
    "spot": 22000.0,
    "pcr": 1.2,
    "max_pain": 21950.0,
    "vix": 16.5,
    "flow_bias": "BULLISH",
    "expiry_state": "NORMAL_EXPIRY",
    "market_regime": {"trend": "UP", "volatility": "NORMAL", "confidence": 0.8},
    "change_pcr": {"pcr_change": 0.03, "pcr_change_pct": 2.5},
    "strikes": [
        {
            "strike": 22000,
            "ce_price_chg": 1.2,
            "pe_price_chg": -0.5,
            "gamma_zone_score": 120000.0,
            "liquidity": "HIGH",
            "ce": {
                "ltp": 120.0,
                "previous_ltp": 110.0,
                "price_change": 10.0,
                "volume": 2500,
                "previous_volume": 1800,
                "volume_change": 700,
                "oi": 3000,
                "previous_oi": 2500,
                "delta_oi": 500,
                "spread_pct": 0.8,
                "depth": {"bid": {"quantity": 100, "orders": 5}, "ask": {"quantity": 90, "orders": 4}},
                "timestamp": "2026-07-01T10:00:00",
                "expiry": "2026-07-02",
            },
            "pe": {
                "ltp": 90.0,
                "previous_ltp": 85.0,
                "price_change": 5.0,
                "volume": 2000,
                "previous_volume": 1600,
                "volume_change": 400,
                "oi": 2800,
                "previous_oi": 2400,
                "delta_oi": 400,
                "spread_pct": 0.7,
                "depth": {"bid": {"quantity": 80, "orders": 4}, "ask": {"quantity": 70, "orders": 3}},
                "timestamp": "2026-07-01T10:00:00",
                "expiry": "2026-07-02",
            },
        }
    ],
}

service = FeatureEngineeringService(bus=EventBus(), db_path=None)
vectors = service.process_chain(sample_chain_payload)
print(f"num vectors: {len(vectors)}")
for v in vectors:
    print("symbol:", v["symbol"])
    print("  feature_quality:", v["feature_quality"])
    print("  completeness:", v["features"].get("completeness_score"))
    print("  regime:", v["features"].get("regime"))
    print("  ltp:", v["features"].get("ltp"))
    print("  timestamp:", v["features"].get("timestamp"))
    print("  spread_pct:", v["features"].get("spread_pct"))
    print("  pcr:", v["features"].get("pcr"))
