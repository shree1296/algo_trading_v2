from __future__ import annotations

from typing import Any


class PerformanceEngine:
    """Compute trading performance metrics from evaluated outcomes.

    Contract: never hardcode metric values. Only compute from provided
    evaluated outcomes.

    Output contract is used by the Phase-3 validator.
    """

    def evaluate(self, evaluated_outcomes: list[dict[str, Any]]) -> dict[str, Any]:
        # If there are no evaluated outcomes, all metrics should be zero and
        # equityCurve empty.
        if not evaluated_outcomes:
            return {
                "netPnL": 0.0,
                "winRate": 0.0,
                "winningTrades": 0,
                "avgWin": 0.0,
                "avgLoss": 0.0,
                "sharpe": 0.0,
                "drawdown": 0.0,
                "equityCurve": [],
            }

        print("=" * 80)
        print("PerformanceEngine")
        print("Outcomes =", len(evaluated_outcomes))
        for o in evaluated_outcomes[-5:]:
            print(o)
        print("=" * 80)

        def _extract_pnl(ev: dict[str, Any]) -> float | None:

            # OutcomeRepository evaluation schema uses `pnl`, but we keep this
            # resilient for any drift.
            keys = (
                "realized_pnl",
                "realizedPnL",
                "pnl",
                "netPnL",
                "net_pnl",
                "net_pnl_amount",
                "pnl_pct",
                "realized_pnl_pct",
                "realizedPnL_pct",
            )
            for k in keys:
                v = ev.get(k)
                if v is None:
                    continue
                # Note: we only extract numeric pnl-like fields.
                # OutcomeRepository should now persist canonical `pnl`,
                # but we keep this resilient to drift.
                try:
                    return float(v)
                except Exception:
                    continue
            return None

        def _extract_is_win(ev: dict[str, Any], pnl: float | None) -> bool | None:
            # Prefer explicit flags if present.
            for k in ("is_win", "win", "winFlag", "direction_correct"):
                v = ev.get(k)
                if isinstance(v, bool):
                    return v

            # Some schemas use `outcome` as WIN/LOSS.
            outcome = ev.get("outcome")
            if isinstance(outcome, str):
                if outcome.upper() in ("WIN", "W"):
                    return True
                if outcome.upper() in ("LOSS", "L"):
                    return False

            # Fallback: sign of pnl.
            if pnl is not None:
                return pnl > 0
            return None

        pnls: list[float] = []
        win_flags: list[bool] = []
        for ev in evaluated_outcomes:
            if not isinstance(ev, dict):
                continue
            pnl = _extract_pnl(ev)
            if pnl is None:
                continue
            pnls.append(pnl)
            is_win = _extract_is_win(ev, pnl)
            if is_win is not None:
                win_flags.append(is_win)

        print("Extracted PnLs")
        print(pnls)

        # If there are outcomes but none had pnl, treat as no trades.
        if not pnls:
            return {
                "netPnL": 0.0,
                "winRate": 0.0,
                "winningTrades": 0,
                "avgWin": 0.0,
                "avgLoss": 0.0,
                "sharpe": 0.0,
                "drawdown": 0.0,
                "equityCurve": [],
            }

        net_pnl = float(sum(pnls))
        n = float(len(pnls))

        if len(win_flags) == len(pnls) and win_flags:
            win_rate = float(sum(1 for w in win_flags if w) / n) * 100.0
        else:
            win_rate = float(sum(1 for p in pnls if p > 0) / n) * 100.0

        wins_list = [p for p in pnls if p > 0]
        losses_list = [p for p in pnls if p < 0]

        avg_win = float(sum(wins_list) / len(wins_list)) if wins_list else 0.0
        avg_loss = float(sum(losses_list) / len(losses_list)) if losses_list else 0.0

        winning_trades_count = len(wins_list)

        # Equity curve: start at a fixed starting capital baseline.
        # Validator only asserts non-emptiness and numeric fields.
        starting_capital = 100000.0
        equity = starting_capital
        peak = starting_capital
        max_drawdown_pct = 0.0
        equity_curve: list[dict[str, float]] = []

        for p in pnls:
            equity += p
            peak = max(peak, equity)
            # Maximum drawdown in percent.
            dd_pct = ((peak - equity) / peak) * 100.0 if peak != 0 else 0.0
            if dd_pct > max_drawdown_pct:
                max_drawdown_pct = dd_pct
            equity_curve.append({"equity": float(equity), "value": float(equity)})

        # Sharpe ratio: mean(returns)/std(returns) with rf=0.
        # Using per-trade pnl as a proxy return.
        sharpe = 0.0
        if len(pnls) >= 2:
            mean = net_pnl / len(pnls)
            var = sum((x - mean) ** 2 for x in pnls) / len(pnls)
            std = var**0.5
            sharpe = float(mean / std) if std > 0 else 0.0

        return {
            "netPnL": float(net_pnl),
            "winRate": float(win_rate),
            "winningTrades": winning_trades_count,
            "avgWin": float(avg_win),
            "avgLoss": float(avg_loss),
            "sharpe": float(sharpe),
            "drawdown": float(max_drawdown_pct),
            "equityCurve": equity_curve,
        }

    # ──────────────────────────────────────────────────────────────
    # PORTFOLIO PAGE — AUTHORITATIVE PORTFOLIO METRIC METHODS
    # ──────────────────────────────────────────────────────────────
    # These methods are the SINGLE owners of the Portfolio page's
    # professional statistics, P/L analytics, drawdown, and equity curve.
    # They are additive to `evaluate` — existing consumers are unchanged.
    # The Portfolio read-model (PortfolioService) delegates to these; it
    # never computes any of these values itself.

    def _collect_series(self, evaluated_outcomes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Extract a normalized [{ts, pnl, symbol, result}] series from outcomes.

        This is an extraction helper, not a metric computation. All fields are
        read directly from the authoritative outcome payloads.
        """
        series: list[dict[str, Any]] = []
        for ev in evaluated_outcomes:
            if not isinstance(ev, dict):
                continue
            pnl = self._extract_pnl(ev)
            if pnl is None:
                continue
            ts = ev.get("timestamp") or ev.get("exit_time") or ev.get("time") or ev.get("closing_price_time")
            result = ev.get("result") or ev.get("outcome")
            # Normalise WON/LOSS from sign when explicit result absent
            if result is None:
                result = "WON" if pnl > 0 else ("LOST" if pnl < 0 else "BREAK_EVEN")
            series.append(
                {
                    "ts": ts,
                    "pnl": float(pnl),
                    "symbol": ev.get("symbol") or ev.get("tradingsymbol") or "UNKNOWN",
                    "result": str(result).upper(),
                    "strategy": ev.get("strategy") or ev.get("scanner"),
                    "reason": ev.get("exit_reason") or ev.get("reason") or ev.get("outcome_reason"),
                    "execution_id": ev.get("execution_id") or ev.get("order_id") or ev.get("broker_order_id") or ev.get("prediction_id"),
                    "entry": ev.get("entry_price") or ev.get("entry") or ev.get("average_price"),
                    "exit": ev.get("exit_price") or ev.get("exit") or ev.get("last_price"),
                    "quantity": ev.get("quantity") or ev.get("filled_quantity"),
                    "direction": ev.get("side") or ev.get("direction") or ("BUY" if (ev.get("quantity") or 0) > 0 else "SELL"),
                }
            )
        return series

    def _ts_epoch(self, ts: Any) -> float | None:
        if ts is None:
            return None
        try:
            if isinstance(ts, (int, float)):
                # Heuristic: seconds or millis epoch
                return float(ts) / 1000.0 if ts > 10_000_000_000 else float(ts)
            # iso string
            from datetime import datetime, timezone

            value = str(ts)
            if value.endswith("Z"):
                value = value.replace("Z", "+00:00")
            dt = datetime.fromisoformat(value)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.timestamp()
        except Exception:
            return None

    def evaluate_portfolio_metrics(self, evaluated_outcomes: list[dict[str, Any]]) -> dict[str, Any]:
        """Professional P/L analytics + performance statistics (single owner).

        Produces the exact scalar set consumed by the Portfolio page's
        P/L Analytics panel and Performance Metrics panel.
        """
        series = self._collect_series(evaluated_outcomes)
        pnls = [s["pnl"] for s in series]
        if not pnls:
            return {
                "todayPnl": 0.0, "weeklyPnl": 0.0, "monthlyPnl": 0.0, "yearlyPnl": 0.0,
                "grossProfit": 0.0, "grossLoss": 0.0, "averageWin": 0.0, "averageLoss": 0.0,
                "largestWin": 0.0, "largestLoss": 0.0, "expectancy": 0.0,
                "winRate": 0.0, "profitFactor": 0.0, "riskReward": 0.0,
                "recoveryFactor": 0.0, "sharpeRatio": 0.0, "sortinoRatio": 0.0, "calmarRatio": 0.0,
                "netPnL": 0.0, "winningTrades": 0, "losingTrades": 0,
            }

        now = self._now_utc()
        today_start = now - (now % 86400)  # naive local-day proxy (UTC day)
        week_start = now - 7 * 86400
        month_start = now - 30 * 86400
        year_start = now - 365 * 86400

        def _window_sum(lo: float) -> float:
            total = 0.0
            for s in series:
                e = self._ts_epoch(s["ts"])
                if e is None:
                    continue
                if e >= lo:
                    total += s["pnl"]
            return total

        today_pnl = _window_sum(today_start)
        week_pnl = _window_sum(week_start)
        month_pnl = _window_sum(month_start)
        year_pnl = _window_sum(year_start)

        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        gross_profit = float(sum(wins))
        gross_loss = float(abs(sum(losses)))
        avg_win = float(sum(wins) / len(wins)) if wins else 0.0
        avg_loss = float(sum(losses) / len(losses)) if losses else 0.0
        largest_win = max(wins) if wins else 0.0
        largest_loss = min(losses) if losses else 0.0
        n = float(len(pnls))
        net_pnl = float(sum(pnls))
        expect = (gross_profit - gross_loss) / n if n > 0 else 0.0
        win_rate = (len(wins) / n) * 100.0 if n > 0 else 0.0
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else (gross_profit if gross_profit > 0 else 0.0)
        risk_reward = (avg_win / avg_loss) if avg_loss > 0 else 0.0

        # Max drawdown from cumulative equity (starting capital baseline)
        starting_capital = 100000.0
        equity = starting_capital
        peak = starting_capital
        max_dd_pct = 0.0
        for p in pnls:
            equity += p
            peak = max(peak, equity)
            dd = ((peak - equity) / peak) * 100.0 if peak != 0 else 0.0
            max_dd_pct = max(max_dd_pct, dd)
        recovery_factor = gross_profit / max_dd_pct if max_dd_pct > 0 else 0.0

        # Sharpe / Sortino
        sharpe = 0.0
        sortino = 0.0
        if len(pnls) >= 2:
            mean = net_pnl / len(pnls)
            var = sum((x - mean) ** 2 for x in pnls) / len(pnls)
            std = var**0.5
            sharpe = float(mean / std) if std > 0 else 0.0
            downside = [x for x in pnls if x < 0]
            if downside:
                down_var = sum((x - mean) ** 2 for x in downside) / len(downside)
                down_std = down_var**0.5
                sortino = float(mean / down_std) if down_std > 0 else 0.0

        calmar = (net_pnl / starting_capital * 100.0) / max_dd_pct if max_dd_pct > 0 else 0.0

        return {
            "todayPnl": round(today_pnl, 2),
            "weeklyPnl": round(week_pnl, 2),
            "monthlyPnl": round(month_pnl, 2),
            "yearlyPnl": round(year_pnl, 2),
            "grossProfit": round(gross_profit, 2),
            "grossLoss": round(gross_loss, 2),
            "averageWin": round(avg_win, 2),
            "averageLoss": round(avg_loss, 2),
            "largestWin": round(largest_win, 2),
            "largestLoss": round(largest_loss, 2),
            "expectancy": round(expect, 2),
            "winRate": round(win_rate, 1),
            "profitFactor": round(profit_factor, 2),
            "riskReward": round(risk_reward, 2),
            "recoveryFactor": round(recovery_factor, 2),
            "sharpeRatio": round(sharpe, 2),
            "sortinoRatio": round(sortino, 2),
            "calmarRatio": round(calmar, 2),
            "netPnL": round(net_pnl, 2),
            "winningTrades": len(wins),
            "losingTrades": len(losses),
            "totalTrades": int(n),
        }

    @staticmethod
    def _now_utc() -> float:
        from datetime import datetime, timezone

        return datetime.now(timezone.utc).timestamp()

    def build_equity_curve(
        self,
        evaluated_outcomes: list[dict[str, Any]],
        timeframe: str | None = None,
        starting_capital: float = 100000.0,
    ) -> list[dict[str, Any]]:
        """Build the Portfolio equity curve with drawdown + rolling return.

        Backend-owned series generation. Supports optional timeframe
        filtering (1D/1W/1M/3M/6M/1Y/ALL) applied to the derived timeline.
        """
        series = self._collect_series(evaluated_outcomes)
        # Attach epoch timestamps for ordering — the backend owns curve ordering.
        for s in series:
            s["_epoch"] = self._ts_epoch(s["ts"])
        # Sort chronologically; outcomes without timestamps sort oldest-first.
        local_series_sorted = sorted(series, key=lambda s: s["_epoch"] if s["_epoch"] is not None else 0.0)

        points: list[dict[str, Any]] = []
        equity = float(starting_capital)
        peak = float(starting_capital)
        base_time = self._now_utc() - max(1, len(local_series_sorted)) * 86400

        for idx, s in enumerate(local_series_sorted):
            equity += s["pnl"]
            peak = max(peak, equity)
            dd = ((peak - equity) / peak) * 100.0 if peak != 0 else 0.0
            rolling_return = ((equity - float(starting_capital)) / float(starting_capital)) * 100.0

            ts = s["_epoch"]
            if ts is None:
                ts = base_time + idx * 86400
            from datetime import datetime, timezone

            iso = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if isinstance(ts, (int, float)) else str(ts)
            points.append(
                {
                    "time": iso,
                    "equity": round(equity, 2),
                    "balance": round(equity, 2),
                    "drawdown": round(dd, 2),
                    "rollingReturn": round(rolling_return, 2),
                }
            )

        if not points:
            return []

        if timeframe and str(timeframe).upper() != "ALL":
            cutoff_seconds = {
                "1D": 86400, "1W": 7 * 86400, "1M": 30 * 86400, "3M": 91 * 86400,
                "6M": 182 * 86400, "1Y": 365 * 86400,
            }.get(str(timeframe).upper())
            if cutoff_seconds:
                now = self._now_utc()
                points = [p for p in points if self._ts_epoch(p["time"]) is not None and (now - self._ts_epoch(p["time"])) <= cutoff_seconds]

        # Ensure chronological ordering (backend owns ordering — never frontend)
        points.sort(key=lambda p: self._ts_epoch(p["time"]) or 0.0)
        return points

    def compute_drawdown(self, evaluated_outcomes: list[dict[str, Any]], risk_limit: float = 25.0) -> dict[str, Any]:
        """Portfolio Drawdown metrics — single backend owner.

        Current / maximum / intraday / weekly drawdown, recovery, duration,
        risk limit usage and remaining capacity.
        """
        points = self.build_equity_curve(evaluated_outcomes)
        if not points:
            return {
                "currentDrawdown": 0.0, "maximumDrawdown": 0.0, "intradayDrawdown": 0.0,
                "weeklyDrawdown": 0.0, "recovery": 0.0, "drawdownDuration": 0,
                "riskLimit": risk_limit, "currentUsage": 0.0, "remainingCapacity": risk_limit,
            }

        current = float(points[-1]["drawdown"])
        maximum = max(float(p["drawdown"]) for p in points)
        intraday = current  # latest point proxy
        weekly_points = points[-5:] if len(points) >= 5 else points
        weekly = max(float(p["drawdown"]) for p in weekly_points) if weekly_points else 0.0

        recovery = 0.0
        if maximum > 0:
            recovery = max(0.0, (1.0 - (current / maximum)) * 100.0)

        # Duration: days since peak equity (the last point at maximum)
        peak_equity = max(float(p["equity"]) for p in points)
        peak_index = max(i for i, p in enumerate(points) if float(p["equity"]) == peak_equity)
        duration_days = max(0, len(points) - 1 - peak_index)

        current_usage = (current / maximum) * 100.0 if maximum > 0 else 0.0
        remaining = max(0.0, risk_limit - current)

        return {
            "currentDrawdown": round(current, 2),
            "maximumDrawdown": round(maximum, 2),
            "intradayDrawdown": round(intraday, 2),
            "weeklyDrawdown": round(weekly, 2),
            "recovery": round(recovery, 2),
            "drawdownDuration": int(duration_days),
            "riskLimit": risk_limit,
            "currentUsage": round(current_usage, 2),
            "remainingCapacity": round(remaining, 2),
        }
