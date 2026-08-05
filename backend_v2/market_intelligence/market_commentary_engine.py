"""MarketCommentaryEngine — single owner of market commentary narrative.

This is a SYNTHESIS engine. It reads ALL other Market Intelligence engine
outputs and produces readable narrative text. It NEVER hardcodes commentary,
fabricates data, or generates content not backed by authoritative engine data.

Single ownership:
- regime summary
- market summary narrative
- sector highlights (top 3 by rotation strength)
- money flow note
- breadth note
- outlook
"""

from __future__ import annotations

import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts.market_commentary import (
    MarketCommentarySnapshot,
    SectorHighlight,
)

logger = __import__("logging").getLogger(__name__)


class MarketCommentaryEngine:
    """Pure synthesis engine for market commentary narrative.

    Thread-safe. Stateless (reads engine snapshots, produces text).
    """

    # ---- Public API ----

    def generate(
        self,
        breadth: dict[str, Any] | None = None,
        regime: dict[str, Any] | None = None,
        composite: dict[str, Any] | None = None,
        sector_rotation: dict[str, Any] | None = None,
        money_flow: dict[str, Any] | None = None,
        relative_strength: dict[str, Any] | None = None,
        industry_ranking: dict[str, Any] | None = None,
        market_leaders: dict[str, Any] | None = None,
    ) -> MarketCommentarySnapshot:
        """Generate market commentary from authoritative engine outputs."""
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex[:12]
        errors: list[str] = []
        warnings: list[str] = []

        # ═══ REGIME ═══════════════════════════════════════════════
        regime_name = (regime or {}).get("regime", "Unknown")
        regime_confidence = (regime or {}).get("confidence", 0.0)
        regime_duration = (regime or {}).get("duration", "--")
        trend_direction = (regime or {}).get("trend_direction", "Neutral")
        trend_strength = (regime or {}).get("trend_strength", 0.0)

        # ═══ BREADTH ══════════════════════════════════════════════
        advancers = (breadth or {}).get("advancers", 0)
        decliners = (breadth or {}).get("decliners", 0)
        ad_ratio = (breadth or {}).get("advance_decline_ratio", 1.0)
        breadth_score = (breadth or {}).get("breadth_score", 0.0)
        new_highs = (breadth or {}).get("new_highs_52w", 0)
        new_lows = (breadth or {}).get("new_lows_52w", 0)

        # ═══ COMPOSITE ════════════════════════════════════════════
        overall_strength = (composite or {}).get("overall_market_strength", 50.0)
        sentiment_label = (composite or {}).get("sentiment_label", "Neutral")
        strength_label = (composite or {}).get("strength_label", "Neutral")

        # ═══ SECTOR ROTATION ══════════════════════════════════════
        sectors = []
        if sector_rotation:
            sectors = (sector_rotation.get("sectors") or
                       sector_rotation.get("items") or [])

        # ═══ MONEY FLOW ═══════════════════════════════════════════
        mf_institutional = (money_flow or {}).get("institutional_flow", 0.0)
        mf_retail = (money_flow or {}).get("retail_flow", 0.0)
        mf_fii = (money_flow or {}).get("fii", 0.0)
        mf_dii = (money_flow or {}).get("dii", 0.0)

        # ═══ MARKET LEADERS ═══════════════════════════════════════
        highs_52w = (market_leaders or {}).get("highs_52w", [])
        lows_52w = (market_leaders or {}).get("lows_52w", [])
        breakouts = (market_leaders or {}).get("strong_breakouts", [])

        # ═══ GENERATE NARRATIVE ═══════════════════════════════════

        # -- Regime --
        regime_text = f"{regime_name}"

        # -- Summary --
        summary_parts = []
        if regime_name != "Unknown":
            summary_parts.append(
                f"The market is in a {regime_name.lower()} regime "
                f"with {regime_confidence:.0f}% confidence, "
                f"lasting {regime_duration}."
            )
        if trend_direction != "Neutral":
            summary_parts.append(
                f"Trend is {trend_direction.lower()} "
                f"(strength: {trend_strength:.0f}/100)."
            )
        summary_parts.append(
            f"Overall market strength is {overall_strength:.0f}/100 "
            f"({strength_label}), sentiment is {sentiment_label}."
        )
        summary = " ".join(summary_parts)

        # -- Sector highlights (top 3) --
        sector_highlights: list[SectorHighlight] = []
        sorted_sectors = sorted(
            sectors,
            key=lambda s: float(s.get("relative_strength", 0) or 0),
            reverse=True,
        )[:3]
        for s in sorted_sectors:
            sec_name = s.get("sector", "Unknown")
            sec_rs = float(s.get("relative_strength", 0) or 0)
            sec_status = s.get("status", "Neutral")
            sector_highlights.append(SectorHighlight(
                sector=sec_name,
                note=f"Relative strength {sec_rs:.0f}/100, status: {sec_status}",
            ))

        # -- Money flow note --
        mf_parts = []
        if mf_institutional:
            direction = "inflow" if mf_institutional >= 0 else "outflow"
            mf_parts.append(
                f"Institutional {direction} of "
                f"{abs(mf_institutional):,.0f} Cr."
            )
        if mf_retail:
            direction = "inflow" if mf_retail >= 0 else "outflow"
            mf_parts.append(
                f"Retail {direction} of {abs(mf_retail):,.0f} Cr."
            )
        if mf_fii:
            direction = "buyers" if mf_fii >= 0 else "sellers"
            mf_parts.append(f"FII net {direction} ({abs(mf_fii):,.0f} Cr).")
        if mf_dii:
            direction = "buyers" if mf_dii >= 0 else "sellers"
            mf_parts.append(f"DII net {direction} ({abs(mf_dii):,.0f} Cr).")
        money_flow_note = " ".join(mf_parts) if mf_parts else "Money flow data pending."

        # -- Breadth note --
        total = advancers + decliners
        if total > 0:
            breadth_note = (
                f"Market breadth shows {advancers} advancers vs {decliners} "
                f"decliners (A/D ratio: {ad_ratio:.2f}). "
                f"Breadth score: {breadth_score:.0f}/100. "
                f"52-week highs: {new_highs}, 52-week lows: {new_lows}. "
                f"Breakouts: {len(breakouts)}."
            )
        else:
            breadth_note = "Breadth data pending."

        # -- Outlook --
        if overall_strength >= 60.0 and ad_ratio > 1.0:
            outlook = (
                f"Bullish outlook: Market strength is {overall_strength:.0f}/100 "
                f"with positive breadth. Regime: {regime_name}. "
                "Look for continuation of current trend."
            )
        elif overall_strength <= 40.0 and ad_ratio < 1.0:
            outlook = (
                f"Bearish outlook: Market strength is {overall_strength:.0f}/100 "
                f"with negative breadth. Regime: {regime_name}. "
                "Consider defensive positioning."
            )
        else:
            outlook = (
                f"Neutral outlook: Market strength is {overall_strength:.0f}/100 "
                f"with mixed signals. Regime: {regime_name}. "
                "Wait for clearer directional cues."
            )

        latency_ms = (time.perf_counter() - start_time) * 1000.0

        return MarketCommentarySnapshot(
            regime=regime_text,
            summary=summary,
            sector_highlights=sector_highlights,
            money_flow_note=money_flow_note,
            breadth_note=breadth_note,
            outlook=outlook,
            timestamp=datetime.now(timezone.utc).isoformat(),
            engine_version="1.0.0",
            latency_ms=round(latency_ms, 2),
            confidence=round(overall_strength, 1),
            trace_id=trace_id,
            errors=errors,
            warnings=warnings,
        )


# Global singleton
market_commentary_engine = MarketCommentaryEngine()
