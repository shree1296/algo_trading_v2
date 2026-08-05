from __future__ import annotations


class StrikeSelector:
    """Select the nearest strikes around the spot, preserving the older builder logic."""

    def select_strikes(self, strikes: list[float], spot: float | None, window: int = 10) -> list[float]:
        if spot is None:
            return list(strikes[: max(1, window * 2 + 1)])
        numeric = [float(value) for value in strikes if value is not None]
        if not numeric:
            return []
        ordered = sorted(numeric)
        atm_index = min(range(len(ordered)), key=lambda idx: abs(ordered[idx] - float(spot)))
        start = max(0, atm_index - window)
        end = min(len(ordered), atm_index + window + 1)
        return ordered[start:end]
