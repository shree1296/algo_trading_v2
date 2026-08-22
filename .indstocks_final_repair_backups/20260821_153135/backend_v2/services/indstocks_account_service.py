from __future__ import annotations

from typing import Any

from backend_v2.broker.registry import get_broker
from backend_v2.broker.indstocks_capital_adapter import (
    IndStocksCapitalAdapter,
)


class IndStocksAccountService:
    """
    Authoritative account service.

    All capital, funds and margin consumers must resolve
    through this service while ACTIVE_BROKER=indstocks.
    """

    def __init__(self, broker: Any | None = None):
        self.broker = broker or get_broker()

        module_name = type(
            self.broker
        ).__module__.lower()

        class_name = type(
            self.broker
        ).__name__.lower()

        if (
            "indstock" not in module_name
            and "indstock" not in class_name
        ):
            raise RuntimeError(
                "Broker isolation violation: "
                "IndStocksAccountService received "
                f"{type(self.broker).__module__}."
                f"{type(self.broker).__name__}"
            )

        self.capital_adapter = (
            IndStocksCapitalAdapter(
                self.broker
            )
        )

    def get_capital(self) -> dict[str, Any]:

        return self.capital_adapter.get_capital()

    def get_margins(self) -> dict[str, Any]:

        return self.capital_adapter.get_margins()

    def get_account_snapshot(self) -> dict[str, Any]:

        return (
            self.capital_adapter
            .get_account_snapshot()
        )
