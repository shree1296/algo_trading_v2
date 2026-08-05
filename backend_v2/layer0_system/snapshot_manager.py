from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from backend_v2.layer0_system.storage_report import StageResult


class SnapshotManager:
    """Persist only learning outcomes into learning_snapshots."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = Path(db_path or "backend/storage/predictions.db")

    def create_learning_snapshot(
        self,
        learning_payload: dict[str, Any],
        snapshot_date: datetime | None = None,
    ) -> StageResult:
        t0 = time.perf_counter()
        snapshot_date = snapshot_date or datetime.utcnow()

        required_fields = [
            "market_regime",
            "model_version",
            "feature_importance",
            "strategy_weights",
            "parameter_updates",
            "learning_statistics",
        ]

        missing = [k for k in required_fields if k not in learning_payload]
        if missing:
            return StageResult(False, f"Missing learning snapshot fields: {missing}", duration_seconds=time.perf_counter() - t0)

        feature_importance = learning_payload.get("feature_importance")
        strategy_weights = learning_payload.get("strategy_weights")
        parameter_updates = learning_payload.get("parameter_updates")
        model_metadata = {
            "model_version": learning_payload.get("model_version"),
            "market_regime": learning_payload.get("market_regime"),
        }
        learning_statistics = learning_payload.get("learning_statistics")

        try:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            if not self.db_path.exists():
                # Do not create new DB structure aggressively; but table must exist.
                # If DB missing, we treat snapshot as failure to avoid destructive ops.
                return StageResult(False, f"Database for snapshots not found: {self.db_path}", duration_seconds=time.perf_counter() - t0)

            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS learning_snapshots (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        learning_date TEXT,
                        market_regime TEXT,
                        model_version TEXT,
                        feature_importance TEXT,
                        strategy_weights TEXT,
                        parameter_updates TEXT,
                        learning_statistics TEXT,
                        created_at TEXT
                    )
                    """
                )

                conn.execute(
                    """
                    INSERT INTO learning_snapshots (
                        learning_date,
                        market_regime,
                        model_version,
                        feature_importance,
                        strategy_weights,
                        parameter_updates,
                        learning_statistics,
                        created_at
                    ) VALUES (?,?,?,?,?,?,?,?)
                    """,
                    (
                        snapshot_date.date().isoformat(),
                        str(model_metadata.get("market_regime")),
                        str(model_metadata.get("model_version")),
                        sqlite3.dumps(feature_importance) if hasattr(sqlite3, 'dumps') else repr(feature_importance),
                        sqlite3.dumps(strategy_weights) if hasattr(sqlite3, 'dumps') else repr(strategy_weights),
                        sqlite3.dumps(parameter_updates) if hasattr(sqlite3, 'dumps') else repr(parameter_updates),
                        sqlite3.dumps(learning_statistics) if hasattr(sqlite3, 'dumps') else repr(learning_statistics),
                        datetime.utcnow().isoformat(),
                    ),
                )
                conn.commit()

            return StageResult(True, "Learning snapshot created", duration_seconds=time.perf_counter() - t0, snapshot_created=True)
        except Exception as exc:
            return StageResult(False, f"Snapshot creation failed: {exc}", duration_seconds=time.perf_counter() - t0)

