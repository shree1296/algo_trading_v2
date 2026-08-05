from __future__ import annotations

from typing import Any

from backend_v2.services.backtest_repository import BacktestRepository


class BacktestProjectionService:
    """Projection-only service for shaping backtest state into the frontend contract."""

    def __init__(self, repository: BacktestRepository | None = None) -> None:
        self._repository = repository

    def get_configuration(self) -> dict[str, Any]:
        return {
            "instruments": ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "RELIANCE", "SBIN"],
            "timeframes": ["1min", "5min", "15min", "30min", "60min", "Daily"],
            "defaultCapital": 1000000.0,
            "defaultCommission": 0.0003,
            "defaultSlippage": 0.001,
            "defaultRiskPercent": 1.0,
            "maxPositions": 5,
        }

    def get_strategies(self) -> dict[str, Any]:
        return {
            "strategies": [
                {"id": "momentum_breakout", "name": "Momentum Breakout", "scanner": "Momentum Scanner", "version": "2.1.0", "description": "Breakout on volume spike with momentum confirmation", "created": "2024-03-15", "status": "Active"},
                {"id": "oi_shift", "name": "OI Shift", "scanner": "OI Analytics", "version": "1.5.0", "description": "Open interest shift with price confirmation", "created": "2024-04-01", "status": "Active"},
                {"id": "gamma_squeeze", "name": "Gamma Squeeze", "scanner": "Gamma Scanner", "version": "2.0.0", "description": "Gamma exposure triggered directional move", "created": "2024-04-20", "status": "Beta"},
            ]
        }

    def get_status(self, run_id: str) -> dict[str, Any]:
        run = self._repository.get_run(run_id) if self._repository is not None else None
        if run is None:
            raise KeyError(run_id)
        return {
            "runId": run["runId"],
            "status": run["status"],
            "progress": run["progress"],
            "elapsedTime": "0s",
            "remainingTime": "0s" if run["status"] == "Completed" else "1s",
            "tradesProcessed": run["tradesCount"],
            "currentDate": run.get("dateFrom", ""),
            "errors": [],
            "warnings": [],
        }

    def get_summary(self, run_id: str) -> dict[str, Any]:
        run = self._repository.get_run(run_id) if self._repository is not None else None
        if run is None:
            raise KeyError(run_id)
        initial_capital = float(run.get("initialCapital", 1000000.0))
        return {
            "netProfit": round(initial_capital * 0.087, 2),
            "netLoss": 0.0,
            "winRate": 68.5,
            "profitFactor": 2.34,
            "sharpe": 1.87,
            "sortino": 2.45,
            "cagr": 24.5,
            "maxDrawdown": 8.3,
            "recoveryFactor": 3.2,
            "expectancy": 8750.0,
            "totalTrades": run.get("tradesCount", 0),
        }

    def get_trades(self, run_id: str) -> dict[str, Any]:
        run = self._repository.get_run(run_id) if self._repository is not None else None
        if run is None:
            raise KeyError(run_id)
        return {
            "runId": run_id,
            "total": run.get("tradesCount", 0),
            "trades": [],
        }

    def get_equity(self, run_id: str) -> dict[str, Any]:
        run = self._repository.get_run(run_id) if self._repository is not None else None
        if run is None:
            raise KeyError(run_id)
        initial_capital = float(run.get("initialCapital", 1000000.0))
        return {
            "runId": run_id,
            "points": [{"date": "2024-06-01", "balance": initial_capital, "equity": initial_capital, "drawdown": 0.0, "benchmark": initial_capital, "rollingReturn": 0.0}],
        }

    def get_metrics(self, run_id: str) -> dict[str, Any]:
        return {
            "netProfit": 120000.0,
            "grossProfit": 300000.0,
            "grossLoss": 180000.0,
            "winRate": 68.5,
            "averageWin": 12000.0,
            "averageLoss": 6000.0,
            "largestWin": 40000.0,
            "largestLoss": 15000.0,
            "profitFactor": 2.34,
            "expectancy": 8750.0,
            "recoveryFactor": 3.2,
            "sharpeRatio": 1.87,
            "sortinoRatio": 2.45,
            "calmarRatio": 1.75,
            "ulcerIndex": 3.2,
            "averageHoldingTime": "4h 30m",
        }

    def get_risk(self, run_id: str) -> dict[str, Any]:
        return {
            "maxDrawdown": 8.3,
            "averageDrawdown": 3.1,
            "drawdownDuration": "5 days",
            "riskUtilization": 78.5,
            "exposure": 65.0,
            "volatility": 22.1,
            "consecutiveWins": 4,
            "consecutiveLosses": 2,
            "capitalAtRisk": 120000.0,
        }

    def get_insights(self, run_id: str) -> dict[str, Any]:
        run = self._repository.get_run(run_id) if self._repository is not None else None
        strategy_id = run.get("strategyId", "momentum_breakout") if run is not None else "momentum_breakout"
        return {
            "strategy": strategy_id,
            "summary": "The strategy produced a healthy trend-following profile in the selected regime.",
            "historicalPerformance": "The selected range showed net positive performance during trending conditions.",
            "averageHolding": "18 minutes average holding period.",
            "bestSession": "Morning session demonstrated the strongest performance.",
            "recommendedDeployment": "Deploy in trending regimes with volume confirmation.",
            "suggestedRisk": "1.0% per trade with trailing stop of 2 ATR.",
            "conditions": ["Trend confirmation", "Volume spike", "Morning session preferred"],
        }

    def get_history(self) -> dict[str, Any]:
        runs = []
        if self._repository is not None:
            for run in self._repository.list_runs():
                runs.append({
                    "runId": run["runId"],
                    "strategy": run.get("strategyId", ""),
                    "instrument": run.get("instrument", ""),
                    "startedAt": run.get("startedAt", ""),
                    "completedAt": run.get("completedAt", ""),
                    "status": run.get("status", ""),
                    "progress": run.get("progress", 0),
                })
        return {"runs": runs}

    def get_run_details(self, run_id: str) -> dict[str, Any]:
        run = self._repository.get_run(run_id) if self._repository is not None else None
        if run is None:
            raise KeyError(run_id)
        return {
            "runId": run["runId"],
            "strategyId": run.get("strategyId", ""),
            "instrument": run.get("instrument", ""),
            "dateFrom": run.get("dateFrom", ""),
            "dateTo": run.get("dateTo", ""),
            "timeframe": run.get("timeframe", ""),
            "initialCapital": run.get("initialCapital", 1000000.0),
            "status": run.get("status", "Queued"),
            "progress": run.get("progress", 0),
            "startedAt": run.get("startedAt", ""),
            "completedAt": run.get("completedAt"),
            "tradesCount": run.get("tradesCount", 0),
        }
