from __future__ import annotations


class RiskValidator:
    """Validate trade risk inputs for the risk layer."""

    def validate(self, decision: dict[str, object]) -> dict[str, object]:
        return {"passed": bool(decision.get("approved")), **decision}
