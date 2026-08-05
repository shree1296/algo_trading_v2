"""FeatureState — explicit lifecycle state for Layer 4 feature vectors.

Real trading systems encounter a continuum of data-quality states that a
boolean "valid/invalid" cannot capture. This module defines the canonical
feature-state machine used by the decision pipeline.

States (in order of progression):

    INVALID       -> upstream data is corrupt / unusable (e.g. missing spot)
    INITIALIZING  -> service just started; no ticks / no chain yet
    WARMING_UP    -> collecting sufficient history for indicators (EMA/MACD/ATR)
    READY         -> all configured warm-up prerequisites satisfied
    STALE         -> data was previously READY but the feed has gone stale
                     (websocket disconnect, frozen feed, delayed option chain)

The state is propagated through the pipeline via an immutable
:class:`~backend_v2.core.processing_context.ProcessingContext` rather than
being bolted onto every event contract. This keeps layer contracts stable and
scales cleanly as the system grows.
"""

from __future__ import annotations

from enum import Enum


class FeatureState(str, Enum):
    """Canonical feature-vector lifecycle states."""

    INVALID = "INVALID"
    INITIALIZING = "INITIALIZING"
    WARMING_UP = "WARMING_UP"
    READY = "READY"
    STALE = "STALE"

    @property
    def is_ready(self) -> bool:
        """True only when the feature vector is fully usable state."""
        return self is FeatureState.READY

    @property
    def is_terminal_bad(self) -> bool:
        """True when the state is unusable for trading (not merely warming)."""
        return self in (FeatureState.INVALID, FeatureState.STALE)


# Warm-up prerequisites (number of ticks required for each indicator).
# These are deliberately modest and data-driven; they are NOT thresholds that
# gate trade quality — they simply prevent emitting bogus zeros.
WARMUP_MIN_TICKS = 60
WARMUP_EMA_TICKS = 26
WARMUP_ATR_TICKS = 14
WARMUP_VOLUME_TICKS = 20

# If no tick has been observed for this many seconds, the stream is STALE.
STALE_AFTER_SECONDS = 60.0


def derive_feature_state(
    tick_count: int,
    *,
    invalid: bool = False,
    stale: bool = False,
    min_ticks: int = WARMUP_MIN_TICKS,
) -> FeatureState:
    """Derive a FeatureState from observed tick history.

    Args:
        tick_count: Number of ticks processed by the MarketStateStore.
        invalid: True if the upstream payload is corrupt / unusable.
        stale: True if the feed has gone stale (no recent ticks).
        min_ticks: Minimum ticks required before declaring READY.

    Returns:
        The appropriate FeatureState.
    """
    if invalid:
        return FeatureState.INVALID
    if stale:
        return FeatureState.STALE
    if tick_count <= 0:
        return FeatureState.INITIALIZING
    if tick_count < min_ticks:
        return FeatureState.WARMING_UP
    return FeatureState.READY
