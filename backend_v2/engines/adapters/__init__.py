"""Engine adapters — wrap legacy engines behind the EngineContract.

Lean set: a GenericAdapter (default for ~90% of engines) plus specialized
adapters for Market Feed, Probability, Risk and Execution.
"""

from __future__ import annotations

from .generic_adapter import GenericAdapter
from .market_adapter import MarketAdapter
from .probability_adapter import ProbabilityAdapter
from .risk_adapter import RiskAdapter
from .execution_adapter import ExecutionAdapter

__all__ = [
    "GenericAdapter",
    "MarketAdapter",
    "ProbabilityAdapter",
    "RiskAdapter",
    "ExecutionAdapter",
]
