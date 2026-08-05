from __future__ import annotations

from typing import Any


# PCR threshold constants — used to classify market sentiment from
# Put/Call ratio.  These are module-level constants so a future
# learning engine can tune them dynamically by reassigning them
# at runtime (or via dependency injection).
#
# Current values (standard options-market thresholds):
#   >= PCR_BULLISH_THRESHOLD  → Bullish
#   <= PCR_BEARISH_THRESHOLD  → Bearish
#   in between                → Neutral
PCR_BULLISH_THRESHOLD = 1.2
PCR_BEARISH_THRESHOLD = 0.8


class PcrEngine:
    """Compute PCR snapshots for option-chain intelligence only."""

    def calculate_chain_pcr(self, chain: list[dict[str, Any]]) -> dict[str, Any]:
        ce_oi = max(1, sum((row.get("ce_oi") or 0) for row in chain))
        pe_oi = max(1, sum((row.get("pe_oi") or 0) for row in chain))
        weighted_pcr = round(pe_oi / ce_oi, 2)
        return {"weighted_pcr": weighted_pcr, "total_ce": ce_oi, "total_pe": pe_oi}

    def compute_pcr_snapshot(self, chain: list[dict[str, Any]], spot: float | None = None) -> dict[str, Any]:
        if not chain:
            # No data: return None for PCR and sentiment, not fabricated values.
            return {
                "pcr": None,
                "sentiment": None,
                "raw": None,
                "details": {
                    "weighted_pcr": None,
                    "total_ce": 0,
                    "total_pe": 0,
                },
            }

        pcr_data = self.calculate_chain_pcr(chain)
        raw_pcr = pcr_data["weighted_pcr"]
        if raw_pcr >= PCR_BULLISH_THRESHOLD:
            sentiment = "Bullish"
        elif PCR_BEARISH_THRESHOLD < raw_pcr <= PCR_BULLISH_THRESHOLD:
            sentiment = "Neutral"
        else:
            sentiment = "Bearish"
        return {"pcr": raw_pcr, "sentiment": sentiment, "raw": raw_pcr, "details": pcr_data}