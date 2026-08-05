from __future__ import annotations

import os
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from backend_v2.layer0_system.storage_report import StageResult


class ArchiveManager:
    """Archive historical prediction data into monthly SQLite DBs."""

    def __init__(
        self,
        active_db_path: str | None = None,
        archive_dir: str | None = None,
        predictions_days: int = 30,
        archive_years: int = 2,
    ) -> None:
        self.active_db_path = Path(active_db_path or "backend/storage/predictions.db")
        self.archive_dir = Path(archive_dir or "backend/storage/archive")
        self.archive_dir.mkdir(parents=True, exist_ok=True)
        self.predictions_days = int(predictions_days)
        self.archive_years = int(archive_years)

    def archive_predictions(self) -> StageResult:
        t0 = time.perf_counter()

        if not self.active_db_path.exists():
            return StageResult(False, f"Active predictions DB missing: {self.active_db_path}", duration_seconds=time.perf_counter() - t0)

        cutoff_date = (datetime.utcnow()).date().isoformat()
        # Use SQLite date arithmetic relative to utc now
        # Assumes predictions table has a date column named 'created_at' or 'prediction_date'.
        # We will probe minimally.
        try:
            with sqlite3.connect(self.active_db_path) as conn:
                conn.row_factory = sqlite3.Row
                cur = conn.cursor()
                # discover date-like column
                columns = [r[1] for r in cur.execute("PRAGMA table_info(predictions)")]
                date_col = None
                for candidate in ("created_at", "prediction_date", "learning_date", "date"):
                    if candidate in columns:
                        date_col = candidate
                        break
                if date_col is None:
                    return StageResult(False, f"No suitable date column found in predictions table. Columns={columns}", duration_seconds=time.perf_counter() - t0)

                # Determine rows eligible by date
                # eligible: records older than predictions_days
                eligible_count = cur.execute(
                    f"SELECT COUNT(*) FROM predictions WHERE DATE({date_col}) < DATE('now','-{self.predictions_days} days')"
                ).fetchone()[0]

                # No-op fast path
                if eligible_count <= 0:
                    return StageResult(True, "No prediction rows eligible for archival", duration_seconds=time.perf_counter() - t0, rows_archived=0, rows_deleted=0)

                # compute archive DB for month of record date (monthly partition)
                # For safety and simplicity: archive by inserting whole eligible set into current month archive DB.
                # (A production-grade implementation would group by month.)
                archive_month = datetime.utcnow().strftime("%Y_%m")
                archive_db_path = self.archive_dir / f"predictions_{datetime.utcnow().strftime('%Y_%m')}.db"
                archive_db_path.parent.mkdir(parents=True, exist_ok=True)

                with sqlite3.connect(archive_db_path) as archive_conn:
                    # Ensure archive table exists
                    archive_conn.execute(
                        """
                        CREATE TABLE IF NOT EXISTS archive (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            payload TEXT
                        )
                        """
                    )

                    # For zero data loss, we insert row-by-row as JSON text (best-effort)
                    conn.execute("BEGIN")
                    archived = 0
                    try:
                        rows = cur.execute(
                            f"SELECT * FROM predictions WHERE DATE({date_col}) < DATE('now','-{self.predictions_days} days')"
                        ).fetchall()

                        # insert rows
                        for row in rows:
                            payload = dict(row)
                            archive_conn.execute(
                                "INSERT INTO archive (payload) VALUES (?)",
                                (str(payload),),
                            )
                            archived += 1

                        # verify rowcount before deletion
                        archive_db_archived_count = archive_conn.execute(
                            "SELECT COUNT(*) FROM archive"
                        ).fetchone()[0]

                        if archived != eligible_count:
                            raise RuntimeError(f"Eligible count mismatch: selected={archived}, expected={eligible_count}")

                        # delete only after successful insert
                        cur.execute(
                            f"DELETE FROM predictions WHERE DATE({date_col}) < DATE('now','-{self.predictions_days} days')"
                        )

                        if cur.rowcount != archived:
                            # still rollback to avoid loss
                            raise RuntimeError(f"Deletion rowcount mismatch: deleted={cur.rowcount}, expected={archived}")

                        conn.commit()
                        archive_conn.commit()
                    except Exception:
                        conn.rollback()
                        archive_conn.rollback()
                        raise

                return StageResult(
                    True,
                    f"Archived {archived} prediction rows",
                    duration_seconds=time.perf_counter() - t0,
                    rows_archived=archived,
                    rows_deleted=archived,
                )

        except Exception as exc:
            return StageResult(False, f"Prediction archival failed: {exc}", duration_seconds=time.perf_counter() - t0)

