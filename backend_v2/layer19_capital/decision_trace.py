"""Decision Trace — Layer 19 canonical decision contract.

Introduced for the Dashboard Top KPI Enhancement. ``DecisionState`` is the
single authoritative set of decision values the platform may emit or consume.
``DecisionTrace`` is an immutable, complete audit record produced once per
evaluated opportunity. It is consumed by Learning / Explainability / Research /
Backtesting / AI Performance and by the Dashboard read-model — never invented
downstream.

Ownership:
  - ``DecisionState`` is defined here (single source of truth).
  - ``DecisionTrace`` is emitted by the EV Engine (single producer).
  - Every downstream consumer reads ``decision_state`` (canonical API) — the
    legacy ``ExpectedValueResult.decision`` (TRADE/REJECT/DELAY/MONITOR) is
    mapped to ``decision_state`` and kept internal-only for back-compat.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class DecisionState(str, Enum):
    """Canonical decision states.

    The Dashboard KPI semantics:
      - ACCEPT  -> contributes to "AI Accepted"
      - WATCH   -> contributes to "AI Watching"
      - WAIT    -> contributes to "AI Watching"
      - REJECT  -> excluded from Accepted/Watching
      - EXIT / PARTIAL / SCALE_IN / SCALE_OUT are defined for the richer
        lifecycle model but are not yet emitted by the EV Engine (additive).
    """

    ACCEPT = "ACCEPT"
    REJECT = "REJECT"
    WATCH = "WATCH"
    WAIT = "WAIT"
    EXIT = "EXIT"
    PARTIAL = "PARTIAL"
    SCALE_IN = "SCALE_IN"
    SCALE_OUT = "SCALE_OUT"

    @classmethod
    def from_legacy(cls, decision: Optional[str]) -> "DecisionState":
        """Map the legacy ``decision`` field to the canonical state.

        Legacy          -> Canonical
        TRADE           -> ACCEPT
        REJECT          -> REJECT
        DELAY           -> WAIT
        MONITOR / None  -> WATCH
        """
        key = str((decision or "").strip().upper())
        mapping = {
            "TRADE": cls.ACCEPT,
            "REJECT": cls.REJECT,
            "DELAY": cls.WAIT,
            "MONITOR": cls.WATCH,
        }
        return mapping.get(key, cls.WATCH)


@dataclass(frozen=True)
class DecisionTrace:
    """Immutable audit record for a single decision.

    Produced ONE time by the EV Engine for every evaluated opportunity and
    never mutated afterwards. All fields are read-only (frozen dataclass).

    Phase 2B — additive extension (backward compatible; all new fields are
    optional). ``DecisionTrace`` is a backend-authored immutable OBSERVATION
    of the decision context. It MAY NOT compute EV/probability/risk/capital/
    quantity/ranking, create a decision, mutate DecisionState, or call any
    capital engine. It is an immutable record only.
    """

    # --- Legacy EV decision fields (source of truth references) ---
    probability: Optional[float] = None
    expected_value: Optional[float] = None
    risk_score: Optional[float] = None
    capital_score: Optional[float] = None
    allocation_rank: Optional[int] = None
    rejection_reason: Optional[str] = None
    selected_features: tuple[str, ...] = field(default_factory=tuple)
    model_version: str = "ev_f1"
    timestamp: float = field(default_factory=time.time)

    # --- Phase 2B: identity / context / belief / decision / lifecycle ---
    trace_id: Optional[str] = None                  # stable decision identity
    opportunity_id: Optional[str] = None            # canonical opportunity id
    symbol: Optional[str] = None                    # instrument symbol
    strategy: Optional[str] = None                  # strategy label
    confidence: Optional[float] = None              # belief confidence (0-100)
    reasoning: Optional[dict[str, Any]] = None      # explanation / reasoning
    decision_state: Optional[str] = None            # canonical DecisionState value
    decision_version: Optional[str] = None          # reproducibility version
    portfolio_context: Optional[dict[str, Any]] = None  # contextual reference (nullable)
    outcome_reference: Optional[str] = None         # lifecycle link to outcome (nullable)

    # --- Phase 2C (B1): explicit reference to the live lifecycle trace ---
    # Canonical lifecycle identity is ``trace_id_service.trace_id``. This field
    # lets a DecisionTrace participating on the live path explicitly reference
    # that lifecycle trace WITHOUT adopting it as its own identity. It is
    # optional/defaulted (backward compatible) and NEVER inferred from naming:
    # ``DecisionTrace.trace_id != trace_id_service.trace_id`` remain distinct,
    # connected only through this explicit reference.
    lifecycle_trace_id: Optional[str] = None        # live lifecycle trace reference (nullable)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a plain dict (camelCase aliases for API compat)."""
        return {
            "probability": self.probability,
            "expectedValue": self.expected_value,
            "riskScore": self.risk_score,
            "capitalScore": self.capital_score,
            "allocationRank": self.allocation_rank,
            "rejectionReason": self.rejection_reason,
            "selectedFeatures": list(self.selected_features),
            "modelVersion": self.model_version,
            "timestamp": self.timestamp,
            # --- Phase 2B fields ---
            "traceId": self.trace_id,
            "opportunityId": self.opportunity_id,
            "symbol": self.symbol,
            "strategy": self.strategy,
            "confidence": self.confidence,
            "reasoning": self.reasoning,
            "decisionState": self.decision_state,
            "decisionVersion": self.decision_version,
            "portfolioContext": self.portfolio_context,
            "outcomeReference": self.outcome_reference,
            "lifecycleTraceId": self.lifecycle_trace_id,
        }
