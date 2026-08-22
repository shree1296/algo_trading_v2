from __future__ import annotations

from typing import Any, Iterable, Set

from backend_v2.broker.indstocks.client import IndstocksClient


class IndstocksWebSocket:
    """
    Offline-safe WebSocket boundary.

    Phase 1 intentionally does not:
        - create a socket
        - connect to a server
        - start a network thread
        - subscribe externally
    """

    def __init__(
        self,
        client: IndstocksClient,
    ) -> None:

        self._client = client

        self._started = False

        self._subscriptions: Set[Any] = set()

    @property
    def started(self) -> bool:

        return self._started

    def start(self) -> bool:

        self._started = True

        return True

    def stop(self) -> bool:

        self._started = False

        return True

    def subscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:

        for instrument in instruments:
            self._subscriptions.add(
                instrument
            )

        return True

    def unsubscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:

        for instrument in instruments:
            self._subscriptions.discard(
                instrument
            )

        return True

    def get_subscriptions(self) -> Set[Any]:

        return set(
            self._subscriptions
        )

    def get_health(self) -> dict:

        return {
            "started": self._started,
            "subscription_count": len(
                self._subscriptions
            ),
            "network_enabled": False,
            "websocket_connected": False,
        }
