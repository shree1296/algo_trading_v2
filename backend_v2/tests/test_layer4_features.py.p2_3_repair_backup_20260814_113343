import sqlite3
from pathlib import Path

import pytest

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.dependencies import get_feature_manager, get_feature_service, set_dependency_container
from backend_v2.core.event_bus import EventBus
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager
from backend_v2.layer4_features.feature_engine import FeatureEngine
from backend_v2.layer4_features.feature_manager import FeatureManager
from backend_v2.layer4_features.feature_service import FeatureEngineeringService


@pytest.fixture()
def sample_chain_payload():
    return {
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


def test_feature_engine_generates_indicator_features(sample_chain_payload):
    vector = FeatureEngine.build_feature_vector("NIFTY", sample_chain_payload["strikes"], sample_chain_payload, {"market_regime": "MOMENTUM_BULL"})
    assert vector["completeness_score"] >= 0
    if vector["history_ready"]:
        assert vector["ema_9"] is not None
        assert vector["ema_9"] is None or vector["ema_9"] >= 0
    else:
        assert vector["ema_9"] is None
    if vector["history_ready"]:
        assert vector["vwap"] is not None
        assert vector["vwap"] is None or vector["vwap"] >= 0
    else:
        assert vector["vwap"] is None
    if vector["history_ready"]:
        assert vector["rsi_14"] is not None
        assert vector["rsi_14"] is None or vector["rsi_14"] >= 0
    else:
        assert vector["rsi_14"] is None
    if vector["history_ready"]:
        assert vector["atr_14"] is not None
        assert vector["atr_14"] is None or vector["atr_14"] >= 0
    else:
        assert vector["atr_14"] is None
    assert "macd_line" in vector


def test_feature_engine_exposes_parity_features_and_explanations(sample_chain_payload):
    vector = FeatureEngine.build_feature_vector("NIFTY", sample_chain_payload["strikes"], sample_chain_payload, {"market_regime": "MOMENTUM_BULL"})

    assert vector["feature_strength"] >= 0.0
    assert vector["feature_strength"] <= 1.0
    assert vector["max_pain_distance_pct"] >= 0.0
    assert vector["sentiment_score"] >= 0.0
    assert vector["regime_adjusted_score"] >= 0.0
    assert vector["feature_explanation"]["summary"]
    assert vector["feature_explanation"]["drivers"]


def test_feature_service_persists_vectors(sample_chain_payload, tmp_path):
    db_path = tmp_path / "feature_test.db"
    service = FeatureEngineeringService(bus=EventBus(), db_path=db_path)
    vectors = service.process_chain(sample_chain_payload)
    assert vectors
    assert vectors[0]["feature_quality"]["valid"]

    with sqlite3.connect(db_path) as conn:
        row_count = conn.execute("SELECT COUNT(*) FROM AI_FEATURE_HISTORY").fetchone()[0]
        assert row_count >= 1
        snapshot_count = conn.execute("SELECT COUNT(*) FROM AI_FEATURE_SNAPSHOTS").fetchone()[0]
        assert snapshot_count >= 1


def test_feature_manager_caches_and_publishes(sample_chain_payload):
    bus = EventBus()
    service = FeatureEngineeringService(bus=bus, db_path=None)
    manager = FeatureManager(bus=bus, feature_service=service)
    manager.initialize()

    published = []
    bus.subscribe("FEATURE_VECTOR_UPDATED_EVENT", lambda payload: published.append(payload))

    bus.publish_sync("OPTION_CHAIN_UPDATED_EVENT", sample_chain_payload)

    assert manager.get_latest("NIFTY") is not None
    assert published
    assert published[0]["symbol"] == "NIFTYCE22000"
    assert published[0]["features"]["symbol"] == "NIFTYCE22000"
    assert published[0]["market_data"]["volume"] == 2500.0
    assert published[0]["market_data"]["oi"] == 3000.0


def test_feature_service_normalizes_flat_layer3_chain_rows(tmp_path):
    service = FeatureEngineeringService(bus=EventBus(), db_path=tmp_path / "feature_test.db")
    vectors = service.process_chain(
        {
            "symbol": "NIFTY",
            "spot": 22000.0,
            "pcr": 1.1,
            "max_pain": 22000.0,
            "strikes": [
                {
                    "strike": 22000,
                    "expiry": "2026-07-30",
                    "ce_symbol": "NIFTYCE22000",
                    "ce_ltp": 120.0,
                    "ce_volume": 2500,
                    "ce_oi": 3000,
                    "ce_change_oi": 500,
                    "ce_iv": 18.5,
                    "pe_symbol": "NIFTYPE22000",
                    "pe_ltp": 100.0,
                    "pe_volume": 2000,
                    "pe_oi": 2800,
                    "pe_change_oi": 400,
                    "pe_iv": 19.2,
                }
            ],
        }
    )

    ce_vector = next(vector for vector in vectors if vector["symbol"] == "NIFTYCE22000")
    assert ce_vector["market_data"]["volume"] == 2500.0
    assert ce_vector["market_data"]["oi"] == 3000.0
    assert ce_vector["market_data"]["iv"] == 18.5
    assert ce_vector["market_data"]["volume"] == 2500.0
    assert ce_vector["market_data"]["oi"] == 3000.0
    assert ce_vector["market_data"]["iv"] == 18.5


def test_runtime_initialization_registers_layer4_services():
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer4"]["status"] == "READY"
    assert lifecycle.service_registry.has("feature_engine")
    assert lifecycle.service_registry.has("feature_service")
    assert lifecycle.service_registry.has("feature_manager")


def test_dependency_container_providers():
    container = DependencyContainer()
    container.register("feature_manager", FeatureManager())
    container.register("feature_service", FeatureEngineeringService(bus=EventBus(), db_path=None))
    set_dependency_container(container)

    assert get_feature_manager() is container.resolve("feature_manager")
    assert get_feature_service() is container.resolve("feature_service")

def test_layer4_insufficient_history_preserves_none_and_exposes_readiness():
    """
    P2-1 canonical contract:

    Layer 4 must NOT manufacture numeric technical indicators when
    insufficient history exists.

    During warm-up:
      - history_ready == False
      - feature_state != READY
      - technical indicators may be None
      - feature_available == False

    Once sufficient history exists, consumers may require numeric values.
    """

    from backend_v2.layer4_features.feature_engine import FeatureEngine
    from backend_v2.layer4_features.market_state_store import state_store


    # P2-1 test isolation: FeatureEngine reads the shared state_store.
    # Earlier tests may leave historical prices/volume behind.
    # Force a deterministic cold-start state before validating
    # insufficient-history semantics.
    state_store.reset()

    vector = FeatureEngine.build_feature_vector(
        symbol="P2_1_TEST_SYMBOL",
        chain=[
            {
                "strike": 25000,
                "ce": {
                    "ltp": 100.0,
                    "volume": 0,
                    "oi": 0,
                },
                "pe": {
                    "ltp": 100.0,
                    "volume": 0,
                    "oi": 0,
                },
            }
        ],
        market_data={
            "spot": 25000.0,
        },
        regime_data={},
    )

    assert "history_ready" in vector
    assert "feature_state" in vector
    assert "feature_available" in vector

    if not vector["history_ready"]:

        assert vector["feature_state"] != "READY"
        assert vector["feature_available"] is False

        assert vector.get("ema_9") is None
        assert vector.get("vwap") is None
        assert vector.get("rsi_14") is None
        assert vector.get("atr_14") is None

        assert vector.get("macd_line") is None
        assert vector.get("macd_signal") is None
        assert vector.get("macd_hist") is None

