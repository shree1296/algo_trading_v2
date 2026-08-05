from __future__ import annotations

import gzip
import os
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from backend_v2.layer0_system.storage_report import StageResult


class CompressionManager:
    """Compress JSONL logs older than compress_after_days into gz archives."""

    def __init__(
        self,
        regime_history_dir: str | None = None,
        compress_after_days: int = 30,
    ) -> None:
        self.regime_dir = Path(regime_history_dir or "backend/storage/regime")
        self.regime_dir.mkdir(parents=True, exist_ok=True)
        self.compress_after_days = int(compress_after_days)

    def compress_old_regime_jsonl(self) -> StageResult:
        t0 = time.perf_counter()

        try:
            threshold = datetime.utcnow() - timedelta(days=self.compress_after_days)
            total_compressed_mb = 0.0
            files = sorted(self.regime_dir.glob("*.jsonl"))
            compressed = 0

            for f in files:
                # parse date from filename: regime_YYYY_MM_DD.jsonl or regime_YYYY_MM.jsonl
                mtime = datetime.utcfromtimestamp(f.stat().st_mtime)
                if mtime > threshold:
                    continue
                gz_path = f.with_suffix(f.suffix + ".gz")
                if gz_path.exists():
                    continue

                tmp_gz_path = gz_path.with_suffix(gz_path.suffix + ".tmp")
                with f.open("rb") as src, gzip.open(tmp_gz_path, "wb") as dst:
                    dst.writelines(src)

                # verification: attempt to read back gzip
                try:
                    with gzip.open(tmp_gz_path, "rb") as test:
                        # read small chunk
                        test.read(1024)
                except Exception as exc:
                    tmp_gz_path.unlink(missing_ok=True)
                    raise RuntimeError(f"gzip verification failed for {f}: {exc}")

                tmp_gz_path.replace(gz_path)

                # delete only after gzip verification
                size_mb = f.stat().st_size / (1024 * 1024)
                f.unlink()
                total_compressed_mb += size_mb
                compressed += 1

            return StageResult(True, f"Compressed {compressed} regime jsonl files", duration_seconds=time.perf_counter() - t0, bytes_saved=None, space_reclaimed_mb=None)
        except Exception as exc:
            return StageResult(False, f"Compression failed: {exc}", duration_seconds=time.perf_counter() - t0)

