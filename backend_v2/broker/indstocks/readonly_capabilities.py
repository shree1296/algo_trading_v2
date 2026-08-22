
"""
IndStocks read-only account/risk capability boundary.

This module intentionally contains GET-only APIs.

Never add:
    POST /order
    POST /order/modify
    POST /order/cancel
    POST /smart/order
    POST /smart/order/modify
    POST /smart/order/cancel

Those belong to the separate Layer-9/order workstream.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Optional

import requests


class IndStocksReadOnlyCapabilities:

    BASE_URL = "https://api.indstocks.com"

    def __init__(
        self,
        access_token: Optional[str] = None,
        timeout: int = 15,
    ) -> None:

        self.access_token = (
            access_token
            or os.getenv(
                "INDSTOCKS_ACCESS_TOKEN"
            )
        )

        if not self.access_token:
            raise RuntimeError(
                "INDSTOCKS_ACCESS_TOKEN is not configured."
            )

        self.timeout = timeout

    def _headers(self) -> Dict[str, str]:

        return {
            "Authorization": self.access_token,
        }

    def _get(
        self,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:

        url = (
            self.BASE_URL
            + path
        )

        # GET ONLY.
        response = requests.get(
            url,
            headers={
                **self._headers(),
                "Content-Type":
                    "application/json",
            },
            params=params,
            json=json_body,
            timeout=self.timeout,
        )

        response.raise_for_status()

        payload = response.json()

        if not isinstance(
            payload,
            dict,
        ):
            raise RuntimeError(
                f"Invalid response from {path}"
            )

        return payload

    # -------------------------------------------------------------------------
    # PORTFOLIO
    # -------------------------------------------------------------------------

    def get_holdings(
        self,
    ) -> Dict[str, Any]:

        return self._get(
            "/portfolio/holdings"
        )

    def get_positions(
        self,
        segment: str,
        product: str,
    ) -> Dict[str, Any]:

        return self._get(
            "/portfolio/positions",
            params={
                "segment": segment,
                "product": product,
            },
        )

    # -------------------------------------------------------------------------
    # NORMAL ORDER READ APIs
    # -------------------------------------------------------------------------

    def get_order_book(
        self,
    ) -> Dict[str, Any]:

        return self._get(
            "/order-book"
        )

    def get_trade_book(
        self,
        segment: str = "DERIVATIVE",
    ) -> Dict[str, Any]:

        return self._get(
            "/trade-book",
            params={
                "segment": segment,
            },
        )

    def get_order(
        self,
        order_id: str,
        segment: str,
    ) -> Dict[str, Any]:

        return self._get(
            "/order",
            params={
                "order_id": order_id,
                "segment": segment,
            },
        )

    def get_order_trades(
        self,
        order_id: str,
        segment: str,
    ) -> Dict[str, Any]:

        return self._get(
            "/order/trades",
            params={
                "order_id": order_id,
                "segment": segment,
            },
        )

    # -------------------------------------------------------------------------
    # MARGIN
    # -------------------------------------------------------------------------

    def calculate_margin(
        self,
        *,
        segment: str,
        exchange: str,
        security_id: str,
        txn_type: str,
        quantity: str,
        price: str,
        product: str,
    ) -> Dict[str, Any]:

        return self._get(
            "/margin",
            json_body={
                "segment": segment,
                "exchange": exchange,
                "securityID": security_id,
                "txnType": txn_type,
                "quantity": quantity,
                "price": price,
                "product": product,
            },
        )
