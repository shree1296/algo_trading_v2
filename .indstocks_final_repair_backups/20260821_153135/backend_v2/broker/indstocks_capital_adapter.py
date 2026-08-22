from __future__ import annotations

from typing import Any


class IndStocksCapitalAdapter:
    """
    Single authoritative account/capital boundary.

    IMPORTANT:
    - Only IndStocks is allowed.
    - Zerodha/Kite must never be used as fallback.
    - Missing IndStocks capability returns an explicit
      UNAVAILABLE state instead of fabricated capital.
    """

    def __init__(self, broker: Any):
        self.broker = broker

    @staticmethod
    def _to_float(value: Any) -> float | None:

        if value is None:
            return None

        if isinstance(value, bool):
            return None

        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _find_numeric(
        cls,
        payload: Any,
        keys: tuple[str, ...],
    ) -> float | None:

        if isinstance(payload, dict):

            for key in keys:

                if key in payload:

                    value = cls._to_float(
                        payload.get(key)
                    )

                    if value is not None:
                        return value

            for value in payload.values():

                result = cls._find_numeric(
                    value,
                    keys,
                )

                if result is not None:
                    return result

        elif isinstance(payload, (list, tuple)):

            for item in payload:

                result = cls._find_numeric(
                    item,
                    keys,
                )

                if result is not None:
                    return result

        return None

    def _call_first(
        self,
        target: Any,
        method_names: tuple[str, ...],
    ) -> tuple[str | None, Any]:

        for method_name in method_names:

            method = getattr(
                target,
                method_name,
                None,
            )

            if not callable(method):
                continue

            try:
                return method_name, method()

            except Exception:
                continue

        return None, None

    def _candidate_targets(self) -> list[Any]:

        targets = [self.broker]

        for attr_name in (
            "client",
            "_client",
            "portfolio",
            "_portfolio",
            "account",
            "_account",
            "api",
            "_api",
        ):

            try:
                target = getattr(
                    self.broker,
                    attr_name,
                    None,
                )
            except Exception:
                target = None

            if target is not None:
                targets.append(target)

        return targets

    def get_account_snapshot(self) -> dict[str, Any]:

        method_names = (
            "get_margins",
            "margins",
            "get_funds",
            "funds",
            "get_balance",
            "balance",
            "get_account",
            "account",
            "get_portfolio",
            "portfolio",
        )

        for target in self._candidate_targets():

            method_name, payload = self._call_first(
                target,
                method_names,
            )

            if method_name is not None:

                return {
                    "status": "AVAILABLE",
                    "provider": "indstocks",
                    "method": method_name,
                    "payload": payload,
                }

        return {
            "status": "UNAVAILABLE",
            "provider": "indstocks",
            "method": None,
            "payload": None,
            "reason": (
                "IndStocks account/funds capability "
                "is not exposed by the configured adapter."
            ),
        }

    def get_capital(self) -> dict[str, Any]:

        snapshot = self.get_account_snapshot()

        if snapshot["status"] != "AVAILABLE":

            return {
                "status": "UNAVAILABLE",
                "provider": "indstocks",
                "available_capital": None,
                "used_margin": None,
                "total_funds": None,
                "source_method": None,
                "reason": snapshot.get("reason"),
            }

        payload = snapshot["payload"]

        available = self._find_numeric(
            payload,
            (
                "available_capital",
                "availableMargin",
                "available_margin",
                "available",
                "cash",
                "live_balance",
                "balance",
                "net",
                "funds",
                "free_margin",
                "freeMargin",
                "withdrawable",
            ),
        )

        used = self._find_numeric(
            payload,
            (
                "used_margin",
                "margin_used",
                "used",
                "blocked",
                "utilised",
                "utilized",
            ),
        )

        total = self._find_numeric(
            payload,
            (
                "total_capital",
                "total_funds",
                "total",
                "net",
                "equity",
            ),
        )

        return {
            "status": (
                "AVAILABLE"
                if available is not None
                else "UNAVAILABLE"
            ),
            "provider": "indstocks",
            "available_capital": available,
            "used_margin": used,
            "total_funds": total,
            "source_method": snapshot["method"],
            "raw": payload,
        }

    def get_margins(self) -> dict[str, Any]:

        capital = self.get_capital()

        if capital["status"] != "AVAILABLE":

            return {
                "available": {},
                "used": {},
                "total": None,
                "provider": "indstocks",
                "status": "UNAVAILABLE",
                "reason": capital.get("reason"),
            }

        return {
            "available": {
                "cash": capital["available_capital"],
            },
            "used": {
                "margin_used": capital["used_margin"],
            },
            "total": capital["total_funds"],
            "provider": "indstocks",
            "status": "AVAILABLE",
            "source_method": capital["source_method"],
        }
