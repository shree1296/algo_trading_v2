
"""
Broker Account Service.

Compatibility facade.

IMPORTANT:
This service is IndStocks-only.
Zerodha must never be used as an account/funds fallback.
"""

from __future__ import annotations

from typing import Any

from backend_v2.services.indstocks_account_service import (
    IndStocksAccountService,
)


class BrokerAccountService:

    def __init__(
        self,
        broker: Any = None,
    ):

        self._account = (
            IndStocksAccountService(
                broker
            )
        )

    def get_available_capital(self) -> float | None:

        return (
            self._account
            .get_available_capital()
        )

    def get_funds(self) -> Any:

        return self._account.get_funds()

    def get_margin(self) -> Any:

        return self._account.get_margin()

    def get_margins(self) -> dict[str, Any]:

        """
        Compatibility response for existing API consumers.
        """

        snapshot = (
            self._account
            .get_account_snapshot()
        )

        available = (
            snapshot.get(
                "available_capital"
            )
        )

        return {
            "broker": "indstocks",
            "source": snapshot.get("source"),
            "available": {
                "cash": available,
            },
            "net": available,
            "raw_funds": snapshot.get("funds"),
            "raw_margin": snapshot.get("margin"),
        }

    def get_account_snapshot(
        self,
    ) -> dict[str, Any]:

        return (
            self._account
            .get_account_snapshot()
        )
