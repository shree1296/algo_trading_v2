"""ShadowDashboardService — single source for /shadow/dashboard data.

Encapsulates PredictionRepository access, state aggregation, accuracy
calculation, and strategy leaderboard construction so the router stays thin.

The router only calls:
    shadow_dashboard_service.get_dashboard()

This service is intentionally stateless (no start()/stop() lifecycle) because
it does not subscribe to EventBus, own background threads, or maintain
continuous caches. It queries the repository on-demand.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from backend_v2.core.runtime_observability import service_registry_snapshot
from backend_v2.storage.prediction_repository import PredictionRepository

logger = logging.getLogger(__name__)


class ShadowDashboardService:
    """Aggregate shadow prediction data for the dashboard endpoint.

    Owns a PredictionRepository instance and provides a single
    get_dashboard() method that returns the full payload the
    router returns to clients.
    """

    def __init__(self) -> None:
        self._repository = PredictionRepository()

    # ── Public API ──────────────────────────────────────────────

    def get_dashboard(self) -> dict[str, Any]:
        """Assemble the /shadow/dashboard response payload.

        Reads all predictions from the repository, categorises them by
        lifecycle state, computes accuracy metrics (daily, weekly,
        monthly, cumulative), and builds a strategy leaderboard.

        Returns a dict with all fields the frontend expects, even if
        the repository is empty (defaults to zeros/empty lists).
        """
        # ── Repository access (protected against temporary failures) ──
        try:
            predictions = self._repository.get_all()
        except Exception:
            logger.exception("Failed to load shadow dashboard data")
            predictions = []

        # ── Categorise by state ─────────────────────────────────
        evaluated = [item for item in predictions if item.get("state") == "EVALUATED"]
        learned = [item for item in predictions if item.get("state") == "LEARNED"]
        archived = [item for item in predictions if item.get("state") == "ARCHIVED"]
        active = [item for item in predictions if item.get("state") == "ACTIVE"]
        waiting = [item for item in predictions if item.get("state") == "WAITING_FOR_EVALUATION"]

        # ── Accuracy metrics (time‑based) ────────────────────────
        daily_acc, daily_wins, daily_total = self._compute_accuracy(
            evaluated, window="daily"
        )
        weekly_acc, weekly_wins, weekly_total = self._compute_accuracy(
            evaluated, window="weekly"
        )
        monthly_acc, monthly_wins, monthly_total = self._compute_accuracy(
            evaluated, window="monthly"
        )
        cumulative_acc, cum_wins, cum_total = self._compute_accuracy(
            evaluated, window="all"
        )

        # Round to 4 decimal places (fraction, not percentage)
        daily_acc = round(daily_acc, 4)
        weekly_acc = round(weekly_acc, 4)
        monthly_acc = round(monthly_acc, 4)
        cumulative_acc = round(cumulative_acc, 4)

        # ───────────────────────────────────────────────────────────────
        # Strategy Leaderboard
        # ───────────────────────────────────────────────────────────────

        strategy_stats: dict[str, dict[str, Any]] = {}

        for item in evaluated:

            strategy = item.get("strategy") or "UNKNOWN"

            evaluation = item.get("evaluation_result") or {}

            stats = strategy_stats.setdefault(
                strategy,
                {
                    "strategy": strategy,
                    "trade_count": 0,
                    "wins": 0,
                    "losses": 0,
                    "total_probability": 0.0,
                    "total_confidence": 0.0,
                    "total_pnl": 0.0,
                },
            )

            stats["trade_count"] += 1

            probability = float(item.get("probability", 0.0) or 0.0)
            confidence = float(item.get("confidence", 0.0) or 0.0)
            pnl = float(evaluation.get("pnl", 0.0) or 0.0)

            stats["total_probability"] += probability
            stats["total_confidence"] += confidence
            stats["total_pnl"] += pnl

            if evaluation.get("outcome") == "WIN":
                stats["wins"] += 1
            else:
                stats["losses"] += 1

        strategy_leaderboard = []

        for stats in strategy_stats.values():

            trades = max(stats["trade_count"], 1)

            strategy_leaderboard.append(
                {
                    "strategy": stats["strategy"],
                    "trade_count": stats["trade_count"],
                    "wins": stats["wins"],
                    "losses": stats["losses"],
                    "accuracy": round(stats["wins"] / trades, 4),
                    "win_rate": round(stats["wins"] / trades, 4),
                    "average_probability": round(
                        stats["total_probability"] / trades,
                        2,
                    ),
                    "average_confidence": round(
                        stats["total_confidence"] / trades,
                        2,
                    ),
                    "pnl": round(stats["total_pnl"], 2),
                }
            )

        strategy_leaderboard.sort(
            key=lambda x: (
                x["accuracy"],
                x["pnl"],
                x["average_probability"],
            ),
            reverse=True,
        )

        # ───────────────────────────────────────────────────────────────
        # Scanner Leaderboard
        # ───────────────────────────────────────────────────────────────

        scanner_stats: dict[str, dict[str, Any]] = {}

        for item in evaluated:

            scanner = item.get("scanner") or "UNKNOWN"

            evaluation = item.get("evaluation_result") or {}

            stats = scanner_stats.setdefault(
                scanner,
                {
                    "scanner": scanner,
                    "trade_count": 0,
                    "wins": 0,
                    "losses": 0,
                    "total_probability": 0.0,
                    "total_brain_score": 0.0,
                    "total_pnl": 0.0,
                },
            )

            stats["trade_count"] += 1

            probability = float(item.get("probability", 0.0) or 0.0)
            brain = float(item.get("brain_score", 0.0) or 0.0)
            pnl = float(evaluation.get("pnl", 0.0) or 0.0)

            stats["total_probability"] += probability
            stats["total_brain_score"] += brain
            stats["total_pnl"] += pnl

            if evaluation.get("outcome") == "WIN":
                stats["wins"] += 1
            else:
                stats["losses"] += 1

        scanner_leaderboard = []

        for stats in scanner_stats.values():

            trades = max(stats["trade_count"], 1)

            scanner_leaderboard.append(
                {
                    "scanner": stats["scanner"],
                    "trade_count": stats["trade_count"],
                    "wins": stats["wins"],
                    "losses": stats["losses"],
                    "accuracy": round(stats["wins"] / trades, 4),
                    "average_probability": round(
                        stats["total_probability"] / trades,
                        2,
                    ),
                    "average_brain_score": round(
                        stats["total_brain_score"] / trades,
                        2,
                    ),
                    "pnl": round(stats["total_pnl"], 2),
                }
            )

        scanner_leaderboard.sort(
            key=lambda x: (
                x["accuracy"],
                x["pnl"],
                x["average_brain_score"],
            ),
            reverse=True,
        )

        # ── PnL aggregation (using repository helper) ─────────────
        # Total realized PnL across all evaluated predictions
        try:
            total_pnl = self._repository.get_total_pnl()
        except Exception:
            logger.exception("Failed to compute total PnL")
            total_pnl = 0.0

        # Virtual portfolio value: start with 100,000 and add cumulative PnL
        STARTING_CAPITAL = 100_000.0
        virtual_portfolio_value = STARTING_CAPITAL + total_pnl

        # ── Runtime health (dynamic) ─────────────────────────────
        snapshot = service_registry_snapshot()
        services = snapshot.get("services", {})

        scheduler_health = services.get("scheduler", {"healthy": "UNKNOWN"})
        websocket_status = (
            services.get("market_feed")
            or services.get("websocket_manager")
            or {"healthy": "UNKNOWN"}
        )

        # ── Health blocks ──────────────────────────────────────
        # Derive repository health from actual runtime state
        try:
            repo_runtime = self._repository.get_runtime()
            repo_healthy = (
                repo_runtime.get("loads", 0) > 0
                or repo_runtime.get("creates", 0) > 0
                or repo_runtime.get("predictions", 0) > 0
            )
            repo_status = "HEALTHY" if repo_healthy else "UNKNOWN"
        except Exception:
            repo_status = "UNKNOWN"
            repo_runtime = {}

        return {
            "active_predictions": len(active),
            "waiting_for_evaluation": len(waiting),
            "evaluated": len(evaluated),
            "learned": len(learned),
            "archived": len(archived),
            "accuracy": cumulative_acc,  # overall accuracy (alias for cumulative)
            "daily_accuracy": daily_acc,
            "weekly_accuracy": weekly_acc,
            "monthly_accuracy": monthly_acc,
            "cumulative_accuracy": cumulative_acc,
            "prediction_queue": len(waiting),
            "evaluation_queue": len(waiting),
            "learning_queue": len(evaluated),
            "strategy_leaderboard": strategy_leaderboard,
            "scanner_leaderboard": scanner_leaderboard,
            "market_regime_statistics": {},
            "capital_simulation": {
                "virtual_portfolio_value": virtual_portfolio_value,
                "expected_pnl": total_pnl,  # using realized as expected for simplicity
            },
            "virtual_portfolio": {},
            "expected_pnl": total_pnl,
            "realized_shadow_pnl": total_pnl,
            # ── Health blocks ──────────────────────────────────────
            "repository_health": {
                "status": repo_status,
                "prediction_count": len(predictions),
                "runtime": repo_runtime,
            },
            "scheduler_health": scheduler_health,
            "runtime_health": {
                "service_count": snapshot.get("service_count", 0),
                "missing_core_services": snapshot.get("missing_core_services", []),
            },
            "websocket_status": websocket_status,
        }

    # ── Internal helpers ──────────────────────────────────────────────────

    def _compute_accuracy(
        self,
        evaluated_predictions: List[Dict[str, Any]],
        window: str,
    ) -> Tuple[float, int, int]:
        """
        Compute win/loss accuracy for a specific time window.

        Args:
            evaluated_predictions: List of predictions with state "EVALUATED".
            window: One of 'daily', 'weekly', 'monthly', 'all'.

        Returns:
            Tuple (accuracy, wins, total) where accuracy = wins / total if total > 0 else 0.0.
        """
        if not evaluated_predictions:
            return 0.0, 0, 0

        now = datetime.now(timezone.utc)
        today = now.date()
        # Week start: Monday (ISO weekday 1)
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)

        wins = 0
        total = 0

        for pred in evaluated_predictions:
            # Extract evaluation timestamp
            eval_ts = self._get_evaluation_timestamp(pred)
            if eval_ts is None:
                # If no timestamp, skip for time‑based windows, but include for 'all'
                if window == "all":
                    # Still count it if we have outcome
                    outcome = self._get_outcome(pred)
                    if outcome is not None:
                        total += 1
                        if outcome == "WIN":
                            wins += 1
                continue  # skip for daily/weekly/monthly

            eval_date = eval_ts.date()

            # Determine if this prediction falls within the window
            include = False
            if window == "daily":
                include = (eval_date == today)
            elif window == "weekly":
                include = (week_start <= eval_date <= today)
            elif window == "monthly":
                include = (eval_date.year == month_start.year and eval_date.month == month_start.month)
            elif window == "all":
                include = True
            else:
                raise ValueError(f"Unsupported window: {window}")

            if include:
                outcome = self._get_outcome(pred)
                if outcome is not None:
                    total += 1
                    if outcome == "WIN":
                        wins += 1

        accuracy = wins / total if total > 0 else 0.0
        return accuracy, wins, total

    @staticmethod
    def _get_evaluation_timestamp(prediction: Dict[str, Any]) -> Optional[datetime]:
        """
        Extract the evaluation timestamp from a prediction record.

        Tries:
          1. prediction['evaluation_timestamp'] (stored at root)
          2. prediction['evaluation_result']['evaluated_at']
        Returns None if not found.
        """
        ts = prediction.get("evaluation_timestamp")
        if ts:
            return _parse_datetime(ts)

        eval_result = prediction.get("evaluation_result")
        if isinstance(eval_result, dict):
            ts = eval_result.get("evaluated_at")
            if ts:
                return _parse_datetime(ts)

        return None

    @staticmethod
    def _get_outcome(prediction: Dict[str, Any]) -> Optional[str]:
        """
        Extract the outcome ('WIN'/'LOSS') from a prediction record.

        Tries:
          1. prediction['evaluation_result']['outcome']
          2. prediction['outcome'] (legacy)
        Returns None if not found.
        """
        eval_result = prediction.get("evaluation_result")
        if isinstance(eval_result, dict):
            outcome = eval_result.get("outcome")
            if outcome in ("WIN", "LOSS"):
                return outcome

        outcome = prediction.get("outcome")
        if outcome in ("WIN", "LOSS"):
            return outcome

        return None


def _parse_datetime(value: Any) -> Optional[datetime]:
    """Parse a datetime from string or return None if invalid."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        # Handle ISO format with or without timezone (assume UTC)
        if isinstance(value, str):
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        return None
    except Exception:
        return None


# Global singleton — follows the same pattern as
# DashboardHeaderService, BrokerStatusService, etc.
shadow_dashboard_service = ShadowDashboardService()