"""CapitalEngine — Layer 19 single owner of capital allocation & position sizing.

Produces the immutable ``CapitalAllocationResult`` via the canonical
``allocate()`` entry point (composing CapitalAllocator + PositionSizer).

``process()`` is retained for backward compatibility with legacy callers that
expect the richer dict (allocation / sizing / budget / opportunity / summary).
All capital math lives in Layer 19; Layer 8 consumes only the typed result.

Field semantics (approved Option C):
  - position_size   = quantity (units) sized to the risk budget
  - capital_deployed = position_size * entry — clamped to the exposure ceiling
  - The exposure ceiling is min(max_exposure, available_capital, allocated_capital)
    so capital_deployed can never exceed the approved capital exposure.
"""

from __future__ import annotations

from threading import RLock
from typing import Any

from .capital_allocator import CapitalAllocator
from .capital_competition import CapitalCompetition
from .capital_result import CapitalAllocationResult, CalculationStatus
from .ev_engine import EVEngine
from .kelly_optimizer import KellyOptimizer
from .position_sizer import PositionSizer
from .scanner_budget import ScannerBudget
from .capital_summary import CapitalSummary
from .capital_validator import CapitalValidator
from .opportunity_allocator import OpportunityAllocator


class CapitalEngine:
    """Aggregate capital optimization calculations (Layer 19 owner)."""

    def __init__(
        self,
        allocator: CapitalAllocator | None = None,
        optimizer: KellyOptimizer | None = None,
        budgeter: ScannerBudget | None = None,
        opportunity_allocator: OpportunityAllocator | None = None,
        position_sizer: PositionSizer | None = None,
        summary: CapitalSummary | None = None,
        validator: CapitalValidator | None = None,
        ev_engine: EVEngine | None = None,
        competition: CapitalCompetition | None = None,
        max_capital: float | None = None,
        max_exposure_pct: float = 0.80,
        risk_per_trade_pct: float = 0.02,
    ) -> None:
        self._lock = RLock()
        self.allocator = allocator or CapitalAllocator()
        self.optimizer = optimizer or KellyOptimizer()
        self.budgeter = budgeter or ScannerBudget()
        # In production, LifecycleManager injects canonical EVEngine and Competition.
        # Fallback creates a new instance (for testing/backward compatibility).
        self.ev_engine = ev_engine or EVEngine()
        self.competition = competition or CapitalCompetition(ev_engine=self.ev_engine)
        self.opportunity_allocator = opportunity_allocator or OpportunityAllocator(ev_engine=self.ev_engine)
        self.position_sizer = position_sizer or PositionSizer(risk_per_trade_pct=risk_per_trade_pct)
        self.summary = summary or CapitalSummary()
        self.validator = validator or CapitalValidator()
        self.max_capital = max_capital
        self.max_exposure_pct = max_exposure_pct
        self.risk_per_trade_pct = risk_per_trade_pct

    # ------------------------------------------------------------------
    # Canonical Layer 19 -> Layer 8 entry point (typed contract only)
    # ------------------------------------------------------------------
    def allocate(
        self,
        payload: dict[str, Any] | None,
        trace_id: str | None = None,
        market_session: str = "UNKNOWN",
        symbol: str | None = None,
        action: str | None = None,
        decision_artifact_id: str | None = None,
    ) -> CapitalAllocationResult:
        """Produce the single authoritative CapitalAllocationResult.

        Composes the allocator (allocation % / max_exposure / capital) and the
        position sizer (position_size(quantity) / capital_deployed /
        risk_reward_ratio). Never fabricates: unavailable inputs yield ``None``
        + non-SUCCESS calculation_status.

        Architectural invariants (concern #8) are asserted here so regressions
        fail fast at the single Layer 19 ownership boundary.

        If `decision_artifact_id` is provided, it is propagated to EVEngine
        for deterministic DecisionTrace identity.
        """
        with self._lock:
            if not payload or not isinstance(payload, dict):
                return CapitalAllocationResult(
                    calculation_status=CalculationStatus.INVALID_INPUT,
                    capital_status=CalculationStatus.INVALID_INPUT,
                    reason="missing or invalid payload",
                    trace_id=trace_id,
                    market_session=market_session,
                    symbol=symbol,
                    action=action,
                )

            allocation = self.allocator.allocate(
                payload,
                max_capital=self.max_capital,
                max_exposure_pct=self.max_exposure_pct,
                risk_per_trade_pct=self.risk_per_trade_pct,
                trace_id=trace_id,
                market_session=market_session,
            )

            # --- Architectural invariants (applied to every producer path) ---
            if allocation.calculation_status == CalculationStatus.SUCCESS:
                self._assert_allocation_invariants(allocation)

            # Short-circuit: if allocation could not be computed (unavailable
            # inputs), propagate the typed status without fabricating.
            if allocation.calculation_status != CalculationStatus.SUCCESS:
                return CapitalAllocationResult(
                    allocated_capital=allocation.allocated_capital,
                    capital_deployed=None,
                    available_capital=allocation.available_capital,
                    capital_allocation_percent=allocation.capital_allocation_percent,
                    position_size=None,
                    risk_reward_ratio=None,
                    max_exposure=allocation.max_exposure,
                    calculation_status=allocation.calculation_status,
                    capital_status=allocation.capital_status,
                    reason=allocation.reason,
                    trace_id=allocation.trace_id,
                    market_session=allocation.market_session,
                    data_source="layer19",
                    symbol=symbol,
                    action=action,
                )

            sizing = self.position_sizer.size(payload)
            cap_pct = allocation.capital_allocation_percent
            position_size = sizing.get("position_size")          # quantity
            capital_deployed = sizing.get("capital_deployed")     # monetary

            # Clamp capital_deployed to the remaining exposure ceiling so a
            # single trade can never breach the portfolio exposure limit.
            ceiling = self._remaining_exposure_ceiling(allocation)
            if capital_deployed is not None and ceiling is not None:
                if capital_deployed > ceiling:
                    capital_deployed = ceiling
                    entry = payload.get("entry") or payload.get("spot") or payload.get("ltp") or payload.get("live_price")
                    try:
                        _entry = float(entry)
                        if _entry > 0:
                            position_size = capital_deployed / _entry
                    except (TypeError, ValueError):
                        pass

            # --- B5: Propagate decision_artifact_id to EVEngine via enrich ---
            # We don't need to compute EV again here; but we ensure that
            # the opportunity_allocator (if used) gets the ID. For consistency,
            # we also enrich the payload with EV if not already present.
            ev_enriched_payload = dict(payload)
            if decision_artifact_id:
                ev_enriched_payload["decision_artifact_id"] = decision_artifact_id
            # Ensure EV is present (if not, compute it)
            if "expected_value" not in ev_enriched_payload:
                enriched = self.ev_engine.enrich(ev_enriched_payload, decision_artifact_id)
                ev_enriched_payload.update(enriched)

            result = CapitalAllocationResult(
                allocated_capital=allocation.allocated_capital,
                capital_deployed=round(capital_deployed, 3) if capital_deployed is not None else None,
                available_capital=allocation.available_capital,
                capital_allocation_percent=cap_pct,
                position_size=round(position_size, 3) if position_size is not None else None,
                risk_reward_ratio=rr if (rr := sizing.get("risk_reward_ratio")) is not None else None,
                max_exposure=allocation.max_exposure,
                capital_status=CalculationStatus.SUCCESS,
                calculation_status=CalculationStatus.SUCCESS,
                reason="capital allocation computed",
                trace_id=allocation.trace_id,
                market_session=allocation.market_session,
                data_source="layer19",
                symbol=symbol,
                action=action,
                details={
                    "sizing": sizing,
                    "allocation": {
                        "total_capital": (allocation.details or {}).get("total_capital"),
                        "deployable": (allocation.details or {}).get("deployable"),
                    },
                    "decision_artifact_id": decision_artifact_id,
                },
            )

            # Re-assert invariants on the final composed result.
            if result.calculation_status == CalculationStatus.SUCCESS:
                self._assert_result_invariants(result)
            return result

    # ------------------------------------------------------------------
    # Invariants (concern #8)
    # ------------------------------------------------------------------
    @staticmethod
    def _assert_allocation_invariants(allocation: CapitalAllocationResult) -> None:
        if allocation.allocated_capital is not None:
            assert allocation.allocated_capital >= 0, "allocated_capital must be >= 0"
        if allocation.available_capital is not None:
            assert allocation.available_capital >= 0, "available_capital must be >= 0"
        if allocation.max_exposure is not None:
            assert allocation.max_exposure >= 0, "max_exposure must be >= 0"
        if allocation.capital_allocation_percent is not None:
            assert allocation.capital_allocation_percent >= 0, "capital_allocation_percent must be >= 0"

    @staticmethod
    def _assert_result_invariants(result: CapitalAllocationResult) -> None:
        # On SUCCESS every capital numeric field must be present (never None).
        for field_name in (
            "allocated_capital",
            "capital_deployed",
            "available_capital",
            "capital_allocation_percent",
            "position_size",
            "risk_reward_ratio",
            "max_exposure",
        ):
            value = getattr(result, field_name)
            assert value is not None, f"SUCCESS result missing {field_name}"
            assert value >= 0, f"SUCCESS result has negative {field_name}={value}"

        # Exposure discipline: capital actually deployed must not exceed the
        # approved allocation or the exposure ceiling.
        if result.capital_deployed is not None and result.allocated_capital is not None:
            assert result.capital_deployed <= result.allocated_capital, (
                f"capital_deployed {result.capital_deployed} > allocated_capital {result.allocated_capital}"
            )
        if result.capital_deployed is not None and result.max_exposure is not None:
            assert result.capital_deployed <= result.max_exposure, (
                f"capital_deployed {result.capital_deployed} > max_exposure {result.max_exposure}"
            )

    # ------------------------------------------------------------------
    # Exposure ceiling helper (Layer 19 owns the cap logic)
    # ------------------------------------------------------------------
    @staticmethod
    def _remaining_exposure_ceiling(allocation: CapitalAllocationResult) -> float | None:
        """Return the max notional a single trade may deploy.

        ceiling = min(max_exposure, available_capital, allocated_capital).
        None when the allocation didn't compute a real exposure ceiling.
        """
        candidates: list[float] = []
        if allocation.max_exposure is not None:
            candidates.append(allocation.max_exposure)
        if allocation.available_capital is not None:
            candidates.append(allocation.available_capital)
        if allocation.allocated_capital is not None:
            candidates.append(allocation.allocated_capital)
        if not candidates:
            return None
        return min(candidates)

    # ------------------------------------------------------------------
    # Legacy rich-dict entry point (backward compatible)
    # ------------------------------------------------------------------
    def process(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        with self._lock:
            if not self.validator.validate(payload):
                return {"valid": False, "reason": "invalid payload"}

            allocation = self.allocator.allocate(payload)
            sizing = self.optimizer.optimize({
                **payload,
                "total_capital": payload.get("total_capital", 1000000),
                "portfolio_win_probability": payload.get("portfolio_win_probability", 0.55),
                "win_loss_ratio": payload.get("win_loss_ratio", 1.5),
            })
            budget = self.budgeter.allocate({
                **payload,
                "allocated_capital": (allocation.allocated_capital or 0.0),
            })
            # Pass decision_artifact_id if present
            decision_id = payload.get("decision_artifact_id") if payload else None
            opportunity = self.opportunity_allocator.prioritize(payload, decision_id)
            summary = self.summary.summarize({
                **payload,
                "_allocation": allocation.to_dict(),
                **allocation.to_dict(),
                **sizing,
                **budget,
                **opportunity,
            })
            return {
                "valid": True,
                "allocation": allocation.to_dict(),
                "sizing": sizing,
                "budget": budget,
                "opportunity": opportunity,
                "summary": summary,
            }

    # ------------------------------------------------------------------
    # Portfolio-wide EV competition (Option C — portfolio-aware allocation)
    # ------------------------------------------------------------------
    def compete(self, payload: dict[str, Any] | None) -> dict[str, Any]:
        """Allocate capital portfolio-wide across the EV-ranked universe.

        Delegates to the CapitalCompetition engine (single owner of the
        per-opportunity capital/priority allocation). EV is computed by the
        EV Engine. This method is additive and backward compatible.
        """
        with self._lock:
            decision_id = payload.get("decision_artifact_id") if payload else None
            return self.competition.compete(payload, decision_id)