"""FastAPI dependency injection providers for backend_v2.

This module provides resolver functions for FastAPI dependency injection.
All providers resolve services from the global DependencyContainer.

Usage in route handlers:

    @app.get("/market/cache")
    async def get_cache(cache: MarketCache = Depends(get_market_cache)):
        return cache.get_all_quotes()

"""

import logging
from typing import Any

from backend_v2.core.dependency_container import DependencyContainer

# Global container reference (initialized during bootstrap)
_container: DependencyContainer | None = None

logger = logging.getLogger(__name__)


class _FallbackBrokerAuthService:
    """Offline broker compatibility service used when the real broker adapter is unavailable."""

    def __init__(self, init_error: Exception | None = None) -> None:
        self._init_error = init_error
        self._init_error_type: str | None = None
        self._init_error_msg: str | None = None
        if init_error is not None:
            self._init_error_type = type(init_error).__name__
            self._init_error_msg = str(init_error)

    def get_login_url(self) -> str:
        try:
            from backend_v2.config import settings

            if settings.KITE_API_KEY:
                return f"https://kite.zerodha.com/connect/login?api_key={settings.KITE_API_KEY}&v=3"
        except Exception:
            logger.exception("P3-1: suppressed exception in dependencies.py:42 function=<module>")
        return ""

    def generate_session(self, request_token: str) -> dict[str, Any]:
        return {"user_id": None, "access_token": None, "request_token": request_token}

    def get_status(self) -> dict[str, Any]:
        base = {
            "logged_in": False,
            "connected": False,
            "status": "AUTH_REQUIRED",
            "broker_status": "AUTH_REQUIRED",
            "market_available": False,
            "mode": "offline",
            "margins": None,
            "service_type": "fallback",
            "di_status": "BROKEN",
        }
        if self._init_error:
            base["di_error_info"] = {
                "type": self._init_error_type,
                "message": self._init_error_msg,
            }
        else:
            base["di_error_info"] = None
        return base

    def logout(self) -> dict[str, Any]:
        return {"message": "Logged out successfully"}

    def get_session(self) -> dict[str, Any] | None:
        return None

    def get_profile(self) -> dict[str, Any]:
        return {}

    def get_margins(self) -> dict[str, Any]:
        return {}

    def get_positions(self) -> list[dict[str, Any]]:
        return []

    def get_holdings(self) -> list[dict[str, Any]]:
        return []


class _FallbackBrokerSessionRepository:
    """Simple in-memory repository fallback used when no repository is registered."""

    def __init__(self) -> None:
        self._session: dict[str, Any] | None = None

    def load(self) -> dict[str, Any] | None:
        return self._session

    def save(self, data: dict[str, Any]) -> None:
        self._session = data

    def clear(self) -> None:
        self._session = None


def set_dependency_container(container: DependencyContainer) -> None:
    """Set the global dependency container (called during bootstrap)."""
    global _container
    _container = container


def get_container() -> DependencyContainer:
    """Get the global dependency container or a lightweight fallback for tests."""
    if _container is None:
        return DependencyContainer()
    return _container


# Layer 1 Market Data Providers

def get_event_bus() -> Any:
    """Get EventBus singleton from the runtime container."""
    container = get_container()
    bus = container.resolve("event_bus")
    if bus is None:
        return None
    return bus


def get_enterprise_event_bus() -> Any:
    """Get the Phase 1 Enterprise Event Bus (lazy singleton, additive).

    Wraps the legacy ``event_bus`` and adds envelope versioning, idempotency,
    ordering, contract validation against the governance EVENT_SCHEMA_REGISTRY,
    retry, and DLQ. Purely additive: legacy ``get_event_bus()`` callers are
    untouched. If ``event_bus`` is not registered yet, returns None.
    """
    container = get_container()
    eb = container.resolve("enterprise_event_bus")
    if eb is not None:
        return eb
    legacy = container.resolve("event_bus")
    if legacy is None:
        return None
    from backend_v2.eventbus.instance import _create_enterprise_bus

    eb = _create_enterprise_bus(legacy)
    container.register("enterprise_event_bus", eb)
    return eb


def get_engine_registry() -> Any:
    """Get the Phase 2 engine registry (lazy singleton, additive).

    Loads canonical ENGINE.* ids from the governance
    ``engine_contract_registry.json`` and maps them to adapters. Purely
    additive and disabled until validated; returns None if unavailable.
    """
    container = get_container()
    reg = container.resolve("engine_registry")
    if reg is not None:
        return reg
    try:
        from backend_v2.layer15_governance.engine_registry import EngineRegistry

        reg = EngineRegistry()
        container.register("engine_registry", reg)
    except Exception:
        return None
    return reg


def get_execution_coordinator() -> Any:
    """Get the Phase 2 pipeline-aware execution coordinator (lazy singleton).

    Sits under the existing LifecycleManager. Additive and disabled until
    validated; returns None if the engine registry is unavailable.
    """
    container = get_container()
    coord = container.resolve("execution_coordinator")
    if coord is not None:
        return coord
    reg = get_engine_registry()
    if reg is None:
        return None
    try:
        from backend_v2.layer2_runtime.execution_coordinator import ExecutionCoordinator

        coord = ExecutionCoordinator(engine_registry=reg)
        container.register("execution_coordinator", coord)
    except Exception:
        return None
    return coord


def get_market_cache() -> Any:
    """Get MarketCache service from container."""
    container = get_container()
    cache = container.resolve("market_cache")
    if cache is None:
        return None
    return cache


def get_market_feed() -> Any:
    """Get WebsocketManager (market_feed) service from container."""
    container = get_container()
    feed = container.resolve("market_feed")
    if feed is None:
        return None
    return feed


def get_client_websocket() -> Any:
    """Get ClientWebsocketManager service from container."""
    container = get_container()
    ws = container.resolve("client_websocket")
    if ws is None:
        return None
    return ws


def get_option_chain_service() -> Any:
    """Get OptionChainService from container."""
    container = get_container()
    svc = container.resolve("option_chain_service")
    if svc is None:
        return None
    return svc


def get_subscription_manager() -> Any:
    """Get DynamicSubscriptionManager from container."""
    container = get_container()
    mgr = container.resolve("subscription_manager")
    if mgr is None:
        raise RuntimeError("DynamicSubscriptionManager not registered in DependencyContainer")
    return mgr


def get_live_quotes() -> dict:
    """Get LIVE_QUOTES dict from container."""
    container = get_container()
    quotes = container.resolve("live_quotes")
    if quotes is None:
        raise RuntimeError("LIVE_QUOTES not registered in DependencyContainer")
    return quotes


def get_runtime_manager() -> Any:
    """Get RuntimeManager from container."""
    container = get_container()
    manager = container.resolve("runtime_manager")
    if manager is None:
        raise RuntimeError("RuntimeManager not registered in DependencyContainer")
    return manager


def get_scheduler() -> Any:
    """Get Scheduler from container."""
    container = get_container()
    scheduler = container.resolve("scheduler")
    if scheduler is None:
        raise RuntimeError("Scheduler not registered in DependencyContainer")
    return scheduler


def get_service_monitor() -> Any:
    """Get ServiceMonitor from container."""
    container = get_container()
    monitor = container.resolve("service_monitor")
    if monitor is None:
        raise RuntimeError("ServiceMonitor not registered in DependencyContainer")
    return monitor


def get_runtime_state() -> Any:
    """Get RuntimeState from container."""
    container = get_container()
    state = container.resolve("runtime_state")
    if state is None:
        raise RuntimeError("RuntimeState not registered in DependencyContainer")
    return state


def get_option_chain_manager() -> Any:
    """Get OptionChainManager from container."""
    container = get_container()
    manager = container.resolve("option_chain_manager")
    if manager is None:
        raise RuntimeError("OptionChainManager not registered in DependencyContainer")
    return manager


def get_analytics_service() -> Any:
    """Get AnalyticsService from container."""
    container = get_container()
    service = container.resolve("analytics_service")
    if service is None:
        raise RuntimeError("AnalyticsService not registered in DependencyContainer")
    return service


def get_feature_manager() -> Any:
    """Get FeatureManager singleton from container."""
    container = get_container()
    mgr = container.resolve("feature_manager")
    if mgr is None:
        raise RuntimeError("FeatureManager not registered in DependencyContainer")
    return mgr


def get_feature_service() -> Any:
    """Get FeatureEngineeringService from container."""
    container = get_container()
    svc = container.resolve("feature_service")
    if svc is None:
        raise RuntimeError("FeatureEngineeringService not registered in DependencyContainer")
    return svc


def get_scanner_manager() -> Any:
    """Get the lifecycle-managed ScannerManager from the runtime container."""
    if _container is None:
        raise RuntimeError("DependencyContainer is not initialized; ScannerManager runtime is unavailable")
    container = get_container()
    mgr = container.resolve("scanner_manager")
    if mgr is None:
        raise RuntimeError("ScannerManager not registered in DependencyContainer")
    print(f"GET_SCANNER_MANAGER id={id(mgr)}")
    return mgr


def get_probability_manager() -> Any:
    """Get ProbabilityManager from container."""
    container = get_container()
    service = container.resolve("probability_manager")
    if service is None:
        raise RuntimeError("ProbabilityManager not registered in DependencyContainer. LifecycleManager must initialize it.")
    return service



def get_probability_engine() -> Any:
    """Get ProbabilityEngine from container."""
    container = get_container()
    engine = container.resolve("probability_engine")
    if engine is None:
        raise RuntimeError("ProbabilityEngine not registered in DependencyContainer")
    return engine


def get_confidence_engine() -> Any:
    """Get ConfidenceEngine from container."""
    container = get_container()
    engine = container.resolve("confidence_engine")
    if engine is None:
        raise RuntimeError("ConfidenceEngine not registered in DependencyContainer")
    return engine


def get_signal_manager() -> Any:
    """Get SignalManager from container."""
    container = get_container()
    service = container.resolve("signal_manager")
    if service is None:
        raise RuntimeError("SignalManager not registered in DependencyContainer. LifecycleManager must initialize it.")
    return service



def get_signal_engine() -> Any:
    """Get SignalEngine from container."""
    container = get_container()
    engine = container.resolve("signal_engine")
    if engine is None:
        raise RuntimeError("SignalEngine not registered in DependencyContainer")
    return engine


def get_risk_engine() -> Any:
    """Get RiskEngine from container."""
    container = get_container()
    engine = container.resolve("risk_engine")
    if engine is None:
        raise RuntimeError("RiskEngine not registered in DependencyContainer")
    return engine


def get_risk_manager() -> Any:
    """Get RiskManager from container."""
    container = get_container()
    service = container.resolve("risk_manager")
    if service is None:
        raise RuntimeError("RiskManager not registered in DependencyContainer. LifecycleManager must initialize it.")
    return service



def get_execution_manager() -> Any:
    container = get_container()
    mgr = container.resolve("execution_manager")
    if mgr is None:
        raise RuntimeError(
            "ExecutionManager has not been initialized by LifecycleManager."
        )
    return mgr

def get_execution_engine() -> Any:
    """Get ExecutionEngine from container."""
    container = get_container()
    engine = container.resolve("execution_engine")
    if engine is None:
        raise RuntimeError("ExecutionEngine not registered in DependencyContainer")
    return engine


def get_broker_auth_service() -> Any:
    """Get broker auth/session compatibility service from the container."""
    container = get_container()
    service = container.resolve("broker_auth_service")
    if service is None:
        try:
            from backend_v2.broker.zerodha.auth import ZerodhaAuth

            service = ZerodhaAuth()
        except Exception as exc:
            logger.exception("ZerodhaAuth() initialization FAILED")
            # Determine deployment mode: LIVE re-raises, dev/test uses fallback
            try:
                from backend_v2.config import settings

                market_mode = settings.MARKET_MODE
            except Exception:
                market_mode = "MOCK"
            if market_mode == "LIVE":
                raise RuntimeError(
                    f"Broker auth DI broken in LIVE mode. ZerodhaAuth() failed: "
                    f"[{type(exc).__name__}] {exc}"
                ) from exc
            service = _FallbackBrokerAuthService(init_error=exc)

        container.register("broker_auth_service", service)

    return service


# ─── NEW PROVIDERS INSERTED HERE ──────────────────────────────────

def get_broker_session_repository() -> Any:
    """
    Get BrokerSessionRepository singleton from the dependency container.

    Falls back to an in-memory repository if none is registered.
    """
    container = get_container()
    repo = container.resolve("broker_session_repository")
    if repo is None:
        # Use the fallback in-memory repository defined above
        repo = _FallbackBrokerSessionRepository()
        container.register("broker_session_repository", repo)
    return repo


def get_broker_account_service() -> Any:
    """
    Get BrokerAccountService singleton from the dependency container.

    BrokerAccountService provides cached broker account information
    (profile, margins, positions and holdings).
    """
    container = get_container()

    service = container.resolve("broker_account_service")

    if service is None:
        from backend_v2.services.broker_account_service import (
            BrokerAccountService,
        )

        service = BrokerAccountService()

        container.register(
            "broker_account_service",
            service,
        )

    return service


# ─── CONTINUE WITH REMAINING PROVIDERS ──────────────────────────

def get_explainability_engine() -> Any:
    """Get ExplainabilityEngine from container."""
    container = get_container()
    engine = container.resolve("explainability_engine")
    if engine is None:
        raise RuntimeError("ExplainabilityEngine not registered in DependencyContainer")
    return engine


def get_explanation_manager() -> Any:
    """Get ExplanationManager from container."""
    container = get_container()
    mgr = container.resolve("explanation_manager")
    if mgr is None:
        raise RuntimeError("ExplanationManager not registered in DependencyContainer")
    return mgr


def get_prediction_trace() -> Any:
    """Get PredictionTrace from container."""
    container = get_container()
    trace = container.resolve("prediction_trace")
    if trace is None:
        # Lazy-instantiate a default PredictionTrace to simplify wiring for callers
        try:
            from backend_v2.layer16_explainability.prediction_trace import PredictionTrace

            trace = PredictionTrace()
            container.register("prediction_trace", trace)
        except Exception:
            raise RuntimeError("PredictionTrace not registered in DependencyContainer and could not be instantiated")
    return trace


def get_confidence_explainer() -> Any:
    """Get ConfidenceExplainer from container."""
    container = get_container()
    expl = container.resolve("confidence_explainer")
    if expl is None:
        try:
            from backend_v2.layer16_explainability.confidence_explainer import ConfidenceExplainer

            expl = ConfidenceExplainer()
            container.register("confidence_explainer", expl)
        except Exception:
            raise RuntimeError("ConfidenceExplainer not registered in DependencyContainer and could not be instantiated")
    return expl


def get_feature_attribution() -> Any:
    """Get FeatureAttribution from container."""
    container = get_container()
    fa = container.resolve("feature_attribution")
    if fa is None:
        try:
            from backend_v2.layer16_explainability.feature_attribution import FeatureAttribution

            fa = FeatureAttribution()
            container.register("feature_attribution", fa)
        except Exception:
            raise RuntimeError("FeatureAttribution not registered in DependencyContainer and could not be instantiated")
    return fa


def get_decision_summary() -> Any:
    """Get DecisionSummary from container."""
    container = get_container()
    ds = container.resolve("decision_summary")
    if ds is None:
        try:
            from backend_v2.layer16_explainability.decision_summary import DecisionSummary

            ds = DecisionSummary()
            container.register("decision_summary", ds)
        except Exception:
            raise RuntimeError("DecisionSummary not registered in DependencyContainer and could not be instantiated")
    return ds


def get_outcome_manager() -> Any:
    """Get OutcomeManager from container."""
    container = get_container()
    manager = container.resolve("outcome_manager")
    if manager is None:
        raise RuntimeError("OutcomeManager not registered in DependencyContainer")
    return manager


def get_outcome_runtime() -> Any:
    """Get OutcomeRuntime from container."""
    container = get_container()
    runtime = container.resolve("outcome_runtime")
    if runtime is None:
        raise RuntimeError("OutcomeRuntime not registered in DependencyContainer")
    return runtime


def get_analytics_manager() -> Any:
    """Get singleton AnalyticsManager from container.

    MUST NOT create a new instance per request.
    """
    container = get_container()
    manager = container.resolve("analytics_manager")
    if manager is None:
        raise RuntimeError("AnalyticsManager not registered in DependencyContainer")
    return manager



def get_accuracy_engine() -> Any:
    """Get AccuracyEngine from container."""
    container = get_container()
    engine = container.resolve("accuracy_engine")
    if engine is None:
        raise RuntimeError("AccuracyEngine not registered in DependencyContainer")
    return engine


def get_calibration_engine() -> Any:
    """Get CalibrationEngine from container."""
    container = get_container()
    engine = container.resolve("calibration_engine")
    if engine is None:
        raise RuntimeError("CalibrationEngine not registered in DependencyContainer")
    return engine


def get_pattern_manager() -> Any:
    """Get PatternManager from container."""
    container = get_container()
    manager = container.resolve("pattern_manager")
    if manager is None:
        raise RuntimeError("PatternManager not registered in DependencyContainer")
    return manager


def get_pattern_discovery() -> Any:
    """Get PatternDiscovery from container."""
    container = get_container()
    discovery = container.resolve("pattern_discovery")
    if discovery is None:
        raise RuntimeError("PatternDiscovery not registered in DependencyContainer")
    return discovery


def get_feature_importance() -> Any:
    """Get FeatureImportance from container."""
    container = get_container()
    importance = container.resolve("feature_importance")
    if importance is None:
        raise RuntimeError("FeatureImportance not registered in DependencyContainer")
    return importance


def get_market_behavior() -> Any:
    """Get MarketBehavior from container."""
    container = get_container()
    behavior = container.resolve("market_behavior")
    if behavior is None:
        raise RuntimeError("MarketBehavior not registered in DependencyContainer")
    return behavior


def get_library_manager() -> Any:
    """Get LibraryManager from container."""
    container = get_container()
    manager = container.resolve("library_manager")
    if manager is None:
        raise RuntimeError("LibraryManager not registered in DependencyContainer")
    return manager


def get_pattern_library() -> Any:
    """Get PatternLibrary from container."""
    container = get_container()
    library = container.resolve("pattern_library")
    if library is None:
        raise RuntimeError("PatternLibrary not registered in DependencyContainer")
    return library


def get_pattern_versioning() -> Any:
    """Get PatternVersioning from container."""
    container = get_container()
    versioning = container.resolve("pattern_versioning")
    if versioning is None:
        raise RuntimeError("PatternVersioning not registered in DependencyContainer")
    return versioning


def get_learning_manager() -> Any:
    """Get LearningManager from container."""
    container = get_container()
    manager = container.resolve("learning_manager")
    if manager is None:
        raise RuntimeError("LearningManager not registered in DependencyContainer")
    return manager


def get_weight_optimizer() -> Any:
    """Get WeightOptimizer from container."""
    container = get_container()
    optimizer = container.resolve("weight_optimizer")
    if optimizer is None:
        raise RuntimeError("WeightOptimizer not registered in DependencyContainer")
    return optimizer


def get_threshold_optimizer() -> Any:
    """Get ThresholdOptimizer from container."""
    container = get_container()
    optimizer = container.resolve("threshold_optimizer")
    if optimizer is None:
        raise RuntimeError("ThresholdOptimizer not registered in DependencyContainer")
    return optimizer


def get_model_version_manager() -> Any:
    """Get ModelVersionManager from container."""
    container = get_container()
    manager = container.resolve("model_version_manager")
    if manager is None:
        raise RuntimeError("ModelVersionManager not registered in DependencyContainer")
    return manager


def get_learning_repository() -> Any:
    """Get LearningRepository from container."""
    container = get_container()
    repository = container.resolve("learning_repository")
    if repository is None:
        raise RuntimeError("LearningRepository not registered in DependencyContainer")
    return repository


def get_adaptive_learning() -> Any:
    """Get AdaptiveLearning from container."""
    container = get_container()
    adaptive_learning = container.resolve("adaptive_learning")
    if adaptive_learning is None:
        raise RuntimeError("AdaptiveLearning not registered in DependencyContainer")
    return adaptive_learning


def get_learning_runtime() -> Any:
    """Get LearningRuntime from container."""
    container = get_container()
    runtime = container.resolve("learning_runtime")
    if runtime is None:
        raise RuntimeError("LearningRuntime not registered in DependencyContainer")
    return runtime


def get_governance_manager() -> Any:
    """Get GovernanceManager from container."""
    container = get_container()
    manager = container.resolve("governance_manager")
    if manager is None:
        raise RuntimeError("GovernanceManager not registered in DependencyContainer")
    return manager

def get_approval_engine() -> Any:
    """Get ApprovalEngine from container."""
    container = get_container()
    engine = container.resolve("approval_engine")
    if engine is None:
        raise RuntimeError("ApprovalEngine not registered in DependencyContainer")
    return engine


def get_rollback_manager() -> Any:
    """Get RollbackManager from container."""
    container = get_container()
    manager = container.resolve("rollback_manager")
    if manager is None:
        raise RuntimeError("RollbackManager not registered in DependencyContainer")
    return manager


def get_model_registry() -> Any:
    """Get ModelRegistry from container."""
    container = get_container()
    registry = container.resolve("model_registry")
    if registry is None:
        raise RuntimeError("ModelRegistry not registered in DependencyContainer")
    return registry


def get_audit_tracker() -> Any:
    """Get AuditTracker from container."""
    container = get_container()
    tracker = container.resolve("audit_tracker")
    if tracker is None:
        raise RuntimeError("AuditTracker not registered in DependencyContainer")
    return tracker


def get_governance_runtime() -> Any:
    """Get GovernanceRuntime from container."""
    container = get_container()
    runtime = container.resolve("governance_runtime")
    if runtime is None:
        raise RuntimeError("GovernanceRuntime not registered in DependencyContainer")
    return runtime


def get_governance_repository() -> Any:
    """Get GovernanceRepository from container."""
    container = get_container()
    repository = container.resolve("governance_repository")
    if repository is None:
        raise RuntimeError("GovernanceRepository not registered in DependencyContainer")
    return repository


def get_monitoring_manager() -> Any:
    """Get MonitoringManager from container."""
    container = get_container()
    manager = container.resolve("monitoring_manager")
    if manager is None:
        raise RuntimeError("MonitoringManager not registered in DependencyContainer")
    return manager


def get_monitoring_runtime() -> Any:
    """Get MonitoringRuntime from container."""
    container = get_container()
    runtime = container.resolve("monitoring_runtime")
    if runtime is None:
        raise RuntimeError("MonitoringRuntime not registered in DependencyContainer")
    return runtime


def get_monitoring_repository() -> Any:
    """Get MonitoringRepository from container."""
    container = get_container()
    repo = container.resolve("monitoring_repository")
    if repo is None:
        try:
            from backend_v2.storage.monitoring_repository import MonitoringRepository

            repo = MonitoringRepository()
            container.register("monitoring_repository", repo)
        except Exception:
            raise RuntimeError("MonitoringRepository not registered in DependencyContainer and could not be instantiated")
    return repo


def get_monitoring_engine() -> Any:
    """Get MonitoringEngine from container."""
    container = get_container()
    engine = container.resolve("monitoring_engine")
    if engine is None:
        try:
            from backend_v2.layer23_monitoring.monitoring_engine import MonitoringEngine

            engine = MonitoringEngine()
            container.register("monitoring_engine", engine)
        except Exception:
            raise RuntimeError("MonitoringEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_strategy_engine() -> Any:
    """Get StrategyEngine from container."""
    container = get_container()
    engine = container.resolve("strategy_engine")
    if engine is None:
        try:
            from backend_v2.layer17_strategy.strategy_engine import StrategyEngine
            from backend_v2.layer17_strategy.strategy_selector import StrategySelector
            from backend_v2.layer17_strategy.strategy_weights import StrategyWeights
            from backend_v2.layer17_strategy.strategy_validator import StrategyValidator
            from backend_v2.layer17_strategy.market_context import MarketContext
            from backend_v2.storage.strategy_repository import StrategyRepository

            engine = StrategyEngine(
                selector=StrategySelector(),
                weights=StrategyWeights(),
                validator=StrategyValidator(),
                repository=StrategyRepository(),
                market_context=MarketContext(),
            )
            container.register("strategy_engine", engine)
        except Exception:
            raise RuntimeError("StrategyEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_strategy_selector() -> Any:
    """Get StrategySelector from container."""
    container = get_container()
    selector = container.resolve("strategy_selector")
    if selector is None:
        try:
            from backend_v2.layer17_strategy.strategy_selector import StrategySelector

            selector = StrategySelector()
            container.register("strategy_selector", selector)
        except Exception:
            raise RuntimeError("StrategySelector not registered in DependencyContainer and could not be instantiated")
    return selector


def get_strategy_manager() -> Any:
    """Get StrategyManager from container."""
    container = get_container()
    manager = container.resolve("strategy_manager")
    if manager is None:
        raise RuntimeError("StrategyManager not registered in DependencyContainer")
    return manager


def get_market_context() -> Any:
    """Get MarketContext from container."""
    container = get_container()
    context = container.resolve("market_context")
    if context is None:
        try:
            from backend_v2.layer17_strategy.market_context import MarketContext

            context = MarketContext()
            container.register("market_context", context)
        except Exception:
            raise RuntimeError("MarketContext not registered in DependencyContainer and could not be instantiated")
    return context


def get_strategy_weights() -> Any:
    """Get StrategyWeights from container."""
    container = get_container()
    weights = container.resolve("strategy_weights")
    if weights is None:
        try:
            from backend_v2.layer17_strategy.strategy_weights import StrategyWeights

            weights = StrategyWeights()
            container.register("strategy_weights", weights)
        except Exception:
            raise RuntimeError("StrategyWeights not registered in DependencyContainer and could not be instantiated")
    return weights


def get_strategy_runtime() -> Any:
    """Get StrategyRuntime from container."""
    container = get_container()
    runtime = container.resolve("strategy_runtime")
    if runtime is None:
        raise RuntimeError("StrategyRuntime not registered in DependencyContainer")
    return runtime


def get_portfolio_engine() -> Any:
    """Get PortfolioEngine from container."""
    container = get_container()
    engine = container.resolve("portfolio_engine")
    if engine is None:
        try:
            from backend_v2.layer18_portfolio.portfolio_engine import PortfolioEngine
            from backend_v2.layer18_portfolio.correlation_engine import CorrelationEngine
            from backend_v2.layer18_portfolio.exposure_engine import ExposureEngine
            from backend_v2.layer18_portfolio.sector_risk_engine import SectorRiskEngine
            from backend_v2.layer18_portfolio.index_risk_engine import IndexRiskEngine
            from backend_v2.layer18_portfolio.hedge_recommender import HedgeRecommender
            from backend_v2.layer18_portfolio.portfolio_probability import PortfolioProbability
            from backend_v2.layer18_portfolio.portfolio_validator import PortfolioValidator
            from backend_v2.storage.portfolio_repository import PortfolioRepository

            engine = PortfolioEngine(
                correlation_engine=CorrelationEngine(),
                exposure_engine=ExposureEngine(),
                sector_risk_engine=SectorRiskEngine(),
                index_risk_engine=IndexRiskEngine(),
                hedge_recommender=HedgeRecommender(),
                portfolio_probability=PortfolioProbability(),
                validator=PortfolioValidator(),
                repository=PortfolioRepository(),
            )
            container.register("portfolio_engine", engine)
        except Exception:
            raise RuntimeError("PortfolioEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_portfolio_manager() -> Any:
    """Get PortfolioManager from container."""
    container = get_container()
    manager = container.resolve("portfolio_manager")
    if manager is None:
        try:
            from backend_v2.layer18_portfolio.portfolio_manager import PortfolioManager
            manager = PortfolioManager()
            container.register("portfolio_manager", manager)
        except Exception:
            raise RuntimeError("PortfolioManager not registered in DependencyContainer and could not be instantiated")
    return manager


def get_correlation_engine() -> Any:
    """Get CorrelationEngine from container."""
    container = get_container()
    engine = container.resolve("correlation_engine")
    if engine is None:
        try:
            from backend_v2.layer18_portfolio.correlation_engine import CorrelationEngine
            engine = CorrelationEngine()
            container.register("correlation_engine", engine)
        except Exception:
            raise RuntimeError("CorrelationEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_exposure_engine() -> Any:
    """Get ExposureEngine from container."""
    container = get_container()
    engine = container.resolve("exposure_engine")
    if engine is None:
        try:
            from backend_v2.layer18_portfolio.exposure_engine import ExposureEngine
            engine = ExposureEngine()
            container.register("exposure_engine", engine)
        except Exception:
            raise RuntimeError("ExposureEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_sector_risk_engine() -> Any:
    """Get SectorRiskEngine from container."""
    container = get_container()
    engine = container.resolve("sector_risk_engine")
    if engine is None:
        try:
            from backend_v2.layer18_portfolio.sector_risk_engine import SectorRiskEngine
            engine = SectorRiskEngine()
            container.register("sector_risk_engine", engine)
        except Exception:
            raise RuntimeError("SectorRiskEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_index_risk_engine() -> Any:
    """Get IndexRiskEngine from container."""
    container = get_container()
    engine = container.resolve("index_risk_engine")
    if engine is None:
        try:
            from backend_v2.layer18_portfolio.index_risk_engine import IndexRiskEngine
            engine = IndexRiskEngine()
            container.register("index_risk_engine", engine)
        except Exception:
            raise RuntimeError("IndexRiskEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_hedge_recommender() -> Any:
    """Get HedgeRecommender from container."""
    container = get_container()
    recommender = container.resolve("hedge_recommender")
    if recommender is None:
        try:
            from backend_v2.layer18_portfolio.hedge_recommender import HedgeRecommender
            recommender = HedgeRecommender()
            container.register("hedge_recommender", recommender)
        except Exception:
            raise RuntimeError("HedgeRecommender not registered in DependencyContainer and could not be instantiated")
    return recommender


def get_portfolio_probability() -> Any:
    """Get PortfolioProbability from container."""
    container = get_container()
    probability = container.resolve("portfolio_probability")
    if probability is None:
        try:
            from backend_v2.layer18_portfolio.portfolio_probability import PortfolioProbability
            probability = PortfolioProbability()
            container.register("portfolio_probability", probability)
        except Exception:
            raise RuntimeError("PortfolioProbability not registered in DependencyContainer and could not be instantiated")
    return probability


def get_production_repository() -> Any:
    """Get ProductionRepository from container."""
    container = get_container()
    repo = container.resolve("production_repository")
    if repo is None:
        try:
            from backend_v2.layer22_promotion.production_repository import ProductionRepository

            repo = ProductionRepository()
            container.register("production_repository", repo)
        except Exception:
            raise RuntimeError("ProductionRepository not registered in DependencyContainer and could not be instantiated")
    return repo


def get_promotion_validator() -> Any:
    container = get_container()
    v = container.resolve("promotion_validator")
    if v is None:
        try:
            from backend_v2.layer22_promotion.promotion_validator import PromotionValidator

            repo = get_production_repository()
            v = PromotionValidator(repo)
            container.register("promotion_validator", v)
        except Exception:
            raise RuntimeError("PromotionValidator not registered in DependencyContainer and could not be instantiated")
    return v


def get_promotion_engine() -> Any:
    container = get_container()
    eng = container.resolve("promotion_engine")
    if eng is None:
        try:
            from backend_v2.layer22_promotion.promotion_engine import PromotionEngine

            v = get_promotion_validator()
            from backend_v2.layer22_promotion.canary_evaluator import CanaryEvaluator

            canary = CanaryEvaluator(get_production_repository())
            eng = PromotionEngine(v, canary)
            container.register("promotion_engine", eng)
        except Exception:
            raise RuntimeError("PromotionEngine not registered in DependencyContainer and could not be instantiated")
    return eng


def get_promotion_manager() -> Any:
    container = get_container()
    mgr = container.resolve("promotion_manager")
    if mgr is None:
        try:
            from backend_v2.layer22_promotion.promotion_manager import PromotionManager

            repo = get_production_repository()
            bus = container.resolve("event_bus")
            eng = get_promotion_engine()
            v = get_promotion_validator()
            from backend_v2.layer22_promotion.canary_evaluator import CanaryEvaluator

            canary = CanaryEvaluator(repo)
            mgr = PromotionManager(repo, bus, eng, v, canary)
            container.register("promotion_manager", mgr)
        except Exception:
            raise RuntimeError("PromotionManager not registered in DependencyContainer and could not be instantiated")
    return mgr


def get_promotion_runtime() -> Any:
    container = get_container()
    rt = container.resolve("promotion_runtime")
    if rt is None:
        try:
            from backend_v2.layer22_promotion.promotion_runtime import PromotionRuntime

            mgr = get_promotion_manager()
            bus = container.resolve("event_bus")
            rt = PromotionRuntime(bus, mgr)
            container.register("promotion_runtime", rt)
        except Exception:
            raise RuntimeError("PromotionRuntime not registered in DependencyContainer and could not be instantiated")
    return rt


def get_portfolio_runtime() -> Any:
    """Get PortfolioRuntime from container."""
    container = get_container()
    runtime = container.resolve("portfolio_runtime")
    if runtime is None:
        try:
            from backend_v2.layer18_portfolio.portfolio_runtime import PortfolioRuntime
            runtime = PortfolioRuntime()
            container.register("portfolio_runtime", runtime)
        except Exception:
            raise RuntimeError("PortfolioRuntime not registered in DependencyContainer and could not be instantiated")
    return runtime


def get_capital_repository() -> Any:
    """Get CapitalRepository from container."""
    container = get_container()
    repository = container.resolve("capital_repository")
    if repository is None:
        try:
            from backend_v2.storage.capital_repository import CapitalRepository

            repository = CapitalRepository()
            container.register("capital_repository", repository)
        except Exception:
            raise RuntimeError("CapitalRepository not registered in DependencyContainer and could not be instantiated")
    return repository


def get_capital_allocator() -> Any:
    """Get CapitalAllocator from container."""
    container = get_container()
    allocator = container.resolve("capital_allocator")
    if allocator is None:
        try:
            from backend_v2.layer19_capital.capital_allocator import CapitalAllocator
            allocator = CapitalAllocator()
            container.register("capital_allocator", allocator)
        except Exception:
            raise RuntimeError("CapitalAllocator not registered in DependencyContainer and could not be instantiated")
    return allocator


def get_kelly_optimizer() -> Any:
    """Get KellyOptimizer from container."""
    container = get_container()
    optimizer = container.resolve("kelly_optimizer")
    if optimizer is None:
        try:
            from backend_v2.layer19_capital.kelly_optimizer import KellyOptimizer
            optimizer = KellyOptimizer()
            container.register("kelly_optimizer", optimizer)
        except Exception:
            raise RuntimeError("KellyOptimizer not registered in DependencyContainer and could not be instantiated")
    return optimizer


def get_scanner_budget() -> Any:
    """Get ScannerBudget from container."""
    container = get_container()
    budgeter = container.resolve("scanner_budget")
    if budgeter is None:
        try:
            from backend_v2.layer19_capital.scanner_budget import ScannerBudget
            budgeter = ScannerBudget()
            container.register("scanner_budget", budgeter)
        except Exception:
            raise RuntimeError("ScannerBudget not registered in DependencyContainer and could not be instantiated")
    return budgeter


def get_ev_repository() -> Any:
    """Get the canonical EVRepository from the container.

    B5: Layer 19 owns the single live EVRepository. This provider reuses it;
    it only constructs a fresh one when nothing is registered yet (tests /
    isolated fallback), so no duplicate live instance is ever created.
    """
    container = get_container()
    repository = container.resolve("ev_repository")
    if repository is None:
        try:
            from backend_v2.layer19_capital.ev_repository import EVRepository

            repository = EVRepository()
            container.register("ev_repository", repository)
        except Exception:
            raise RuntimeError("EVRepository not registered in DependencyContainer and could not be instantiated")
    return repository


def get_ev_engine() -> Any:
    """Get the canonical EVEngine from the container.

    B5: Layer 19 owns the single live EVEngine (EV + DecisionTrace owner).
    This provider reuses it; it only constructs a fresh one when nothing is
    registered yet (tests / isolated fallback), so no duplicate live instance
    is ever created.
    """
    container = get_container()
    engine = container.resolve("ev_engine")
    if engine is None:
        try:
            from backend_v2.layer19_capital.ev_engine import EVEngine

            repository = get_ev_repository()
            engine = EVEngine(repository=repository)
            container.register("ev_engine", engine)
        except Exception:
            raise RuntimeError("EVEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_opportunity_allocator() -> Any:
    """Get OpportunityAllocator from container."""
    container = get_container()
    allocator = container.resolve("opportunity_allocator")
    if allocator is None:
        try:
            from backend_v2.layer19_capital.opportunity_allocator import OpportunityAllocator

            # B5: reuse the canonical EVEngine (no duplicate live instance).
            allocator = OpportunityAllocator(ev_engine=get_ev_engine())
            container.register("opportunity_allocator", allocator)
        except Exception:
            raise RuntimeError("OpportunityAllocator not registered in DependencyContainer and could not be instantiated")
    return allocator


def get_capital_engine() -> Any:
    """Get CapitalEngine from container."""
    container = get_container()
    engine = container.resolve("capital_engine")
    if engine is None:
        try:
            from backend_v2.layer19_capital.capital_engine import CapitalEngine
            from backend_v2.layer19_capital.capital_allocator import CapitalAllocator
            from backend_v2.layer19_capital.kelly_optimizer import KellyOptimizer
            from backend_v2.layer19_capital.scanner_budget import ScannerBudget
            from backend_v2.layer19_capital.opportunity_allocator import OpportunityAllocator
            from backend_v2.layer19_capital.capital_summary import CapitalSummary
            from backend_v2.layer19_capital.capital_validator import CapitalValidator

            engine = CapitalEngine(
                allocator=CapitalAllocator(),
                optimizer=KellyOptimizer(),
                budgeter=ScannerBudget(),
                opportunity_allocator=OpportunityAllocator(ev_engine=get_ev_engine()),
                summary=CapitalSummary(),
                validator=CapitalValidator(),
                ev_engine=get_ev_engine(),
            )
            container.register("capital_engine", engine)
        except Exception:
            raise RuntimeError("CapitalEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_capital_manager() -> Any:
    """Get CapitalManager from container."""
    container = get_container()
    manager = container.resolve("capital_manager")
    if manager is None:
        try:
            from backend_v2.layer19_capital.capital_manager import CapitalManager
            manager = CapitalManager()
            container.register("capital_manager", manager)
        except Exception:
            raise RuntimeError("CapitalManager not registered in DependencyContainer and could not be instantiated")
    return manager


def get_capital_runtime() -> Any:
    """Get CapitalRuntime from container."""
    container = get_container()
    runtime = container.resolve("capital_runtime")
    if runtime is None:
        try:
            from backend_v2.layer19_capital.capital_runtime import CapitalRuntime
            runtime = CapitalRuntime()
            container.register("capital_runtime", runtime)
        except Exception:
            raise RuntimeError("CapitalRuntime not registered in DependencyContainer and could not be instantiated")
    return runtime


def get_market_memory_repository() -> Any:
    """Get MarketMemoryRepository from container."""
    container = get_container()
    repository = container.resolve("market_memory_repository")
    if repository is None:
        try:
            from backend_v2.storage.market_memory_repository import MarketMemoryRepository

            repository = MarketMemoryRepository()
            container.register("market_memory_repository", repository)
        except Exception:
            raise RuntimeError("MarketMemoryRepository not registered in DependencyContainer and could not be instantiated")
    return repository


def get_market_memory_engine() -> Any:
    """Get MarketMemoryEngine from container."""
    container = get_container()
    engine = container.resolve("market_memory_engine")
    if engine is None:
        try:
            from backend_v2.layer20_market_memory.market_memory_engine import MarketMemoryEngine
            engine = MarketMemoryEngine()
            container.register("market_memory_engine", engine)
        except Exception:
            raise RuntimeError("MarketMemoryEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_market_memory_manager() -> Any:
    """Get MarketMemoryManager from container."""
    container = get_container()
    manager = container.resolve("market_memory_manager")
    if manager is None:
        try:
            from backend_v2.layer20_market_memory.market_memory_manager import MarketMemoryManager
            manager = MarketMemoryManager()
            container.register("market_memory_manager", manager)
        except Exception:
            raise RuntimeError("MarketMemoryManager not registered in DependencyContainer and could not be instantiated")
    return manager


def get_market_memory_runtime() -> Any:
    """Get MarketMemoryRuntime from container."""
    container = get_container()
    runtime = container.resolve("market_memory_runtime")
    if runtime is None:
        try:
            from backend_v2.layer20_market_memory.market_memory_runtime import MarketMemoryRuntime
            runtime = MarketMemoryRuntime()
            container.register("market_memory_runtime", runtime)
        except Exception:
            raise RuntimeError("MarketMemoryRuntime not registered in DependencyContainer and could not be instantiated")
    return runtime


def get_research_repository() -> Any:
    """Get ResearchRepository from container."""
    container = get_container()
    repository = container.resolve("research_repository")
    if repository is None:
        try:
            from backend_v2.storage.research_repository import ResearchRepository

            repository = ResearchRepository()
            container.register("research_repository", repository)
        except Exception:
            raise RuntimeError("ResearchRepository not registered in DependencyContainer and could not be instantiated")
    return repository


def get_research_engine() -> Any:
    """Get ResearchEngine from container."""
    container = get_container()
    engine = container.resolve("research_engine")
    if engine is None:
        try:
            from backend_v2.layer21_research.research_engine import ResearchEngine
            engine = ResearchEngine()
            container.register("research_engine", engine)
        except Exception:
            raise RuntimeError("ResearchEngine not registered in DependencyContainer and could not be instantiated")
    return engine


def get_research_manager() -> Any:
    """Get ResearchManager from container."""
    container = get_container()
    manager = container.resolve("research_manager")
    if manager is None:
        try:
            from backend_v2.layer21_research.research_manager import ResearchManager
            manager = ResearchManager()
            container.register("research_manager", manager)
        except Exception:
            raise RuntimeError("ResearchManager not registered in DependencyContainer and could not be instantiated")
    return manager


def get_research_runtime() -> Any:
    """Get ResearchRuntime from container."""
    container = get_container()
    runtime = container.resolve("research_runtime")
    if runtime is None:
        try:
            from backend_v2.layer21_research.research_runtime import ResearchRuntime
            runtime = ResearchRuntime()
            container.register("research_runtime", runtime)
        except Exception:
            raise RuntimeError("ResearchRuntime not registered in DependencyContainer and could not be instantiated")
    return runtime


def get_opportunities_service() -> Any:
    """Get the OpportunitiesService singleton read-model.

    The service is registered at application startup (in application.py) so
    the EventBus subscriptions begin before the first request. This provider
    never creates a new instance per request.
    """
    container = get_container()
    service = container.resolve("opportunities_service")
    if service is None:
        from backend_v2.services.opportunities_service import opportunities_service

        service = opportunities_service
        container.register("opportunities_service", service)
    return service


def get_portfolio_service() -> Any:
    """Get the PortfolioService singleton read-model.

    The service is registered at application startup (in application.py) so
    the EventBus subscriptions begin before the first request. This provider
    never creates a new instance per request and is the ONLY way routers
    access the portfolio read-model (no module-level imports from routers).
    """
    container = get_container()
    service = container.resolve("portfolio_service")
    if service is None:
        from backend_v2.services.portfolio_service import portfolio_service

        service = portfolio_service
        container.register("portfolio_service", service)
    return service


__all__ = [
"set_dependency_container",
"get_container",
"get_event_bus",
    "get_enterprise_event_bus",
    "get_engine_registry",
    "get_execution_coordinator",
    "get_market_cache",
    "get_market_feed",
    "get_client_websocket",
    "get_option_chain_service",
    "get_subscription_manager",
    "get_live_quotes",
    "get_runtime_manager",
    "get_scheduler",
    "get_service_monitor",
    "get_runtime_state",
    "get_option_chain_manager",
    "get_analytics_service",
    "get_feature_manager",
    "get_feature_service",
    "get_scanner_manager",
    "get_probability_manager",
    "get_probability_engine",
    "get_confidence_engine",
    "get_signal_manager",
    "get_signal_engine",
    "get_risk_engine",
    "get_risk_manager",
    "get_execution_manager",
    "get_execution_engine",
    "get_broker_auth_service",          # added
    "get_broker_account_service",       # added
    "get_broker_session_repository",    # added
    "get_outcome_manager",
    "get_outcome_runtime",
    "get_analytics_manager",
    "get_accuracy_engine",
    "get_calibration_engine",
    "get_pattern_manager",
    "get_pattern_discovery",
    "get_feature_importance",
    "get_market_behavior",
    "get_library_manager",
    "get_pattern_library",
    "get_pattern_versioning",
    "get_learning_manager",
    "get_weight_optimizer",
    "get_threshold_optimizer",
    "get_model_version_manager",
    "get_learning_repository",
    "get_adaptive_learning",
    "get_learning_runtime",
    "get_governance_manager",
    "get_approval_engine",
    "get_rollback_manager",
    "get_model_registry",
    "get_audit_tracker",
    "get_governance_runtime",
    "get_governance_repository",
    "get_monitoring_manager",
    "get_monitoring_runtime",
    "get_strategy_engine",
    "get_strategy_selector",
    "get_strategy_manager",
    "get_market_context",
    "get_strategy_weights",
    "get_strategy_runtime",
    "get_portfolio_engine",
    "get_portfolio_manager",
    "get_correlation_engine",
    "get_exposure_engine",
    "get_sector_risk_engine",
    "get_index_risk_engine",
    "get_hedge_recommender",
    "get_portfolio_probability",
    "get_portfolio_runtime",
    "get_capital_repository",
    "get_capital_allocator",
    "get_kelly_optimizer",
    "get_scanner_budget",
    "get_ev_repository",
    "get_ev_engine",
    "get_opportunity_allocator",
    "get_capital_engine",
    "get_capital_manager",
    "get_capital_runtime",
    "get_market_memory_repository",
    "get_market_memory_engine",
    "get_market_memory_manager",
    "get_market_memory_runtime",
    "get_research_repository",
    "get_research_engine",
    "get_research_manager",
    "get_research_runtime",
    "get_opportunities_service",
    "get_portfolio_service",
]