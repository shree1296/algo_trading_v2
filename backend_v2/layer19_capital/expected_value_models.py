"""Expected Value models — Layer 19 single owner of EV typing.

The ``ExpectedValueResult`` dataclass is the canonical, typed output of the
EV Engine. Every downstream consumer (OpportunityAllocator, CapitalCompetition,
CapitalEngine, OpportunitiesService, ExplainabilityEngine) reads this type —
never a hand-computed EV. Numeric fields are ``None`` when the authoritative
inputs were unavailable (never fabricated).

Decision contract (Dashboard Top KPI Enhancement):
  - ``decision``        : legacy field (TRADE/REJECT/DELAY/MONITOR) — internal
                          back-compat only. NOT exposed to the API.
  - ``decision_state``  : canonical API field (ACCEPT/REJECT/WATCH/WAIT/...),
                          derived from ``decision`` via ``DecisionState``.
  - ``decision_trace``  : immutable ``DecisionTrace`` audit record emitted once
                          by the EV Engine.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from .decision_trace import DecisionState, DecisionTrace


@dataclass
class ExpectedValueResult:
    """Typed expected-value result produced ONLY by the EV Engine.

    EV is emitted on a 0-100 percent scale (EV * 100) for backward
    compatibility with the frontend contract thresholds (>5 / >8 / >10).
    ``ev_decimal`` is the raw 0..1 fraction for internal math.
    """

    # --- EV scores ---
    ev: Optional[float] = None            # 0-100 percent scale (canonical, API)
    ev_decimal: Optional[float] = None    # raw 0..1 expectancy fraction
    expected_value: Optional[float] = None  # alias of ev (snake_case canonical)

    # --- EV components (source of truth) ---
    win_probability: Optional[float] = None   # 0..1
    loss_probability: Optional[float] = None  # 0..1
    average_win: Optional[float] = None        # per-unit reward
    average_loss: Optional[float] = None       # per-unit risk
    slippage_estimate: Optional[float] = None  # per-unit cost (fraction)
    fees_estimate: Optional[float] = None      # per-unit fee (fraction)
    confidence_dampening: Optional[float] = None  # (0.5 + confidence/200)

    # --- Decision intelligence ---
    decision_score: Optional[float] = None   # 0-100 composite
    decision: Optional[str] = None           # legacy TRADE / REJECT / DELAY / MONITOR
    reasoning: dict[str, Any] = field(default_factory=dict)

    # --- Canonical decision contract (Dashboard) ---
    decision_state: Optional[str] = None     # ACCEPT / REJECT / WATCH / WAIT / ...
    decision_trace: Optional[DecisionTrace] = None  # immutable audit record

    # --- Traceability ---
    opportunity_id: Optional[str] = None
    symbol: Optional[str] = None
    formula_id: str = "F_EV"
    calculation_status: str = "SUCCESS"          # SUCCESS / INSUFFICIENT_DATA / ...
    data_source: str = "layer19_ev"

    def __post_init__(self) -> None:
        """Derive the canonical ``decision_state`` from the legacy decision.

        If ``decision_state`` was not explicitly provided, map the legacy
        ``decision`` value. This keeps the canonical API contract correct even
        for legacy callers that only set ``decision``.
        """
        if self.decision_state is None:
            self.decision_state = DecisionState.from_legacy(self.decision).value

    def to_dict(self) -> dict[str, Any]:
        """Serialize to a plain dict (camelCase alias for API compatibility).

        Exposes ``expectedValue`` (API alias) and the canonical
        ``decision_state``. The legacy ``decision`` field is intentionally NOT
        included in the API contract — only ``decision_state`` is exposed.
        """
        data = asdict(self)
        data["expectedValue"] = data.get("ev")
        # Expose the canonical decision contract; keep legacy decision internal.
        if "decision" in data:
            del data["decision"]
        # ``asdict`` already converts the nested DecisionTrace dataclass to a
        # dict; only serialize when it is still the dataclass instance.
        trace = data.get("decision_trace")
        if trace is not None and not isinstance(trace, dict):
            data["decision_trace"] = trace.to_dict()
        return data

    @property
    def is_positive_ev(self) -> bool:
        """True when EV is available and strictly positive (0-100 scale)."""
        return self.ev is not None and self.ev > 0.0