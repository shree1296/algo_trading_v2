"""Audit trail for broker API calls.

Records every broker call (method, params hash, status, latency, error)
to a JSON lines file for post-hoc analysis and compliance.

The audit file is rotated daily.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Any

_AUDIT_DIR = Path(__file__).resolve().parents[3] / "data" / "audit"
_AUDIT_DIR.mkdir(parents=True, exist_ok=True)
_LOCK = RLock()


def _audit_path() -> Path:
    """Return today's audit file path."""
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return _AUDIT_DIR / f"broker_audit_{date_str}.jsonl"


def _params_hash(args: tuple[Any, ...], kwargs: dict[str, Any]) -> str:
    """Deterministic hash of call parameters for dedup / correlation."""
    # Exclude access_token from the hash for privacy
    sanitised = {k: v for k, v in kwargs.items() if k.lower() not in ("access_token", "api_secret")}
    raw = json.dumps((args, sanitised), sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def record_call(
    *,
    trace_id: str,
    method: str,
    status: str,
    latency_ms: float,
    params_hash: str | None = None,
    args: tuple[Any, ...] = (),
    kwargs: dict[str, Any] | None = None,
    error: str | None = None,
    extra: dict[str, Any] | None = None,
) -> None:
    """Record one broker API call to the audit trail.

    Args:
        trace_id: Correlating trace ID.
        method: KiteConnect method name (e.g. ``"place_order"``).
        status: ``"SUCCESS"``, ``"ERROR"``, ``"TIMEOUT"``, ``"REJECTED"``, ``"CIRCUIT_OPEN"``, ``"RATE_LIMITED"``.
        latency_ms: Wall-clock duration of the call in milliseconds.
        params_hash: Optional pre-computed hash; computed from *args*/*kwargs* if omitted.
        args: Positional args passed to the method.
        kwargs: Keyword args passed to the method.
        error: Error message if status is not ``"SUCCESS"``.
        extra: Additional structured fields to include (e.g. ``order_id``, ``symbol``).
    """
    ph = params_hash or _params_hash(args, kwargs or {})
    entry: dict[str, Any] = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "trace_id": trace_id,
        "method": method,
        "status": status,
        "latency_ms": round(latency_ms, 3),
        "params_hash": ph,
    }
    if error:
        entry["error"] = error
    if extra:
        entry.update(extra)

    with _LOCK:
        path = _audit_path()
        try:
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(entry, default=str, ensure_ascii=False) + "\n")
        except OSError:
            pass  # Fail-safe: don't crash the application if audit write fails


def read_today() -> list[dict[str, Any]]:
    """Read all audit records from today's file."""
    path = _audit_path()
    if not path.exists():
        return []
    with _LOCK:
        try:
            records: list[dict[str, Any]] = []
            with path.open("r", encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if line:
                        try:
                            records.append(json.loads(line))
                        except json.JSONDecodeError:
                            pass
            return records
        except OSError:
            return []


def summary() -> dict[str, Any]:
    """Return a summary of today's audit records."""
    records = read_today()
    total = len(records)
    if total == 0:
        return {"total_calls": 0}

    success_count = sum(1 for r in records if r.get("status") == "SUCCESS")
    error_count = total - success_count
    latencies = [r.get("latency_ms", 0) for r in records if isinstance(r.get("latency_ms"), (int, float))]
    avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
    sorted_lat = sorted(latencies)
    p95 = sorted_lat[int(len(sorted_lat) * 0.95)] if sorted_lat else 0.0
    p99 = sorted_lat[int(len(sorted_lat) * 0.99)] if sorted_lat else 0.0

    # Method breakdown
    by_method: dict[str, int] = {}
    for r in records:
        method = r.get("method", "unknown")
        by_method[method] = by_method.get(method, 0) + 1

    return {
        "total_calls": total,
        "success_count": success_count,
        "error_count": error_count,
        "error_rate_pct": round(error_count / total * 100, 2) if total > 0 else 0.0,
        "avg_latency_ms": round(avg_latency, 2),
        "p95_latency_ms": round(p95, 2),
        "p99_latency_ms": round(p99, 2),
        "by_method": by_method,
    }
