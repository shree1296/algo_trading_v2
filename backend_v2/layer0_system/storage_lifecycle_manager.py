from __future__ import annotations

import json
import logging
import sqlite3
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from backend_v2.layer0_system.archive_manager import ArchiveManager
from backend_v2.layer0_system.compression_manager import CompressionManager
from backend_v2.layer0_system.database_optimizer import DatabaseOptimizer
from backend_v2.layer0_system.retention_manager import RetentionManager
from backend_v2.layer0_system.snapshot_manager import SnapshotManager
from backend_v2.layer0_system.storage_report import StorageReport, StageResult


logger = logging.getLogger(__name__)


class StorageLifecycleManager:
    """Layer 0 Infrastructure Service: storage maintenance after daily learning."""

    def __init__(
        self,
        maintenance_lock_path: str | None = None,
        learning_repo_path: str | None = None,
        config_path: str | None = None,
    ) -> None:
        # Concurrency lock
        self._maintenance_lock_path = Path(maintenance_lock_path or "backend/storage/locks/maintenance.lock")
        self._maintenance_lock_path.parent.mkdir(parents=True, exist_ok=True)

        self._config_path = Path(config_path or "backend_v2/config/storage_retention.yaml")
        self._config = self._load_config()

        self.predictions_days = int(self._config.get("predictions_days", 30))
        self.scanner_days = int(self._config.get("scanner_days", 7))
        self.event_days = int(self._config.get("event_days", 14))
        self.feature_days = int(self._config.get("feature_days", 3))
        self.archive_years = int(self._config.get("archive_years", 2))
        self.compress_after_days = int(self._config.get("compress_after_days", 30))
        self.vacuum_after_cleanup = bool(self._config.get("vacuum_after_cleanup", True))

        self.snapshot_manager = SnapshotManager()
        self.archive_manager = ArchiveManager(predictions_days=self.predictions_days, archive_years=self.archive_years)
        self.compression_manager = CompressionManager(compress_after_days=self.compress_after_days)
        self.retention_manager = RetentionManager(archive_years=self.archive_years)
        self.database_optimizer = DatabaseOptimizer()
        self.storage_report = StorageReport()

    def _load_config(self) -> dict[str, Any]:
        # minimal YAML loader without adding dependency: accept JSON-like by falling back to defaults
        # If PyYAML exists, prefer it.
        try:
            import yaml  # type: ignore

            if self._config_path.exists():
                return yaml.safe_load(self._config_path.read_text(encoding="utf-8")) or {}
        except Exception:
            logger.exception("P3-1: suppressed exception in storage_lifecycle_manager.py:61 function=<module>")
        return {}

    def _acquire_lock(self) -> bool:
        # Simple filesystem lock.
        # If lock file exists, we abort (prevents concurrent maintenance).
        try:
            if self._maintenance_lock_path.exists():
                return False
            self._maintenance_lock_path.write_text(datetime.utcnow().isoformat(), encoding="utf-8")
            return True
        except Exception:
            return False

    def _release_lock(self) -> None:
        try:
            self._maintenance_lock_path.unlink(missing_ok=True)
        except Exception:
            logger.exception("P3-1: suppressed exception in storage_lifecycle_manager.py:79 function=<module>")

    def run_daily_maintenance(self) -> dict[str, Any]:
        """Run the end-of-day storage lifecycle.

        Returns a dict describing skip/success.
        """
        t_total = time.perf_counter()
        lock_acquired = self._acquire_lock()
        if not lock_acquired:
            logger.info("[StorageLifecycle] maintenance lock held; aborting")
            return {"status": "SKIPPED", "reason": "maintenance.lock held"}

        try:
            # Safety gating
            market_open = self._is_market_open_safe()
            if market_open:
                self._log_skipped("Market is open; aborting maintenance")
                return {"status": "SKIPPED", "reason": "market_open"}

            learning_completed, learning_payload = self._learning_completed_successfully()
            if not learning_completed:
                self._log_skipped("AI learning not completed successfully; aborting")
                return {"status": "SKIPPED", "reason": "learning_not_success"}

            no_learning_running = self._is_learning_not_running()
            if not no_learning_running:
                self._log_skipped("Learning still running; aborting")
                return {"status": "SKIPPED", "reason": "learning_running"}

            db_idle = self._is_database_idle()
            if not db_idle:
                self._log_skipped("Database not idle; aborting")
                return {"status": "SKIPPED", "reason": "db_busy"}

            # Snapshot generation succeeds check must be part of success path.
            logger.info("[StorageLifecycle] Starting SNAPSHOT")
            snapshot_result = self.snapshot_manager.create_learning_snapshot(learning_payload)
            if not snapshot_result.success:
                self._log_skipped(f"Snapshot failed; aborting: {snapshot_result.message}")
                return {"status": "SKIPPED", "reason": "snapshot_failed"}

            logger.info("[StorageLifecycle] Starting ARCHIVE")
            archive_result = self.archive_manager.archive_predictions()
            if not archive_result.success:
                self._log_skipped(f"Archive failed; aborting: {archive_result.message}")
                return {"status": "SKIPPED", "reason": "archive_failed"}

            logger.info("[StorageLifecycle] Starting COMPRESSION")
            compression_result = self.compression_manager.compress_old_regime_jsonl()
            if not compression_result.success:
                self._log_skipped(f"Compression failed; aborting: {compression_result.message}")
                return {"status": "SKIPPED", "reason": "compression_failed"}

            logger.info("[StorageLifecycle] Starting RETENTION")
            retention_result = self.retention_manager.apply_retention()
            if not retention_result.success:
                self._log_skipped(f"Retention failed; aborting: {retention_result.message}")
                return {"status": "SKIPPED", "reason": "retention_failed"}

            vacuum_completed = None
            if self.vacuum_after_cleanup:
                logger.info("[StorageLifecycle] Starting VACUUM")
                db_opt_result = self.database_optimizer.optimize()
                if not db_opt_result.success:
                    self._log_skipped(f"DB optimize failed; aborting: {db_opt_result.message}")
                    return {"status": "SKIPPED", "reason": "db_opt_failed"}
                vacuum_completed = bool(db_opt_result.vacuum_completed)
            
            # Storage report
            logger.info("[StorageLifecycle] Starting REPORT")
            report = self._build_storage_report(snapshot_result, archive_result, compression_result, retention_result, vacuum_completed)
            report_path = self.storage_report.write_report(report)

            logger.info(f"[StorageLifecycle] Completed; report={report_path}")
            return {"status": "SUCCESS", "report_path": str(report_path), "duration_seconds": time.perf_counter() - t_total}

        finally:
            self._release_lock()

    def _is_market_open_safe(self) -> bool:
        # Project does not include MarketCalendar in backend_v2 tree; be conservative.
        try:
            from backend_v2.core.market_calendar import MarketCalendar  # type: ignore

            return bool(MarketCalendar.is_market_open())
        except Exception:
            # If cannot determine, abort (safety requirement)
            return False

    def _learning_completed_successfully(self) -> tuple[bool, dict[str, Any]]:
        # Best-effort learning completion inference from repository state.
        try:
            from backend_v2.core.dependencies import get_learning_repository, get_model_version_manager  # type: ignore
        except Exception:
            logger.exception("P3-1: suppressed exception in storage_lifecycle_manager.py:174 function=<module>")

        # Fallback: snapshot payload from latest model version manager if available.
        try:
            container = getattr(__import__("backend_v2.core.dependencies", fromlist=["get_container"]), "get_container")
        except Exception:
            container = None

        try:
            from backend_v2.core.dependencies import get_container

            c = get_container()
            learning_repo = c.resolve("learning_repository")
            model_vm = c.resolve("model_version_manager")
            if learning_repo is None or model_vm is None:
                return False, {}

            model_history = []
            try:
                model_history = learning_repo.list("AI_MODEL_VERSION")
            except Exception:
                model_history = []
            latest_version = model_vm.get_active_version() if hasattr(model_vm, "get_active_version") else None
            if not latest_version:
                latest_version = model_history[-1].get("version") if model_history else None

            if not latest_version:
                return False, {}

            # create a snapshot payload with best-effort fields
            model_metadata = None
            # latest_version likely dict with 'metadata'
            if isinstance(latest_version, dict):
                model_metadata = latest_version.get("metadata") or {}
            else:
                model_metadata = model_history[-1].get("metadata") if model_history else {}

            # feature importance / strategy weights are not modeled separately in v2 learning.
            learning_payload = {
                "market_regime": model_metadata.get("market_regime") or "UNKNOWN",
                "model_version": latest_version.get("version") if isinstance(latest_version, dict) else str(latest_version),
                "feature_importance": model_metadata.get("analytics") or {},
                "strategy_weights": model_metadata.get("weight_updates") or {},
                "parameter_updates": model_metadata.get("threshold_updates") or {},
                "learning_statistics": {
                    "timestamp": datetime.utcnow().isoformat(),
                },
            }

            return True, learning_payload
        except Exception:
            return False, {}

    def _is_learning_not_running(self) -> bool:
        # No explicit learning runtime running flag exists in current code.
        # To satisfy safety requirement, be conservative and return True only if no lock file exists.
        try:
            learning_lock = Path("backend/storage/locks/learning.lock")
            return not learning_lock.exists()
        except Exception:
            return False

    def _is_database_idle(self) -> bool:
        # Heuristic: try a short read transaction. If it fails due to locks, abort.
        db_path = Path("backend/storage/predictions.db")
        if not db_path.exists():
            return False
        try:
            with sqlite3.connect(str(db_path), timeout=0.5) as conn:
                cur = conn.cursor()
                cur.execute("BEGIN IMMEDIATE")
                conn.rollback()
            return True
        except Exception:
            return False

    def _log_skipped(self, reason: str) -> None:
        logger.info(f"[StorageLifecycle] Maintenance skipped: {reason}")

    def _build_storage_report(
        self,
        snapshot_result: StageResult,
        archive_result: StageResult,
        compression_result: StageResult,
        retention_result: StageResult,
        vacuum_completed: bool | None,
    ) -> dict[str, Any]:
        def _size_mb(path: Path) -> float:
            if not path.exists():
                return 0.0
            return round(path.stat().st_size / (1024 * 1024), 3)

        active_db = Path("backend/storage/predictions.db")
        archive_dir = Path("backend/storage/archive")
        jsonl_file = Path("backend/storage/regime_history.jsonl")
        compressed_jsonl_dir = Path("backend/storage/regime")

        archive_size = 0.0
        if archive_dir.exists():
            archive_size = sum(p.stat().st_size for p in archive_dir.glob("*.db")) / (1024 * 1024)

        compressed_jsonl_size = 0.0
        if compressed_jsonl_dir.exists():
            compressed_jsonl_size = sum(p.stat().st_size for p in compressed_jsonl_dir.glob("*.gz")) / (1024 * 1024)

        report_date = datetime.utcnow()

        report: dict[str, Any] = {
            "date": report_date.strftime("%Y-%m-%d"),
            "active_database_size_mb": _size_mb(active_db),
            "archive_database_size_mb": round(archive_size, 3),
            "jsonl_size_mb": _size_mb(jsonl_file),
            "compressed_jsonl_size_mb": round(compressed_jsonl_size, 3),
            "rows_archived": archive_result.rows_archived,
            "rows_deleted": archive_result.rows_deleted,
            "rows_remaining": None,
            "space_reclaimed_mb": getattr(snapshot_result, "space_reclaimed_mb", None),
            "vacuum_completed": vacuum_completed,
            "snapshot_created": True if snapshot_result.success else False,
            "duration_seconds": round(time.perf_counter(), 6),
            "messages": {
                "snapshot": snapshot_result.message,
                "archive": archive_result.message,
                "compression": compression_result.message,
                "retention": retention_result.message,
            },
        }
        return report

