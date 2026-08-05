"""Market Intelligence — Cross-cutting analytics subsystem.

This package contains engines that consume data from existing Layers 1-19
and produce analytical insights for the Market Intelligence page.

These engines are NOT part of the sequential layer pipeline. They are
read-only analytics consumers that observe market data without participating
in trade execution.

Each engine:
- Reads from MarketCache, EventBus, or existing layer outputs
- Computes its owned fields (single ownership)
- Publishes its own EventBus events
- Has NO awareness of REST, FastAPI, React, or frontend contracts
"""
