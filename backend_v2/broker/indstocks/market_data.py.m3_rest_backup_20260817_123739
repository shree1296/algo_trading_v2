"""
INDstocks market-data adapter.

REST capabilities documented by INDstocks:

    GET /market/quotes/full
    GET /market/quotes/ltp
    GET /market/quotes/mkt

No WebSocket is opened by this module.
"""

from __future__ import annotations

from typing import Any, Iterable

from .client import INDstocksClient


class INDstocksMarketData:

    def __init__(
        self,
        client: INDstocksClient | None = None,
    ) -> None:

        self.client = client or INDstocksClient()

    @staticmethod
    def _codes(
        scrip_codes: str | Iterable[str],
    ) -> str:

        if isinstance(
            scrip_codes,
            str,
        ):

            return scrip_codes

        return ",".join(
            str(value)
            for value in scrip_codes
        )

    def full_quotes(
        self,
        scrip_codes: str | Iterable[str],
    ) -> dict[str, Any]:

        return self.client.get(
            "/market/quotes/full",
            params={
                "scrip-codes":
                    self._codes(scrip_codes)
            },
        )

    def ltp(
        self,
        scrip_codes: str | Iterable[str],
    ) -> dict[str, Any]:

        return self.client.get(
            "/market/quotes/ltp",
            params={
                "scrip-codes":
                    self._codes(scrip_codes)
            },
        )

    def market_depth(
        self,
        scrip_codes: str | Iterable[str],
    ) -> dict[str, Any]:

        return self.client.get(
            "/market/quotes/mkt",
            params={
                "scrip-codes":
                    self._codes(scrip_codes)
            },
        )
