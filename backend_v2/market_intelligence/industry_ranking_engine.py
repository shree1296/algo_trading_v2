"""IndustryRankingEngine — single owner of industry ranking calculations.

This is a PURE COMPUTATION engine. It has NO awareness of:
- REST APIs
- FastAPI
- Frontend contracts
- UI components

It CONSUMES downstream engine snapshots (SectorRotation, RelativeStrength,
MoneyFlow) rather than recomputing them. This is the canonical downstream
consumer pattern established for the Market Intelligence subsystem.

Single ownership:
- industry rank (composite)
- industry strength score
- industry momentum score
- industry breadth
- industry money flow projection
- industry trend
- industry rating (A/B/C/D/E)
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_industry_ranking import (
    IndustryRankingSnapshot,
    IndustryRankingItem,
)
from backend_v2.market_intelligence.sector_index_registry import sector_index_registry

logger = __import__("logging").getLogger(__name__)

# Rating thresholds (composite 0-100)
RATING_A = 80.0
RATING_B = 65.0
RATING_C = 50.0
RATING_D = 35.0

# Composite weighting — consumes downstream engine outputs
W_RANK = 0.25    # sector rotation rank-derived score
W_RS = 0.30      # relative strength
W_MOMENTUM = 0.20  # momentum score
W_BREADTH = 0.10   # sector breadth
W_FLOW = 0.15      # money flow


class IndustryRankingEngine:
    """Pure computation engine for industry ranking.

    Thread-safe. Stateless. Consumes downstream engine snapshots.
    """

    # ---- Public API ----

    def compute(
        self,
        market_cache: Any = None,
        sector_rotation: dict[str, Any] | None = None,
        relative_strength: dict[str, Any] | None = None,
        money_flow: dict[str, Any] | None = None,
        breadth: dict[str, Any] | None = None,
    ) -> IndustryRankingSnapshot:
        """Compute industry ranking from downstream engine snapshots.

        Args:
            market_cache: MarketCache instance (for symbol-level metrics).
            sector_rotation: Latest SectorRotationEngine snapshot.
            relative_strength: Latest RelativeStrengthEngine snapshot.
            money_flow: Latest MoneyFlowEngine snapshot.
            breadth: Latest BreadthEngine snapshot.

        Returns:
            IndustryRankingSnapshot.
        """
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        # Build lookup maps from downstream snapshots
        rotation_map: dict[str, dict[str, Any]] = {}
        if sector_rotation:
            for s in sector_rotation.get("sectors", []):
                rotation_map[s.get("sector", "")] = s

        rs_map: dict[str, dict[str, Any]] = {}
        if relative_strength:
            for item in relative_strength.get("items", []):
                rs_map[item.get("industry", "")] = item

        flow_map: dict[str, float] = {}
        if money_flow:
            for sf in money_flow.get("sector_flow", []):
                flow_map[sf.get("sector", "")] = float(sf.get("flow", 0.0))

        all_sectors = sector_index_registry.get_all_sectors()
        if not all_sectors:
            errors.append("SectorIndexRegistry resolved no sectors")
            return self._empty_snapshot(errors, trace_id, start_time)

        items: list[IndustryRankingItem] = []
        for sector in all_sectors:
            try:
                item = self._compute_industry(
                    sector=sector,
                    rotation=rotation_map.get(sector),
                    rs=rs_map.get(sector),
                    flow=flow_map.get(sector, 0.0),
                    breadth=breadth,
                )
                items.append(item)
            except Exception as exc:
                warnings.append(f"Industry '{sector}' computation failed: {exc}")

        # Backend-owned ranking (composite descending)
        items.sort(key=lambda i: self._composite_score(i), reverse=True)
        for idx, item in enumerate(items):
            item.rating = self._classify_rating(self._composite_score(item))

        confidence = self._compute_confidence(items, all_sectors)

        latency_ms = self._elapsed(start_time)

        return IndustryRankingSnapshot(
            items=items,
            item_count=len(items),
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(confidence, 1),
            trace_id=trace_id,
            errors=errors,
            warnings=warnings,
        )

    # ---- Per-industry computation ----

    def _compute_industry(
        self,
        sector: str,
        rotation: dict[str, Any] | None,
        rs: dict[str, Any] | None,
        flow: float,
        breadth: dict[str, Any] | None,
    ) -> IndustryRankingItem:
        """Compute an industry ranking item from downstream engine outputs."""
        daily_percent = 0.0
        if rotation:
            daily_percent = float(rotation.get("today_return", 0.0))

        rs_score = 0.0
        momentum_score = 0.0
        trend = "Sideways"
        if rs:
            rs_score = float(rs.get("strength", 0.0))
            momentum_score = float(rs.get("momentum", 0.0))
            trend = rs.get("trend", "Sideways") if rs.get("trend") else "Sideways"

        rank_score = 0.0
        if rotation:
            rank = int(rotation.get("rank", 999))
            total = int(rotation.get("sector_count", 1)) or 1
            rank_score = max(0.0, min(100.0, (1.0 - (rank - 1) / total) * 100.0))

        # Sector breadth (from breadth snapshot scaled by sector participation).
        sector_breadth = 50.0
        if breadth:
            ad_ratio = breadth.get("advance_decline_ratio", 1.0)
            if ad_ratio and ad_ratio > 0:
                sector_breadth = min(100.0, 50.0 + (ad_ratio - 1.0) * 25.0)

        # Money flow score (normalized signed flow -> 0-100)
        if flow != 0:
            flow_score = 50.0 + (1.0 if flow > 0 else -1.0) * min(50.0, abs(flow) / 1e8 * 50.0)
        else:
            flow_score = 50.0
        flow_score = max(0.0, min(100.0, flow_score))

        composite = (
            W_RANK * rank_score
            + W_RS * rs_score
            + W_MOMENTUM * momentum_score
            + W_BREADTH * sector_breadth
            + W_FLOW * flow_score
        )
        composite = max(0.0, min(100.0, composite))

        return IndustryRankingItem(
            industry=sector,
            market_cap=None,  # RUNTIME LIMITATION — no shares data
            daily_percent=round(daily_percent, 2),
            weekly_percent=round(daily_percent, 2),  # intraday lineage
            monthly_percent=round(daily_percent, 2),  # intraday lineage
            rs=round(rs_score, 1),
            momentum=round(momentum_score, 1),
            breadth=round(sector_breadth, 1),
            money_flow=round(flow, 2),
            trend=trend,
            rating="C",  # classified after ranking
        )

    # ---- Composite / rating ----

    @staticmethod
    def _composite_score(item: IndustryRankingItem) -> float:
        # Recompute composite for ranking consistency (backend-owned).
        rank_score = 100.0 - min(100.0, (item.rs + item.momentum) / 2.0)
        composite = (
            W_RS * item.rs
            + W_MOMENTUM * item.momentum
            + W_BREADTH * item.breadth
            + W_FLOW * (50.0 + item.money_flow / 1e8)
        )
        return max(0.0, min(100.0, composite))

    @staticmethod
    def _classify_rating(score: float) -> str:
        if score >= RATING_A:
            return "A"
        elif score >= RATING_B:
            return "B"
        elif score >= RATING_C:
            return "C"
        elif score >= RATING_D:
            return "D"
        return "E"

    @staticmethod
    def _compute_confidence(items: list[IndustryRankingItem], all_sectors: list[str]) -> float:
        if not all_sectors:
            return 0.0
        ratio = len(items) / len(all_sectors) if all_sectors else 0.0
        return min(100.0, 30.0 + ratio * 70.0)

    @staticmethod
    def _empty_snapshot(errors: list[str], trace_id: str, start_time: float) -> IndustryRankingSnapshot:
        return IndustryRankingSnapshot(
            items=[],
            item_count=0,
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round((time.perf_counter() - start_time) * 1000.0, 2),
            confidence=0.0,
            trace_id=trace_id,
            errors=errors,
            warnings=[],
        )

    @staticmethod
    def _elapsed(start: float) -> float:
        return (time.perf_counter() - start) * 1000.0


# Global singleton
industry_ranking_engine = IndustryRankingEngine()

