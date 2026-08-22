"""
IndStocks Capital Adapter.

Normalises whatever account/funds API the underlying IndStocks
integration exposes into one stable application contract.

Expected application contract:

{
    "available_capital": float,
    "used_margin": float,
    "total_capital": float,
    "source": "INDSTOCKS"
}
"""

from __future__ import annotations

from typing import Any

from backend_v2.broker.indstocks_runtime import (
    get_portfolio_broker,
)


def _to_float(value: Any) -> float | None:

    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _search_value(
    payload: Any,
    keys: tuple[str, ...],
) -> float | None:

    if isinstance(payload, dict):

        for key in keys:

            if key in payload:

                value = _to_float(
                    payload[key]
                )

                if value is not None:
                    return value

        for value in payload.values():

            result = _search_value(
                value,
                keys,
            )

            if result is not None:
                return result

    elif isinstance(payload, (list, tuple)):

        for item in payload:

            result = _search_value(
                item,
                keys,
            )

            if result is not None:
                return result

    return None


def _call_first_available(
    broker: Any,
    method_names: tuple[str, ...],
) -> Any:

    for name in method_names:

        method = getattr(
            broker,
            name,
            None,
        )

        if callable(method):

            try:
                return method()
            except TypeError:
                continue

    raise RuntimeError(
        "IndStocks adapter does not expose any recognised "
        "account/funds method. "
        f"Checked: {method_names}"
    )


class IndStocksCapitalAdapter:

    def __init__(self) -> None:

        self._broker = (
            get_portfolio_broker()
        )

    def get_capital(self) -> dict[str, Any]:

        payload = _call_first_available(
            self._broker,
            (
                "get_funds",
                "funds",
                "get_balance",
                "balance",
                "get_account",
                "account",
                "get_portfolio",
                "portfolio",
                "get_margins",
                "margins",
            ),
        )

        available = _search_value(
            payload,
            (
                "available_capital",
                "available_margin",
                "available",
                "cash",
                "net",
                "balance",
                "available_balance",
                "free_cash",
            ),
        )

        used = _search_value(
            payload,
            (
                "used_margin",
                "margin_used",
                "used",
                "utilized",
            ),
        )

        total = _search_value(
            payload,
            (
                "total_capital",
                "total",
                "equity",
                "net_worth",
                "balance",
            ),
        )

        if available is None:

            raise RuntimeError(
                "IndStocks account response was received but "
                "available capital could not be identified."
            )

        return {
            "available_capital": available,
            "used_margin": used or 0.0,
            "total_capital": total or available,
            "source": "INDSTOCKS",
            "raw": payload,
        }


_capital_adapter: IndStocksCapitalAdapter | None = None


def get_indstocks_capital() -> IndStocksCapitalAdapter:

    global _capital_adapter

    if _capital_adapter is None:

        _capital_adapter = (
            IndStocksCapitalAdapter()
        )

    return _capital_adapter
