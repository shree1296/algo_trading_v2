"""OpportunityAllocator — Layer 19 owner of opportunity ranking order.

The EV formula itself is owned by the EV Engine (``ev_engine.py``). This
allocator CONSUMES EV from the EV Engine and is the SINGLE owner of the
ranking ORDER (sort by EV). It is enhanced (not replaced): the existing
``rank_all`` / ``prioritize`` signatures and the ``expected_value`` /
``expectedValue`` API contract keys are preserved for backward compatibility.

Ownership:
  - EV computation   -> EVEngine (single owner, F_EV)
  - Ranking order    -> OpportunityAllocator (this class)
"""

from __future__ import annotations

import threading
from typing import Any

from backend_v2.core.logger import get_logger

from .ev_engine import EVEngine

logger = get_logger(__name__)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


class OpportunityAllocator:
    """Prioritize opportunities for capital deployment by EV (EV-first)."""

    def __init__(self, ev_engine: EVEngine | None = None) -> None:
        self._lock = threading.RLock()
        # EV is computed by the single-owner EV Engine; this allocator only
        # reads it. Backward compatible: if no ev_engine is provided, we create
        # one, but in production LifecycleManager injects the canonical instance.
        self.ev_engine = ev_engine or EVEngine()

    def rank_all(
        self,
        payload: dict[str, Any] | None,
        decision_artifact_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Enrich every opportunity with EV (EV Engine) and rank by EV.

        This is the SINGLE backend owner of opportunity ranking order.
        GET /api/v1/opportunities consumes this exact order — the frontend
        never re-sorts or re-ranks. EV is produced by the EV Engine; this
        allocator only reads it for ordering.

        The `decision_artifact_id` is propagated to EVEngine for deterministic
        DecisionTrace identity. If not provided, EVEngine falls back to its
        default identity logic.
        """
        with self._lock:
            opportunities = payload.get("opportunities", []) if payload else []
            enriched: list[dict[str, Any]] = []
            for item in opportunities:
                if not isinstance(item, dict):
                    continue
                item = dict(item)
                # Single owner of EV: the EV Engine.
                enriched_item = self.ev_engine.enrich(item, decision_artifact_id)
                enriched.append(enriched_item)

            # Rank by EV (EV-first). Confidence is a secondary tie-breaker.
            enriched.sort(
                key=lambda item: (
                    _safe_float(item.get("expected_value")),
                    _safe_float(item.get("confidence", 0.0)),
                ),
                reverse=True,
            )
            return enriched

    def prioritize(
        self,
        payload: dict[str, Any] | None,
        decision_artifact_id: str | None = None,
    ) -> dict[str, Any]:
        """Capital-deployment view: top 5 ranked opportunities.

        Reuses the same single-owner ranking as ``rank_all``.
        """
        ranked = self.rank_all(payload, decision_artifact_id)
        return {"prioritized_opportunities": ranked[:5]}