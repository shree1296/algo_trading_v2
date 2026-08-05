from __future__ import annotations

import asyncio
import inspect
import logging
from datetime import datetime
from threading import RLock
from typing import Any
from backend_v2.core.runtime_mode import is_scheduler_job_enabled, get_runtime_mode

logger = logging.getLogger(__name__)


class SchedulerRuntime:
    """Thin orchestration layer for backend_v2 scheduler jobs."""

    def __init__(self, container: Any, scheduler: Any | None = None, event_bus: Any | None = None) -> None:
        self.container = container
        self.scheduler = scheduler
        self.event_bus = event_bus
        self._registered = False
        self._lock = RLock()
        self.validation_logs: list[dict[str, Any]] = []
        self._duplicate_checks: dict[str, int] = {}

    def register_jobs(self) -> None:
        if self._registered or self.scheduler is None:
            return

        self.scheduler.register_job("market_open", self.run_market_open, depends_on=[])
        self.scheduler.register_job("prediction_cycle", self.run_prediction_cycle, depends_on=["market_open"])
        if is_scheduler_job_enabled("shadow_prediction_creation"):
            self.scheduler.register_job("shadow_prediction_creation", self.run_shadow_prediction_creation, depends_on=["prediction_cycle"])
        if is_scheduler_job_enabled("shadow_evaluation"):
            self.scheduler.register_job("shadow_evaluation", self.run_shadow_evaluation, depends_on=["shadow_prediction_creation"])
        if is_scheduler_job_enabled("shadow_learning_queue"):
            self.scheduler.register_job("shadow_learning_queue", self.run_shadow_learning_queue, depends_on=["shadow_evaluation"])
        if is_scheduler_job_enabled("shadow_daily_report"):
            self.scheduler.register_job("shadow_daily_report", self.run_shadow_daily_report, depends_on=["shadow_learning_queue"])
        if is_scheduler_job_enabled("shadow_research_queue"):
            self.scheduler.register_job("shadow_research_queue", self.run_shadow_research_queue, depends_on=["shadow_daily_report"])
        if is_scheduler_job_enabled("shadow_promotion_queue"):
            self.scheduler.register_job("shadow_promotion_queue", self.run_shadow_promotion_queue, depends_on=["shadow_research_queue"])
        if is_scheduler_job_enabled("shadow_monitoring_queue"):
            self.scheduler.register_job("shadow_monitoring_queue", self.run_shadow_monitoring_queue, depends_on=["shadow_promotion_queue"])
        self.scheduler.register_job("option_chain_refresh", self.run_option_chain_refresh, depends_on=["market_open"])
        self.scheduler.register_job("feature_refresh", self.run_feature_refresh, depends_on=["prediction_cycle"])
        self.scheduler.register_job("scanner_cycle", self.run_scanner_cycle, depends_on=["feature_refresh"])
        self.scheduler.register_job("probability_cycle", self.run_probability_cycle, depends_on=["scanner_cycle"])
        self.scheduler.register_job("signal_cycle", self.run_signal_cycle, depends_on=["probability_cycle"])
        self.scheduler.register_job("risk_cycle", self.run_risk_cycle, depends_on=["signal_cycle"])
        self.scheduler.register_job("execution_cycle", self.run_execution_cycle, depends_on=["risk_cycle"])
        self.scheduler.register_job("portfolio_refresh", self.run_portfolio_refresh, depends_on=["execution_cycle"])
        self.scheduler.register_job("capital_refresh", self.run_capital_refresh, depends_on=["portfolio_refresh"])
        self.scheduler.register_job("monitoring_refresh", self.run_monitoring_refresh, depends_on=["capital_refresh"])
        self.scheduler.register_job("market_snapshot", self.run_market_snapshot, depends_on=["monitoring_refresh"])
        self.scheduler.register_job("market_close", self.run_market_close, depends_on=["market_snapshot"])
        self.scheduler.register_job("end_of_day", self.run_end_of_day, depends_on=["market_close"])
        self._registered = True

    async def run_market_open(self) -> None:
        with self._lock:
            self._duplicate_checks["market_open"] = self._duplicate_checks.get("market_open", 0) + 1
        await self._invoke("runtime_manager", "initialize")
        await self._invoke("market_feed", "startup")
        await self._invoke("subscription_manager", "startup")
        await self._invoke("option_chain_manager", "initialize")
        await self._invoke("market_cache", "warmup")
        await self._invoke("service_monitor", "update_status", "market_open", "READY")
        await self._invoke("runtime_state", "touch")
        self._publish("MARKET_OPEN_EVENT", {"source": "scheduler"})
        self._log_validation("market_open", "completed", {"event": "MARKET_OPEN_EVENT"})

    async def run_prediction_cycle(self) -> None:
        with self._lock:
            self._duplicate_checks["prediction_cycle"] = self._duplicate_checks.get("prediction_cycle", 0) + 1
        self._ensure_dependency_order(["option_chain_manager", "feature_manager", "scanner_manager", "probability_manager", "signal_manager", "risk_manager", "execution_manager", "outcome_manager", "analytics_manager", "pattern_manager", "learning_manager", "governance_manager", "explainability_manager", "strategy_manager", "portfolio_manager", "capital_manager", "market_memory_manager", "research_manager", "promotion_manager", "monitoring_manager"])
        await self._invoke("option_chain_manager", "refresh")
        await self._invoke("feature_manager", "initialize")
        await self._invoke("scanner_manager", "initialize")
        await self._invoke("probability_manager", "initialize")
        await self._invoke("signal_manager", "initialize")
        await self._invoke("risk_manager", "initialize")
        await self._invoke("execution_manager", "initialize")
        await self._invoke("outcome_manager", "initialize")
        await self._invoke("analytics_manager", "initialize")
        await self._invoke("pattern_manager", "initialize")
        await self._invoke("learning_manager", "initialize")
        await self._invoke("governance_manager", "initialize")
        await self._invoke("explainability_manager", "initialize")
        await self._invoke("strategy_manager", "initialize")
        await self._invoke("portfolio_manager", "initialize")
        await self._invoke("capital_manager", "initialize")
        await self._invoke("market_memory_manager", "initialize")
        await self._invoke("research_manager", "initialize")
        await self._invoke("promotion_manager", "initialize")
        await self._invoke("monitoring_manager", "initialize")
        self._log_validation("prediction_cycle", "completed", {"execution_count": self._duplicate_checks["prediction_cycle"]})

    async def run_shadow_prediction_creation(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_prediction_creation"] = self._duplicate_checks.get("shadow_prediction_creation", 0) + 1
        manager = self.container.resolve("prediction_lifecycle_manager") if self.container else None
        if manager is not None and hasattr(manager, "recover"):
            manager.recover()
        self._publish("SHADOW_PREDICTION_CYCLE_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_shadow_evaluation(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_evaluation"] = self._duplicate_checks.get("shadow_evaluation", 0) + 1
        manager = self.container.resolve("prediction_lifecycle_manager") if self.container else None
        if manager is not None and hasattr(manager, "outcome_evaluator"):
            manager.outcome_evaluator.evaluate_pending_predictions(now=datetime.utcnow())
        self._publish("SHADOW_EVALUATION_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_shadow_learning_queue(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_learning_queue"] = self._duplicate_checks.get("shadow_learning_queue", 0) + 1
        self._publish("SHADOW_LEARNING_QUEUE_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_shadow_daily_report(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_daily_report"] = self._duplicate_checks.get("shadow_daily_report", 0) + 1
        report_generator = self.container.resolve("shadow_report_generator") if self.container else None
        if report_generator is not None and hasattr(report_generator, "generate_report"):
            report_generator.generate_report(trading_date=datetime.utcnow().strftime("%Y-%m-%d"))
        self._publish("SHADOW_DAILY_REPORT_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_shadow_research_queue(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_research_queue"] = self._duplicate_checks.get("shadow_research_queue", 0) + 1
        self._publish("SHADOW_RESEARCH_QUEUE_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_shadow_promotion_queue(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_promotion_queue"] = self._duplicate_checks.get("shadow_promotion_queue", 0) + 1
        self._publish("SHADOW_PROMOTION_QUEUE_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_shadow_monitoring_queue(self) -> None:
        with self._lock:
            self._duplicate_checks["shadow_monitoring_queue"] = self._duplicate_checks.get("shadow_monitoring_queue", 0) + 1
        self._publish("SHADOW_MONITORING_QUEUE_EVENT", {"source": "scheduler", "timestamp": datetime.utcnow().isoformat()})

    async def run_option_chain_refresh(self) -> None:
        await self._invoke("option_chain_manager", "refresh")

    async def run_feature_refresh(self) -> None:
        await self._invoke("feature_manager", "initialize")

    async def run_scanner_cycle(self) -> None:
        await self._invoke("scanner_manager", "initialize")

    async def run_probability_cycle(self) -> None:
        await self._invoke("probability_manager", "initialize")

    async def run_signal_cycle(self) -> None:
        await self._invoke("signal_manager", "initialize")

    async def run_risk_cycle(self) -> None:
        await self._invoke("risk_manager", "initialize")

    async def run_execution_cycle(self) -> None:
        await self._invoke("execution_manager", "initialize")

    async def run_portfolio_refresh(self) -> None:
        await self._invoke("portfolio_manager", "initialize")

    async def run_capital_refresh(self) -> None:
        await self._invoke("capital_manager", "initialize")

    async def run_monitoring_refresh(self) -> None:
        await self._invoke("monitoring_manager", "initialize")

    async def run_market_snapshot(self) -> None:
        await self._invoke("option_chain_manager", "snapshot")
        await self._invoke("portfolio_manager", "snapshot")
        await self._invoke("capital_manager", "snapshot")
        await self._invoke("market_memory_manager", "snapshot")
        await self._invoke("research_manager", "snapshot")
        await self._invoke("monitoring_manager", "snapshot")
        await self._invoke("learning_manager", "snapshot")
        self._persist_repository("portfolio_repository", "PORTFOLIO_SNAPSHOTS", {"event": "MARKET_SNAPSHOT_EVENT"})
        self._persist_repository("capital_repository", "CAPITAL_SNAPSHOTS", {"event": "MARKET_SNAPSHOT_EVENT"})
        self._persist_repository("analytics_repository", "AI_ANALYTICS", {"event": "MARKET_SNAPSHOT_EVENT"})
        self._persist_repository("monitoring_repository", "MONITORING_SNAPSHOT", {"event": "MARKET_SNAPSHOT_EVENT"})
        self._persist_repository("learning_repository", "AI_LEARNING_STATE", {"event": "MARKET_SNAPSHOT_EVENT"})
        self._persist_repository("research_repository", "RESEARCH_SUMMARIES", {"event": "MARKET_SNAPSHOT_EVENT"})
        self._persist_repository("market_memory_repository", "MARKET_MEMORY", {"event": "MARKET_SNAPSHOT_EVENT"})
        
        # ------------------------------------------------------------------
        # Persist last-known market quotes for dashboard fallback
        # ------------------------------------------------------------------
        try:
            snapshot_service = self.dependency_container.get("market_snapshot_service")
            if snapshot_service is not None:
                snapshot_service.save()
        except Exception:
            logger.exception("Failed to persist market snapshot")

        self._publish("MARKET_SNAPSHOT_EVENT", {"source": "scheduler"})
        self._log_validation("market_snapshot", "completed", {"event": "MARKET_SNAPSHOT_EVENT"})

    async def run_market_close(self) -> None:
        await self._invoke("subscription_manager", "disconnect")
        await self._invoke("market_feed", "disconnect")
        await self._invoke("outcome_manager", "update_latest", "scheduler", {"source": "scheduler"})
        await self._invoke("learning_manager", "initialize")
        await self._invoke("governance_manager", "initialize")
        await self._invoke("explainability_manager", "initialize")
        await self._invoke("research_manager", "initialize")
        await self._invoke("promotion_manager", "initialize")
        await self._invoke("monitoring_manager", "initialize")
        await self._invoke("market_memory_manager", "summarize")
        self._persist_repository("outcome_repository", "outcomes", {"event": "MARKET_CLOSE_EVENT"})
        self._publish("MARKET_CLOSE_EVENT", {"source": "scheduler"})
        self._log_validation("market_close", "completed", {"event": "MARKET_CLOSE_EVENT"})

    async def run_end_of_day(self) -> None:
        await self._invoke("learning_manager", "initialize")
        await self._invoke("research_manager", "initialize")
        await self._invoke("promotion_manager", "initialize")
        await self._invoke("monitoring_manager", "initialize")
        await self._invoke("market_memory_manager", "summarize")
        self._persist_repository("market_memory_repository", "MARKET_MEMORY", {"event": "END_OF_DAY_COMPLETED_EVENT"})
        # StorageLifecycleManager must run after learning+research+promotion+monitoring+memory summary.
        storage_lifecycle = self.container.resolve("storage_lifecycle_manager") if self.container else None
        if storage_lifecycle is not None:
            storage_lifecycle.run_daily_maintenance()
        self._publish("END_OF_DAY_COMPLETED_EVENT", {"source": "scheduler"})
        self._log_validation("end_of_day", "completed", {"event": "END_OF_DAY_COMPLETED_EVENT"})


    def _persist_repository(self, repository_name: str, namespace: str, payload: Any) -> None:
        repo = self.container.resolve(repository_name) if self.container else None
        if repo is None or not hasattr(repo, "save"):
            return
        repo.save(namespace, payload)

    def _ensure_dependency_order(self, names: list[str]) -> None:
        for name in names:
            service = self.container.resolve(name) if self.container else None
            if service is None:
                self._log_validation("prediction_cycle", "dependency_failure", {"missing": name})
                continue
            if hasattr(service, "initialize") or hasattr(service, "refresh"):
                continue
            self._log_validation("prediction_cycle", "dependency_warning", {"service": name, "note": "registered_without_initialize_or_refresh"})

    def _log_validation(self, stage: str, status: str, details: dict[str, Any]) -> None:
        with self._lock:
            self.validation_logs.append({"stage": stage, "status": status, "details": details})
            logger.info("Scheduler validation [%s] %s %s", stage, status, details)

    async def _invoke(self, name: str, method: str, *args: Any) -> None:
        service = self.container.resolve(name) if self.container else None
        if service is None:
            return
        target = getattr(service, method, None)
        if target is None:
            return
        result = target(*args)
        if inspect.isawaitable(result):
            await result

    def _publish(self, event_type: str, payload: Any) -> None:
        if self.event_bus is None:
            return
        self.event_bus.publish_threadsafe(event_type, payload)
