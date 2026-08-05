from __future__ import annotations

import math
from statistics import NormalDist


class IvEngine:
    """Black-Scholes-based implied-volatility solver for option-chain analytics."""

    def calculate_bs(self, spot: float, strike: float, time_to_expiry: float, risk_free: float, sigma: float, option_type: str = "CE") -> dict[str, float]:
        # Guard against zero/negative spot or strike — math.log would raise ValueError.
        # Normally impossible with real market data, but defensive code is cheap.
        if spot <= 0 or strike <= 0:
            return {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "iv": 0.01}
        if time_to_expiry <= 0 or sigma <= 0:
            return {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0, "iv": round(sigma * 100, 2)}
        d1 = (math.log(spot / strike) + (risk_free + 0.5 * sigma * sigma) * time_to_expiry) / (sigma * math.sqrt(time_to_expiry))
        d2 = d1 - sigma * math.sqrt(time_to_expiry)
        norm = NormalDist()
        if option_type == "CE":
            delta = norm.cdf(d1)
            theta = -(spot * norm.pdf(d1) * sigma / (2 * math.sqrt(time_to_expiry))) - risk_free * strike * math.exp(-risk_free * time_to_expiry) * norm.cdf(d2)
        else:
            delta = norm.cdf(d1) - 1
            theta = -(spot * norm.pdf(d1) * sigma / (2 * math.sqrt(time_to_expiry))) + risk_free * strike * math.exp(-risk_free * time_to_expiry) * norm.cdf(-d2)
        gamma = norm.pdf(d1) / (spot * sigma * math.sqrt(time_to_expiry))
        vega = spot * norm.pdf(d1) * math.sqrt(time_to_expiry)
        return {"delta": round(delta, 3), "gamma": round(gamma, 6), "theta": round(theta / 365, 3), "vega": round(vega / 100, 3), "iv": round(sigma * 100, 2)}

    def calculate_iv(self, price: float, spot: float, strike: float, time_to_expiry: float, risk_free: float, option_type: str = "CE") -> float:
        # Guard against zero/negative inputs that would break math.log(spot / strike).
        if spot <= 0 or strike <= 0:
            return 0.01
        sigma = 0.2
        for _ in range(20):
            greeks = self.calculate_bs(spot, strike, time_to_expiry, risk_free, sigma, option_type)
            d1 = (math.log(spot / strike) + (risk_free + 0.5 * sigma * sigma) * time_to_expiry) / (sigma * math.sqrt(time_to_expiry))
            d2 = d1 - sigma * math.sqrt(time_to_expiry)
            norm = NormalDist()
            if option_type == "CE":
                curr_price = spot * norm.cdf(d1) - strike * math.exp(-risk_free * time_to_expiry) * norm.cdf(d2)
            else:
                curr_price = strike * math.exp(-risk_free * time_to_expiry) * norm.cdf(-d2) - spot * norm.cdf(-d1)
            diff = price - curr_price
            if abs(diff) < 0.001:
                return sigma
            vega = spot * norm.pdf(d1) * math.sqrt(time_to_expiry)
            if vega < 0.0001:
                break
            sigma = sigma + diff / vega
        return max(0.01, sigma)
