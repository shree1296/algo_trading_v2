"""
INDstocks portfolio and account data adapter.

Read-only foundation.

No order operation is performed.
"""

from __future__ import annotations

from typing import Any

from .client import INDstocksClient


class INDstocksPortfolio:

    def __init__(
        self,
        client: INDstocksClient | None = None,
    ) -> None:

        self.client = client or INDstocksClient()

    def funds(self) -> dict[str, Any]:

        return self.client.get(
            "/funds"
        )

    def holdings(self) -> dict[str, Any]:

        return self.client.get(
            "/portfolio/holdings"
        )

    def positions(self) -> dict[str, Any]:

        return self.client.get(
            "/portfolio/positions"
        )

    def margin(
        self,
        payload: dict[str, Any],
    ) -> dict[str, Any]:

        raise NotImplementedError(
            "Margin request contract requires dedicated "
            "P3-5.3 validation before implementation."
        )
