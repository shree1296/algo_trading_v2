from __future__ import annotations

import math
from typing import Optional, Dict, Any


class StopLossEngine:
    """
    Advanced stop-loss engine that computes dynamic stop-loss levels based on
    market conditions and option Greeks.

    The engine incorporates:
        - ATR (Average True Range) for volatility-based stops.
        - Implied volatility for broader market volatility.
        - Gamma to adjust for option convexity.
        - Market regime (bull/bear/neutral) to adapt to trend.
        - Option premium relative to underlying to gauge risk.
        - Underlying price for percentage calculations.

    The final stop-loss is a combination of these factors, designed to be
    adaptive and risk-aware.
    """

    def __init__(
        self,
        default_atr_multiplier: float = 2.0,
        default_volatility_multiplier: float = 2.0,
        default_gamma_adjustment: float = 0.1,
        default_regime_adjustments: Optional[Dict[str, float]] = None,
        min_stop_pct: float = 0.01,
        max_stop_pct: float = 0.20,
    ) -> None:
        """
        Initialize the StopLossEngine with default parameters.

        Args:
            default_atr_multiplier: Multiplier applied to ATR when converting to a stop percentage.
            default_volatility_multiplier: Multiplier for implied volatility.
            default_gamma_adjustment: Sensitivity factor for gamma adjustments.
            default_regime_adjustments: Mapping of regime names to base stop percentages.
            min_stop_pct: Minimum allowable stop percentage (e.g., 1%).
            max_stop_pct: Maximum allowable stop percentage (e.g., 20%).
        """
        self.default_atr_multiplier = default_atr_multiplier
        self.default_volatility_multiplier = default_volatility_multiplier
        self.default_gamma_adjustment = default_gamma_adjustment
        self.default_regime_adjustments = default_regime_adjustments or {
            "bull": 0.02,
            "bear": 0.05,
            "neutral": 0.03,
        }
        self.min_stop_pct = min_stop_pct
        self.max_stop_pct = max_stop_pct

    def calculate(
        self,
        entry_price: float,
        stop_loss_pct: Optional[float] = None,
        atr: Optional[float] = None,
        volatility: Optional[float] = None,
        gamma: Optional[float] = None,
        regime: Optional[str] = None,
        option_premium: Optional[float] = None,
        underlying_price: Optional[float] = None,
    ) -> float:
        """
        Compute the stop-loss price given the trade entry and market parameters.

        The method builds a base stop percentage from either a provided
        `stop_loss_pct` or from the regime-based default. It then adjusts
        this percentage using ATR, volatility, gamma, and option premium
        to arrive at a final stop-loss price.

        Args:
            entry_price: The price at which the position is entered.
            stop_loss_pct: Optional explicit stop-loss percentage (e.g., 0.02 for 2%).
            atr: Average True Range (in price units) for the underlying.
            volatility: Implied volatility (as a decimal, e.g., 0.25 for 25%).
            gamma: Option gamma (positive for long options, negative for short).
            regime: Market regime indicator ('bull', 'bear', 'neutral').
            option_premium: Premium paid/received for the option position.
            underlying_price: Current price of the underlying asset.

        Returns:
            The stop-loss price (absolute level) for the position.
        """
        # 1. Determine base stop percentage
        if stop_loss_pct is not None:
            base_pct = stop_loss_pct
        else:
            # Fallback to regime-based default, else a global default
            base_pct = self.default_regime_adjustments.get(
                regime, 0.02  # default to 2% if regime unknown
            )

        # 2. Adjust for ATR
        if atr is not None and entry_price > 0:
            atr_pct = (atr / entry_price) * self.default_atr_multiplier
            # Use the wider of the base and ATR stop to avoid being stopped out by normal noise
            base_pct = max(base_pct, atr_pct)

        # 3. Adjust for implied volatility
        if volatility is not None:
            vol_pct = volatility * self.default_volatility_multiplier
            base_pct = max(base_pct, vol_pct)

        # 4. Adjust for gamma (convexity effect)
        if gamma is not None:
            # Positive gamma means option delta accelerates; we may need a wider stop.
            # Negative gamma (short options) may benefit from tighter stops.
            # This is a simplified linear adjustment; in practice gamma decay matters.
            gamma_adjust = gamma * self.default_gamma_adjustment
            base_pct += gamma_adjust

        # 5. Adjust for option premium relative to underlying
        if option_premium is not None and underlying_price is not None and underlying_price > 0:
            premium_pct = option_premium / underlying_price
            # If premium is significant, the stop should at least cover that cost
            base_pct = max(base_pct, premium_pct * 0.5)

        # 6. Clamp the stop percentage to reasonable bounds
        base_pct = max(self.min_stop_pct, min(self.max_stop_pct, base_pct))

        # 7. Calculate stop-loss price
        stop_loss_price = entry_price * (1 - base_pct)
        return stop_loss_price

    def calculate_atr_stop(
        self, entry_price: float, atr: float, multiplier: Optional[float] = None
    ) -> float:
        """
        Convenience method to compute a pure ATR-based stop-loss.

        Args:
            entry_price: Entry price.
            atr: Average True Range value.
            multiplier: Multiplier for ATR (defaults to self.default_atr_multiplier).

        Returns:
            Stop-loss price using entry - multiplier * ATR.
        """
        mult = multiplier or self.default_atr_multiplier
        return entry_price - mult * atr

    def calculate_volatility_stop(
        self, entry_price: float, volatility: float, multiplier: Optional[float] = None
    ) -> float:
        """
        Convenience method for a volatility-based stop.

        Args:
            entry_price: Entry price.
            volatility: Implied volatility as a decimal.
            multiplier: Multiplier for volatility (defaults to self.default_volatility_multiplier).

        Returns:
            Stop-loss price = entry * (1 - multiplier * volatility).
        """
        mult = multiplier or self.default_volatility_multiplier
        return entry_price * (1 - mult * volatility)

    def combine_factors(
        self,
        entry_price: float,
        atr_stop: Optional[float] = None,
        vol_stop: Optional[float] = None,
        gamma_stop: Optional[float] = None,
        premium_stop: Optional[float] = None,
        regime_stop: Optional[float] = None,
        method: str = "max",
    ) -> float:
        """
        Combine multiple stop-loss levels using a specified aggregation method.

        This is useful if you have pre-computed stops from different factors.

        Args:
            entry_price: Entry price (for fallback).
            atr_stop: Stop level from ATR.
            vol_stop: Stop level from volatility.
            gamma_stop: Stop level from gamma adjustment.
            premium_stop: Stop level from option premium.
            regime_stop: Stop level from regime.
            method: Aggregation method: 'max', 'min', 'mean', 'weighted'.

        Returns:
            The combined stop-loss price.
        """
        stops = [s for s in [atr_stop, vol_stop, gamma_stop, premium_stop, regime_stop] if s is not None]
        if not stops:
            # Fallback to a default 2% stop from entry price
            return entry_price * 0.98

        if method == "max":
            return max(stops)
        elif method == "min":
            return min(stops)
        elif method == "mean":
            return sum(stops) / len(stops)
        elif method == "weighted":
            # Simple equal-weight for demonstration; could be made configurable
            return sum(stops) / len(stops)
        else:
            raise ValueError(f"Unsupported combination method: {method}")