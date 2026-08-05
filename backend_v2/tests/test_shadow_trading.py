from __future__ import annotations

from backend_v2.core.dependency_container import DependencyContainer
from backend_v2.core.lifecycle import LifecycleManager
from backend_v2.core.registry import ServiceRegistry
from backend_v2.layer0.health_manager import HealthManager


class ShadowBrokerRouter:
    def __init__(self) -> None:
        self.orders: list[dict] = []

    def route(self, order: dict) -> dict:
        self.orders.append(order)
        return {"status": "SHADOW_SUBMITTED", "broker": "shadow", "order_id": "shadow-order", "route": "shadow"}


def test_shadow_trading_pipeline_runs_without_live_broker_execution() -> None:
    lifecycle = LifecycleManager(
        health_manager=HealthManager(),
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer(),
    )
    result = lifecycle.bootstrap()

    assert result["layer22"]["status"] == "READY"
    assert result["layer23"]["status"] == "READY"

    bus = lifecycle.service_registry.get("event_bus")
    assert bus is not None

    shadow_router = ShadowBrokerRouter()
    lifecycle.service_registry.register("broker_router", shadow_router)
    lifecycle.dependency_container.register("broker_router", shadow_router)

    execution_engine = lifecycle.service_registry.get("execution_engine")
    execution_engine.broker_router = shadow_router
    execution_manager = lifecycle.service_registry.get("execution_manager")
    execution_manager.execution_engine.broker_router = shadow_router

    probability_payload = {
        "symbol": "NIFTY",
        "win_probability": 78.0,
        "confidence": 80.0,
        "probability": 78.0,
        "metadata": {
            "scanner_name": "momentum_burst",
            "pcr": 1.2,
            "gamma_proxy": 650000.0,
            "max_pain_distance": 100.0,
            "spread_pct": 0.8,
            "volume": 1000.0,
            "oi": 800.0,
            "slippage": 0.2,
            "iv": 24.0,
            "iv_change": 0.7,
            "oi_buildup": 0.9,
            "feature_strength": 0.8,
            "scanner_strength": 0.75,
            "regime": "MOMENTUM_BULL",
            "option_chain_complete": True,
        },
    }

    bus.publish_sync("PROBABILITY_UPDATED_EVENT", probability_payload)

    signal_manager = lifecycle.service_registry.get("signal_manager")
    risk_manager = lifecycle.service_registry.get("risk_manager")
    execution_manager = lifecycle.service_registry.get("execution_manager")
    signal = signal_manager.get_latest("NIFTY")
    risk_decision = risk_manager.get_latest("NIFTY")
    execution = execution_manager.get_latest("NIFTY")

    assert signal is not None
    assert signal.action == "BUY"
    assert risk_decision is not None
    assert risk_decision["approved"] is True
    assert execution is not None
    assert execution.symbol == "NIFTY"
    assert shadow_router.orders and shadow_router.orders[0]["action"] == "BUY"

    outcome_manager = lifecycle.service_registry.get("outcome_manager")
    outcome_manager.update_latest("pred-1", {"prediction_id": "pred-1", "symbol": "NIFTY", "predicted_probability": 0.74, "scanner": "momentum_burst"})

    analytics_manager = lifecycle.service_registry.get("analytics_manager")
    analytics_manager.handle_outcome({"prediction_id": "pred-1", "symbol": "NIFTY", "predicted_probability": 0.74, "scanner": "momentum_burst"})

    pattern_manager = lifecycle.service_registry.get("pattern_manager")
    pattern_manager.handle_outcome({"prediction_id": "pred-1", "symbol": "NIFTY", "predicted_probability": 0.74, "scanner": "momentum_burst"})
    pattern_manager.handle_analytics({"metrics": {"confidence": 0.82}})

    learning_manager = lifecycle.service_registry.get("learning_manager")
    learning_manager.handle_analytics_updated({"metrics": {"confidence": 0.82}})
    learning_manager.handle_pattern_library_updated({"patterns": [{"id": "p1"}]})

    governance_manager = lifecycle.service_registry.get("governance_manager")
    governance_manager.handle_model_updated({"version": "v1", "timestamp": "now", "metrics": {"confidence": 0.95}})

    explanation_manager = lifecycle.service_registry.get("explanation_manager")
    explanation_manager.generate({"symbol": "NIFTY", "action": "BUY", "strength": 0.8})

    strategy_manager = lifecycle.service_registry.get("strategy_manager")
    strategy_manager.select_active_strategies({"symbol": "NIFTY", "confidence": 0.82})

    portfolio_manager = lifecycle.service_registry.get("portfolio_manager")
    portfolio_payload = {
        "positions": [
            {"symbol": "RELIANCE", "sector": "IT", "side": "LONG", "exposure": 120000, "delta": 3000, "gamma": 150, "theta": -40, "vega": 120},
            {"symbol": "HDFCBANK", "sector": "BANKING", "side": "LONG", "exposure": 90000, "delta": 2200, "gamma": 100, "theta": -30, "vega": 90},
        ]
    }
    portfolio_manager.analyze_portfolio(portfolio_payload)

    capital_manager = lifecycle.service_registry.get("capital_manager")
    capital_manager.optimize({"total_capital": 1000000, "portfolio_win_probability": 0.6, "win_loss_ratio": 1.6})

    market_memory_manager = lifecycle.service_registry.get("market_memory_manager")
    market_memory_manager.record_event("SIGNAL_GENERATED_EVENT", {"symbol": "NIFTY", "action": "BUY"})

    research_manager = lifecycle.service_registry.get("research_manager")
    research_manager.evaluate_event("MODEL_APPROVED_EVENT", {"historical_data": [1, 2, 3], "experiment_id": "exp-1"})

    promotion_manager = lifecycle.service_registry.get("promotion_manager")
    promotion_manager.handle_research_completed({
        "candidate": {
            "model_id": "m1",
            "version_id": "v1",
            "checksum": "abc",
            "model_blob": "blob",
            "benchmarks": {"score": 0.9},
            "feature_schema": {"f1": "float"},
        },
        "historical_dataset": [{"x": 1}, {"x": 2}],
    })

    bus.publish_sync("SYSTEM_HEARTBEAT_EVENT", {"cpu": 1.0, "mem": 2.0})
    bus.publish_sync("ANALYTICS_UPDATED_EVENT", {"metrics": {"confidence": 0.86}})
    bus.publish_sync("PORTFOLIO_SUMMARY_EVENT", {"summary": "healthy"})

    analytics_repository = lifecycle.service_registry.get("analytics_repository")
    portfolio_repository = lifecycle.service_registry.get("portfolio_repository")
    capital_repository = lifecycle.service_registry.get("capital_repository")
    monitoring_repository = lifecycle.service_registry.get("monitoring_repository")
    research_repository = lifecycle.service_registry.get("research_repository")
    promotion_repository = lifecycle.service_registry.get("production_repository")

    assert analytics_repository.get_latest("AI_ANALYTICS") is not None
    assert portfolio_repository.get_latest("PORTFOLIO_SUMMARY") is not None
    assert capital_repository.get_latest("CAPITAL_PLANS") is not None
    assert monitoring_repository.get_latest("SYSTEM_METRICS") is not None
    assert research_repository.get_latest("RESEARCH_EXPERIMENTS") is not None
    assert promotion_repository.get_latest("ACTIVE_MODEL") is not None
