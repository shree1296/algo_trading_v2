from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class StageResult:
    success: bool
    message: str
    duration_seconds: float | None = None
    rows_processed: int | None = None
    bytes_saved: int | None = None
    rows_archived: int | None = None
    rows_deleted: int | None = None
    rows_remaining: int | None = None
    space_reclaimed_mb: float | None = None
    vacuum_completed: bool | None = None
    snapshot_created: bool | None = None

    def to_report_dict(self) -> dict[str, Any]:
        d = asdict(self)
        # drop Nones for cleaner JSON
        return {k: v for k, v in d.items() if v is not None}


class StorageReport:
    """Persist maintenance outcomes."""

    def __init__(self, reports_dir: str | None = None) -> None:
        self._reports_dir = Path(reports_dir or "backend/storage/reports")
        self._reports_dir.mkdir(parents=True, exist_ok=True)

    def write_report(self, report: dict[str, Any], report_date: datetime | None = None) -> Path:
        report_date = report_date or datetime.utcnow()
        path = self._reports_dir / f"storage_report_{report_date.strftime('%Y%m%d')}.json"
        path.write_text(json.dumps(report, indent=2, sort_keys=True, default=str), encoding="utf-8")
        return path

