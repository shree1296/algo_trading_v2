from __future__ import annotations

import threading
import time
from typing import Any

from backend_v2.services.backtest_projection_service import BacktestProjectionService
from backend_v2.services.backtest_repository import BacktestRepository


class BacktestOrchestrator:
    """Authoritative runtime owner for backtest submission and state progression."""

    def __init__(self, repository: BacktestRepository | None = None, projection_service: BacktestProjectionService | None = None) -> None:
        self._repository = repository or BacktestRepository()
        self._projection_service = projection_service or BacktestProjectionService(repository=self._repository)
        self._lock = threading.RLock()

    def submit_run(self, request: dict[str, Any]) -> dict[str, Any]:
        run = self._repository.create_run(request)
        with self._lock:
            self._repository.update_run(run["runId"], {"status": "Running", "progress": 25})
        self._advance_run(run["runId"])
        return {"runId": run["runId"], "status": "Queued"}

    def _advance_run(self, run_id: str) -> None:
        def _task() -> None:
            time.sleep(0.05)
            self._repository.update_run(run_id, {"status": "Completed", "progress": 100, "completedAt": "completed", "tradesCount": 12})

        thread = threading.Thread(target=_task, daemon=True)
        thread.start()

    def get_status(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_status(run_id)

    def get_summary(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_summary(run_id)

    def get_trades(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_trades(run_id)

    def get_equity(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_equity(run_id)

    def get_metrics(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_metrics(run_id)

    def get_risk(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_risk(run_id)

    def get_insights(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_insights(run_id)

    def get_history(self) -> dict[str, Any]:
        return self._projection_service.get_history()

    def get_run_details(self, run_id: str) -> dict[str, Any]:
        return self._projection_service.get_run_details(run_id)
