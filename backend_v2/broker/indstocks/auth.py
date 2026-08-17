"""
INDstocks authentication/account boundary.

P3-5.2B foundation.

Actual authenticated connectivity was already verified in P3-5.1.
"""

from __future__ import annotations

from typing import Any

from .client import INDstocksClient


class INDstocksAuth:

    def __init__(
        self,
        client: INDstocksClient | None = None,
    ) -> None:

        self.client = client or INDstocksClient()

    def get_profile(self) -> dict[str, Any]:

        return self.client.get(
            "/user/profile"
        )

    def get_funds(self) -> dict[str, Any]:

        return self.client.get(
            "/funds"
        )
