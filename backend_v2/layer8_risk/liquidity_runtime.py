"""Liquidity Runtime — wraps LiquidityFilter for lifecycle management."""

from __future__ import annotations

from .liquidity_filter import LiquidityFilter


class LiquidityRuntime:
    """Runtime wrapper for the LiquidityFilter (Layer 8.5).

    LifecycleManager instantiates this and calls initialize()
    during the bootstrap sequence.
    """

    def __init__(self, liquidity_filter: LiquidityFilter | None = None) -> None:
        self.filter = liquidity_filter or LiquidityFilter()
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        self.filter.initialize()
        self._initialized = True
