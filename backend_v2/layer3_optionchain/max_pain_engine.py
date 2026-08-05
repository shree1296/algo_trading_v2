from __future__ import annotations

from typing import Any


class MaxPainEngine:
    """Compute the max-pain estimate from an option-chain snapshot.

    Each chain row represents a single strike with both CE and PE data
    (ce_oi, pe_oi).  The engine expands each row into two virtual legs
    for the calculation:

        CE leg:  OI = ce_oi,  pain += OI * (strike - row_strike) when strike > row_strike
        PE leg:  OI = pe_oi,  pain += OI * (row_strike - strike) when strike < row_strike
    """

    def calculate_max_pain(self, chain: list[dict[str, Any]]) -> float:
        if not chain:
            return 0.0
        strikes = sorted({float(row["strike"]) for row in chain if row.get("strike") is not None})
        pain_map: dict[float, float] = {}
        for strike in strikes:
            total_pain = 0.0
            for row in chain:
                row_strike = row.get("strike")
                if row_strike is None:
                    continue
                row_strike_f = float(row_strike)

                # CE leg: loss for call buyers when price rises above strike
                ce_oi = float(row.get("ce_oi") or 0)
                if ce_oi > 0 and strike > row_strike_f:
                    total_pain += (strike - row_strike_f) * ce_oi

                # PE leg: loss for put buyers when price falls below strike
                pe_oi = float(row.get("pe_oi") or 0)
                if pe_oi > 0 and strike < row_strike_f:
                    total_pain += (row_strike_f - strike) * pe_oi

            pain_map[strike] = total_pain
        return min(pain_map, key=pain_map.get) if pain_map else 0.0
