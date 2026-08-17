import logging
logger = logging.getLogger(__name__)
"""Lifecycle coordination for backend_v2."""

import asyncio
import inspect
import logging
from typing import Any, Dict, List, Optional, Tuple

from .logger import get_logger
from .runtime_mode import is_layer_enabled, is_live_trading, get_runtime_mode, runtime_mode_metadata

logger = get_logger(__name__)


class LifecycleManager:
    """Coordinate startup and shutdown tasks without importing higher layers."""

    _bootstrapped = False
    _bootstrap_result: dict[str, object] | None = None
    _bootstrap_complete = False

    def __init__(self, validator=None, health_manager=None, service_registry=None, dependency_container=None) -> None:
        self.validator = validator
        self.health_manager = health_manager
        self.service_registry = service_registry
        self.dependency_container = dependency_container
        self._layer1_tasks = []
        self._deferred_runtimes: list[object] = []
        self._canonical_ev_engine = None
        self._canonical_ev_repository = None

    def _start_deferred_runtimes(self) -> None:
        started = []
        for runtime in list(self._deferred_runtimes):
            try:
                if hasattr(runtime, "start"):
                    runtime.start()
                started.append(runtime)
                logger.info("✅ Started deferred runtime: %s", runtime.__class__.__name__)
            except Exception:
                logger.exception("Failed to start deferred runtime: %s", runtime.__class__.__name__)
                for rollback_runtime in reversed(started):
                    try:
                        if hasattr(rollback_runtime, "stop"):
                            rollback_runtime.stop()
                        logger.info(
                            "✅ Stopped deferred runtime during rollback: %s",
                            rollback_runtime.__class__.__name__,
                        )
                    except Exception:
                        logger.exception(
                            "Failed to stop deferred runtime during rollback: %s",
                            rollback_runtime.__class__.__name__,
                        )
                raise

    def _stop_deferred_runtimes(self) -> None:
        for runtime in reversed(self._deferred_runtimes):
            try:
                if hasattr(runtime, "stop"):
                    runtime.stop()
                logger.info("✅ Stopped deferred runtime: %s", runtime.__class__.__name__)
            except Exception:
                logger.exception("Failed to stop deferred runtime: %s", runtime.__class__.__name__)

    def initialize_backtest_runtime(self) -> object:
        from backend_v2.services.backtest_orchestrator import BacktestOrchestrator
        from backend_v2.services.backtest_projection_service import BacktestProjectionService
        from backend_v2.services.backtest_repository import BacktestRepository

        if self.service_registry is None:
            from backend_v2.core.registry import ServiceRegistry
            self.service_registry = ServiceRegistry()
        if self.dependency_container is None:
            from backend_v2.core.dependency_container import DependencyContainer
            self.dependency_container = DependencyContainer()

        repository = self.service_registry.get("backtest_repository")
        projection = self.service_registry.get("backtest_projection_service")
        orchestrator = self.service_registry.get("backtest_orchestrator")

        if repository is None:
            repository = BacktestRepository()
            self.service_registry.register("backtest_repository", repository)
            self.dependency_container.register("backtest_repository", repository)

        if projection is None:
            projection = BacktestProjectionService(repository=repository)
            self.service_registry.register("backtest_projection_service", projection)
            self.dependency_container.register("backtest_projection_service", projection)

        if orchestrator is None:
            orchestrator = BacktestOrchestrator(repository=repository, projection_service=projection)
            self.service_registry.register("backtest_orchestrator", orchestrator)
            self.dependency_container.register("backtest_orchestrator", orchestrator)

        return orchestrator

    def initialize_replay_runtime(self) -> object:
        from backend_v2.services.replay_runtime import (
            DatasetRegistry,
            HistoricalReplayRuntime,
            ReplayClock,
            ReplayMarketFeed,
        )

        if self.service_registry is None:
            from backend_v2.core.registry import ServiceRegistry
            self.service_registry = ServiceRegistry()
        if self.dependency_container is None:
            from backend_v2.core.dependency_container import DependencyContainer
            self.dependency_container = DependencyContainer()

        clock = self.service_registry.get("replay_clock")
        feed = self.service_registry.get("replay_market_feed")
        registry = self.service_registry.get("dataset_registry")
        runtime = self.service_registry.get("historical_replay_runtime")

        if clock is None:
            clock = ReplayClock()
            self.service_registry.register("replay_clock", clock)
            self.dependency_container.register("replay_clock", clock)

        if registry is None:
            registry = DatasetRegistry()
            self.service_registry.register("dataset_registry", registry)
            self.dependency_container.register("dataset_registry", registry)

        if feed is None:
            feed = ReplayMarketFeed(replay_clock=clock, dataset_registry=registry)
            self.service_registry.register("replay_market_feed", feed)
            self.dependency_container.register("replay_market_feed", feed)

        if runtime is None:
            runtime = HistoricalReplayRuntime(replay_clock=clock, replay_market_feed=feed, dataset_registry=registry)
            self.service_registry.register("historical_replay_runtime", runtime)
            self.dependency_container.register("historical_replay_runtime", runtime)

        return runtime

    def bootstrap(self) -> dict[str, object]:
        """Bootstrap Layer 0 and register all layers."""
        from backend_v2.core.registry import ServiceRegistry
        from backend_v2.core.dependency_container import DependencyContainer

        if self.service_registry is None:
            self.service_registry = ServiceRegistry()
        if self.dependency_container is None:
            self.dependency_container = DependencyContainer()
        if self.health_manager is None:
            existing_health_manager = self.service_registry.get("health_manager")
            if existing_health_manager is not None:
                self.health_manager = existing_health_manager
            else:
                from backend_v2.layer0.health_manager import HealthManager
                self.health_manager = HealthManager()
                self.service_registry.register("health_manager", self.health_manager)
                self.dependency_container.register("health_manager", self.health_manager)

        if LifecycleManager._bootstrapped:
            logger.info("Lifecycle already bootstrapped. Reusing existing services.")
            return LifecycleManager._bootstrap_result or {}

        # Health components initialization (simplified)
        self._init_health_components()

        # Bootstrap each layer in order
        layer_order = [
            ("layer0", self._bootstrap_layer0),
            ("layer1", self._bootstrap_layer1),
            ("layer2", self._bootstrap_layer2),
            ("layer3", self._bootstrap_layer3),
            ("layer4", self._bootstrap_layer4),
            ("layer5", self._bootstrap_layer5),
            ("layer6", self._bootstrap_layer6),
            ("layer7", self._bootstrap_layer7),
            ("layer8", self._bootstrap_layer8),
            ("layer9", self._bootstrap_layer9),
            # B5: construct the canonical EVRepository + EVEngine BEFORE the
            # layer5 pipeline wiring so Layer 7 (SignalManager / SignalRuntime)
            # receives the SAME canonical instance as Layer 19. Layer 19 reuses
            # it during its own bootstrap (no duplicate construction).
            ("ev", self._bootstrap_ev),
            # After all downstream engines (probability/signal/execution/risk) are
            # bootstrapped, wire Layer 5 to create the real ScannerManager and
            # subscribe it to FEATURE_VECTOR_UPDATED_EVENT so SCANNER_CANDIDATE_EVENT
            # flows to the leaderboard. Without this, the leaderboard stays empty.
            ("layer5_wire", lambda: self._wire_layer5_pipeline()),
            ("layer10", self._bootstrap_layer10),
            ("layer11", self._bootstrap_layer11),
            ("layer12", self._bootstrap_layer12),
            ("layer13", self._bootstrap_layer13),
            ("layer14", self._bootstrap_layer14),
            ("layer15", self._bootstrap_layer15),
            ("layer16", self._bootstrap_layer16),
            ("layer17", self._bootstrap_layer17),
            ("layer18", self._bootstrap_layer18),
            ("layer19", self._bootstrap_layer19),
            ("layer20", self._bootstrap_layer20),
            ("layer21", self._bootstrap_layer21),
            ("layer22", self._bootstrap_layer22),
            ("layer23", self._bootstrap_layer23),
        ]

        initialized_layers: List[str] = []
        try:
            for layer_name, init_func in layer_order:
                try:
                    init_func()
                    initialized_layers.append(layer_name)
                    logger.info(f"✅ Layer {layer_name} bootstrapped")
                except Exception as e:
                    logger.exception(f"❌ Layer {layer_name} bootstrap failed: {e}")
                    # Rollback all layers that were successfully initialized
                    self._rollback_layers(initialized_layers)
                    raise
        except Exception as e:
            logger.exception("Bootstrap failed; rolling back initialized layers")
            raise

        # Start deferred runtimes
        if getattr(self, "_deferred_runtimes", None):
            self._start_deferred_runtimes()

        LifecycleManager._bootstrapped = True
        LifecycleManager._bootstrap_complete = True
        return self._collect_bootstrap_result()

    def _init_health_components(self) -> None:
        """Initialize health component statuses for all layers."""
        layers = [
            "Layer0", "Layer1 MarketFeed", "Layer1 MarketCache", "Layer1 SubscriptionManager",
            "Layer1 EventBus", "Layer1 ClientWebsocket", "Layer1 MarketStatusService",
            "Layer1 MarketSnapshotService", "Layer2 RuntimeManager", "Layer2 Scheduler",
            "Layer2 Heartbeat", "Layer2 ServiceMonitor",
            "Layer3", "Layer4", "Layer5", "Layer6", "Layer7", "Layer8", "Layer9",
            "Layer10", "Layer11", "Layer12", "Layer13", "Layer14", "Layer15",
            "Layer16", "Layer17", "Layer18", "Layer19", "Layer20", "Layer21",
            "Layer22", "Layer23"
        ]
        for layer in layers:
            self.health_manager.update_component(layer, {"status": "NOT_STARTED"})

    def _rollback_layers(self, initialized: List[str]) -> None:
        """Rollback layers in reverse order."""
        for layer_name in reversed(initialized):
            try:
                if layer_name == "layer0":
                    pass  # nothing to rollback
                elif layer_name == "layer1":
                    self._shutdown_layer1()
                elif layer_name == "layer2":
                    self._shutdown_layer2()
                elif layer_name == "layer3":
                    self._shutdown_layer3()
                elif layer_name == "layer4":
                    self._shutdown_layer4()
                elif layer_name == "layer5":
                    self._shutdown_layer5()
                elif layer_name == "layer6":
                    self._shutdown_layer6()
                elif layer_name == "layer7":
                    self._shutdown_layer7()
                elif layer_name == "layer8":
                    self._shutdown_layer8()
                elif layer_name == "layer9":
                    self._shutdown_layer9()
                elif layer_name == "layer10":
                    self._shutdown_layer10()
                elif layer_name == "layer11":
                    self._shutdown_layer11()
                elif layer_name == "layer12":
                    self._shutdown_layer12()
                elif layer_name == "layer13":
                    self._shutdown_layer13()
                elif layer_name == "layer14":
                    self._shutdown_layer14()
                elif layer_name == "layer15":
                    self._shutdown_layer15()
                elif layer_name == "layer16":
                    self._shutdown_layer16()
                elif layer_name == "layer17":
                    self._shutdown_layer17()
                elif layer_name == "layer18":
                    self._shutdown_layer18()
                elif layer_name == "layer19":
                    self._shutdown_layer19()
                elif layer_name == "layer20":
                    self._shutdown_layer20()
                elif layer_name == "layer21":
                    self._shutdown_layer21()
                elif layer_name == "layer22":
                    self._shutdown_layer22()
                elif layer_name == "layer23":
                    self._shutdown_layer23()
                logger.info(f"Rolled back {layer_name}")
            except Exception:
                logger.exception(f"Failed to rollback {layer_name}")

    # ------------------------------------------------------------------
    # Layer bootstrap methods
    # ------------------------------------------------------------------
    def _bootstrap_layer0(self) -> None:
        from backend_v2.layer0_system.storage_lifecycle_manager import StorageLifecycleManager
        storage_lifecycle_manager = StorageLifecycleManager()
        self.service_registry.register("storage_lifecycle_manager", storage_lifecycle_manager)
        self.dependency_container.register("storage_lifecycle_manager", storage_lifecycle_manager)
        self.health_manager.update_component("Layer0", {"status": "READY", "initialized": True})

    def _bootstrap_layer1(self) -> None:
        from backend_v2.core.event_bus import event_bus
        from backend_v2.core.dependencies import set_dependency_container
        from backend_v2.layer1_market.market_state import LIVE_QUOTES, MARKET_STATE_LOCK
        from backend_v2.layer1_market.market_cache import market_cache
        from backend_v2.layer1_market.websocket import client_ws_manager
        from backend_v2.layer1_market.market_feed import WebsocketManager, websocket_manager
        from backend_v2.layer1_market.option_chain_service import OptionChainService
        from backend_v2.layer1_market.subscription_manager import DynamicSubscriptionManager
        from backend_v2.config import settings

        self.service_registry.register("event_bus", event_bus)
        self.dependency_container.register("event_bus", event_bus)
        self.health_manager.update_component("Layer1 EventBus", "READY")

        self.service_registry.register("market_state", LIVE_QUOTES)
        self.dependency_container.register("market_state", LIVE_QUOTES)
        self.service_registry.register("live_quotes", LIVE_QUOTES)
        self.dependency_container.register("live_quotes", LIVE_QUOTES)
        self.service_registry.register("market_state_lock", MARKET_STATE_LOCK)
        self.dependency_container.register("market_state_lock", MARKET_STATE_LOCK)

        self.service_registry.register("market_cache", market_cache)
        self.dependency_container.register("market_cache", market_cache)
        self.health_manager.update_component("Layer1 MarketCache", "READY")

        self.service_registry.register("client_websocket", client_ws_manager)
        self.dependency_container.register("client_websocket", client_ws_manager)
        self.health_manager.update_component("Layer1 ClientWebsocket", "READY")

        # Initialize token symbol mapping
        try:
            from backend_v2.layer1_market.market_state import initialize_token_symbol_map
            token_count = initialize_token_symbol_map()
            logger.info(f"✅ Token symbol mapping initialized: {token_count} instruments")
        except Exception as e:
            logger.warning(f"⚠️ Token symbol mapping initialization failed: {e}")

        market_feed = self.service_registry.get("market_feed")
        if settings.MARKET_MODE == "MOCK":
            from backend_v2.mock_market import MockMarketFeed
            if market_feed is None or not isinstance(market_feed, MockMarketFeed):
                market_feed = MockMarketFeed()
        elif market_feed is None:
            market_feed = websocket_manager
        self.service_registry.register("market_feed", market_feed)
        self.dependency_container.register("market_feed", market_feed)
        self.health_manager.update_component("Layer1 MarketFeed", "READY")

        option_chain_service = self.service_registry.get("option_chain_service")
        if option_chain_service is None:
            option_chain_service = OptionChainService
        self.service_registry.register("option_chain_service", option_chain_service)
        self.dependency_container.register("option_chain_service", option_chain_service)

        subscription_manager = self.service_registry.get("subscription_manager")
        if subscription_manager is None:
            subscription_manager = DynamicSubscriptionManager(market_feed)
        self.service_registry.register("subscription_manager", subscription_manager)
        self.dependency_container.register("subscription_manager", subscription_manager)
        self.health_manager.update_component("Layer1 SubscriptionManager", "READY")

        # Market Status / Snapshot Services
        try:
            from backend_v2.layer1_market.market_snapshot_service import market_snapshot_service
            from backend_v2.layer1_market.market_status_service import market_status_service

            if hasattr(market_snapshot_service, "start"):
                market_snapshot_service.start()
            self.service_registry.register("market_snapshot_service", market_snapshot_service)
            self.dependency_container.register("market_snapshot_service", market_snapshot_service)

            if hasattr(market_status_service, "set_snapshot_service"):
                market_status_service.set_snapshot_service(market_snapshot_service)
            if hasattr(market_status_service, "initialize"):
                market_status_service.initialize(
                    kite_client=getattr(market_feed, "kite", None),
                    snapshot_service=market_snapshot_service,
                )
            self.service_registry.register("market_status_service", market_status_service)
            self.dependency_container.register("market_status_service", market_status_service)
            self.health_manager.update_component("Layer1 MarketStatusService", "READY")
            self.health_manager.update_component("Layer1 MarketSnapshotService", "READY")
        except Exception:
            logger.exception("Failed to initialize Market Status Services")

        set_dependency_container(self.dependency_container)
        self.service_registry.register("_layer1_initialized", True)

    def _bootstrap_layer2(self) -> None:
        from backend_v2.core.dependencies import set_dependency_container
        from backend_v2.layer2_runtime.heartbeat import Heartbeat
        from backend_v2.layer2_runtime.runtime_manager import RuntimeManager
        from backend_v2.layer2_runtime.runtime_state import RuntimeState
        from backend_v2.layer2_runtime.scheduler import Scheduler
        from backend_v2.layer2_runtime.service_monitor import ServiceMonitor

        runtime_state = RuntimeState()
        scheduler = Scheduler()
        service_monitor = ServiceMonitor()
        heartbeat = Heartbeat(self.dependency_container)

        self.service_registry.register("runtime_state", runtime_state)
        self.dependency_container.register("runtime_state", runtime_state)
        self.health_manager.update_component("Layer2 RuntimeState", "READY")

        self.service_registry.register("scheduler", scheduler)
        self.dependency_container.register("scheduler", scheduler)
        self.health_manager.update_component("Layer2 Scheduler", "READY")

        self.service_registry.register("service_monitor", service_monitor)
        self.dependency_container.register("service_monitor", service_monitor)
        self.health_manager.update_component("Layer2 ServiceMonitor", "READY")

        self.service_registry.register("heartbeat", heartbeat)
        self.dependency_container.register("heartbeat", heartbeat)
        self.health_manager.update_component("Layer2 Heartbeat", "READY")

        runtime_manager = RuntimeManager(self.dependency_container)
        self.service_registry.register("runtime_manager", runtime_manager)
        self.dependency_container.register("runtime_manager", runtime_manager)
        self.health_manager.update_component("Layer2 RuntimeManager", "READY")

        from backend_v2.layer2_runtime.scheduler_runtime import SchedulerRuntime
        from backend_v2.layer2_runtime.startup_pipeline import StartupPipeline
        from backend_v2.layer2_runtime.shutdown_pipeline import ShutdownPipeline

        startup_pipeline = StartupPipeline(self.dependency_container)
        shutdown_pipeline = ShutdownPipeline(self.dependency_container)
        scheduler_runtime = SchedulerRuntime(
            self.dependency_container,
            scheduler=scheduler,
            event_bus=self.service_registry.get("event_bus")
        )
        self.service_registry.register("startup_pipeline", startup_pipeline)
        self.dependency_container.register("startup_pipeline", startup_pipeline)
        self.service_registry.register("shutdown_pipeline", shutdown_pipeline)
        self.dependency_container.register("shutdown_pipeline", shutdown_pipeline)
        self.service_registry.register("scheduler_runtime", scheduler_runtime)
        self.dependency_container.register("scheduler_runtime", scheduler_runtime)
        scheduler_runtime.register_jobs()
        self.health_manager.update_component("Layer2 SchedulerRuntime", "READY")

        set_dependency_container(self.dependency_container)
        self.service_registry.register("_layer2_initialized", True)

    def _bootstrap_layer3(self) -> None:
        from backend_v2.layer3_optionchain.analytics_service import AnalyticsService
        from backend_v2.layer3_optionchain.chain_builder import ChainBuilder
        from backend_v2.layer3_optionchain.expiry_manager import ExpiryManager
        from backend_v2.layer3_optionchain.greeks_engine import GreeksEngine
        from backend_v2.layer3_optionchain.iv_engine import IvEngine
        from backend_v2.layer3_optionchain.max_pain_engine import MaxPainEngine
        from backend_v2.layer3_optionchain.oi_buildup_engine import OiBuildupEngine
        from backend_v2.layer3_optionchain.option_chain_manager import OptionChainManager
        from backend_v2.layer3_optionchain.pcr_engine import PcrEngine
        from backend_v2.layer3_optionchain.strike_selector import StrikeSelector
        from backend_v2.layer3_optionchain.intraday_runtime import IntradayAnalyticsRuntime
        from backend_v2.layer3_optionchain.insights_runtime import InsightsRuntime

        event_bus = self.dependency_container.resolve("event_bus")
        if event_bus is None:
            raise RuntimeError("Layer3 requires event_bus before initialization")

        analytics_service = AnalyticsService(event_bus)
        option_chain_manager = OptionChainManager(analytics_service)
        chain_builder = ChainBuilder()
        expiry_manager = ExpiryManager()
        strike_selector = StrikeSelector()
        pcr_engine = PcrEngine()
        max_pain_engine = MaxPainEngine()
        oi_buildup_engine = OiBuildupEngine()
        iv_engine = IvEngine()
        greeks_engine = GreeksEngine()
        intraday_runtime = IntradayAnalyticsRuntime(event_bus)
        insights_runtime = InsightsRuntime(event_bus)

        services = {
            "option_chain_manager": option_chain_manager,
            "chain_builder": chain_builder,
            "expiry_manager": expiry_manager,
            "strike_selector": strike_selector,
            "analytics_service": analytics_service,
            "pcr_engine": pcr_engine,
            "max_pain_engine": max_pain_engine,
            "oi_buildup_engine": oi_buildup_engine,
            "iv_engine": iv_engine,
            "greeks_engine": greeks_engine,
            "intraday_runtime": intraday_runtime,
            "insights_runtime": insights_runtime,
        }
        for name, service in services.items():
            self.service_registry.register(name, service)
            self.dependency_container.register(name, service)
            self.health_manager.update_component(f"Layer3 {name}", "READY")

        option_chain_manager.initialize()
        self.service_registry.register("_layer3_initialized", True)

    def _bootstrap_layer4(self) -> None:
        from backend_v2.layer4_features.feature_engine import FeatureEngine
        from backend_v2.layer4_features.feature_service import FeatureEngineeringService
        from backend_v2.layer4_features.feature_manager import feature_manager

        event_bus = self.dependency_container.resolve("event_bus")
        if event_bus is None:
            raise RuntimeError("Layer4 cannot initialize without the runtime event_bus")

        feature_engine = FeatureEngine()
        feature_service = FeatureEngineeringService(bus=event_bus, feature_engine=feature_engine)
        feature_manager.bus = event_bus
        feature_manager.set_feature_service(feature_service)

        services = {
            "feature_engine": feature_engine,
            "feature_service": feature_service,
            "feature_manager": feature_manager,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer4 {name}", "READY")

        try:
            feature_manager.initialize()
        except Exception:
            logger.exception("Failed to initialize feature_manager subscriptions")

        self.service_registry.register("_layer4_initialized", True)

    def _bootstrap_layer5(self) -> None:
        from backend_v2.layer5_scanners.candidate_ranker import CandidateRanker
        from backend_v2.layer5_scanners.scanner_enhancer import ScannerEnhancer
        from backend_v2.layer5_scanners.scanner_registry import ScannerRegistry

        scanner_registry = ScannerRegistry()
        candidate_ranker = CandidateRanker()
        scanner_enhancer = ScannerEnhancer()

        services = {
            "scanner_registry": scanner_registry,
            "candidate_ranker": candidate_ranker,
            "scanner_enhancer": scanner_enhancer,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer5 {name}", "READY")

        # ScannerManager will be created later in _wire_layer5_pipeline
        self.service_registry.register("_layer5_staged", True)

    def _bootstrap_layer6(self) -> None:
        from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry
        from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine
        from backend_v2.layer6_probability.scoring_engine import ScoringEngine
        from backend_v2.layer6_probability.probability_engine import ProbabilityEngine

        probability_registry = self.dependency_container.resolve("probability_registry")
        if probability_registry is None:
            probability_registry = ProbabilityRegistry()
            self.dependency_container.register("probability_registry", probability_registry)
            self.service_registry.register("probability_registry", probability_registry)

        confidence_engine = self.dependency_container.resolve("confidence_engine")
        if confidence_engine is None:
            confidence_engine = ConfidenceEngine()
            self.dependency_container.register("confidence_engine", confidence_engine)
            self.service_registry.register("confidence_engine", confidence_engine)

        scoring_engine = self.dependency_container.resolve("scoring_engine")
        if scoring_engine is None:
            scoring_engine = ScoringEngine(
                registry=probability_registry,
                confidence_engine=confidence_engine,
            )
            self.dependency_container.register("scoring_engine", scoring_engine)
            self.service_registry.register("scoring_engine", scoring_engine)

        probability_engine = self.dependency_container.resolve("probability_engine")
        if probability_engine is None:
            probability_engine = ProbabilityEngine(
                registry=probability_registry,
                scoring_engine=scoring_engine,
                confidence_engine=confidence_engine,
            )
            self.dependency_container.register("probability_engine", probability_engine)
            self.service_registry.register("probability_engine", probability_engine)

        # ProbabilityManager and Runtime will be created later during wiring
        self.service_registry.register("_layer6_staged", True)

    def _bootstrap_layer7(self) -> None:
        from backend_v2.layer7_signals.signal_registry import SignalRegistry
        from backend_v2.layer7_signals.entry_signal import EntrySignal
        from backend_v2.layer7_signals.exit_signal import ExitSignal
        from backend_v2.layer7_signals.risk_filter import RiskFilter
        from backend_v2.layer7_signals.confirmation_engine import ConfirmationEngine
        from backend_v2.layer7_signals.signal_engine import SignalEngine

        signal_registry = self.dependency_container.resolve("signal_registry")
        if signal_registry is None:
            signal_registry = SignalRegistry()
            self.dependency_container.register("signal_registry", signal_registry)
            self.service_registry.register("signal_registry", signal_registry)

        entry_signal = self.dependency_container.resolve("entry_signal")
        if entry_signal is None:
            entry_signal = EntrySignal()
            self.dependency_container.register("entry_signal", entry_signal)
            self.service_registry.register("entry_signal", entry_signal)

        exit_signal = self.dependency_container.resolve("exit_signal")
        if exit_signal is None:
            exit_signal = ExitSignal()
            self.dependency_container.register("exit_signal", exit_signal)
            self.service_registry.register("exit_signal", exit_signal)

        risk_filter = self.dependency_container.resolve("risk_filter")
        if risk_filter is None:
            risk_filter = RiskFilter()
            self.dependency_container.register("risk_filter", risk_filter)
            self.service_registry.register("risk_filter", risk_filter)

        confirmation_engine = self.dependency_container.resolve("confirmation_engine")
        if confirmation_engine is None:
            confirmation_engine = ConfirmationEngine()
            self.dependency_container.register("confirmation_engine", confirmation_engine)
            self.service_registry.register("confirmation_engine", confirmation_engine)

        signal_engine = self.dependency_container.resolve("signal_engine")
        if signal_engine is None:
            signal_engine = SignalEngine(
                entry_signal=entry_signal,
                exit_signal=exit_signal,
                risk_filter=risk_filter,
                confirmation_engine=confirmation_engine,
            )
            self.dependency_container.register("signal_engine", signal_engine)
            self.service_registry.register("signal_engine", signal_engine)

        self.service_registry.register("_layer7_staged", True)

    def _bootstrap_layer8(self) -> None:
        # CAP-003 C2 (P0): Layer 8 is the RISK authority only. It does NOT
        # register a capital_manager or position_sizer DI key. Layer 19 is the
        # single capital authority and its registrations become the effective
        # canonical DI keys (first-registration-wins). The Layer 8 stateful
        # CapitalManager and PositionSizer stub are no longer wired into the
        # live bootstrap graph.
        from backend_v2.layer8_risk.stoploss_engine import StopLossEngine
        from backend_v2.layer8_risk.risk_validator import RiskValidator
        from backend_v2.layer8_risk.risk_engine import RiskEngine

        stop_loss_engine = self.dependency_container.resolve("stop_loss_engine")
        if stop_loss_engine is None:
            stop_loss_engine = StopLossEngine()
            self.dependency_container.register("stop_loss_engine", stop_loss_engine)
            self.service_registry.register("stop_loss_engine", stop_loss_engine)

        risk_validator = self.dependency_container.resolve("risk_validator")
        if risk_validator is None:
            risk_validator = RiskValidator()
            self.dependency_container.register("risk_validator", risk_validator)
            self.service_registry.register("risk_validator", risk_validator)

        risk_engine = self.dependency_container.resolve("risk_engine")
        if risk_engine is None:
            risk_engine = RiskEngine()
            self.dependency_container.register("risk_engine", risk_engine)
            self.service_registry.register("risk_engine", risk_engine)

        # Layer 8 is now materially bootstrapped (risk authority registered).
        # Report the true lifecycle state so result["layer8"]["status"] == READY.
        self.service_registry.register("_layer8_initialized", True)
        # _layer8_staged retained for backward-compat with any wiring checks.
        self.service_registry.register("_layer8_staged", True)

    def _bootstrap_layer9(self) -> None:
        from backend_v2.layer9_execution.execution_registry import ExecutionRegistry
        from backend_v2.layer9_execution.execution_engine import ExecutionEngine
        from backend_v2.layer9_execution.order_builder import OrderBuilder
        from backend_v2.layer9_execution.order_validator import OrderValidator
        from backend_v2.layer9_execution.broker_router import BrokerRouter
        from backend_v2.layer9_execution.slippage_engine import SlippageEngine
        from backend_v2.layer9_execution.execution_monitor import ExecutionMonitor
        from backend_v2.layer9_execution.order_manager import OrderManager
        from backend_v2.layer9_execution.position_manager import PositionManager
        from backend_v2.layer9_execution.trailing_stop import TrailingStop
        from backend_v2.layer9_execution.execution_manager import ExecutionManager
        from backend_v2.layer8_risk.stoploss_engine import StopLossEngine

        execution_registry = self.dependency_container.resolve("execution_registry")
        if execution_registry is None:
            execution_registry = ExecutionRegistry()
            self.dependency_container.register("execution_registry", execution_registry)
        self.service_registry.register("execution_registry", execution_registry)

        order_builder = self.dependency_container.resolve("order_builder")
        if order_builder is None:
            order_builder = OrderBuilder()
            self.dependency_container.register("order_builder", order_builder)
        self.service_registry.register("order_builder", order_builder)

        order_validator = self.dependency_container.resolve("order_validator")
        if order_validator is None:
            order_validator = OrderValidator()
            self.dependency_container.register("order_validator", order_validator)
        self.service_registry.register("order_validator", order_validator)

        broker_router = self.dependency_container.resolve("broker_router")
        if broker_router is None:
            broker_router = BrokerRouter()
            self.dependency_container.register("broker_router", broker_router)
        self.service_registry.register("broker_router", broker_router)

        slippage_engine = self.dependency_container.resolve("slippage_engine")
        if slippage_engine is None:
            slippage_engine = SlippageEngine()
            self.dependency_container.register("slippage_engine", slippage_engine)
        self.service_registry.register("slippage_engine", slippage_engine)

        execution_monitor = self.dependency_container.resolve("execution_monitor")
        if execution_monitor is None:
            execution_monitor = ExecutionMonitor()
            self.dependency_container.register("execution_monitor", execution_monitor)
        self.service_registry.register("execution_monitor", execution_monitor)

        order_manager = self.dependency_container.resolve("order_manager")
        if order_manager is None:
            order_manager = OrderManager()
            self.dependency_container.register("order_manager", order_manager)
        self.service_registry.register("order_manager", order_manager)

        position_manager = self.dependency_container.resolve("position_manager")
        if position_manager is None:
            position_manager = PositionManager()
            self.dependency_container.register("position_manager", position_manager)
        self.service_registry.register("position_manager", position_manager)

        trailing_stop = self.dependency_container.resolve("trailing_stop")
        if trailing_stop is None:
            trailing_stop = TrailingStop()
            self.dependency_container.register("trailing_stop", trailing_stop)
        self.service_registry.register("trailing_stop", trailing_stop)

        stop_loss_engine = self.dependency_container.resolve("stop_loss_engine")
        if stop_loss_engine is None:
            stop_loss_engine = StopLossEngine()
            self.dependency_container.register("stop_loss_engine", stop_loss_engine)
        self.service_registry.register("stop_loss_engine", stop_loss_engine)

        execution_engine = self.dependency_container.resolve("execution_engine")
        if execution_engine is None:
            execution_engine = ExecutionEngine(
                order_builder=order_builder,
                order_validator=order_validator,
                broker_router=broker_router,
                slippage_engine=slippage_engine,
                execution_monitor=execution_monitor,
            )
            self.dependency_container.register("execution_engine", execution_engine)
        self.service_registry.register("execution_engine", execution_engine)

        execution_manager = self.dependency_container.resolve("execution_manager")
        if execution_manager is None:
            execution_manager = ExecutionManager(
                execution_engine=execution_engine,
                stop_loss_engine=stop_loss_engine,
                trailing_stop=trailing_stop,
                position_manager=position_manager,
            )
            self.dependency_container.register("execution_manager", execution_manager)
        self.service_registry.register("execution_manager", execution_manager)

        self.service_registry.register("_layer9_staged", True)

    def _bootstrap_layer10(self) -> None:
        from backend_v2.layer10_outcomes.learning_dataset_builder import LearningDatasetBuilder
        from backend_v2.layer10_outcomes.outcome_evaluator import OutcomeEvaluator
        from backend_v2.layer10_outcomes.outcome_manager import OutcomeManager
        from backend_v2.layer10_outcomes.outcome_registry import OutcomeRegistry
        from backend_v2.layer10_outcomes.outcome_runtime import OutcomeRuntime
        from backend_v2.layer10_outcomes.outcome_tracker import OutcomeTracker
        from backend_v2.layer10_outcomes.prediction_lifecycle_manager import PredictionLifecycleManager
        from backend_v2.layer10_outcomes.prediction_tracker import PredictionTracker
        from backend_v2.layer10_outcomes.shadow_report_generator import ShadowReportGenerator
        from backend_v2.storage.outcome_repository import OutcomeRepository
        from backend_v2.storage.prediction_repository import PredictionRepository

        event_bus = self.service_registry.get("event_bus")
        outcome_repository = OutcomeRepository()
        prediction_repository = PredictionRepository()
        outcome_tracker = OutcomeTracker()
        prediction_tracker = PredictionTracker()
        outcome_evaluator = OutcomeEvaluator(repository=prediction_repository, event_bus=event_bus)
        learning_dataset_builder = LearningDatasetBuilder()
        outcome_registry = OutcomeRegistry()
        prediction_lifecycle_manager = PredictionLifecycleManager(
            repository=prediction_repository,
            event_bus=event_bus,
            outcome_evaluator=outcome_evaluator,
        )
        shadow_report_generator = ShadowReportGenerator(repository=prediction_repository)
        outcome_manager = OutcomeManager(
            event_bus=event_bus,
            repository=prediction_repository,
            outcome_repository=outcome_repository,
        )
        outcome_runtime = OutcomeRuntime(
            manager=outcome_manager,
            bus=event_bus,
            prediction_lifecycle_manager=prediction_lifecycle_manager,
            learning_dataset_builder=learning_dataset_builder,
            dataset_repository=outcome_repository,
        )

        services = {
            "outcome_tracker": outcome_tracker,
            "prediction_tracker": prediction_tracker,
            "outcome_evaluator": outcome_evaluator,
            "learning_dataset_builder": learning_dataset_builder,
            "outcome_manager": outcome_manager,
            "outcome_runtime": outcome_runtime,
            "outcome_registry": outcome_registry,
            "outcome_repository": outcome_repository,
            "prediction_repository": prediction_repository,
            "prediction_lifecycle_manager": prediction_lifecycle_manager,
            "shadow_report_generator": shadow_report_generator,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer10 {name}", "READY")

        outcome_runtime.initialize()
        self.service_registry.register("_layer10_initialized", True)

    def _bootstrap_layer11(self) -> None:
        from backend_v2.layer11_analytics.accuracy_engine import AccuracyEngine
        from backend_v2.layer11_analytics.analytics_manager import AnalyticsManager
        from backend_v2.layer11_analytics.analytics_registry import AnalyticsRegistry
        from backend_v2.layer11_analytics.calibration_engine import CalibrationEngine
        from backend_v2.layer11_analytics.scanner_metrics import ScannerMetrics
        from backend_v2.layer11_analytics.statistics import StatisticsEngine
        from backend_v2.storage.analytics_repository import AnalyticsRepository

        analytics_repository = AnalyticsRepository()
        analytics_registry = AnalyticsRegistry()
        accuracy_engine = AccuracyEngine()
        calibration_engine = CalibrationEngine()
        scanner_metrics = ScannerMetrics()
        statistics_engine = StatisticsEngine()
        outcome_repository = self.service_registry.get("outcome_repository")
        analytics_manager = AnalyticsManager(
            repository=analytics_repository,
            outcome_repository=outcome_repository,
        )

        services = {
            "analytics_registry": analytics_registry,
            "accuracy_engine": accuracy_engine,
            "calibration_engine": calibration_engine,
            "scanner_metrics": scanner_metrics,
            "statistics_engine": statistics_engine,
            "analytics_manager": analytics_manager,
            "analytics_repository": analytics_repository,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer11 {name}", "READY")

        self.service_registry.register("_layer11_initialized", True)

    def _bootstrap_layer12(self) -> None:
        from backend_v2.layer12_patterns.feature_importance import FeatureImportance
        from backend_v2.layer12_patterns.market_behavior import MarketBehavior
        from backend_v2.layer12_patterns.pattern_discovery import PatternDiscovery
        from backend_v2.layer12_patterns.pattern_manager import PatternManager
        from backend_v2.layer12_patterns.pattern_registry import PatternRegistry
        from backend_v2.storage.pattern_repository import PatternRepository

        pattern_registry = PatternRegistry()
        pattern_repository = PatternRepository()
        pattern_manager = PatternManager(repository=pattern_repository)
        pattern_discovery = PatternDiscovery()
        feature_importance = FeatureImportance()
        market_behavior = MarketBehavior()

        services = {
            "pattern_registry": pattern_registry,
            "pattern_repository": pattern_repository,
            "pattern_manager": pattern_manager,
            "pattern_discovery": pattern_discovery,
            "feature_importance": feature_importance,
            "market_behavior": market_behavior,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer12 {name}", "READY")
        self.service_registry.register("_layer12_initialized", True)

    def _bootstrap_layer13(self) -> None:
        from backend_v2.layer13_library.library_registry import LibraryRegistry
        from backend_v2.layer13_library.library_runtime import LibraryRuntime
        from backend_v2.layer13_library.library_manager import LibraryManager
        from backend_v2.layer13_library.pattern_library import PatternLibrary
        from backend_v2.layer13_library.pattern_repository import PatternRepository
        from backend_v2.layer13_library.pattern_versioning import PatternVersioning

        pattern_repository = self.service_registry.get("pattern_repository") or PatternRepository()

        sig = inspect.signature(PatternLibrary.__init__)
        params = sig.parameters
        param_names = [p.name for p in list(params.values())[1:]]
        if param_names:
            first_param = param_names[0]
            if first_param in ('repository', 'repo', 'storage', 'pattern_repository'):
                pattern_library = PatternLibrary(**{first_param: pattern_repository})
            else:
                pattern_library = PatternLibrary(pattern_repository)
        else:
            pattern_library = PatternLibrary()
            if hasattr(pattern_library, 'repository'):
                pattern_library.repository = pattern_repository
            elif hasattr(pattern_library, 'repo'):
                pattern_library.repo = pattern_repository
            elif hasattr(pattern_library, 'storage'):
                pattern_library.storage = pattern_repository

        sig = inspect.signature(PatternVersioning.__init__)
        params = sig.parameters
        param_names = [p.name for p in list(params.values())[1:]]
        if param_names:
            first_param = param_names[0]
            if first_param in ('repository', 'repo', 'storage', 'pattern_repository'):
                pattern_versioning = PatternVersioning(**{first_param: pattern_repository})
            else:
                pattern_versioning = PatternVersioning(pattern_repository)
        else:
            pattern_versioning = PatternVersioning()
            if hasattr(pattern_versioning, 'repository'):
                pattern_versioning.repository = pattern_repository
            elif hasattr(pattern_versioning, 'repo'):
                pattern_versioning.repo = pattern_repository
            elif hasattr(pattern_versioning, 'storage'):
                pattern_versioning.storage = pattern_repository

        library_registry = LibraryRegistry(registry=self.service_registry)

        library_manager = LibraryManager(
            library=pattern_library,
            repository=pattern_repository,
            versioning=pattern_versioning,
        )

        library_runtime = LibraryRuntime(
            bus=self.service_registry.get("event_bus"),
            repository=pattern_repository,
            registry=library_registry,
        )

        library_runtime.pattern_library = pattern_library
        library_runtime.pattern_versioning = pattern_versioning
        library_runtime.library_manager = library_manager

        library_registry.register_all(
            library_manager,
            pattern_library,
            pattern_versioning,
            library_runtime,
        )

        services = {
            "pattern_repository": pattern_repository,
            "pattern_library": pattern_library,
            "pattern_versioning": pattern_versioning,
            "library_registry": library_registry,
            "library_manager": library_manager,
            "library_runtime": library_runtime,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer13 {name}", "READY")
        self.service_registry.register("_layer13_initialized", True)

    def _bootstrap_layer14(self) -> None:
        from backend_v2.layer14_learning.adaptive_learning import AdaptiveLearning
        from backend_v2.layer14_learning.learning_manager import LearningManager
        from backend_v2.layer14_learning.learning_registry import LearningRegistry
        from backend_v2.layer14_learning.model_version_manager import ModelVersionManager
        from backend_v2.layer14_learning.threshold_optimizer import ThresholdOptimizer
        from backend_v2.layer14_learning.weight_optimizer import WeightOptimizer
        from backend_v2.storage.learning_repository import LearningRepository
        from backend_v2.layer14_learning.learning_runtime import LearningRuntime

        learning_repository = LearningRepository()
        weight_optimizer = WeightOptimizer()
        threshold_optimizer = ThresholdOptimizer()
        model_version_manager = ModelVersionManager()
        adaptive_learning = AdaptiveLearning(
            repository=learning_repository,
            version_manager=model_version_manager,
            weight_optimizer=weight_optimizer,
            threshold_optimizer=threshold_optimizer,
        )
        learning_manager = LearningManager(
            adaptive_learning=adaptive_learning,
            repository=learning_repository,
            version_manager=model_version_manager,
            event_bus=self.service_registry.get("event_bus"),
        )
        learning_registry = LearningRegistry(registry=self.service_registry)
        learning_runtime = LearningRuntime(registry=learning_registry)

        services = {
            "learning_repository": learning_repository,
            "weight_optimizer": weight_optimizer,
            "threshold_optimizer": threshold_optimizer,
            "model_version_manager": model_version_manager,
            "adaptive_learning": adaptive_learning,
            "learning_manager": learning_manager,
            "learning_registry": learning_registry,
            "learning_runtime": learning_runtime,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer14 {name}", "READY")
        self.service_registry.register("_layer14_initialized", True)

    def _bootstrap_layer15(self) -> None:
        from backend_v2.layer15_governance.approval_engine import ApprovalEngine
        from backend_v2.layer15_governance.audit_tracker import AuditTracker
        from backend_v2.layer15_governance.governance_manager import GovernanceManager
        from backend_v2.layer15_governance.governance_registry import GovernanceRegistry
        from backend_v2.layer15_governance.model_registry import ModelRegistry
        from backend_v2.layer15_governance.rollback_manager import RollbackManager
        from backend_v2.storage.governance_repository import GovernanceRepository
        from backend_v2.layer15_governance.governance_runtime import GovernanceRuntime

        governance_repository = GovernanceRepository()
        model_registry = ModelRegistry()
        audit_tracker = AuditTracker(repository=governance_repository)
        rollback_manager = RollbackManager(
            model_registry=model_registry,
            audit_tracker=audit_tracker,
            repository=governance_repository,
        )
        approval_engine = ApprovalEngine()
        governance_manager = GovernanceManager(
            model_registry=model_registry,
            approval_engine=approval_engine,
            rollback_manager=rollback_manager,
            audit_tracker=audit_tracker,
            event_bus=self.service_registry.get("event_bus"),
        )
        governance_registry = GovernanceRegistry(registry=self.service_registry)
        governance_runtime = GovernanceRuntime(registry=governance_registry)

        services = {
            "governance_repository": governance_repository,
            "model_registry": model_registry,
            "audit_tracker": audit_tracker,
            "rollback_manager": rollback_manager,
            "approval_engine": approval_engine,
            "governance_manager": governance_manager,
            "governance_registry": governance_registry,
            "governance_runtime": governance_runtime,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer15 {name}", "READY")
        self.service_registry.register("_layer15_initialized", True)

    def _bootstrap_layer16(self) -> None:
        from backend_v2.layer16_explainability.explainability_engine import ExplainabilityEngine
        from backend_v2.layer16_explainability.explanation_manager import ExplanationManager
        from backend_v2.layer16_explainability.explanation_registry import ExplanationRegistry
        from backend_v2.layer16_explainability.feature_attribution import FeatureAttribution
        from backend_v2.layer16_explainability.confidence_explainer import ConfidenceExplainer
        from backend_v2.layer16_explainability.prediction_trace import PredictionTrace
        from backend_v2.layer16_explainability.decision_summary import DecisionSummary
        from backend_v2.storage.explanation_repository import ExplanationRepository

        explanation_repository = ExplanationRepository()
        feature_attribution = FeatureAttribution()
        confidence_explainer = ConfidenceExplainer()
        prediction_trace = PredictionTrace()
        decision_summary = DecisionSummary()
        explainability_engine = ExplainabilityEngine(
            feature_attribution=feature_attribution,
            confidence_explainer=confidence_explainer,
            prediction_trace=prediction_trace,
            decision_summary=decision_summary,
        )
        explanation_manager = ExplanationManager(engine=explainability_engine, repository=explanation_repository)
        explanation_registry = ExplanationRegistry(registry=self.service_registry)

        services = {
            "explanation_repository": explanation_repository,
            "feature_attribution": feature_attribution,
            "confidence_explainer": confidence_explainer,
            "prediction_trace": prediction_trace,
            "decision_summary": decision_summary,
            "explainability_engine": explainability_engine,
            "explanation_manager": explanation_manager,
            "explanation_registry": explanation_registry,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer16 {name}", "READY")
        self.service_registry.register("_layer16_initialized", True)

    def _bootstrap_layer17(self) -> None:
        from backend_v2.layer17_strategy.market_context import MarketContext
        from backend_v2.layer17_strategy.strategy_engine import StrategyEngine
        from backend_v2.layer17_strategy.strategy_manager import StrategyManager
        from backend_v2.layer17_strategy.strategy_registry import StrategyRegistry
        from backend_v2.layer17_strategy.strategy_selector import StrategySelector
        from backend_v2.layer17_strategy.strategy_validator import StrategyValidator
        from backend_v2.layer17_strategy.strategy_weights import StrategyWeights
        from backend_v2.storage.strategy_repository import StrategyRepository

        strategy_repository = StrategyRepository()
        market_context = MarketContext()
        strategy_selector = StrategySelector()
        strategy_weights = StrategyWeights()
        strategy_validator = StrategyValidator()
        strategy_engine = StrategyEngine(
            selector=strategy_selector,
            weights=strategy_weights,
            validator=strategy_validator,
            repository=strategy_repository,
            market_context=market_context,
        )
        strategy_manager = StrategyManager(repository=strategy_repository, engine=strategy_engine)
        strategy_registry = StrategyRegistry(registry=self.service_registry)

        services = {
            "strategy_repository": strategy_repository,
            "market_context": market_context,
            "strategy_selector": strategy_selector,
            "strategy_weights": strategy_weights,
            "strategy_validator": strategy_validator,
            "strategy_engine": strategy_engine,
            "strategy_manager": strategy_manager,
            "strategy_registry": strategy_registry,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer17 {name}", "READY")
        self.service_registry.register("_layer17_initialized", True)

    def _bootstrap_layer18(self) -> None:
        from backend_v2.layer18_portfolio.correlation_engine import CorrelationEngine
        from backend_v2.layer18_portfolio.exposure_engine import ExposureEngine
        from backend_v2.layer18_portfolio.hedge_recommender import HedgeRecommender
        from backend_v2.layer18_portfolio.index_risk_engine import IndexRiskEngine
        from backend_v2.layer18_portfolio.portfolio_engine import PortfolioEngine
        from backend_v2.layer18_portfolio.portfolio_manager import PortfolioManager
        from backend_v2.layer18_portfolio.portfolio_probability import PortfolioProbability
        from backend_v2.layer18_portfolio.portfolio_registry import PortfolioRegistry
        from backend_v2.layer18_portfolio.portfolio_runtime import PortfolioRuntime
        from backend_v2.layer18_portfolio.portfolio_validator import PortfolioValidator
        from backend_v2.layer18_portfolio.sector_risk_engine import SectorRiskEngine
        from backend_v2.storage.portfolio_repository import PortfolioRepository

        repository = PortfolioRepository()
        correlation_engine = CorrelationEngine()
        exposure_engine = ExposureEngine()
        sector_risk_engine = SectorRiskEngine()
        index_risk_engine = IndexRiskEngine()
        hedge_recommender = HedgeRecommender()
        portfolio_probability = PortfolioProbability()
        validator = PortfolioValidator()
        portfolio_engine = PortfolioEngine(
            correlation_engine=correlation_engine,
            exposure_engine=exposure_engine,
            sector_risk_engine=sector_risk_engine,
            index_risk_engine=index_risk_engine,
            hedge_recommender=hedge_recommender,
            portfolio_probability=portfolio_probability,
            validator=validator,
            repository=repository,
        )
        portfolio_manager = PortfolioManager(repository=repository, engine=portfolio_engine)
        portfolio_registry = PortfolioRegistry(registry=self.service_registry)
        portfolio_runtime = PortfolioRuntime(manager=portfolio_manager)

        services = {
            "portfolio_repository": repository,
            "correlation_engine": correlation_engine,
            "exposure_engine": exposure_engine,
            "sector_risk_engine": sector_risk_engine,
            "index_risk_engine": index_risk_engine,
            "hedge_recommender": hedge_recommender,
            "portfolio_probability": portfolio_probability,
            "portfolio_validator": validator,
            "portfolio_engine": portfolio_engine,
            "portfolio_manager": portfolio_manager,
            "portfolio_registry": portfolio_registry,
            "portfolio_runtime": portfolio_runtime,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer18 {name}", "READY")
        self.service_registry.register("_layer18_initialized", True)

    def _bootstrap_ev(self) -> None:
        """Construct and register the ONE canonical EVRepository + EVEngine.

        B5 canonical lineage:

            EVRepository
                ↓
            EVEngine
           ↙      ↘
        Layer 7   Layer 19 consumers

        This runs before the Layer 5 pipeline wiring so that
        SignalManager / SignalRuntime receive the SAME canonical instance
        as OpportunityAllocator / CapitalCompetition / CapitalEngine.
        No singleton/global is introduced and no duplicate live instance is
        created: the pair is constructed at most once per LifecycleManager.
        """
        from backend_v2.layer19_capital.ev_engine import EVEngine
        from backend_v2.layer19_capital.ev_repository import EVRepository

        if self._canonical_ev_repository is None:
            self._canonical_ev_repository = EVRepository()
            self.service_registry.register("ev_repository", self._canonical_ev_repository)
            self.dependency_container.register("ev_repository", self._canonical_ev_repository)

        if self._canonical_ev_engine is None:
            self._canonical_ev_engine = EVEngine(
                repository=self._canonical_ev_repository,
            )
            self.service_registry.register("ev_engine", self._canonical_ev_engine)
            self.dependency_container.register("ev_engine", self._canonical_ev_engine)

    def _bootstrap_layer19(self) -> None:
        from backend_v2.layer19_capital.capital_allocator import CapitalAllocator
        from backend_v2.layer19_capital.capital_engine import CapitalEngine
        from backend_v2.layer19_capital.capital_manager import CapitalManager
        from backend_v2.layer19_capital.capital_registry import CapitalRegistry
        from backend_v2.layer19_capital.capital_summary import CapitalSummary
        from backend_v2.layer19_capital.capital_validator import CapitalValidator
        from backend_v2.layer19_capital.kelly_optimizer import KellyOptimizer
        from backend_v2.layer19_capital.opportunity_allocator import OpportunityAllocator
        from backend_v2.layer19_capital.scanner_budget import ScannerBudget
        from backend_v2.layer19_capital.capital_competition import CapitalCompetition
        from backend_v2.storage.capital_repository import CapitalRepository

        # ---- B5: ONE canonical EVRepository and EVEngine ----
        # Reuses the canonical pair already constructed by _bootstrap_ev (which
        # runs before the layer5 pipeline wiring). Constructed at most once.
        self._bootstrap_ev()

        # ---- Build Layer 19 components with canonical EVEngine ----
        repository = CapitalRepository()
        allocator = CapitalAllocator()
        optimizer = KellyOptimizer()
        budgeter = ScannerBudget()
        # Inject canonical EVEngine into OpportunityAllocator
        opportunity_allocator = OpportunityAllocator(ev_engine=self._canonical_ev_engine)
        summary = CapitalSummary()
        validator = CapitalValidator()
        # Inject canonical EVEngine and Competition into CapitalEngine
        competition = CapitalCompetition(ev_engine=self._canonical_ev_engine)
        engine = CapitalEngine(
            allocator=allocator,
            optimizer=optimizer,
            budgeter=budgeter,
            opportunity_allocator=opportunity_allocator,
            summary=summary,
            validator=validator,
            ev_engine=self._canonical_ev_engine,
            competition=competition,
        )
        manager = CapitalManager(repository=repository, engine=engine)
        registry = CapitalRegistry(registry=self.service_registry)

        services = {
            "capital_repository": repository,
            "capital_allocator": allocator,
            "kelly_optimizer": optimizer,
            "scanner_budget": budgeter,
            "opportunity_allocator": opportunity_allocator,
            "capital_summary": summary,
            "capital_validator": validator,
            "capital_engine": engine,
            "capital_manager": manager,
            "capital_registry": registry,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer19 {name}", "READY")

        self._deferred_runtimes.append(manager)
        self.service_registry.register("_layer19_initialized", True)

    def _bootstrap_layer20(self) -> None:
        from backend_v2.layer20_market_memory.market_memory_engine import MarketMemoryEngine
        from backend_v2.layer20_market_memory.market_memory_manager import MarketMemoryManager
        from backend_v2.layer20_market_memory.market_memory_runtime import MarketMemoryRuntime
        from backend_v2.layer20_market_memory.market_memory_registry import MarketMemoryRegistry
        from backend_v2.layer20_market_memory.market_memory_validator import MarketMemoryValidator
        from backend_v2.storage.market_memory_repository import MarketMemoryRepository

        repository = MarketMemoryRepository()
        validator = MarketMemoryValidator()
        engine = MarketMemoryEngine(validator=validator)
        manager = MarketMemoryManager(repository=repository, engine=engine)
        registry = MarketMemoryRegistry(registry=self.service_registry)
        market_memory_runtime = MarketMemoryRuntime(manager=manager)

        services = {
            "market_memory_repository": repository,
            "market_memory_validator": validator,
            "market_memory_engine": engine,
            "market_memory_manager": manager,
            "market_memory_registry": registry,
            "market_memory_runtime": market_memory_runtime,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer20 {name}", "READY")
        self._deferred_runtimes.append(manager)
        self.service_registry.register("_layer20_initialized", True)

    def _bootstrap_layer21(self) -> None:
        from backend_v2.layer21_research.research_engine import ResearchEngine
        from backend_v2.layer21_research.research_manager import ResearchManager
        from backend_v2.layer21_research.research_registry import ResearchRegistry
        from backend_v2.storage.research_repository import ResearchRepository

        repository = ResearchRepository()
        engine = ResearchEngine()
        manager = ResearchManager(repository=repository, engine=engine)
        registry = ResearchRegistry(registry=self.service_registry)

        services = {
            "research_repository": repository,
            "research_engine": engine,
            "research_manager": manager,
            "research_registry": registry,
        }
        for name, svc in services.items():
            self.service_registry.register(name, svc)
            self.dependency_container.register(name, svc)
            self.health_manager.update_component(f"Layer21 {name}", "READY")
        self._deferred_runtimes.append(manager)
        self.service_registry.register("_layer21_initialized", True)

    def _bootstrap_layer22(self) -> None:
        from backend_v2.layer22_promotion.production_repository import ProductionRepository
        from backend_v2.layer22_promotion.promotion_validator import PromotionValidator
        from backend_v2.layer22_promotion.canary_evaluator import CanaryEvaluator
        from backend_v2.layer22_promotion.promotion_engine import PromotionEngine
        from backend_v2.layer22_promotion.promotion_manager import PromotionManager
        from backend_v2.layer22_promotion.promotion_runtime import PromotionRuntime
        from backend_v2.layer22_promotion.promotion_registry import register_all as PromotionRegistry

        production_repository = ProductionRepository()
        promotion_validator = PromotionValidator(production_repository)
        canary = CanaryEvaluator(production_repository)
        promotion_engine = PromotionEngine(promotion_validator, canary)
        event_bus = self.service_registry.get("event_bus")
        promotion_manager = PromotionManager(production_repository, event_bus, promotion_engine, promotion_validator, canary)
        promotion_runtime = PromotionRuntime(event_bus, promotion_manager)

        PromotionRegistry(self.service_registry, self.dependency_container,
                          production_repository, promotion_validator, promotion_engine,
                          promotion_manager, promotion_runtime)

        try:
            promotion_runtime.start()
        except Exception:
            logger.exception("Failed to start promotion runtime")

        self.service_registry.register("_layer22_initialized", True)

    def _bootstrap_layer23(self) -> None:
        from backend_v2.layer23_monitoring.monitoring_engine import MonitoringEngine
        from backend_v2.layer23_monitoring.monitoring_manager import MonitoringManager
        from backend_v2.layer23_monitoring.monitoring_runtime import MonitoringRuntime
        from backend_v2.layer23_monitoring.monitoring_registry import register_all as MonitoringRegistry
        from backend_v2.storage.monitoring_repository import MonitoringRepository

        monitoring_repo = MonitoringRepository()
        monitoring_engine = MonitoringEngine()
        event_bus = self.service_registry.get("event_bus")
        monitoring_manager = MonitoringManager(monitoring_engine, monitoring_repo, event_bus)
        monitoring_runtime = MonitoringRuntime(event_bus, monitoring_manager)

        MonitoringRegistry(self.service_registry, self.dependency_container,
                           monitoring_engine, monitoring_manager, monitoring_runtime, monitoring_repo)

        try:
            monitoring_runtime.start()
        except Exception:
            logger.exception("Failed to start monitoring runtime")

        self.service_registry.register("_layer23_initialized", True)

    # ------------------------------------------------------------------
    # Wiring methods (Layer5 -> Layers 6/7/9)
    # ------------------------------------------------------------------
    def _wire_layer5_pipeline(self) -> None:
        """Wire Layer 5 ScannerManager to downstream engines."""
        from backend_v2.layer5_scanners.scanner_manager import ScannerManager

        scanner_registry = self.service_registry.get("scanner_registry")
        candidate_ranker = self.service_registry.get("candidate_ranker")
        scanner_enhancer = self.service_registry.get("scanner_enhancer")
        probability_engine = self.service_registry.get("probability_engine")
        signal_engine = self.service_registry.get("signal_engine")
        execution_engine = self.service_registry.get("execution_engine")

        if any(x is None for x in (scanner_registry, candidate_ranker, scanner_enhancer,
                                   probability_engine, signal_engine, execution_engine)):
            raise RuntimeError("Cannot wire Layer5: missing required engines")

        scanner_manager = ScannerManager(
            registry=scanner_registry,
            ranker=candidate_ranker,
            enhancer=scanner_enhancer,
        )
        self.service_registry.register("scanner_manager", scanner_manager, overwrite=True)
        self.dependency_container.register("scanner_manager", scanner_manager, overwrite=True)

        # Create ScannerRuntime
        from backend_v2.layer5_scanners.scanner_runtime import ScannerRuntime
        scanner_runtime = ScannerRuntime(manager=scanner_manager)
        self.service_registry.register("scanner_runtime", scanner_runtime, overwrite=True)
        self.dependency_container.register("scanner_runtime", scanner_runtime, overwrite=True)
        scanner_runtime.initialize()

        # Initialize Layer6 runtime (ProbabilityManager, ProbabilityRuntime)
        from backend_v2.layer6_probability.probability_manager import ProbabilityManager
        from backend_v2.layer6_probability.probability_runtime import ProbabilityRuntime
        prob_manager = self.dependency_container.resolve("probability_manager")
        if prob_manager is None:
            prob_manager = ProbabilityManager(probability_engine=probability_engine)
            self.dependency_container.register("probability_manager", prob_manager)
            self.service_registry.register("probability_manager", prob_manager)
        prob_runtime = self.dependency_container.resolve("probability_runtime")
        if prob_runtime is None:
            prob_runtime = ProbabilityRuntime(manager=prob_manager, probability_engine=probability_engine)
            self.dependency_container.register("probability_runtime", prob_runtime)
            self.service_registry.register("probability_runtime", prob_runtime)
        prob_runtime.initialize()

        # ---- B5: Inject canonical EVEngine into SignalRuntime and SignalManager ----
        # Retrieve canonical EVEngine from service registry
        ev_engine = self.service_registry.get("ev_engine")
        if ev_engine is None:
            logger.error("EVEngine not registered; SignalRuntime will not receive EV engine")

        # Initialize Layer7 runtime with EVEngine
        from backend_v2.layer7_signals.signal_manager import SignalManager
        from backend_v2.layer7_signals.signal_runtime import SignalRuntime
        signal_manager = self.dependency_container.resolve("signal_manager")
        if signal_manager is None:
            signal_manager = SignalManager(signal_engine=signal_engine, ev_engine=ev_engine)
            self.dependency_container.register("signal_manager", signal_manager)
            self.service_registry.register("signal_manager", signal_manager)
        signal_runtime = self.dependency_container.resolve("signal_runtime")
        if signal_runtime is None:
            signal_runtime = SignalRuntime(
                signal_engine=signal_engine,
                manager=signal_manager,
                ev_engine=ev_engine,
            )
            self.dependency_container.register("signal_runtime", signal_runtime)
            self.service_registry.register("signal_runtime", signal_runtime)
        signal_runtime.initialize()

        # Initialize Layer8 risk manager
        from backend_v2.layer8_risk.risk_manager import RiskManager
        risk_engine = self.service_registry.get("risk_engine")
        risk_manager = self.dependency_container.resolve("risk_manager")
        if risk_manager is None:
            risk_manager = RiskManager(risk_engine=risk_engine)
            self.dependency_container.register("risk_manager", risk_manager)
            self.service_registry.register("risk_manager", risk_manager)

        # Initialize Layer9 runtime
        from backend_v2.layer9_execution.execution_runtime import ExecutionRuntime
        execution_manager = self.service_registry.get("execution_manager")
        if execution_manager is not None:
            exec_runtime = self.dependency_container.resolve("execution_runtime")
            if exec_runtime is None:
                exec_runtime = ExecutionRuntime(manager=execution_manager)
                self.dependency_container.register("execution_runtime", exec_runtime)
                self.service_registry.register("execution_runtime", exec_runtime)
            exec_runtime.initialize()

        self.service_registry.register("_layer5_initialized", True)

    def _collect_bootstrap_result(self) -> dict[str, Any]:
        result = {}
        for layer in ["layer0", "layer1", "layer2", "layer3", "layer4", "layer5",
                      "layer6", "layer7", "layer8", "layer9", "layer10", "layer11",
                      "layer12", "layer13", "layer14", "layer15", "layer16", "layer17",
                      "layer18", "layer19", "layer20", "layer21", "layer22", "layer23"]:
            status = "READY" if self.service_registry.get(f"_{layer}_initialized") else "NOT_STARTED"
            result[layer] = {"status": status, "initialized": status == "READY"}
        return result

    # ------------------------------------------------------------------
    # Shutdown methods (for rollback)
    # ------------------------------------------------------------------
    def _shutdown_layer1(self) -> None:
        for name in ["market_feed", "subscription_manager", "market_snapshot_service", "market_status_service"]:
            svc = self.service_registry.get(name)
            if svc and hasattr(svc, "stop"):
                try:
                    svc.stop()
                except Exception:
                    logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1540 function=<module>")
    def _shutdown_layer2(self) -> None:
        for name in ["scheduler", "heartbeat", "runtime_manager"]:
            svc = self.service_registry.get(name)
            if svc and hasattr(svc, "stop"):
                try:
                    svc.stop()
                except Exception:
                    logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1548 function=<module>")
    def _shutdown_layer3(self) -> None:
        for name in ["intraday_runtime", "insights_runtime"]:
            svc = self.service_registry.get(name)
            if svc and hasattr(svc, "stop"):
                try:
                    svc.stop()
                except Exception:
                    logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1556 function=<module>")
    def _shutdown_layer4(self) -> None:
        svc = self.service_registry.get("feature_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1563 function=<module>")
    def _shutdown_layer5(self) -> None:
        svc = self.service_registry.get("scanner_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1570 function=<module>")
    def _shutdown_layer6(self) -> None:
        svc = self.service_registry.get("probability_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1577 function=<module>")
    def _shutdown_layer7(self) -> None:
        svc = self.service_registry.get("signal_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1584 function=<module>")
    def _shutdown_layer8(self) -> None:
        svc = self.service_registry.get("risk_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1591 function=<module>")
    def _shutdown_layer9(self) -> None:
        svc = self.service_registry.get("execution_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1598 function=<module>")
    def _shutdown_layer10(self) -> None:
        svc = self.service_registry.get("outcome_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1605 function=<module>")
    def _shutdown_layer11(self) -> None:
        svc = self.service_registry.get("analytics_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1612 function=<module>")
    def _shutdown_layer12(self) -> None:
        svc = self.service_registry.get("pattern_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1619 function=<module>")
    def _shutdown_layer13(self) -> None:
        svc = self.service_registry.get("library_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1626 function=<module>")
    def _shutdown_layer14(self) -> None:
        svc = self.service_registry.get("learning_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1633 function=<module>")
    def _shutdown_layer15(self) -> None:
        svc = self.service_registry.get("governance_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1640 function=<module>")
    def _shutdown_layer16(self) -> None:
        svc = self.service_registry.get("explanation_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1647 function=<module>")
    def _shutdown_layer17(self) -> None:
        svc = self.service_registry.get("strategy_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1654 function=<module>")
    def _shutdown_layer18(self) -> None:
        svc = self.service_registry.get("portfolio_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1661 function=<module>")
    def _shutdown_layer19(self) -> None:
        svc = self.service_registry.get("capital_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1668 function=<module>")
    def _shutdown_layer20(self) -> None:
        svc = self.service_registry.get("market_memory_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1675 function=<module>")
    def _shutdown_layer21(self) -> None:
        svc = self.service_registry.get("research_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1682 function=<module>")
    def _shutdown_layer22(self) -> None:
        svc = self.service_registry.get("promotion_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1689 function=<module>")
    def _shutdown_layer23(self) -> None:
        svc = self.service_registry.get("monitoring_manager")
        if svc and hasattr(svc, "stop"):
            try:
                svc.stop()
            except Exception:
                logger.exception("P3-1: suppressed exception in lifecycle.B9_2_14R_pre_patch_20260812_190021.py:1696 function=<module>")

    # ------------------------------------------------------------------
    # Public lifecycle methods
    # ------------------------------------------------------------------
    def set_event_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        from backend_v2.core.event_bus import event_bus
        event_bus.set_loop(loop)
        if self.health_manager:
            self.health_manager.update_component("Layer1 EventBus", {"status": "RUNNING", "loop": loop.__class__.__name__})

    def get_or_initialize_layer1(self) -> dict:
        if self.service_registry and self.service_registry.has("_layer1_initialized"):
            return {"status": "READY", "initialized": True}
        try:
            self._bootstrap_layer1()
            self.health_manager.update_component("layer1", {"status": "READY", "services": 7})
            return {"status": "READY", "initialized": True}
        except Exception as exc:
            logger.error(f"Layer1 initialization failed: {exc}")
            self.health_manager.update_component("layer1", {"status": "FAILED", "error": str(exc)})
            return {"status": "FAILED", "error": str(exc)}

    async def shutdown(self) -> None:
        logger.info("Lifecycle shutdown requested")
        shutdown_order = [
            ("layer23", self._shutdown_layer23),
            ("layer22", self._shutdown_layer22),
            ("layer21", self._shutdown_layer21),
            ("layer20", self._shutdown_layer20),
            ("layer19", self._shutdown_layer19),
            ("layer18", self._shutdown_layer18),
            ("layer17", self._shutdown_layer17),
            ("layer16", self._shutdown_layer16),
            ("layer15", self._shutdown_layer15),
            ("layer14", self._shutdown_layer14),
            ("layer13", self._shutdown_layer13),
            ("layer12", self._shutdown_layer12),
            ("layer11", self._shutdown_layer11),
            ("layer10", self._shutdown_layer10),
            ("layer9", self._shutdown_layer9),
            ("layer8", self._shutdown_layer8),
            ("layer7", self._shutdown_layer7),
            ("layer6", self._shutdown_layer6),
            ("layer5", self._shutdown_layer5),
            ("layer4", self._shutdown_layer4),
            ("layer3", self._shutdown_layer3),
            ("layer2", self._shutdown_layer2),
            ("layer1", self._shutdown_layer1),
            ("layer0", lambda: None),
        ]
        for name, shutdown_func in shutdown_order:
            try:
                shutdown_func()
                logger.info(f"Shutdown {name} completed")
            except Exception:
                logger.exception(f"Error shutting down {name}")

        self._stop_deferred_runtimes()

        event_bus = self.service_registry.get("event_bus")
        if event_bus:
            try:
                await event_bus.shutdown()
            except Exception:
                logger.exception("EventBus shutdown failed")

        self.service_registry.clear()
        self.dependency_container.clear()
        self._deferred_runtimes = []
        LifecycleManager._bootstrapped = False
        LifecycleManager._bootstrap_complete = False

    def is_live_trading_mode(self) -> bool:
        return is_live_trading()

    def get_runtime_mode_name(self) -> str:
        return get_runtime_mode()

    def runtime_mode_report(self) -> dict:
        return runtime_mode_metadata()