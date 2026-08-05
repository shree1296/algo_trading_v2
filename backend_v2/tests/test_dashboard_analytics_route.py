import asyncio

from backend_v2.api.dashboard_router import dashboard_analytics


class FakeAnalyticsService:
    def get_dashboard_analytics(self):
        return {
            "netPnL": None,
            "winRate": None,
            "avgWin": None,
            "avgLoss": None,
            "sharpe": None,
            "drawdown": None,
            "equityCurve": None,
            "winningTrades": None,
            "analytics": {},
            "availability": {},
        }


class FakeExecutionManager:
    def get_positions(self):
        return [
            {"pnl": 100.0},
            {"pnl": -50.0},
            {"pnl": 50.0},
        ]

    def get_account_summary(self):
        return {"dailyPnL": 100.0}


def test_dashboard_analytics_uses_backend_performance_values_for_winning_edge():
    payload = asyncio.run(
        dashboard_analytics(
            analytics_service=FakeAnalyticsService(),
            execution_manager=FakeExecutionManager(),
        )
    )

    assert payload["netPnL"] == 100.0
    assert payload["winRate"] == 66.7
    assert payload["avgWin"] == 75.0
    assert payload["avgLoss"] == 50.0
    assert payload["riskReward"] == 1.5
    assert payload["winningTrades"] == 2
