from __future__ import annotations


class RiskRegistry:
    """Container for risk-layer registrations."""

    def __init__(self) -> None:
        self.entries: dict[str, object] = {}

    def register(self, name: str, value: object) -> None:
        self.entries[name] = value

    def get(self, name: str) -> object | None:
        return self.entries.get(name)
