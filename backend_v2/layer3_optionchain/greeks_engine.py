from __future__ import annotations

from .iv_engine import IvEngine


class GreeksEngine:
    """Expose Greeks values using the IV engine.

    When a pre-computed IV is supplied via `iv`, the engine skips the
    Newton-Raphson solver and computes greeks directly — eliminating
    redundant IV computation when the caller already calculated it.
    """

    def __init__(self) -> None:
        self.iv_engine = IvEngine()

    def calculate_greeks(self, price: float, spot: float, strike: float, time_to_expiry: float, risk_free: float, option_type: str = "CE", iv: float | None = None) -> dict[str, float]:
        if iv is None:
            iv = self.iv_engine.calculate_iv(price, spot, strike, time_to_expiry, risk_free, option_type)
        greeks = self.iv_engine.calculate_bs(spot, strike, time_to_expiry, risk_free, iv, option_type)
        greeks["iv"] = round(iv * 100, 2)
        return greeks
