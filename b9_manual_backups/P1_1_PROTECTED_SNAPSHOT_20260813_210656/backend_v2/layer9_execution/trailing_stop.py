from __future__ import annotations

from typing import Optional


class TrailingStop:
    """
    Advanced trailing stop engine that adapts to market conditions and locks in profits.

    The engine tracks the highest price (for long positions) since entry and computes
    a dynamic stop price based on:
        - ATR (Average True Range) to account for volatility.
        - Implied volatility to adjust the trailing distance.
        - Profit locked: when the position is sufficiently profitable, the trail
          can be tightened to protect gains.

    Supports both long and short positions via a `position_type` parameter.

    The trailing stop price is updated with each new price tick.
    """

    def __init__(
        self,
        entry_price: float = 0.0,
        position_type: str = "long",
        initial_trail_pct: float = 0.02,
        atr_multiplier: float = 2.0,
        volatility_multiplier: float = 1.5,
        profit_lock_threshold: float = 0.05,  # 5% profit before tightening
        profit_lock_tighten_factor: float = 0.5,  # tighten trail by 50% after profit threshold
        min_trail_pct: float = 0.01,
        max_trail_pct: float = 0.20,
        enable_dynamic_trail: bool = True,
    ) -> None:
        """
        Initialize the trailing stop.

        Args:
            entry_price: The price at which the position was opened.
            position_type: 'long' or 'short'.
            initial_trail_pct: Base trailing percentage from the peak.
            atr_multiplier: Multiplier for ATR (to convert to percentage distance).
            volatility_multiplier: Multiplier for implied volatility.
            profit_lock_threshold: Profit percentage (relative to entry) above which
                we start tightening the trail.
            profit_lock_tighten_factor: Factor by which to reduce the trail percentage
                after the profit threshold is reached (e.g., 0.5 means half the trail).
            min_trail_pct: Minimum allowable trailing percentage.
            max_trail_pct: Maximum allowable trailing percentage.
            enable_dynamic_trail: If True, adjusts trail based on ATR and volatility.
        """
        self.entry_price = entry_price
        self.position_type = position_type.lower()
        if self.position_type not in ("long", "short"):
            raise ValueError("position_type must be 'long' or 'short'")

        self.initial_trail_pct = initial_trail_pct
        self.atr_multiplier = atr_multiplier
        self.volatility_multiplier = volatility_multiplier
        self.profit_lock_threshold = profit_lock_threshold
        self.profit_lock_tighten_factor = profit_lock_tighten_factor
        self.min_trail_pct = min_trail_pct
        self.max_trail_pct = max_trail_pct
        self.enable_dynamic_trail = enable_dynamic_trail

        # State variables
        self._best_price: float = entry_price  # highest (long) or lowest (short)
        self._current_trail_pct: float = initial_trail_pct
        self._stop_price: Optional[float] = None
        self._profit_pct: float = 0.0

        # Initial stop
        self._update_stop(entry_price)

    def update(self, current_price: float, atr: Optional[float] = None, volatility: Optional[float] = None) -> float:
        """
        Update the trailing stop with the latest market price.

        Args:
            current_price: The current price of the asset.
            atr: Average True Range (in price units) for dynamic trail.
            volatility: Implied volatility (as a decimal, e.g., 0.25) for dynamic trail.

        Returns:
            The updated stop-loss price.
        """
        # Update best price (peak for long, trough for short)
        if self.position_type == "long":
            if current_price > self._best_price:
                self._best_price = current_price
        else:  # short
            if current_price < self._best_price:
                self._best_price = current_price

        # Compute current profit percentage
        if self.position_type == "long":
            self._profit_pct = (self._best_price - self.entry_price) / self.entry_price
        else:
            self._profit_pct = (self.entry_price - self._best_price) / self.entry_price

        # Determine base trail percentage
        base_trail = self.initial_trail_pct

        # Adjust for ATR if provided and dynamic trailing is enabled
        if self.enable_dynamic_trail and atr is not None and current_price > 0:
            atr_pct = (atr / current_price) * self.atr_multiplier
            base_trail = max(base_trail, atr_pct)

        # Adjust for volatility
        if self.enable_dynamic_trail and volatility is not None:
            vol_pct = volatility * self.volatility_multiplier
            base_trail = max(base_trail, vol_pct)

        # Apply profit-lock tightening if profit exceeds threshold
        if self._profit_pct >= self.profit_lock_threshold:
            # Tighten the trail by reducing the percentage
            base_trail = base_trail * self.profit_lock_tighten_factor

        # Clamp to allowed range
        self._current_trail_pct = max(self.min_trail_pct, min(self.max_trail_pct, base_trail))

        # Compute the new stop price based on the best price and trail percentage
        self._update_stop(self._best_price)

        return self._stop_price

    def _update_stop(self, reference_price: float) -> None:
        """
        Internal method to set the stop price from the reference (best) price.
        """
        if self.position_type == "long":
            self._stop_price = reference_price * (1 - self._current_trail_pct)
        else:  # short
            self._stop_price = reference_price * (1 + self._current_trail_pct)

    @property
    def stop_price(self) -> float:
        """Get the current trailing stop price."""
        return self._stop_price

    @property
    def best_price(self) -> float:
        """Get the highest (long) or lowest (short) price seen so far."""
        return self._best_price

    @property
    def current_trail_pct(self) -> float:
        """Get the current trailing percentage being applied."""
        return self._current_trail_pct

    @property
    def profit_pct(self) -> float:
        """Get the current unrealized profit percentage from the best price."""
        return self._profit_pct

    def reset(self, new_entry_price: Optional[float] = None) -> None:
        """
        Reset the trailing stop for a new position.

        Args:
            new_entry_price: If provided, update entry price; otherwise keep current.
        """
        if new_entry_price is not None:
            self.entry_price = new_entry_price
        self._best_price = self.entry_price
        self._profit_pct = 0.0
        self._current_trail_pct = self.initial_trail_pct
        self._update_stop(self.entry_price)

    def to_dict(self) -> dict:
        """Return a dictionary of current state for monitoring/logging."""
        return {
            "entry_price": self.entry_price,
            "position_type": self.position_type,
            "best_price": self._best_price,
            "stop_price": self._stop_price,
            "trail_pct": self._current_trail_pct,
            "profit_pct": self._profit_pct,
            "initial_trail_pct": self.initial_trail_pct,
        }