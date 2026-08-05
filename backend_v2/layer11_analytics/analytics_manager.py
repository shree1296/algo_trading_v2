from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger

from .accuracy_engine import AccuracyEngine
from .calibration_engine import CalibrationEngine
from .scanner_metrics import ScannerMetrics
from .statistics import StatisticsEngine
from .performance_engine import PerformanceEngine

logger = get_logger(__name__)


class AnalyticsManager:
    """Consume outcome events and publish analytics metrics.

    Layer-11 responsibility:
      - compute performance aggregates from evaluated trading outcomes
      - expose dashboard-ready payloads for Winning Edge
    """

    MAX_CACHE_SIZE = 5000

    def __init__(
        self,
        bus: Any = None,
        repository: Any = None,
        outcome_repository: Any = None,
    ) -> None:
        self.bus = bus or event_bus
        self.repository = repository
        self.outcome_repository = outcome_repository

        self._lock = RLock()
        # Transient cache (bounded to prevent unbounded growth)
        self._cache: list[dict[str, Any]] = []
        self._analytics_processed = 0

        self.accuracy_engine = AccuracyEngine()
        self.calibration_engine = CalibrationEngine()
        self.scanner_metrics = ScannerMetrics()
        self.statistics_engine = StatisticsEngine()
        self.performance_engine = PerformanceEngine()
        self._initialized = False

        logger.debug(
            "AnalyticsManager initialized (outcome_repo_id=%s)",
            id(self.outcome_repository),
        )

    def get_latest_dashboard(self) -> dict[str, Any]:
        """Return the dashboard-ready analytics contract for Winning Edge.

        Phase-3 requirement: never return placeholder zeros/empty equityCurve if
        authoritative outcomes exist. Prefer repository-persisted
        PERFORMANCE_METRICS, but if not yet persisted, compute directly from
        the authoritative outcome_repository.
        """
        # 1) If we have dashboard persistence, use it.
        if self.repository is not None:
            if hasattr(self.repository, "get_latest_dashboard"):
                persisted = self.repository.get_latest_dashboard()
                if isinstance(persisted, dict) and persisted.get("equityCurve"):
                    return persisted

            latest = self.repository.get_latest(
                getattr(self.repository, "PERFORMANCE_METRICS", "PERFORMANCE_METRICS")
            )
            if latest is not None and isinstance(latest, dict) and latest.get("equityCurve"):
                return latest

        # 2) Compute directly from authoritative outcomes (source of truth).
        evaluated_outcomes: list[dict[str, Any]] = []
        if self.outcome_repository is not None and hasattr(self.outcome_repository, "list_outcomes"):
            evaluated_outcomes = self.outcome_repository.list_outcomes()

        performance = self.performance_engine.evaluate(evaluated_outcomes)

        # 3) If we have a repository, persist the computed metrics so next calls are fast.
        if self.repository is not None:
            try:
                perf_record = {
                    "netPnL": performance.get("netPnL", 0.0),
                    "winRate": performance.get("winRate", 0.0),
                    "winningTrades": performance.get("winningTrades", 0),
                    "avgWin": performance.get("avgWin", 0.0),
                    "avgLoss": performance.get("avgLoss", 0.0),
                    "sharpe": performance.get("sharpe", 0.0),
                    "drawdown": performance.get("drawdown", 0.0),
                    "equityCurve": performance.get("equityCurve", []),
                }
                self.repository.save(
                    getattr(self.repository, "PERFORMANCE_METRICS", "PERFORMANCE_METRICS"),
                    perf_record,
                )
            except Exception:
                # Persistence is best-effort; do not break dashboard.
                logger.exception("Failed to persist performance metrics.")

        return performance

    def initialize(self) -> None:
        if self._initialized:
            return
        self.bus.subscribe("OUTCOME_RESOLVED_EVENT", self.handle_outcome)
        self._initialized = True
        logger.info("AnalyticsManager initialized and subscribed to OUTCOME_RESOLVED_EVENT.")

    def handle_outcome(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return

        with self._lock:
            # Bounded cache: prevent unbounded growth
            self._cache.append(payload)
            if len(self._cache) > self.MAX_CACHE_SIZE:
                self._cache.pop(0)

            if self.repository is not None:
                self.repository.save("AI_ANALYTICS", payload)
                self.repository.save(
                    "SCANNER_ANALYTICS",
                    {"scanner": payload.get("scanner"), "probability": payload.get("probability")},
                )
                self.repository.save("CALIBRATION_HISTORY", payload)

            # Compute sub-metrics from cache (existing engines).
            metrics = self.accuracy_engine.evaluate(self._cache)
            calibration = self.calibration_engine.evaluate(self._cache)
            scanner_metrics = self.scanner_metrics.evaluate(self._cache)
            stats = self.statistics_engine.evaluate(
                [float(item.get("probability", 0.0)) for item in self._cache]
            )

            # Phase-3 authoritative performance source.
            evaluated_outcomes: list[dict[str, Any]] = []
            if self.outcome_repository is not None and hasattr(self.outcome_repository, "list_outcomes"):
                evaluated_outcomes = self.outcome_repository.list_outcomes()
                logger.debug(
                    "Processing %d outcomes from outcome_repository",
                    len(evaluated_outcomes),
                )

            performance = self.performance_engine.evaluate(evaluated_outcomes)

            analytics_payload = {
                "performance": performance,
                "accuracy": metrics,
                "scanner": scanner_metrics,
                "statistics": stats,
                "calibration": calibration,
            }

            if self.repository is not None:
                perf_record = {
                    "netPnL": performance.get("netPnL", 0.0),
                    "winRate": performance.get("winRate", 0.0),
                    "winningTrades": performance.get("winningTrades", 0),
                    "avgWin": performance.get("avgWin", 0.0),
                    "avgLoss": performance.get("avgLoss", 0.0),
                    "sharpe": performance.get("sharpe", 0.0),
                    "drawdown": performance.get("drawdown", 0.0),
                    "equityCurve": performance.get("equityCurve", []),
                }
                self.repository.save(
                    getattr(self.repository, "PERFORMANCE_METRICS", "PERFORMANCE_METRICS"),
                    perf_record,
                )
                self.repository.save("AI_ANALYTICS", analytics_payload)

            self.bus.publish_threadsafe("ANALYTICS_UPDATED_EVENT", analytics_payload)
            self._analytics_processed += 1

    def get_runtime(self) -> dict[str, Any]:
        """Return runtime metrics for observability."""
        return {
            "cached": len(self._cache),
            "processed": self._analytics_processed,
            "initialized": self._initialized,
        }