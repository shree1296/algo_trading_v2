import sqlite3
import sys
import types
from pathlib import Path

import pytest

import archive.backend_legacy.layer0_guard as layer0_guard


class _StubInitDbModule(types.ModuleType):
    def init_db(self):
        return None


def test_database_check_skips_expensive_integrity_check_for_large_db(tmp_path, monkeypatch):
    db_path = tmp_path / "backend" / "storage" / "predictions.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE AI_PREDICTIONS (id TEXT PRIMARY KEY)")
    conn.execute("CREATE TABLE AI_MODEL_WEIGHTS (feature_name TEXT PRIMARY KEY)")
    conn.execute("CREATE TABLE AI_META_REPORT (report_id INTEGER PRIMARY KEY AUTOINCREMENT)")
    conn.commit()
    conn.close()

    # Inflate the file so the startup guard should use the lightweight path.
    db_path.write_bytes(b"\0" * (20 * 1024 * 1024))

    stub_module = _StubInitDbModule("backend.storage.prediction_db")
    stub_module.init_db = lambda: None
    monkeypatch.setitem(sys.modules, "backend.storage.prediction_db", stub_module)
    monkeypatch.setattr(layer0_guard, "_PROJECT_ROOT", tmp_path)

    class _FakeCursor:
        def execute(self, sql, *args):
            if isinstance(sql, str) and sql.upper() == "PRAGMA INTEGRITY_CHECK":
                raise AssertionError("integrity_check should not be used for large databases")
            if isinstance(sql, str) and "sqlite_master" in sql.lower():
                self._fetchall_result = [
                    ("AI_PREDICTIONS",),
                    ("AI_MODEL_WEIGHTS",),
                    ("AI_META_REPORT",),
                ]
            else:
                self._fetchall_result = []
            return self

        def fetchone(self):
            return ("ok",)

        def fetchall(self):
            return self._fetchall_result

        def __init__(self):
            self._fetchall_result = []

    class _FakeConnection:
        def cursor(self):
            return _FakeCursor()

        def execute(self, *args, **kwargs):
            return self

        def commit(self):
            return None

        def rollback(self):
            return None

        def close(self):
            return None

    monkeypatch.setattr(
        layer0_guard,
        "_try_connect_database",
        lambda *args, **kwargs: _FakeConnection(),
    )

    result = layer0_guard._check_database()

    assert result["status"] == "READY"
    assert result["read"] is True
    assert result["write"] is True
