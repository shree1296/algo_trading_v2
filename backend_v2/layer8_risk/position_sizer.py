from __future__ import annotations


class PositionSizer:
    """Size a trade relative to the configured risk budget."""

    def __init__(self, risk_per_trade: float = 0.02) -> None:
        self.risk_per_trade = risk_per_trade
