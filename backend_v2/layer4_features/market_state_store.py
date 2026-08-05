"""Production-grade market state store for Layer 4 feature engineering."""

from __future__ import annotations

from enum import Enum
from threading import RLock
from typing import Any


class FeatureState(str, Enum):
    """Layer 4 warm‑up state."""
    INITIALIZING = "INITIALIZING"
    WARMING_UP = "WARMING_UP"
    READY = "READY"


class MarketStateStore:
    """Central memory used by feature calculations and technical indicators."""

    def __init__(self) -> None:
        self._lock = RLock()
        self.raw_max_pain_history: list[float] = []
        self.max_pain_history: list[float] = []
        self.spot_history: list[float] = []
        self.close_history: list[float] = []
        self.high_history: list[float] = []
        self.low_history: list[float] = []
        self.volume_history: list[float] = []
        self.oi_history: list[float] = []
        self.timestamp_history: list[str] = []
        self.tick_count = 0
        self.current_drift = 0.0
        self.current_max_pain = 0.0
        self.last_tick: dict[str, Any] = {}
        self.max_history = 250

        # ---- Warm‑up thresholds ----
        self.minimum_history = {
            "ema9": 9,
            "ema21": 21,
            "ema50": 50,
            "rsi14": 15,
            "atr14": 15,
            "bollinger": 20,
            "macd": 26,
            "vwap": 2,
            "acceleration": 5,
        }
        self.state = FeatureState.INITIALIZING

    def update(
        self,
        spot: float,
        max_pain: float | None = None,
        raw_max_pain: float | None = None,
        drift: float = 0.0,
        high: float | None = None,
        low: float | None = None,
        volume: float | None = None,
        oi: float | None = None,
        timestamp: str | None = None,
    ) -> None:
        # ---- Guard against invalid ticks ----
        try:
            spot_value = float(spot)
        except (TypeError, ValueError):
            return  # ignore bad tick

        with self._lock:
            max_pain_value = float(max_pain) if max_pain is not None else spot_value

            self.spot_history.append(spot_value)
            self.close_history.append(spot_value)
            self.max_pain_history.append(max_pain_value)
            self.high_history.append(float(high) if high is not None else spot_value)
            self.low_history.append(float(low) if low is not None else spot_value)

            # Only append if data exists – no fake zeros
            if volume is not None:
                self.volume_history.append(float(volume))
            if oi is not None:
                self.oi_history.append(float(oi))
            if timestamp is not None:
                self.timestamp_history.append(timestamp)

            self.tick_count += 1
            self.current_max_pain = max_pain_value
            self.current_drift = float(drift)
            self.last_tick = {
                "spot": spot_value,
                "max_pain": max_pain_value,
                "drift": float(drift),
                "high": self.high_history[-1],
                "low": self.low_history[-1],
                "volume": self.volume_history[-1] if self.volume_history else 0.0,
                "oi": self.oi_history[-1] if self.oi_history else 0.0,
                "timestamp": timestamp or "",
            }
            if raw_max_pain is not None:
                self.raw_max_pain_history.append(float(raw_max_pain))

            self._update_feature_state()
            self._trim_history()

    def _trim_history(self) -> None:
        for history in (
            self.max_pain_history,
            self.spot_history,
            self.close_history,
            self.high_history,
            self.low_history,
            self.volume_history,
            self.oi_history,
            self.timestamp_history,
            self.raw_max_pain_history,
        ):
            if len(history) > self.max_history:
                history[:] = history[-self.max_history:]

    def _update_feature_state(self) -> None:
        """Update Layer 4 readiness state based on current history length."""
        history = len(self.close_history)
        if history < 5:
            self.state = FeatureState.INITIALIZING
        else:
            required = max(self.minimum_history.values())
            if history < required:
                self.state = FeatureState.WARMING_UP
            else:
                self.state = FeatureState.READY

    def get_prev_max_pain(self) -> float | None:
        with self._lock:
            return self.max_pain_history[-1] if self.max_pain_history else None

    def get_prev_spot(self) -> float | None:
        with self._lock:
            return self.spot_history[-1] if self.spot_history else None

    def get_prev(self) -> tuple[float | None, float | None]:
        with self._lock:
            if len(self.max_pain_history) < 2:
                return None, None
            return self.max_pain_history[-2], self.spot_history[-2]

    def snapshot(self) -> dict[str, Any]:
        """Rich runtime snapshot for downstream services."""
        with self._lock:
            return {
                "state": self.state.value,
                "spot": self.spot_history[-1] if self.spot_history else None,
                "max_pain": self.max_pain_history[-1] if self.max_pain_history else None,
                "tick_count": self.tick_count,
                "history": self._get_history_status_locked(),
            }

    def _get_history_status_locked(self) -> dict[str, Any]:
        """Internal, must be called with lock held."""
        return {
            "state": self.state.value,
            "price_history": len(self.close_history),
            "high_history": len(self.high_history),
            "low_history": len(self.low_history),
            "volume_history": len(self.volume_history),
            "oi_history": len(self.oi_history),
            "max_pain_history": len(self.max_pain_history),
            "tick_count": self.tick_count,
        }

    def get_last(self) -> tuple[float | None, float | None]:
        with self._lock:
            if not self.max_pain_history:
                return None, None
            return self.max_pain_history[-1], self.spot_history[-1]

    def get_feature_state(self) -> FeatureState:
        with self._lock:
            return self.state

    def is_ready(self, feature: str) -> bool:
        """Return True if sufficient history exists for the given feature."""
        with self._lock:
            required = self.minimum_history.get(feature)
            if required is None:
                return True
            return len(self.close_history) >= required

    def get_history_status(self) -> dict[str, Any]:
        """Runtime diagnostics for Layer 4."""
        with self._lock:
            return self._get_history_status_locked()

    def seed_history(
        self,
        close: list[float],
        high: list[float],
        low: list[float],
        volume: list[float],
        oi: list[float],
        max_pain: list[float] | None = None,
        timestamps: list[str] | None = None,
    ) -> None:
        """Seed rolling buffers before live trading begins."""
        # Guard against empty inputs
        if not close:
            return

        with self._lock:
            self.close_history = list(close)[-self.max_history:]
            self.spot_history = list(close)[-self.max_history:]
            self.high_history = list(high)[-self.max_history:]
            self.low_history = list(low)[-self.max_history:]
            self.volume_history = list(volume)[-self.max_history:]
            self.oi_history = list(oi)[-self.max_history:]

            if max_pain:
                self.max_pain_history = list(max_pain)[-self.max_history:]
            else:
                self.max_pain_history = list(close)[-self.max_history:]

            if timestamps:
                self.timestamp_history = list(timestamps)[-self.max_history:]

            self.tick_count = len(self.close_history)

            # Update current values from last available data
            if self.close_history:
                self.current_max_pain = self.max_pain_history[-1] if self.max_pain_history else self.close_history[-1]
                self.current_drift = 0.0  # drift cannot be seeded; it will be updated on first tick
                self.last_tick = {
                    "spot": self.close_history[-1],
                    "max_pain": self.max_pain_history[-1] if self.max_pain_history else self.close_history[-1],
                    "drift": 0.0,
                    "high": self.high_history[-1] if self.high_history else self.close_history[-1],
                    "low": self.low_history[-1] if self.low_history else self.close_history[-1],
                    "volume": self.volume_history[-1] if self.volume_history else 0.0,
                    "oi": self.oi_history[-1] if self.oi_history else 0.0,
                    "timestamp": self.timestamp_history[-1] if self.timestamp_history else "",
                }

            # Ensure each history is trimmed after assignment
            self._trim_history()
            self._update_feature_state()

    def reset(self) -> None:
        """Clear all state – useful for testing or session resets."""
        with self._lock:
            # Re-initialize all lists and counters
            self.raw_max_pain_history.clear()
            self.max_pain_history.clear()
            self.spot_history.clear()
            self.close_history.clear()
            self.high_history.clear()
            self.low_history.clear()
            self.volume_history.clear()
            self.oi_history.clear()
            self.timestamp_history.clear()
            self.tick_count = 0
            self.current_drift = 0.0
            self.current_max_pain = 0.0
            self.last_tick = {}
            self.state = FeatureState.INITIALIZING


# Global singleton instance
state_store = MarketStateStore()