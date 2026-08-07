"""Production-grade market state store for Layer 4 feature engineering.

Stage 1 (state-isolation migration):
- ``MarketStateStore`` is now a *per-underlying* store. Each instance carries
  its own OHLCV / OI / max-pain history buffers and its own RLock.
- ``MarketStateRegistry`` is the single entry point that hands out
  per-underlying stores. Callers resolve their store once and use its API
  exactly as before.
- The legacy module-level ``state_store`` name is retained as a
  **deprecated backward-compatibility alias** pointing at the reserved
  ``_LEGACY_DEFAULT_`` underlying. This lets Stage 2 / Stage 3 land
  incrementally without breaking existing imports. It will be removed in
  Stage 4.
"""

from __future__ import annotations

import logging
import warnings
from enum import Enum
from threading import RLock
from typing import Any, Iterator

logger = logging.getLogger(__name__)

LEGACY_DEFAULT_UNDERLYING = "_LEGACY_DEFAULT_"


class FeatureState(str, Enum):
    """Layer 4 warm-up state."""
    INITIALIZING = "INITIALIZING"
    WARMING_UP = "WARMING_UP"
    READY = "READY"


class MarketStateStore:
    """Central memory for a **single underlying**.

    Each store owns its own RLock, so writes to NIFTY never block reads on
    BANKNIFTY. The ``underlying`` attribute is carried purely for logging
    and diagnostics; the store does not enforce that only that underlying's
    data reaches it (that is the registry's job).
    """

    def __init__(self, underlying: str = LEGACY_DEFAULT_UNDERLYING) -> None:
        self.underlying: str = underlying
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

        # ---- Warm-up thresholds ----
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
        try:
            spot_value = float(spot)
        except (TypeError, ValueError):
            return

        with self._lock:
            max_pain_value = float(max_pain) if max_pain is not None else spot_value

            self.spot_history.append(spot_value)
            self.close_history.append(spot_value)
            self.max_pain_history.append(max_pain_value)
            self.high_history.append(float(high) if high is not None else spot_value)
            self.low_history.append(float(low) if low is not None else spot_value)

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

    def record_price(self, spot: float) -> None:
        """Append a spot to close_history only (no OHLCV/OI companion writes).

        Introduced to replace the previously non-existent ``record_price``
        call in ``feature_service._seed_state_from_chain``, which was
        silently swallowed by a bare ``except``. Kept behavioural-only:
        it does not touch high/low/volume/oi.
        """
        try:
            spot_value = float(spot)
        except (TypeError, ValueError):
            return
        with self._lock:
            self.close_history.append(spot_value)
            self.spot_history.append(spot_value)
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
        with self._lock:
            return {
                "underlying": self.underlying,
                "state": self.state.value,
                "spot": self.spot_history[-1] if self.spot_history else None,
                "max_pain": self.max_pain_history[-1] if self.max_pain_history else None,
                "tick_count": self.tick_count,
                "history": self._get_history_status_locked(),
            }

    def _get_history_status_locked(self) -> dict[str, Any]:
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
        with self._lock:
            required = self.minimum_history.get(feature)
            if required is None:
                return True
            return len(self.close_history) >= required

    def get_history_status(self) -> dict[str, Any]:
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

            if self.close_history:
                self.current_max_pain = self.max_pain_history[-1] if self.max_pain_history else self.close_history[-1]
                self.current_drift = 0.0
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

            self._trim_history()
            self._update_feature_state()

    def reset(self) -> None:
        with self._lock:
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


class MarketStateRegistry:
    """Registry that hands out per-underlying ``MarketStateStore`` instances.

    Uses a fine-grained RLock only around the registry dict itself; each
    store carries its own RLock, so concurrent writes to NIFTY and
    BANKNIFTY do not contend.
    """

    def __init__(self) -> None:
        self._lock = RLock()
        self._stores: dict[str, MarketStateStore] = {}

    def _normalise(self, underlying: str | None) -> str:
        if not underlying:
            return LEGACY_DEFAULT_UNDERLYING
        return str(underlying).upper().strip()

    def get(self, underlying: str | None) -> MarketStateStore:
        key = self._normalise(underlying)
        with self._lock:
            store = self._stores.get(key)
            if store is None:
                store = MarketStateStore(underlying=key)
                self._stores[key] = store
            return store

    def has(self, underlying: str | None) -> bool:
        with self._lock:
            return self._normalise(underlying) in self._stores

    def iter_stores(self) -> Iterator[tuple[str, MarketStateStore]]:
        with self._lock:
            items = list(self._stores.items())
        for key, store in items:
            yield key, store

    def known_underlyings(self) -> list[str]:
        with self._lock:
            return list(self._stores.keys())

    def snapshot_all(self) -> dict[str, dict[str, Any]]:
        return {key: store.snapshot() for key, store in self.iter_stores()}

    def reset_all(self) -> None:
        for _, store in self.iter_stores():
            store.reset()

    def reset_registry(self) -> None:
        """Drop every store (test-only)."""
        with self._lock:
            self._stores.clear()


# ---- Registry singleton (the new public entry point) ------------------
state_registry = MarketStateRegistry()


# ---- Backward-compatibility alias (deprecated) ------------------------
# ``state_store`` retains its historic behaviour: a single default store.
# During Stage 2/3, production code paths are migrated to
# ``state_registry.get(underlying)``. This alias will be removed in
# Stage 4.
def _get_legacy_store() -> MarketStateStore:
    return state_registry.get(LEGACY_DEFAULT_UNDERLYING)


# Concrete object retained so existing ``from ... import state_store``
# statements keep working. We intentionally do NOT wrap it in a proxy
# object here so that identity comparisons (``x is state_store``) used
# by the Stage 1 runtime proof continue to work.
state_store: MarketStateStore = _get_legacy_store()


def _warn_legacy_access() -> None:  # pragma: no cover - defensive
    warnings.warn(
        "backend_v2.layer4_features.market_state_store.state_store is "
        "deprecated; use state_registry.get(underlying) instead. "
        "Will be removed in Stage 4.",
        DeprecationWarning,
        stacklevel=3,
    )
