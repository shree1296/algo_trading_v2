from __future__ import annotations

from typing import Any

from backend_v2.services.indstocks_account_service import (
    IndStocksAccountService,
)


class BrokerAccountService:
    """
    Compatibility facade.

    The application historically used BrokerAccountService.
    During the IndStocks cutover this service is intentionally
    backed only by IndStocksAccountService.
    """

    def __init__(self, *args: Any, **kwargs: Any):
        self._service = IndStocksAccountService()

    def get_margins(self) -> dict[str, Any]:
        return self._service.get_margins()

    def get_capital(self) -> dict[str, Any]:
        return self._service.get_capital()

    def get_account_snapshot(self) -> dict[str, Any]:
        return self._service.get_account_snapshot()

    def get_funds(self) -> dict[str, Any]:
        return self.get_capital()

    def get_balance(self) -> dict[str, Any]:
        return self.get_capital()
