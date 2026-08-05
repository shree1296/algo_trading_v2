"""FastAPI application factory for backend_v2 bootstrap only."""

import asyncio
import logging
import os
from contextlib import asynccontextmanager

from backend_v2.api.portfolio_router import router as portfolio_router
from backend_v2.api.bot_log_router import router as bot_log_router
from backend_v2.api.bot_log_service import bot_log_service
from backend_v2.core.current_decision_service import current_decision_service
from backend_v2.core.engine_trace import engine_trace_recorder
from backend_v2.services.dashboard_header_service import dashboard_header_service
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from backend_v2.api.compat_router import router as compat_router
from backend_v2.api.broker_router import router as broker_router
from backend_v2.api.debug_metrics_router import router as debug_metrics_router
from backend_v2.api.debug_router import router as debug_router
from backend_v2.api.monitoring_router import router as monitoring_router
from backend_v2.api.option_chain_router import router as option_chain_router
from backend_v2.api.option_analytics_router import router as option_analytics_router
from backend_v2.api.learning_router import router as learning_router
from backend_v2.api.backtest_router import router as backtest_router
from backend_v2.api.scanner_router import router as scanner_router
from backend_v2.api.shadow_dashboard_router import router as shadow_dashboard_router
from backend_v2.api.signal_router import router as signal_router
from backend_v2.api.websocket_compat import router as websocket_compat_router
from backend_v2.api.current_decision_router import router as current_decision_router
from backend_v2.api.dashboard_router import router as dashboard_router
from backend_v2.api.routes.runtime_debug import router as runtime_debug_router
from backend_v2.api.routes.debug_inject import router as debug_inject_router
from backend_v2.api.broker_status_router import router as broker_status_router
from backend_v2.api.ai_reasoning_router import router as ai_reasoning_router
from backend_v2.api.opportunities_router import router as opportunities_router
from backend_v2.api.market_intelligence_router import router as market_intelligence_router
from backend_v2.services.opportunities_service import opportunities_service
from backend_v2.services.portfolio_service import portfolio_service
from backend_v2.services.market_intelligence_service import market_intelligence_service
from backend_v2.services.learning_service import learning_service
from backend_v2.market_intelligence.breadth_runtime import breadth_runtime
from backend_v2.market_intelligence.regime_runtime import regime_runtime
from backend_v2.market_intelligence.composite_runtime import composite_runtime
from backend_v2.market_intelligence.sector_rotation_runtime import sector_rotation_runtime
from backend_v2.market_intelligence.relative_strength_runtime import relative_strength_runtime
from backend_v2.market_intelligence.money_flow_runtime import money_flow_runtime
from backend_v2.market_intelligence.industry_ranking_runtime import industry_ranking_runtime
from backend_v2.market_intelligence.heatmap_runtime import heatmap_runtime
from backend_v2.market_intelligence.market_leaders_runtime import market_leaders_runtime
from backend_v2.market_intelligence.market_commentary_runtime import market_commentary_runtime

from backend_v2.core.application_lifecycle import app_lifecycle
from backend_v2.core.logger import get_logger

from .lifecycle import LifecycleManager
from .dependencies import set_dependency_container, get_event_bus, get_market_cache

logger = get_logger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    )


def _start_runtime_services(lifecycle_manager) -> None:
    """Start runtime services for the application without triggering scheduler lifecycle jobs."""
    service_registry = getattr(lifecycle_manager, "service_registry", None)
    if service_registry is None:
        logger.error("Cannot start runtime services: service registry is missing")
        return

    # Helper to reduce duplication
    def _get_service(name: str):
        return service_registry.get(name)

    app_lifecycle.prepare_for_startup()

    def _invoke_service(name: str, method_name: str, *, required: bool = False) -> bool:
        service = _get_service(name)
        if service is None:
            message = f"Startup service not registered: {name}"
            if required:
                logger.error(message)
            else:
                logger.info(message)
            return False
        method = getattr(service, method_name, None)
        if not callable(method):
            logger.info("Startup service %s has no %s()", name, method_name)
            return False
        try:
            app_lifecycle.register(service)
            method()
            logger.info("Startup %s.%s() completed", name, method_name)
            return True
        except Exception:
            if required:
                logger.exception("Required startup service %s.%s() failed", name, method_name)
            else:
                logger.exception("Optional startup service %s.%s() failed", name, method_name)
            return False

    service_monitor = _get_service("service_monitor")
    runtime_manager = _get_service("runtime_manager")

    if runtime_manager is not None:
        app_lifecycle.register(runtime_manager)
        if hasattr(runtime_manager, "initialize"):
            runtime_manager.initialize()
            logger.info("Startup runtime_manager.initialize() completed")

    # Broker connectivity is optional. Startup must continue with AUTH_REQUIRED/
    # DISCONNECTED state so debug and dashboard endpoints remain available.
    market_feed_start_invoked = _invoke_service("market_feed", "startup", required=False)
    market_feed = _get_service("market_feed")
    market_feed_running = bool(getattr(market_feed, "is_running", False)) if market_feed is not None else False
    if service_monitor is not None:
        service_monitor.update_status("Broker", "CONNECTED" if market_feed_running else "AUTH_REQUIRED")
        service_monitor.services.setdefault("Broker", {}).update(
            {"connected": market_feed_running, "startup_invoked": market_feed_start_invoked}
        )

    _invoke_service("subscription_manager", "startup", required=False)

    scheduler = _get_service("scheduler")
    if scheduler is not None:
        app_lifecycle.register(scheduler)
        # Schedule periodic cleanup of stale quotes (every 60 seconds)
        try:
            from backend_v2.layer1_market.market_state import cleanup_stale_quotes
            scheduler.register_task("cleanup_stale_quotes", cleanup_stale_quotes, interval=60)
            logger.info("cleanup_stale_quotes scheduled every 60s")
        except Exception:
            logger.exception("Failed to register cleanup_stale_quotes")

    heartbeat = _get_service("heartbeat")
    if heartbeat is not None:
        app_lifecycle.register(heartbeat)

    if runtime_manager is not None and hasattr(runtime_manager, "start"):
        runtime_manager.start()
        logger.info("Startup runtime_manager.start() completed")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle hook for startup and shutdown orchestration."""
    from .registry import ServiceRegistry
    from .dependency_container import DependencyContainer

    lifecycle_manager = LifecycleManager(
        service_registry=ServiceRegistry(),
        dependency_container=DependencyContainer()
    )
    app.state.lifecycle_manager = lifecycle_manager
    logger.info("Starting backend_v2 application")
    try:
        lifecycle_manager.bootstrap()

        # Ensure key singleton services (module-level singletons) are discoverable
        # via the authoritative ServiceRegistry so validators and runtime
        # observability can resolve them by expected keys.
        try:
            svc_registry = lifecycle_manager.service_registry
            if svc_registry is not None:
                # Module-level singletons imported above
                svc_registry.register("bot_log_service", bot_log_service)
                svc_registry.register("current_decision_service", current_decision_service)
                svc_registry.register("dashboard_header_service", dashboard_header_service)
                svc_registry.register("opportunities_service", opportunities_service)
                svc_registry.register("portfolio_service", portfolio_service)
                svc_registry.register("learning_service", learning_service)
                svc_registry.register("breadth_runtime", breadth_runtime)
                svc_registry.register("regime_runtime", regime_runtime)
                svc_registry.register("composite_runtime", composite_runtime)
                svc_registry.register("sector_rotation_runtime", sector_rotation_runtime)
                svc_registry.register("relative_strength_runtime", relative_strength_runtime)
                svc_registry.register("money_flow_runtime", money_flow_runtime)
                svc_registry.register("industry_ranking_runtime", industry_ranking_runtime)
                svc_registry.register("heatmap_runtime", heatmap_runtime)
                svc_registry.register("market_leaders_runtime", market_leaders_runtime)
                svc_registry.register("market_commentary_runtime", market_commentary_runtime)
                # Imported on-demand to avoid circular imports when not needed
                try:
                    from backend_v2.services.broker_status_service import broker_status_service
                    svc_registry.register("broker_status_service", broker_status_service)
                except Exception:
                    logger.debug("Optional broker_status_service import/register failed")
                try:
                    from backend_v2.services.shadow_dashboard_service import shadow_dashboard_service
                    svc_registry.register("shadow_dashboard_service", shadow_dashboard_service)
                except Exception:
                    logger.debug("Optional shadow_dashboard_service import/register failed")
        except Exception:
            logger.exception("Failed to register module-level singleton services into ServiceRegistry")

        logger.debug("Registered services after bootstrap:")
        for name in sorted(lifecycle_manager.service_registry.all().keys()):
            logger.debug("  - %s", name)

        logger.info("Initializing Layer 1 services...")
        lifecycle_manager.get_or_initialize_layer1()
        # Runtime-mode gating: backtest/replay are NOT initialized in LIVE_TRADING.
        from backend_v2.core.runtime_mode import is_live_trading
        if not is_live_trading():
            lifecycle_manager.initialize_backtest_runtime()
            lifecycle_manager.initialize_replay_runtime()
        else:
            logger.info('LIVE_TRADING mode: skipping backtest/replay runtime initialization')


        # Restore persisted last-known quotes to ensure UI has data on first connect
        try:
            from backend_v2.layer1_market.market_state import load_last_known_quotes_from_disk
            idx_cnt, opt_cnt = load_last_known_quotes_from_disk()
            logger.info("Loaded last-known quotes from disk: %d indices, %d option quotes", idx_cnt, opt_cnt)
        except Exception:
            logger.exception("Failed to load last-known quotes from disk during startup")

        _start_runtime_services(lifecycle_manager)

        loop = asyncio.get_running_loop()
        lifecycle_manager.set_event_loop(loop)

        if lifecycle_manager.dependency_container:
            set_dependency_container(lifecycle_manager.dependency_container)

        # Initialize Layer 8.5 LiquidityFilter (after Risk, before Execution)
        try:
            liquidity_filter = lifecycle_manager.service_registry.get("liquidity_filter")
            if liquidity_filter is not None and hasattr(liquidity_filter, "initialize"):
                liquidity_filter.initialize()
                logger.info("LiquidityFilter initialized during lifespan")
        except Exception:
            logger.exception("Failed to initialize LiquidityFilter")

        # Initialize CapitalOrchestrator (subscribes to LIQUIDITY_APPROVED_EVENT)
        try:
            capital_orchestrator = lifecycle_manager.service_registry.get("capital_orchestrator")
            if capital_orchestrator is not None and hasattr(capital_orchestrator, "initialize"):
                capital_orchestrator.initialize()
                logger.info("CapitalOrchestrator initialized during lifespan")
        except Exception:
            logger.exception("Failed to initialize CapitalOrchestrator")

        # Ensure Layer-10 event subscriptions are registered before yielding.
        try:
            outcome_runtime = None
            if getattr(lifecycle_manager, "service_registry", None):
                outcome_runtime = lifecycle_manager.service_registry.get("outcome_runtime")
            if outcome_runtime is not None and hasattr(outcome_runtime, "initialize"):
                outcome_runtime.initialize()
        except Exception:
            logger.exception("Failed to initialize OutcomeRuntime")

        # Start BotLogService — bridges EventBus events to WebSocket clients
        bot_log_service.start()
        engine_trace_recorder.start()
        # Start CurrentDecisionService — state-machine-driven decision state
        current_decision_service.start()
        # Start DashboardHeaderService — encapsulates header data assembly
        dashboard_header_service.start()
        # Start OpportunitiesService — projects runtime pipeline events into
        # the Opportunities page read-model.
        opportunities_service.start()
        # Start PortfolioService — projects runtime pipeline events into the
        # Portfolio & Performance read-model (subscribes to EventBus).
        portfolio_service.start()
        # Start BreadthRuntime — breadth computation lifecycle
        breadth_runtime.start()
        # Start RegimeRuntime — regime computation lifecycle
        regime_runtime.start()
        # Start CompositeRuntime — composite strength lifecycle
        composite_runtime.start()
        # Start SectorRotationRuntime — sector rotation lifecycle
        sector_rotation_runtime.start()
        # Start RelativeStrengthRuntime — relative strength lifecycle
        relative_strength_runtime.start()
        # Start MoneyFlowRuntime — money flow lifecycle
        money_flow_runtime.start()
        # Start IndustryRankingRuntime — industry ranking lifecycle
        industry_ranking_runtime.start()
        # Start HeatmapRuntime — heatmap projection lifecycle
        heatmap_runtime.start()
        # Start MarketLeadersRuntime — market leaders lifecycle
        market_leaders_runtime.start()
        # Start MarketCommentaryRuntime — commentary synthesis lifecycle
        market_commentary_runtime.start()
        # Start MarketIntelligenceService — projection-only read-model for
        # the Market Intelligence page (subscribes to engine events).
        market_intelligence_service.start()
        # Start LearningService — projects learning pipeline events into
        # the AI Learning page read-model (subscribes to EventBus).
        # Runtime-mode gating: skipped in LIVE_TRADING (learning is a POST_MARKET/RESEARCH activity).
        from backend_v2.core.runtime_mode import is_live_trading
        if not is_live_trading():
            learning_service.start()

        yield

    finally:
        market_commentary_runtime.stop()
        market_leaders_runtime.stop()
        heatmap_runtime.stop()
        industry_ranking_runtime.stop()
        money_flow_runtime.stop()
        relative_strength_runtime.stop()
        composite_runtime.stop()
        sector_rotation_runtime.stop()
        breadth_runtime.stop()
        regime_runtime.stop()
        market_intelligence_service.stop()
        portfolio_service.stop()
        opportunities_service.stop()
        from backend_v2.core.runtime_mode import is_live_trading
        if not is_live_trading():
            learning_service.stop()

        dashboard_header_service.stop()
        current_decision_service.stop()
        engine_trace_recorder.stop()
        bot_log_service.stop()
        app_lifecycle.shutdown()
        await lifecycle_manager.shutdown()
        logger.info("Shutting down backend_v2 application")


def create_app() -> FastAPI:
    """Build the FastAPI application with middleware, routes, and lifecycle hooks."""
    app = FastAPI(title="Algo Trading V2", version="1.0", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost",
            "http://127.0.0.1",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    async def health(event_bus=Depends(get_event_bus)) -> dict:
        """Return system health including Layer 0 and Layer 1 status."""
        lifecycle_manager = getattr(app.state, "lifecycle_manager", None)
        if lifecycle_manager and lifecycle_manager.health_manager:
            return lifecycle_manager.health_manager.health_check()
        return {"status": "BOOTSTRAPPING"}

    @app.get("/health/layer1/market")
    async def health_layer1_market(
        cache=Depends(get_market_cache),
        event_bus=Depends(get_event_bus)
    ) -> dict:
        """Return Layer 1 market data health status."""
        return {
            "layer": "layer1_market",
            "components": {
                "event_bus": event_bus.health_check(),
                "market_cache": {
                    "service": "market_cache",
                    "status": "HEALTHY",
                    "quote_count": cache.get_count(),
                },
            },
        }

    @app.get("/")
    async def root() -> dict[str, str]:
        return {"service": "algo-trading-v2"}

    # Core
    app.include_router(compat_router, prefix="/api/v1")

    # Dashboard
    app.include_router(dashboard_router, prefix="/api/v1")
    app.include_router(shadow_dashboard_router, prefix="/api/v1")
    app.include_router(broker_status_router, prefix="/api/v1")
    app.include_router(current_decision_router, prefix="/api/v1")

    # Trading
    app.include_router(option_chain_router, prefix="/api/v1")
    app.include_router(option_analytics_router, prefix="/api/v1")
    app.include_router(scanner_router, prefix="/api/v1")
    app.include_router(signal_router, prefix="/api/v1")
    app.include_router(broker_router, prefix="/api/v1")

    # Portfolio
    app.include_router(portfolio_router, prefix="/api/v2")

    # AI Learning
    app.include_router(learning_router, prefix="/api/v2")

    # Backtesting
    app.include_router(backtest_router)

    # Monitoring
    app.include_router(monitoring_router, prefix="/api/v1")
    app.include_router(bot_log_router)

    # Debug
    app.include_router(debug_router)
    app.include_router(debug_metrics_router)
    app.include_router(runtime_debug_router)
    app.include_router(debug_inject_router)

    # AI Reasoning
    app.include_router(ai_reasoning_router, prefix="/api/v1")

    # Opportunities (7 documented endpoints)
    app.include_router(opportunities_router, prefix="/api/v1")

    # Market Intelligence (10 documented endpoints)
    app.include_router(market_intelligence_router, prefix="/api/v1")

    # WebSocket
    app.include_router(websocket_compat_router)

    return app
