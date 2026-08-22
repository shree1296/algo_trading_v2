
"""
Authoritative IndStocks Capital Adapter.

Broker ownership:

    MARKET DATA  -> IndStocks
    EXECUTION    -> IndStocks
    PORTFOLIO    -> IndStocks
    CAPITAL      -> IndStocks

Zerodha must never be used as a fallback.
"""

from __future__ import annotations

from typing import Any


class IndStocksCapitalAdapter:

    def __init__(self, broker: Any = None):
        """
        Accept an optional broker for compatibility with existing callers.

        Both are valid:

            IndStocksCapitalAdapter()
            IndStocksCapitalAdapter(runtime_broker)
        """

        self.broker = broker

    def _get_broker(self) -> Any:

        if self.broker is not None:
            return self.broker

        from backend_v2.broker.indstocks_runtime import (
            get_portfolio_broker,
        )

        return get_portfolio_broker()

    @staticmethod
    def _call(value: Any) -> Any:

        if callable(value):
            return value()

        return value

    def _portfolio(self) -> Any:

        broker = self._get_broker()

        portfolio = getattr(
            broker,
            "portfolio",
            None,
        )

        if portfolio is None:

            raise RuntimeError(
                "IndStocks broker does not expose portfolio."
            )

        return portfolio

    def get_funds(self) -> Any:

        portfolio = self._portfolio()

        method = getattr(
            portfolio,
            "funds",
            None,
        )

        if method is None:

            raise AttributeError(
                "IndStocks portfolio does not expose funds()."
            )

        return self._call(method)

    def get_margin(self) -> Any:

        portfolio = self._portfolio()

        method = getattr(
            portfolio,
            "margin",
            None,
        )

        if method is None:

            raise AttributeError(
                "IndStocks portfolio does not expose margin()."
            )

        return self._call(method)

    @staticmethod
    def _number(value: Any) -> float | None:

        if value is None:
            return None

        if isinstance(value, bool):
            return None

        try:
            return float(value)

        except Exception:
            return None

    def _extract_capital(
        self,
        payload: Any,
    ) -> float | None:

        if payload is None:
            return None

        number = self._number(payload)

        if number is not None:
            return number

        if isinstance(payload, dict):

            preferred_keys = (
                "available_capital",
                "availableCapital",
                "available_funds",
                "availableFunds",
                "available",
                "cash",
                "net",
                "balance",
                "funds",
                "margin",
                "free_cash",
                "freeCash",
                "withdrawable_balance",
                "withdrawableBalance",
            )

            for key in preferred_keys:

                if key not in payload:
                    continue

                result = self._extract_capital(
                    payload[key]
                )

                if result is not None:
                    return result

            for value in payload.values():

                result = self._extract_capital(value)

                if result is not None:
                    return result

        if isinstance(payload, (list, tuple)):

            for value in payload:

                result = self._extract_capital(value)

                if result is not None:
                    return result

        return None

    def get_available_capital(self) -> float | None:

        """
        Authoritative capital lookup.

        Priority:

            1. portfolio.funds()
            2. portfolio.margin()

        There is intentionally NO Zerodha fallback.
        """

        failures: list[str] = []

        try:

            funds = self.get_funds()

            value = self._extract_capital(
                funds
            )

            if value is not None:
                return value

            failures.append(
                "funds() returned no numeric capital"
            )

        except Exception as exc:

            failures.append(
                f"funds() failed: {type(exc).__name__}: {exc}"
            )

        try:

            margin = self.get_margin()

            value = self._extract_capital(
                margin
            )

            if value is not None:
                return value

            failures.append(
                "margin() returned no numeric capital"
            )

        except Exception as exc:

            failures.append(
                f"margin() failed: {type(exc).__name__}: {exc}"
            )

        raise RuntimeError(
            "Unable to resolve available capital from IndStocks. "
            + " | ".join(failures)
        )

    def get_account_snapshot(self) -> dict[str, Any]:

        result: dict[str, Any] = {
            "broker": "indstocks",
            "source": "backend_v2.broker.indstocks.portfolio",
            "funds": None,
            "margin": None,
            "available_capital": None,
        }

        try:
            result["funds"] = self.get_funds()
        except Exception as exc:
            result["funds_error"] = (
                f"{type(exc).__name__}: {exc}"
            )

        try:
            result["margin"] = self.get_margin()
        except Exception as exc:
            result["margin_error"] = (
                f"{type(exc).__name__}: {exc}"
            )

        try:
            result["available_capital"] = (
                self.get_available_capital()
            )
        except Exception as exc:
            result["capital_error"] = (
                f"{type(exc).__name__}: {exc}"
            )

        return result


def get_indstocks_capital(
    broker: Any = None,
) -> float | None:

    return IndStocksCapitalAdapter(
        broker
    ).get_available_capital()
