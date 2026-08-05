from __future__ import annotations

import threading
import uuid
from datetime import datetime, timezone
from typing import Any


class BacktestRepository:
    """Lightweight in-memory repository for backtest run state."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._runs: dict[str, dict[str, Any]] = {}

    def create_run(self, request: dict[str, Any]) -> dict[str, Any]:
        run_id = f"bt_{uuid.uuid4().hex[:12]}"
        with self._lock:
            run = {
                "runId": run_id,
                "strategyId": request.get("strategyId") or request.get("strategy_id") or "momentum_breakout",
                "instrument": request.get("instrument", "NIFTY"),
                "dateFrom": request.get("dateFrom") or request.get("date_from", ""),
                "dateTo": request.get("dateTo") or request.get("date_to", ""),
                "timeframe": request.get("timeframe", "5min"),
                "initialCapital": float(request.get("initialCapital", request.get("initial_capital", 1000000.0))),
                "positionSize": float(request.get("positionSize", request.get("position_size", 1.0))),
                "commission": float(request.get("commission", 0.0003)),
                "slippage": float(request.get("slippage", 0.001)),
                "riskPercent": float(request.get("riskPercent", request.get("risk_percent", 1.0))),
                "maxPositions": int(request.get("maxPositions", request.get("max_positions", 5))),
                "status": "Queued",
                "progress": 0,
                "startedAt": datetime.now(timezone.utc).isoformat(),
                "completedAt": None,
                "tradesCount": 0,
                "request": request,
            }
            self._runs[run_id] = run
            return dict(run)

    def get_run(self, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return None
            return dict(run)

    def update_run(self, run_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            run = self._runs.get(run_id)
            if run is None:
                return None
            run.update(updates)
            return dict(run)

    def list_runs(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(run) for run in sorted(self._runs.values(), key=lambda item: item.get("startedAt", ""), reverse=True)]
