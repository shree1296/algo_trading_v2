from __future__ import annotations

from typing import Any, Dict, Iterable, List

from backend_v2.broker.indstocks.client import IndstocksClient


class IndstocksMarketData:
    """
    Market-data boundary.

    Phase 1 does not retrieve live market data.
    """

    def __init__(
        self,
        client: IndstocksClient,
    ) -> None:

        self._client = client

    def get_quote(
        self,
        instrument: Any,
    ) -> Dict[str, Any]:

        return {
            "instrument": instrument,
            "available": False,
            "reason": (
                "LIVE_MARKET_DATA_NOT_ENABLED_IN_PHASE_1"
            ),
            "network_enabled": False,
        }

    def get_quotes(
        self,
        instruments: Iterable[Any],
    ) -> List[Dict[str, Any]]:

        return [
            self.get_quote(
                instrument
            )
            for instrument in instruments
        ]

# -------------------------------------------------------------------
# Backward-compatible import alias
# The integration layer expects INDstocksMarketData.
# Preserve the existing implementation class unchanged.
# -------------------------------------------------------------------
INDstocksMarketData = IndstocksMarketData
