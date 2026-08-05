"""Fix AnalyticsResponse model to make trading metrics nullable (no fabricated zeros).

This is a Phase 3 fix: replace required float fields with Optional[float] = None
so the backend can return None (data does not exist) instead of fake 0.0 values.
"""

from __future__ import annotations

import io

PATH = r"c:/Users/Romala/algo_trading_v2/backend_v2/api/models.py"

OLD = """class AnalyticsResponse(BaseModel):
    netPnL: float
    winRate: float
    avgWin: float
    avgLoss: float
    sharpe: float
    drawdown: float
    equityCurve: List[float]
    winningTrades: Optional[int] = None
    analytics: Optional[Dict[str, Any]] = None
    unavailable: Optional[Dict[str, str]] = None"""

NEW = """class AnalyticsResponse(BaseModel):
    \"\"\"Analytics payload for GET /api/v1/dashboard/analytics.

    All trading-performance metrics are nullable because they may not
    be available yet (ownership is in the portfolio/execution subsystem).
    None means \"data does not exist yet\" — NEVER render it as a value.
    The availability map explains why each metric is absent.
    \"\"\"

    netPnL: Optional[float] = None
    winRate: Optional[float] = None
    avgWin: Optional[float] = None
    avgLoss: Optional[float] = None
    sharpe: Optional[float] = None
    drawdown: Optional[float] = None
    equityCurve: Optional[List[float]] = None
    winningTrades: Optional[int] = None
    analytics: Optional[Dict[str, Any]] = None
    availability: Optional[Dict[str, Any]] = None"""


def main() -> None:
    with io.open(PATH, encoding="utf-8") as f:
        s = f.read()

    if "netPnL: Optional[float]" in s:
        print("models.py already updated — nothing to do")
        return

    if OLD not in s:
        print("ERROR: old AnalyticsResponse block not found in models.py")
        raise SystemExit(1)

    s = s.replace(OLD, NEW)

    with io.open(PATH, "w", encoding="utf-8") as f:
        f.write(s)

    print("models.py updated: AnalyticsResponse now uses Optional[float] = None")


if __name__ == "__main__":
    main()

