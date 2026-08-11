"""EVRrepository — Layer 19 persistence for expected-value records.

Stores EV outcomes so the Learning engine (L14) and Research engine (L21) can
calibrate probabilities and refine average-win / average-loss estimates. This
repository is the ONLY owner of EV persistence. Append-only, time-keyed.
"""

from __future__ import annotations

import threading
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class EVRepository:
    """In-memory append-only store of EV records (backed by time key).

    In production this can be swapped for a durable store (SQLite/Postgres)
    without changing the owner contract. Kept in-memory for Phase 1 additivity.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._records: list[dict[str, Any]] = []
        self._by_opportunity: dict[str, list[dict[str, Any]]] = {}

    def save(self, record: dict[str, Any]) -> str:
        """Persist an EV record. Returns the record id."""
        with self._lock:
            record = dict(record)
            record.setdefault("recorded_at", time.time())
            record.setdefault(
                "recorded_at_iso", datetime.now(timezone.utc).isoformat()
            )
            opp_id = record.get("opportunity_id") or record.get("opportunityId") or "unknown"
            record["record_id"] = f"ev_{int(time.time() * 1000)}_{len(self._records)}"
            self._records.append(record)
            self._by_opportunity.setdefault(str(opp_id), []).append(record)
            return record["record_id"]

    def recent(self, limit: int = 100) -> list[dict[str, Any]]:
        """Return the most recent EV records."""
        with self._lock:
            return list(self._records[-limit:])

    def for_opportunity(self, opportunity_id: str) -> list[dict[str, Any]]:
        """Return all EV records for an opportunity."""
        with self._lock:
            return list(self._by_opportunity.get(str(opportunity_id), []))

    def get_decision_trace(self, decision_trace_id: str) -> dict[str, Any] | None:
        """Resolve a DecisionTrace artifact by its exact artifact identity.
 
        Deterministic lookup keyed by ``DecisionTrace.trace_id``
        (``record["decision_trace"]["trace_id"]``). Returns the single matching
        DecisionTrace artifact dict when exactly one exists, ``None`` when zero
        exist, and raises ``RuntimeError`` when more than one exists
        (integrity failure — an artifact id must be unique; never select
        arbitrarily). ``lifecycle_trace_id`` is NOT used as a selector.
        """
        with self._lock:
            matches = []
            for record in self._records:
                trace = record.get("decision_trace")
                if (
                    isinstance(trace, dict)
                    and trace.get("trace_id") == decision_trace_id
                ):
                    matches.append(trace)
            if len(matches) > 1:
                raise RuntimeError(
                    f"Integrity failure: {len(matches)} DecisionTraces share "
                    f"trace_id={decision_trace_id!r}; refusing to select arbitrarily"
                )
            return matches[0] if matches else None

    def history_stats(self) -> dict[str, Any]:
        """Aggregate historical win_rate / avg_win / avg_loss for calibration.

        This is aggregation of stored EV records — the EV formula itself is
        owned by the EV Engine. Returns zero-based stats when no records exist.
        """
        with self._lock:
            if not self._records:
                return {
                    "count": 0,
                    "win_rate": 0.0,
                    "avg_win": 0.0,
                    "avg_loss": 0.0,
                    "positive_ev_ratio": 0.0,
                }
            wins = [r for r in self._records if r.get("outcome") == "win"]
            losses = [r for r in self._records if r.get("outcome") == "loss"]
            win_rate = len(wins) / max(len(self._records), 1)
            avg_win = (
                sum(float(r.get("average_win") or 0.0) for r in wins) / len(wins)
                if wins else 0.0
            )
            avg_loss = (
                sum(float(r.get("average_loss") or 0.0) for r in losses) / len(losses)
                if losses else 0.0
            )
            positive_ev = [r for r in self._records if (r.get("ev") or 0.0) > 0]
            return {
                "count": len(self._records),
                "win_rate": round(win_rate, 4),
                "avg_win": round(avg_win, 4),
                "avg_loss": round(avg_loss, 4),
                "positive_ev_ratio": round(len(positive_ev) / max(len(self._records), 1), 4),
            }

    def count(self) -> int:
        with self._lock:
            return len(self._records)
