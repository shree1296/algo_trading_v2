"""Money flow snapshot contract — single owner: MoneyFlowEngine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class SectorFlowItem:
    """Per-sector money flow entry produced by MoneyFlowEngine.

    Single owner: MoneyFlowEngine.
    sector flow is derived from real volume * price * signed daily change.
    """

    sector: str = ""
    flow: float = 0.0
    change: float = 0.0
    volume: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "sector": self.sector,
            "flow": self.flow,
            "change": self.change,
            "volume": self.volume,
        }


@dataclass(slots=True)
class MoneyFlowSnapshot:
    """Authoritative money flow snapshot produced by MoneyFlowEngine.

    Single owner: MoneyFlowEngine.

    FII / DII / institutional / retail / net buyers / net sellers are NOT
    computed from the Zerodha tick feed (no such data source). These fields
    are emitted as ``None`` and reported as RUNTIME LIMITATIONS. The engine
    NEVER fabricates them.

    Computed fields (real Zerodha lineage):
    - sector_flow: signed notional flow per sector = volume * ltp * sign(change)
    - cash_flow: aggregated notional flow across all sector indices
    - derivatives_flow: notional flow from option chain volume (when available)
    - index_flow: notional flow across all indices
    - overall money flow = cash_flow (signed)
    """

    institutional_flow: float | None = None   # RUNTIME LIMITATION — no data source
    retail_flow: float | None = None          # RUNTIME LIMITATION — no data source
    fii: float | None = None                  # RUNTIME LIMITATION — no data source
    dii: float | None = None                  # RUNTIME LIMITATION — no data source
    net_buyers: float | None = None           # RUNTIME LIMITATION — no data source
    net_sellers: float | None = None          # RUNTIME LIMITATION — no data source
    cash_flow: float = 0.0                    # computed: signed notional
    derivatives_flow: float = 0.0             # computed: option chain notional
    sector_flow: list[SectorFlowItem] = field(default_factory=list)
    index_flow: float = 0.0                   # computed: signed index notional
    overall_flow: float = 0.0                 # computed: aggregate signed flow
    volume_surge: float = 0.0                 # computed: avg volume surge factor
    capital_rotation: float = 0.0             # computed: rotation between sectors

    timestamp: str = ""
    engine_version: str = "1.0.0"
    latency_ms: float = 0.0
    confidence: float = 0.0
    trace_id: str = ""
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "institutional_flow": self.institutional_flow,
            "retail_flow": self.retail_flow,
            "fii": self.fii,
            "dii": self.dii,
            "net_buyers": self.net_buyers,
            "net_sellers": self.net_sellers,
            "cash_flow": self.cash_flow,
            "derivatives_flow": self.derivatives_flow,
            "sector_flow": [s.to_dict() for s in self.sector_flow],
            "index_flow": self.index_flow,
            "overall_flow": self.overall_flow,
            "volume_surge": self.volume_surge,
            "capital_rotation": self.capital_rotation,
            "timestamp": self.timestamp,
            "engine_version": self.engine_version,
            "latency_ms": self.latency_ms,
            "confidence": self.confidence,
            "trace_id": self.trace_id,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }

