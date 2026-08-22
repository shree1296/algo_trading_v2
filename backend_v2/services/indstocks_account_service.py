
"""
IndStocks Account Service.

Single authoritative source for account / funds / capital.
"""

from __future__ import annotations

from typing import Any

from backend_v2.broker.indstocks_capital_adapter import (
    IndStocksCapitalAdapter,
)


class IndStocksAccountService:

    def __init__(
        self,
        broker: Any = None,
    ):
        self.capital_adapter = (
            IndStocksCapitalAdapter(
                broker
            )
        )

    def get_available_capital(self) -> float | None:

        return (
            self.capital_adapter
            .get_available_capital()
        )

    def get_funds(self) -> Any:

        return (
            self.capital_adapter
            .get_funds()
        )

    def get_margin(self) -> Any:

        return (
            self.capital_adapter
            .get_margin()
        )

    def get_account_snapshot(
        self,
    ) -> dict[str, Any]:

        return (
            self.capital_adapter
            .get_account_snapshot()
        )
