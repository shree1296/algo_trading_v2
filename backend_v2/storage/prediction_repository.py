from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import RLock
from typing import Any, Dict, List, Optional, Tuple

from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class PredictionRepository:
    """Persistent repository for shadow predictions and lifecycle metadata."""

    def __init__(self, storage_path: str | None = None) -> None:
        self._lock = RLock()
        self._storage_path = Path(storage_path or "backend_v2/storage/predictions.json")
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._predictions: dict[str, dict[str, Any]] = {}
        self._creates = 0
        self._updates = 0
        self._loads = 0
        self._persists = 0
        self._load()

    def _load(self) -> None:
        if not self._storage_path.exists():
            return
        try:
            with self._storage_path.open("r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except (json.JSONDecodeError, OSError):
            return

        predictions = payload.get("predictions", []) if isinstance(payload, dict) else []
        if isinstance(predictions, list):
            for item in predictions:
                if isinstance(item, dict) and item.get("prediction_id"):
                    self._predictions[item["prediction_id"]] = item
                    self._loads += 1

        logger.info(
            "PredictionRepository loaded %d predictions.",
            self._loads,
        )

    def _persist(self) -> None:
        payload = {"predictions": list(self._predictions.values())}
        with self._storage_path.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, default=str)
        self._persists += 1

    def save(self, namespace: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            if namespace == "PREDICTIONS":
                return self.create_prediction(payload)
            return payload

    def list(self, namespace: str) -> list[dict[str, Any]]:
        with self._lock:
            if namespace == "PREDICTIONS":
                return self.get_all()
            return []

    def get_latest(self, namespace: str) -> dict[str, Any] | None:
        with self._lock:
            if namespace == "PREDICTIONS":
                predictions = self.get_all()
                return predictions[-1] if predictions else None
            return None

    def create_prediction(self, prediction: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            prediction_id = (
                prediction.get("prediction_id")
                or f"pred-{uuid.uuid4().hex[:8]}"
            )
            record = dict(prediction)
            record.setdefault("prediction_id", prediction_id)
            record.setdefault("state", "CREATED")
            record.setdefault("created_at", datetime.now(timezone.utc).isoformat())
            record.setdefault("version", "v1")
            record.setdefault("audit_metadata", {})
            record.setdefault("lifecycle_history", [])

            logger.debug(
                "Creating prediction %s (%s)",
                prediction_id,
                record.get("symbol"),
            )

            self._predictions[prediction_id] = record
            self._persist()
            self._creates += 1
            return dict(record)

    def update_prediction(self, prediction_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            record = self._predictions.get(prediction_id)
            if record is None:
                logger.warning(
                    "Prediction %s not found.",
                    prediction_id,
                )
                return None

            record = dict(record)
            for key, value in updates.items():
                if (
                    isinstance(value, dict)
                    and isinstance(record.get(key), dict)
                ):
                    merged = dict(record[key])
                    merged.update(value)
                    record[key] = merged
                else:
                    record[key] = value

            self._predictions[prediction_id] = record
            self._persist()
            self._updates += 1

            logger.debug(
                "Prediction updated %s",
                prediction_id,
            )
            return dict(record)

    def get_prediction(self, prediction_id: str) -> dict[str, Any] | None:
        with self._lock:
            record = self._predictions.get(prediction_id)
            return dict(record) if record is not None else None

    def exists(self, prediction_id: str) -> bool:
        with self._lock:
            return prediction_id in self._predictions

    def get_active_predictions(self) -> list[dict[str, Any]]:
        return self._filter_by_state("ACTIVE")

    def get_waiting_predictions(self) -> list[dict[str, Any]]:
        """Predictions considered 'ready/waiting' for evaluation in dashboards.

        NOTE: project state names have drifted in different layers/versions.
        For dashboard KPI consistency, treat both the canonical waiting state
        and the evaluated-ready variant as 'waiting'.
        """
        waiting = self._filter_by_state("WAITING_FOR_EVALUATION")
        evaluated_ready = self._filter_by_state("EVALUATED")

        # De-duplicate by prediction_id while preserving order.
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for item in (waiting + evaluated_ready):
            pid = str(item.get("prediction_id"))
            if pid in seen:
                continue
            seen.add(pid)
            out.append(item)
        return out

    def get_evaluated_predictions(self) -> list[dict[str, Any]]:
        return self._filter_by_state("EVALUATED")

    def get_learned_predictions(self) -> list[dict[str, Any]]:
        return self._filter_by_state("LEARNED")

    def get_archived_predictions(self) -> list[dict[str, Any]]:
        return self._filter_by_state("ARCHIVED")

    # --- Learning lifecycle helpers (Layer14) ---
    def get_predictions_ready_for_learning(self) -> list[dict[str, Any]]:
        """Predictions whose evaluation completed and are ready for learning."""
        return self._filter_by_state("EVALUATED")

    def mark_prediction_learned(self, prediction_id: str) -> dict[str, Any] | None:
        """Mark a prediction as learned so it won't be reprocessed."""
        return self.update_prediction(prediction_id, {"state": "LEARNED", "learned_at": datetime.now(timezone.utc).isoformat()})

    def get_learning_pending_predictions(self) -> list[dict[str, Any]]:
        """Predictions awaiting learning (evaluated but not learned)."""
        return self._filter_by_state("EVALUATED")

    def get_predictions_by_date(self, trading_date: str) -> list[dict[str, Any]]:
        with self._lock:
            return [
                dict(item)
                for item in self._predictions.values()
                if isinstance(item.get("created_at"), str) and item["created_at"].startswith(trading_date)
            ]

    def get_predictions_by_strategy(self, strategy: str) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(item) for item in self._predictions.values() if item.get("strategy") == strategy]

    def get_predictions_by_regime(self, regime: str) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(item) for item in self._predictions.values() if item.get("market_regime") == regime]

    def get_predictions_by_symbol(self, symbol: str) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(item) for item in self._predictions.values() if item.get("symbol") == symbol]

    def get_predictions_by_confidence(self, min_confidence: float | None = None, max_confidence: float | None = None) -> list[dict[str, Any]]:
        with self._lock:
            results: list[dict[str, Any]] = []
            for item in self._predictions.values():
                confidence = item.get("confidence")
                try:
                    confidence_value = float(confidence)
                except (TypeError, ValueError):
                    continue
                if min_confidence is not None and confidence_value < float(min_confidence):
                    continue
                if max_confidence is not None and confidence_value > float(max_confidence):
                    continue
                results.append(dict(item))
            return results

    def get_predictions_by_outcome(self, outcome: str) -> list[dict[str, Any]]:
        with self._lock:
            return [
                dict(item)
                for item in self._predictions.values()
                if isinstance(item.get("evaluation_result"), dict) and item["evaluation_result"].get("outcome") == outcome
            ]

    def get_all(self) -> list[dict[str, Any]]:
        with self._lock:
            return [dict(item) for item in self._predictions.values()]

    def _filter_by_state(self, state: str) -> list[dict[str, Any]]:
        with self._lock:
            return [
                dict(item)
                for item in self._predictions.values()
                if str(item.get("state", "")).upper() == state.upper()
            ]

    # ──────────────────────────────────────────────────────────────────────────────
    # NEW HELPER METHODS FOR TIME-BASED FILTERING AND AGGREGATE METRICS
    # ──────────────────────────────────────────────────────────────────────────────

    def get_predictions_by_evaluation_date(self, date: datetime) -> list[dict[str, Any]]:
        """
        Return all evaluated predictions whose evaluation timestamp is on the given date (UTC).
        """
        date_str = date.date().isoformat()
        with self._lock:
            result = []
            for item in self._predictions.values():
                eval_ts = self._get_evaluation_timestamp(item)
                if eval_ts and eval_ts.date().isoformat() == date_str:
                    result.append(dict(item))
            return result

    def get_daily_predictions(self, date: Optional[datetime] = None) -> list[dict[str, Any]]:
        """
        Return evaluated predictions for a specific day. Defaults to today (UTC).
        """
        if date is None:
            date = datetime.now(timezone.utc)
        return self.get_predictions_by_evaluation_date(date)

    def get_weekly_predictions(self, year: Optional[int] = None, week: Optional[int] = None) -> list[dict[str, Any]]:
        """
        Return evaluated predictions for the given ISO week (year, week).
        If not provided, uses the current week (UTC).
        """
        if year is None or week is None:
            now = datetime.now(timezone.utc)
            year, week, _ = now.isocalendar()
        with self._lock:
            result = []
            for item in self._predictions.values():
                eval_ts = self._get_evaluation_timestamp(item)
                if eval_ts:
                    y, w, _ = eval_ts.isocalendar()
                    if y == year and w == week:
                        result.append(dict(item))
            return result

    def get_monthly_predictions(self, year: Optional[int] = None, month: Optional[int] = None) -> list[dict[str, Any]]:
        """
        Return evaluated predictions for the given month (year, month).
        If not provided, uses the current month (UTC).
        """
        if year is None or month is None:
            now = datetime.now(timezone.utc)
            year, month = now.year, now.month
        with self._lock:
            result = []
            for item in self._predictions.values():
                eval_ts = self._get_evaluation_timestamp(item)
                if eval_ts and eval_ts.year == year and eval_ts.month == month:
                    result.append(dict(item))
            return result

    def get_strategy_accuracy(self, strategy: Optional[str] = None) -> Dict[str, Any]:
        """
        Return accuracy for a specific strategy, or if strategy is None,
        return a dictionary mapping strategy -> {wins, total, accuracy}.
        Only considers evaluated predictions.
        """
        with self._lock:
            if strategy is not None:
                # Filter predictions by strategy and state evaluated
                preds = [p for p in self._predictions.values() if p.get("strategy") == strategy and p.get("state") == "EVALUATED"]
                wins, total = self._count_wins_total(preds)
                accuracy = wins / total if total > 0 else 0.0
                return {"strategy": strategy, "wins": wins, "total": total, "accuracy": round(accuracy, 4)}
            else:
                # Build per-strategy stats
                stats: Dict[str, dict] = {}
                for item in self._predictions.values():
                    if item.get("state") != "EVALUATED":
                        continue
                    strat = item.get("strategy") or "unknown"
                    outcome = self._get_outcome(item)
                    if outcome is None:
                        continue
                    if strat not in stats:
                        stats[strat] = {"wins": 0, "total": 0}
                    stats[strat]["total"] += 1
                    if outcome == "WIN":
                        stats[strat]["wins"] += 1
                # Compute accuracies
                result = {}
                for strat, data in stats.items():
                    acc = data["wins"] / data["total"] if data["total"] > 0 else 0.0
                    result[strat] = {
                        "wins": data["wins"],
                        "total": data["total"],
                        "accuracy": round(acc, 4)
                    }
                return result

    def get_scanner_accuracy(self, scanner: Optional[str] = None) -> Dict[str, Any]:
        """
        Return accuracy for a specific scanner (if provided), or return a dict mapping
        scanner -> {wins, total, accuracy}.
        Scanners are typically stored in prediction['scanner'] or similar.
        """
        # Scanner field: we need to decide where it lives. In some designs it's 'scanner_id' or 'scanner'.
        # We'll assume it's a field 'scanner' in the prediction record.
        with self._lock:
            if scanner is not None:
                preds = [p for p in self._predictions.values() if p.get("scanner") == scanner and p.get("state") == "EVALUATED"]
                wins, total = self._count_wins_total(preds)
                accuracy = wins / total if total > 0 else 0.0
                return {"scanner": scanner, "wins": wins, "total": total, "accuracy": round(accuracy, 4)}
            else:
                stats: Dict[str, dict] = {}
                for item in self._predictions.values():
                    if item.get("state") != "EVALUATED":
                        continue
                    scan = item.get("scanner") or "unknown"
                    outcome = self._get_outcome(item)
                    if outcome is None:
                        continue
                    if scan not in stats:
                        stats[scan] = {"wins": 0, "total": 0}
                    stats[scan]["total"] += 1
                    if outcome == "WIN":
                        stats[scan]["wins"] += 1
                result = {}
                for scan, data in stats.items():
                    acc = data["wins"] / data["total"] if data["total"] > 0 else 0.0
                    result[scan] = {
                        "wins": data["wins"],
                        "total": data["total"],
                        "accuracy": round(acc, 4)
                    }
                return result

    def get_total_pnl(self, pnl_field: str = "pnl") -> float:
        """
        Return the sum of realized PnL (or PnL percentage) across all evaluated predictions.
        By default, sum the 'pnl' field (absolute dollar/unit amount) from evaluation_result.
        If you want percentage sum, pass pnl_field="pnl_pct".
        """
        with self._lock:
            total = 0.0
            for item in self._predictions.values():
                if item.get("state") != "EVALUATED":
                    continue
                eval_res = item.get("evaluation_result")
                if isinstance(eval_res, dict):
                    pnl_val = eval_res.get(pnl_field)
                    if pnl_val is not None:
                        try:
                            total += float(pnl_val)
                        except (TypeError, ValueError):
                            pass
            return total

    # ── Internal helpers for outcome and timestamp extraction ──

    @staticmethod
    def _get_evaluation_timestamp(prediction: Dict[str, Any]) -> Optional[datetime]:
        """
        Extract the evaluation timestamp from a prediction record.
        """
        ts = prediction.get("evaluation_timestamp")
        if ts:
            return _parse_datetime(ts)

        eval_result = prediction.get("evaluation_result")
        if isinstance(eval_result, dict):
            ts = eval_result.get("evaluated_at")
            if ts:
                return _parse_datetime(ts)

        # Fallback to created_at if no evaluation timestamp
        created = prediction.get("created_at")
        if created:
            return _parse_datetime(created)
        return None

    @staticmethod
    def _get_outcome(prediction: Dict[str, Any]) -> Optional[str]:
        """
        Extract the outcome ('WIN'/'LOSS') from a prediction record.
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

    def _count_wins_total(self, predictions: List[Dict[str, Any]]) -> Tuple[int, int]:
        """
        Count wins and total for a list of predictions.
        """
        wins = 0
        total = 0
        for p in predictions:
            outcome = self._get_outcome(p)
            if outcome is not None:
                total += 1
                if outcome == "WIN":
                    wins += 1
        return wins, total

    # ── Runtime info ──

    def get_runtime(self) -> dict[str, Any]:
        with self._lock:
            return {
                "predictions": len(self._predictions),
                "creates": self._creates,
                "updates": self._updates,
                "loads": self._loads,
                "persists": self._persists,
                "storage": str(self._storage_path),
            }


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