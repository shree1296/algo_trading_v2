from __future__ import annotations

from typing import Any, Dict, Iterable, Optional

from backend_v2.broker.broker_interface import BrokerInterface
from backend_v2.broker.indstocks.client import IndstocksClient
from backend_v2.broker.indstocks.config import IndstocksConfig


class IndstocksBrokerAdapter(BrokerInterface):
    """
    Phase 1 implementation of the common broker contract.

    This adapter delegates only to local,
    offline-safe lifecycle operations.
    """

    def __init__(
        self,
        config: Optional[IndstocksConfig] = None,
        client: Optional[IndstocksClient] = None,
    ) -> None:

        if client is not None:

            self._client = client

        else:

            self._client = IndstocksClient(
                config=config
            )

    @property
    def broker_name(self) -> str:

        return self._client.broker_name

    @property
    def client(self) -> IndstocksClient:

        return self._client

    def connect(self) -> bool:

        return self._client.connect()

    def disconnect(self) -> bool:

        return self._client.disconnect()

    def start(self) -> bool:

        return self._client.start()

    def stop(self) -> bool:

        return self._client.stop()

    def subscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:

        return self._client.subscribe(
            instruments
        )

    def unsubscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:

        return self._client.unsubscribe(
            instruments
        )

    def get_health(self) -> Dict[str, Any]:

        return self._client.get_health()
