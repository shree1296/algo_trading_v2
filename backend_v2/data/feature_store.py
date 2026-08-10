"""Persistence adapter for Layer 4 feature-engineering artifacts."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "backend_v2" / "storage" / "predictions.db"

# A fresh sqlite3.connect(":memory:") returns a brand-new, empty database on
# every call. That breaks the validator/test harness which relies on one shared
# in-memory DB across _init_storage() and _store_feature_vector(). We therefore
# memoise a single shared in-memory connection so all callers see the same DB.
# File-based DB_PATH is unaffected (never memoised), so production behaviour is
# unchanged.
_memory_connection: Optional[sqlite3.Connection] = None


def connect(db_path: Optional[Path | str] = None) -> sqlite3.Connection:
    global _memory_connection
    if db_path is None or str(db_path) != ":memory:":
        target = Path(db_path) if db_path is not None else DB_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(target))
        conn.row_factory = sqlite3.Row
        return conn
    # Shared in-memory connection (test/validator use cases only).
    if _memory_connection is None:
        _memory_connection = sqlite3.connect(":memory:")
        _memory_connection.row_factory = sqlite3.Row
    return _memory_connection
