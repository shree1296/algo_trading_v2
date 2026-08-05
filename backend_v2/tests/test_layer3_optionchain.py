"""Layer 3 option-chain intelligence tests for backend_v2."""

import sys
import os

# Ensure the project root is on sys.path for direct python execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.core.event_bus import event_bus
from backend_v2.layer3_optionchain import (
    AnalyticsService,
    ChainBuilder,
    ExpiryManager,
    GreeksEngine,
    IvEngine,
    StrikeSelector,
)


class TestLayer3OptionChain:
    def test_bootstrap_registers_layer3_singletons(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        result = lm.bootstrap()

        assert result["layer2"]["status"] == "READY"
        assert lm.service_registry.has("option_chain_manager")
        assert lm.service_registry.has("chain_builder")
        assert lm.service_registry.has("expiry_manager")
        assert lm.service_registry.has("strike_selector")
        assert lm.service_registry.has("analytics_service")
        assert lm.service_registry.has("pcr_engine")
        assert lm.service_registry.has("max_pain_engine")
        assert lm.service_registry.has("oi_buildup_engine")
        assert lm.service_registry.has("iv_engine")
        assert lm.service_registry.has("greeks_engine")

    def test_chain_builder_builds_snapshot(self):
        builder = ChainBuilder()
        chain = [
            {"strike": 24800, "ce_ltp": 120.0, "ce_oi": 1000, "ce_volume": 200, "ce_change_oi": 100, "pe_ltp": 80.0, "pe_oi": 800, "pe_volume": 100, "pe_change_oi": -50},
            {"strike": 25000, "ce_ltp": 200.0, "ce_oi": 2000, "ce_volume": 400, "ce_change_oi": 150, "pe_ltp": 150.0, "pe_oi": 1500, "pe_volume": 300, "pe_change_oi": -80},
        ]
        snapshot = builder.build_snapshot("NIFTY", chain, spot=25000, expiry="2026-07-02")
        assert snapshot["symbol"] == "NIFTY"
        assert snapshot["spot"] == 25000
        assert snapshot["pcr"] > 0
        assert snapshot["max_pain"] >= 0
        assert snapshot["flow_bias"] != 0
        assert snapshot["chain_quality"]["valid"] is True

    def test_expiry_and_strike_selection(self):
        expiry_manager = ExpiryManager()
        expiries = expiry_manager.get_available_expiries("NIFTY")
        assert isinstance(expiries, list)

        selector = StrikeSelector()
        strikes = selector.select_strikes([24800, 24900, 25000, 25100, 25200], spot=25000, window=1)
        assert strikes == [24900, 25000, 25100]

    def test_analytics_service_updates_and_publishes(self):
        analytics = AnalyticsService(event_bus)
        received = []
        event_bus.subscribe("OPTION_CHAIN_UPDATED_EVENT", lambda payload: received.append(payload))

        analytics.handle_tick({"symbol": "NIFTY", "ltp": 25000})
        assert analytics.option_chain_cache["NIFTY"]["spot"] == 25000
        assert received

    def test_iv_and_greeks_engine(self):
        iv_engine = IvEngine()
        greeks_engine = GreeksEngine()
        iv = iv_engine.calculate_iv(20.0, 25000.0, 25000.0, 0.01, 0.05, "CE")
        greeks = greeks_engine.calculate_greeks(20.0, 25000.0, 25000.0, 0.01, 0.05, "CE")
        assert iv > 0
        assert greeks["delta"] != 0
        assert greeks["iv"] > 0

    def test_dependency_graph_uses_layer3_components(self):
        lm = LifecycleManager(
            service_registry=ServiceRegistry(),
            dependency_container=DependencyContainer(),
        )
        lm.bootstrap()
        container = lm.dependency_container
        assert container.resolve("option_chain_manager") is not None
        assert container.resolve("chain_builder") is not None
        assert container.resolve("analytics_service") is not None
