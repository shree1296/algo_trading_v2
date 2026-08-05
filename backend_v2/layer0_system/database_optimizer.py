from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from backend_v2.layer0_system.storage_report import StageResult


class DatabaseOptimizer:
    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = Path(db_path or "backend/storage/predictions.db")

    def optimize(self) -> StageResult:
        t0 = time.perf_counter()
        try:
            if not self.db_path.exists():
                return StageResult(False, f"DB missing: {self.db_path}", duration_seconds=time.perf_counter() - t0)

            before = self.db_path.stat().st_size
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("VACUUM")
                conn.execute("ANALYZE")
                try:
                    conn.execute("PRAGMA optimize")
                except sqlite3.Error:
                    # ignore pragma errors
                    pass
                conn.commit()
            after = self.db_path.stat().st_size
            reclaimed = max(0, before - after)
            return StageResult(
                True,
                f"VACUUM/ANALYZE complete; reclaimed={reclaimed} bytes",
                duration_seconds=time.perf_counter() - t0,
                vacuum_completed=True,
                space_reclaimed_mb=reclaimed / (1024 * 1024),
            )
        except Exception as exc:
            return StageResult(False, f"Database optimization failed: {exc}", duration_seconds=time.perf_counter() - t0)

