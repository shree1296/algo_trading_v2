from __future__ import annotations

from threading import RLock
from typing import Any

from .capital_allocator import CapitalAllocator
from .kelly_optimizer import KellyOptimizer
from .scanner_budget import ScannerBudget
from .capital_summary import CapitalSummary
from .capital_validator import CapitalValidator
from .opportunity_allocator import OpportunityAllocator


class CapitalEngine:
    """Aggregate capital optimization calculations."""

    def __init__(
        self,
        allocator: CapitalAllocator | None = None,
        optimizer: KellyOptimizer | None = None,
        budgeter: ScannerBudget | None = None,
        opportunity_allocator: OpportunityAllocator | None = None,
        summary: CapitalSummary | None = None,
        validator: CapitalValidator | None = None,
    ) -> None:
        self._lock = RLock()
        self.allocator = allocator or CapitalAllocator()
        self.optimizer = optimizer or KellyOptimizer()
        self.budgeter = budgeter or ScannerBudget()
        self.opportunity_allocator = opportunity_allocator or OpportunityAllocator()
        self.summary = summary or CapitalSummary()
        self.validator = validator or CapitalValidator()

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
                "allocated_capital": allocation["allocated_capital"],
            })
            opportunity = self.opportunity_allocator.prioritize(payload)
            summary = self.summary.summarize({
                **payload,
                **allocation,
                **sizing,
                **budget,
                **opportunity,
            })
            return {
                "valid": True,
                "allocation": allocation,
                "sizing": sizing,
                "budget": budget,
                "opportunity": opportunity,
                "summary": summary,
            }
