from __future__ import annotations

from threading import RLock
from typing import Any

from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


class OpportunityAllocator:
    """Prioritize high-conviction opportunities for capital deployment.

    This class is the SINGLE backend owner of two calculations used by the
    Opportunities page:

      1. expected_value (EV)   — computed from probability * reward minus loss
                                 (win_rate * avg_win) - (loss_rate * avg_loss).
                                 EV is emitted on a 0–100 percent scale so it
                                 matches the frontend contract thresholds
                                 (EV filter: >5 / >8 / >10; table colour bands
                                 0/5/8; drawer renders as "%").
                                 Internal canonical key: ``expected_value``.
                                 API contract key:        ``expectedValue``.
                                 Both are set here ONCE. Everything downstream
                                 (mapper / projection / UI) reads — never
                                 re-computes.
      2. ranking               — opportunities sorted by EV * confidence.
                                 The order produced here is the authoritative
                                 rank consumed by GET /api/v1/opportunities.

    The OpportunitiesService read-model (projection) and the frontend NEVER
    re-compute EV or re-rank. They render exactly what this allocator emits.
    """

    def __init__(self) -> None:
        self._lock = RLock()

    @staticmethod
    def _compute_expected_value(item: dict[str, Any]) -> float:
        """Compute expected value as the single source of truth.

        Formula (risk-neutral expectancy):
            EV = (win_rate * average_win) - (loss_rate * average_loss)

        Where:
            win_rate   = probability / 100  (0..1)
            loss_rate  = 1 - win_rate
            average_win  = per-unit reward (target_distance / entry)
            average_loss = per-unit risk   (sl_distance / entry)

        Every term is read from the runtime payload (probability, entry,
        target, stop_loss). No frontend calculation exists for EV.
        """
        probability = _safe_float(item.get("probability"))
        confidence = _safe_float(item.get("confidence"))
        entry = _safe_float(item.get("entry"))
        target = _safe_float(item.get("target")) or _safe_float(item.get("target1"))
        stop_loss = _safe_float(item.get("stop_loss")) or _safe_float(item.get("stopLoss"))

        win_rate = min(max(probability / 100.0, 0.0), 1.0)
        loss_rate = 1.0 - win_rate

        # Per-unit reward and risk relative to entry
        if entry > 0 and target > 0:
            average_win = abs(target - entry) / entry
        else:
            average_win = 0.0

        if entry > 0 and stop_loss > 0:
            average_loss = abs(entry - stop_loss) / entry
        else:
            average_loss = 0.0

        ev = (win_rate * average_win) - (loss_rate * average_loss)
        # Confidence dampening: 50% base scale so a 50-confidence signal maps to
        # half its raw expectancy. This keeps EV comparable across the universe.
        ev = ev * (0.5 + confidence / 200.0)
        # Emit on a 0-100 percent scale so the value matches the frontend
        # contract thresholds (EV filter >5/>8/>10; table colour bands 0/5/8;
        # drawer renders as "%"). Ranking order is preserved (monotonic *100).
        return round(ev * 100.0, 2)

    def rank_all(self, payload: dict[str, Any] | None) -> list[dict[str, Any]]:
        """Enrich every opportunity with EV and return the full ranked list.

        This is the SINGLE backend owner of opportunity ranking order.
        GET /api/v1/opportunities consumes this exact order — the frontend
        never re-sorts or re-ranks.
        """
        with self._lock:
            opportunities = payload.get("opportunities", []) if payload else []
            enriched: list[dict[str, Any]] = []
            for item in opportunities:
                if not isinstance(item, dict):
                    continue
                item = dict(item)
                # Single owner of expected_value — always (re)computed here so
                # the API contract is deterministic and never stale.
                # Internal canonical key: expected_value (snake_case).
                # API contract key:       expectedValue (camelCase).
                # Both are written ONCE here so the mapper/projection/UI only
                # ever READ the value — they never re-compute or re-derive EV.
                ev = self._compute_expected_value(item)
                item["expected_value"] = ev
                item["expectedValue"] = ev
                enriched.append(item)

            enriched.sort(
                key=lambda item: _safe_float(item.get("expected_value"))
                * _safe_float(item.get("confidence", 0.0)),
                reverse=True,
            )
            return enriched

    def prioritize(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        """Capital-deployment view: top 5 ranked opportunities.

        Reuses the same single-owner ranking as ``rank_all``.
        """
        ranked = self.rank_all(payload)
        return {"prioritized_opportunities": ranked[:5]}
