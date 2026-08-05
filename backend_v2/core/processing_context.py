"""ProcessingContext — immutable per-candidate context for the decision pipeline.

Rather than threading new fields (feature_state, warmup, tick_count, …) through
every layer contract, we pass a single immutable context object alongside the
candidate payload. Each layer reads the fields it needs without modifying the
object; downstream layers receive the same context (or a derived child).

This scales cleanly as the system grows because new cross-cutting metadata
(e.g. session_state, runtime_mode, market_state) can be added to the context
without changing every layer's event contract.

The context is intentionally immutable — there is no setters/properties to
mutate it. A new context is created via :meth:`derive` or :meth:`replace`.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any

from .feature_state import FeatureState


@dataclass(frozen=True)
class ProcessingContext:
    """Immutable context describing the current processing state of a candidate.

    Attributes:
        feature_state: Current Layer 4 feature lifecycle state.
        warmup: Whether the pipeline is still in warm-up (not READY).
        tick_count: Number of ticks observed by the Layer 4 state store.
        session_state: Trading session state (e.g. "PRE_OPEN", "OPEN", "CLOSED").
        runtime_mode: Current runtime mode (e.g. "LIVE_TRADING", "MOCK", "REPLAY").
        market_state: Optional upstream market-state snapshot dict.
        candidate_id: Optional upstream candidate id for traceability.
        trace_id: Optional trace id for end-to-end correlation.
        extra: Arbitrary read-only metadata for forward compatibility.
    """

    feature_state: FeatureState = FeatureState.INITIALIZING
    warmup: bool = True
    tick_count: int = 0
    session_state: str = "UNKNOWN"
    runtime_mode: str = "UNKNOWN"
    market_state: dict[str, Any] = field(default_factory=dict)
    candidate_id: str | None = None
    trace_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    @property
    def is_ready(self) -> bool:
        """True when feature data is fully usable (READY)."""
        return self.feature_state is FeatureState.READY

    @property
    def is_not_evaluable(self) -> bool:
        """True when the pipeline should NOT make a risk decision.

        During INITIALIZING / WARMING_UP / STALE / INVALID the data is not
        trustworthy enough to approve or reject a trade. Risk returns
        NOT_EVALUATED for these states instead of silently skipping.
        """
        return self.feature_state is not FeatureState.READY

    def derive(self, **changes: Any) -> "ProcessingContext":
        """Return a new context with the given fields replaced (immutable)."""
        return replace(self, **changes)

    def as_dict(self) -> dict[str, Any]:
        """Serialise the context for observability / logging."""
        return {
            "feature_state": self.feature_state.value,
            "warmup": self.warmup,
            "tick_count": self.tick_count,
            "session_state": self.session_state,
            "runtime_mode": self.runtime_mode,
            "candidate_id": self.candidate_id,
            "trace_id": self.trace_id,
        }


def build_context(
    *,
    tick_count: int = 0,
    invalid: bool = False,
    stale: bool = False,
    session_state: str = "UNKNOWN",
    runtime_mode: str = "UNKNOWN",
    market_state: dict[str, Any] | None = None,
    candidate_id: str | None = None,
    trace_id: str | None = None,
    **extra: Any,
) -> ProcessingContext:
    """Convenience factory that derives FeatureState from tick history."""
    from .feature_state import derive_feature_state

    feature_state = derive_feature_state(tick_count, invalid=invalid, stale=stale)
    return ProcessingContext(
        feature_state=feature_state,
        warmup=feature_state is not FeatureState.READY,
        tick_count=tick_count,
        session_state=session_state,
        runtime_mode=runtime_mode,
        market_state=market_state or {},
        candidate_id=candidate_id,
        trace_id=trace_id,
        extra=extra,
    )
