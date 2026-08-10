"""
[DEPRECATED] NON-LIVE / ORPHANED

CAP-003 / C2 disposition:
    This module is NOT part of the live capital ownership path. It is an
    orphaned empty Layer 8 stub (no live sizing logic) with NO live lifecycle
    registration and NO live consumers.

DO NOT USE FOR LIVE CAPITAL OWNERSHIP.

CANONICAL OWNER (ENG.CAPITAL / Layer 19):
    Layer 19 = SOLE capital authority.
        backend_v2/layer19_capital/position_sizer.py -> PositionSizer.size
        (canonical qty / positionSize owner)

PROHIBITED:
    - Re-register this module as a live capital DI key.
    - Implement sizing math here (it would shadow the Layer 19 canonical owner).
    - Treat its (absent) fields as canonical.

Retained in-tree temporarily for compatibility/audit/history. Deletion is
intentionally deferred until a later cleanup phase. Do NOT use this module
for any live capital ownership; do NOT re-wire it into the runtime graph.
"""

from __future__ import annotations


class PositionSizer:
    """[DEPRECATED] Size a trade relative to the configured risk budget."""

    def __init__(self, risk_per_trade: float = 0.02) -> None:
        self.risk_per_trade = risk_per_trade
