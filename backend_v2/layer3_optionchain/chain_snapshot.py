from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChainSnapshot:
    """Simple immutable value object for option-chain analysis snapshots."""

    symbol: str = ""
    spot: float | None = None
    atm: float | None = None
    expiry: str | None = None
    chain: list[dict[str, Any]] = field(default_factory=list)
    pcr: float = 1.0
    pcr_sentiment: str = "Neutral"
    max_pain: float | None = None
    flow_bias: float = 0.0
    gamma_zones: list[dict[str, Any]] = field(default_factory=list)
    expiry_state: str = "NORMAL_EXPIRY"
    chain_quality: dict[str, Any] | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "spot": self.spot,
            "atm": self.atm,
            "expiry": self.expiry,
            "chain": self.chain,
            "pcr": self.pcr,
            "pcr_sentiment": self.pcr_sentiment,
            "max_pain": self.max_pain,
            "flow_bias": self.flow_bias,
            "gamma_zones": self.gamma_zones,
            "expiry_state": self.expiry_state,
            "chain_quality": self.chain_quality,
            **self.metadata,
        }
