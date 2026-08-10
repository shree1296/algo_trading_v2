"""CapitalCompetition — Layer 19 portfolio-wide capital allocation.

Enhances the trade-centric allocation into portfolio-wide optimization. Every
risk-approved opportunity is EV-enriched (via the EV Engine), then capital is
allocated greedily down the EV-ranked list until portfolio capital, exposure
ceiling, and per-sector/per-index budgets are exhausted. Highest-EV
opportunities receive capital first; low/negative-EV opportunities receive none.

Ownership:
  - EV computation         -> EVEngine (single owner)
  - Ranking order          -> OpportunityAllocator / this engine (EV-first)
  - Capital per opportunity -> CapitalCompetition (single owner)
"""

from __future__ import annotations

import threading
from typing import Any

from backend_v2.core.logger import get_logger

from .ev_engine import EVEngine
from .expected_value_models import ExpectedValueResult

logger = get_logger(__name__)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


class CapitalCompetition:
    """Portfolio-aware, EV-ranked capital allocation across opportunities."""

    def __init__(
        self,
        ev_engine: EVEngine | None = None,
        max_exposure_pct: float = 0.80,
        max_per_sector_pct: float = 0.30,
        max_per_trade_pct: float = 0.20,
        total_capital: float = 1_000_000.0,
    ) -> None:
        self._lock = threading.RLock()
        self.ev_engine = ev_engine or EVEngine()
        self.max_exposure_pct = max_exposure_pct
        self.max_per_sector_pct = max_per_sector_pct
        self.max_per_trade_pct = max_per_trade_pct
        self.total_capital = total_capital

    def compete(
        self,
        payload: dict[str, Any] | None,
    ) -> dict[str, Any]:
        """Allocate capital across the EV-ranked opportunity universe.

        Payload keys:
          - ``opportunities`` : list of opportunity dicts (risk-approved)
          - ``total_capital`` : float (optional, else self.total_capital)
          - ``max_exposure_pct`` : float (optional)
          - ``portfolio_exposure`` : float (already-deployed capital, optional)

        Returns:
          {
            "allocated": [ {opportunity fields + ev + priority + capital} ... ],
            "summary": { total_capital, allocatable, allocated_total, exposure_pct,
                         rejected_count, negative_ev_count },
            "unallocated": [ ... opportunities receiving no capital ... ]
          }
        """
        with self._lock:
            if not payload or not isinstance(payload, dict):
                return {
                    "allocated": [],
                    "unallocated": [],
                    "summary": {"total_capital": self.total_capital, "allocatable": 0.0, "allocated_total": 0.0, "exposure_pct": 0.0, "rejected_count": 0, "negative_ev_count": 0},
                }

            opportunities = payload.get("opportunities", [])
            if not isinstance(opportunities, list):
                opportunities = []

            total_capital = _safe_float(payload.get("total_capital"), self.total_capital)
            max_exposure_pct = _safe_float(payload.get("max_exposure_pct"), self.max_exposure_pct)
            portfolio_exposure = _safe_float(payload.get("portfolio_exposure"))

            # 1. EV-enrich every opportunity (single owner: EV Engine).
            enriched: list[dict[str, Any]] = []
            for item in opportunities:
                if not isinstance(item, dict):
                    continue
                ev_result = self.ev_engine.compute_ev(item)
                enriched_item = self.ev_engine.enrich(item)
                enriched_item["_ev_result"] = ev_result
                enriched.append(enriched_item)

            # 2. Filter: drop negative-EV and risk-rejected opportunities.
            allocatable_capital = total_capital - portfolio_exposure
            exposure_ceiling = total_capital * max_exposure_pct
            remaining = exposure_ceiling - portfolio_exposure

            eligible: list[dict[str, Any]] = []
            rejected_count = 0
            negative_ev_count = 0
            for item in enriched:
                ev = _safe_float(item.get("expected_value"))
                decision = str(item.get("decision") or "MONITOR")
                if ev <= 0:
                    negative_ev_count += 1
                    continue
                if decision == "REJECT":
                    rejected_count += 1
                    continue
                eligible.append(item)

            # 3. Sort by EV descending (EV-first ranking).
            eligible.sort(
                key=lambda item: _safe_float(item.get("expected_value")),
                reverse=True,
            )

            # 4. Greedily allocate capital down the EV-ranked list.
            allocated: list[dict[str, Any]] = []
            unallocated: list[dict[str, Any]] = []
            sector_spend: dict[str, float] = {}
            allocated_total = 0.0

            max_trade_capital = total_capital * self.max_per_trade_pct

            for priority, item in enumerate(eligible, start=1):
                if remaining <= 0:
                    unallocated.append(item)
                    continue

                sector = str(item.get("sector") or item.get("instrument") or "UNKNOWN")
                sector_spent = sector_spend.get(sector, 0.0)
                sector_ceiling = total_capital * self.max_per_sector_pct
                sector_room = max(0.0, sector_ceiling - sector_spent)

                # Capital for this trade = min(per-trade cap, remaining, sector room).
                capital = min(max_trade_capital, remaining, sector_room)
                if capital <= 0:
                    unallocated.append(item)
                    continue

                item["priority"] = priority
                item["capital"] = round(capital, 3)
                item["capital_percent"] = round(capital / total_capital * 100.0, 2)
                allocated.append(item)
                allocated_total += capital
                remaining -= capital
                sector_spend[sector] = sector_spent + capital

            exposure_pct = round((portfolio_exposure + allocated_total) / max(total_capital, 1.0) * 100.0, 2)

            summary = {
                "total_capital": round(total_capital, 3),
                "allocatable_capital": round(allocatable_capital, 3),
                "allocated_total": round(allocated_total, 3),
                "exposure_pct": exposure_pct,
                "max_exposure_pct": max_exposure_pct,
                "rejected_count": rejected_count,
                "negative_ev_count": negative_ev_count,
                "allocated_count": len(allocated),
                "unallocated_count": len(unallocated),
            }

            return {
                "allocated": allocated,
                "unallocated": unallocated,
                "summary": summary,
            }
