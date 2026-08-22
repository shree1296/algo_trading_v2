from __future__ import annotations

import threading
from typing import Any, Dict, Iterable, Optional, Set

from backend_v2.broker.indstocks.auth import IndstocksAuth
from backend_v2.broker.indstocks.config import IndstocksConfig


class IndstocksClient:
    """
    Offline-safe Indstocks client boundary.

    IMPORTANT:
    Phase 1 deliberately performs NO external operations.

    No REST transport is created.
    No HTTP request is sent.
    No WebSocket is opened.
    No provider subscription is created.
    No order execution is possible.
    """

    def __init__(
        self,
        config: Optional[IndstocksConfig] = None,
    ) -> None:

        self.config = (
            config
            if config is not None
            else IndstocksConfig()
        )

        self.auth = IndstocksAuth(
            self.config
        )

        self._state_lock = threading.RLock()

        self._connected = False
        self._running = False

        self._subscriptions: Set[Any] = set()

    @property
    def broker_name(self) -> str:

        return self.config.broker_name

    @property
    def connected(self) -> bool:

        with self._state_lock:
            return self._connected

    @property
    def running(self) -> bool:

        with self._state_lock:
            return self._running

    @property
    def subscriptions(self) -> Set[Any]:

        with self._state_lock:
            return set(
                self._subscriptions
            )

    def connect(self) -> bool:
        """
        Local lifecycle transition only.

        This method intentionally does not contact
        the Indstocks API.
        """

        with self._state_lock:

            if self._connected:
                return True

            self._connected = True

            return True

    def disconnect(self) -> bool:
        """
        Local lifecycle transition only.

        Idempotent.
        """

        with self._state_lock:

            self._running = False
            self._connected = False

            return True

    def start(self) -> bool:
        """
        Local lifecycle transition only.

        Idempotent.
        """

        with self._state_lock:

            if not self._connected:
                self._connected = True

            self._running = True

            return True

    def stop(self) -> bool:
        """
        Local lifecycle transition only.

        Idempotent.
        """

        with self._state_lock:

            self._running = False

            return True

    def subscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:
        """
        Store local subscription intent only.

        No external subscription request occurs.
        """

        with self._state_lock:

            for instrument in instruments:
                self._subscriptions.add(
                    instrument
                )

            return True

    def unsubscribe(
        self,
        instruments: Iterable[Any],
    ) -> bool:
        """
        Remove local subscription intent only.

        No external unsubscribe request occurs.
        """

        with self._state_lock:

            for instrument in instruments:
                self._subscriptions.discard(
                    instrument
                )

            return True

    def clear_subscriptions(self) -> bool:

        with self._state_lock:

            self._subscriptions.clear()

            return True

    def get_health(self) -> Dict[str, Any]:

        with self._state_lock:

            return {
                "broker_name": self.broker_name,
                "phase": 1,
                "connected": self._connected,
                "running": self._running,
                "subscription_count": len(
                    self._subscriptions
                ),
                "network_enabled": False,
                "websocket_enabled": False,
                "orders_enabled": False,
                "external_requests": 0,
            }

# Compatibility alias for existing broker integration imports.
# Do not instantiate a second client implementation here.
INDstocksClient = IndstocksClient
