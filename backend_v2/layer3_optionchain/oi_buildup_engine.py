from __future__ import annotations

from typing import Any


class OiBuildupEngine:
    """Compute directional OI buildup and flow bias for the chain."""

    def calculate_oi_build_up_bias(self, chain: list[dict[str, Any]], spot: float | None) -> float:
        if spot is None:
            return 0.0
        higher_strikes_oi = sum((row.get("oi") or ((row.get("ce_oi") or 0) + (row.get("pe_oi") or 0))) for row in chain if row.get("strike") is not None and float(row["strike"]) > float(spot))
        lower_strikes_oi = sum((row.get("oi") or ((row.get("ce_oi") or 0) + (row.get("pe_oi") or 0))) for row in chain if row.get("strike") is not None and float(row["strike"]) < float(spot))
        return lower_strikes_oi - higher_strikes_oi
