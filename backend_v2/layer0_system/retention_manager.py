from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from backend_v2.layer0_system.storage_report import StageResult


class RetentionManager:
    """Apply retention rules. Never delete without archive."""

    def __init__(
        self,
        archive_years: int = 2,
        cold_storage_dir: str | None = None,
    ) -> None:
        self.archive_years = int(archive_years)
        self.cold_storage_dir = Path(cold_storage_dir or "backend/storage/cold_storage")
        self.cold_storage_dir.mkdir(parents=True, exist_ok=True)
        self.archive_root = Path("backend/storage/archive")

    def apply_retention(self) -> StageResult:
        t0 = time.perf_counter()
        try:
            # Move archive DBs older than 2 years to cold_storage
            threshold = datetime.utcnow() - timedelta(days=365 * self.archive_years)
            moved = 0

            if self.archive_root.exists():
                for db in self.archive_root.glob("*.db"):
                    mtime = datetime.utcfromtimestamp(db.stat().st_mtime)
                    if mtime > threshold:
                        continue
                    rel_dir = self.cold_storage_dir / "predictions"
                    rel_dir.mkdir(parents=True, exist_ok=True)
                    dest = rel_dir / db.name
                    if dest.exists():
                        db.unlink()
                        continue
                    shutil.move(str(db), str(dest))
                    moved += 1

            return StageResult(True, f"Retention applied; moved={moved}", duration_seconds=time.perf_counter() - t0)
        except Exception as exc:
            return StageResult(False, f"Retention failed: {exc}", duration_seconds=time.perf_counter() - t0)

