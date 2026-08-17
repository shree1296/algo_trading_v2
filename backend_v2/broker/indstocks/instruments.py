"""
INDstocks instrument-master adapter.

INDstocks returns a CSV from:

    GET /market/instruments

Sources documented by INDstocks:

    equity
    fno
    index

The CSV contains SECURITY_ID, TRADING_SYMBOL,
LOT_UNITS, EXPIRY_DATE, STRIKE_PRICE,
OPTION_TYPE, TICK_SIZE and related fields.
"""

from __future__ import annotations

from pathlib import Path

from .client import INDstocksClient


class INDstocksInstruments:

    def __init__(
        self,
        client: INDstocksClient | None = None,
    ) -> None:

        self.client = client or INDstocksClient()

    def download(
        self,
        source: str,
        destination: str | Path,
    ) -> Path:

        source = source.lower()

        if source not in {
            "equity",
            "fno",
            "index",
        }:

            raise ValueError(
                "source must be one of: "
                "equity, fno, index"
            )

        content = self.client.get_raw(
            "/market/instruments",
            params={
                "source": source,
            },
        )

        destination = Path(destination)

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        destination.write_bytes(
            content
        )

        return destination
