"""
INDstocks authenticated REST client.

P3-5.2B:
- Defines the HTTP boundary.
- Reads token only when instantiated.
- No API request is performed during import.
"""

from __future__ import annotations

import os
from typing import Any

import requests


class INDstocksClient:
    """
    Shared authenticated HTTP client for INDstocks.

    IMPORTANT:
    This class does not perform network I/O during construction.
    """

    BASE_URL = "https://api.indstocks.com"

    def __init__(
        self,
        access_token: str | None = None,
        timeout: float = 15.0,
    ) -> None:

        self.access_token = (
            access_token
            or os.getenv("INDSTOCKS_ACCESS_TOKEN")
        )

        self.timeout = timeout

        if not self.access_token:
            raise RuntimeError(
                "INDSTOCKS_ACCESS_TOKEN is not configured."
            )

    @property
    def headers(self) -> dict[str, str]:

        return {
            "Authorization": self.access_token,
            "Accept": "application/json",
        }

    def get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> Any:

        response = requests.get(
            f"{self.BASE_URL}{path}",
            headers=self.headers,
            params=params,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return response.json()

    def get_raw(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
    ) -> bytes:

        response = requests.get(
            f"{self.BASE_URL}{path}",
            headers=self.headers,
            params=params,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return response.content

    def post(
        self,
        path: str,
        *,
        payload: dict[str, Any],
    ) -> Any:

        response = requests.post(
            f"{self.BASE_URL}{path}",
            headers={
                **self.headers,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.timeout,
        )

        response.raise_for_status()

        return response.json()
